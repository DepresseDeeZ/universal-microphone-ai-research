#!/usr/bin/env python3
"""
Repository & Agent Skills Integrity Validator (Python 3 stdlib only).

Checks:
1. All 12 required SKILLS/<name>/SKILL.md files exist with valid agentskills.io YAML frontmatter
   and at least one supporting references/*.md file.
2. Every relative Markdown link across all .md files resolves to an existing file on disk.
3. All JSON manifests (.agents/skills.json, .claude-plugin/plugin.json, AGENTS/antigravity/skills.json)
   parse cleanly and reference existing directories/files.
4. Zero leaked secrets, personal local paths, or grounding redirect URLs.
5. SKILLS/microphone-calibration/scripts/analyze_mic_sample.py compiles cleanly and executes
   successfully against a synthetic WAV generated in a temporary directory.
"""

from __future__ import annotations

import json
import math
import os
import py_compile
import re
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_SKILLS = [
    "microphone-hardware",
    "digital-signal-processing",
    "ai-audio-enhancement",
    "microphone-restoration",
    "realtime-audio",
    "audio-model-research",
    "model-optimization",
    "microphone-calibration",
    "audio-testing",
    "audio-architecture",
    "audio-security",
    "audio-orchestration",
]

FORBIDDEN_PATTERNS = [
    (re.compile(r"vertexaisearch\.cloud\.google\.com", re.IGNORECASE), "Grounding redirect URL"),
    (re.compile(r"C:\\\\?Users\\\\?UMANG", re.IGNORECASE), "Personal Windows user path"),
    (re.compile(r"/Users/UMANG", re.IGNORECASE), "Personal Unix user path"),
    (re.compile(r"gho_[A-Za-z0-9]{20,}"), "GitHub OAuth token"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "GitHub PAT"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS Access Key"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "Private key header"),
]

MD_LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")


def parse_frontmatter(text: str) -> dict[str, str] | None:
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    fm_block = parts[1]
    data: dict[str, str] = {}
    for line in fm_block.splitlines():
        if not line.strip() or line.startswith(" ") or line.startswith("\t") or line.strip().startswith("#"):
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            v = v.strip()
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                v = v[1:-1]
            data[k.strip()] = v
    return data


def check_skills(errors: list[str]) -> None:
    skills_dir = ROOT / "SKILLS"
    for skill in REQUIRED_SKILLS:
        sdir = skills_dir / skill
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"[SKILL] Missing {skill_md.relative_to(ROOT)}")
            continue
        content = skill_md.read_text(encoding="utf-8")
        fm = parse_frontmatter(content)
        if fm is None:
            errors.append(f"[SKILL] Missing/invalid YAML frontmatter in {skill_md.relative_to(ROOT)}")
            continue
        name = fm.get("name", "")
        if name != skill:
            errors.append(f"[SKILL] Frontmatter name '{name}' != folder '{skill}'")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}[a-z0-9]?", name):
            errors.append(f"[SKILL] Invalid name format '{name}' in {skill}")
        desc = fm.get("description", "")
        if not desc or not desc.startswith("Use when"):
            errors.append(f"[SKILL] Description in {skill} must start with 'Use when'")
        if len(desc) > 1024:
            errors.append(f"[SKILL] Description in {skill} exceeds 1024 chars ({len(desc)})")
        if not fm.get("license"):
            errors.append(f"[SKILL] Missing license in {skill}")

        refs_dir = sdir / "references"
        if not refs_dir.is_dir() or not list(refs_dir.glob("*.md")):
            errors.append(f"[SKILL] Missing references/*.md in {skill}")


def strip_code_blocks(md_text: str) -> str:
    # Remove fenced code blocks so regex doesn't match code examples as markdown links
    lines = []
    in_fence = False
    for line in md_text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if not in_fence:
            lines.append(line)
    return "\n".join(lines)


def check_markdown_links_and_secrets(errors: list[str]) -> int:
    md_count = 0
    for path in ROOT.rglob("*"):
        if ".git" in path.parts or "__pycache__" in path.parts:
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() in {".md", ".py", ".sh", ".ps1", ".json", ".yml", ".yaml"}:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                errors.append(f"[ENCODING] Non-UTF8 file: {path.relative_to(ROOT)}")
                continue

            # Skip self when checking forbidden regex definitions
            if path.resolve() != Path(__file__).resolve():
                for pat, label in FORBIDDEN_PATTERNS:
                    if pat.search(text):
                        errors.append(f"[SECURITY/HYGIENE] Found {label} in {path.relative_to(ROOT)}")

            if path.suffix.lower() == ".md":
                md_count += 1
                cleaned = strip_code_blocks(text)
                for match in MD_LINK_RE.finditer(cleaned):
                    target = match.group(1).strip()
                    if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                        continue
                    # Strip optional title or anchor
                    target_path = target.split("#", 1)[0].split(" ", 1)[0].strip()
                    if not target_path:
                        continue
                    resolved = (path.parent / target_path).resolve()
                    if not resolved.exists():
                        errors.append(
                            f"[BROKEN LINK] {path.relative_to(ROOT)} -> '{target}' (resolved: {resolved})"
                        )
    return md_count


def check_json_manifests(errors: list[str]) -> None:
    manifests = [
        ROOT / ".agents" / "skills.json",
        ROOT / ".claude-plugin" / "plugin.json",
        ROOT / "AGENTS" / "antigravity" / "skills.json",
    ]
    for mpath in manifests:
        if not mpath.is_file():
            errors.append(f"[MANIFEST] Missing {mpath.relative_to(ROOT)}")
            continue
        try:
            data = json.loads(mpath.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"[MANIFEST] Invalid JSON in {mpath.relative_to(ROOT)}: {exc}")
            continue

        if mpath == ROOT / ".agents" / "skills.json":
            for entry in data.get("entries", []):
                p = (ROOT / entry.get("path", "")).resolve()
                if not p.exists():
                    errors.append(f"[MANIFEST] .agents/skills.json path missing: {entry.get('path')}")
        elif mpath == ROOT / ".claude-plugin" / "plugin.json":
            s = (ROOT / data.get("skills", "")).resolve()
            if not s.exists():
                errors.append(f"[MANIFEST] .claude-plugin/plugin.json skills path missing: {data.get('skills')}")


def check_analyzer_script(errors: list[str]) -> None:
    script = ROOT / "SKILLS" / "microphone-calibration" / "scripts" / "analyze_mic_sample.py"
    if not script.is_file():
        errors.append("[SCRIPT] Missing SKILLS/microphone-calibration/scripts/analyze_mic_sample.py")
        return
    try:
        py_compile.compile(str(script), doraise=True)
    except py_compile.PyCompileError as exc:
        errors.append(f"[SCRIPT] Syntax error in analyze_mic_sample.py: {exc}")
        return

    with tempfile.TemporaryDirectory() as tmpdir:
        wav_path = Path(tmpdir) / "test_tone.wav"
        sr = 48000
        frames = bytearray()
        for i in range(sr // 2):
            val = int(16000 * math.sin(2 * math.pi * 440.0 * i / sr))
            frames.extend(struct.pack("<h", val))
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(bytes(frames))

        res = subprocess.run(
            [sys.executable, str(script), str(wav_path)],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if res.returncode != 0:
            errors.append(f"[SCRIPT] analyze_mic_sample.py failed: {res.stderr.strip()}")
            return
        try:
            out = json.loads(res.stdout)
            if out.get("sample_rate_hz") != 48000:
                errors.append("[SCRIPT] Unexpected sample_rate_hz in analyze_mic_sample.py output")
        except json.JSONDecodeError as exc:
            errors.append(f"[SCRIPT] Non-JSON output from analyze_mic_sample.py: {exc}")


def main() -> int:
    errors: list[str] = []
    check_skills(errors)
    md_count = check_markdown_links_and_secrets(errors)
    check_json_manifests(errors)
    check_analyzer_script(errors)

    print(f"Validated {len(REQUIRED_SKILLS)} skills and {md_count} markdown files.")
    if errors:
        print(f"FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("ALL VALIDATION CHECKS PASSED (0 errors).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

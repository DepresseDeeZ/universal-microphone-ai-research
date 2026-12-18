# Contributing to Universal Microphone AI Research

Thank you for contributing to the Universal Microphone Enhancement R&D Knowledge Base and AI Skills Ecosystem.

## Core Standards

1. **Epistemic Honesty (Required Tagging):**
   Every major technical claim must be clearly classified as one of:
   - `[Verified Science]` — Physical laws, manufacturer datasheets, ITU/IEEE/AES/JASA standards, Bluetooth SIG specs, or official OS kernel documentation.
   - `[Proven Implementation]` — Production-deployed commercial or open-source systems and reproducible published benchmarks.
   - `[Experimental Research]` — Recent peer-reviewed or preprint research (2023–2026), non-causal SOTA models, or early streaming architectures not yet hardened for consumer deployment.
   - `[Engineering Recommendation]` — Architectural trade-offs, system designs, and roadmap proposals synthesized from verified evidence.

2. **Primary-Source Citation Rules:**
   - Cite canonical primary URLs (DOI, `arxiv.org`, `github.com`, `learn.microsoft.com`, `developer.apple.com`, `docs.pipewire.org`, `bluetooth.com`, official manufacturer datasheets).
   - **Never** redistribute copyrighted PDFs, proprietary SDK binaries, or non-commercial pretrained weights inside this repository.
   - **Never** fabricate benchmark scores, latency numbers, or hardware specs. If a vendor does not publish a spec (e.g., Apple MacBook Pro MEMS SNR), state `Undisclosed` explicitly.

3. **SPDX License Hygiene:**
   - Every new model, library, or dataset added to `REFERENCES/` or `SKILLS/` must include an explicit SPDX license check for **both code and pretrained weights** in [REFERENCES/licenses.md](REFERENCES/licenses.md).
   - Non-commercial (`CC-BY-NC`, Adobe NC) and strong copyleft (`GPL`/`AGPL`) assets must be flagged clearly and excluded from commercial-MVP recommendations.

4. **Skill Authoring Standards:**
   - All skills live canonically in `SKILLS/<skill-name>/SKILL.md` following the [Agent Skills specification](https://agentskills.io/specification).
   - Keep `SKILL.md` focused and actionable (~180–350 lines); place bulky reference tables and equations in `SKILLS/<skill-name>/references/`.
   - YAML `name` must match the folder name (`a-z`, `0-9`, `-`, max 64 chars). `description` must start with `"Use when..."` and stay within 1,024 characters without summarizing the workflow.

## Pull Request Checklist

Before submitting changes:
- [ ] Run `python VALIDATION/validate_repo.py` and confirm exit code `0`.
- [ ] Verify all new Markdown links resolve cleanly.
- [ ] Confirm zero secrets, API tokens, or personal local paths appear in any file.
- [ ] Update `CHANGELOG.md` under `[Unreleased]` or the target release version.

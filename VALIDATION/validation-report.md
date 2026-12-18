# Skill & Repository Validation Report

*Date: 2026-12-18*

## 1. Automated Repository & Structural Validation (`VALIDATION/validate_repo.py`)

- **Tool:** `python VALIDATION/validate_repo.py` (Python 3.14.4 stdlib-only validator).
- **Scope Checked:**
  - All 12 `SKILLS/<name>/SKILL.md` manifests (`name` matches directory, `description` starts with `"Use when"`, length $\le 1,024$ chars, `license: Apache-2.0`, presence of `references/*.md`).
  - Relative Markdown link resolution across all `.md` files in the repository.
  - JSON manifest parsing (`.agents/skills.json`, `.claude-plugin/plugin.json`, `AGENTS/antigravity/skills.json`).
  - Hygiene & security scan (zero leaked tokens, zero local user paths, zero grounding redirect URLs).
  - Compilation and execution of `SKILLS/microphone-calibration/scripts/analyze_mic_sample.py` on a synthetic 48 kHz WAV test file.
- **Initial Run:** Caught 1 expected missing link (`VALIDATION/validation-report.md` before this report was written); 0 other link, frontmatter, JSON, script, or hygiene errors.
- **Post-Fix Run:** **PASS (exit code 0, 0 errors across 12 skills and 78 Markdown files).**

---

## 2. Live Fresh-Context Agent Skill Validation Results

Three fresh-context subagents (zero parent conversation history) were dispatched with **only** the `SKILLS/` directory path and tasked with solving the 6 scenarios in [skill-test-scenarios.md](skill-test-scenarios.md) covering all 10 required engineering competencies:

| Scenario Group | Competencies Tested | Result | Key Verified Behaviors Observed |
| :--- | :--- | :--- | :--- |
| **Group 1** (Scenarios 1.1 & 1.2) | Hardware limitations, DSP selection, artifact diagnosis, adaptive Category A/B pipeline design | **PASS** | Correctly diagnosed Realtek ALC897 (90 dB ADC SNR), JFET $1/f$ noise, 60 Hz front-panel EMI, and Shannon-Hartley floor; diagnosed all 5 defects in the broken prototype (`+6 dB @ 4 kHz` pre-AI EQ, naive `INT8` STFT "birdies", hard gate chopping `/t/`/`/p/`, compressor-before-de-esser sibilance pumping, missing Stage 1 & Stage 5 limiter); produced distinct Category A (laptop + conditional AEC3) and Category B (BT HFP + conditional `AP-BWE`) pipelines. |
| **Group 2** (Scenarios 2.1 & 2.2) | AI model comparison, dependency license auditing, anti-hype / avoiding unsupported claims | **PASS** | Rejected all 4 non-compliant components (`Demucs-Denoiser` `CC-BY-NC 4.0`, `DeepAFx-ST` Adobe NC, `NISQA` weights `CC BY-NC-SA 4.0`, `BlackHole` `GPLv3` + Mac App Store block); recommended `DeepFilterNet3`/`DF3-LL` (`MIT/Apache-2.0`), `RNNoise v0.2` (`BSD-3-Clause`), `dasp-pytorch` (`Apache-2.0`), `ViSQOL v3`/`DNSMOS P.835`, and clean-room `AudioServerPlugIn` / KMDF `ACX`; rejected the `0 ms` U87 marketing claim using Johnson-Nyquist (`-130.8 dBu`), Neely & Allen RIR non-invertibility, STFT framing physics, and Mode 1/2 KPIs. |
| **Group 3** (Scenarios 3.1 & 3.2) | Real-time OS audio architecture, reproducible 48 kHz benchmarking, metric trap avoidance | **PASS** | Designed wait-free 3-domain Rust daemon (`SPSC` + `ArcSwap` + `MMCSS`/`AudioWorkgroups`/`RTKit`); correctly stated Windows requires KMDF `ACX`/`WaveRT` (not UMDF/APO) + EV FIPS 140-2 + Attestation/WHQL, macOS requires `AudioServerPlugIn` (not `AudioDriverKit`), Linux uses PipeWire, and **non-rooted Android blocks system-wide virtual mics** (`AudioFlinger`/`MODIFY_AUDIO_ROUTING`); rejected `PESQ` (withdrawn Jan 2024, 8/16 kHz) and `SI-SDR`-alone on generative BWE, specifying `ViSQOL v3`, `ESTOI`, `DNSMOS P.835`, `ECAPA-TDNN`, `Whisper WER`, and 5-arm × 10-condition MUSHRA/P.835 testing. |

---

## 3. Refinements Applied from Live Validation Feedback

The fresh-context test agents surfaced several minor cross-skill inconsistencies and edge-case gaps, all of which were fixed and re-validated:
1. **`SKILLS/audio-orchestration/SKILL.md`:** Added `ECAPA-TDNN`, `Whisper/OWSM WER`, and `8–24 kHz` high-band LSD to Section 3 (`Mandatory Benchmark Gate`), and aligned the Mode 2 RTF target (`<= 0.12` target, `< 0.15` watchdog ceiling).
2. **`SKILLS/audio-testing/SKILL.md`:** Corrected `STOI/ESTOI` internal `10 kHz` resampling note, added `High-Band LSD (8–24 kHz)` for BWE evaluation, added `UTMOS22`/`SCOREQ` and the `VoiceBank+DEMAND` saturation warning, and clarified that live in-app 48 kHz diagnostics use deterministic blind estimators (`WADA-SNR`, `IMCRA`, `SRMR`).
3. **`SKILLS/realtime-audio/SKILL.md`:** Aligned SPSC ring-buffer sizing (`4×–8×` hop capacity, `3,840` samples = `80 ms` recommended headroom) and added continuous **ASRC** clock-drift compensation guidance.
4. **`SKILLS/microphone-calibration/SKILL.md`:** Added sub-0-dBFS analog/JFET clipping detection guidance ($\gamma_2 < 0.5$ when `plateau_count == 0`) and clarified `16 kHz -> 48 kHz` anti-imaging resampling placement before Stage 2 `AP-BWE`.
5. **`SKILLS/digital-signal-processing/references/dsp-algorithms-and-formulas.md`:** Aligned hum notch $Q = 12\text{–}20$ ($Q \ge 12$) and documented 2nd-order all-pass phase rotator parameters (`~200–400 Hz`).

---

## 4. Honest Cross-Agent Compatibility & Testing Limitations

- **Live Runtime Tested:** Fresh-context Antigravity subagent sessions reading `SKILLS/` directly from disk.
- **Verified by Specification & Syntax Checks Only (Not Executed Live in External CLIs):**
  - **Claude Code:** `.claude-plugin/plugin.json`, `CLAUDE.md`, and `AGENTS/claude/` installers verified against official Claude Code plugin/skill specs; `.sh`/`.ps1` scripts passed `bash -n` and PowerShell 5.1 AST parsing.
  - **Gemini CLI & OpenAI Codex:** `AGENTS.md`, `GEMINI.md`, `.agents/skills.json`, and `AGENTS/gemini/` + `AGENTS/codex/` installers verified against official `agentskills.io` / Gemini CLI / Codex directory specs (`bash -n` & PS 5.1 AST passed).
  - **Installer Execution:** `install.sh` and `install.ps1` were syntax-checked; end-to-end filesystem installation outside the workspace was not executed in a sandboxed environment.

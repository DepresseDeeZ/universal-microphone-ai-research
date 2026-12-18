# Universal Microphone AI Research & Skills Ecosystem

> **Project Scope Boundary:** This repository is the **R&D Knowledge Base, Architecture Blueprint, and Reusable AI Engineering Skills Ecosystem** for a Universal AI Microphone Enhancement Engine. **No application binary or audio driver is implemented here**—future AI coding agents and human engineers use this repository to research, design, optimize, benchmark, and verify the engine scientifically.

---

## Table of Contents

- [Mission & Key Findings](#mission--key-findings)
- [System & Enhancement Pipeline Overview](#system--enhancement-pipeline-overview)
- [12 Specialist AI Engineering Skills](#12-specialist-ai-engineering-skills)
- [Supported AI Agent Environments](#supported-ai-agent-environments)
- [Example Commands & Reusable Workflows](#example-commands--reusable-workflows)
- [Repository Architecture](#repository-architecture)
- [Validation & Quality Gates](#validation--quality-gates)
- [Licensing, Citations & Security](#licensing-citations--security)

---

## Mission & Key Findings

The goal of this R&D program is to determine how to make **inexpensive, built-in, or wireless microphones** (laptop MEMS arrays, wired earphones, gaming headsets, Bluetooth HFP earbuds) sound **clean, full-bodied, natural, and close to studio recording equipment** without introducing generative hallucinations or breaking real-time latency budgets.

Key verified takeaways from [RESEARCH/executive-summary.md](RESEARCH/executive-summary.md):
1. **Hybrid Neural + Deterministic DSP Beats "AI-Only":** Purely generative vocoders (diffusion/CFM) risk speaker-identity drift and high latency (>100 ms), while pure DSP cannot separate non-stationary noise or heavy reverb. Combining **deterministic signal hygiene** $\rightarrow$ **48 kHz causal neural restoration** (`DeepFilterNet3` / `DF3-LL`) $\rightarrow$ **calibrated minimum-phase EQ & broadcast dynamics** preserves natural voice identity at **~20–45 ms** end-to-end latency.
2. **Genuine Recovery vs. Perceptual Enhancement vs. Generative Synthesis:** Linear frequency imbalances above the noise floor are physically invertible; Bluetooth HFP band-limiting (4–8 kHz Nyquist) and hard clipping require generative priors; speech buried below the thermal/quantization floor ($-130.8\text{ dBu}$ source thermal floor) is physically unrecoverable ([RESEARCH/technical-limitations.md](RESEARCH/technical-limitations.md)).
3. **Strict Commercial License Hygiene:** Popular repos like `Demucs-Denoiser` (`CC-BY-NC 4.0`), `DeepAFx-ST` (`Adobe Research NC`), and `NISQA` pretrained weights (`CC BY-NC-SA 4.0`) prohibit commercial bundling. Our core stack uses strictly permissive `MIT` / `Apache-2.0` / `BSD-3-Clause` / `MS-PL` components ([REFERENCES/licenses.md](REFERENCES/licenses.md)).

---

## System & Enhancement Pipeline Overview

```text
[Physical Mic] ──► [OS Capture: WASAPI IAudioClient3 / CoreAudio AUHAL / PipeWire]
                          │
                          ▼  (Lock-free SPSC Ring Buffers — Wait-Free Callback)
┌──────────────────────────────────────────────────────────────────────────────┐
│ 1. Signal Hygiene (0–2 ms): DC Block, 65–85 Hz HPF, Auto 50/60 Hz Notch,     │
│    Dynamic Plosive Tamer, Optional AEC3, Real-Time Clipping Detector         │
├──────────────────────────────────────────────────────────────────────────────┤
│ 2. Joint Neural Restoration (10–20 ms hop):                                  │
│    • DeepFilterNet3 / DF3-LL (48 kHz, MIT/Apache-2.0, CPU RTF 0.04–0.19)     │
│    • Conditional Causal BWE (adapted AP-BWE, ONLY if BW < 10 kHz, e.g. BT)   │
├──────────────────────────────────────────────────────────────────────────────┤
│ 3. Calibrated Corrective & Tonal Shaping (0–1 ms):                           │
│    • Byrne ILTASS ±6 dB Clamped Min-Phase EQ + Dynamic Mud/Presence EQ       │
├──────────────────────────────────────────────────────────────────────────────┤
│ 4. Vocal Dynamics & Protection (2–4 ms):                                     │
│    • Adaptive De-Esser (5.5–9 kHz) -> Soft-Knee Comp -> VAD Leveler (-16 LUFS)│
│    • 4x Oversampled True-Peak Brickwall Limiter (-1.0 dBTP)                  │
└──────────────────────────────────────────────────────────────────────────────┘
                          │
                          ▼
[Virtual Microphone Endpoint: Windows KMDF ACX/WaveRT | macOS HAL | PipeWire]
                          │
                          ▼
        [Discord | Zoom | Teams | Google Meet | OBS | Browsers | Games]
```

*Detailed architecture:* [ARCHITECTURE/system-design.md](ARCHITECTURE/system-design.md) & [ARCHITECTURE/enhancement-pipeline.md](ARCHITECTURE/enhancement-pipeline.md).

---

## 12 Specialist AI Engineering Skills

All 12 skills live canonically under `SKILLS/` following the open [Agent Skills specification](https://agentskills.io/specification) with progressive-disclosure `references/` and runnable helper scripts:

| # | Skill Name | Trigger & Core Responsibility | Entry Point |
| :--- | :--- | :--- | :--- |
| 1 | `microphone-hardware` | Transducer physics (MEMS/ECM/Condenser/Dynamic/VPU), preamp EIN, ADC limits, BT HFP vs LE Audio, recoverability boundaries | [SKILL.md](SKILLS/microphone-hardware/SKILL.md) |
| 2 | `digital-signal-processing` | Biquads, min-phase FIR, STFT/ISTFT, dynamic EQ, de-essing, compression, 4x oversampled saturation/limiting, WPE, stage ordering | [SKILL.md](SKILLS/digital-signal-processing/SKILL.md) |
| 3 | `microphone-restoration` | Turning cheap mics into studio-grade voice honestly (muffled/thin/harsh/distant fixes, 4 category presets, identity preservation) | [SKILL.md](SKILLS/microphone-restoration/SKILL.md) |
| 4 | `ai-audio-enhancement` | Neural SE & restoration (`DeepFilterNet3`, `RNNoise v0.2`, `GTCRN`, `LiSenNet`, `AP-BWE`, `BSRNN`, `dasp-pytorch`, URGENT recipes) | [SKILL.md](SKILLS/ai-audio-enhancement/SKILL.md) |
| 5 | `audio-model-research` | Auditing new papers & repos, code vs weights license traps, causality & latency checks, anti-hype verification | [SKILL.md](SKILLS/audio-model-research/SKILL.md) |
| 6 | `model-optimization` | Streaming ONNX/`tract` state caching, `ort` EPs (DirectML/CUDA/OpenVINO/QNN), Core ML `MLState`, FP16 vs INT8 PTQ STFT hazards | [SKILL.md](SKILLS/model-optimization/SKILL.md) |
| 7 | `realtime-audio` | Wait-free SPSC threading, Windows `IAudioClient3`/KMDF ACX/EV+HLK signing, macOS `AudioServerPlugIn`, PipeWire, Android/iOS limits, double-processing | [SKILL.md](SKILLS/realtime-audio/SKILL.md) |
| 8 | `microphone-calibration` | OS `VID/PID` & BT fingerprinting, WADA-SNR, IMCRA, blind $RT_{60}$, Byrne ILTASS deviation, rail-clipping/kurtosis, 7s calibration + WAV analyzer script | [SKILL.md](SKILLS/microphone-calibration/SKILL.md) |
| 9 | `audio-testing` | Multi-metric 48 kHz QA (`ViSQOL v3`, `DNSMOS P.835`, `ESTOI`, `ECAPA-TDNN`, `Whisper` WER, MUSHRA), 5-arm × 10-condition benchmarks | [SKILL.md](SKILLS/audio-testing/SKILL.md) |
| 10 | `audio-architecture` | Cross-platform Rust core + thin driver shims + Tauri v2, atomic config snapshots, RTF watchdog fallback ladder, ADRs | [SKILL.md](SKILLS/audio-architecture/SKILL.md) |
| 11 | `audio-security` | Local-first zero-upload audio privacy, SHA-256 ONNX/SafeTensors verification (no `pickle`), EV driver signing, SPDX dependency audits | [SKILL.md](SKILLS/audio-security/SKILL.md) |
| 12 | `audio-orchestration` | Meta-coordinator routing across all 11 skills, conflict detection, and mandatory benchmark gates | [SKILL.md](SKILLS/audio-orchestration/SKILL.md) |

---

## Supported AI Agent Environments

This repository uses **one canonical skill source (`SKILLS/`)** with zero-duplication adapters in `AGENTS/`:

| Agent Environment | Discovery Mechanism | Quick Install / Setup | Adapter Guide |
| :--- | :--- | :--- | :--- |
| **Claude Code** | `.claude-plugin/plugin.json` or `.claude/skills/` | `bash AGENTS/claude/install.sh` (or `install.ps1`) | [AGENTS/claude/README.md](AGENTS/claude/README.md) |
| **Google Antigravity** | Auto-discovers `.agents/skills.json` at repo root | Built-in on repo open; global setup via `AGENTS/antigravity/install.ps1` | [AGENTS/antigravity/README.md](AGENTS/antigravity/README.md) |
| **Gemini CLI** | `.gemini/skills/` or `.agents/skills/` + `GEMINI.md` | `bash AGENTS/gemini/install.sh` (or `install.ps1`) | [AGENTS/gemini/README.md](AGENTS/gemini/README.md) |
| **OpenAI Codex** | `.agents/skills/` + `AGENTS.md` | `bash AGENTS/codex/install.sh` (or `install.ps1`) | [AGENTS/codex/README.md](AGENTS/codex/README.md) |
| **Generic (`agentskills.io`)** | Cursor, Copilot CLI, Goose, Roo Code | `bash AGENTS/generic/install.sh --target <path>` | [AGENTS/generic/README.md](AGENTS/generic/README.md) |

---

## Example Commands & Reusable Workflows

### Reusable Engineering Runbooks (`WORKFLOWS/`)
- **Evaluate a new AI audio model:** [WORKFLOWS/research-new-model.md](WORKFLOWS/research-new-model.md) & [WORKFLOWS/evaluate-audio-model.md](WORKFLOWS/evaluate-audio-model.md)
- **Diagnose & improve a cheap mic:** [WORKFLOWS/analyze-microphone.md](WORKFLOWS/analyze-microphone.md) & [WORKFLOWS/design-processing-pipeline.md](WORKFLOWS/design-processing-pipeline.md)
- **Optimize real-time latency & CPU:** [WORKFLOWS/optimize-realtime-pipeline.md](WORKFLOWS/optimize-realtime-pipeline.md)
- **Benchmark & debug artifacts:** [WORKFLOWS/benchmark-enhancement.md](WORKFLOWS/benchmark-enhancement.md) & [WORKFLOWS/debug-audio-artifacts.md](WORKFLOWS/debug-audio-artifacts.md)
- **Review an audio architecture:** [WORKFLOWS/review-architecture.md](WORKFLOWS/review-architecture.md)

### Standalone WAV Acoustic Diagnostic Script
Analyze any 16/24/32-bit PCM WAV recording using Python 3 stdlib (zero external dependencies):
```bash
python SKILLS/microphone-calibration/scripts/analyze_mic_sample.py path/to/recording.wav
```

---

## Repository Architecture

```text
universal-microphone-ai-research/
├── README.md, LICENSE (Apache-2.0), CONTRIBUTING.md, SECURITY.md, CHANGELOG.md
├── AGENTS.md, CLAUDE.md, GEMINI.md
├── .agents/skills.json              # Antigravity zero-duplication skill discovery
├── .claude-plugin/plugin.json       # Claude Code plugin manifest
├── RESEARCH/                        # 13 primary-source technical research documents
├── ARCHITECTURE/                    # 6 system design, pipeline, calibration & ADR docs
├── REFERENCES/                      # 6 registries: glossary, papers, OSS, docs, datasets, licenses
├── WORKFLOWS/                       # 8 step-by-step agent engineering runbooks
├── ROADMAP/                         # 3 docs: phases (0-5), milestones (MVP-A/B), risks
├── SKILLS/                          # 12 canonical Agent Skills (+ references/ & scripts/)
├── AGENTS/                          # Adapters & installers (claude, antigravity, gemini, codex, generic)
└── VALIDATION/                      # Automated repo validator, 10 test scenarios & validation report
```

---

## Validation & Quality Gates

Run the zero-dependency repository integrity check after any edit:
```bash
python VALIDATION/validate_repo.py
```
This validates all 12 `SKILL.md` frontmatter schemas, resolves every relative Markdown link across the repository, parses all JSON manifests, verifies `analyze_mic_sample.py`, and blocks accidental secrets, personal paths, or redirect URLs.

See [VALIDATION/skill-test-scenarios.md](VALIDATION/skill-test-scenarios.md) and [VALIDATION/validation-report.md](VALIDATION/validation-report.md) for live fresh-context agent validation results.

---

## Licensing, Citations & Security

- **Repository License:** [Apache License 2.0](LICENSE).
- **Third-Party Dependency Policy:** Every third-party model, library, and dataset must pass the dual-layer (code + weights) audit in [REFERENCES/licenses.md](REFERENCES/licenses.md).
- **Citation Convention:** Follow [CONTRIBUTING.md](CONTRIBUTING.md) (`[Verified Science]`, `[Proven Implementation]`, `[Experimental Research]`, `[Engineering Recommendation]`).
- **Privacy & Security:** See [SECURITY.md](SECURITY.md) — local-only audio processing, zero raw-audio telemetry, and SHA-256 SafeTensors/ONNX verification.

# Audio Orchestration Matrix & Conflict Resolution Playbook

*Last Updated: 2026-12-18*

This reference supplements [SKILL.md](../SKILL.md) with concrete multi-skill execution sequences and conflict-resolution rules for common engineering scenarios.

## 1. Multi-Skill Execution Sequences

| Scenario | Ordered Skill Chain | Gate Before Completion |
| :--- | :--- | :--- |
| **Add a New Real-Time Neural Model** | `audio-model-research` → `audio-security` (SPDX code+weights) → `model-optimization` (`tract` export + SHA-256) → `realtime-audio` (latency & RTF) → `audio-testing` (`ViSQOL v3`, `ESTOI`, `DNSMOS P.835`) | `GREEN` license, $\text{RTF} < 0.15$, latency within Mode 1/2 budget, zero quality regression |
| **Fix "Underwater" or Metallic Artifacts** | `audio-testing` (isolate stage via bypass) → `microphone-hardware` / `microphone-calibration` (check clipping/HFP/double-DSP) → `digital-signal-processing` or `ai-audio-enhancement` | Confirm stage order, disable app-level Krisp/WebRTC NS, re-run ABX + `DNSMOS P.835` |
| **Quantize Model (`FP16` / `INT8`)** | `model-optimization` → `audio-testing` (`ViSQOL v3`, `DNSMOS P.835`, listening check) → `realtime-audio` (RTF check) | STFT/iSTFT & masks remain `FP32`; no `INT8` PTQ shipped without QAT + full perceptual pass |
| **Add OS Virtual Driver Feature** | `audio-architecture` → `audio-security` (kernel-free DSP + EV FIPS 140-2 / notarization + `MS-PL`/clean-room) → `realtime-audio` (SPSC & hot-plug test) | Zero locks/allocs in callback, persistent 48 kHz virtual endpoint across hot-plug |

## 2. Common Cross-Domain Conflicts & Resolutions

### Conflict A: "Model X Improves `SI-SDR` by +2 dB, Should We Ship It in Mode 2?"
- **Trap:** `SI-SDR` penalizes phase-regenerating models and ignores latency/licensing.
- **Resolution:**
  1. Check `audio-security`: Is both code and weight license `GREEN`? (Reject `Demucs-Denoiser` / `NISQA` weights immediately.)
  2. Check `realtime-audio` / `audio-architecture`: Is it causal, and does total latency stay within `33–55 ms` at $\text{RTF} < 0.15$ on CPU? (Reject diffusion/CFM models for Mode 2 per `ADR-004`.)
  3. Check `audio-testing`: Verify `ViSQOL v3`, `ESTOI`, and `DNSMOS P.835`—never `SI-SDR` alone and never 8/16 kHz `PESQ` on 48 kHz audio.

### Conflict B: "User Reports Harsh Sibilance & Pumping After Calibration"
- **Trap:** Calibration EQ boosted 6–8 kHz before de-essing, or Stage 4 compressor ran before the de-esser, or Discord/Zoom DSP is stacked on top.
- **Resolution:**
  1. Verify Stage 3 EQ is clamped to **±6 dB** and runs **after** Stage 2 neural restoration.
  2. Verify Stage 4 Split-Band De-Esser (5–9 kHz) runs **before** the Soft-Knee Compressor.
  3. Trigger the Double-Processing Avoidance Wizard to disable redundant app/browser `NS`/`AGC`.

### Conflict C: "Bluetooth HFP Mic Sounds Muffled vs. USB Mic Sounds Artificial"
- **Trap:** `AP-BWE` left off on HFP (leaving 4/8 kHz ceiling) OR `AP-BWE` forced on for a fullband USB mic (synthesizing fake highs over real consonant air).
- **Resolution:**
  1. Enforce `microphone-calibration` bandwidth gate: enable causal `AP-BWE` **only** when `effective_bandwidth < 14 kHz` (Category B: BT HFP / VPU).
  2. Bypass `AP-BWE` on fullband USB/XLR/MEMS mics.

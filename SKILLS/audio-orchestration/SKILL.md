---
name: audio-orchestration
description: "Use when coordinating multi-discipline microphone enhancement tasks, routing work across the 11 specialist audio skills, resolving conflicts across DSP/ML/latency/licensing/identity preservation, or gating pipeline and model changes behind benchmark and architecture checklists."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Audio Orchestration (Meta-Coordinator)

This skill is the top-level coordinator for the **Universal AI Microphone Enhancement Engine**. It routes engineering tasks across all **11 specialist skills**, resolves cross-domain conflicts (DSP stage order, double processing, latency budgets, licensing, and vocal identity drift), and enforces mandatory benchmark and architecture gates before any change is approved.

## 1. Specialist Skill Routing Table (All 11 Sibling Skills)

Route every task to its primary owner skill(s) and required co-reviewers:

| Task / Symptom | Primary Skill | Co-Reviewer(s) | Canonical Workflow |
| :--- | :--- | :--- | :--- |
| Physical mic physics, capsules (USB/XLR/MEMS/BT HFP/VPU), self-noise, SPL, clipping | `microphone-hardware` | `microphone-calibration` | [analyze-microphone.md](../../WORKFLOWS/analyze-microphone.md) |
| Stage 1/3/4/5 deterministic DSP (HPF, hum notch, min-phase EQ, de-esser, comp, LUFS, `-1.0 dBTP` limiter) | `digital-signal-processing` | `audio-testing`, `realtime-audio` | [design-processing-pipeline.md](../../WORKFLOWS/design-processing-pipeline.md) |
| Stage 2 neural models (`DF3`, `DF3-LL`, `RNNoise v0.2`, `AEC3`, `MossFormer2`, `Resemble Enhance`) | `ai-audio-enhancement` | [audio-security](../audio-security/SKILL.md), `realtime-audio` | [evaluate-audio-model.md](../../WORKFLOWS/evaluate-audio-model.md) |
| Declipping (`A-SPADE`), dereverberation (`nara_wpe`), causal bandwidth extension (`AP-BWE`) | `microphone-restoration` | `ai-audio-enhancement`, `audio-testing` | [debug-audio-artifacts.md](../../WORKFLOWS/debug-audio-artifacts.md) |
| Lock-free SPSC buffers, MMCSS/AudioWorkgroups/RTKit, Mode 1 (`17–28 ms`) & Mode 2 (`33–55 ms`) latency | `realtime-audio` | [audio-architecture](../audio-architecture/SKILL.md) | [optimize-realtime-pipeline.md](../../WORKFLOWS/optimize-realtime-pipeline.md) |
| Literature/paper triage, new SOTA audio model scouting, license & causality screening | `audio-model-research` | [audio-security](../audio-security/SKILL.md), `audio-testing` | [research-new-model.md](../../WORKFLOWS/research-new-model.md) |
| `sonos/tract` vs `pykeio/ort`, mixed-precision `FP16`/`FP32`, `INT8` QAT, SIMD/EP tuning | `model-optimization` | `realtime-audio`, `audio-testing` | [optimize-realtime-pipeline.md](../../WORKFLOWS/optimize-realtime-pipeline.md) |
| 7-second guided calibration, ILTASS curve matching, ±6 dB clamp, `effective_bandwidth < 14 kHz` | `microphone-calibration` | `microphone-hardware`, `digital-signal-processing` | [analyze-microphone.md](../../WORKFLOWS/analyze-microphone.md) |
| Objective & perceptual metrics (`ViSQOL v3`, `ESTOI`, `DNSMOS P.835`, `UTMOS22`, `SCOREQ`), ABX listening | `audio-testing` | `audio-orchestration` | [benchmark-enhancement.md](../../WORKFLOWS/benchmark-enhancement.md) |
| Rust daemon, Tauri v2 IPC, `ArcSwap`, thin OS drivers (`KMDF ACX`, `AudioServerPlugIn`, `PipeWire`), RTF watchdog | [audio-architecture](../audio-architecture/SKILL.md) | [audio-security](../audio-security/SKILL.md), `realtime-audio` | [review-architecture.md](../../WORKFLOWS/review-architecture.md) |
| Zero-upload privacy, OS mic permissions, SHA-256 ONNX/SafeTensors, EV FIPS 140-2 signing, SPDX `GREEN` audit | [audio-security](../audio-security/SKILL.md) | [audio-architecture](../audio-architecture/SKILL.md) | [review-architecture.md](../../WORKFLOWS/review-architecture.md) |

## 2. Conflict-Detection Checklist

Run this 5-point conflict check before approving any pipeline edit, model swap, or architectural change:

### 1. Stage Order Violations ([enhancement-pipeline.md](../../ARCHITECTURE/enhancement-pipeline.md))
- [ ] **Stage 1 before Stage 2:** DC blocker (10–15 Hz), sub-sonic HPF (70–85 Hz), conditional mains hum notch, and pre-STFT declipping (`A-SPADE`) run **before** any neural network to prevent ERB/Bark spectral leakage.
- [ ] **Stage 3 after Stage 2:** Calibrated min-phase EQ (clamped **±6 dB**) and dynamic EQ run **after** neural restoration. Boosting highs before denoising shifts spectral tilt out of training distribution and amplifies noise.
- [ ] **De-esser before Compressor:** Stage 4 Split-Band De-Esser (5–9 kHz) runs **before** the Soft-Knee Compressor so sibilant bursts do not pump the vocal body.
- [ ] **Limiter Last:** Stage 5 `1.5:1` downward expander and 4x oversampled True-Peak Limiter (`-1.0 dBTP`) run strictly last.

### 2. Double Processing ([system-design.md](../../ARCHITECTURE/system-design.md))
- [ ] **App-Level DSP Disabled:** Double-Processing Avoidance Wizard flags Discord Krisp, Zoom suppression, Teams/Meet, and browser `getUserMedia` constraints (`echoCancellation: false`, `noiseSuppression: false`, `autoGainControl: false`).
- [ ] **Echo Cancellation Ownership:** WebRTC `AEC3` runs ahead of Stage 2 **only** when speaker loopback is active, with app-level AEC disabled.

### 3. Latency Budget Overflow ([model-selection.md](../../ARCHITECTURE/model-selection.md), [performance-strategy.md](../../ARCHITECTURE/performance-strategy.md))
- [ ] **Mode Target Compliance:** Total algorithmic + buffering latency fits **Mode 1 (`17–28 ms`)** or **Mode 2 (`33–55 ms`)**.
- [ ] **Single-Pass Neural Restoration:** Denoise and dereverb are fused in one model (`DF3`), never chained as two serial STFT neural models.
- [ ] **Runtime Fit:** Mode 1/2 CPU streaming uses `sonos/tract` rather than incurring GPU/NPU DMA dispatch overhead per 10 ms frame.

### 4. License Violations (`ADR-006`, [licenses.md](../../REFERENCES/licenses.md))
- [ ] **Dual-Layer `GREEN` Check:** Both **source code AND pretrained weights** are `MIT`, `Apache-2.0`, `BSD-3-Clause`, or `MS-PL`.
- [ ] **Zero `RED` Assets:** No `Demucs-Denoiser` (`CC-BY-NC`), `NISQA` weights (`CC BY-NC-SA`), `DeepAFx-ST` (`Adobe NC`), `BlackHole`/`EasyEffects`/`NoiseTorch` (`GPLv3`), `Equalizer APO` (`GPLv2`), or `FxSound` (`AGPL-3.0`).

### 5. Hallucination vs. Identity Drift (`ADR-004`)
- [ ] **Live Causality Rule:** Generative/diffusion/CFM models (`AudioSR`, `SGMSE+`, `Resemble Enhance`) are restricted strictly to **Offline Mode 3**—never live Mode 1/2 where phonetic hallucinations break consonant intelligibility.
- [ ] **Bandwidth & Tonal Guardrails:** Conditional `AP-BWE` activates **only** when `effective_bandwidth < 14 kHz` (Category B: BT HFP / VPU), and Stage 3 EQ never exceeds **±6 dB**.

## 3. Mandatory Benchmark Gate (No Unverified Approvals)

Never approve a model swap, quantization change (`FP16`/`INT8`), or DSP retune without passing the benchmark gate:

| Gate Dimension | Required Metrics / Thresholds | Prohibited Practices |
| :--- | :--- | :--- |
| **Perceptual Quality (48 kHz)** | **`ViSQOL v3`**, **`DNSMOS P.835`** (`SIG`/`BAK`/`OVRL`), **`UTMOS22` / `SCOREQ`**, plus **`8–24 kHz` High-Band LSD** (when BWE active) | **Never** use withdrawn 8/16 kHz `PESQ` to judge 48 kHz fullband audio |
| **Intelligibility & Identity** | **`ESTOI`**, **`ECAPA-TDNN`** ($\ge 0.90$ Mode 1 / $\ge 0.92$ Mode 2), **`Whisper` / `OWSM` WER** | **Never** use `SI-SDR` alone to judge phase-regenerating or BWE models (`AP-BWE`, `Resemble Enhance`) |
| **Real-Time Compute** | **$\text{RTF} \le 0.12$** Mode 2 target (**$< 0.15$** watchdog ceiling) on reference CPU; zero SPSC xruns | **Never** ship `INT8` PTQ without QAT + full perceptual gate; STFT/iSTFT & masks must stay `FP32` |
| **Watchdog & Listening** | Verify 20 ms Hann crossfade fallback under CPU load + ABX listening across Categories A/B/C/D | **Never** approve based on average SNR without listening for musical noise or underwater pumping |

## 4. Orchestration Decision Flow

1. **Classify Request:** Identify target mode (Mode 1, Mode 2, or Offline Mode 3), affected pipeline stage(s), and OS/driver scope.
2. **Route to Primary + Co-Reviewers:** Use the Section 1 routing table to gather domain constraints.
3. **Run Conflict-Detection Checklist:** Verify stage order, double-processing avoidance, latency budget, `GREEN` licensing, and identity preservation.
4. **Enforce Benchmark & Security Gates:** Require real metrics (`ViSQOL v3`, `ESTOI`, `DNSMOS P.835`, RTF) and SHA-256 / SPDX compliance before final approval.

## 5. Canonical Workflows

- [Analyze Microphone](../../WORKFLOWS/analyze-microphone.md)
- [Design Processing Pipeline](../../WORKFLOWS/design-processing-pipeline.md)
- [Research New Model](../../WORKFLOWS/research-new-model.md)
- [Evaluate Audio Model](../../WORKFLOWS/evaluate-audio-model.md)
- [Optimize Real-Time Pipeline](../../WORKFLOWS/optimize-realtime-pipeline.md)
- [Debug Audio Artifacts](../../WORKFLOWS/debug-audio-artifacts.md)
- [Benchmark Enhancement](../../WORKFLOWS/benchmark-enhancement.md)
- [Review Architecture & Compliance](../../WORKFLOWS/review-architecture.md)

## References & Related Docs

- Detailed multi-skill handoff & conflict resolution matrix: [orchestration-matrix.md](references/orchestration-matrix.md)
- System topology: [system-design.md](../../ARCHITECTURE/system-design.md)
- 5-stage pipeline: [enhancement-pipeline.md](../../ARCHITECTURE/enhancement-pipeline.md)
- Architecture Decision Records: [decisions.md](../../ARCHITECTURE/decisions.md)
- License register: [licenses.md](../../REFERENCES/licenses.md)
- Security policy: [SECURITY.md](../../SECURITY.md)

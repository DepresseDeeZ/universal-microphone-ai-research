# Workflow: Design a Processing Pipeline for a Target Device

*Last Updated: 2026-12-18*

Use this runbook to configure or customize the 5-stage hybrid DSP + neural pipeline for a calibrated `DeviceProfile` without introducing naive ordering bugs.

## Prerequisites
- Activate [../SKILLS/audio-orchestration/SKILL.md](../SKILLS/audio-orchestration/SKILL.md) to route to DSP chain architecture and neural enhancement guidance.
- Obtain the calibrated `DeviceProfile` from [analyze-microphone.md](analyze-microphone.md).
- Review [../ARCHITECTURE/enhancement-pipeline.md](../ARCHITECTURE/enhancement-pipeline.md) and [ADR-001](../ARCHITECTURE/decisions.md#adr-001-hybrid-dsp--neural-architecture-vs-pure-end-to-end-neural).

## Actionable Checklist

1. **Enforce Canonical 5-Stage Ordering (Anti-Naive Check)**
   - [ ] Verify **Stage 1 (Hygiene)** runs *before* any neural STFT model.
   - [ ] Verify **Stage 2 (Joint Neural Restoration)** runs *before* **Stage 3 (Calibrated EQ)**—never boost EQ before denoising.
   - [ ] Verify **Adaptive De-Esser** runs *before* **Soft-Knee Compression** in **Stage 4**.
   - [ ] Verify single-pass joint denoise+dereverb (`DF3`/`DF3-LL`) rather than stacking two separate STFT models in series.

2. **Configure Stage 1: Front-End Hygiene (0–2 ms)**
   - [ ] Enable 10–15 Hz DC blocker and 70–85 Hz 24 dB/oct Butterworth sub-sonic HPF.
   - [ ] Enable 50/60 Hz (+ harmonic) narrow-Q notch *only* if hum was flagged in `DeviceProfile`.
   - [ ] Arm pre-STFT soft declipping (`A-SPADE` / cubic guard) *only* if rail-plateau clipping was detected.

3. **Configure Stage 2: Neural Restoration & Optional AEC3**
   - [ ] Select Mode 1 (`DF3-LL` / `RNNoise v0.2`) or Mode 2 (`DeepFilterNet3`) per latency target.
   - [ ] Enable causal `AP-BWE` **only** when `effective_bandwidth < 14 kHz` (Category B / band-limited inputs).
   - [ ] Attach WebRTC `AEC3` ahead of Stage 2 if speaker loopback reference is active.

4. **Configure Stage 3 & Stage 4: Tonal & Dynamics**
   - [ ] Load ±6 dB clamped minimum-phase EQ from `ILTASS` deviation + Dynamic EQ (150–300 Hz mud, 2.5–4 kHz harshness).
   - [ ] Enable 4x oversampled subtle warmth only for thin MEMS / VPU / budget capsules (Categories A/B/C).
   - [ ] Configure split-band De-Esser (5–9 kHz) -> optional Phase Rotator -> Soft-Knee Comp (2:1–3:1) -> VAD-gated Leveler (`-18 LUFS` comms / `-16 LUFS` broadcast).

5. **Configure Stage 5: Output Protection**
   - [ ] Set gentle `1.5:1` downward expander (avoid hard-gate chattering on breath tails).
   - [ ] Enable 4x oversampled True-Peak Limiter capped at **`-1.0 dBTP`**.
   - [ ] Verify zero double-processing in target apps (Discord/Zoom/Teams/Meet/OBS) before sign-off.

# Workflow: Debug Audio Artifacts & Real-Time Glitches

*Last Updated: 2026-12-18*

Use this runbook to systematically isolate and fix audible defects—such as clicks, underwater pumping, metallic ringing, sibilance harshness, or echo—by tracing them to the exact pipeline stage or OS boundary.

## Prerequisites
- Activate [../SKILLS/audio-orchestration/SKILL.md](../SKILLS/audio-orchestration/SKILL.md) to route to DSP diagnostics, OS audio, or calibration guidance.
- Review [../ARCHITECTURE/system-design.md](../ARCHITECTURE/system-design.md) and [../ARCHITECTURE/enhancement-pipeline.md](../ARCHITECTURE/enhancement-pipeline.md).

## Actionable Checklist

1. **Rule Out Double-Processing First**
   - [ ] Verify Discord (Krisp), Zoom, Teams, Google Meet (`noiseSuppression`/`echoCancellation`/`autoGainControl`), and OBS filters are **disabled** when routing through the Universal Virtual Mic.
   - [ ] Check Windows Sound Control Panel ("Audio Enhancements" / Spatial Audio) and disable OEM APOs on the physical mic.

2. **Isolate Temporal Glitches (Clicks, Pops, Dropouts)**
   - [ ] Inspect SPSC ring-buffer underrun/overrun counters and RTF watchdog logs.
   - [ ] If RTF spikes $\ge 0.50$, check OS thread priority (`MMCSS`/`AudioWorkgroups`/`RTKit`) and thermal throttling.
   - [ ] If clicks occur only at speech onset/offset, inspect Stage 5 downward expander threshold/release or model crossfade transitions.

3. **Isolate Spectral & Neural Artifacts (Musical Noise, Underwater Pumping, Tinny Highs)**
   - [ ] **Ringing / Spectral Leakage:** Check Stage 1 hygiene—confirm DC blocker, 70–85 Hz HPF, and pre-STFT declipping are active *before* Stage 2.
   - [ ] **Underwater / Over-Suppressed Consonants:** Check `WADA-SNR` calibration; verify `DeviceProfile` is not misclassifying a clean Category D studio mic as noisy Category A.
   - [ ] **Artificial / Swishy Highs (> 8 kHz):** Verify conditional `AP-BWE` is **off** for fullband mics (`effective_bandwidth >= 14 kHz`).
   - [ ] **Noise Pumping Between Words:** Verify Stage 4 Leveler is strictly **VAD-gated** and frozen during silence.

4. **Isolate Tonal & Dynamic Artifacts (Harsh "S", Boominess, Clipping)**
   - [ ] **Piercing Sibilance:** Confirm Stage 4 Adaptive De-Esser (5–9 kHz) executes **before** the Soft-Knee Compressor.
   - [ ] **Resonant Boom or Hollow Mids:** Confirm Stage 3 `ILTASS` EQ is strictly **clamped to $\pm 6\text{ dB}$** and uses minimum-phase biquads.
   - [ ] **Distortion in Downstream Apps:** Confirm Stage 5 4x oversampled True-Peak Limiter is active at **`-1.0 dBTP`**.

5. **Capture & Regression-Test Fix**
   - [ ] Save the offending raw + processed WAV pair as a regression test case and verify the fix with [benchmark-enhancement.md](benchmark-enhancement.md).

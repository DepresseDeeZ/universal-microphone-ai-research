# 5-Stage Adaptive Enhancement Pipeline

*Last Updated: 2026-12-18*

This document specifies the canonical signal-processing order for the Universal AI Microphone Enhancement Engine, explains why naive processing chains fail, and defines parameter profiles across four microphone hardware categories.

## 1. Critique of the Naive Pipeline

A common failure mode in amateur voice chains is chaining off-the-shelf plugins without accounting for neural model training domains, STFT framing, or sidechain dynamics:

1. **Missing Front-End Hygiene:** `[Verified Science]` Feeding DC offset, sub-sonic HVAC/desk rumble (< 70 Hz), or hard-clipped digital peaks directly into a neural STFT model causes spectral leakage across ERB/Bark bins and triggers ringing artifacts in deep-filtering layers.
2. **Static EQ Before AI Restoration:** `[Verified Science]` Boosting high frequencies ("air") or cutting mud *before* neural denoising shifts the spectral tilt out of the model's training distribution and amplifies the high-frequency noise floor, forcing the denoiser to suppress valid consonant energy.
3. **Serial Denoise + Dereverb Models:** `[Proven Implementation]` Running a neural denoiser followed by a separate neural dereverberation model doubles STFT framing/lookahead latency (often pushing total latency > 60 ms) and compounds phase-estimation errors ("musical noise").
4. **Compression Before De-Essing:** `[Verified Science]` Broadband compressors react disproportionately to high-energy sibilant bursts (5–9 kHz), ducking the vocal body right after an "S" or "T" and exaggerating harshness once the compressor releases.

## 2. Optimal 5-Stage Pipeline

```mermaid
flowchart LR
    In["Raw 48 kHz Frame"] --> S1["Stage 1: Front-End Hygiene (0-2 ms)"]
    S1 --> S2["Stage 2: Joint Neural Restoration (DF3/DF3-LL + Conditional AP-BWE)"]
    S2 --> S3["Stage 3: Calibrated Min-Phase EQ (±6 dB) + Dynamic EQ + Optional 4x Warmth"]
    S3 --> S4["Stage 4: Adaptive De-Esser -> Phase Rotator -> Soft-Knee Comp -> VAD Leveler"]
    S4 --> S5["Stage 5: 1.5:1 Downward Expander + 4x Oversampled True-Peak Limiter (-1.0 dBTP)"]
    S5 --> Out["Clean Virtual Mic Output"]
```

### Stage 1: Front-End Hygiene (0–2 ms)
`[Proven Implementation]` Deterministic, zero-lookahead pre-conditioning before any neural network:
- **DC Blocker:** 1st-order high-pass filter at 10–15 Hz.
- **Sub-Sonic High-Pass Filter:** 4th-order (24 dB/oct) Butterworth HPF at 70–85 Hz to remove desk thumps, plosive sub-energy, and HVAC rumble.
- **Mains Hum Notch (Conditional):** Narrow-Q (Q ≥ 12) IIR notch filters at 50/60 Hz and 2nd/3rd harmonics, activated only when the blind hum detector flags tonal mains interference.
- **Pre-STFT Declipping Guard:** Soft-cubic or `A-SPADE` sparse declipping (when rail-plateau clipping is detected) to reconstruct flattened peaks before STFT windowing.

### Stage 2: Joint Neural Restoration
`[Proven Implementation]` Single-pass joint noise + reverberation suppression, with conditional bandwidth extension:
- **Joint Denoise + Dereverb:** `DeepFilterNet3` (`df3`, 48 kHz) in Default Studio Call mode, or `DF3-LL` / `RNNoise v0.2` in Ultra-Low Latency mode (see [model-selection.md](model-selection.md)). Single-pass joint estimation avoids serial STFT latency penalties.
- **Conditional Causal Bandwidth Extension (`AP-BWE`):** Triggered **only** when the device calibrator detects band-limited input (effective bandwidth < 14 kHz, such as Bluetooth HFP CVSD/mSBC or bone-conduction VPU). Bypassed on fullband USB/XLR/MEMS mics to preserve authentic high-frequency timbre.
- **Optional Speaker Echo Suppression:** WebRTC `AEC3` (10 ms frames, 64-sample sub-blocks) runs immediately ahead of Stage 2 when speaker loopback is enabled.

### Stage 3: Calibrated Tonal & Dynamic Shaping
`[Engineering Recommendation]` Restores natural vocal balance *after* noise and reverb are removed:
- **Calibrated Minimum-Phase Parametric EQ:** Derived from the device's deviation against the Byrne et al. (1994) **ILTASS** reference curve. **Strictly clamped to ±6 dB** per band to prevent resonant ringing or re-inflating residual noise floors. Minimum-phase IIR biquads avoid pre-ringing latency.
- **Dynamic EQ:** Program-dependent attenuation targeting proximity-effect mud (150–300 Hz) and nasal/plastic headset resonances (2.5–4 kHz).
- **Optional 4x Oversampled Warmth:** Subtle asymmetric even-order harmonic saturation (`tanh` / soft-clipper at 4x oversampling to prevent aliasing) for thin MEMS or bone-conduction capsules.

### Stage 4: Vocal Dynamics & Leveling
`[Verified Science]` Controlled dynamic range without sibilance pumping or silence breathing:
1. **Adaptive De-Esser:** Split-band dynamic attenuation centered at 5–9 kHz *prior* to broadband compression.
2. **Optional Phase Rotator:** All-pass dispersion network to symmetrize asymmetric vocal waveforms (common in male voices and close-mic brassy capsules), allowing cleaner headroom before compression.
3. **Soft-Knee Compressor:** Gentle 2:1 to 3:1 ratio, 10–15 ms attack, 80–120 ms release, 4–6 dB soft knee.
4. **VAD-Gated Leveler:** Slow-acting loudness normalizer targeting **-16 LUFS** (streaming/recording) or **-18 LUFS** (voice comms), frozen during non-speech intervals via neural/energy VAD so background noise never pumps upward between sentences.

### Stage 5: Output Protection & Noise Floor Polish
`[Proven Implementation]`
- **Gentle Downward Expander:** `1.5:1` ratio with smooth 150 ms release below speech floor—reduces residual room/breath noise naturally without the abrupt "chop" of a hard noise gate.
- **4x Oversampled True-Peak Limiter:** Brickwall lookahead-free or sub-1 ms ISP (Inter-Sample Peak) limiter capped at **-1.0 dBTP** (ITU-R BS.1770) to guarantee zero downstream codec clipping in Opus/AAC/Discord/Zoom.

## 3. Hardware Category Profiles

`[Engineering Recommendation]` Calibration maps every detected microphone into one of four baseline profiles:

| Parameter / Stage | Category A: Laptop / Webcam MEMS | Category B: Bluetooth HFP / VPU | Category C: Budget Wired / USB / Gaming | Category D: Pro Studio (XLR / LDC / Dynamic) |
| :--- | :--- | :--- | :--- | :--- |
| **Typical Issues** | Far-field low DRR, fan noise, thin bass, 20–30 dBA self-noise | 8/16 kHz HFP ceiling, VPU 4 kHz tissue LPF, codec artifacts | Proximity boominess or nasal mids, 50/60 Hz hum, ADC clipping | High SNR (4–15 dBA self-noise), room reflections if untreated |
| **Stage 1 (Hygiene)** | 80 Hz HPF; aggressive fan/hum check | 85 Hz HPF; codec-click guard | 75 Hz HPF; hum notch + declipper armed | 70 Hz HPF (optional bypass); minimal intervention |
| **Stage 2 (Neural)** | `DF3` (strong denoise + dereverb); `AP-BWE` off | `DF3` + **Mandatory Causal `AP-BWE`** | `DF3` (moderate denoise/dereverb); `AP-BWE` off | `DF3` light attenuation limit (or bypass if SNR > 30 dB) |
| **Stage 3 (Tonal)** | +3 to +5 dB warmth (150–250 Hz), tame 3 kHz harshness | Reconstruct body + presence; 4x warmth enabled | Dynamic cut 180–280 Hz / 3 kHz; ±6 dB ILTASS match | Bypass or subtle ±2 dB tonal polish |
| **Stage 4 (Dynamics)** | 2.5:1 comp, -18 LUFS VAD leveler | 3:1 comp, de-ess reconstructed highs, -18 LUFS | Phase rotator + 2.5:1 comp, -18/-16 LUFS | 2:1 gentle comp, de-esser, -16 LUFS |
| **Stage 5 (Output)** | 1.5:1 expander, -1.0 dBTP limiter | 1.5:1 expander, -1.0 dBTP limiter | 1.5:1 expander, -1.0 dBTP limiter | Expander optional/off, -1.0 dBTP limiter |

## 4. Cross-References
- **System Design:** [system-design.md](system-design.md)
- **Device Calibration:** [device-calibration.md](device-calibration.md)
- **Model Selection:** [model-selection.md](model-selection.md)
- **Glossary:** [../REFERENCES/glossary.md](../REFERENCES/glossary.md)

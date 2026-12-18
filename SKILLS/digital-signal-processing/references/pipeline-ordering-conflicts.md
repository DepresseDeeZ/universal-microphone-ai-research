# Pipeline Ordering Conflicts & Hardware Profiles

## 1. Why Naive Processing Chains Fail

1. **Missing Front-End Hygiene:** Feeding DC offset, sub-sonic HVAC/desk rumble (<70 Hz), or hard-clipped digital peaks directly into a neural STFT model causes spectral leakage across ERB/Bark bins and triggers ringing artifacts in deep-filtering layers.
2. **Static EQ Before AI Restoration:** Boosting high frequencies ("air") or cutting mud *before* neural denoising shifts the spectral tilt out of the model's training distribution and amplifies the high-frequency noise floor, forcing the denoiser to suppress valid consonant energy.
3. **Serial Denoise + Dereverb Models:** Running a neural denoiser followed by a separate neural dereverberation model doubles STFT framing/lookahead latency (often pushing total latency >60 ms) and compounds phase-estimation errors ("musical noise").
4. **Compression Before De-Essing:** Broadband compressors react disproportionately to high-energy sibilant bursts (5–9 kHz), ducking the vocal body right after an "S" or "T" and exaggerating harshness once the compressor releases.

## 2. Hardware Category Parameter Profiles

| Parameter / Stage | Category A: Laptop / Webcam MEMS | Category B: Bluetooth HFP / VPU | Category C: Budget Wired / USB / Gaming | Category D: Pro Studio (XLR / LDC / Dynamic) |
| :--- | :--- | :--- | :--- | :--- |
| **Typical Issues** | Far-field low DRR, fan noise, thin bass, 20–30 dBA self-noise | 8/16 kHz HFP ceiling, VPU 4 kHz tissue LPF, codec artifacts | Proximity boominess or nasal mids, 50/60 Hz hum, ADC clipping | High SNR (4–15 dBA self-noise), room reflections if untreated |
| **Stage 1 (Hygiene)** | 80 Hz HPF; aggressive fan/hum check | 85 Hz HPF; codec-click guard | 75 Hz HPF; hum notch + declipper armed | 70 Hz HPF (optional bypass); minimal intervention |
| **Stage 2 (Neural)** | `DF3` (strong denoise + dereverb); `AP-BWE` off | `DF3` + **Mandatory Causal `AP-BWE`** | `DF3` (moderate denoise/dereverb); `AP-BWE` off | `DF3` light attenuation limit (or bypass if SNR > 30 dB) |
| **Stage 3 (Tonal)** | +3 to +5 dB warmth (150–250 Hz), tame 3 kHz harshness | Reconstruct body + presence; 4× warmth enabled | Dynamic cut 180–280 Hz / 3 kHz; ±6 dB ILTASS match | Bypass or subtle ±2 dB tonal polish |
| **Stage 4 (Dynamics)** | 2.5:1 comp, -18 LUFS VAD leveler | 3:1 comp, de-ess reconstructed highs, -18 LUFS | Phase rotator + 2.5:1 comp, -18/-16 LUFS | 2:1 gentle comp, de-esser, -16 LUFS |
| **Stage 5 (Output)** | 1.5:1 expander, -1.0 dBTP limiter | 1.5:1 expander, -1.0 dBTP limiter | 1.5:1 expander, -1.0 dBTP limiter | Expander optional/off, -1.0 dBTP limiter |

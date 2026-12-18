# 20-Technique DSP Matrix & Core Algorithms

## 1. Complete 20-Technique DSP Reference Matrix

| # | Technique | Primary Purpose | Typical Parameters / Standard | Latency | CPU Cost |
| :- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Parametric & Graphic EQ (PEQ / GEQ)** | Correct mic frequency response, proximity boom, nasal resonance | 4–10 biquad bands; HPF @ 75–90 Hz (12–24 dB/oct) | 0 ms (IIR min-phase) | Negligible |
| 2 | **Dynamic EQ** | Attenuate resonances/mud only when triggered | 2–4 bands, threshold -30 to -18 dBFS, Q 2–6 | 0 ms (IIR) | Very Low |
| 3 | **Multiband Compression** | Independent dynamic control of lows, mids, highs | 3–4 Linkwitz-Riley crossover bands; 2:1–4:1 ratio | 0–5 ms | Low |
| 4 | **Single-Band Compression** | Tame vocal dynamic range for consistent presence | Ratio 2.5:1–4:1, Attack 5–15 ms, Release 60–150 ms | 0 ms (or 2–5 ms lookahead) | Negligible |
| 5 | **True-Peak Limiter** | Prevent inter-sample clipping at 0 dBFS | Ceiling **-1.0 dBTP**, 4× oversampling, 1–5 ms lookahead | 1–5 ms | Low |
| 6 | **De-esser** | Tame harsh sibilance (4.5–9 kHz) | Split-band / dynamic notch, 5–8 kHz center, 3–6 dB GR | 0 ms | Negligible |
| 7 | **Expander / Noise Gate** | Attenuate floor noise during speech pauses | Expander 1.5:1–3:1 (smoother than hard gate), hysteresis 4–6 dB | 0–2 ms | Negligible |
| 8 | **AGC / AGC2 (WebRTC)** | Automatic gain leveling across varying mic distances | Adaptive digital gain + speech-level estimator (WebRTC APM) | 10 ms frame | Very Low |
| 9 | **LUFS Loudness Normalization** | Broadcast-consistent speech loudness | **ITU-R BS.1770-4**; target **-16 to -14 LUFS** (streaming) / **-23 to -24 LUFS** (broadcast) | Short-term window | Low |
| 10 | **Harmonic Saturation (4× Oversampled)** | Add perceived warmth/density to thin ECMs | Soft-clip (`tanh`/asymmetric tube) with **4× oversampling** | <1 ms | Low |
| 11 | **Spectral Tilt Correction** | Match mic brightness to target speech curve (Byrne 1994 LTASS) | ±3–6 dB/oct shelf or FIR tilt | 0–2 ms | Negligible |
| 12 | **Transient Shaper** | Soften harsh plosive/click attacks or restore dull consonants | Attack/sustain envelope follower | 0–2 ms | Negligible |
| 13 | **Phase Rotator** | Symmetrize asymmetric vocal waveforms before limiting | Cascaded all-pass filters (no audible phase smear) | 0 ms | Negligible |
| 14 | **WPE Dereverberation (`nara_wpe`)** | Suppress late reverberant tails without musical noise | Multi-tap linear prediction (`nara_wpe`, MIT); block-online | 10–32 ms | Low–Mod |
| 15 | **Plosive / Pop Tamer** | Suppress sub-120 Hz wind bursts on P/B/T consonants | Dynamic HPF or fast low-band detector (60–150 Hz) | 0–2 ms | Negligible |
| 16 | **Wind Noise Reduction** | Attenuate turbulent low-frequency buffeting | Adaptive HPF (150–300 Hz) + coherence detector | 0–10 ms | Very Low |
| 17 | **50/60 Hz Mains Hum Notch** | Remove AC ground-loop hum + harmonics (100/120, 150/180 Hz) | High-Q ($Q \ge 20$) adaptive IIR notch bank | 0 ms | Negligible |
| 18 | **Click / Pop Repair** | Remove impulse glitches, mouth clicks, USB dropouts | Median/AR-prediction detector + short interpolation | 2–5 ms | Low |
| 19 | **Declipping (A-SPADE / Janssen)** | Reconstruct flat-topped clipped waveform peaks | Sparse optimization (**A-SPADE**, MIT) or AR **Janssen** | Block-based (10–32 ms) | Moderate |
| 20 | **Acoustic Echo Cancellation (WebRTC AEC3)** | Cancel far-end speaker playback leaking into mic | Multi-band adaptive NLMS + residual echo suppressor (BSD-3) | 10 ms frame | Low |

## 2. Key Classical Algorithms & Implementation Notes

### Noise & SNR Estimation (Pre-AI Conditioning)
- **Minimum Statistics (Martin 2001)** and **IMCRA (Cohen 2003):** Track noise Power Spectral Density (PSD) without an explicit Voice Activity Detector (VAD), providing robust real-time noise floor estimates.
- **WADA-SNR (Kim & Stern 2008):** Estimates SNR from waveform amplitude distribution kurtosis, useful for blind input quality profiling.

### Declipping: A-SPADE & Janssen
- **A-SPADE** (*Analysis Sparse Audio Declipper*, `spade-declipping`, MIT): Enforces sparsity in a Gabor/STFT frame while constraining unclipped samples to remain exact and clipped samples to exceed the clipping threshold.
- **Janssen:** Models short audio segments as autoregressive (AR) processes, solving for missing clipped samples via linear prediction. Both must run **before** any EQ or neural denoiser, because EQ phase shifts smear clipped flat-tops.

### Harmonic Saturation, Phase Rotation & 4× Oversampling
- **Nonlinear waveshaping** (`tanh` or asymmetric tube curves) generates harmonics above Nyquist ($f_s / 2$), which fold back as inharmonic aliasing. Running **4× oversampling** (192 kHz internal for 48 kHz I/O) with anti-aliasing filters keeps saturation clean.
- **2nd-order all-pass phase rotator** (~200–400 Hz) disperses asymmetric vocal peak waveforms without altering magnitude response, reclaiming 1–3 dB of peak headroom before Stage 4/5 compression and limiting.
- **Hum notch $Q$:** Use $Q = 12\text{–}20$ ($Q \ge 12$) for 50/60 Hz + harmonics so mains buzz is excised without hollowing adjacent bass fundamentals.

### WebRTC APM (AEC3, NS, AGC2)
Production-hardened C++ under `BSD-3-Clause` + Google `PATENTS` grant. Operates on **10 ms** frames across 8–48 kHz with ultra-low CPU overhead.

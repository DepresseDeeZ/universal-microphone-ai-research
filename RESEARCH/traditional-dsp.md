# Traditional Digital Signal Processing (DSP) Reference

*Last Verified: 2026-12-18*

> **Role in a Hybrid Pipeline:** Classical DSP handles linear, deterministic, and sample-accurate operations (filtering, dynamics, loudness, echo cancellation, clipping repair) at **<1% CPU** and **zero hallucination risk**, freeing neural networks to focus strictly on non-stationary noise, dereverberation, and bandwidth extension.

---

## 1. Complete 20-Technique DSP Reference Matrix `[Proven Implementation]`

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
| 9 | **LUFS Loudness Normalization** | Broadcast-consistent speech loudness | **ITU-R BS.1770-4** integrated/short-term; target **-16 to -14 LUFS** (streaming) / **-23 to -24 LUFS** (broadcast) | Short-term window | Low |
| 10 | **Harmonic Saturation (4× Oversampled)** | Add perceived warmth/density to thin ECMs | Soft-clip (`tanh`/asymmetric tube) with **4× oversampling** to prevent aliasing | <1 ms | Low |
| 11 | **Spectral Tilt Correction** | Match mic brightness to target speech curve (Byrne 1994 LTASS) | ±3–6 dB/oct shelf or FIR tilt | 0–2 ms | Negligible |
| 12 | **Transient Shaper** | Soften harsh plosive/click attacks or restore dull consonants | Attack/sustain envelope follower | 0–2 ms | Negligible |
| 13 | **Phase Rotator** | Symmetrize asymmetric vocal waveforms before limiting | Cascaded all-pass filters (no audible phase smear) | 0 ms | Negligible |
| 14 | **WPE Dereverberation (`nara_wpe`)** | Suppress late reverberant tails without musical noise | Multi-tap linear prediction (`nara_wpe`, MIT); frame/block-online | 10–32 ms | Low–Mod |
| 15 | **Plosive / Pop Tamer** | Suppress sub-120 Hz wind bursts on P/B/T consonants | Dynamic HPF or fast low-band detector (60–150 Hz) | 0–2 ms | Negligible |
| 16 | **Wind Noise Reduction** | Attenuate turbulent low-frequency buffeting | Adaptive HPF (150–300 Hz) + coherence detector | 0–10 ms | Very Low |
| 17 | **50/60 Hz Mains Hum Notch** | Remove AC ground-loop hum + harmonics (100/120, 150/180 Hz) | High-Q ($Q \ge 20$) adaptive IIR notch bank | 0 ms | Negligible |
| 18 | **Click / Pop Repair** | Remove impulse glitches, mouth clicks, USB buffer dropouts | Median/AR-prediction detector + short interpolation | 2–5 ms | Low |
| 19 | **Declipping (A-SPADE / Janssen)** | Reconstruct flat-topped clipped waveform peaks | Sparse optimization (**A-SPADE**, `spade-declipping` MIT) or AR **Janssen** interpolation | Block-based (10–32 ms) | Moderate |
| 20 | **Acoustic Echo Cancellation (WebRTC AEC3)** | Cancel far-end speaker playback leaking into mic | Multi-band adaptive NLMS + residual echo suppressor (**WebRTC APM**, BSD-3) | 10 ms frame | Low |

---

## 2. Key Classical Algorithms & Implementation Notes `[Proven Implementation]`

### 2.1 Noise & SNR Estimation (Pre-AI Conditioning)
- **Minimum Statistics (Martin 2001)** and **IMCRA (Cohen 2003)** track noise PSD without an explicit Voice Activity Detector (VAD), providing robust real-time noise floor estimates.
- **WADA-SNR (Kim & Stern 2008)** estimates SNR from waveform amplitude distribution kurtosis, useful for blind input quality profiling.

### 2.2 Declipping: A-SPADE & Janssen
- **A-SPADE** (*Analysis Sparse Audio Declipper*, `spade-declipping`, MIT) enforces sparsity in a Gabor/STFT frame while constraining unclipped samples to remain exact and clipped samples to exceed the clipping threshold.
- **Janssen** models short audio segments as autoregressive (AR) processes, solving for missing clipped samples via linear prediction. Both are block-based and should run **before** any EQ or neural denoiser, because EQ phase shifts smear clipped flat-tops and hide clipping boundaries.

### 2.3 Harmonic Saturation & Oversampling
- Nonlinear waveshaping generates harmonics above Nyquist ($f_s / 2$), which fold back as inharmonic aliasing. Running **4× oversampling** (192 kHz internal for 48 kHz I/O) with linear/minimum-phase anti-aliasing filters keeps saturation clean.

### 2.4 WebRTC APM (AEC3, NS, AGC2)
- Production-hardened C++ implementation under `BSD-3-Clause` + Google `PATENTS` grant ([Licenses](../REFERENCES/licenses.md)). Operates on **10 ms** frames across 8–48 kHz with ultra-low CPU overhead.

---

## 3. Recommended DSP Ordering `[Engineering Recommendation]`

1. **Input Conditioning (Pre-AI):** DC-offset removal $\rightarrow$ Click/Pop & Declipping (if clipping detected) $\rightarrow$ Adaptive 50/60 Hz Hum Notch $\rightarrow$ WebRTC AEC3 (if far-end reference is active) $\rightarrow$ Sub-sonic HPF (75–80 Hz).
2. **Neural Core:** Real-time denoising / dereverberation (and BWE if band-limited).
3. **Post-AI Broadcast Polish:** Corrective/Dynamic EQ $\rightarrow$ De-esser $\rightarrow$ Gentle Compressor (2.5:1–3:1) $\rightarrow$ Optional 4×-oversampled subtle warmth saturation $\rightarrow$ True-Peak Limiter (-1.0 dBTP) + ITU-R BS.1770 LUFS target leveling.

---

*Cross-References:* [Audio Processing Fundamentals](./audio-processing-fundamentals.md) | [AI Audio Enhancement](./ai-audio-enhancement.md) | [Open-Source Projects](../REFERENCES/github-projects.md)

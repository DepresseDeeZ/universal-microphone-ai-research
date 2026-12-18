# Training, Fine-Tuning & Differentiable DSP (`dasp-pytorch`)

*Last Verified: 2026-12-18*

---

## 1. Hybrid DSP + Neural Architecture (ADR-001 & ADR-004)

Never use a neural network for deterministic tasks that classical DSP solves at near-zero CPU with formal guarantees:
- **Deterministic DSP handles:** DC offset removal (HPF 20–30 Hz), sub-sonic rumble (80 Hz HPF), 50/60 Hz hum notches, calibrated min-phase EQ (±6 dB clamped), de-essing, phase rotation, soft-knee compression, VAD leveling, and `-1.0 dBTP` true-peak limiting.
- **Neural models handle:** Non-stationary noise suppression, dereverberation (`DeepFilterNet3`, `DF3-LL`, `RNNoise v0.2`), and conditional bandwidth extension (`AP-BWE` when `effective_bandwidth < 14 kHz`).
- **Why no generative vocoders in live calls:** Diffusion/CFM models (`AudioSR`, `SGMSE+`, `Resemble Enhance`) require 30–100+ NFEs, non-causal context, and can hallucinate consonant phonemes ("t"/"s" swaps) in real-time conversation.

---

## 2. Differentiable DSP: `dasp-pytorch` vs. `DeepAFx-ST`

- **Use `dasp-pytorch` (`Apache-2.0`, `GREEN`):** `https://github.com/csteinmetz1/dasp-pytorch` provides differentiable biquad EQ, compressors, noise gates, and algorithmic reverb in PyTorch.
- **Never use `DeepAFx-ST` (`Adobe Research Non-Commercial`, `RED`):** Licensing trap. Re-implement any neural-controlled EQ/dynamics training loop on top of `dasp-pytorch`.

### Safe Parameterization Rules for Neural-Controlled DDSP
1. **Constrain predictor heads with bounded activations:**
   - Biquad gain: `6.0 * torch.tanh(raw_gain)` (clamps tonal correction to `±6 dB` so an out-of-distribution mic never triggers +24 dB resonant howling).
   - Center frequency: `f_min * (f_max / f_min) ** torch.sigmoid(raw_freq)` (log-spaced positivity).
   - Q factor: `0.5 + 4.5 * torch.sigmoid(raw_q)` (prevents unstable ultra-narrow `Q -> infinity` poles).
2. **Smooth frame-to-frame parameters:** Apply exponential moving average (EMA) or 20 ms linear ramp interpolation on predicted DSP coefficients so rapid frame changes do not cause zipper noise.
3. **Preserve stability in biquad IIR:** Compute biquad coefficients using RBJ Audio EQ Cookbook formulas in `FP32` (never `FP16` for recursive IIR poles).

---

## 3. Data Augmentation & Loss Functions (URGENT-Aligned)

To avoid overfitting to clean 16 kHz VoiceBank+DEMAND, train and fine-tune against the **7 URGENT distortion families** (`Apache-2.0`):
1. **Additive noise:** Non-stationary (keyboard, babble, dishes, HVAC fan) at SNR `[-5 dB, +25 dB]`.
2. **Reverberation:** Room impulse responses (RIRs) with $RT_{60} \in [0.2\text{ s}, 1.2\text{ s}]$.
3. **Clipping:** Hard/soft peak clipping (budget USB/ECM mics).
4. **Bandwidth limitation:** 4 kHz VPU, 8 kHz BT CVSD, 16 kHz BT mSBC low-pass + resampling.
5. **Codec artifacts:** Opus, AAC, SBC, and mSBC encode/decode roundtrips.
6. **Packet loss:** Random 10–40 ms burst dropouts.
7. **Wind / mic handling:** Low-frequency `< 200 Hz` high-energy transients.

### Composite Loss Design
- **Multi-Resolution STFT Loss (magnitude + log-magnitude):** Captures both fine harmonic structure (large FFT `2048`) and transient consonants (small FFT `256`/`512`).
- **Complex / Phase-Aware Loss:** Compress complex spectra $S_c = |S|^{0.3} \cdot e^{j\theta}$ before L1/L2 loss to preserve vocal timbre without over-weighting high-energy vowels.
- **BWE Guard:** When training `AP-BWE` or phase-regenerating heads, **do not** rely on raw waveform `SI-SDR` alone—pair multi-resolution spectral loss with Log-Spectral Distance (LSD) and adversarial/perceptual losses so the model does not collapse high-frequency phase to zero.

# Blind Acoustic Estimators & Reference Curves

Technical reference for the deterministic estimators used in the 7-second guided calibration and passive continuous fallback.

## 1. Byrne et al. (1994) International LTASS Reference

The Long-Term Average Speech Spectrum (LTASS) across 12 languages exhibits a consistent spectral envelope:
- **Low Plateau ($\le 500\text{ Hz}$):** Relatively flat energy between `100 Hz` and `500 Hz` (with fundamental pitch peak around `120–220 Hz`).
- **High-Frequency Roll-Off ($> 500\text{ Hz}$):** Smooth roll-off of roughly `3–9 dB/octave` above `500 Hz` up to `8–10 kHz`.

### Minimum-Phase EQ Derivation & Clamping
1. Compute the speaker's 1/3-octave smoothed speech spectrum over VAD-active frames.
2. Subtract the Byrne ILTASS reference (aligned to overall speech RMS in the `500 Hz – 2 kHz` anchor band).
3. Invert the smoothed difference to obtain target EQ gains, **strictly clamped to $[-6.0, +6.0]\text{ dB}$** per band.
4. Realize as minimum-phase IIR biquads (zero linear-phase pre-ringing latency) and slew at $\le 0.5\text{ dB/s}$ during passive updates.

---

## 2. `WADA-SNR` (Kim & Stern, 2008)

*Waveform Amplitude Distribution Analysis* estimates global SNR without a separate noise-only segment:
- Models clean speech amplitude $s$ with a Gamma distribution ($\alpha \approx 0.4$) and additive background noise $n$ as zero-mean Gaussian.
- Computes the empirical statistic $G(z) = \ln(E[|z|]) - E[\ln(|z|)]$ on normalized non-silent frames and maps $G(z)$ via a lookup/polynomial curve to $\text{SNR}_{\text{dB}} \in [-5, 30]\text{ dB}$.
- **Pipeline Usage:** Scales neural attenuation floor/aggressiveness in Stage 2 (`DF3` attenuation limit) and gates bypass for Category D studio mics when $\text{SNR} > 30\text{ dB}$.

---

## 3. `IMCRA` Noise PSD (Cohen, 2003)

*Improved Minima Controlled Recursive Averaging* tracks non-stationary noise floors per STFT subband:
- Uses two-pass smoothing and minimum tracking across a sliding window (~1.5 s) with speech-presence probability weighting.
- Prevents speech energy from leaking into the noise PSD estimate while adapting to laptop fan spin-ups.

---

## 4. Clipping Plateau & Excess Kurtosis

Hard ADC/capsule saturation flattens waveform peaks at $\pm 1.0$ FS:
- **Consecutive Rail-Plateau Detector:** Flags clipping when $\ge 3$ consecutive samples satisfy $|x[n]| \ge 0.99$ FS.
- **Excess Kurtosis ($\gamma_2$):**
  $$\gamma_2 = \frac{\frac{1}{N}\sum_{n=0}^{N-1}(x[n] - \mu)^4}{\left(\frac{1}{N}\sum_{n=0}^{N-1}(x[n] - \mu)^2\right)^2} - 3$$
  Clean conversational speech is strongly leptokurtic ($\gamma_2 > 2$, often $4\text{–}12$ due to pauses and consonant transients). Heavy hard-clipping compresses peak tails and drives $\gamma_2$ toward $0$ or negative values.

---

## 5. Goertzel Mains Hum Detector (50 Hz vs. 60 Hz)

To detect unshielded analog/ECM mains hum without a full high-resolution FFT:
- Evaluate single-bin Goertzel power at `50 Hz`, `60 Hz`, `100 Hz`, `120 Hz`, `150 Hz`, and `180 Hz` over a $\ge 1\text{ s}$ silence/low-energy window (frequency resolution $\le 1\text{ Hz}$).
- Compare `50 Hz` vs. `60 Hz` fundamental + harmonic power against adjacent sidebands (`45/55 Hz` or `55/65 Hz`).
- Arm Stage 1 narrow-Q ($Q \ge 12$) IIR notches **only** when tonal SNR exceeds `+10 dB` over adjacent bins.

---

## 6. Effective Bandwidth & `AP-BWE` Gating

Measure energy roll-off in `3.8–7.5 kHz`, `7.5–14 kHz`, and `14–20 kHz` relative to the `500 Hz – 2 kHz` speech anchor:
- **$< 3.8\text{ kHz}$ ceiling:** Classic HFP CVSD (`8 kHz`) or bone-conduction VPU → **Enable `AP-BWE`**.
- **`3.8–7.5 kHz` ceiling:** Classic HFP mSBC (`16 kHz`) → **Enable `AP-BWE`**.
- **$\ge 14\text{ kHz}$ active energy:** Fullband USB/XLR/MEMS/LE Audio → **Bypass `AP-BWE`** to preserve authentic timbre.

# 9-Stage Capture Pipeline & Physical Limits

## 1. The 9-Stage Acoustic-to-Digital Capture Pipeline

Before DSP or neural inference executes, voice traverses nine physical and digital stages:

1. **Vocal Source & Mouth Radiation:** Directivity and spectral tilt vary with talker distance (proximity effect boosts bass below ~200 Hz on directional mics within <15 cm).
2. **Room Acoustics (RIR Convolution):** The room acts as a linear time-varying filter $h(t)$ (early reflections + late diffuse reverberation $RT_{60}$) plus additive ambient noise $n(t)$:
   $$y(t) = s(t) * h(t) + n(t)$$
3. **Transducer Mechano-Acoustic Conversion:** Diaphragm mass, compliance, and polar-pattern ports shape frequency response and off-axis rejection.
4. **Impedance Converter (ECM JFET / Preamp):** Introduces JFET $1/f$ noise, Johnson-Nyquist thermal noise ($-130.8\text{ to }-131\text{ dBu}$ for $150\,\Omega$ @ $293\,\text{K}$, $20\,\text{kHz}$), and nonlinear THD at high SPL.
5. **Analog Gain & Anti-Aliasing Filter:** Insufficient gain buries speech in ADC quantization noise; excessive gain causes hard analog clipping.
6. **Analog-to-Digital Conversion (ADC):** Quantizes amplitude to $N$ bits at sample rate $f_s$. Ideal uniform quantization SNR is:
   $$\text{SNR}_{\text{ideal}} = 6.02N + 1.76\text{ dB}$$
   *(16-bit $\approx 98.08\text{ dB}$; 24-bit $\approx 146.24\text{ dB}$ theoretical, capped by analog thermal noise to ~90–120 dB).*
7. **Wireless / Bus Transport (Optional):** Bluetooth HFP (CVSD 8 kHz / mSBC 16 kHz) or 2.4 GHz wireless codecs compress and band-limit the digital stream.
8. **OS Audio Graph & Resampling:** Windows WASAPI / macOS Core Audio / Linux PipeWire mix, resample (e.g., 44.1 kHz $\leftrightarrow$ 48 kHz), and apply OS-level APOs.
9. **Application / Virtual Mic Capture:** The consumer (Zoom, Discord, OBS, DAW) receives buffered PCM frames (typically 10 ms or 20 ms at 48 kHz).

## 2. Information-Theoretic & Acoustic Limits

### Room Impulse Response (RIR) Non-Invertibility
- **Neely & Allen (1979):** A single-channel Room Impulse Response $H(z)$ is **non-minimum-phase** in almost all real rooms—its zeros lie outside the unit circle in the $z$-plane.
- A naive single-channel inverse filter $1/H(z)$ is **unstable** (poles outside the unit circle) or **non-causal** with infinite pre-ringing.
- Exact acoustic inversion requires **multi-microphone** spatial diversity, such as **MINT** (*Multiple-Input/Output Inverse Theorem*, Kaneda & Ohga 1987 / Miyoshi & Kaneda 1988), using $M \ge 2$ microphones with no common zeros.
- Single-channel dereverberation must rely on statistical late-reverb suppression (WPE) or neural estimation.

### Shannon-Hartley Channel Capacity
Under additive white Gaussian noise, the maximum information rate $C$ (bits/s) of a microphone channel with bandwidth $B$ (Hz) and signal-to-noise ratio $S/N$ is:
$$C = B \log_2\left(1 + \frac{S}{N}\right)$$
When $S/N \ll 1$ or $B$ is truncated (e.g., 8 kHz BT CVSD where $B \le 4\text{ kHz}$), lost phonetic information **does not exist in the waveform**. Algorithms that restore frequencies above $B$ perform **generative synthesis** from learned speech priors.

### JFET Noise & Hard Clipping
- **ECM JFET Noise:** Budget electret capsules exhibit $1/f$ flicker noise below 200 Hz, white thermal noise above 1 kHz, and asymmetric second-harmonic distortion at high acoustic pressure.
- **Hard Clipping:** When $|x(t)| \ge A_{\max}$, the waveform is flat-topped, creating odd-order harmonic aliasing across the spectrum. Clipped peaks can only be *interpolated* (A-SPADE, Janssen, or neural inpainting), never uniquely recovered.

## 3. Recoverability Classification

| Degradation | Category | Mathematical / Physical Reality |
| :--- | :--- | :--- |
| **Linear Frequency Tilt / Boxiness** | Physically Recoverable (within SNR) | Invertible via minimum-phase EQ, limited by boosted noise floor |
| **50/60 Hz Mains Hum & Harmonics** | Physically Recoverable | Narrowband stationary sinusoids; removable via adaptive high-Q notch filters |
| **Steady Stationary Noise** (fan, HVAC) | Statistical Recovery | Spectral subtraction / Wiener / neural masking up to SNR limit |
| **Late Diffuse Reverberation** | Statistical / Neural | WPE / neural dereverb suppresses late tails; exact 1-ch inversion impossible |
| **Clipped Peaks** | Partial Interpolation | Sparse AR (Janssen / A-SPADE) or neural declippers reconstruct plausible peaks |
| **Missing Bandwidth** (BT 8/16 kHz, VPU) | Generative Priors Only | Zero energy above cutoff; neural BWE synthesizes plausible harmonics |
| **Completely Masked Speech** ($S/N \ll 0\text{ dB}$) | Impossible (Hallucination Risk) | Exceeds Shannon-Hartley capacity; generative models may hallucinate phonemes |

## 4. Real-Time Latency & Frame-Budget Math

- **STFT Framing:** A 20 ms window with 10 ms hop introduces **10 ms** framing latency (+ 10 ms overlap-add lookahead = **20 ms**).
- **Real-Time Factor ($\text{RTF}$):**
  $$\text{RTF} = \frac{t_{\text{compute}}}{t_{\text{audio}}}$$
  Keep $\text{RTF} < 0.25$ (ideally $\le 0.10$) with **zero heap allocations, zero locks, and zero blocking I/O** on the audio callback thread.

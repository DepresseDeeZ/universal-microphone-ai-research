---
name: digital-signal-processing
description: "Use when designing, ordering, or debugging deterministic DSP stages (DC blocker, HPF, 50/60 Hz hum notch, declipping, WebRTC AEC3/AGC2, EQ, de-essing, compression, 4x oversampled saturation, true-peak limiting, ITU-R BS.1770 LUFS) around neural speech enhancement."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Digital Signal Processing for Hybrid Voice Pipelines

Classical DSP handles linear, deterministic, and sample-accurate operations at **<1% CPU** and **zero hallucination risk**, freeing neural networks to focus strictly on non-stationary noise, dereverberation, and conditional bandwidth extension.

## Canonical 5-Stage Processing Order

Never chain DSP plugins in arbitrary DAW order around a neural denoiser. Follow the 5-stage sequence below (full conflict analysis in [pipeline-ordering-conflicts.md](references/pipeline-ordering-conflicts.md)):

1. **Stage 1 — Front-End Hygiene (0–2 ms, Pre-AI):**
   `DC Blocker (10–15 Hz)` $\rightarrow$ `Pre-STFT Declipper (A-SPADE / Janssen, if clipped)` $\rightarrow$ `Adaptive 50/60 Hz Hum Notch (Q >= 12)` $\rightarrow$ `WebRTC AEC3 (10 ms, if loopback active)` $\rightarrow$ `4th-Order Butterworth HPF (70–85 Hz)`.
2. **Stage 2 — Joint Neural Core:**
   Single-pass `DeepFilterNet3` (`DF3` / `DF3-LL`) or `RNNoise v0.2` + conditional causal `AP-BWE` (only when effective bandwidth `< 14 kHz`).
3. **Stage 3 — Calibrated Tonal Shaping (Post-AI):**
   `Minimum-Phase Parametric EQ` (strictly clamped to **±6 dB** against Byrne 1994 ILTASS) $\rightarrow$ `Dynamic EQ` (150–300 Hz mud, 2.5–4 kHz nasal) $\rightarrow$ `Optional 4x-Oversampled Soft Saturation`.
4. **Stage 4 — Vocal Dynamics & Leveling:**
   `Split-Band Adaptive De-Esser (5–9 kHz)` $\rightarrow$ `Optional All-Pass Phase Rotator` $\rightarrow$ `Soft-Knee Compressor (2:1–3:1)` $\rightarrow$ `VAD-Gated LUFS Leveler (-16 to -18 LUFS)`.
5. **Stage 5 — Output Protection:**
   `1.5:1 Downward Expander (150 ms release)` $\rightarrow$ `4x-Oversampled True-Peak Limiter (-1.0 dBTP, ITU-R BS.1770-4)`.

## Critical Ordering Rules

| Rule | Why Violating It Breaks Audio |
| :--- | :--- |
| **Declip BEFORE EQ / STFT** | EQ phase shifts smear flat-topped clipping plateaus and hide clipping boundaries from A-SPADE / Janssen. |
| **HPF & Hum Notch BEFORE Neural** | Sub-70 Hz rumble and 50/60 Hz tones leak across ERB/Bark STFT bins and confuse neural spectral masks. |
| **EQ AFTER Neural Denoiser** | Pre-AI high-shelf boosts shift spectral tilt out of the model's training distribution and inflate the noise floor. |
| **De-Esser BEFORE Compressor** | Broadband compressors duck vocal body after loud `s`/`t` bursts, exaggerating harshness on release. |
| **4x Oversampling on Nonlinearities** | Waveshaping (`tanh`) and brickwall limiting generate harmonics above $f_s/2$ that fold back as aliasing. |

## Core Formulas & Standards

- **True-Peak & Loudness:** Target **-16 to -14 LUFS** (streaming/recording) or **-18 LUFS** (voice comms) per **ITU-R BS.1770-4** (broadcast: -23 to -24 LUFS), with **-1.0 dBTP** ceiling (4× oversampled) to prevent Opus/AAC inter-sample clipping.
- **2nd-Order Biquad (Direct Form II Transposed):**
  $$y[n] = b_0 x[n] + z_1[n-1], \quad z_1[n] = b_1 x[n] - a_1 y[n] + z_2[n-1], \quad z_2[n] = b_2 x[n] - a_2 y[n]$$
- **Full 20-Technique Matrix & Estimators:** See [dsp-algorithms-and-formulas.md](references/dsp-algorithms-and-formulas.md) for Minimum Statistics, IMCRA, WADA-SNR, WPE (`nara_wpe`), and A-SPADE details.

## Runnable Example: Stage 1 Hygiene + Stage 5 Oversampled Limiter (Python)

This zero-allocation-style block processor implements a 1st-order DC blocker, cascaded 4th-order (24 dB/oct) Butterworth HPF at 80 Hz, and a 4×-oversampled `tanh` + `-1.0 dBTP` soft-knee limiter for 48 kHz frames:

```python
import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi, resample_poly


class HybridDspGuard:
    """Deterministic Stage 1 (DC + 80 Hz HPF) and Stage 5 (4x Oversampled Limiter)."""

    def __init__(self, sr: int = 48000, hpf_hz: float = 80.0, ceiling_dbtp: float = -1.0):
        self.sr = sr
        # 1st-order DC blocker (~12 Hz): y[n] = x[n] - x[n-1] + R * y[n-1]
        self.dc_r = 1.0 - (2.0 * np.pi * 12.0 / sr)
        self.dc_x1 = 0.0
        self.dc_y1 = 0.0

        # 4th-order Butterworth HPF (24 dB/oct, minimum-phase IIR)
        self.hpf_sos = butter(4, hpf_hz, btype="highpass", fs=sr, output="sos")
        self.hpf_zi = sosfilt_zi(self.hpf_sos) * 0.0

        self.ceiling = 10.0 ** (ceiling_dbtp / 20.0)  # -1.0 dBTP -> ~0.89125

    def process_stage1(self, frame: np.ndarray) -> np.ndarray:
        out = np.empty_like(frame, dtype=np.float32)
        x1, y1, r = self.dc_x1, self.dc_y1, self.dc_r
        for i, x in enumerate(frame):
            y = float(x) - x1 + r * y1
            x1, y1 = float(x), y
            out[i] = y
        self.dc_x1, self.dc_y1 = x1, y1
        out, self.hpf_zi = sosfilt(self.hpf_sos, out, zi=self.hpf_zi)
        return out.astype(np.float32)

    def process_stage5_limiter(self, frame: np.ndarray, drive: float = 1.15) -> np.ndarray:
        # 4x oversampling prevents inter-sample peaks & harmonic aliasing
        up = resample_poly(frame, up=4, down=1)
        shaped = self.ceiling * np.tanh((up * drive) / self.ceiling)
        down = resample_poly(shaped, up=1, down=4)[: len(frame)]
        return np.clip(down, -self.ceiling, self.ceiling).astype(np.float32)


if __name__ == "__main__":
    sr = 48000
    t = np.arange(sr // 10) / sr  # 100 ms test frame
    raw = (0.05 + 0.3 * np.sin(2 * np.pi * 25.0 * t) + 0.95 * np.sin(2 * np.pi * 440.0 * t)).astype(np.float32)
    dsp = HybridDspGuard(sr=sr)
    s1 = dsp.process_stage1(raw)
    s5 = dsp.process_stage5_limiter(s1)
    print(f"Raw peak: {np.max(np.abs(raw)):.3f}, Stage1 DC mean: {np.mean(s1):.5f}, Stage5 peak: {np.max(np.abs(s5)):.3f}")
```

## Common Mistakes & Red Flags

- **Linear-phase FIR EQ in live voice:** Introduces unacceptable pre-ringing and latency; use minimum-phase IIR biquads.
- **Unclamped corrective EQ (> ±6 dB):** Triggers resonant ringing and re-inflates residual noise floors after neural denoising.
- **Hard noise gates instead of downward expanders:** Hard gating chops word tails and breaths; use a `1.5:1`–`3:1` downward expander with `4–6 dB` hysteresis and `150 ms` release.
- **Leveling during silence:** An ungated AGC/LUFS leveler pumps background hiss upward between sentences. Always gate leveler updates with neural/energy VAD.

## Debugging Steps

1. **Aliasing / metallic highs after saturation or limiting:** Verify 4× oversampling (192 kHz internal for 48 kHz I/O) with proper anti-aliasing filters.
2. **Low-frequency thumps passing through neural model:** Check Stage 1 HPF order (24 dB/oct at 75–85 Hz) and confirm it runs *before* STFT framing.
3. **Sibilance spikes after compression:** Confirm the split-band de-esser (5–9 kHz) sits *before* the broadband compressor.
4. **Clipped peaks not repaired:** Confirm A-SPADE / Janssen runs *before* any HPF or phase-shifting filter.

## Acceptance Criteria

- Stage 1 runs deterministically in `< 2 ms` with DC offset removed and sub-75 Hz rumble attenuated by 24 dB/oct.
- Post-AI EQ is minimum-phase and clamped within `±6 dB` per band.
- Output true-peak never exceeds `-1.0 dBTP` under 4× oversampling, and VAD-gated loudness converges to target LUFS without pumping silence.

## Security & Licensing Notes

- **WebRTC APM (AEC3, NS, AGC2):** `BSD-3-Clause` + Google `PATENTS` grant.
- **`nara_wpe` (WPE dereverberation):** `MIT` License.
- **`spade-declipping` (A-SPADE):** `MIT` License.
- **Real-Time Safety:** In production C++/Rust audio callbacks, preallocate all biquad states, ring buffers, and FFT scratch memory—zero `malloc`, locks, or I/O on the audio thread.

## References

- [20-Technique DSP Matrix & Core Algorithms](references/dsp-algorithms-and-formulas.md)
- [Pipeline Ordering Conflicts & Hardware Profiles](references/pipeline-ordering-conflicts.md)
- [Research: Traditional DSP Reference](../../RESEARCH/traditional-dsp.md)
- [Architecture: 5-Stage Enhancement Pipeline](../../ARCHITECTURE/enhancement-pipeline.md)

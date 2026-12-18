---
name: microphone-hardware
description: "Use when diagnosing microphone hardware bottlenecks, classifying consumer or studio transducers (MEMS, ECM, VPU, dynamic, LDC), detecting Bluetooth HFP or wireless bandwidth caps, evaluating preamp/ADC noise floors, or determining whether an audio defect is physically recoverable or requires generative priors."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Microphone Hardware & Capture Physics

Every enhancement pipeline is bounded by transducer physics, analog front-end noise, transport codecs, and information theory before a single line of DSP or neural inference runs.

## Core Principle: Never Over-Promise Against Physics

1. **Never infer undisclosed specs:** Closed-ecosystem devices (Apple MacBook Pro, EarPods, AirPods Pro, Sony WF-1000XM5, Samsung Galaxy Buds) do not publish capsule SNR, self-noise, or sensitivity. Mark them `Undisclosed` rather than guessing.
2. **Distinguish recoverable vs. generative:** Linear frequency tilt and 50/60 Hz hum are physically recoverable; missing harmonics above a Bluetooth HFP cutoff (4 kHz CVSD, 8 kHz mSBC) or VPU tissue-conduction roll-off (4 kHz) do not exist in the waveform and require generative priors.
3. **Measure the actual stream, not the USB label:** A 48 kHz OS audio device can still carry an 8 kHz or 16 kHz upsampled Bluetooth HFP stream. Always measure effective spectral roll-off.

## Hardware Category Decision Tree

Map any incoming microphone to one of four baseline hardware categories (see [transducer-specs.md](references/transducer-specs.md) for full datasheets):

| Category | Representative Hardware | Dominant Bottlenecks | Required Pipeline Adaptation |
| :--- | :--- | :--- | :--- |
| **A: Laptop / Webcam MEMS** | Infineon IM69D130/IM73A135, TDK ICS-40730/43434, Knowles SPH0655, MacBook array | Far-field low DRR, 20–30 dBA self-noise, fan/HVAC noise, thin bass | 80 Hz HPF; strong joint denoise + dereverb (`DF3`); +3–5 dB low-mid warmth; BWE **off** |
| **B: Bluetooth HFP / VPU** | BT HFP CVSD (8 kHz), mSBC (16 kHz), SteelSeries 2.4 GHz (6.5–7 kHz), Knowles V2S200D VPU | Hard bandwidth ceiling (4–8 kHz), SBC/CVSD codec artifacts, tissue LPF | 85 Hz HPF; codec-click guard; `DF3` + **mandatory causal BWE (`AP-BWE`)** |
| **C: Budget Wired / USB / Gaming** | HyperX SoloCast, Blue Yeti, Razer Seiren Mini, HyperX Cloud, Boya BY-M1 on Realtek ALC897 | JFET $1/f$ noise, proximity boom, 50/60 Hz hum, Realtek EMI/ADC noise (90 dB SNR), clipping | 75 Hz HPF; hum notch + declipper armed; `DF3`; dynamic cut 180–280 Hz / 3 kHz |
| **D: Pro Studio (XLR / LDC / Dynamic)** | Shure SM7B (-59 dBV/Pa), Rode NT1 5th Gen (4 dBA), Neumann U 87 Ai, Focusrite/RME | Low dynamic sensitivity (~60 dB clean gain needed for SM7B) or untreated room reflections | 70 Hz HPF (optional bypass); light `DF3` attenuation limit or bypass if SNR > 30 dB |

## Fundamental Physical Limits

Keep these exact bounds in mind during calibration and model selection (derivations in [capture-physics-limits.md](references/capture-physics-limits.md)):

- **Johnson-Nyquist Thermal Floor:** For a $150\,\Omega$ microphone source at $293\,\text{K}$ over $20\,\text{kHz}$ bandwidth, the physical noise floor is **$-130.8\text{ to }-131\text{ dBu}$**. No preamp (e.g., Focusrite Scarlett 2i2 4th Gen at $-127\text{ dBu}$ EIN, RME Babyface Pro FS at $-129\text{ dBu}$) can beat this at room temperature.
- **Ideal ADC Quantization SNR:**
  $$\text{SNR}_{\text{ideal}} = 6.02N + 1.76\text{ dB}$$
  (16-bit $\approx 98.08\text{ dB}$; 24-bit $\approx 146.24\text{ dB}$ theoretical, capped in practice by analog thermal noise to ~90–120 dB).
- **RIR Non-Invertibility (Neely & Allen 1979):** Single-channel Room Impulse Responses $H(z)$ are non-minimum-phase (zeros outside the unit circle). Exact $1/H(z)$ inversion is unstable/non-causal; single-channel dereverberation must be statistical (WPE) or neural.
- **Shannon-Hartley Capacity:**
  $$C = B \log_2\left(1 + \frac{S}{N}\right)$$
  When $B$ is truncated (e.g., $B \le 4\text{ kHz}$ in BT CVSD) or $S/N \ll 0\text{ dB}$, lost phonetic details cannot be recovered physically.

## Runnable Diagnostic Probe (Python)

Use this self-contained script to profile a captured 48 kHz mono WAV file for **effective bandwidth** (detecting upsampled BT HFP/VPU), **hard-clipping plateaus**, and **50/60 Hz mains hum**:

```python
import sys
import wave
import numpy as np


def analyze_mic_capture(wav_path: str) -> dict:
    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())

    if sampwidth != 2:
        raise ValueError(f"Expected 16-bit PCM WAV, got {sampwidth * 8}-bit")

    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_channels > 1:
        pcm = pcm.reshape(-1, n_channels).mean(axis=1)

    # 1. Hard-clipping plateau detection (>= 3 consecutive samples near rail)
    rail = np.abs(pcm) >= 0.995
    clipped_runs = np.sum(rail[:-2] & rail[1:-1] & rail[2:])
    peak_dbfs = float(20.0 * np.log10(np.max(np.abs(pcm)) + 1e-12))

    # 2. Effective bandwidth check via Welch-style averaged FFT
    n_fft = 4096
    hop = 2048
    win = np.hanning(n_fft)
    psd = np.zeros(n_fft // 2 + 1, dtype=np.float64)
    frames = max(1, (len(pcm) - n_fft) // hop)
    for i in range(frames):
        seg = pcm[i * hop : i * hop + n_fft]
        if len(seg) < n_fft:
            break
        spec = np.fft.rfft(seg * win)
        psd += np.abs(spec) ** 2
    psd = 10.0 * np.log10(psd / frames + 1e-18)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)

    speech_band = psd[(freqs >= 300) & (freqs <= 3400)].mean()
    upper_8_16 = psd[(freqs >= 8500) & (freqs <= min(16000, sr / 2 - 200))].mean()
    upper_4_7 = psd[(freqs >= 4200) & (freqs <= 7500)].mean()

    if speech_band - upper_4_7 > 35.0:
        bw_class = "narrowband_<=4kHz (BT CVSD / VPU)"
    elif speech_band - upper_8_16 > 35.0:
        bw_class = "wideband_<=8kHz (BT mSBC / 16kHz)"
    else:
        bw_class = "fullband_or_swb"

    # 3. Mains hum ratio at 50 Hz and 60 Hz vs local neighbors
    def tone_excess_db(target_hz: float) -> float:
        idx = int(np.argmin(np.abs(freqs - target_hz)))
        neighbors = np.concatenate([psd[max(1, idx - 6) : idx - 2], psd[idx + 3 : idx + 7]])
        return float(psd[idx] - neighbors.mean())

    hum_50_db = tone_excess_db(50.0)
    hum_60_db = tone_excess_db(60.0)

    return {
        "sample_rate_hz": sr,
        "peak_dbfs": round(peak_dbfs, 2),
        "clipped_plateaus": int(clipped_runs),
        "bandwidth_class": bw_class,
        "hum_50hz_excess_db": round(hum_50_db, 1),
        "hum_60hz_excess_db": round(hum_60_db, 1),
        "enable_bwe": bw_class != "fullband_or_swb",
        "enable_hum_notch": max(hum_50_db, hum_60_db) > 10.0,
        "enable_declipper": clipped_runs > 0,
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python probe_mic.py <capture_48k_16bit.wav>")
        sys.exit(1)
    print(analyze_mic_capture(sys.argv[1]))
```

## Common Mistakes & Red Flags

- **Running BWE on fullband mics:** Engaging `AP-BWE` on a 48 kHz USB/XLR condenser invents synthetic sibilance. Gate BWE strictly on measured upper-band absence (`< 14 kHz` effective bandwidth).
- **Ignoring motherboard EMI on 3.5 mm jacks:** Realtek ALC897/ALC4080 onboard inputs often carry GPU/VRM whine and 50/60 Hz hum. Failing to notch stationary tones before neural denoising confuses spectral masks.
- **Feeding low-sensitivity dynamic mics into weak preamps:** A Shure SM7B (`-59.0 dBV/Pa`) on a noisy budget preamp drowns in thermal/ADC noise; software gain boosts hiss unless denoised first.
- **Confusing DPC latency spikes with DSP CPU overload:** Realtek/USB audio dropouts on Windows are frequently caused by kernel DPC latency rather than model RTF.

## Debugging Steps

1. **Check transport profile first:** On Bluetooth headsets, verify whether the OS switched from A2DP (playback) to HFP (CVSD 8 kHz / mSBC 16 kHz) when opening the mic.
2. **Inspect raw waveform before DSP:** Check for flat-topped rail clipping (`|x| >= 0.995`) and DC offset (`|mean(x)| > 0.005`).
3. **Measure idle noise floor (1–2 s silence):** Separate broadband thermal hiss (stationary) from tonal 50/60 Hz hum + harmonics (100/120, 150/180 Hz) and GPU whine.
4. **Verify clock/buffer stability:** Confirm callback timing jitter and `RTF <= 0.10` before blaming transducer quality for clicks.

## Acceptance Criteria

- Hardware is mapped to Category A, B, C, or D with no fabricated specs for `Undisclosed` consumer devices.
- Effective bandwidth, clipping plateau count, and 50/60 Hz hum excess are measured on the actual capture stream before enabling BWE, declipping, or notch filters.
- Preamp/ADC bottlenecks (e.g., ALC897 90 dB SNR vs. Scarlett 2i2 116 dB DR) are accounted for in front-end gain and noise-floor expectations.

## Security, Privacy & Licensing

- **Local-only diagnostics:** Never upload raw microphone captures or user voiceprints to external servers during hardware profiling.
- **Datasheet attribution:** All hardware specs in [transducer-specs.md](references/transducer-specs.md) are grounded in published manufacturer datasheets; consumer black-box devices remain `Undisclosed`.

## References

- [Transducer, Wireless, Studio & Preamp Specs](references/transducer-specs.md)
- [9-Stage Capture Pipeline & Physical Limits](references/capture-physics-limits.md)
- [Research: Microphone Hardware Taxonomy](../../RESEARCH/microphone-hardware.md)
- [Research: Audio Processing Fundamentals](../../RESEARCH/audio-processing-fundamentals.md)

---
name: microphone-calibration
description: "Use when implementing or debugging microphone hardware fingerprinting, the 7-second guided calibration wizard, passive continuous calibration, blind acoustic estimators (IMCRA, WADA-SNR, blind RT60/SRMR, Byrne ILTASS spectral matching, clipping plateau/kurtosis, 50/60 Hz hum detection), or analyzing raw WAV microphone recordings to classify hardware into Category A/B/C/D profiles."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Microphone Fingerprinting & 7-Second Auto-Calibration

Microphone hardware spans from `-131 dBu` EIN studio interfaces to `8 kHz` Bluetooth HFP headsets and far-field laptop MEMS arrays. A fixed processing preset either under-treats noisy hardware or degrades studio condensers. Calibrate every device using OS metadata priors plus six blind acoustic estimators, and strictly clamp all EQ and DSP corrections.

---

## 1. OS Metadata Fingerprinting (Pre-Audio Priors)

Before capturing a single audio sample, query OS device properties to establish transport type, form factor, and initial Category A/B/C/D priors:

| OS | Native APIs & Property Keys | Extracted Hardware Signals |
| :--- | :--- | :--- |
| **Windows** | `IMMDeviceEnumerator` / `IMMDevice` → `IPropertyStore`:<br>`DEVPKEY_Device_HardwareIds`, `DEVPKEY_Device_ContainerId`, `PKEY_AudioEndpoint_FormFactor` | Distinguishes Bluetooth HFP (`BTHHFENUM` / `BTHENUM`), USB Audio Class (`USB\VID_...`), PCI/HDA onboard (`HDAUDIO\`), and Communications vs. Line-In form factors. |
| **macOS** | `AudioObjectGetPropertyData`:<br>`kAudioDevicePropertyTransportType`, `kAudioDevicePropertyDeviceUID`, `kAudioDevicePropertyNominalSampleRate`, `kAudioDevicePropertyDataSource` | Identifies `kAudioDeviceTransportTypeBluetooth` / `BluetoothLE`, `USB`, `BuiltIn`, `Thunderbolt`, and native sample-rate ceiling. |
| **Linux** | PipeWire node metadata:<br>`api.bluez5.profile`, `api.bluez5.codec`, `device.bus`, `alsa.card_name`, `media.class` (`Audio/Source`) | Detects `headset-head-unit` (`cvsd` / `msbc` / `lc3-swb`) vs. USB/ALSA pro interfaces and built-in DMIC arrays. |

### Persistence Key
Persist the resulting `DeviceProfile` keyed by `(OS_Hardware_Or_Container_ID, nominal_sample_rate_hz)`. Re-trigger calibration if the nominal sample rate changes (for example, a headset switching from `48 kHz` A2DP/LE Audio to `16 kHz` HFP mSBC).

---

## 2. The 7-Second Guided Calibration Workflow

When a new device connects (or the user triggers re-calibration), run a two-phase `7.0 s` capture at `48 kHz`:

1. **Phase 1 — Room Silence (`0.0 s – 2.0 s`):**
   - Instruct the user to remain quiet for `2` seconds.
   - Compute stationary noise PSD (`IMCRA` / Minimum Statistics), noise-floor RMS dBFS, and narrowband mains hum harmonics (`50/60 Hz` fundamental + `100/120 Hz` 2nd harmonic + `150/180 Hz` 3rd harmonic).
   - **Abort/Retry Guard:** If RMS exceeds `-25 dBFS` during Phase 1 (user spoke or bumped desk), prompt to retry silence capture.
2. **Phase 2 — Balanced Speech (`2.0 s – 7.0 s`):**
   - Instruct the user to read a short, phonetically balanced sentence at normal distance and volume.
   - Compute `WADA-SNR`, blind $RT_{60}$ / `SRMR`, `ILTASS` spectral deviation, rail-clipping plateau count + excess kurtosis, and effective upper bandwidth (`3.8 kHz`, `7.5 kHz`, `14 kHz` edges).
   - **Abort/Retry Guard:** If VAD detects `< 1.5 s` of active speech, extend or prompt for another sentence.
3. **Profile Synthesis:**
   - Map the device to **Category A, B, C, or D** and configure Stages 1–5 of [enhancement-pipeline.md](../../ARCHITECTURE/enhancement-pipeline.md).

---

## 3. Six Blind Acoustic & Signal Estimators

Run these deterministic estimators during calibration (and passive monitoring):

1. **Noise PSD & Self-Noise Floor (`IMCRA`):**
   - *Improved Minima Controlled Recursive Averaging* (Cohen, 2003) tracks subband noise power spectral density without external silence labels, separating stationary fan/electronic self-noise from room transients.
2. **Global SNR (`WADA-SNR`):**
   - Kim & Stern (2008) *Waveform Amplitude Distribution Analysis* models clean speech as a Gamma distribution ($\alpha \approx 0.4$) and additive noise as Gaussian.
   - Outputs calibrated dB SNR (`-5` to `+30 dB`) used to scale Stage 2 neural attenuation aggressiveness and gate Category D bypass (`SNR > 30 dB`).
3. **Reverberation (`SRMR` / Blind $RT_{60}$):**
   - Computes *Speech-to-Reverberation Modulation Energy Ratio* and energy decay slopes across speech pauses to estimate room $RT_{60}$ and Direct-to-Reverberant Ratio (DRR).
4. **Spectral Tilt & Coloration (`Byrne ILTASS` Deviation):**
   - Compares the speaker's 1/3-octave Long-Term Average Speech Spectrum against the **Byrne et al. (1994) International LTASS** reference (flat plateau $\le 500\text{ Hz}$, `~3–9 dB/octave` roll-off $> 500\text{ Hz}$).
   - **Strict Clamping Rule:** Clamp Stage 3 minimum-phase IIR EQ correction strictly to **$\pm 6\text{ dB}$** per band to prevent resonant ringing, vocal timbre distortion, or noise-floor inflation.
5. **ADC / Capsule Clipping Detection:**
   - Count consecutive rail-plateau samples ($\ge 3$ consecutive samples at $|x[n]| \ge 0.99$ Full Scale) combined with **excess kurtosis** ($\gamma_2$) drop.
   - Clean speech is leptokurtic ($\gamma_2 > 2$); hard clipping flattens peaks and drives $\gamma_2$ toward `0` or negative values. Note: analog JFET/preamp clipping before the ADC can occur below `0 dBFS` (yielding `plateau_count == 0` yet $\gamma_2 < 0.5$); flag sub-0-dBFS analog saturation when $\gamma_2 < 0.5$ during active speech. When `plateau_count > 0`, arm Stage 1 declipping (`A-SPADE` / soft-cubic) and warn the user to lower preamp gain.
6. **Mains Hum & Effective Bandwidth Detection:**
   - Evaluate narrowband Goertzel energy at `50/60 Hz` and 2nd/3rd harmonics (`100/120 Hz`, `150/180 Hz`). Arm Stage 1 narrow-Q ($Q \ge 12$) IIR notches **only** when tonal prominence exceeds `+10 dB` over adjacent sidebands (`45/55/65 Hz`).
   - Measure spectral roll-off above `3.8 kHz`, `7.5 kHz`, and `14 kHz` relative to the `500 Hz – 2 kHz` anchor band to detect Bluetooth HFP / VPU band-limiting and conditionally gate Stage 2 causal `AP-BWE` (resampling `16 kHz` HFP input to `48 kHz` with anti-imaging interpolation prior to Stage 1/2).

For formulas, Byrne ILTASS anchor values, and Goertzel thresholds, see [acoustic-estimators.md](references/acoustic-estimators.md).

---

## 4. Passive Continuous Fallback

If a user skips the 7-second guided wizard:
1. Initialize immediately from **OS metadata priors** (Section 1).
2. Buffer VAD-segmented speech and inter-word silence intervals over the first `10–30 s` of a live call in a low-priority background analyzer thread (never on the OS audio callback).
3. Update `WADA-SNR`, hum, clipping, spectral edge, and smoothed `ILTASS` using exponential moving average (EMA) hysteresis.
4. **Rate-Limit EQ Slewing:** Cap Stage 3 EQ parameter updates to **$\le 0.5\text{ dB/s}$** so users never hear sudden tonal shifts mid-sentence.

---

## 5. Offline Sample Diagnostics (`analyze_mic_sample.py`)

Use the bundled zero-dependency Python 3 stdlib script [analyze_mic_sample.py](scripts/analyze_mic_sample.py) to inspect raw WAV captures (`16-bit`, `24-bit`, `32-bit` PCM int or `32-bit` IEEE float):

```bash
python scripts/analyze_mic_sample.py path/to/capture.wav --pretty
```

### JSON Output Fields & Triage Rules
- `sample_rate_hz`, `channels`, `sample_format`, `duration_sec`: Confirms capture format (flag `8000` or `16000 Hz` as band-limited Category B).
- `rms_dbfs`, `peak_dbfs`: Checks gain staging (healthy speech RMS `-24` to `-14 dBFS`, peak `< -3 dBFS`).
- `clipping`: Reports `plateau_count` ($\ge 3$ consecutive samples $\ge 0.99$ FS), `clipped_samples`, and `clipping_detected`. If `true`, arm Stage 1 declipping.
- `excess_kurtosis`: Flags peak-compressed or hard-clipped captures when $\gamma_2 < 0.5$ on speech recordings.
- `hum_analysis`: Goertzel magnitudes at `50/60/100/120 Hz`, `dominant_mains_hz` (`50`, `60`, or `null`), and `hum_detected`. If `true`, arm Stage 1 `Q >= 12` notch filters.
- `spectral_band_balance_dbfs` & `effective_bandwidth_hz`: Six coarse bands (`20–80`, `80–250`, `250–500`, `500–2000`, `2000–6000`, `6000–20000 Hz`). Gate `AP-BWE` ON when `effective_bandwidth_hz <= 8000`.

---

## 6. Hardware Category Mapping

| Category | Typical Hardware | Stage 1–5 Calibration Profile |
| :--- | :--- | :--- |
| **A: Laptop / Webcam MEMS** | Far-field internal mic, low DRR, fan noise | `80 Hz` HPF; strong `DF3` denoise+dereverb; `+3` to `+5 dB` warmth (`150–250 Hz`), tame `3 kHz`; `AP-BWE` **off**; `2.5:1` comp, `-18 LUFS`. |
| **B: Bluetooth HFP / VPU** | `8/16 kHz` HFP headset, bone-conduction VPU | `85 Hz` HPF + codec-click guard; `DF3` + **mandatory causal `AP-BWE`**; 4x warmth; `3:1` comp + de-ess highs, `-18 LUFS`. |
| **C: Budget Wired / USB / Gaming** | Proximity boominess, `50/60 Hz` hum, hot ADC | `75 Hz` HPF + conditional hum notch + declipper; dynamic cut `180–280 Hz` / `3 kHz`, `±6 dB` ILTASS match; phase rotator + `2.5:1` comp. |
| **D: Pro Studio (XLR / LDC / Dynamic)** | High SNR (`4–15 dBA` self-noise) | Optional `70 Hz` HPF; light `DF3` (or bypass if `SNR > 30 dB`); `±2 dB` subtle polish or bypass; `2:1` gentle comp, `-16 LUFS`. |

Cross-reference [device-calibration.md](../../ARCHITECTURE/device-calibration.md) for architecture integration.

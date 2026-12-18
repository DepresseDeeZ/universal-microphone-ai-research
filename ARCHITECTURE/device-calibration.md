# Device Fingerprinting & 7-Second Auto-Calibration

*Last Updated: 2026-12-18*

Because microphone hardware spans from -131 dBu EIN studio interfaces to 8 kHz Bluetooth HFP headsets and far-field laptop MEMS arrays, a fixed processing preset either under-treats bad hardware or ruins good hardware. This document defines how the engine identifies devices via OS metadata and calibrates acoustic parameters in 7 seconds (with a passive fallback).

## 1. OS Metadata Fingerprinting

`[Proven Implementation]` Before capturing a single audio sample, the daemon queries OS device properties to establish transport type, form factor, and initial category priors:

| OS | Native APIs & Properties | Extracted Signals |
| :--- | :--- | :--- |
| **Windows** | `IMMDeviceEnumerator` / `IMMDevice` -> `IPropertyStore`: `DEVPKEY_Device_HardwareIds`, `DEVPKEY_Device_ContainerId`, `PKEY_AudioEndpoint_FormFactor`, `BTHHFENUM` / `BTHENUM` enumerator prefix | Distinguishes Bluetooth HFP (`BTHHFENUM`), USB Audio Class (`USB\VID_...`), PCI/HDA onboard (`HDAUDIO\`), and Communications vs. Line-In form factors |
| **macOS** | CoreAudio `AudioObjectGetPropertyData`: `kAudioDevicePropertyTransportType`, `kAudioDevicePropertyDeviceUID`, `kAudioDevicePropertyNominalSampleRate`, `kAudioDevicePropertyDataSource` | Identifies `kAudioDeviceTransportTypeBluetooth` / `BluetoothLE`, `USB`, `BuiltIn`, `Thunderbolt`, and native sample rate ceiling |
| **Linux** | PipeWire node metadata: `api.bluez5.profile`, `api.bluez5.codec`, `device.bus`, `alsa.card_name`, `media.class` (`Audio/Source`) | Detects `headset-head-unit` (`cvsd`/`msbc`/`lc3-swb`) vs. USB/ALSA pro interfaces and built-in DMIC arrays |

## 2. Blind Acoustic & Signal Estimators

`[Verified Science]` During calibration (and passive monitoring), the engine runs six deterministic estimators on 48 kHz frames:

1. **Noise PSD & Self-Noise Floor (`IMCRA` / Minimum Statistics):**
   - Uses *Improved Minima Controlled Recursive Averaging* (Cohen, 2003) to track subband noise power spectral density without requiring an external silence label.
   - Separates stationary fan/electronic self-noise from non-stationary room transients.
2. **Global Signal-to-Noise Ratio (`WADA-SNR`):**
   - Implements Kim & Stern (2008) *Waveform Amplitude Distribution Analysis*, modeling clean speech as a Gamma distribution ($\alpha \approx 0.4$) and additive noise as Gaussian.
   - Outputs a calibrated dB SNR estimate used to scale neural attenuation aggressiveness.
3. **Reverberation & Direct-to-Reverberant Ratio (Blind $RT_{60}$ / `SRMR`):**
   - Computes modulation-spectrum energy ratios (*Speech-to-Reverberation Modulation Energy Ratio*) and energy decay slopes across speech pauses to estimate room $RT_{60}$ and DRR.
4. **Spectral Tilt & Coloration (`ILTASS` Deviation):**
   - Compares the speaker's Long-Term Average Speech Spectrum (LTAS) against the **Byrne et al. (1994) International LTASS** reference (flat plateau $\le 500\text{ Hz}$, ~3–9 dB/octave roll-off $> 500\text{ Hz}$).
   - Generates a smooth minimum-phase EQ correction curve **strictly clamped to $\pm 6\text{ dB}$** to avoid over-correcting natural vocal timbre or boosting noise.
5. **ADC / Capsule Clipping Detection:**
   - Counts consecutive rail-plateau samples ($\ge 3$ samples at $\ge 0.99$ Full Scale) combined with excess kurtosis drop to detect hard clipping and arm Stage 1 declipping.
6. **Mains Hum & Effective Bandwidth Detection:**
   - Narrowband harmonic detector checks 50/60 Hz and 2nd/3rd harmonics (100/120 Hz, 150/180 Hz) for unshielded analog/ECM hum.
   - High-frequency spectral edge detector measures roll-off above 3.8 kHz, 7.5 kHz, and 14 kHz to verify Bluetooth HFP/VPU band-limiting and gate conditional `AP-BWE`.

## 3. The 7-Second Guided Calibration Workflow

`[Engineering Recommendation]` When a new device is connected (or triggered by the user), the UI runs a 7-second guided capture:

```mermaid
flowchart LR
    T0["0.0s - 2.0s: Room Silence (2s)"] --> Est1["Compute IMCRA Noise PSD, Hum Harmonics, Floor RMS"]
    Est1 --> T2["2.0s - 7.0s: Balanced Speech Prompt (5s)"]
    T2 --> Est2["Compute WADA-SNR, Blind RT60/SRMR, ILTASS Deviation, Clipping, Effective BW"]
    Est2 --> Prof["Synthesize Clamped DeviceProfile (Category A/B/C/D)"]
```

- **Phase 1 (0–2 s — Silence):** User stays quiet for 2 seconds. Captures stationary room noise, laptop fan profile, electronic self-noise floor, and 50/60 Hz hum.
- **Phase 2 (2–7 s — Balanced Speech):** User reads a short, phonetically balanced sentence at normal speaking distance and volume. Captures `WADA-SNR`, `SRMR`/blind $RT_{60}$, `ILTASS` spectral deviation, sibilance energy, clipping events, and effective upper bandwidth.
- **Output:** Persists a `DeviceProfile` keyed by OS hardware/container ID + sample rate, immediately configuring Stages 1–5 of [enhancement-pipeline.md](enhancement-pipeline.md).

## 4. Passive Continuous Fallback

`[Engineering Recommendation]` If a user skips the 7-second wizard, the engine initializes from OS metadata priors (Section 1) and runs **passive continuous calibration**:
- A low-priority background analyzer buffers VAD-segmented speech and inter-word silence intervals over the first 10–30 seconds of a live call.
- Estimators (`WADA-SNR`, hum, clipping, spectral edge, and smoothed `ILTASS`) update with exponential moving average hysteresis and rate-limited parameter slewing (maximum 0.5 dB/s EQ shift) so the user never hears sudden tonal jumps mid-sentence.

## 5. Cross-References
- **Enhancement Pipeline:** [enhancement-pipeline.md](enhancement-pipeline.md)
- **Analyze Microphone Workflow:** [../WORKFLOWS/analyze-microphone.md](../WORKFLOWS/analyze-microphone.md)
- **Calibration Script:** [../SKILLS/microphone-calibration/SKILL.md](../SKILLS/microphone-calibration/SKILL.md)
- **Glossary:** [../REFERENCES/glossary.md](../REFERENCES/glossary.md)

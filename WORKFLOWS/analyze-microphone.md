# Workflow: Analyze & Calibrate a Microphone

*Last Updated: 2026-12-18*

Use this runbook to fingerprint a physical microphone, run the 7-second guided capture (or analyze an existing WAV sample), and synthesize a calibrated `DeviceProfile`.

## Prerequisites
- Activate [../SKILLS/microphone-calibration/SKILL.md](../SKILLS/microphone-calibration/SKILL.md) (and [../SKILLS/audio-orchestration/SKILL.md](../SKILLS/audio-orchestration/SKILL.md) if chaining into pipeline design).
- Review [../ARCHITECTURE/device-calibration.md](../ARCHITECTURE/device-calibration.md).

## Actionable Checklist

1. **Collect OS Device Metadata**
   - [ ] **Windows:** Query `IMMDevice` properties (`DEVPKEY_Device_HardwareIds`, `DEVPKEY_Device_ContainerId`, `BTHHFENUM` / `USB\VID_...`).
   - [ ] **macOS:** Query CoreAudio `kAudioDevicePropertyTransportType` and `kAudioDevicePropertyNominalSampleRate`.
   - [ ] **Linux:** Query PipeWire `api.bluez5.profile`, `api.bluez5.codec`, `device.bus`, and `alsa.card_name`.
   - [ ] Assign initial hardware prior (Category A: Laptop MEMS, B: BT HFP/VPU, C: Budget USB/ECM, D: Pro Studio).

2. **Capture or Load 7-Second Calibration Audio**
   - [ ] **Phase 1 (0–2 s):** Record 2 seconds of room silence (no speech, normal ambient fan/HVAC).
   - [ ] **Phase 2 (2–7 s):** Record 5 seconds of balanced natural speech at normal mic distance.
   - [ ] Ensure uncompressed PCM WAV (48 kHz preferred, or native device rate) with no upstream OS/app "Enhancements" enabled.

3. **Run Blind Acoustic & Signal Estimators**
   - [ ] Execute the calibration analyzer (`../SKILLS/microphone-calibration/scripts/analyze_mic_sample.py` or equivalent daemon estimator) on the capture.
   - [ ] Record **Noise Floor & PSD** (`IMCRA`), **Global SNR** (`WADA-SNR`), and **Reverberation** (blind $RT_{60}$ / `SRMR`).
   - [ ] Record **Spectral Tilt Deviation** vs. Byrne et al. (1994) `ILTASS`.
   - [ ] Check **Clipping** (rail-plateau runs $\ge 3$ samples at $\pm 0.99$ FS + kurtosis), **50/60 Hz Mains Hum**, and **Effective Bandwidth** (4 / 8 / 14 / 20 kHz edge).

4. **Synthesize Clamped `DeviceProfile`**
   - [ ] Map measured telemetry to Category A, B, C, or D in [../ARCHITECTURE/enhancement-pipeline.md](../ARCHITECTURE/enhancement-pipeline.md).
   - [ ] Clamp generated minimum-phase EQ corrections strictly to **$\pm 6\text{ dB}$**.
   - [ ] Set `enable_ap_bwe = true` **only** if effective bandwidth $< 14\text{ kHz}$.
   - [ ] Hand off `DeviceProfile` to [design-processing-pipeline.md](design-processing-pipeline.md).

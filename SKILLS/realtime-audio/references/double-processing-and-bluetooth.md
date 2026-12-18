# Double-Processing Avoidance & Bluetooth Codec Matrix

## 1. The Double-Processing Hazard

Stacking a conferencing app's built-in DSP (NS + AEC + AGC) downstream of an upstream neural virtual microphone causes:
- **Spectral hollowing / "underwater" pumping:** Two independent noise suppressors attenuate residual breath and consonant tails twice.
- **AGC fighting:** Downstream Automatic Gain Control boosts inter-word silence right after your VAD-gated leveler stabilizes speech.
- **Consonant clipping:** Aggressive downstream noise gates chop unvoiced fricatives (`/s/`, `/f/`, `/t/`).

### Detection & Mitigation Checklist
1. **OS Session Monitoring:** Enumerate active capture clients via:
   - Windows: `IAudioSessionManager2`
   - macOS: Core Audio `AudioObject` client lists
   - Linux: PipeWire node link graph
2. **Per-App Guidance (Desktop):** When Discord, Zoom, Microsoft Teams, OBS, or browser WebRTC clients connect to the virtual mic, surface exact UI instructions to disable:
   - **Discord:** *Voice & Video → Noise Suppression (Krisp / Standard) → None*, *Echo Cancellation → Off* (if engine AEC3 is active), *Automatic Gain Control → Off*.
   - **Zoom:** *Audio → Suppress background noise → Low / Off* (or *Original sound for musicians* when studio fidelity is desired).
   - **Microsoft Teams:** *Devices → Noise suppression → Off*.
3. **Browser `getUserMedia()` Constraints (Web SDKs):**
   ```javascript
   const stream = await navigator.mediaDevices.getUserMedia({
     audio: {
       noiseSuppression: false,
       echoCancellation: false,
       autoGainControl: false
     }
   });
   ```

---

## 2. Bluetooth HFP vs. LE Audio Support & Pipeline Adaptation

Classic Bluetooth Hands-Free Profile (HFP) bottlenecks audio bandwidth before any neural model sees the signal.

| Protocol / Codec | Sample Rate | Channel Config | OS Support Status | Pipeline Adaptation |
| :--- | :--- | :--- | :--- | :--- |
| **Classic HFP — CVSD** | **8 kHz** (4 kHz Nyquist) | Mono mic + mono playback | Universal (Windows, macOS, Linux, Android, iOS) | Severe aliasing & quantization noise. **Enable causal `AP-BWE`** + codec-click guard. |
| **Classic HFP — mSBC** | **16 kHz** (8 kHz Nyquist) | Mono mic + mono playback | Universal (Windows, macOS, Linux, Android, iOS) | Sibilants (`/s/`, `/f/`) truncated at 8 kHz. **Enable causal `AP-BWE`** to restore 48 kHz presence. |
| **HFP 1.9 — LC3-SWB** | **32 kHz** (16 kHz Nyquist) | Mono mic + mono playback | Emerging (BT 5.3+ stacks/headsets) | Major intelligibility jump over mSBC; still mono-only. |
| **LE Audio (LC3 / TMAP)** | Up to **48 kHz** | **Stereo playback + concurrent mic** | **Windows 11 22H2+:** Yes<br>**Android 13+:** Yes<br>**Linux (BlueZ 5 / PipeWire):** Yes / evolving<br>**macOS / iOS:** **No** native standard LE Audio | Fullband wireless; **bypass `AP-BWE`**. Never assume 48 kHz wireless input on macOS/iOS. |

### OS Metadata Triggers for Wireless Detection
- **Windows:** `BTHHFENUM` / `BTHENUM` enumerator prefix in `DEVPKEY_Device_HardwareIds`.
- **macOS:** `kAudioDevicePropertyTransportType` == `kAudioDeviceTransportTypeBluetooth` / `BluetoothLE`, plus `kAudioDevicePropertyNominalSampleRate`.
- **Linux:** PipeWire `api.bluez5.profile` (`headset-head-unit`) and `api.bluez5.codec` (`cvsd` / `msbc` / `lc3-swb`).

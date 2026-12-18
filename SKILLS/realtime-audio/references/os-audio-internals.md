# OS Audio Internals & Virtual Driver Reference

Detailed platform specifications for low-latency capture, kernel/user-space virtual microphone drivers, signing requirements, and thread scheduling.

## 1. Windows Audio Stack

### 1.1 WASAPI Modes
- **Shared Mode (Default):** Windows audio engine (`audiodg.exe`) runs at a default **10 ms** period (480 samples at 48 kHz), adding ~20–30 ms round-trip buffering.
- **`IAudioClient3` Low-Latency Shared Mode:** Use `GetSharedModeEnginePeriod` and `InitializeSharedAudioStream` to negotiate down to **128 samples (~2.67 ms at 48 kHz)** on inbox HDAudio drivers without locking the endpoint exclusively.
- **Exclusive Mode:** Bypasses `audiodg.exe` for minimal latency, but locks the hardware endpoint to a single application—unsuitable for system-wide virtual microphones.
- **Event-Driven Buffering:** Always set `AUDCLNT_STREAMFLAGS_EVENTCALLBACK` and drive reads/writes from the OS event handle rather than polling timers.

### 1.2 Why Thin KMDF ACX/WaveRT Beats APO-Only Injection
- **Audio Processing Objects (APOs):** User-space COM objects (`CBaseAudioProcessingObject`) running inside protected `audiodg.exe` across **SFX** (Stream), **MFX** (Mode), and **EFX** (Endpoint) stages. Supported only via OEM INF / Hardware Support App (HSA) binding.
- **Fragility of Third-Party `FxProperties` Injection:** Registering an APO via `FxProperties` registry keys (the Equalizer APO pattern) breaks across major Windows 11 feature updates (e.g., **23H2 → 24H2**) when driver migrations reset endpoint keys.
- **Thin KMDF Driver Rule:** Microsoft restricts Audio Class Extensions (**ACX**) to **KMDF** (Kernel-Mode Driver Framework) and does **not** support UMDF for audio drivers to avoid user/kernel context-switch latency. Keep all DSP and ML in the user-space Rust/C++ daemon and use the KMDF ACX/WaveRT `.sys` driver (derived from MS-PL `Windows-driver-samples` `SysVAD`/ACX) strictly as a zero-DSP shared-memory virtual endpoint.

### 1.3 Windows Driver Signing Pipeline
1. **EV Code-Signing Certificate:** Organization-validated EV cert on a FIPS 140-2 compliant hardware token/HSM (~$280–$600+/year).
2. **Partner Center Attestation Signing:** Turnaround in minutes to hours; valid for direct installer distribution on Windows 10/11, but **cannot** distribute via Windows Update (WU).
3. **HLK / WHQL Certification:** Turnaround in days to weeks via the Windows Hardware Lab Kit (HLK); required for Windows Update and strict enterprise policies.

---

## 2. macOS Audio Stack

### 2.1 `AudioServerPlugIn` vs. `AudioDriverKit`
- **`AudioServerPlugIn` (Required for Virtual Mics):** User-space Core Audio HAL `.driver` bundle loaded inside `coreaudiod`.
  - Install path: `/Library/Audio/Plug-Ins/HAL/` with `root:wheel` ownership.
  - Signing: **Apple Developer ID** + **Apple Notarization**. **Incompatible with Mac App Store** due to sandbox and system-directory rules.
  - Licensing: Build clean-room from Apple's official `AudioServerPlugIn` sample; do **not** copy GPLv3 BlackHole code into commercial products.
- **`AudioDriverKit` (Physical Hardware Only):** Apple restricts `AudioDriverKit` entitlements to physical USB/PCIe devices and rejects pure virtual microphone entitlements.

### 2.2 Real-Time Scheduling & Aggregate Devices
- **`os_workgroup_t` Ordering Rule:** Real-time worker threads coordinating with `coreaudiod` **must** call `thread_policy_set(THREAD_TIME_CONSTRAINT_POLICY)` **before** calling `os_workgroup_join()` so the Mach kernel honors real-time time-constraint parameters.
- **Programmatic Aggregate Devices:** Use `AudioHardwareCreateAggregateDevice` to combine a physical capture device with a virtual tap without forcing users into Audio MIDI Setup.
- **Conflict Guard:** `kAudioUnitSubType_VoiceProcessingIO` injects Apple's built-in AEC and voice isolation; disable it when your neural pipeline owns AEC/NS.

---

## 3. Linux Audio Stack

- **PipeWire (Primary):** Create virtual microphones in pure user-space via `libpipewire-module-filter-chain` exposing `media.class = Audio/Source`, or a native PipeWire SPA plugin. Negotiate `PIPEWIRE_QUANTUM` at **128–256 samples (2.67–5.33 ms at 48 kHz)** and acquire real-time scheduling via `libpipewire-module-rt` / **RTKit** (`org.freedesktop.RealtimeKit1`).
- **PulseAudio (Legacy Fallback):** Pair `module-null-sink` with `module-remap-source` (or `module-virtual-source`). Expect higher scheduling latency and no native graph filter chains.

---

## 4. Mobile & Web Sandboxes

- **Android:** Use **AAudio** or **Oboe** (C++) for low-latency in-app capture/playback and `AudioEffect` for session DSP. System-wide virtual mics are blocked on non-rooted devices (`AudioFlinger` capture isolation; `MODIFY_AUDIO_ROUTING` and `CAPTURE_AUDIO_OUTPUT` require `signature|privileged`).
- **iOS:** Use `AVAudioEngine`, `AVAudioSession`, and **AUv3** extensions. System-wide virtual mics are blocked by the App Sandbox.
- **Web:** Use `AudioWorklet` (fixed **128-sample** render quantum = 2.67 ms at 48 kHz) with `onnxruntime-web` (WASM SIMD / WebGPU). `MediaStreamTrackProcessor` enables raw track interception in Chromium but lacks Firefox support.

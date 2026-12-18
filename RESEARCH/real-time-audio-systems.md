# Real-Time Audio Systems & OS Virtual Microphone Architectures

*Last Updated: 2026-12-18*

This document analyzes OS-level real-time audio pipelines, virtual microphone injection mechanisms, thread-scheduling primitives, driver signing requirements, and double-processing hazards across desktop, mobile, and web platforms.

---

## 1. Windows

### 1.1 WASAPI Modes & `IAudioClient3`
- `[Verified Science]` **WASAPI Shared Mode** operates with a default audio engine period of **10 ms** (480 samples at 48 kHz), introducing at least 20–30 ms of round-trip buffering before application processing.
- `[Proven Implementation]` **`IAudioClient3`** (`GetSharedModeEnginePeriod`, `InitializeSharedAudioStream`) enables shared-mode low-latency streams down to **128 samples (~2.67 ms at 48 kHz)** on inbox HDAudio drivers without requiring exclusive hardware locks ([Microsoft Low-Latency Audio](../REFERENCES/official-documentation.md)).
- `[Proven Implementation]` **WASAPI Exclusive Mode** bypasses the Windows audio mixer (`audiodg.exe`) for minimal latency, but locks the endpoint to a single application and is unsuitable for a system-wide virtual microphone shared across conferencing tools.
- `[Proven Implementation]` Real-time capture/render threads must use event-driven buffering (`AUDCLNT_STREAMFLAGS_EVENTCALLBACK`) and register with the Multimedia Class Scheduler Service via `AvSetMmThreadCharacteristicsW(L"Pro Audio")` to prevent preemption by background UI or OS tasks.

### 1.2 Audio Processing Objects (APOs)
- `[Proven Implementation]` Windows APOs run in user-space inside the protected `audiodg.exe` process across three pipeline stages: **SFX** (Stream Effects), **MFX** (Mode Effects), and **EFX** (Endpoint Effects), typically subclassing `CBaseAudioProcessingObject` ([Microsoft APO Architecture](../REFERENCES/official-documentation.md)).
- `[Proven Implementation]` **OEM INF / Hardware Support App (HSA)** deployment is the Microsoft-supported mechanism for binding APOs to specific hardware devices.
- `[Proven Implementation]` Third-party registry injection via `FxProperties` (the pattern used by GPLv2 [Equalizer APO](../REFERENCES/licenses.md)) is fragile and frequently breaks across major Windows 11 feature updates (e.g., **23H2 → 24H2**), where audio driver migrations reset endpoint `FxProperties` keys.

### 1.3 Virtual Audio Drivers (ACX / SysVAD) & Signing
- `[Proven Implementation]` **Virtual audio drivers MUST be kernel-mode on Windows.** Microsoft explicitly restricts Audio Class Extensions (**ACX**) to **KMDF** (Kernel-Mode Driver Framework) and does **not** support UMDF (User-Mode Driver Framework) for audio drivers, specifically to avoid user/kernel context-switch latency on real-time audio buffers ([Microsoft ACX Overview](../REFERENCES/official-documentation.md)).
- `[Proven Implementation]` Microsoft's `Windows-driver-samples` repository provides `SysVAD` and ACX reference templates under the commercial-safe **MS-PL** license ([GitHub Projects](../REFERENCES/github-projects.md); [Licenses](../REFERENCES/licenses.md)).
- `[Proven Implementation]` **Driver Signing & Distribution Requirements:**
  - **Organization EV Code-Signing Certificate** stored on FIPS 140-2 compliant hardware token/HSM (~**$280–$600+/year**).
  - **Microsoft Partner Center Attestation Signing:** Turnaround of **minutes to hours**; valid for direct installer distribution on Windows 10/11, but **no Windows Update (WU)** distribution.
  - **HLK / WHQL Certification:** Turnaround of **days to weeks** using the [Windows Hardware Lab Kit (HLK)](../REFERENCES/official-documentation.md); required for Windows Update distribution and strict enterprise environments.
- `[Proven Implementation]` **ASIO:** Steinberg ASIO uses a dual license (Proprietary / GPLv3, see [Licenses](../REFERENCES/licenses.md)) and enforces an exclusive single-application hardware lock. It is designed for DAWs, not system-wide virtual microphones.

---

## 2. macOS

### 2.1 Core Audio HAL `AudioServerPlugIn` vs `AudioDriverKit`
- `[Proven Implementation]` **`AudioServerPlugIn`** is a user-space Core Audio HAL driver bundle loaded directly inside the system `coreaudiod` daemon ([Apple AudioServerPlugIn Docs](../REFERENCES/official-documentation.md)).
  - Installed to `/Library/Audio/Plug-Ins/HAL/` with `root:wheel` ownership.
  - Requires an **Apple Developer ID** certificate and **Apple Notarization**; cannot be distributed through the **Mac App Store** due to sandbox and system-directory restrictions.
  - `[Engineering Recommendation]` Existing open-source virtual drivers such as BlackHole are licensed under **GPLv3** ([Licenses](../REFERENCES/licenses.md)). Commercial products must build a clean-room `AudioServerPlugIn` from Apple's official sample code.
- `[Proven Implementation]` **`AudioDriverKit`** is restricted by Apple to physical hardware devices (USB/PCIe); Apple rejects entitlements for pure virtual microphones built on `AudioDriverKit` ([Apple AudioDriverKit Docs](../REFERENCES/official-documentation.md)).

### 2.2 Real-Time Scheduling & Aggregate Devices
- `[Proven Implementation]` **`AudioHardwareCreateAggregateDevice`** allows combining a physical input device and a virtual output/input tap programmatically without forcing manual Audio MIDI Setup configuration.
- `[Proven Implementation]` **`kAudioUnitSubType_VoiceProcessingIO`** provides built-in Apple echo cancellation and voice isolation, which can conflict with custom neural processing if enabled simultaneously.
- `[Proven Implementation]` For real-time audio worker threads on macOS, **`os_workgroup_t`** coordinates deadline scheduling with `coreaudiod`. Threads **must** call `thread_policy_set(THREAD_TIME_CONSTRAINT_POLICY)` **before** calling `os_workgroup_join()` so the Mach kernel respects real-time time-constraint parameters.

---

## 3. Linux

### 3.1 PipeWire vs PulseAudio
- `[Proven Implementation]` **PipeWire** is the modern Linux audio/video graph server. Virtual microphones are created natively in user-space via **`libpipewire-module-filter-chain`** exposing `media.class = Audio/Source` ([PipeWire Docs](../REFERENCES/official-documentation.md)).
- `[Proven Implementation]` Typical low-latency PipeWire `quantum` settings are **128–256 samples (2.67–5.33 ms at 48 kHz)**. Real-time thread priority is managed via **`libpipewire-module-rt`** / **RTKit** without requiring kernel modules.
- `[Proven Implementation]` **PulseAudio (Legacy Fallback):** Older distributions without PipeWire require `module-null-sink` paired with `module-remap-source` (or `module-virtual-source`), which incurs higher scheduling latency and lacks native graph-based filter chains.

---

## 4. Mobile Platforms (Android & iOS)

### 4.1 Android
- `[Proven Implementation]` In-app low-latency capture and playback use **AAudio** or Google's **Oboe** C++ wrapper, while session-level DSP hooks use `AudioEffect` ([Android AAudio Docs](../REFERENCES/official-documentation.md)).
- `[Proven Implementation]` **System-wide virtual microphone injection is blocked on non-rooted Android devices.** `AudioFlinger` enforces strict capture isolation, and the required routing/capture permissions (`MODIFY_AUDIO_ROUTING`, `CAPTURE_AUDIO_OUTPUT`) are restricted to `signature|privileged` system apps.

### 4.2 iOS
- `[Proven Implementation]` In-app audio pipelines use **`AVAudioEngine`**, **`AVAudioSession`**, and **AUv3** (Audio Unit v3) extensions for host-app/DAW integration.
- `[Proven Implementation]` **System-wide virtual microphone injection is blocked on iOS.** The iOS App Sandbox does not permit third-party Core Audio HAL `AudioServerPlugIn` bundles or system-wide virtual capture devices.

---

## 5. Web Platform

- `[Proven Implementation]` **`AudioWorklet`** executes custom audio processing on a dedicated high-priority Web Audio rendering thread with a fixed **128-sample render quantum (2.67 ms at 48 kHz)** ([MDN AudioWorklet](../REFERENCES/official-documentation.md)).
- `[Proven Implementation]` Neural inference in the browser leverages **WASM SIMD**, **WebGPU**, and **`onnxruntime-web`**.
- `[Proven Implementation]` **`MediaStreamTrackProcessor`** enables raw media frame/audio-data interception in Chromium-based browsers, but **lacks Firefox support**, limiting cross-browser extension-based virtual mic injection.

---

## 6. The Double-Processing Hazard

- `[Verified Science]` Conferencing applications (**Discord Krisp**, **Zoom**, **Microsoft Teams**, **Google Meet**) and browser **`getUserMedia()`** defaults (`noiseSuppression: true`, `echoCancellation: true`, `autoGainControl: true`) apply their own proprietary NS + AEC + AGC chains.
- `[Engineering Recommendation]` Stacking a downstream conferencing denoiser on top of an upstream neural virtual microphone causes **spectral hollowing**, **AGC pumping**, and **consonant clipping**. Production deployments must:
  1. Provide explicit in-app setup guidance instructing users to disable app-level noise suppression when selecting the virtual microphone.
  2. For Web SDK integrations, explicitly request `{ noiseSuppression: false, echoCancellation: false, autoGainControl: false }` in `getUserMedia()` constraints when upstream neural processing is active.

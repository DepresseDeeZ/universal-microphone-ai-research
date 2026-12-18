---
name: realtime-audio
description: "Use when implementing, debugging, or porting real-time virtual microphone pipelines, wait-free audio callbacks, OS audio driver shells (Windows WASAPI/KMDF ACX, macOS Core Audio HAL, Linux PipeWire), real-time thread scheduling, Bluetooth HFP/LE Audio fallback paths, or diagnosing audio dropouts, buffer XRuns, and double-processing artifacts in conferencing apps."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Real-Time Audio & Virtual Microphone Engineering

Build deterministic, glitch-free, cross-platform virtual microphone pipelines that keep OS audio callbacks strictly wait-free while isolating neural inference and DSP in elevated worker threads.

---

## 1. Ross Bencina's Wait-Free Audio Callback Rules

The OS audio callback thread (capturing from physical hardware or writing to the virtual microphone sink) is a **hard real-time** context. A single `5 ms` stall causes audible clicks, buffer XRuns, or driver resets.

### Four Non-Negotiable Callback Invariants
1. **Zero heap allocation or deallocation:** Never call `malloc`, `free`, `Box::new`, `Vec::push`, `String` growth, or dynamic resizing on the callback thread. Pre-allocate every ring buffer, scratch array, and hop accumulator before starting the stream.
2. **Zero locks or blocking primitives:** Never acquire `Mutex`, `RwLock`, `Condvar`, or call `park`/`unpark`. Even uncontended locks risk priority inversion when a non-RT thread holds the lock.
3. **Zero syscalls, I/O, or logging:** Never write files, print to `stdout`/`stderr`, emit formatted logs (`println!`, `tracing`), or make network/IPC calls that can block.
4. **Bounded execution only:** Never run variable-time neural inference or unbounded loops on the callback stack.

### Three-Domain Lock-Free Decoupling Pattern
Separate the engine into three concurrency domains connected only by lock-free primitives:

1. **OS Callback Thread (Hard RT):**
   - Pushes captured hardware frames into `SPSC_In` (`rtrb` or `ringbuf` in Rust).
   - Pops processed frames from `SPSC_Out` into the virtual microphone endpoint.
   - **Underrun Policy:** If `SPSC_Out` has fewer frames than requested during startup or a transient worker stall, output silence (`0.0f32`) or fade out over 32 samples rather than blocking or repeating stale frames.
2. **ML + DSP Worker Thread (Elevated RT):**
   - Wakes on a fixed-hop cadence (`480` samples = `10 ms` at `48 kHz`, or `960` samples = `20 ms`).
   - Reads the latest parameter snapshot from an atomic pointer/double-buffer (`ArcSwap` or `AtomicU32` bitcasts).
   - Runs optional WebRTC `AEC3` (`10 ms` frames, `64`-sample sub-blocks) + the 5-stage adaptive enhancement pipeline, then pushes the output frame to `SPSC_Out`.
3. **Control & Telemetry Thread (Non-RT):**
   - Runs OS device fingerprinting, the 7-second guided calibration wizard, RTF watchdog monitoring, and UI/CLI IPC.
   - Publishes updated `DeviceProfile` / EQ / attenuation parameters atomically to the worker.

### SPSC Ring Buffer Sizing & Clock-Drift Rule
Size `SPSC_In` and `SPSC_Out` to absorb worst-case OS jitter + 1 full inference hop without overflowing:
- For `10 ms` hops (`480` samples @ `48 kHz`) and `2.67 ms` (`128`-sample) OS callbacks, allocate **4×–8× hop capacity** (`1920`–`3840` samples per channel; `3840` = `80 ms` recommended headroom with `10–15 ms` nominal fill).
- Compensate clock drift between physical mic hardware clocks and virtual endpoint render clocks using continuous **Asynchronous Sample Rate Conversion (ASRC)** / dynamic fractional resampling (`rubato`) driven by smoothed ring-buffer fill level, preventing periodic glitches over multi-hour sessions.
- Track `xrun_in_overruns` and `xrun_out_underruns` via `AtomicU64` counters read by the Telemetry thread—never log them inside the callback.

---

## 2. OS Real-Time Thread Scheduling

Protect the ML + DSP worker thread from OS scheduler preemption during heavy foreground workloads (3D games, video encoding, IDE builds):

| OS | Scheduler Primitive | Exact Setup Sequence |
| :--- | :--- | :--- |
| **Windows** | **MMCSS** (`Avrt.dll`) | 1. Call `AvSetMmThreadCharacteristicsW(L"Pro Audio", &taskIndex)` on worker startup.<br>2. Call `AvSetMmThreadPriority(handle, AVRT_PRIORITY_CRITICAL)`.<br>3. Call `AvRevertMmThreadCharacteristics(handle)` on clean shutdown. |
| **macOS** | **AudioWorkgroups** (`os_workgroup_t`) | 1. Configure Mach real-time constraints via `thread_policy_set(mach_thread_self(), THREAD_TIME_CONSTRAINT_POLICY, ...)` **BEFORE** joining the workgroup.<br>2. Retrieve the host `coreaudiod` device workgroup and call `os_workgroup_join(wg, &token)` so the Mach kernel respects time-constraint deadlines.<br>3. Call `os_workgroup_leave(wg, &token)` on teardown. |
| **Linux** | **RTKit** (`org.freedesktop.RealtimeKit1`) | Use `libpipewire-module-rt` or request `SCHED_FIFO` / `SCHED_RR` priority over D-Bus for PipeWire client and ML worker threads without requiring root privileges. |

---

## 3. Platform Capture & Virtual Microphone Architecture

Never embed neural networks or heavy DSP inside kernel space (which risks BSODs and slows updates). Keep the OS driver layer **thin**—a zero-DSP virtual audio endpoint bridged to the user-space Wait-Free Rust Daemon.

| Platform | Low-Latency Capture | Virtual Mic Driver / Mechanism | Signing, Licensing & Sandbox Constraints |
| :--- | :--- | :--- | :--- |
| **Windows 10/11** | `WASAPI` via `IAudioClient3::InitializeSharedAudioStream` (`128` samples / `~2.67 ms` @ `48 kHz`) + `AUDCLNT_STREAMFLAGS_EVENTCALLBACK` | **Kernel-Mode KMDF ACX / WaveRT** `.sys` virtual endpoint (base on MS-PL `Windows-driver-samples` `SysVAD`/ACX). **UMDF is unsupported** for audio drivers. | **EV Code-Signing Cert** (FIPS 140-2 token/HSM, `~$280–$600+/yr`) + **Partner Center Attestation** (direct install, mins–hrs) or **HLK/WHQL** (Windows Update / enterprise, days–wks). |
| **macOS** | `CoreAudio` `AUHAL` (`kAudioDevicePropertyBufferFrameSize` `128–256` samples) or `AudioHardwareCreateAggregateDevice` | User-space Core Audio HAL **`AudioServerPlugIn`** `.driver` bundle in `/Library/Audio/Plug-Ins/HAL/` (`root:wheel`). **Never use `AudioDriverKit`** (physical USB/PCIe only). | **Apple Developer ID** + **Notarization**. **No Mac App Store** (sandbox blocks `/Library/Audio/Plug-Ins/HAL/`). Build clean-room from Apple sample (avoid GPLv3 BlackHole). |
| **Linux** | Native **PipeWire** (`PIPEWIRE_QUANTUM` `128–256` samples = `2.67–5.33 ms` @ `48 kHz`) | **`libpipewire-module-filter-chain`** exposing `media.class = Audio/Source` (PulseAudio fallback: `module-null-sink` + `module-remap-source`). | Pure user-space; zero kernel modules or signing required. |
| **Web** | **`AudioWorklet`** (fixed `128`-sample render quantum = `2.67 ms` @ `48 kHz`) | In-tab / in-app only (`onnxruntime-web` + WASM SIMD / WebGPU). `MediaStreamTrackProcessor` is Chromium-only (no Firefox). | No system-wide virtual mic from browser sandbox. |
| **Android** | **AAudio** / **Oboe** C++ wrapper; `AudioEffect` for session DSP | **Blocked system-wide** on non-rooted devices (`AudioFlinger` capture isolation; `MODIFY_AUDIO_ROUTING` / `CAPTURE_AUDIO_OUTPUT` are `signature\|privileged`). | Ship as **in-app SDK** only (Oboe + LiteRT/ORT). |
| **iOS** | **`AVAudioEngine`**, **`AVAudioSession`**, **AUv3** | **Blocked system-wide** (App Sandbox forbids third-party Core Audio HAL `AudioServerPlugIn` bundles). | Ship as **in-app SDK / AUv3** extension only. |

### Why Not Windows APO-Only Injection?
Third-party APO registration via `FxProperties` registry keys (used by Equalizer APO) is unsupported for third-party virtual mics and frequently resets across major Windows 11 feature updates (e.g., **23H2 → 24H2**). Use OEM INF/HSA only for hardware OEMs; use a thin **KMDF ACX/WaveRT** virtual driver for universal software products.

For deep OS driver details, `IAudioClient3` vs. Exclusive mode, and macOS `VoiceProcessingIO` conflicts, see [os-audio-internals.md](references/os-audio-internals.md).

---

## 4. Starting Platform Strategy (Option 1 vs. Option 2)

When planning a new universal microphone product:
1. **Option 1 — Desktop-First (Windows KMDF + macOS `AudioServerPlugIn`):**
   - Captures `>90%` of desktop conferencing, streaming, and podcasting users from Day 1.
   - Front-loads FIPS 140-2 EV certificate procurement, KMDF `SysVAD`/ACX driver work, HLK/Attestation signing, and macOS Notarization before rapid DSP/ML iteration.
2. **Option 2 — Linux / Web Prototype → Desktop Driver Shells (Recommended):**
   - Build a platform-agnostic Rust/C++ core (`tract` / `ort` + SPSC ring buffer) with zero driver-signing friction.
   - Validate end-to-end in live calls within days on **Linux PipeWire** (`Audio/Source`) and Web `AudioWorklet` demos.
   - Parallelize Windows KMDF and macOS `AudioServerPlugIn` shells once the DSP/ML latency budget is proven.

---

## 5. Double-Processing & Wireless Codec Guardrails

### Preventing Double-Processing in Conferencing Apps
Conferencing apps (**Discord Krisp**, **Zoom**, **Microsoft Teams**, **Google Meet**) and browser `getUserMedia()` defaults (`noiseSuppression: true`, `echoCancellation: true`, `autoGainControl: true`) stack proprietary NS/AEC/AGC on top of your virtual mic, causing **spectral hollowing**, **AGC pumping**, and **consonant clipping**.
- **Desktop Session Detection:** Poll active audio clients via `IAudioSessionManager2` (Windows), `AudioObject` client lists (macOS), or PipeWire node links (Linux). When a conferencing app opens the virtual mic, surface exact UI toggles instructing the user to disable built-in noise suppression/AGC.
- **Web SDKs:** Explicitly pass `{ noiseSuppression: false, echoCancellation: false, autoGainControl: false }` to `getUserMedia()`.
- **macOS `VoiceProcessingIO`:** Disable `kAudioUnitSubType_VoiceProcessingIO` whenever your neural AEC/NS is active.

### Handling Bluetooth HFP vs. LE Audio
Wireless headsets often drop to mono narrowband/wideband before audio reaches your engine:
- **Classic HFP CVSD (`8 kHz`) & mSBC (`16 kHz`):** Universal across all OSes, imposing hard `4 kHz` / `8 kHz` Nyquist ceilings. Detect HFP transport/sample-rate metadata and conditionally enable causal Bandwidth Extension (`AP-BWE`).
- **HFP 1.9 LC3-SWB (`32 kHz`):** Emerging on BT 5.3+ stacks; `16 kHz` Nyquist, still mono.
- **LE Audio (`LC3` / `TMAP`, up to `48 kHz` stereo + concurrent mic):** Supported on Windows 11 22H2+, Android 13+, and Linux (BlueZ 5 / PipeWire), but **not natively supported on macOS or iOS**. Never assume `48 kHz` wireless input on Apple platforms.

See [double-processing-and-bluetooth.md](references/double-processing-and-bluetooth.md) for per-app setup checklists and codec fallback rules.

---

## 6. Real-Time Audio PR Verification Checklist

Before approving any change to capture, callback, or virtual-driver code:
1. **Callback Audit:** Inspect every function reachable from the OS audio callback for heap allocations, locks, syscalls, or logging macros.
2. **Latency Budget:** Verify `IAudioClient3` / `AUHAL` / PipeWire quantum size, SPSC ring buffer capacity, and end-to-end latency (`Mode 1 ≤ 28 ms`, `Mode 2 ≤ 55 ms`).
3. **1-Hour Soak Test:** Run a 60-minute continuous stream under foreground CPU load with MMCSS / `os_workgroup_t` / RTKit enabled and confirm zero XRuns.
4. **Cross-References:** Align with [system-design.md](../../ARCHITECTURE/system-design.md) and [performance-strategy.md](../../ARCHITECTURE/performance-strategy.md).

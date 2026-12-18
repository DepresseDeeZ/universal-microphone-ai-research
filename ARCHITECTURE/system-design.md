# System Design: Universal AI Microphone Enhancement Engine

*Last Updated: 2026-12-18*

This document defines the end-to-end system architecture for the **Universal AI Microphone Enhancement Engine**, spanning physical microphone capture, wait-free real-time processing, thin OS-native virtual microphone drivers, and application-level double-processing prevention.

## 1. End-to-End Signal & Control Flow

```mermaid
flowchart LR
    Mic["Physical Microphone (USB / XLR / MEMS / BT HFP)"] --> Capture["OS Audio Capture (WASAPI IAudioClient3 / CoreAudio AUHAL / PipeWire)"]
    Loopback["Speaker Loopback Reference (Optional)"] --> Capture
    Capture -->|"OS RT Callback Thread"| SPSC_In["Lock-Free SPSC Ring Buffer (In)"]
    SPSC_In -->|"10 ms / 20 ms Frames"| Worker["ML + DSP Worker Thread (MMCSS / Workgroup / RTKit)"]
    Worker -->|"AEC3 (Optional) -> 5-Stage Pipeline"| SPSC_Out["Lock-Free SPSC Ring Buffer (Out)"]
    SPSC_Out -->|"OS RT Callback Thread"| Driver["Thin Virtual Mic Driver (KMDF ACX/WaveRT / HAL AudioServerPlugIn / PipeWire Source)"]
    Driver --> Apps["Target Apps (Discord / Zoom / Teams / Meet / OBS / Games)"]
    Wizard["Double-Processing Avoidance Wizard"] -.->|"Detects & Guides App/Browser Settings"| Apps
```

## 2. Core Architectural Layers

### 2.1 Physical Capture & OS Audio HAL
`[Proven Implementation]` To minimize capture-side buffering without requiring exclusive hardware locks (such as Steinberg ASIO, which blocks multi-app desktop usage), the engine captures audio in shared low-latency mode:
- **Windows:** `WASAPI` via `IAudioClient3::InitializeSharedAudioStream` using the hardware's minimum supported fundamental period (typically 2.67 ms–10 ms at 48 kHz).
- **macOS:** `CoreAudio` `AUHAL` Audio Unit with `kAudioDevicePropertyBufferFrameSize` tuned to 128–256 samples (2.67–5.33 ms at 48 kHz).
- **Linux:** `PipeWire` native stream with `PIPEWIRE_QUANTUM` negotiated at 128 or 256 samples (48 kHz).

When speaker-bleed cancellation is enabled, a secondary `WASAPI` loopback / `CoreAudio` tap / `PipeWire` monitor stream feeds the far-end reference into the daemon for WebRTC `AEC3` processing.

### 2.2 Wait-Free Rust Daemon
`[Engineering Recommendation]` All audio routing, DSP, and neural inference live inside a single-process **Wait-Free Rust Daemon** decoupled from the virtual driver via shared memory / IPC or hosted directly in user space:
- **OS Audio Callback Thread (Hard Real-Time):** Strictly wait-free per Ross Bencina's real-time audio rules (no heap allocations, no mutexes, no syscalls, no logging). Reads input frames and pushes them into a lock-free **SPSC Ring Buffer**; pops processed frames from the output SPSC Ring Buffer into the virtual microphone sink.
- **ML + DSP Worker Thread:** Elevated via `MMCSS` (`Pro Audio` on Windows), `AudioWorkgroups` (macOS), or `RTKit` (Linux). Consumes fixed-hop frames (10 ms at 48 kHz = 480 samples), executes optional `AEC3`, runs the 5-stage adaptive enhancement pipeline (see [enhancement-pipeline.md](enhancement-pipeline.md)), and writes back to the output SPSC Ring Buffer.
- **Control & Telemetry Thread (Non-Real-Time):** Handles device fingerprinting, the 7-second guided calibration workflow (see [device-calibration.md](device-calibration.md)), RTF watchdog monitoring, and UI/CLI IPC via atomic parameter snapshots.

### 2.3 Thin Virtual Microphone Driver Layer
`[Engineering Recommendation]` Rather than embedding DSP or ML inside kernel space (which risks BSODs and complicates updates) or relying solely on fragile per-device APOs, the OS driver layer is intentionally **thin**—acting purely as a zero-DSP virtual audio endpoint bridged to the Rust daemon:

| Platform | Driver Architecture | Privilege / Signing | Reference Base |
| :--- | :--- | :--- | :--- |
| **Windows 10/11** | Kernel-Mode **KMDF ACX / WaveRT** `.sys` virtual capture endpoint | Kernel-mode; requires EV Code Signing + Microsoft Attestation/WHQL | Microsoft `Windows-driver-samples` (SysVAD / ACX, MS-PL) |
| **macOS** | User-Space Core Audio HAL **`AudioServerPlugIn`** `.driver` bundle in `/Library/Audio/Plug-Ins/HAL/` | Runs inside `coreaudiod` sandbox; Apple Developer ID + notarization | Clean-room implementation from Apple `AudioServerPlugIn` sample (no GPL BlackHole code) |
| **Linux** | Native **PipeWire** virtual `Audio/Source` node (`libpipewire`) | User-space daemon; no kernel module or root privileges required | PipeWire native API |

See [ADR-003](decisions.md#adr-003-windows-thin-kmdf-acxwavert-virtual-mic-driver-vs-apo-only) for the rationale behind choosing a thin KMDF driver over APO-only injection on Windows.

### 2.4 Application Ecosystem & Double-Processing Avoidance
`[Verified Science]` Stacking the engine's neural enhancement with built-in application DSP (e.g., Discord Krisp, Zoom background suppression, Teams/Meet browser WebRTC `NS`/`AGC`/`AEC`) degrades speech naturalness, causes "underwater" double-suppression pumping, and inflates end-to-end latency.

To prevent this, the system includes a **Double-Processing Avoidance Wizard**:
- **Process & Endpoint Detection:** Monitors active audio clients (Discord, Zoom, Microsoft Teams, Chrome/Edge/Firefox WebRTC tabs, OBS Studio, game engines) via OS audio session APIs (`IAudioSessionManager2` on Windows, `AudioObject` client lists on macOS, PipeWire node links on Linux).
- **Guided Configuration & Auto-Checks:** Prompts users with exact per-app toggles to disable redundant `Noise Suppression`, `Echo Cancellation` (when our `AEC3` is active), and `Automatic Gain Control` when selecting the Universal AI Virtual Microphone.
- **Browser Constraints:** Flags Chromium/Firefox `getUserMedia` constraints (`echoCancellation: false`, `noiseSuppression: false`, `autoGainControl: false`) for web-based studio/podcast tools.

## 3. Cross-References
- **Enhancement Pipeline:** [enhancement-pipeline.md](enhancement-pipeline.md)
- **Device Calibration:** [device-calibration.md](device-calibration.md)
- **Model Selection & RTF Watchdog:** [model-selection.md](model-selection.md)
- **Performance & Threading:** [performance-strategy.md](performance-strategy.md)
- **Architecture Decisions:** [decisions.md](decisions.md)
- **Glossary:** [../REFERENCES/glossary.md](../REFERENCES/glossary.md)

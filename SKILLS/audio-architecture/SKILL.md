---
name: audio-architecture
description: "Use when designing, reviewing, or debugging the Universal AI Microphone Enhancement Engine system topology, Rust daemon and Tauri v2 control plane, thin OS virtual microphone drivers (KMDF ACX/WaveRT, CoreAudio AudioServerPlugIn, PipeWire), lock-free SPSC ring-buffer IPC, atomic config snapshots, hot-plug format renegotiation, RTF watchdog fallback ladders, or Architecture Decision Records (ADRs)."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Audio Architecture

This skill governs the structural, real-time, and cross-platform architecture of the **Universal AI Microphone Enhancement Engine**. It enforces strict separation between hard real-time OS audio callbacks, the elevated ML/DSP worker thread, the non-real-time Tauri v2 UI/control plane, and thin OS-native virtual microphone drivers.

## Core Architectural Invariants

1. **Hybrid DSP + Neural Split (`ADR-001`):** Deterministic DSP handles Stage 1 (Front-End Hygiene), Stage 3 (Calibrated Min-Phase EQ ±6 dB & Dynamic EQ), Stage 4 (De-esser, Phase Rotator, Soft-Knee Compressor, VAD Leveler), and Stage 5 (Downward Expander & `-1.0 dBTP` True-Peak Limiter). Neural networks handle Stage 2 (Joint Denoise/Dereverb + conditional causal `AP-BWE`) only.
2. **Rust Core + Thin OS Shims (`ADR-002`, `ADR-003`):** All audio routing, DSP, and inference run in a single-process **Wait-Free Rust Daemon** (`sonos/tract` for Mode 1/2 CPU streaming; `pykeio/ort` for Mode 3 offline/GPU batching). OS virtual drivers are **zero-DSP** endpoints.
3. **Wait-Free Audio Callbacks (Ross Bencina Rules):** OS audio callback threads must never allocate/free heap memory, acquire mutexes/locks, perform syscalls/I/O/logging, or execute unbounded loops.
4. **Tauri v2 Control Plane Separation:** The Tauri v2 frontend communicates with the Rust daemon exclusively over asynchronous IPC commands that mutate **lock-free atomic config snapshots**—never touching audio ring buffers directly.
5. **No Kernel DSP or ML:** Never place neural inference, STFTs, or complex DSP inside Windows kernel-mode drivers (`KMDF ACX/WaveRT`) or macOS `coreaudiod` plugins beyond lock-free ring-buffer shuttling.

## 1. System Topology & Threading Model

```
[Physical Mic] ──(OS RT Capture Callback)──▶ [SPSC Ring In]
                                                  │
[Speaker Loopback] ───────────────────────────────▼
                                        (ML + DSP Worker Thread)
                                        (MMCSS / Workgroup / RTKit)
                                                  │
[Tauri v2 UI / CLI] ──(Atomic Snapshot)──▶ [SPSC Ring Out]
                                                  │
                                     (OS RT Virtual Mic Callback) ──▶ [Thin Virtual Driver] ──▶ [Discord / Zoom / OBS]
```

### Threading & Scheduling Responsibilities

| Layer / Thread | OS Scheduling Mechanism | Allowed Operations | Forbidden Operations |
| :--- | :--- | :--- | :--- |
| **OS Capture / Render Callback** | Hard Real-Time OS Audio Thread | Read/write pre-allocated SPSC ring buffers (`rtrb`/`ringbuf`), increment `AtomicU64` xrun counters | `malloc`/`free`, `Box::new`, `Vec::push`, `Mutex`/`RwLock`, `println!`, file/network I/O, neural inference |
| **ML + DSP Worker** | Windows: `MMCSS` (`AvSetMmThreadCharacteristicsW("Pro Audio")`, `AVRT_PRIORITY_CRITICAL`)<br>macOS: `AudioWorkgroups` (`os_workgroup_join`) + `THREAD_TIME_CONSTRAINT_POLICY`<br>Linux: `RTKit` D-Bus `SCHED_FIFO` / `SCHED_RR` | Fixed-hop 10 ms (480-sample @ 48 kHz) `AEC3` + 5-stage pipeline, load atomic config snapshot, 20 ms equal-power Hann crossfade on model switch | Blocking UI IPC, synchronous disk writes, dynamic graph reallocation during streaming |
| **Control & Telemetry (Tauri v2)** | Normal User-Space Thread | Device fingerprinting, 7-second guided calibration, Double-Processing Avoidance Wizard, `ArcSwap` snapshot updates, anonymized telemetry | Direct access to RT audio slices or blocking the ML worker |

## 2. Physical Capture & Thin Virtual Microphone Driver Matrix

To avoid exclusive hardware locks (such as Steinberg ASIO, which blocks multi-app desktop usage), capture runs in shared low-latency mode:
- **Windows:** `WASAPI` `IAudioClient3::InitializeSharedAudioStream` at the hardware's minimum fundamental period (2.67–10 ms @ 48 kHz).
- **macOS:** `CoreAudio` `AUHAL` Audio Unit with `kAudioDevicePropertyBufferFrameSize` tuned to 128–256 samples (2.67–5.33 ms @ 48 kHz).
- **Linux:** Native `PipeWire` stream with `PIPEWIRE_QUANTUM` negotiated at 128 or 256 samples (48 kHz).

| Platform | Virtual Driver Architecture | Privilege & Signing | Reference & License Hygiene |
| :--- | :--- | :--- | :--- |
| **Windows 10/11** | Thin **KMDF `ACX` / `WaveRT`** `.sys` virtual capture endpoint | Kernel-mode; EV FIPS 140-2 + Microsoft Attestation / WHQL (`ADR-005` MVP-B) | Microsoft `Windows-driver-samples` (SysVAD / ACX, `MS-PL`). Never APO-only as primary (`ADR-003`). |
| **macOS** | User-Space Core Audio HAL **`AudioServerPlugIn`** `.driver` in `/Library/Audio/Plug-Ins/HAL/` | Runs in `coreaudiod` sandbox; Apple Developer ID + notarization | Clean-room implementation from Apple `AudioServerPlugIn` sample. **Never** use `GPLv3` BlackHole code (`ADR-006`). |
| **Linux** | Native **PipeWire** virtual `Audio/Source` node (`libpipewire`) | User-space daemon; zero kernel modules or root required | PipeWire native API. **Never** bundle `GPLv3` EasyEffects/NoiseTorch code. |

## 3. Wait-Free SPSC IPC & Atomic Config Snapshots

- **Audio Ring Buffers:** Use pre-allocated lock-free Single-Producer Single-Consumer (`SPSC`) ring buffers (`rtrb` or `ringbuf`) between capture callback → ML worker (`SPSC_In`) and ML worker → virtual mic render callback (`SPSC_Out`).
  - Size both rings to **8× the 10 ms worker hop** (3,840 samples @ 48 kHz `f32`) to absorb OS scheduler bursts while maintaining Mode 1 (`17–28 ms`) or Mode 2 (`33–55 ms`) latency budgets.
  - Pre-prime `SPSC_Out` with 1 frame (10 ms) of silence at stream start to prevent first-tick underruns.
- **Control Parameter Updates:** Use `ArcSwap` for multi-field structs (calibration EQ biquads, mode enum, target LUFS) and `AtomicU32` bitcasts for scalar gains/toggles. The control thread builds and validates a new immutable snapshot off-thread and swaps the pointer; the ML worker loads it once per 10 ms frame.
  - **RT Drop Guard:** Keep a shadow `Arc` on the control thread until the next epoch (or reap old `Arc`s off-thread) so the ML worker never executes `Drop` deallocation on the real-time thread.
- **Cross-Process Driver IPC (Windows/macOS):** Shuttle raw PCM over shared memory (`SHM` / mapped MDL) paired with lock-free atomic read/write indices. Never use blocking named pipes or synchronous RPC inside the driver's RT render path.

## 4. Hot-Plug & Format Renegotiation

Physical microphones disconnect, sleep, or switch sample rates (e.g., Bluetooth HFP dropping from 48 kHz A2DP to 16 kHz/8 kHz SCO, or USB DACs toggling 44.1 ↔ 48 kHz) while Discord/Zoom holds the virtual microphone open.

1. **Persistent Virtual Endpoint:** The virtual microphone exposed to applications stays locked at **48 kHz** regardless of physical mic state. Never unregister or reset the virtual endpoint when a physical mic is unplugged.
2. **Graceful Silence Hold:** On `AUDCLNT_E_DEVICE_INVALIDATED` (Windows), `kAudioHardwarePropertyDevices` change (macOS), or PipeWire node removal:
   - Apply a 20 ms fade-out and emit zero-filled frames into `SPSC_Out` so downstream apps never crash, hang, or emit harsh static.
   - Tear down and re-open the physical capture stream strictly on the **Control Thread**.
3. **Sample-Rate & Bandwidth Renegotiation:**
   - If the newly attached physical mic runs at 16 kHz, 44.1 kHz, or 96 kHz, insert a deterministic polyphase resampler (`rubato` / sinc) in the capture adapter to normalize to **48 kHz** before Stage 1.
   - Re-evaluate `effective_bandwidth`: if `< 14 kHz` (e.g., BT HFP or VPU), arm conditional causal `AP-BWE` in Stage 2; otherwise bypass `AP-BWE`.

## 5. RTF Watchdog & Graceful Fallback Ladder

Real-Time Factor ($\text{RTF} = T_{\text{proc}} / T_{\text{audio}}$) is measured continuously on the ML worker over a **1-second sliding window**. Healthy target envelope: **$\text{RTF} < 0.15$** (leaving $\ge 85\%$ CPU headroom for games, video calls, and OS tasks).

| Current Tier | Trigger Condition | Fallback Target | Transition Behavior |
| :--- | :--- | :--- | :--- |
| **Mode 2:** `DF3` + `AP-BWE` | $\text{RTF} \ge 0.35$ sustained 1.5 s | Disable `AP-BWE` (`DF3` only) | 20 ms equal-power Hann crossfade |
| **Mode 2:** `DF3` only | $\text{RTF} \ge 0.45$ sustained 1.0 s | **Mode 1:** `DF3-LL` | 20 ms equal-power Hann crossfade |
| **Mode 1:** `DF3-LL` | $\text{RTF} \ge 0.55$ sustained 1.0 s | `RNNoise v0.2` (0.04 GMACs/s) | 20 ms equal-power Hann crossfade |
| **`RNNoise v0.2`** | $\text{RTF} \ge 0.70$ or Ring Underrun | `WebRTC NS` + Deterministic DSP | Immediate crossfade |
| **`WebRTC NS`** | Critical CPU Contention | Clean Hard Bypass (Stage 1 Hygiene only) | Zero-click fade |

- **Hysteresis (Anti-Flapping):** Upgrading back up the ladder requires **$\text{RTF} < 0.10$ sustained for 10 consecutive seconds**.

## 6. Privacy-Safe Observability & ADR Discipline

- **Allowed Telemetry (Opt-In Only):** RTF percentiles (`p50`/`p95`/`p99`), SPSC ring underruns/overruns (xruns), end-to-end latency estimates, active watchdog tier, hardware `VID/PID`, and anonymized calibration parameters (1/3-octave EQ gains, $RT_{60}$, WADA-SNR).
- **Forbidden Telemetry:** Raw audio buffers, enhanced audio buffers, reconstructible STFT frames, transcripts, or user-identifiable file paths.
- **Tauri v2 UI Visualization:** Compute 10–30 Hz RMS/LUFS and spectrum summaries in Rust; never stream raw PCM frames over Tauri IPC to the WebView.
- **ADR Discipline:** All structural changes must align with `ADR-001` through `ADR-006` in [decisions.md](../../ARCHITECTURE/decisions.md). Challenging an accepted ADR requires a written trade-off analysis comparing at least **2 concrete alternatives** before drafting a superseding ADR.

## 7. Common Architectural Anti-Patterns (Reject on Review)

| Anti-Pattern | Why It Fails | Correct Pattern |
| :--- | :--- | :--- |
| Running `Mutex::lock()` or `println!` in WASAPI/CoreAudio callback | Priority inversion and syscall stalls cause 5+ ms dropouts and audible clicks | Pre-allocated lock-free SPSC ring buffers + atomic counters |
| Embedding `DF3` or EQ inside Windows `.sys` kernel driver | Risks BSODs, fails minimal kernel attack surface, slows iteration | Thin zero-DSP `KMDF ACX/WaveRT` driver shuttling PCM to Rust daemon |
| Using `pykeio/ort` GPU EP for 10 ms Mode 1/2 frames | Host-to-device PCIe/DMA copy + kernel launch exceeds compute time | Use pure-Rust `sonos/tract` on CPU SIMD for Mode 1/2; `ort` for Mode 3 batching |
| Using APO-only injection as primary Windows virtual mic | Fragile `.inf` binding, reset by Windows Updates, cannot hot-swap behind one endpoint | Persistent thin `KMDF ACX/WaveRT` virtual capture device (`ADR-003`) |

## References & Related Docs

- Deep implementation patterns (SPSC sizing, `ArcSwap` schemas, hot-plug state machine, Tauri v2 command boundary): [architecture-patterns.md](references/architecture-patterns.md)
- System topology: [system-design.md](../../ARCHITECTURE/system-design.md)
- Architecture Decision Records: [decisions.md](../../ARCHITECTURE/decisions.md)
- Performance & threading: [performance-strategy.md](../../ARCHITECTURE/performance-strategy.md)
- Model ladder & watchdog: [model-selection.md](../../ARCHITECTURE/model-selection.md)
- Architecture review workflow: [review-architecture.md](../../WORKFLOWS/review-architecture.md)

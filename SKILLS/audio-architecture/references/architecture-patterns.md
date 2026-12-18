# Audio Architecture Patterns & Implementation Reference

*Last Updated: 2026-12-18*

This reference provides concrete engineering patterns for implementing the wait-free Rust daemon, Tauri v2 control boundary, hot-plug renegotiation, and RTF watchdog described in [SKILL.md](../SKILL.md).

## 1. Wait-Free SPSC Ring Buffer Sizing

At 48 kHz mono `f32`, one 10 ms frame is **480 samples (1,920 bytes)**.

- **OS Capture Callback → ML Worker (`SPSC_In`):**
  - OS callbacks arrive in hardware/quantum bursts (e.g., 128 samples = 2.67 ms on CoreAudio/PipeWire, or 144–480 samples on WASAPI `IAudioClient3`).
  - Size `SPSC_In` to **8× the worker hop** (3,840 samples = 80 ms capacity) so a temporary OS burst never overflows, while keeping nominal fill level at **10–15 ms** (1 hop + jitter margin).
- **ML Worker → Virtual Mic Render Callback (`SPSC_Out`):**
  - Pre-prime `SPSC_Out` with **1 frame (10 ms) of silence** at stream start so the virtual mic render callback never underruns on its first tick.
  - Size `SPSC_Out` to **8× the worker hop** (3,840 samples). If the render callback detects an underrun, it outputs `0.0` (or repeats a 5 ms fade-to-zero tail) and increments an atomic `AtomicU64` xrun counter—never blocking or logging.

## 2. Atomic Config Snapshot Pattern (`ArcSwap` + Bitcasts)

The Tauri v2 control plane and 7-second calibration engine update DSP parameters asynchronously without pausing the ML worker:

```rust
// Conceptual snapshot structure (non-RT allocates, RT only loads)
pub struct EngineConfigSnapshot {
    pub mode: OperatingMode,          // Mode1_LL | Mode2_Studio | Bypass
    pub enable_aec3: bool,
    pub enable_ap_bwe: bool,
    pub eq_biquads: [BiquadCoeffs; 8], // Stage 3 min-phase EQ (clamped ±6 dB)
    pub target_lufs: f32,             // -16.0 or -18.0
    pub bypass_stage2: bool,
}
```

- **Control Thread:** Clones current `EngineConfigSnapshot`, mutates fields, validates bounds (e.g., clamps EQ gains to `[-6.0, +6.0]` dB), and calls `config_handle.store(Arc::new(next))`.
- **ML Worker Thread:** Calls `let cfg = config_handle.load();` once at the top of every 10 ms frame loop.
- **Note on `Arc` Drop:** To guarantee the ML worker never triggers `Arc` deallocation on a real-time thread if it happens to hold the last reference, either keep a shadow `Arc` on the control thread until the next epoch or use a dedicated garbage-collector/reaper on the control thread.

## 3. Tauri v2 Control Plane Boundary

Tauri v2 hosts the UI (calibration wizard, Double-Processing Avoidance Wizard, live meter display, mode selector) and communicates with the Rust daemon:

| Boundary Direction | Mechanism | Payload / Constraints |
| :--- | :--- | :--- |
| **UI → Daemon** | Tauri `#[tauri::command]` | Mode switch, calibration start/abort, per-stage bypass, manual EQ tweak. Validates inputs before updating `ArcSwap`. |
| **Daemon → UI** | Throttled Tauri `emit` (10–30 Hz) | Atomic read of RMS/LUFS input/output levels, gain reduction dB, current RTF, active watchdog tier, xrun count, detected app DSP warnings. |
| **Forbidden** | Streaming raw PCM to WebView | Never send raw audio frames to the JS/WebView layer for visualization; compute 30 Hz RMS/spectrum summaries in Rust and emit small `f32` arrays only. |

## 4. Hot-Plug & Sample-Rate Renegotiation State Machine

```mermaid
stateDiagram-v2
    [*] --> Streaming: Physical Mic Active (48 kHz)
    Streaming --> DeviceLost: AUDCLNT_E_DEVICE_INVALIDATED / CoreAudio / PipeWire Event
    DeviceLost --> SilenceHold: Fade-out 20 ms -> Zero-fill SPSC_Out (Virtual Mic stays alive)
    SilenceHold --> Reconnecting: Control Thread probes default/preferred physical mic
    Reconnecting --> ResampleCheck: New physical mic opened
    ResampleCheck --> Streaming: 48 kHz native (direct) OR != 48 kHz (insert sinc resampler + re-eval AP-BWE)
    Reconnecting --> SilenceHold: No physical mic available (backoff 500 ms)
```

- **Key Rule:** The virtual microphone endpoint (`KMDF ACX`, `AudioServerPlugIn`, or PipeWire `Audio/Source`) **never** unregisters during physical mic hot-swaps. Downstream apps (Discord, Zoom, OBS) experience uninterrupted 48 kHz stream continuity.

## 5. Cross-Platform Observability Ring

- Use a lock-free telemetry ring or atomic counters (`AtomicU64` for `xrun_count`, `AtomicU32` bitcast `f32` for `rtf_1s_avg` and `rtf_peak`).
- Any structured log (e.g., device `VID/PID` change, watchdog tier transition) is pushed as a fixed-size enum event into a non-blocking MPSC/SPSC event ring and formatted/written by the **Control Thread**—never inside the RT callback or ML worker hot loop.

## 6. ADR Review Checklist

Before approving any architecture PR:
1. Does it preserve `ADR-001` (Hybrid DSP + Neural) without pushing deterministic DSP into neural weights or neural ops into kernel space?
2. Does it preserve `ADR-002` (`tract` for Mode 1/2 CPU streaming, `ort` for Mode 3/GPU)?
3. Does it preserve `ADR-003` (thin virtual driver on Windows/macOS/Linux rather than fragile APO-only)?
4. Does it preserve `ADR-004` (no diffusion/generative models in live Mode 1/2)?
5. Does it preserve `ADR-005` (MVP-A core before MVP-B kernel driver)?
6. Does it preserve `ADR-006` (strict `MIT`/`Apache-2.0`/`BSD-3-Clause`/`MS-PL` SPDX compliance for both code and weights)?

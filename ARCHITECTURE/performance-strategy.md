# Real-Time Performance, Threading & Quantization Strategy

*Last Updated: 2026-12-18*

Real-time audio fails when average throughput looks fast on paper but worst-case tail latency causes a single buffer deadline miss. This document defines the wait-free threading rules, OS real-time scheduling, inference runtime selection (`tract` vs. `ort`), and quantization guardrails.

## 1. Ross Bencina's Wait-Free Audio Callback Rules

`[Verified Science]` The OS audio callback thread (reading from `WASAPI`/`CoreAudio`/`PipeWire` and writing to the virtual mic) is a **hard real-time** context. A single 5 ms stall produces audible clicks, dropouts, or driver resets. The callback thread **must never**:
1. **Allocate or free heap memory** (`malloc`, `free`, `Box::new`, `Vec::push`, `String` growth).
2. **Acquire locks or blocking primitives** (`Mutex`, `RwLock`, `Condvar`, `park`/`unpark`).
3. **Perform syscalls, I/O, or logging** (file writes, stdout/stderr, network calls, allocations inside `println!`).
4. **Execute unbounded loops** or variable-time neural inference directly on the callback stack.

### Decoupling Pattern
`[Proven Implementation]` All communication between the OS callback thread, the ML/DSP worker thread, and the UI/control thread uses:
- **Audio Data:** Pre-allocated lock-free **SPSC Ring Buffers** (`rtrb` or `ringbuf` in Rust) sized to absorb worker jitter without overflowing.
- **Control Parameters:** Lock-free atomic snapshots (`ArcSwap` or double-buffered `AtomicU32` bitcasts) updated by the control thread and read without blocking by the worker.

## 2. OS Real-Time Thread Scheduling

`[Proven Implementation]` To protect the ML/DSP worker thread from OS scheduler preemption during heavy foreground workloads (e.g., 3D games or video encoding), the worker thread registers with each OS's real-time audio scheduler:

| OS | Mechanism | Configuration |
| :--- | :--- | :--- |
| **Windows** | **MMCSS** (`Avrt.dll`) | `AvSetMmThreadCharacteristicsW("Pro Audio")` + `AvSetMmThreadPriority(..., AVRT_PRIORITY_CRITICAL)` |
| **macOS** | **AudioWorkgroups** (`os_workgroup_t`) | Join the host `CoreAudio` device workgroup (`os_workgroup_join`) + Mach `THREAD_TIME_CONSTRAINT_POLICY` |
| **Linux** | **RTKit** (`org.freedesktop.RealtimeKit1`) | Request `SCHED_FIFO` / `SCHED_RR` priority via D-Bus for the PipeWire client and ML worker threads |

## 3. Inference Runtime Strategy: `sonos/tract` vs. `pykeio/ort`

`[Engineering Recommendation]` Choosing between pure-Rust `tract` and ONNX Runtime (`ort`) depends on frame size, hardware target, and Execution Provider (EP) dispatch overhead:

| Dimension | `sonos/tract` (Pure Rust) | `pykeio/ort` (ONNX Runtime Bindings) |
| :--- | :--- | :--- |
| **Dependencies & Binary** | Zero C++/Python dependencies; static single binary; trivial cross-compilation | Requires native `onnxruntime` shared/static libs + platform EP DLLs (`DirectML`, `CUDA`, `CoreML`) |
| **10 ms Streaming Dispatch Overhead** | **Very low** — tight Rust loop on CPU SIMD (`AVX2`/`NEON`), zero host-to-device DMA | **Higher on GPU/NPU EPs** — PCIe/DMA copy + kernel launch latency per 10 ms frame can exceed compute time for small models (< 5M params) |
| **Stateful GRU/Conv Streaming** | Native streaming/pulsing support with explicit state tensors | Requires manual I/O state-tensor threading across `Session::run` calls |
| **Recommended Role** | **Default for Mode 1 & Mode 2 CPU streaming** (`DF3`, `DF3-LL`, `RNNoise`) | **Mode 3 Offline Batching** (`MossFormer2`, `Resemble Enhance`) via `CUDA`/`DirectML`/`CoreML`, or NPU offload where EP overhead is amortized |

## 4. Quantization & STFT Precision Hazards (`FP16` vs. `INT8` PTQ)

`[Verified Science]` Naive post-training quantization (PTQ) frequently degrades speech enhancement models far more severely than image classifiers:
- **STFT / iSTFT & Phase Sensitivity:** Speech enhancement spans > 80 dB of dynamic range between voiced peaks and quiet consonant tails. Quantizing STFT/iSTFT, complex ERB masks, or trigonometric phase ops to `FP16` or `INT8` introduces quantization floor noise, phase drift, and metallic "zipper" artifacts.
- **`FP16` Policy:** Safe for internal Conv/GRU weights on GPUs/NPUs **only** when STFT/iSTFT and mask multiplication remain in `FP32` (mixed-precision graph).
- **`INT8` PTQ Policy:** **Do not ship `INT8` PTQ** for speech enhancement without Quantization-Aware Training (QAT) or per-channel dynamic calibration, and always gate with `DNSMOS P.835` + `ViSQOL v3` + listening tests (see [../WORKFLOWS/optimize-realtime-pipeline.md](../WORKFLOWS/optimize-realtime-pipeline.md)).

## 5. Cross-References
- **System Design:** [system-design.md](system-design.md)
- **Model Selection:** [model-selection.md](model-selection.md)
- **Optimize Pipeline Workflow:** [../WORKFLOWS/optimize-realtime-pipeline.md](../WORKFLOWS/optimize-realtime-pipeline.md)
- **Glossary:** [../REFERENCES/glossary.md](../REFERENCES/glossary.md)

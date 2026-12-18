# Inference Performance, Quantization & Real-Time Threading Analysis

*Last Updated: 2026-12-18*

This document evaluates neural inference runtimes, causal state caching, quantization trade-offs, lock-free real-time threading rules, and operational latency/compute budgets.

---

## 1. Inference Runtime Comparison

| Runtime | License | Language / Ecosystem | Execution Providers / Hardware Accel | Key Strengths & Constraints |
| :--- | :--- | :--- | :--- | :--- |
| **`sonos/tract`** | MIT / Apache-2.0 | Pure Rust | CPU (SIMD: AVX2, NEON) | Zero C++/Python dependencies; streaming-native; ideal for deterministic, lightweight causal models (e.g., DeepFilterNet, GTCRN) ([GitHub Projects](../REFERENCES/github-projects.md)) |
| **`pykeio/ort` / ONNX Runtime** | MIT / Apache-2.0 | Rust / C++ / JS (`onnxruntime-web`) | DirectML, CUDA, TensorRT, CoreML, OpenVINO, QNN | Broadest NPU/GPU Execution Provider (EP) coverage; best choice when offloading heavier models to Windows DirectML/OpenVINO or macOS CoreML ([Licenses](../REFERENCES/licenses.md)) |
| **Apple Core ML (`MLState`)** | Apple SDK | Swift / Obj-C / C++ | Apple Neural Engine (ANE), GPU, CPU | Native stateful tensor persistence (`MLState`) introduced in **macOS 15+ / iOS 18+**; requires **static tensor shapes** for ANE compilation |
| **Google LiteRT** (ex-TFLite) | Apache-2.0 | C++ / Kotlin / Swift | Android NNAPI/GPU/NPU delegates, iOS Metal/CoreML | Standard edge runtime for mobile in-app SDKs (Android/iOS) ([GitHub Projects](../REFERENCES/github-projects.md)) |

`[Proven Implementation]` All four runtimes above are commercial-safe (MIT or Apache-2.0, or native OS SDK).

---

## 2. Causal State Caching

`[Verified Science]` Real-time frame-by-frame speech enhancement must achieve **$O(1)$ compute per hop** without recomputing historical context:
- **Recurrent States ($h_t$):** Hidden states for GRU/LSTM layers (e.g., in DeepFilterNet, GTCRN, RNNoise) must be exposed as explicit model inputs and outputs (or persisted via Core ML `MLState`) across consecutive 10–16 ms frames.
- **Causal Convolution Ring Buffers:** For a 1D/2D causal convolution with kernel size $k$ and dilation factor $d$, the model must maintain a shift/ring buffer of size **$(k - 1) \cdot d$** frames along the time axis. Zero-padding each frame independently destroys temporal receptive fields and causes severe frame-boundary clicks.

---

## 3. Precision & Quantization: FP32 vs. FP16 vs. INT8 PTQ

- `[Verified Science]` **FP32:** Baseline numerical accuracy; safest for STFT/ISTFT, phase estimation, and complex-valued filtering, at the cost of higher memory bandwidth.
- `[Proven Implementation]` **FP16:** Generally safe on GPU/NPU Execution Providers (DirectML, CoreML/ANE, CUDA) for convolutional and recurrent backbones, cutting memory bandwidth in half with negligible perceptual degradation—provided STFT/ISTFT and accumulation remain in FP32.
- `[Experimental Research]` **Naive INT8 Post-Training Quantization (PTQ) Failure Mode:** Applying naive INT8 PTQ across an entire speech enhancement graph frequently introduces **"birdies" (musical noise)** and **metallic phase artifacts**. Complex spectrogram masks and phase-sensitive layers exhibit wide dynamic ranges near spectral zeros where coarse 8-bit quantization steps corrupt phase coherence.
- `[Engineering Recommendation]` **Quantization Strategy:**
  1. **Exclude STFT/ISTFT and phase/complex-mask output heads** from INT8 quantization (keep them in FP16/FP32).
  2. Prefer **weights-only quantization** (e.g., W8A16 or W8A32) for linear/conv layers if CPU/NPU memory bandwidth is constrained.
  3. If full INT8 activation quantization is required for an NPU delegate (e.g., Qualcomm QNN / ANE), use **Quantization-Aware Training (QAT)** rather than naive PTQ.

---

## 4. Real-Time Threading Architecture (Ross Bencina Rules)

`[Proven Implementation]` Per Ross Bencina's *Real-Time Audio Programming 101* ([Official Documentation Index](../REFERENCES/official-documentation.md)), the OS audio callback thread (e.g., WASAPI event thread, `coreaudiod` render proc, PipeWire RT thread, `AudioWorklet`) must **never**:
1. Allocate or free heap memory (`malloc`/`free`, `Vec::push` reallocation).
2. Acquire mutexes, locks, or condition variables that can priority-invert.
3. Perform system calls, file I/O, logging, or blocking network/IPC calls.
4. Execute unbounded loops or variable-time neural inference directly on the callback if worst-case execution time (WCET) approaches the hardware buffer period.

`[Engineering Recommendation]` **Wait-Free Two-Thread SPSC Pattern:**
- **Thread 1 (OS Real-Time Audio Callback):** Reads incoming hardware samples, pushes them into a pre-allocated **wait-free Single-Producer Single-Consumer (SPSC) ring buffer**, and pops processed samples from a second SPSC ring buffer. If the ML thread misses a deadline, Thread 1 performs a graceful fallback (e.g., dry bypass with short crossfade) rather than glitching.
- **Thread 2 (Dedicated ML Worker Thread):** Blocks on a semaphore/eventfd/futex, wakes when `hop_size` samples accumulate, runs causal neural inference (`tract` / `ort`), and writes output frames back to the output SPSC ring buffer.

---

## 5. Operational Latency & Compute Modes

| Mode | End-to-End Latency | CPU Budget (Single Core) | Target Use Case | Representative Stack |
| :--- | :--- | :--- | :--- | :--- |
| **Mode 1: Ultra-Low-Latency** | **~17–28 ms** | **1–5%** of 1 CPU core | Live voice comms (Discord, Zoom, Teams, gaming) | 10 ms hop + 1–2 frames lookahead; DeepFilterNet3 (`-ll`) / RNNoise v0.2 / GTCRN + WebRTC APM |
| **Mode 2: Balanced Studio / Streaming** | **~33–55 ms** | **5–12%** of 1 CPU core | Podcasting, OBS streaming, broadcast | 10–16 ms hop + 2–3 frames lookahead; full DeepFilterNet3 + causal dereverb / neural EQ |
| **Mode 3: Offline / Post-Production** | **Offline (RTF-bound)** | **>100% / GPU** | Recorded audio cleanup, studio mastering | Non-causal models: MossFormer2, VoiceFixer, Resemble Enhance, AP-BWE |

`[Engineering Recommendation]` Mode 1 latency (~17–28 ms) remains well below the perceptual lip-sync and conversational turn-taking threshold (~100–150 ms) even when combined with OS audio driver buffering (~5–10 ms).

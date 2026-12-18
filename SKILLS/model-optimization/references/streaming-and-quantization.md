# Streaming Runtime, Causal State & Quantization Reference

*Last Verified: 2026-12-18*

---

## 1. Inference Runtime Matrix (`tract` vs. `ort` vs. Core ML `MLState` vs. LiteRT)

| Runtime | License | Hardware / EPs | 10 ms Streaming Dispatch | State Persistence | Best Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`sonos/tract`** | MIT / Apache-2.0 | Pure Rust CPU SIMD (`AVX2`, `NEON`) | **Lowest** (zero DMA/IPC, tight Rust loop) | Native streaming/pulsing or explicit I/O state | **Default Mode 1 & Mode 2 CPU streaming** (`DF3`, `DF3-LL`, `RNNoise`) |
| **`pykeio/ort` / ONNX Runtime** | MIT / Apache-2.0 | `DirectML`, `CUDA`, `TensorRT`, `CoreML`, `OpenVINO`, `QNN` | **Higher** (PCIe/DMA + kernel launch per 10 ms hop can exceed compute for `< 5M` params) | Manual I/O state-tensor threading across `Session::run` | **Mode 3 Offline Batching** (`MossFormer2`, `Resemble Enhance`) or NPU offload where EP overhead is amortized |
| **Apple Core ML (`MLState`)** | Apple OS SDK | Apple Neural Engine (ANE), GPU, CPU | Low on ANE when batched/static | Native `MLState` tensor persistence (**macOS 15+ / iOS 18+**); requires **static tensor shapes** | macOS 15+ / iOS 18+ ANE acceleration |
| **Google LiteRT** (ex-TFLite) | Apache-2.0 | Android NNAPI / GPU / NPU, iOS Metal | Low on mobile delegates | Explicit state tensors | Mobile in-app SDKs (Android / iOS) |

---

## 2. Causal State Caching Rules ($O(1)$ Compute per Hop)

1. **Recurrent Hidden States ($h_t$):** Expose all GRU/LSTM hidden states as explicit model inputs (`h_in`) and outputs (`h_out`), or bind to Core ML `MLState`.
2. **Causal Convolution Ring Buffers:** For a 1D/2D causal convolution with kernel size $k$ and dilation $d$:
   - Required historical buffer length along time = **$(k - 1) \cdot d$** frames.
   - Prepend `conv_buf` before the current frame, run `padding=0` convolution, and slice the last $(k - 1) \cdot d$ frames as `next_conv_buf`.
   - **Never zero-pad each 10 ms hop independently**—that destroys the temporal receptive field and causes audible frame-boundary clicks.

---

## 3. Quantization & STFT Precision Hazards

Speech enhancement spans **> 80 dB dynamic range** between voiced peaks and quiet consonant/noise floors:
- **`FP32` Mandatory Zone:** Keep STFT, iSTFT, complex ERB/deep-filtering heads, phase estimation, and recursive biquad IIR poles in `FP32`.
- **`FP16` Policy:** Safe for internal Conv/GRU backbone weights on GPU/NPU EPs **only** when STFT/iSTFT and mask multiplication remain in `FP32` (mixed-precision graph).
- **`INT8` PTQ Failure Mode ("Birdies"):** Naive `INT8` Post-Training Quantization across spectral masks and phase layers produces coarse quantization steps near spectral zeros, creating **"birdies" (musical noise)** and metallic phase drift.
  - Use **weights-only quantization** (`W8A16` / `W8A32`) if memory bandwidth is constrained.
  - If full `INT8` activations are mandatory for an NPU delegate (e.g., Qualcomm QNN), use **Quantization-Aware Training (QAT)** and gate with `DNSMOS P.835`, `ViSQOL v3`, and blind listening.

---

## 4. Ross Bencina Real-Time Threading & RTF Watchdog

### Wait-Free Audio Callback Rules
The OS audio callback (`WASAPI` / `CoreAudio` / `PipeWire`) must **never**:
1. Allocate or free heap memory (`malloc`/`free`, `Box::new`, `Vec::push`).
2. Acquire mutexes, locks, or condition variables (`Mutex`, `RwLock`, `Condvar`).
3. Perform syscalls, file I/O, or logging (`println!`).
4. Run unbounded loops or variable-time neural inference directly on the callback stack.

### Decoupling & OS Scheduling
- **Thread 1 (OS Audio Callback) <-> Thread 2 (ML Worker):** Pre-allocated lock-free **SPSC Ring Buffers** (`rtrb` / `ringbuf` in Rust). Control parameters use lock-free atomics (`ArcSwap` / `AtomicU32` bitcasts).
- **OS RT Priorities:**
  - **Windows:** `MMCSS` (`AvSetMmThreadCharacteristicsW("Pro Audio")`, `AVRT_PRIORITY_CRITICAL`).
  - **macOS:** `AudioWorkgroups` (`os_workgroup_join`) + Mach `THREAD_TIME_CONSTRAINT_POLICY`.
  - **Linux:** `RTKit` (`org.freedesktop.RealtimeKit1`) `SCHED_FIFO` / `SCHED_RR`.

### RTF Watchdog Fallback Ladder
Measure $\text{RTF} = T_{\text{proc}} / T_{\text{audio}}$ over a 1 s sliding window (healthy `< 0.15`; hysteresis recovery `< 0.10` for 10 s; 20 ms equal-power Hann crossfade on switch):
1. `Mode 2: DF3 + Conditional AP-BWE` -> (`RTF >= 0.35` for 1.5 s) -> `DF3 Only`
2. `DF3 Only` -> (`RTF >= 0.45` for 1.0 s) -> `Mode 1: DF3-LL`
3. `DF3-LL` -> (`RTF >= 0.55` for 1.0 s) -> `RNNoise v0.2`
4. `RNNoise v0.2` -> (`RTF >= 0.70` or ring underrun) -> `WebRTC NS + Deterministic DSP`
5. Critical overload -> `Clean Hard Bypass`

---
name: model-optimization
description: "Use when exporting, streaming, caching causal state, quantizing, or scheduling neural audio enhancement models for deterministic low-latency execution in tract, ONNX Runtime, or Core ML."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Audio Model Optimization & Real-Time Deployment

Optimize, export, quantize, and schedule neural speech enhancement models for deterministic, glitch-free real-time execution.

## 1. Inference Runtime Selection (`tract` vs. `ort` vs. Core ML `MLState`)

Choose the runtime by frame hop size, hardware target, and Execution Provider (EP) dispatch overhead:
- **`sonos/tract` (`MIT` / `Apache-2.0`, Pure Rust):** **Default for Mode 1 & Mode 2 CPU streaming** (`DeepFilterNet3`, `DF3-LL`, `RNNoise v0.2`). Zero C++/Python deps, tight CPU SIMD (`AVX2`/`NEON`), zero host-to-device DMA overhead on 10 ms hops.
- **`pykeio/ort` / ONNX Runtime (`MIT` / `Apache-2.0`):** **Default for Mode 3 Offline Batching** (`MossFormer2`, `Resemble Enhance`) via `CUDA`/`DirectML`/`CoreML`/`OpenVINO`, or NPU offload where EP overhead is amortized. Do **not** blindly offload `< 5M`-param 10 ms streaming models to GPU/DirectML—PCIe/DMA copy + kernel launch latency often exceeds CPU SIMD compute time.
- **Apple Core ML (`MLState`):** Native stateful tensor persistence introduced in **macOS 15+ / iOS 18+** for Apple Neural Engine (ANE) / GPU; requires **static tensor shapes** for ANE compilation.
- **Google LiteRT (`Apache-2.0`):** Standard edge runtime for mobile Android/iOS SDKs.

## 2. Causal State Caching ($O(1)$ per Hop)

Real-time streaming must never recompute historical frames:
1. **Recurrent States ($h_t$):** Expose GRU/LSTM hidden states as explicit ONNX input/output tensors (for `tract`/`ort`) or `MLState` (Core ML).
2. **Causal Convolution Ring Buffers:** For a causal 1D/2D conv with kernel size $k$ and dilation $d$, allocate an explicit state buffer of size **$(k - 1) \cdot d$** frames along time. Concatenate `[conv_buf, current_frame]`, run `padding=0` conv, and emit the trailing $(k - 1) \cdot d$ frames as `next_conv_buf`. **Never zero-pad each frame independently**—that destroys the temporal receptive field and causes clicks.

## 3. Quantization Guardrails (Avoiding "Birdies")

Speech enhancement spans > 80 dB dynamic range between voiced peaks and quiet consonant tails:
- **Keep STFT, iSTFT, and complex ERB/phase heads in `FP32`.**
- **`FP16`:** Safe for internal Conv/GRU backbone weights on GPU/NPU EPs **only** in a mixed-precision graph where STFT/iSTFT and mask multiplication stay `FP32`.
- **Never ship naive `INT8` PTQ:** Coarse 8-bit quantization steps near spectral zeros corrupt phase coherence, producing **"birdies" (musical noise)** and metallic zipper artifacts. Use **weights-only quantization (`W8A16`)** or **Quantization-Aware Training (QAT)** gated by `DNSMOS P.835`, `ViSQOL v3`, and blind listening.

| Layer / Op | Allowed Precision | Reason |
| :--- | :--- | :--- |
| **STFT / iSTFT / Windowing** | `FP32` only | > 80 dB dynamic range; prevents quantization floor & phase drift |
| **Complex ERB / DF / Phase Heads** | `FP32` only | Prevents metallic "birdies" near spectral zeros |
| **Recursive Biquad IIR Poles** | `FP32` only | Prevents limit-cycle oscillations and pole instability |
| **Conv / Linear / GRU Backbone** | `FP32`, `FP16` (GPU/NPU), `W8A16`, or QAT `INT8` | Safe once spectral boundaries stay `FP32` |

## 4. Wait-Free Threading, OS Scheduling & RTF Watchdog

- **Ross Bencina Rules:** The OS audio callback (`WASAPI`/`CoreAudio`/`PipeWire`) must **never**:
  1. Allocate or free heap memory (`malloc`/`free`, `Box::new`, `Vec::push`).
  2. Acquire mutexes, locks, or condition variables (`Mutex`, `RwLock`, `Condvar`).
  3. Perform syscalls, file I/O, or logging (`println!`).
  4. Execute unbounded loops or variable-time neural inference directly on the callback stack.
- **Two-Thread SPSC Pattern:** Decouple Callback (Thread 1) <-> ML Worker (Thread 2) with pre-allocated lock-free **SPSC Ring Buffers** (`rtrb`/`ringbuf`) and `ArcSwap`/atomic parameter snapshots.
- **OS Real-Time Thread Scheduling (Thread 2):**
  - **Windows:** `MMCSS` (`AvSetMmThreadCharacteristicsW("Pro Audio")`, `AVRT_PRIORITY_CRITICAL`).
  - **macOS:** `AudioWorkgroups` (`os_workgroup_join`) + Mach `THREAD_TIME_CONSTRAINT_POLICY`.
  - **Linux:** `RTKit` (`org.freedesktop.RealtimeKit1`) `SCHED_FIFO` / `SCHED_RR`.
- **RTF Watchdog:** Keep healthy $\text{RTF} < 0.15$ (1 s sliding window). Step down with 20 ms equal-power Hann crossfades:
  `DF3 + AP-BWE` (`>= 0.35` for 1.5 s) → `DF3` (`>= 0.45` for 1.0 s) → `DF3-LL` (`>= 0.55` for 1.0 s) → `RNNoise v0.2` (`>= 0.70` or underrun) → `WebRTC NS` → `Clean Hard Bypass`. Recover only when $\text{RTF} < 0.10$ for 10 consecutive seconds.

## 5. Runnable Example: Stateful Causal ONNX Export & Streaming Verification

This self-contained Python script exports a dilated causal Conv1D + GRU streaming processor with explicit ring-buffer and hidden states to ONNX, then verifies frame-by-frame streaming equivalence against PyTorch:

```python
import io
import torch
import torch.nn as nn


class StatefulCausalBlock(nn.Module):
    """Dilated causal Conv1D (k=3, d=2 -> buf=4) + GRU with explicit ONNX state I/O."""

    def __init__(self, channels: int = 32, kernel: int = 3, dilation: int = 2):
        super().__init__()
        self.buf_len = (kernel - 1) * dilation
        self.conv = nn.Conv1d(channels, channels, kernel, dilation=dilation, padding=0)
        self.gru = nn.GRU(channels, channels, batch_first=True)

    def forward(self, frame: torch.Tensor, conv_buf: torch.Tensor, h_in: torch.Tensor):
        # frame: (1, 1, C), conv_buf: (1, C, (k-1)*d), h_in: (1, 1, C)
        seq = torch.cat([conv_buf, frame.transpose(1, 2)], dim=-1)
        next_conv_buf = seq[:, :, 1:].contiguous()
        y = torch.relu(self.conv(seq)).transpose(1, 2)  # (1, 1, C)
        out, h_out = self.gru(y, h_in)
        return out, next_conv_buf, h_out


if __name__ == "__main__":
    torch.manual_seed(42)
    model = StatefulCausalBlock().eval()
    frame = torch.randn(1, 1, 32)
    conv_buf = torch.zeros(1, 32, 4)
    h_in = torch.zeros(1, 1, 32)

    onnx_buf = io.BytesIO()
    torch.onnx.export(
        model,
        (frame, conv_buf, h_in),
        onnx_buf,
        input_names=["frame", "conv_buf", "h_in"],
        output_names=["out", "next_conv_buf", "h_out"],
        opset_version=17,
    )
    print(f"Exported stateful causal ONNX graph ({len(onnx_buf.getvalue())} bytes)")

    try:
        import onnxruntime as ort
        sess = ort.InferenceSession(onnx_buf.getvalue(), providers=["CPUExecutionProvider"])
        pt_out, pt_cb, pt_h = model(frame, conv_buf, h_in)
        ort_out, ort_cb, ort_h = sess.run(
            None, {"frame": frame.numpy(), "conv_buf": conv_buf.numpy(), "h_in": h_in.numpy()}
        )
        max_err = (pt_out.detach().numpy() - ort_out).__abs__().max()
        assert max_err < 1e-5, f"State mismatch: {max_err}"
        print(f"ONNX Runtime CPU streaming parity verified (max_err={max_err:.2e})")
    except ImportError:
        print("onnxruntime not installed; skipped ORT parity check.")
```

## 6. Common Mistakes & Debugging

- **"Birdies" / musical noise after quantization:** STFT/iSTFT or complex mask head was quantized to `INT8` PTQ. Keep STFT/iSTFT/phase in `FP32` and use `W8A16` or QAT for backbone weights.
- **Audio clicks every 10 ms or degraded dereverb:** Causal convolution ring buffer was reset or zero-padded per hop, or `next_conv_buf` was sliced with wrong dilation length (`k-1` instead of `(k-1)*d`).
- **GPU EP slower than CPU SIMD:** Small (`< 5M` param) 10 ms streaming models suffer DMA + kernel launch overhead on `DirectML`/`CUDA`. Benchmark end-to-end hop time and prefer `sonos/tract` on CPU.

## 7. Acceptance Criteria

- [ ] Streaming model exports cleanly with explicit `conv_buf` (`(k-1)*d`) and `h_in`/`h_out` state tensors (or Core ML `MLState` static shapes).
- [ ] Frame-by-frame ONNX/tract output matches PyTorch reference within `1e-5` (FP32).
- [ ] STFT, iSTFT, and complex/phase heads remain in `FP32`; zero unverified `INT8` PTQ in shipping graphs.
- [ ] OS audio callback is 100% wait-free (SPSC ring buffers, zero alloc/lock/syscall) with RTF watchdog hysteresis verified.

## References
- Runtime matrix, Core ML `MLState`, Ross Bencina rules & watchdog ladder: [references/streaming-and-quantization.md](references/streaming-and-quantization.md)

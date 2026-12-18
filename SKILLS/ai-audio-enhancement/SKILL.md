---
name: ai-audio-enhancement
description: "Use when selecting, designing, or training neural speech enhancement, dereverberation, bandwidth extension (BWE), or differentiable DSP (DDSP) models for real-time 48 kHz or offline studio audio pipelines."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# AI Audio Enhancement Engineering

Select, integrate, and train commercial-safe neural speech enhancement, dereverberation, bandwidth extension (BWE), and differentiable DSP (DDSP) models across live 48 kHz streaming and offline studio pipelines.

## 1. Architecture Selection Rules (3-Tier Ladder)

Never force one model across ultra-low-latency gaming, fullband studio calls, and offline mastering. Route by latency and compute budget:

| Mode | End-to-End Latency | Primary Stack | Sample Rate | Use Case |
| :--- | :--- | :--- | :--- | :--- |
| **Mode 1: Ultra-Low Latency** | **17–28 ms** | `RNNoise v0.2` (10 ms, ~60K–87K params, ~0.04 GMACs/s) or `DF3-LL` | 48 kHz | Competitive gaming, live sidetone, low-power CPUs |
| **Mode 2: Default Studio Call** | **33–55 ms** | `DeepFilterNet3` (`df3`, 2.14M params, ~0.34 GMACs/s, RTF 0.04–0.19) + conditional `AP-BWE` | 48 kHz | Discord, Zoom, Teams, OBS streaming |
| **Mode 3: Offline Studio** | Offline (Batch) | `MossFormer2_SE_48K` (~55M params), `Resemble Enhance` (~356M CFM), `VoiceFixer` | 44.1 / 48 kHz | Podcasts, voiceovers, severe restoration |

### Key Architectural Decisions
- **Native 48 kHz over 16 kHz:** Prefer native 48 kHz models (`DeepFilterNet3`, `RNNoise v0.2`, `AP-BWE`) for desktop pipelines. Downsampling studio mics to 16 kHz discards sibilance (`6–16 kHz`) and introduces aliasing/metallic ceilings. Reserve 16 kHz models (`GTCRN`, `LiSenNet`) for constrained edge/mobile targets.
- **Conditional `AP-BWE` Trigger:** Run `AP-BWE` (`MIT`, 48 kHz, 18.1× RT CPU) **only** when measured `effective_bandwidth < 14 kHz` (e.g., 8 kHz Bluetooth CVSD, 16 kHz mSBC, 4 kHz VPU). Bypass it on fullband USB/XLR mics to save CPU and preserve natural highs.
- **Masking + DDSP Live, Generative Offline:** Restrict Modes 1 & 2 to causal spectral masking / deep filtering + deterministic/differentiable DSP. Generative diffusion/CFM models (`AudioSR` at 100 NFEs, `SGMSE+` at 30+ NFEs, `Resemble Enhance`) exceed live CPU budgets and risk phonetic hallucinations on consonants.

### Hybrid 5-Stage Pipeline & Hardware Categories
Per the hybrid DSP + neural architecture, neural models run **only** in Stage 2 (Denoise / Dereverb / Conditional BWE):
1. **Stage 1 (Deterministic Hygiene):** DC removal, 80 Hz sub-sonic HPF, 50/60 Hz hum notch.
2. **Stage 2 (Neural Core):** `DeepFilterNet3` / `DF3-LL` / `RNNoise v0.2` + conditional `AP-BWE`.
3. **Stage 3 (Calibrated Tone):** Min-phase EQ & Dynamic EQ clamped to `±6 dB` (or `dasp-pytorch` learned trim).
4. **Stage 4 (Dynamics):** De-esser, phase rotator, soft-knee compressor, VAD leveler.
5. **Stage 5 (Safety):** Expander + `-1.0 dBTP` true-peak limiter (ITU-R BS.1770).

Route by microphone category:
- **Category A (Laptop MEMS):** Full `DF3` denoise + dereverb; watch fan hum and keyboard transients.
- **Category B (BT HFP 8/16 kHz / VPU):** Trigger conditional `AP-BWE` when `effective_bandwidth < 14 kHz`.
- **Category C (Budget USB / ECM):** Stage 1 hum notch + declipping before Stage 2 neural pass.
- **Category D (Pro Studio XLR):** Light/transparent denoise or bypass; **never** degrade raw `SIG` or `ViSQOL v3` scores.

### DDSP (`dasp-pytorch`) Parameterization Rules
- Use **`dasp-pytorch` (`Apache-2.0`)** for differentiable biquads, compressors, gates, and reverb—**never `DeepAFx-ST`**.
- Bound all neural DSP predictors: gain via `6.0 * torch.tanh(raw)` (`±6 dB`), center frequency via log-sigmoid, and `Q` via `0.5 + 4.5 * sigmoid` to prevent resonant howling.
- Smooth predicted DSP parameters across frames (EMA or 20 ms linear ramp) and keep recursive biquad IIR poles in `FP32`.

### RTF Watchdog Fallback Ladder
When CPU contention spikes, step down with 20 ms equal-power Hann crossfades so the OS audio callback never glitches:
`Mode 2 (DF3 + AP-BWE)` → `DF3 Only` → `Mode 1 (DF3-LL)` → `RNNoise v0.2` → `WebRTC NS + DSP` → `Clean Hard Bypass`.

## 2. Commercial License Red Flags (Dual-Layer Gate)

Always audit **both source code AND pretrained weights** independently before prototyping or bundling:
- **`Demucs-Denoiser` (`facebookresearch/denoiser`):** Helper scripts are MIT, but **core model and DNS48/DNS64 weights are `CC-BY-NC 4.0`** — strictly non-commercial.
- **`NISQA` Pretrained Weights:** Code is MIT, **weights are `CC BY-NC-SA 4.0`** — internal R&D evaluation only, never ship in a commercial binary.
- **`DeepAFx-ST`:** **Adobe Research Non-Commercial License** — use `dasp-pytorch` (`Apache-2.0`) instead.
- **`FINALLY` (NeurIPS 2024):** Official Samsung weights are **unreleased** — cannot bundle.
- **`PercepNet` / `Miipher` / `Miipher-2`:** Proprietary/closed and patent-protected.
- **Copyleft Hosts (`GPLv2`/`GPLv3`/`AGPL-3.0`):** `BlackHole`, `EasyEffects`, `Equalizer APO`, `FxSound` cannot be linked into proprietary builds.

## 3. Causal State & Precision Rules

- **Causal State Caching:** Streaming inference must run in $O(1)$ compute per 10–16 ms hop. Persist GRU/LSTM hidden states $h_t$ across hops (explicit ONNX I/O tensors for `sonos/tract` / `pykeio/ort`, or `MLState` on Apple Core ML macOS 15+/iOS 18+). Maintain causal convolution ring buffers of size $(k - 1) \cdot d$ frames—never zero-pad each frame independently.
- **Quantization Precision Trap:** Keep STFT, iSTFT, complex ERB/deep-filtering heads, and biquad IIR poles in **`FP32`**. Naive `INT8` post-training quantization (PTQ) across spectral masks corrupts low-energy phase coherence (> 80 dB speech dynamic range), causing **"birdies" (musical noise)** and metallic artifacts. Use `FP16` only on GPU/NPU backbones with `FP32` STFT boundaries, or use QAT / W8A16.

## 4. Runnable Example: Causal Hybrid DDSP + Spectral Mask Block (PyTorch)

This self-contained script demonstrates a commercial-safe hybrid module combining a causal Conv1D + GRU spectral gain mask with bounded DDSP tilt/gain control (`±6 dB` clamp) and explicit state caching:

```python
import torch
import torch.nn as nn
import torch.nn.functional as F


class CausalHybridEnhancer(nn.Module):
    """Causal spectral-mask + bounded DDSP gain block with explicit state."""

    def __init__(self, n_bins: int = 257, hidden: int = 64, kernel_size: int = 3):
        super().__init__()
        self.pad = kernel_size - 1
        self.conv = nn.Conv1d(n_bins, hidden, kernel_size, padding=0)
        self.gru = nn.GRU(hidden, hidden, batch_first=True)
        self.mask_head = nn.Linear(hidden, n_bins)
        self.ddsp_gain_head = nn.Linear(hidden, 1)  # bounded +/- 6 dB trim

    def forward(self, mag: torch.Tensor, conv_buf: torch.Tensor, h_prev: torch.Tensor):
        # mag: (B, 1, n_bins) single causal frame; conv_buf: (B, n_bins, k-1)
        x_in = torch.cat([conv_buf, mag.transpose(1, 2)], dim=-1)  # (B, n_bins, k)
        next_buf = x_in[:, :, 1:].contiguous()
        feat = F.silu(self.conv(x_in)).transpose(1, 2)  # (B, 1, hidden)
        out, h_next = self.gru(feat, h_prev)
        mask = torch.sigmoid(self.mask_head(out))  # (B, 1, n_bins)
        # Clamp DDSP trim strictly to [-6 dB, +6 dB]
        trim_db = 6.0 * torch.tanh(self.ddsp_gain_head(out))
        trim_lin = torch.pow(10.0, trim_db / 20.0)
        enhanced_mag = mag * mask * trim_lin
        return enhanced_mag, next_buf, h_next


if __name__ == "__main__":
    torch.manual_seed(0)
    model = CausalHybridEnhancer().eval()
    conv_buf = torch.zeros(1, 257, 2)
    h_prev = torch.zeros(1, 1, 64)

    for frame_idx in range(5):
        noisy_mag = torch.rand(1, 1, 257) * 0.5
        with torch.no_grad():
            enh_mag, conv_buf, h_prev = model(noisy_mag, conv_buf, h_prev)
        assert enh_mag.shape == (1, 1, 257)
    print("Streaming causal hybrid forward pass OK:", enh_mag.shape)
```

## 5. Common Mistakes & Debugging

- **Frame-boundary clicks / underwater pumping:** Caused by zero-padding causal convolutions per hop instead of maintaining the $(k-1) \cdot d$ ring buffer, or resetting GRU state `h_t` between chunks.
- **Metallic high-frequency ceiling on studio mics:** Caused by downsampling 48 kHz input to 16 kHz for a narrow/wideband model, or running `AP-BWE` unconditionally on already-fullband speech.
- **Biquad IIR instability in DDSP:** Caused by running recursive filter poles in `FP16` or allowing unbounded `Q` / positive gain without `tanh` clamping.

## 6. Acceptance Criteria

- [ ] Selected model is `GREEN` (MIT / Apache-2.0 / BSD-3-Clause) for **both** code and weights.
- [ ] Live Modes 1 & 2 use causal models at 48 kHz (or conditional `AP-BWE` when BW `< 14 kHz`) within 17–55 ms total latency.
- [ ] DDSP parameter predictors enforce bounded ranges (`±6 dB` EQ, positive `Q`, `FP32` IIR state).
- [ ] Streaming state tensors (`conv_buf`, `h_t`) are explicitly persisted across frames with zero per-frame state reset.

## References
- Full model specs & licenses: [references/model-catalog.md](references/model-catalog.md)
- DDSP (`dasp-pytorch`), URGENT augmentations & loss design: [references/training-and-ddsp.md](references/training-and-ddsp.md)

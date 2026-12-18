---
name: audio-model-research
description: "Use when evaluating, auditing, or benchmarking a candidate speech enhancement, dereverberation, or bandwidth extension model for commercial licensing, causality, latency, RTF, or perceptual quality."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Audio Model Research & Scientific Audit

Rigorous protocol for auditing candidate neural audio models before integrating them into a real-time or offline enhancement pipeline.

## 1. Dual-Layer License Audit (First Gate)

Never rely on a GitHub repo's top-level `LICENSE` badge alone. Audit **source code AND pretrained weights/model cards independently**:
- **Hard-Reject `RED` Assets:**
  - `Demucs-Denoiser` (`facebookresearch/denoiser`): Helper scripts are MIT, but **model + DNS48/DNS64 weights are `CC-BY-NC 4.0`**.
  - `DeepAFx-ST`: **Adobe Research Non-Commercial License** (use `dasp-pytorch` `Apache-2.0` instead).
  - `NISQA`: Code is MIT, **pretrained weights are `CC BY-NC-SA 4.0`** (internal R&D eval only, never bundle).
  - `FINALLY` (NeurIPS 2024): Official Samsung weights are **unreleased**.
  - `PercepNet` / `Miipher` / `Miipher-2`: Proprietary / patent-protected.
- **Verify `YELLOW` Assets:** Confirm exact checkpoint card (`ZipEnhancer`), repo fork (`BSRNN` spans `Apache-2.0`, `MIT`, `CC-BY-4.0`), or attribution (`SCOREQ` `CC-BY-4.0`).

## 2. Causality, Latency & Runtime Audit

1. **Compute Algorithmic Latency:** $\text{Latency}_{\text{algo}} = \text{window} + \text{lookahead} + \text{hop}$.
   - **Mode 1 (Ultra-Low Latency):** 17–28 ms (`RNNoise v0.2`, `DF3-LL`).
   - **Mode 2 (Default Studio Call):** 33–55 ms (`DeepFilterNet3` + conditional `AP-BWE` when `BW < 14 kHz`).
   - **Mode 3 (Offline Studio):** Non-causal or multi-NFE diffusion/CFM (`MossFormer2_SE_48K`, `Resemble Enhance`, `VoiceFixer`).
2. **Verify RTF Envelope:** Measure frame-by-frame streaming RTF ($\text{RTF} = T_{\text{proc}} / T_{\text{audio}}$) on target consumer CPUs (not just datacenter GPUs). Mode 1/2 candidates must sustain **mean $\text{RTF} < 0.15$** and **p99 frame time $< 0.5 \times \text{hop}$**.
3. **Check State Caching & Exportability:** Confirm recurrent states ($h_t$) and causal conv ring buffers $(k-1) \cdot d$ export cleanly to ONNX (`sonos/tract` / `pykeio/ort`) or Apple Core ML `MLState` (macOS 15+/iOS 18+, static shapes). Reject models requiring unsupported custom CUDA ops for CPU live streaming.
4. **Check Quantization Sensitivity:** Flag models whose STFT/iSTFT or complex phase masks cannot be isolated in `FP32`—naive `INT8` PTQ across spectral masks causes **"birdies" (musical noise)**.

## 3. Scientific Metric Rules (Avoid False Conclusions)

- **NEVER use withdrawn `PESQ` (8/16 kHz) to judge 48 kHz models.** PESQ downsamples/band-limits to 16 kHz and misses 8–24 kHz sibilance, BWE harmonics, and high-frequency musical noise.
- **NEVER use `SI-SDR` alone on generative/BWE models (`AP-BWE`, `Resemble Enhance`).** Phase regeneration shifts waveform alignment, causing `SI-SDR` to drop even when perceptual quality improves dramatically. Always pair with **Log-Spectral Distance (LSD)** + perceptual MOS.

### Metric Selection & Governance Matrix

| Metric | License | Type | Use Case & Guardrails |
| :--- | :--- | :--- | :--- |
| **ViSQOL v3** | Apache-2.0 (`GREEN`) | Intrusive MOS-LQO | Primary 48 kHz fullband quality (`audio` mode) / 16 kHz (`speech` mode) |
| **ESTOI** | Permissive | Intrusive | Intelligibility under modulated noise |
| **DNSMOS P.835** | MIT (`GREEN`) | Non-intrusive | `SIG`, `BAK`, `OVRL` (internally 16 kHz; pair with 48 kHz ViSQOL) |
| **UTMOS22 / SCOREQ** | MIT / `CC-BY-4.0` | Non-intrusive | Secondary SSL perceptual MOS predictors |
| **LSD** | Standard DSP | Intrusive Spectral | Required for `AP-BWE` and phase-regenerating models |
| **NISQA** | Code MIT / **Weights `CC BY-NC-SA 4.0`** | Non-intrusive | **Internal R&D only — never ship weights in commercial builds** |
| **PESQ / POLQA** | Withdrawn / Patent | Intrusive | **Prohibited:** PESQ is 8/16 kHz withdrawn; POLQA requires paid OPTICOM OEM license |

### Standardized Test Matrix (Categories A–D + URGENT 7 Distortions)
1. **Categories:** A (Laptop MEMS + fan/reverb), B (BT HFP 8/16 kHz + VPU), C (Budget USB/ECM + 50/60 Hz hum + clipping), D (Pro Studio XLR — **zero quality regression allowed**).
2. **Distortions:** Additive non-stationary noise, RIR reverb ($RT_{60} \in [0.3\text{ s}, 1.2\text{ s}]$), clipping, bandwidth limitation, codec artifacts (Opus/mSBC/SBC), packet loss, wind/handling.
3. **MUSHRA Listening (ITU-R BS.1534):** Blind A/B on studio headphones with hidden reference + 3.5 kHz / 7 kHz anchors; inspect for musical noise ("birdies"), underwater pumping, consonant clipping ("t"/"s" loss), and reverb tail chatter.

## 4. Runnable Example: Causality, Streaming RTF & LSD Audit Script

This self-contained Python/PyTorch harness verifies (a) strict causality via future-frame perturbation, (b) p50/p95/p99 streaming RTF against a 10 ms hop budget, and (c) Log-Spectral Distance (LSD):

```python
import time
import torch
import torch.nn as nn


def audit_causality(model: nn.Module, hop: int = 480, lookahead_frames: int = 0) -> float:
    """Verify output at frame t is invariant to perturbations after t + lookahead."""
    model.eval()
    x1 = torch.randn(1, 1, hop * 12)
    x2 = x1.clone()
    t_check = 5
    perturb_start = (t_check + lookahead_frames + 1) * hop
    x2[:, :, perturb_start:] += 5.0  # large future perturbation

    with torch.no_grad():
        y1 = model(x1)[:, :, : (t_check + 1) * hop]
        y2 = model(x2)[:, :, : (t_check + 1) * hop]
    max_diff = (y1 - y2).abs().max().item()
    return max_diff


def compute_lsd(ref: torch.Tensor, est: torch.Tensor, n_fft: int = 1024) -> float:
    """Log-Spectral Distance (dB) between reference and enhanced waveforms."""
    win = torch.hann_window(n_fft, device=ref.device)
    s_ref = torch.stft(ref.squeeze(1), n_fft, hop_length=n_fft // 4, window=win, return_complex=True).abs().clamp_min(1e-7)
    s_est = torch.stft(est.squeeze(1), n_fft, hop_length=n_fft // 4, window=win, return_complex=True).abs().clamp_min(1e-7)
    diff_sq = (20.0 * torch.log10(s_ref) - 20.0 * torch.log10(s_est)) ** 2
    return torch.sqrt(diff_sq.mean(dim=1)).mean().item()


def benchmark_rtf(step_fn, n_frames: int = 200, hop_ms: float = 10.0) -> dict:
    """Measure p50/p95/p99 RTF for a single-frame streaming callable."""
    times_ms = []
    for _ in range(20):  # warmup
        step_fn()
    for _ in range(n_frames):
        t0 = time.perf_counter()
        step_fn()
        times_ms.append((time.perf_counter() - t0) * 1000.0)
    t_sorted = sorted(times_ms)
    return {
        "p50_rtf": t_sorted[int(0.50 * n_frames)] / hop_ms,
        "p95_rtf": t_sorted[int(0.95 * n_frames)] / hop_ms,
        "p99_rtf": t_sorted[int(0.99 * n_frames)] / hop_ms,
    }


if __name__ == "__main__":
    # Example causal 1D conv (kernel=3, padding=2 -> slice causal)
    causal_conv = nn.Sequential(nn.ConstantPad1d((2, 0), 0.0), nn.Conv1d(1, 1, 3, padding=0))
    diff = audit_causality(causal_conv, hop=480, lookahead_frames=0)
    assert diff < 1e-6, f"Non-causal leak detected: {diff}"

    frame = torch.randn(1, 1, 480)
    rtf = benchmark_rtf(lambda: causal_conv(frame), n_frames=100, hop_ms=10.0)
    lsd = compute_lsd(frame, causal_conv(frame)[:, :, :480])
    print(f"Causality diff={diff:.2e} | RTF={rtf} | LSD={lsd:.2f} dB")
```

## 5. Common Mistakes & Debugging

- **Reporting 16 kHz `PESQ` on a 48 kHz model:** Invalidates the benchmark; always use `ViSQOL v3` (48 kHz mode) + `DNSMOS P.835` + `UTMOS22` + listening tests.
- **Hidden non-causal padding in "streaming" models:** Many research repos use `padding='same'` on Conv1d or bidirectional GRUs (`bidirectional=True`). Always run `audit_causality` before trusting a paper's "real-time" claim.
- **Benchmarking batch GPU throughput instead of frame-by-frame CPU RTF:** A 55M-param model with GPU batch RTF `0.02` can have CPU 10 ms-hop RTF `> 1.5` due to memory bandwidth and dispatch overhead.

## 6. Acceptance Criteria

- [ ] Dual-layer license audit (`code` + `weights`) is `GREEN` (or documented `YELLOW` with approved attribution).
- [ ] Causality perturbation test passes (`max_diff < 1e-6`) for declared lookahead $L$.
- [ ] Streaming CPU RTF `< 0.15` mean and p99 `< 0.50` for Mode 1/2 candidates.
- [ ] Evaluated across Categories A–D with `ViSQOL v3`, `ESTOI`, `DNSMOS P.835`, `LSD`, and zero Category D regression.

## References
- Full audit checklist, URGENT matrix & MUSHRA protocol: [references/evaluation-and-audit-checklist.md](references/evaluation-and-audit-checklist.md)

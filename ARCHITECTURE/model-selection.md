# Model Selection Ladder & RTF Watchdog

*Last Updated: 2026-12-18*

This document defines the three-tier neural model selection ladder, commercial licensing constraints, and the Real-Time Factor (RTF) watchdog fallback mechanism.

## 1. Operating Modes & Model Selection

`[Engineering Recommendation]` No single neural architecture satisfies ultra-low-latency gaming, fullband studio calls, and offline post-production simultaneously. The engine exposes three explicit operating modes, using only **GREEN** permissive-license models from [../REFERENCES/licenses.md](../REFERENCES/licenses.md):

| Mode | Target End-to-End Latency | Primary Model(s) | Sample Rate | Compute / Specs | License | Target Use Case |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Mode 1: Ultra-Low Latency** | **~17–28 ms** | **`RNNoise v0.2`** (10 ms) or **`DF3-LL`** (DeepFilterNet3 Low-Latency) | 48 kHz | `RNNoise`: ~60K–87K params, ~0.04 GMACs/s; `DF3-LL`: causal ERB + DF | BSD-3-Clause / MIT / Apache-2.0 | Competitive gaming, live sidetone monitoring, low-power CPUs |
| **Mode 2: Default Studio Call** | **~33–55 ms** | **`DeepFilterNet3` (`df3`)** + conditional causal **`AP-BWE`** | 48 kHz | `DF3`: 2.14M params, ~0.34 GMACs/s, CPU RTF 0.04–0.19; `AP-BWE`: 18.1x RT CPU | MIT / Apache-2.0 | Discord, Zoom, Teams, Meet, OBS streaming, everyday voice comms |
| **Mode 3: Offline Studio** | Non-Real-Time (Batch) | **`MossFormer2_SE_48K`** / **`Resemble Enhance`** / **`A-SPADE`** + **`nara_wpe`** | 44.1 / 48 kHz | `MossFormer2`: ~55M params; `Resemble`: ~356M total (CFM) | Apache-2.0 / MIT | Podcasts, recorded voiceovers, post-production restoration |

### Model Selection Notes
- **Why `DeepFilterNet3` for Mode 2:** `[Proven Implementation]` Operates natively at 48 kHz using ERB-band spectral envelopes plus deep filtering, achieving joint denoising and dereverberation in a single forward pass with MIT/Apache-2.0 code and weights.
- **Why Conditional `AP-BWE`:** `[Proven Implementation]` On band-limited inputs (e.g., 8/16 kHz Bluetooth HFP or 4 kHz VPU), `AP-BWE` reconstructs high-frequency harmonics up to 48 kHz. Running it conditionally only when `effective_bandwidth < 14 kHz` saves CPU on fullband USB/XLR mics and avoids altering natural studio highs.
- **Why Generative/Diffusion Models Stay in Mode 3:** `[Verified Science]` Diffusion/CFM models (`AudioSR` at 100 NFEs, `SGMSE+` at 30+ NFEs, `Resemble Enhance`) cannot meet < 50 ms streaming budgets on consumer CPUs and are reserved for offline Mode 3 (see [ADR-004](decisions.md#adr-004-masking--ddsp-for-live-streaming-vs-generative-vocoders)).

## 2. RTF Watchdog & Graceful Fallback Ladder

`[Engineering Recommendation]` Real-Time Factor ($\text{RTF} = T_{\text{proc}} / T_{\text{audio}}$) is measured continuously on the ML worker thread using a sliding 1-second window. Because thermal throttling, background game loads, or battery-saver modes can spike CPU contention, the watchdog enforces a **graceful, crossfaded fallback ladder** so the OS audio callback never glitches:

```mermaid
flowchart TD
    M2["Mode 2: DF3 + Conditional AP-BWE (Target RTF < 0.15)"] -->|"RTF >= 0.35 sustained 1.5s"| NoBWE["Disable AP-BWE (DF3 Only)"]
    NoBWE -->|"RTF >= 0.45 sustained 1.0s"| LL["Drop to Mode 1: DF3-LL"]
    LL -->|"RTF >= 0.55 sustained 1.0s"| RNN["Drop to RNNoise v0.2 (0.04 GMACs/s)"]
    RNN -->|"RTF >= 0.70 or Ring Underrun"| WebRTC["Fallback to WebRTC NS + Deterministic DSP"]
    WebRTC -->|"Critical Overload"| Bypass["Clean Hard Bypass (Raw Hygiene Only)"]
```

### Watchdog Rules
- **Healthy Envelope:** $\text{RTF} < 0.15$ (leaves $\ge 85\%$ headroom for OS, games, and video calls).
- **Hysteresis & Recovery:** Upgrading back up the ladder requires $\text{RTF} < 0.10$ sustained for **10 consecutive seconds** to prevent rapid oscillation ("flapping") between models.
- **Click-Free Transitions:** Model switches use a 20 ms equal-power Hann crossfade in the worker thread so the listener never hears an audible pop.

## 3. Prohibited Models (Commercial Hygiene)
`[Engineering Recommendation]` Per [../REFERENCES/licenses.md](../REFERENCES/licenses.md), **never** bundle `Demucs-Denoiser` (`CC-BY-NC 4.0` weights), `DeepAFx-ST` (`Adobe Research NC`), or `NISQA` pretrained weights (`CC BY-NC-SA 4.0`) into commercial binaries.

## 4. Cross-References
- **GitHub Projects Database:** [../REFERENCES/github-projects.md](../REFERENCES/github-projects.md)
- **Licenses Register:** [../REFERENCES/licenses.md](../REFERENCES/licenses.md)
- **Performance & Quantization:** [performance-strategy.md](performance-strategy.md)
- **Evaluate Model Workflow:** [../WORKFLOWS/evaluate-audio-model.md](../WORKFLOWS/evaluate-audio-model.md)

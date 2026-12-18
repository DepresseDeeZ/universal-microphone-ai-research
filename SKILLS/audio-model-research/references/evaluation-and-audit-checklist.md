# Audio Model Evaluation & Audit Checklist

*Last Verified: 2026-12-18*

---

## 1. Dual-Layer Commercial License Gate (Must Pass First)

Audit **both** source code AND pretrained weights independently before running benchmarks or writing integration code:

| Status | Allowed SPDX / Terms | Action |
| :--- | :--- | :--- |
| **`GREEN`** | `MIT`, `Apache-2.0`, `BSD-3-Clause`, `MS-PL` (both code & weights) | Approved for commercial bundling |
| **`YELLOW`** | `CC-BY-4.0` (e.g., `SCOREQ`), model-card-dependent (`ZipEnhancer`), multi-repo (`BSRNN`) | Document attribution / verify exact checkpoint card before bundling |
| **`RED`** | `CC-BY-NC 4.0` (`Demucs-Denoiser`), `CC BY-NC-SA 4.0` (`NISQA` weights), `Adobe Research NC` (`DeepAFx-ST`), `GPLv2/v3`/`AGPL-3.0`, Unreleased (`FINALLY`), Proprietary (`PercepNet`, `Miipher`) | **Hard Stop:** Do not bundle; use only `NISQA` in isolated internal R&D if needed, never in shipping artifacts |

---

## 2. Causality, Latency & Runtime Exportability Audit

1. **Algorithmic Latency Budget:**
   $$\text{Latency}_{\text{algo}} = \text{window} + \text{lookahead} + \text{hop}$$
   - **Mode 1 (Ultra-Low Latency):** 17–28 ms end-to-end (e.g., 10 ms hop + 1–2 lookahead frames; `RNNoise v0.2` / `DF3-LL`).
   - **Mode 2 (Default Studio Call):** 33–55 ms end-to-end (`DeepFilterNet3` + conditional `AP-BWE`).
   - **Mode 3 (Offline Studio):** Non-causal or multi-NFE diffusion/CFM (`MossFormer2_SE_48K`, `Resemble Enhance`, `VoiceFixer`).
2. **Causality Verification:** Perturb input at future frame $t + L + 1$ (where $L$ is declared lookahead) and verify output at frame $t$ changes by `0.0` (`< 1e-6` float tolerance).
3. **State Caching & Export Check:**
   - Verify no unsupported custom CUDA ops block `torch.onnx.export`.
   - Confirm recurrent states ($h_t$) and causal conv ring buffers $(k-1) \cdot d$ can be exposed as explicit ONNX I/O tensors (for `sonos/tract` / `pykeio/ort`) or `MLState` (Apple Core ML macOS 15+ / iOS 18+ static shapes).
   - Flag any `INT8` PTQ claims on STFT/phase heads unless backed by QAT and listening tests (check for "birdies").

---

## 3. Standardized 48 kHz Hardware & Distortion Test Matrix

Evaluate across all **4 hardware categories** and **7 URGENT distortion types**:
- **Cat A (Laptop MEMS):** Fan noise, keyboard transients, $RT_{60} \in [0.3\text{ s}, 1.2\text{ s}]$ room reverb.
- **Cat B (Bluetooth HFP / VPU):** 8 kHz CVSD / 16 kHz mSBC band-limiting, codec compression, packet loss.
- **Cat C (Budget USB / ECM):** 50/60 Hz mains hum, hard/soft peak clipping, wind/handling thumps.
- **Cat D (Pro Studio XLR):** Clean, high-SNR vocal recordings — **must show zero quality regression** (`SIG` and `ViSQOL v3` must not drop below raw input).

---

## 4. Validated Metrics & Scientific Traps

| Metric | License | Role | Critical Guardrail |
| :--- | :--- | :--- | :--- |
| **ViSQOL v3** | Apache-2.0 (`GREEN`) | Intrusive perceptual quality (MOS-LQO) | Use **48 kHz audio mode** for fullband; **16 kHz speech mode** for narrow/wideband |
| **ESTOI** | Permissive | Intelligibility under modulated noise | Reliable across noise types |
| **DNSMOS P.835** | MIT (`GREEN`) | Non-intrusive `SIG`, `BAK`, `OVRL` | Resamples internally to 16 kHz — pair with 48 kHz ViSQOL + listening |
| **UTMOS22 / SCOREQ** | MIT / CC-BY-4.0 | Non-intrusive SSL MOS | Good secondary perceptual check |
| **LSD (Log-Spectral Distance)** | Standard DSP | Spectral envelope accuracy (especially BWE) | Essential for `AP-BWE` and phase-regenerating models |
| **PESQ (ITU-T P.862)** | Patent-encumbered | **BANNED for 48 kHz** | **Withdrawn ITU standard; 8/16 kHz only.** Never judge 48 kHz models with PESQ |
| **SI-SDR (alone)** | Standard DSP | Waveform SNR | **Trap on BWE/generative:** Penalizes phase regeneration even when audio sounds better |
| **NISQA** | Code MIT / Weights `CC BY-NC-SA 4.0` | Multi-dim MOS (`Noisiness`, `Coloration`, `Discontinuity`, `Loudness`) | **Internal R&D only — never ship weights** |

### MUSHRA Listening Protocol (ITU-R BS.1534)
For close finalists, run blind listening on studio headphones with:
- Hidden clean reference, 3.5 kHz and 7 kHz low-pass anchors.
- Inspect specifically for: musical noise ("birdies"), underwater gain pumping, consonant clipping ("t"/"s" loss), and reverb tail chatter.

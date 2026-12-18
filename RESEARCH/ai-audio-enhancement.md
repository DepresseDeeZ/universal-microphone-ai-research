# AI Audio Enhancement Models, Benchmarks & Licensing

*Last Verified: 2026-12-18*

> **Mandatory Commercial Rule:** Every model below is evaluated on **both** technical performance (sample rate, causality, latency, MACs/RTF, PESQ/STOI/SI-SDR) **and** dual-layer licensing (code + pretrained weights) per the [License Register](../REFERENCES/licenses.md).

---

## 1. Real-Time Causal Models (Live Mic / Virtual Driver) `[Proven Implementation]`

| Model | License (Code / Weights) | Sample Rate | Latency / Hop | Params & Compute | Reported Benchmarks | Best Fit |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **DeepFilterNet 3** (and v1/v2) | **MIT / Apache-2.0** (`GREEN`) | **48 kHz** | **20–40 ms** (`df3` / `-ll`) | **2.14M** params; **0.34–0.35 GMACs/s**; CPU **RTF 0.08–0.19** (0.04 on `-ll`) | VoiceBank+DEMAND: **PESQ 3.17**, **STOI 0.944–0.947**, **SI-SDR 18.1–18.9 dB** | **Primary 48 kHz live desktop denoiser + dereverb** |
| **RNNoise (v0.2, Apr 2024)** | **BSD-3-Clause** (`GREEN`) | **48 kHz** | **10 ms** | ~60K–87K params; ~0.04 GMACs/s (SSE4.1/AVX2) | Ultra-lightweight hybrid DSP/GRU | **Ultra-low-CPU / battery / fallback mode** |
| **WebRTC APM (NS + AEC3 + AGC2)** | **BSD-3-Clause + Patents** (`GREEN`) | 8–48 kHz | **10 ms** | Ultra-low C++ CPU | Production VoIP baseline | **AEC3 echo cancellation + AGC2** |
| **GTCRN** | **MIT** (`GREEN`) | 16 kHz | **16 ms** hop | **48.2K** params; **33 MMACs/s** | VoiceBank: **PESQ ~2.87** | **Edge / mobile / embedded 16 kHz** |
| **LiSenNet** | **MIT** (`GREEN`) | 16 kHz | **16 ms** hop | **37K** params; **56 MMACs/s** | VoiceBank: **PESQ 3.08** | **Edge / mobile 16 kHz** |
| **DTLN** | **MIT** (`GREEN`) | 16 kHz | 32 ms win / 8 ms hop | ~987K params | Dual-domain (STFT + learned) | Legacy lightweight 16 kHz baseline |
| **FastFullSubNet / FullSubNet+** | **Apache-2.0 / MIT** (`GREEN`) | 16 kHz | Configurable | 8.67M (FSN+); Fast ~13% MACs | Strong full/sub-band fusion | Research / 16 kHz server |
| **PercepNet** | **Proprietary / Closed** (`RED`) | 48 kHz | 40 ms | Low CPU | Perceptual band + comb filter | Closed (AWS/Amazon patent-protected) |

### Why DeepFilterNet 3 Leads for Commercial 48 kHz Desktop Audio
- Native **48 kHz full-band** operation avoids 16 kHz downsampling/upsampling artifacts.
- Dual-stage ERB (Equivalent Rectangular Bandwidth) gain + complex **Deep Filtering** (multi-frame complex FIR filter on low-frequency periodic components) preserves vocal timbre and harmonics far better than pure magnitude masking.
- Ships with a production Rust implementation (`libDF` / `tract` / ONNX) under **MIT / Apache-2.0** ([GitHub Projects](../REFERENCES/github-projects.md)).

---

## 2. High-Quality Non-Causal & Offline Studio Models `[Experimental Research]` / `[Proven Implementation]`

These models cannot run in a 20 ms live VoIP budget (either due to non-causal lookahead or high compute/diffusion NFEs), making them ideal for **post-recording / podcast / video-editor "Studio Render" modes**:

| Model | License | Sample Rate | Causality / Compute | Key Benchmarks & Characteristics |
| :--- | :--- | :--- | :--- | :--- |
| **ZipEnhancer** | **Apache-2.0** (`YELLOW` — verify checkpoint card) | 16 kHz | Dual-path Down-Up Zipformer | **PESQ 3.69** (DNS) / **PESQ 3.63** (VoiceBank) |
| **MP-SENet** | **MIT** (`YELLOW` — non-causal default) | 16 kHz | ~2.05M params; Mag + Phase Transformer | **PESQ 3.50–3.60** on VoiceBank+DEMAND |
| **MossFormer2_SE_48K** (`ClearerVoice-Studio`) | **Apache-2.0 / MIT** (`GREEN` offline) | **48 kHz** | **~55M** params; CPU RTF > 1 | State-of-the-art offline 48 kHz speech enhancement |
| **TF-GridNet** | **Apache-2.0** (`GREEN`) | 8–48 kHz | Non-causal / heavy | **URGENT 2024/2025** baseline; strong multi-distortion SE |
| **BSRNN** | Varies (`Apache-2.0` ESPnet / `CC-BY-4.0` / `MIT`) (`YELLOW`) | 16 / 48 kHz | Band-split RNN | High-fidelity music/speech separation & SE |
| **MetricGAN+** | **MIT** (SpeechBrain) | 16 kHz | Non-causal BLSTM | Optimizes PESQ directly via discriminator (can sound metallic) |
| **Conv-TasNet / SepFormer** | **MIT** (SpeechBrain) | 8–16 kHz | Time-domain / Transformer | Multi-speaker separation rather than single-talker SE |

---

## 3. Generative Speech Restoration & Bandwidth Extension (BWE) `[Experimental Research]`

When a microphone signal is severely band-limited (8 kHz Bluetooth CVSD, 16 kHz mSBC, 4 kHz VPU) or heavily clipped/reverberant, **generative models** synthesize plausible missing frequencies:

| Model | License | Sample Rate | Architecture & Compute | Notes & Commercial Status |
| :--- | :--- | :--- | :--- | :--- |
| **AP-BWE** | **MIT** (`GREEN`) | **48 kHz** | Parallel Amplitude + Phase ConvNeXt; **18.1× RT CPU / 292.3× RT RTX 4090** | Fast, commercial-safe BWE for BT/headset upscaling |
| **VoiceFixer** | **MIT** (`GREEN` offline) | 44.1 kHz | ~112M params; ResUNet + TFGAN neural vocoder; GPU RTF ~0.02 | General restoration (noise, reverb, clipping, BWE) |
| **Resemble Enhance** | **MIT** (`GREEN` offline) | 44.1 kHz | ~356M total; Conditional Flow Matching; GPU RTF 0.13–0.83 | High perceptual quality; offline/batch only |
| **AudioSR** | **MIT** (`YELLOW` offline) | 48 kHz | **1.28B** params; Latent Diffusion (**100 NFEs**); RTF > 1 | Versatile audio super-resolution; far too heavy for live |
| **SGMSE+ / StoRM** | **MIT** (`YELLOW` offline) | 16 / 48 kHz | Score-based Diffusion / Stochastic Regen (30+ NFEs); GPU RTF 0.6–1.0+ | Strong dereverb + SE; offline only |
| **FINALLY** (NeurIPS 2024) | **Unreleased** (`RED`) | 48 kHz | GAN-based studio-like restoration | **Samsung weights unreleased**; cannot bundle |
| **Miipher / Miipher-2** | **Proprietary** (`RED`) | 24–48 kHz | SSL + text / million-hour restoration | Closed Google Research; no public weights |

---

## 4. Universal Benchmarks, Differentiable DSP & Licensing Traps `[Verified Science]`

### 4.1 URGENT Challenge (2024 / 2025)
- **URGENT** (*Universality, Robustness, and Generalizability for Speech Enhancement*, `Apache-2.0`, [Papers Index](../REFERENCES/papers.md)) benchmarks models across **7 distortion types** (additive noise, reverberation, clipping, bandwidth limitation, codec artifacts, packet loss, wind) and **14 intrusive + non-intrusive metrics** (PESQ, ESTOI, SI-SDR, ViSQOL, DNSMOS, UTMOS, phoneme/ASR WER, etc.), exposing models that overfit to clean 16 kHz VoiceBank.

### 4.2 Differentiable DSP (`dasp-pytorch` vs. DeepAFx-ST)
- **`dasp-pytorch`** (`Apache-2.0`, `GREEN`): Differentiable biquad EQ, compressors, gates, and reverb in PyTorch—ideal for training **hybrid AI-controlled DSP** where neural networks predict safe, bounded EQ/compressor parameters instead of raw waveforms.
- **DeepAFx-ST** (`Adobe Research Non-Commercial`, `RED`): **Licensing trap**—do not use in commercial products; use `dasp-pytorch` instead.

### 4.3 Critical Non-Commercial Traps (`RED`)
- **Demucs-Denoiser (`facebookresearch/denoiser`):** Helper scripts are MIT, but the **core model and DNS48/DNS64 weights are `CC-BY-NC 4.0`**—strictly non-commercial.
- **NISQA Pretrained Weights:** Code is MIT, but **weights are `CC BY-NC-SA 4.0`**—usable for internal R&D evaluation only, never ship in a commercial binary.

---

*Cross-References:* [Traditional DSP](./traditional-dsp.md) | [Low-End Microphone Restoration](./low-end-microphone-restoration.md) | [License Register](../REFERENCES/licenses.md)

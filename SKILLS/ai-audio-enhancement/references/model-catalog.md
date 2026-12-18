# Neural Audio Enhancement Model Catalog

*Last Verified: 2026-12-18*

Every model is evaluated on **technical capability** (sample rate, causality, latency, MACs/RTF, benchmarks) and **dual-layer licensing** (source code AND pretrained weights independently).

---

## 1. Real-Time Causal Models (Modes 1 & 2 Live Streaming)

| Model | Code / Weights License | Flag | Sample Rate | Latency / Hop | Params & Compute | Reported Benchmarks | Recommended Role |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **DeepFilterNet 3** (`df3`, `df3-ll`) | MIT / Apache-2.0 | `GREEN` | **48 kHz** | **20–40 ms** (`df3` / `-ll`) | 2.14M params; 0.34–0.35 GMACs/s; CPU RTF 0.08–0.19 (0.04 on `-ll`) | VoiceBank+DEMAND: PESQ 3.17, STOI 0.944–0.947, SI-SDR 18.1–18.9 dB | **Primary Mode 2 48 kHz denoiser + dereverb** (`df3-ll` for Mode 1) |
| **RNNoise (v0.2, Apr 2024)** | BSD-3-Clause | `GREEN` | **48 kHz** | **10 ms** | ~60K–87K params; ~0.04 GMACs/s (SSE4.1/AVX2) | Ultra-lightweight hybrid DSP/GRU | **Mode 1 ultra-low-CPU / battery / watchdog fallback** |
| **WebRTC APM (NS + AEC3 + AGC2)** | BSD-3-Clause + Patents | `GREEN` | 8–48 kHz | **10 ms** | Ultra-low C++ CPU | Production VoIP baseline | **AEC3 echo cancellation + AGC2 + last-resort NS fallback** |
| **GTCRN** | MIT | `GREEN` | 16 kHz | **16 ms** hop | 48.2K params; 33 MMACs/s | VoiceBank: PESQ ~2.87 | Edge / mobile / embedded 16 kHz |
| **LiSenNet** | MIT | `GREEN` | 16 kHz | **16 ms** hop | 37K params; 56 MMACs/s | VoiceBank: PESQ 3.08 | Edge / mobile 16 kHz |
| **DTLN** | MIT | `GREEN` | 16 kHz | 32 ms win / 8 ms hop | ~987K params | Dual-domain (STFT + learned) | Legacy lightweight 16 kHz baseline |
| **FastFullSubNet / FullSubNet+** | Apache-2.0 / MIT | `GREEN` | 16 kHz | Configurable | 8.67M (FSN+); Fast ~13% MACs | Strong full/sub-band fusion | Research / 16 kHz server |
| **PercepNet** | Proprietary / Closed | `RED` | 48 kHz | 40 ms | Low CPU | Perceptual band + comb filter | **Prohibited** (AWS/Amazon patent-protected, no official OSS) |

### Repository References
- DeepFilterNet: `https://github.com/Rikorose/DeepFilterNet`
- RNNoise: `https://github.com/xiph/rnnoise`
- WebRTC APM: `https://webrtc.googlesource.com/src/+/refs/heads/main/modules/audio_processing/`
- GTCRN: `https://github.com/Xiaobin-Rong/gtcrn`
- LiSenNet: `https://github.com/hyyan2k/LiSenNet`
- DTLN: `https://github.com/breizhn/DTLN`
- FullSubNet+ / FastFullSubNet: `https://github.com/thuhcsi/FullSubNet-plus` & `https://github.com/Audio-WestlakeU/FullSubNet`

---

## 2. Offline & Non-Causal Studio Models (Mode 3 Post-Production)

These models use non-causal lookahead or heavy Transformer/RNN backbones that exceed 20–55 ms live CPU budgets. Reserve them for **Mode 3 (Offline Studio Render)**.

| Model | License | Flag | Sample Rate | Causality / Compute | Key Benchmarks & Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **MossFormer2_SE_48K** (`ClearerVoice-Studio`) | Apache-2.0 / MIT | `GREEN` (offline) | **48 kHz** | Non-causal; ~55M params; CPU RTF > 1 | State-of-the-art offline 48 kHz speech enhancement |
| **TF-GridNet** (`URGENT` baseline) | Apache-2.0 | `GREEN` | 8–48 kHz | Non-causal / heavy | URGENT 2024/2025 baseline; strong multi-distortion SE |
| **ZipEnhancer** | Apache-2.0 | `YELLOW` | 16 kHz | Dual-path Down-Up Zipformer | PESQ 3.69 (DNS) / 3.63 (VoiceBank); verify checkpoint card |
| **MP-SENet** | MIT | `YELLOW` | 16 kHz | Non-causal default; ~2.05M params | Mag + Phase Transformer; PESQ 3.50–3.60 on VoiceBank |
| **BSRNN** | Varies (`Apache-2.0` / `CC-BY-4.0` / `MIT`) | `YELLOW` | 16 / 48 kHz | Band-split RNN | License depends on exact repo (`espnet` vs `sungwon23` vs `magronp`) |
| **MetricGAN+** | MIT (SpeechBrain) | `GREEN` (offline) | 16 kHz | Non-causal BLSTM | Optimizes PESQ directly via discriminator (can sound metallic) |

---

## 3. Generative Restoration & Bandwidth Extension (BWE)

| Model | License | Flag | Sample Rate | Architecture & Compute | Usage Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AP-BWE** | MIT | `GREEN` | **48 kHz** | Parallel Amplitude + Phase ConvNeXt; **18.1× RT CPU / 292.3× RT RTX 4090** | **Live conditional BWE** (run only when `effective_bandwidth < 14 kHz`, e.g., 8/16 kHz BT HFP or 4 kHz VPU) |
| **VoiceFixer** | MIT | `GREEN` (offline) | 44.1 kHz | ~112M params; ResUNet + TFGAN vocoder; GPU RTF ~0.02 | Mode 3 offline restoration (noise, reverb, clipping, BWE) |
| **Resemble Enhance** | MIT | `GREEN` (offline) | 44.1 kHz | ~356M total; Conditional Flow Matching; GPU RTF 0.13–0.83 | Mode 3 offline high-perceptual restoration |
| **AudioSR** | MIT | `YELLOW` (offline) | 48 kHz | 1.28B params; Latent Diffusion (**100 NFEs**); RTF > 1 | Offline only; far too heavy for live |
| **SGMSE+ / StoRM** | MIT | `YELLOW` (offline) | 16 / 48 kHz | Score-based Diffusion (30+ NFEs); GPU RTF 0.6–1.0+ | Offline only |
| **FINALLY** (NeurIPS 2024) | Unreleased Weights | `RED` | 48 kHz | GAN-based studio restoration | **Prohibited:** Samsung weights unreleased; cannot bundle |
| **Miipher / Miipher-2** | Proprietary | `RED` | 24–48 kHz | SSL + text restoration | **Prohibited:** Closed Google Research; no public weights |

---

## 4. Prohibited Commercial Traps (`RED`)

- **Demucs-Denoiser (`facebookresearch/denoiser`):** Helper scripts are MIT, but the **core model and DNS48/DNS64 weights are `CC-BY-NC 4.0`** (non-commercial).
- **NISQA Pretrained Weights:** Code is MIT, **weights are `CC BY-NC-SA 4.0`**. Internal R&D evaluation only; never ship in a commercial binary.
- **DeepAFx-ST (`DeepAFx-ST-dev`):** **Adobe Research Non-Commercial License**. Use Apache-2.0 `dasp-pytorch` instead.
- **Copyleft Audio Hosts (`GPLv2`/`GPLv3`/`AGPL-3.0`):** `BlackHole`, `EasyEffects`, `Equalizer APO`, `FxSound` (also playback-only) cannot be linked into proprietary commercial binaries.

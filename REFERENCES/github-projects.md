# Open-Source Models, DSP Libraries & Inference Runtimes Database

*Last Verified: 2026-12-18*

| Project | Repository URL | Category | Sample Rate | Causal / Streaming | Key Specs / Compute | License | Commercial Flag |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **DeepFilterNet (1/2/3)** | https://github.com/Rikorose/DeepFilterNet | Neural Denoise + Dereverb + LADSPA/Rust | 48 kHz | **Yes** (`df3` & `-ll`) | 2.14M params; ~0.34 GMACs/s; CPU RTF 0.04–0.19 | MIT / Apache-2.0 | **GREEN** (code + weights) |
| **RNNoise (v0.2)** | https://github.com/xiph/rnnoise | Ultra-light Neural Denoise | 48 kHz | **Yes** (10 ms) | ~60K–87K params; ~0.04 GMACs/s; SSE4.1/AVX2 | BSD-3-Clause | **GREEN** |
| **WebRTC APM** | https://webrtc.googlesource.com/src/+/refs/heads/main/modules/audio_processing/ | AEC3 + NS + AGC2 | 8–48 kHz | **Yes** (10 ms) | Ultra-low C++ CPU | BSD-3-Clause + Patents | **GREEN** |
| **GTCRN** | https://github.com/Xiaobin-Rong/gtcrn | Ultra-tiny Neural SE | 16 kHz | **Yes** (16 ms hop) | ~48.2K params; 33.0 MMACs/s | MIT | **GREEN** |
| **LiSenNet** | https://github.com/hyyan2k/LiSenNet | Ultra-tiny Neural SE | 16 kHz | **Yes** (16 ms hop) | ~37K params; 56 MMACs/s | MIT | **GREEN** |
| **DTLN** | https://github.com/breizhn/DTLN | Dual-domain Neural SE | 16 kHz | **Yes** (32 ms win) | ~987K params | MIT | **GREEN** |
| **FullSubNet+ / FastFullSubNet** | https://github.com/thuhcsi/FullSubNet-plus & https://github.com/Audio-WestlakeU/FullSubNet | Full/Sub-band SE | 16 kHz | Yes (Fast) / Config | 8.67M (FSN+); Fast ~13% MACs | Apache-2.0 / MIT | **GREEN** |
| **MP-SENet** | https://github.com/yxlu-0102/MP-SENet | Mag+Phase Transformer SE | 16 kHz | Non-causal default | ~2.05M params; PESQ 3.50–3.60 | MIT | **YELLOW** (non-causal) |
| **ClearerVoice-Studio / MossFormer2** | https://github.com/modelscope/ClearerVoice-Studio & https://github.com/alibabasglab/MossFormer2 | Offline 48 kHz SE | 48 kHz | **No** | ~55M params; CPU RTF > 1 | Apache-2.0 / MIT | **GREEN** (offline only) |
| **AP-BWE** | https://github.com/yxlu-0102/AP-BWE | Bandwidth Extension | 48 kHz | ConvNeXt (adaptable) | 18.1× RT CPU; 292.3× RTX 4090 | MIT | **GREEN** |
| **VoiceFixer** | https://github.com/haoheliu/voicefixer | Offline Speech Restoration | 44.1 kHz | **No** | ~112M params; GPU RTF ~0.02 | MIT | **GREEN** (offline only) |
| **Resemble Enhance** | https://github.com/resemble-ai/resemble-enhance | Offline CFM Restoration | 44.1 kHz | **No** | ~356M total; GPU RTF 0.13–0.83 | MIT | **GREEN** (offline only) |
| **AudioSR** | https://github.com/haoheliu/versatile_audio_super_resolution | Diffusion Audio SR | 48 kHz | **No** (100 NFEs) | 1.28B params; RTF > 1 | MIT | **YELLOW** (offline only) |
| **SGMSE+ / StoRM** | https://github.com/sp-uhh/sgmse | Diffusion SE/Dereverb | 16 / 48 kHz | **No** | 30+ NFEs; GPU RTF 0.6–1.0+ | MIT | **YELLOW** (offline only) |
| **URGENT Challenge** | https://github.com/urgent-challenge | Universal SE Benchmark | 8–48 kHz | TF-GridNet baseline | 7 distortions, 14 metrics | Apache-2.0 | **GREEN** |
| **dasp-pytorch** | https://github.com/csteinmetz1/dasp-pytorch | Differentiable DSP | Any | N/A (DSP) | Biquad/Comp/Gate/Reverb | Apache-2.0 | **GREEN** |
| **nara_wpe** | https://github.com/fgnt/nara_wpe | WPE Dereverberation | Any | Frame/Block-online | Low–Moderate CPU | MIT | **GREEN** |
| **spade-declipping** | https://github.com/andryr/spade-declipping | Sparse Audio Declipper | Any | Block-based | Iterative sparse optimization | MIT | **GREEN** |
| **Demucs-Denoiser** | https://github.com/facebookresearch/denoiser | Time-domain SE | 16 kHz | Yes | DNS48 / DNS64 | **CC-BY-NC 4.0** | **RED (Non-Commercial)** |
| **DeepAFx-ST** | https://github.com/csteinmetz1/DeepAFx-ST-dev | Neural Effects Style Transfer | Any | Offline/Block | DDSP style transfer | **Adobe Research NC** | **RED (Non-Commercial)** |
| **sonos/tract** | https://github.com/sonos/tract | Pure-Rust Inference | N/A | Streaming native | Zero C++/Python deps | MIT / Apache-2.0 | **GREEN** |
| **pykeio/ort** | https://github.com/pykeio/ort | Rust ONNX Runtime Bindings | N/A | Streaming/EP | DirectML/CUDA/CoreML/OpenVINO/QNN | MIT / Apache-2.0 | **GREEN** |
| **Google LiteRT** | https://github.com/google-ai-edge/LiteRT | Edge Inference (ex-TFLite) | N/A | Edge delegates | Android/iOS/Edge NPU | Apache-2.0 | **GREEN** |
| **Microsoft Driver Samples** | https://github.com/microsoft/Windows-driver-samples | SysVAD / ACX Templates | N/A | Kernel KMDF | Virtual audio driver reference | MS-PL | **GREEN** |
| **BlackHole** | https://github.com/ExistentialAudio/BlackHole | macOS Virtual Audio | Up to 768 kHz | Zero-latency HAL | `AudioServerPlugIn` | **GPLv3** | **RED (Copyleft)** |
| **Equalizer APO** | https://sourceforge.net/projects/equalizerapo/ | Windows APO Host | Any | Near-zero | PEQ + 64-bit VST2 | **GPLv2** | **RED (Copyleft)** |
| **EasyEffects** | https://github.com/wwmm/easyeffects | Linux PipeWire FX | 48 kHz | Yes | Full studio chain (Qt/QML 8.x) | **GPLv3+** | **RED (Copyleft)** |
| **FxSound** | https://github.com/fxsound2/fxsound-app | **Playback-Only** Enhancer | Any | Yes (output) | NOT a mic processor | **AGPL-3.0** | **RED (Copyleft + Output)** |
| **ViSQOL v3** | https://github.com/google/visqol | Intrusive Quality Metric | 16 / 48 kHz | Offline eval | NSIM-based MOS-LQO | Apache-2.0 | **GREEN** |
| **DNS-Challenge / DNSMOS** | https://github.com/microsoft/DNS-Challenge | Non-Intrusive MOS + Data | 16 kHz | Eval | `SIG`, `BAK`, `OVRL` ONNX | MIT | **GREEN** |
| **NISQA** | https://github.com/gabrielmittag/NISQA | Multi-dim Non-Intrusive MOS | 48 kHz | Eval | Noisiness/Coloration/Discont./Loudness | Code MIT / **Weights CC BY-NC-SA 4.0** | **RED (NC Weights)** |
| **UTMOS22 / SCOREQ** | https://github.com/sarulab-speech/UTMOS22 & https://github.com/alessandroragano/scoreq | Non-Intrusive MOS | 16 kHz | Eval | SSL MOS predictors | MIT / CC-BY-4.0 | **GREEN** |

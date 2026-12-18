# Commercial Dependency & Model Licensing Register

*Last Verified: 2026-12-18*

> **Mandatory Engineering Rule:** Both **source code** AND **pretrained model weights** must be audited independently. Several popular open-source repositories use a permissive license (MIT/Apache) for utility code while gating pretrained weights under Non-Commercial (`CC-BY-NC`) terms.

## GREEN — Commercial-Safe (Permissive: MIT / Apache-2.0 / BSD-3 / MS-PL)

| Asset | Code License | Weights / Binary License | Notes |
| :--- | :--- | :--- | :--- |
| **DeepFilterNet 1 / 2 / 3 (`libDF`)** | MIT / Apache-2.0 | **MIT / Apache-2.0** | Safe for commercial desktop/embedded binaries |
| **RNNoise (v0.2, Apr 2024)** | BSD-3-Clause | **BSD-3-Clause** | v0.2 retrained exclusively on public datasets |
| **WebRTC APM (AEC3, NS, AGC2)** | BSD-3-Clause | N/A (DSP) | Includes Google `PATENTS` grant |
| **GTCRN & LiSenNet** | MIT | MIT | Verify training data provenance before commercial fine-tuning |
| **AP-BWE** | MIT | MIT | Commercial-safe ConvNeXt BWE architecture |
| **VoiceFixer / Resemble Enhance** | MIT | MIT | Commercial-safe for offline studio mode |
| **ClearerVoice / MossFormer2** | Apache-2.0 / MIT | Apache-2.0 | Commercial-safe for offline studio mode |
| **`sonos/tract` & `pykeio/ort` & ONNX Runtime** | MIT / Apache-2.0 | N/A (Runtime) | Safe inference engines |
| **`dasp-pytorch`** | Apache-2.0 | N/A (DSP) | Safe Differentiable DSP primitives |
| **`nara_wpe` & `spade-declipping`** | MIT | N/A (DSP) | Safe WPE dereverb & A-SPADE declipping |
| **Microsoft `Windows-driver-samples` (SysVAD/ACX)** | MS-PL | N/A | Safe Windows kernel driver reference base |
| **Google `visqol` (v3)** | Apache-2.0 | Apache-2.0 | Safe evaluation metric |
| **Microsoft `DNS-Challenge` / DNSMOS** | MIT | MIT (ONNX) | Safe evaluation metric |
| **UTMOS22 / SpeechMOS** | MIT | MIT | Safe evaluation metric |

## YELLOW — Conditional / Requires Specific Verification

| Asset | License | Condition / Risk |
| :--- | :--- | :--- |
| **ZipEnhancer** | Apache-2.0 | Verify specific ModelScope checkpoint card and causal variant before commercial bundling |
| **BSRNN** | Varies (`MIT` / `Apache-2.0` / `CC-BY-4.0`) | License depends on exact implementation (`espnet` Apache-2.0 vs `sungwon23` CC-BY-4.0 vs `magronp` MIT) |
| **SCOREQ** | CC-BY-4.0 | Requires attribution; check commercial checkpoint terms |
| **AudioSR / SGMSE+ / StoRM** | MIT | Safe license, but non-causal/diffusion compute makes them offline-only |
| **Steinberg ASIO SDK** | Proprietary / GPLv3 | Requires signed Steinberg agreement for closed-source distribution; unnecessary for virtual mics |

## RED — Prohibited for Commercial Proprietary Bundling

| Asset | License / Restriction | Trap / Why Prohibited |
| :--- | :--- | :--- |
| **Demucs-Denoiser (`facebookresearch/denoiser`)** | **CC-BY-NC 4.0** (only helper scripts are MIT) | **Non-Commercial Trap:** Core model & DNS48/DNS64 weights forbid commercial use |
| **NISQA Pretrained Weights** | Code MIT / **Weights CC BY-NC-SA 4.0** | **Non-Commercial Trap:** OK for internal R&D evaluation, illegal to ship weights in commercial product |
| **DeepAFx-ST (`DeepAFx-ST-dev`)** | **Adobe Research License (Non-Commercial)** | Use Apache-2.0 `dasp-pytorch` instead |
| **FxSound (`fxsound-app`, `fxsound-driver`)** | **AGPL-3.0** | Strong network/distribution copyleft (also playback-only, not mic) |
| **BlackHole / EasyEffects / NoiseTorch / Werman RNNoise** | **GPLv3** | Strong copyleft; write clean-room macOS HAL driver from Apple sample |
| **Equalizer APO** | **GPLv2** | Strong copyleft; study architecture only |
| **PercepNet / Miipher / Miipher-2** | **Proprietary / Closed** | No official OSS code or weights; AWS/Google patent-protected |
| **FINALLY (NeurIPS 2024)** | **Unreleased Samsung Weights** | Official weights not released; only 3P training scripts exist |
| **POLQA (ITU-T P.863)** | **Commercial Patent License** | Requires paid OPTICOM OEM license |

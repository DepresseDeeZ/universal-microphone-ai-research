# Technical Risks & Complexity Matrix

*Last Updated: 2026-12-18*

This register tracks the highest-impact technical, operational, and licensing risks across the project, along with concrete mitigations and architectural owners.

## 1. Risk Register

| ID | Risk | Category | Severity | Likelihood | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **R-01** | **Windows KMDF Driver BSODs / WHQL Delays** | OS / Kernel | **Critical** | Medium | Blocks MVP-B Windows release; system crashes damage user trust | Keep KMDF `ACX`/`WaveRT` driver strictly **thin** (zero DSP/ML in kernel); base on MS-PL `Windows-driver-samples`; decouple MVP-A core validation ([ADR-005](../ARCHITECTURE/decisions.md#adr-005-phased-delivery--mvp-a-core-first-then-mvp-b-windows-system-wide-driver)); run Driver Verifier + HLK early. |
| **R-02** | **Double-Processing Degradation in Target Apps** | Ecosystem / UX | High | **High** | Discord Krisp / Zoom / browser WebRTC NS+AGC stack on top of our output, causing underwater pumping | Ship **Double-Processing Avoidance Wizard** detecting active sessions (`IAudioSessionManager2` / CoreAudio / PipeWire) and guiding users to disable redundant app DSP. |
| **R-03** | **CPU Contention & Tail-Latency Dropouts** | Real-Time Perf | High | Medium | Gaming or video calls spike CPU load, causing SPSC buffer underruns and audible clicks | Enforce Ross Bencina wait-free callback rules; elevate worker via `MMCSS`/`AudioWorkgroups`/`RTKit`; run continuous **RTF Watchdog** fallback ladder (`DF3+BWE` -> `DF3` -> `DF3-LL` -> `RNNoise` -> `WebRTC` -> `Bypass`). |
| **R-04** | **STFT / `INT8` PTQ Quantization Artifacts** | ML / DSP | Medium | High | Naive `INT8` or `FP16` STFT quantization destroys quiet consonant tails and introduces metallic ringing | Keep STFT/iSTFT and complex ERB masks in **`FP32`**; never ship `INT8` PTQ without QAT and `DNSMOS` + `ViSQOL v3` + blind listening gates. |
| **R-05** | **Bluetooth HFP / VPU Bandwidth Collapse** | Hardware | Medium | **High** | Classic BT HFP drops to 8 kHz CVSD / 16 kHz mSBC; VPU earbuds low-pass at ~4 kHz | Fingerprint via `BTHHFENUM` / `kAudioDevicePropertyTransportType` / `api.bluez5.profile`; trigger conditional causal **`AP-BWE`** only when effective BW < 14 kHz. |
| **R-06** | **Over-Processing Clean Studio Microphones** | Acoustic Quality | Medium | Medium | Aggressive neural denoise/EQ degrades natural timbre of Category D XLR/LDC mics | 7-second calibration (`WADA-SNR`, `ILTASS`, `IMCRA`) classifies Category D, bypasses `AP-BWE`, clamps EQ to ±6 dB, and limits neural attenuation. |
| **R-07** | **License Contamination (`CC-BY-NC` / `GPL`)** | Legal / IP | **Critical** | Medium | Bundling `Demucs-Denoiser` weights, `NISQA` weights, or `BlackHole`/`EasyEffects` code blocks commercial distribution | Enforce [ADR-006](../ARCHITECTURE/decisions.md#adr-006-strict-permissive-spdx-license-policy); audit both code AND weights in [../REFERENCES/licenses.md](../REFERENCES/licenses.md); build clean-room macOS `AudioServerPlugIn`. |
| **R-08** | **GPU/NPU Execution Provider Dispatch Overhead** | Inference | Medium | High | Offloading 10 ms audio frames (<500 KB) to `DirectML`/`CUDA` incurs DMA + kernel launch latency > CPU SIMD time | Default to CPU SIMD via `sonos/tract` for live Mode 1/2; restrict `pykeio/ort` GPU/NPU EPs to Mode 3 offline batching or verified low-overhead NPUs. |

## 2. Implementation Complexity Assessment

| Subsystem | Complexity | Primary Bottlenecks | De-Risking Action |
| :--- | :--- | :--- | :--- |
| **5-Stage Deterministic DSP** | Medium | Avoiding phase/pre-ringing bugs, 4x oversampling CPU cost, VAD-gated leveler tuning | Unit-test every biquad, limiter (`-1.0 dBTP`), and stage order against [enhancement-pipeline.md](../ARCHITECTURE/enhancement-pipeline.md). |
| **Neural Streaming (`tract` + `DF3`/`AP-BWE`)** | Medium–High | Stateful GRU/Conv ring-state management, 20 ms crossfade on RTF fallback | Build standalone Rust streaming harness in Phase 1 before OS driver integration. |
| **7-Second Auto-Calibration** | Medium | Reliable blind $RT_{60}$/`SRMR` & `ILTASS` estimation in noisy rooms without false triggers | Validate estimators on synthetic + real WAV corpus in Phase 2 (`SKILLS/microphone-calibration/`). |
| **Windows KMDF `ACX`/`WaveRT` Driver** | **Very High** | Kernel-mode concurrency, WaveRT cyclic buffer alignment, EV/WHQL signing | Defer to MVP-B (Phase 4); keep zero DSP/ML in kernel; isolate IPC behind shared-memory ring buffer. |
| **macOS HAL `AudioServerPlugIn`** | High | `coreaudiod` sandbox restrictions, clean-room implementation without GPL reference code | Build directly from Apple's official `AudioServerPlugIn` sample; test notarization early in Phase 3–4. |
| **Linux PipeWire `Audio/Source`** | Low–Medium | Quantum negotiation across diverse desktop distros and `RTKit` permissions | Target standard PipeWire `libpipewire` APIs with 128/256 quantum defaults. |

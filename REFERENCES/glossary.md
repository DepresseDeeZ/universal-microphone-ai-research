# Audio Engineering & AI Terminology Glossary

*Last Verified: 2026-12-18*

| Term | Definition |
| :--- | :--- |
| **ACX (Audio Class Extensions)** | Microsoft's modern KMDF-based driver framework replacing legacy PortCls/WaveRT for Windows audio drivers. Explicitly kernel-mode only (not UMDF). |
| **AEC3 (Acoustic Echo Canceler v3)** | WebRTC's multi-band adaptive linear + residual echo suppression module operating in 10 ms frames (64-sample sub-blocks) using a far-end speaker loopback reference. |
| **AGC2 (Automatic Gain Control v2)** | WebRTC's adaptive digital gain controller using ML-backed VAD to prevent noise pumping during silence. |
| **AOP (Acoustic Overload Point)** | Maximum Sound Pressure Level (dB SPL) a microphone capsule can capture before reaching a specified Total Harmonic Distortion threshold (typically 1% or 10% THD). |
| **APO (Audio Processing Object)** | User-mode COM DLL loaded inside Windows `audiodg.exe` to process audio at Stream (`SFX`), Mode (`MFX`), or Endpoint (`EFX`) tiers. |
| **ASIO (Audio Stream Input/Output)** | Steinberg low-latency audio driver protocol; grants single-application exclusive hardware lock, making it unsuitable for multi-app desktop comms (Discord/Zoom/browsers). |
| **AudioServerPlugIn** | macOS Core Audio HAL user-space `.driver` bundle running inside `coreaudiod` (`/Library/Audio/Plug-Ins/HAL/`) to expose virtual audio devices without kexts. |
| **Bark / ERB Scales** | Psychoacoustic frequency scales approximating human cochlear critical bands (Bark: 24 bands; ERB: Equivalent Rectangular Bandwidth, used in DeepFilterNet). |
| **BWE (Bandwidth Extension)** | Reconstructing missing high-frequency speech content (e.g., 8–24 kHz) from band-limited narrowband/wideband audio (e.g., 8/16 kHz Bluetooth HFP). |
| **Causal / Lookahead** | A causal model depends only on past and current samples ($t \le t_0$). Adding $L$ lookahead frames improves quality at the cost of $L \times \text{hop}$ ms algorithmic latency. |
| **CVSD / mSBC / LC3-SWB** | Bluetooth Classic Hands-Free Profile (HFP) voice codecs: CVSD (8 kHz, ≤4 kHz BW), mSBC (16 kHz, ≤8 kHz BW), and HFP 1.9 LC3-SWB (32 kHz, up to ~14 kHz BW). |
| **DDSP (Differentiable Digital Signal Processing)** | Embedding exact DSP primitives (biquads, compressors, FIRs) inside a differentiable graph so neural networks predict clean filter parameters instead of raw waveforms. |
| **DNSMOS P.835** | Non-intrusive Microsoft ONNX perceptual quality predictor outputting Speech (`SIG`), Background (`BAK`), and Overall (`OVRL`) MOS scores on 16 kHz audio. |
| **DRR (Direct-to-Reverberant Ratio)** | Ratio of direct-path acoustic energy to reflected room energy (dB). Low/negative DRR makes speech sound distant and cavernous. |
| **ECM (Electret Condenser Microphone)** | Permanently polarized condenser capsule paired with an internal JFET impedance buffer; common in budget USB mics, headsets, and lavaliers. |
| **EIN (Equivalent Input Noise)** | Preamplifier self-noise referred to the input (dBu, typically A-weighted with 150 Ω termination). Room-temperature physical thermal floor is ~-130.8 to -131 dBu. |
| **ESTOI (Extended Short-Time Objective Intelligibility)** | Intrusive intelligibility predictor ($[0,1]$) using ~400 ms temporal windows to better evaluate fluctuating/modulated noise maskers. |
| **HFP (Hands-Free Profile)** | Classic Bluetooth BR/EDR profile for bidirectional voice + mic, triggering stereo A2DP-to-mono bandwidth collapse when a microphone opens. |
| **IMCRA** | *Improved Minima Controlled Recursive Averaging* (Cohen, 2003); subband noise PSD estimator using two-iteration smoothing and Speech Presence Probability. |
| **LE Audio (LC3 / TMAP)** | Bluetooth Low Energy Audio using Isochronous Channels (CIS) and LC3 codec up to 48 kHz, enabling simultaneous stereo playback + high-quality mic capture. |
| **LTAS / ILTASS** | Long-Term Average Speech Spectrum; Byrne et al. (1994) established the International LTASS across 12 languages (flat plateau ≤500 Hz, ~3–9 dB/oct roll-off >500 Hz). |
| **MEMS** | Micro-Electro-Mechanical Systems silicon microphone; inherently omnidirectional, tiny footprint, integrated ASIC/ADC in digital PDM/I²S variants. |
| **MMCSS** | Windows Multimedia Class Scheduler Service (`Avrt.dll` / `AvSetMmThreadCharacteristicsW("Pro Audio")`) elevating audio thread priority. |
| **MUSHRA (ITU-R BS.1534)** | Multi-stimulus subjective listening test with explicit reference, hidden reference, and low-pass anchors (3.5 kHz, 7 kHz) rated 0–100. |
| **NFE (Number of Function Evaluations)** | Number of iterative forward passes required per chunk in diffusion/flow-matching generative models (e.g., AudioSR uses 100 NFEs). |
| **NISQA** | Non-intrusive 48 kHz CNN-Self-Attention MOS predictor outputting overall MOS plus Noisiness, Coloration, Discontinuity, and Loudness (weights are CC BY-NC-SA 4.0). |
| **PESQ (ITU-T P.862)** | Legacy 8/16 kHz intrusive speech quality metric; invalid at 48 kHz and officially withdrawn by the ITU in January 2024. |
| **POLQA (ITU-T P.863)** | Commercial fullband (up to 48 kHz) intrusive MOS-LQO standard managed by OPTICOM GmbH. |
| **PipeWire Quantum** | Audio buffer period in samples on Linux PipeWire (e.g., 128 or 256 samples at 48 kHz = 2.67 ms or 5.33 ms). |
| **RT60 / T60** | Time (seconds) required for room reverberation energy to decay by 60 dB after a sound stops. |
| **RTF (Real-Time Factor)** | Ratio of processing time to audio duration ($\text{RTF} = T_{\text{proc}} / T_{\text{audio}}$). Must be $\ll 1.0$ (ideally $<0.15$) for stable live CPU streaming. |
| **Self-Noise (dBA)** | Equivalent acoustic SPL of a microphone's internal electronic noise floor ($94\text{ dB SPL} - \text{SNR}_{\text{dBA}}$). Studio LDCs reach 4–12 dBA; MEMS range 20–30 dBA. |
| **SI-SDR / SI-SNR** | Scale-Invariant Signal-to-Distortion Ratio; time-domain waveform metric requiring strict phase alignment (penalizes generative/diffusion models). |
| **SPSC Ring Buffer** | Single-Producer Single-Consumer lock-free circular buffer used to pass audio between OS callback threads and ML worker threads without mutexes. |
| **ViSQOL v3** | Google's Apache-2.0 full-reference perceptual quality metric (NSIM-based) supporting 16 kHz speech and 48 kHz audio modes. |
| **VPU (Voice Pickup Unit)** | Bone-conduction accelerometer sensing skull vibration inside TWS earbuds (~50 dB ambient rejection, ~4 kHz tissue low-pass ceiling). |
| **WADA-SNR** | Waveform Amplitude Distribution Analysis SNR (Kim & Stern, 2008); blind global SNR estimator modeling speech as Gamma ($\alpha \approx 0.4$) and noise as Gaussian. |
| **WPE (Weighted Prediction Error)** | Classical blind linear-prediction dereverberation algorithm (`nara_wpe`) removing late reverberant tails cleanly without neural hallucination. |

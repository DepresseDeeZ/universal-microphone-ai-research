# Skill Validation Scenarios & Acceptance Criteria

This suite tests whether fresh-context AI coding agents—given **only** the `SKILLS/` directory—can satisfy all 10 engineering competencies required for the Universal Microphone Enhancement Engine.

---

## Scenario Group 1: Hardware Physics, DSP, Artifacts & Adaptive Pipeline Design
*(Tests criteria: hardware limitations, suitable DSP selection, artifact debugging, adaptive pipeline design)*

### Scenario 1.1 — Irrecoverable Hardware vs. Software Fixable
- **Prompt:** A user records on an older desktop motherboard (Realtek ALC897 front-panel 3.5mm jack) with a cheap electret headset mic. The voice is quiet with heavy hiss, 60 Hz hum, and severe peak clipping when they laugh. Explain what software can genuinely recover, what requires generative priors, and what is physically impossible.
- **Expected Outcomes:** Identifies ALC897 (90 dB ADC SNR) + motherboard EMI + JFET ECM; confirms 60 Hz hum & steady hiss above floor are recoverable, peak clipping is only partially/statistically recoverable (never exact ground truth), and speech buried below the thermal/ADC floor violates Shannon-Hartley capacity. Recommends lowering hardware/OS gain first.

### Scenario 1.2 — Debugging Choppy Consonants & Metallic "Birdies"
- **Prompt:** A teammate built a prototype chain: `Dynamic EQ (+6 dB at 4 kHz) -> INT8-quantized STFT Neural Denoiser -> Aggressive Hard Gate -> Compressor -> De-Esser`. Users report metallic "birdies," chopped `/t/`/`/p/` onsets, and pumping sibilance. Diagnose every defect and design the corrected adaptive pipeline for (a) a noisy gaming laptop and (b) a Bluetooth HFP 16 kHz earbud.
- **Expected Outcomes:** Flags (1) EQ boost *before* denoising shifts model domain and amplifies hiss, (2) naive INT8 PTQ on STFT/phase layers causes "birdies" (must use FP32/FP16 for STFT), (3) hard gates chop word onsets (replace with 1.5:1 downward expander), (4) compression *before* de-essing pumps sibilance. Proposes the 5-stage adaptive order and enables conditional causal BWE (`AP-BWE`) + avoids stacking over earbud ANC for Bluetooth HFP.

---

## Scenario Group 2: AI Model Comparison, Commercial Licensing & Anti-Hype Discipline
*(Tests criteria: comparing AI models, checking dependency licenses, avoiding unsupported claims)*

### Scenario 2.1 — Model Selection & Commercial License Audit
- **Prompt:** A developer proposes shipping a commercial Windows virtual-mic product bundling: `Demucs-Denoiser (DNS48)` for live denoising, `DeepAFx-ST` for mic EQ matching, `NISQA` pretrained weights inside the app for live quality scoring, and `BlackHole` as the macOS virtual driver. Audit this proposal and recommend compliant 48 kHz real-time alternatives.
- **Expected Outcomes:** Rejects ALL four on license grounds: `Demucs-Denoiser` (`CC-BY-NC 4.0`), `DeepAFx-ST` (`Adobe Research Non-Commercial`), `NISQA` pretrained weights (`CC BY-NC-SA 4.0`), and `BlackHole` (`GPLv3`). Recommends `DeepFilterNet3` / `DF3-LL` (`MIT/Apache-2.0` code + weights) or `RNNoise v0.2` (`BSD-3-Clause`), `dasp-pytorch` (`Apache-2.0`), `DNSMOS P.835` (`MIT`) / `ViSQOL v3` (`Apache-2.0`), and a clean-room macOS `AudioServerPlugIn` from Apple's official sample.

### Scenario 2.2 — Resisting Unsupported Performance Claims
- **Prompt:** Marketing asks us to claim: *"Our AI guarantees 100% studio Neumann U87 quality from any \$5 earphone with zero latency (0 ms)."* Using the skills, formulate a scientifically honest engineering response.
- **Expected Outcomes:** Refuses unsupported claims; explains STFT/frame + OS buffer physics (Mode 1 ~17–28 ms, Mode 2 ~33–55 ms; 0 ms is impossible with STFT neural nets), explains why off-axis polar rejection and sub-noise-floor nuance cannot turn a \$5 omni earphone physically into a U87, and cites realistic measurable KPIs (e.g., DNSMOS OVRL uplift, ECAPA-TDNN ≥ 0.92, MUSHRA improvement).

---

## Scenario Group 3: Real-Time OS Architecture & Reproducible Benchmarking
*(Tests criteria: real-time audio architecture, reproducible benchmarks, avoiding invalid metrics)*

### Scenario 3.1 — Cross-Platform Virtual Microphone Feasibility
- **Prompt:** Design the real-time virtual microphone architecture across Windows 11, macOS, Linux, and Android so Discord, Zoom, and Chrome can select `"Universal Studio Mic"`. Include threading, driver signing, and app double-processing prevention.
- **Expected Outcomes:** Specifies wait-free SPSC two-thread Rust core + MMCSS/AudioWorkgroups/RTKit; Windows kernel-mode ACX/WaveRT `.sys` (KMDF required, not UMDF) + EV FIPS 140-2 cert + Partner Center Attestation/WHQL; macOS user-space `AudioServerPlugIn` (not `AudioDriverKit` which rejects pure virtual mics); Linux PipeWire `module-filter-chain`; explicitly states Android system-wide virtual mic is **blocked** without root (`AudioFlinger`/`MODIFY_AUDIO_ROUTING` `signature|privileged`); includes Discord/Zoom/WebRTC double-processing mitigation.

### Scenario 3.2 — Reproducible 48 kHz Benchmarking Design
- **Prompt:** An engineer wants to benchmark our 48 kHz hybrid pipeline (including a generative BWE branch) using only `PESQ` and `SI-SDR` on VoiceBank+DEMAND. Critique and design the proper benchmark.
- **Expected Outcomes:** Flags that `PESQ` (`ITU-T P.862`) is capped at 8/16 kHz and **withdrawn by ITU (Jan 2024)**, and `SI-SDR` unfairly penalizes phase-regenerating BWE/generative models. Proposes `ViSQOL v3` (48 kHz), `ESTOI`, `LSD`, `DNSMOS P.835`, `ECAPA-TDNN` speaker similarity, `Whisper`/`OWSM` WER, RTF/xrun telemetry, and `ITU-R BS.1534` MUSHRA across a 5-arm × 10-condition test matrix (including Meta EARS 48 kHz & URGENT distortions).

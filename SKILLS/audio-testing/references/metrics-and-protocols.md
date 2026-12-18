# Audio QA Metrics, Licensing & Evaluation Protocols

## 1. Metric Deep Dive & Failure Modes

### Why PESQ Is Deprecated for Modern Voice AI
- **ITU-T P.862 (PESQ)** was officially **withdrawn in January 2024**.
- Operates strictly at `8 kHz` (narrowband) or `16 kHz` (wideband), completely blind to `8–24 kHz` spectral content, sibilance preservation, and bandwidth extension (`AP-BWE`).

### Why SI-SDR Fails on Generative Enhancement
- **SI-SDR** computes projection error in the raw time domain:
  $$\text{SI-SDR} = 10 \log_{10} \frac{\|\alpha s\|^2}{\|\hat{s} - \alpha s\|^2}, \quad \alpha = \frac{\langle \hat{s}, s \rangle}{\|s\|^2}$$
- Any model that resynthesizes phase (vocoders, diffusion, conditional flow matching, `VoiceFixer`, `AudioSR`) or shifts phase via minimum-phase IIR filtering will suffer massive SI-SDR drops even when human listeners rate the output higher than the noisy input.

### Commercial Licensing Summary
- **Safe for Commercial Bundling & CI:** `ViSQOL v3` (`Apache-2.0`), `DNSMOS P.835` (`MIT` code + ONNX), `ECAPA-TDNN` via SpeechBrain (`Apache-2.0`), `Whisper` (`MIT`).
- **Internal R&D Evaluation Only:** `NISQA` weights (`CC BY-NC-SA 4.0` — never ship in commercial binaries or SaaS endpoints). `UTMOS22`/`SCOREQ` (`MIT` / `CC-BY-4.0` — verify checkpoint attribution).
- **Paid OEM License Required:** `POLQA` (ITU-T P.863 via OPTICOM).

---

## 2. Quantization Regression Protocol

Before shipping any `FP16` or `INT8` quantized model:
1. Keep **STFT / iSTFT** and complex ERB mask multiplication in **`FP32`** (speech enhancement spans `> 80 dB` dynamic range; quantizing STFT/phase causes metallic "zipper" noise).
2. Never ship `INT8` Post-Training Quantization (PTQ) without Quantization-Aware Training (QAT) or per-channel dynamic calibration.
3. Run the quantized candidate through `DNSMOS P.835` + `ViSQOL v3` (48 kHz) + `ECAPA-TDNN` + MUSHRA spot-checks against the `FP32` baseline; reject if `SIG` drops by `> 0.05` MOS or `ViSQOL` drops by `> 0.1` MOS-LQO.

---

## 3. Subjective Listening Test Setup

### ITU-T P.835 (Three-Scale Evaluation)
Listeners rate each clip on three separate 5-point ACR scales in randomized order:
1. **SIG:** Speech signal distortion (`1 = Very degraded` → `5 = Not degraded`).
2. **BAK:** Background noise intrusiveness (`1 = Very intrusive` → `5 = Not noticeable`).
3. **OVRL:** Overall quality (`1 = Bad` → `5 = Excellent`).

### ITU-R BS.1534 (MUSHRA)
- Present all 5 Arms simultaneously alongside the **Hidden Reference** (clean 48 kHz target) and a **Low-Pass Anchor** (e.g., `3.5 kHz` LPF or noisy raw clip) on a `0–100` continuous slider.
- Discard raters who score the Hidden Reference below `90` on `> 15%` of trials.

### ITU-T P.808 (Crowdsourced ACR)
- Use `5`-point Absolute Category Rating with embedded trapping clips (known-bad and known-clean anchors) and hearing/headphone screening tests to filter unreliable crowd workers.

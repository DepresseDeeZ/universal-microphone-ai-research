---
name: audio-testing
description: "Use when designing or running speech-enhancement benchmarks, 48 kHz fullband QA pipelines, model regression gates, subjective listening tests (ITU-T P.835, MUSHRA, P.808), or diagnosing misleading metric results (withdrawn PESQ, SI-SDR penalties on generative models, NISQA CC BY-NC-SA 4.0 licensing traps)."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Audio Benchmarking & 48 kHz Speech Enhancement QA

Single-number audio metrics routinely mislead speech-enhancement teams: legacy standards are withdrawn or band-limited to `16 kHz`, waveform-matching scores punish generative models that sound great to humans, and popular MOS predictors carry non-commercial weight licenses. Evaluate every model release with a multi-metric `48 kHz` QA suite, speaker/WER integrity checks, and a 5-arm × 10-condition matrix.

---

## 1. Objective Metric Pitfalls to Avoid

Never gate a model release or architecture decision on these common traps:

1. **PESQ (ITU-T P.862) — Withdrawn (Jan 2024):**
   - Legacy `8 / 16 kHz` narrowband/wideband standard officially withdrawn by ITU-T in January 2024.
   - Completely blind to `8–24 kHz` spectral content, sibilance (`/s/`, `/f/`), and bandwidth extension (`AP-BWE`). Do not use as a primary QA gate.
2. **SI-SDR on Generative Models:**
   - Scale-Invariant Signal-to-Distortion Ratio requires sample-accurate time-domain waveform and phase alignment.
   - Phase-agnostic generative restoration models (`VoiceFixer`, `AudioSR`, diffusion, conditional flow matching) and minimum-phase IIR EQ chains score poorly on SI-SDR even when perceptual quality is substantially higher than raw input.
3. **NISQA Weight Licensing Trap:**
   - NISQA evaluates `48 kHz` audio across four dimensions (Noisiness, Coloration, Discontinuity, Loudness) and its codebase is `MIT`, **but its pre-trained weights are `CC BY-NC-SA 4.0`**.
   - **Rule:** Safe for internal R&D evaluation; **prohibited from bundling or shipping in commercial products**.
4. **STOI / ESTOI & Dataset Blind Spots:**
   - STOI/ESTOI resample internally to `10 kHz` (`≤ 5 kHz` bandwidth) to predict intelligibility, so they are blind to `5–24 kHz` sibilance, metallic artifacts, "underwater" musical noise, or vocal unpleasantness.
   - **VoiceBank+DEMAND** alone is saturated on modern models and lacks expressive/non-verbal speech, reverberation, clipping, and BT HFP distortions; treat it only as a legacy sanity check alongside **Meta EARS (`48 kHz`)** and **URGENT (`8–48 kHz`)**.

---

## 2. Recommended Multi-Metric 48 kHz QA Stack

Combine commercial-safe perceptual, speaker-identity, and linguistic-integrity metrics (for live in-app `48 kHz` diagnostics where no reference exists and `NISQA` weights cannot ship, use deterministic blind estimators `WADA-SNR`, `IMCRA`, and `SRMR`):

| Category | Metric | Sample Rate | License | Role in QA Pipeline |
| :--- | :--- | :--- | :--- | :--- |
| **Intrusive Fullband** | **ViSQOL v3** | `16 / 48 kHz` | **Apache-2.0** | Primary commercial-safe fullband perceptual MOS-LQO (`NSIM` patch similarity). |
| **Intrusive High-Band BWE** | **High-Band LSD (`8–24 kHz`)** | `48 kHz` | Open formula | Measures upper-band spectral reconstruction accuracy when `AP-BWE` is active (covers `16 kHz` metric blind spot). |
| **Intrusive Commercial** | **POLQA** (ITU-T P.863) | `8–48 kHz` | Commercial OEM (OPTICOM) | Optional telecom/enterprise benchmark if licensed. |
| **Non-Intrusive MOS** | **DNSMOS P.835** / **UTMOS22** | `16 kHz` | **MIT** | Reference-free `SIG`, `BAK`, `OVRL` (`DNSMOS`) and SSL MOS (`UTMOS22`) for real-world recordings. |
| **Non-Intrusive SSL MOS** | **SCOREQ** | `16 kHz` | **CC-BY-4.0** | Contrastive SSL MOS predictor (verify attribution/checkpoint terms). |
| **Non-Intrusive (R&D Only)** | **NISQA** | `48 kHz` | Code: MIT / Weights: **CC BY-NC-SA 4.0** | Internal 48 kHz R&D diagnostics only (never ship weights). |
| **Speaker Identity** | **ECAPA-TDNN** (SpeechBrain) | `16 kHz` | Apache-2.0 | Cosine similarity between clean/noisy reference and enhanced speaker embeddings; catches voice-timbre drift or generative hallucination. |
| **Linguistic Integrity** | **Whisper / OWSM WER** | `16 kHz` | MIT / Apache-2.0 | Word Error Rate delta; ensures aggressive denoising does not erase unvoiced fricatives (`/s/`, `/f/`, `/t/`). |

### Sample-Rate & Alignment Rules for Automated QA
1. **Never upsample `16 kHz` outputs to `48 kHz` to fake fullband ViSQOL:** Only compute `48 kHz` ViSQOL v3 on true `48 kHz` pipelines.
2. **Compensate algorithmic delay before intrusive scoring:** Measure and align the exact lookahead/STFT delay (e.g., `20 ms` = `960` samples @ `48 kHz`) via cross-correlation before running ViSQOL v3 or ECAPA-TDNN.
3. **Normalize loudness consistently:** Match reference and test clips (e.g., `-24 LUFS` or peak-safe alignment) when evaluating non-level-invariant metrics.

---

## 3. Quantization & Runtime Regression Gate

Before approving any `FP16` or `INT8` quantized model or switching runtimes (`sonos/tract` vs. `pykeio/ort`):
1. **Preserve `FP32` Precision on STFT/iSTFT & Masks:** Speech enhancement spans `> 80 dB` dynamic range between voiced peaks and quiet consonant tails. Keep STFT/iSTFT, complex ERB masks, and trigonometric phase ops in `FP32` (mixed-precision graph).
2. **Reject Naive `INT8` PTQ:** Never ship `INT8` Post-Training Quantization without Quantization-Aware Training (QAT) or per-channel dynamic calibration.
3. **Regression Threshold:** Compare quantized candidate vs. `FP32` baseline across the 10-condition suite; reject if `DNSMOS SIG` drops `> 0.05` MOS, `ViSQOL v3` drops `> 0.10` MOS-LQO, or `ECAPA-TDNN` drops `> 0.02`.

---

## 4. Subjective Listening Protocols

Objective metrics cannot reliably detect phase "zipper" artifacts, reverb tail unnaturalness, or expressive prosody crushing. Pair automated QA with human listening:

- **ITU-T P.835:** Listeners rate **SIG** (speech quality), **BAK** (background intrusiveness), and **OVRL** (overall quality) on separate 5-point scales to isolate over-suppression from residual noise.
- **ITU-R BS.1534 (MUSHRA):** Multi-Stimulus test with Hidden Reference (`48 kHz` clean) and Low-Pass Anchor (`0–100` scale) for high-resolution A/B comparison of fullband timbre and calibrated EQ. Discard raters scoring the Hidden Reference `< 90` on `> 15%` of trials.
- **ITU-T P.808:** Crowdsourced ACR MOS with embedded gold-standard trapping questions for large-scale validation.

See [metrics-and-protocols.md](references/metrics-and-protocols.md) for detailed scoring formulas, licensing rules, and listening-test setup.

---

## 5. The 5-Arm × 10-Condition Evaluation Matrix

Evaluate every release candidate across **5 standardized processing arms** and **10 acoustic/hardware conditions** drawn from **Meta EARS**, **URGENT 2024/2025**, and **DNS-5**:

### The 5 Processing Arms
1. **Arm 1 — Raw Unprocessed:** Hardware capture baseline.
2. **Arm 2 — Classical DSP Baseline:** WebRTC APM (`NS` + `AGC2`).
3. **Arm 3 — Mode 1 (Ultra-Low-Latency):** `~17–28 ms` real-time neural pipeline (`DF3-LL` / `GTCRN`).
4. **Arm 4 — Mode 2 (Balanced Studio):** `~33–55 ms` neural pipeline (full `DF3` + causal dereverb/EQ).
5. **Arm 5 — Mode 3 (Offline Studio):** Non-causal restoration (`MossFormer2` / `VoiceFixer` / `Resemble Enhance`).

### The 10 Acoustic & Hardware Conditions
1. **Stationary Noise:** HVAC, laptop fan, air conditioner (`+0` to `+15 dB` SNR).
2. **Non-Stationary Noise:** Mechanical keyboard clicks, café chatter, sirens.
3. **Wind & Plosive Buffeting:** Low-frequency transient overload.
4. **Reverberation:** Near-field treated room vs. far-field untreated room ($RT_{60}$ `0.4–1.2 s`).
5. **Digital Clipping / Saturation:** Peak-clipped speech from hot preamp gain.
6. **Expressive & Non-Verbal Speech (Meta EARS):** Whispers, laughter, shouting, fast/slow reading (verifies zero prosody crushing).
7. **Bluetooth HFP (`8 kHz` CVSD / `16 kHz` mSBC):** Narrowband/wideband wireless degradation (tests `AP-BWE`).
8. **Double-Talk / Acoustic Echo Leakage:** Simultaneous local + far-end speech (tests `AEC3` + Stage 2 interaction).
9. **Multi-Speaker Babble:** Competing background talker at `-5` to `+10 dB` SIR.
10. **Low-Cost MEMS vs. Studio Condenser:** Spectral coloration from laptop/webcam mics vs. reference condenser.

---

## 6. MVP Release Gate KPIs (Mode 1 & Mode 2)

Do not approve a v1.0 commercial release unless all targets pass relative to **Arm 1 (Raw Unprocessed)**:

| Metric | Mode 1 Target (Ultra-Low-Latency) | Mode 2 Target (Balanced Studio) |
| :--- | :--- | :--- |
| **End-to-End Algorithmic + Buffer Latency** | **$\le 28\text{ ms}$** (target `17–25 ms`) | **$\le 55\text{ ms}$** (target `33–50 ms`) |
| **CPU Utilization (Single Core, 48 kHz)** | **$\le 5\%$** ($\text{RTF} \le 0.05$) | **$\le 12\%$** ($\text{RTF} \le 0.12$) |
| **DNSMOS P.835 `BAK` Improvement** | **`+0.8` to `+1.2` MOS** (target $\ge 3.8$) | **`+1.0` to `+1.4` MOS** (target $\ge 4.0$) |
| **DNSMOS P.835 `SIG` Preservation** | **$\ge 3.3$ MOS** ($\le 0.15$ drop on clean) | **$\ge 3.5$ MOS** ($\le 0.10$ drop on clean) |
| **ViSQOL v3 (48 kHz Fullband)** | **`+0.4` to `+0.8` MOS-LQO** (clean $\ge 4.2$) | **`+0.6` to `+1.0` MOS-LQO** (clean $\ge 4.2$) |
| **ECAPA-TDNN Speaker Similarity** | **$\ge 0.90$** cosine similarity | **$\ge 0.92$** cosine similarity |
| **Whisper ASR WER Delta** | **$\le +0.5\%$ abs** clean; **$\ge 25\%$ rel** noisy drop | **$\le +0.3\%$ abs** clean; **$\ge 35\%$ rel** noisy drop |

Cross-reference [benchmarking.md](../../RESEARCH/benchmarking.md) for dataset provenance and full benchmark methodology.

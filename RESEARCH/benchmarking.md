# Benchmarking, Quality Metrics & MVP KPI Targets

*Last Updated: 2026-12-18*

This document defines the objective and subjective evaluation methodology for universal microphone AI, highlights licensing and mathematical pitfalls in common speech metrics, and establishes a 5-arm × 10-condition test matrix with realistic MVP KPI targets.

---

## 1. Objective Metrics & Known Pitfalls

### 1.1 Intrusive Metrics (Require Clean Reference)
| Metric | Sample Rate | License / Status | Strengths & Known Pitfalls |
| :--- | :--- | :--- | :--- |
| **PESQ** (ITU-T P.862) | 8 / 16 kHz | **Withdrawn (Jan 2024)** | Legacy narrowband/wideband standard; cannot evaluate 48 kHz fullband presence or sibilance. |
| **POLQA** (ITU-T P.863) | 8–48 kHz | **Commercial (OPTICOM OEM)** | Industry-standard fullband MOS-LQO; requires paid commercial license ([Licenses](../REFERENCES/licenses.md)). |
| **STOI / ESTOI** | Any (typically 10–16 kHz) | Academic / Open | Measures short-time intelligibility correlation ([Papers](../REFERENCES/papers.md)); insensitive to pleasantness or metallic artifacts. |
| **SI-SDR** | Any | Open | Scale-Invariant Signal-to-Distortion Ratio; **pitfall:** heavily penalizes phase-agnostic generative models (e.g., VoiceFixer, AudioSR, diffusion/CFM) even when perceptual quality is high. |
| **ViSQOL v3** | **16 / 48 kHz** | **Apache-2.0** (Commercial-safe) | NSIM-based perceptual MOS-LQO; recommended primary open-source fullband intrusive metric ([GitHub Projects](../REFERENCES/github-projects.md)). |

### 1.2 Non-Intrusive Metrics (Reference-Free, Real-World Recordings)
| Metric | Sample Rate | License / Status | Strengths & Known Pitfalls |
| :--- | :--- | :--- | :--- |
| **DNSMOS P.835** | 16 kHz | **MIT** (Code + ONNX) | Predicts `SIG` (speech distortion), `BAK` (background noise), and `OVRL` (overall) MOS; commercial-safe ([Licenses](../REFERENCES/licenses.md)). |
| **NISQA** | **48 kHz** | Code: MIT / **Weights: CC BY-NC-SA 4.0** | Multi-dimensional MOS (Noisiness, Coloration, Discontinuity, Loudness). **Licensing Trap:** OK for internal R&D evaluation, **prohibited** from shipping weights in commercial products ([Licenses](../REFERENCES/licenses.md)). |
| **UTMOS22 / SCOREQ** | 16 kHz | **MIT / CC-BY-4.0** | SSL-based MOS predictors; verify `SCOREQ` attribution/checkpoint terms before commercial bundling. |

### 1.3 Speaker Identity & Linguistic Integrity
- `[Proven Implementation]` **ECAPA-TDNN Speaker Similarity** (via SpeechBrain, [Papers](../REFERENCES/papers.md)): Measures cosine similarity between clean/noisy reference and enhanced speaker embeddings to detect voice-timbre drift or generative hallucination.
- `[Proven Implementation]` **Whisper / OWSM Word Error Rate (WER):** Evaluates phoneme and consonant preservation (especially unvoiced fricatives `/s/`, `/f/`, `/t/`) to ensure aggressive denoising does not degrade ASR or human comprehension.

---

## 2. Subjective Listening Protocols

`[Verified Science]` Objective metrics cannot fully replace human listening tests for phase artifacts, reverb tail naturalness, and expressive prosody ([ITU-T P-Series](../REFERENCES/official-documentation.md)):
- **ITU-T P.835:** Evaluates **SIG** (speech signal quality), **BAK** (background intrusiveness), and **OVRL** (overall quality) on separate 5-point scales to isolate over-suppression from residual noise.
- **ITU-R BS.1534 (MUSHRA):** Multi-Stimulus test with Hidden Reference and Anchor (0–100 scale) for high-resolution A/B comparison of subtle fullband 48 kHz timbre and studio EQ differences.
- **ITU-T P.808:** Crowdsourced ACR MOS methodology with built-in gold-standard trapping questions for large-scale validation.

---

## 3. 5-Arm × 10-Condition Evaluation Matrix

`[Engineering Recommendation]` Every release candidate should be evaluated across **5 standardized processing arms** and **10 acoustic/hardware conditions** drawn from [Meta EARS](../REFERENCES/datasets.md), [URGENT 2024/2025](../REFERENCES/datasets.md), and [DNS-5](../REFERENCES/datasets.md):

### 3.1 The 5 Evaluation Arms
1. **Arm 1 — Raw Unprocessed:** Hardware capture baseline.
2. **Arm 2 — Classical DSP Baseline:** WebRTC APM (`NS` + `AGC2`).
3. **Arm 3 — Mode 1 (Ultra-Low-Latency):** ~17–28 ms real-time neural pipeline (e.g., DeepFilterNet3 `-ll` / GTCRN).
4. **Arm 4 — Mode 2 (Balanced Studio):** ~33–55 ms neural pipeline (full DeepFilterNet3 + causal dereverb/EQ).
5. **Arm 5 — Mode 3 (Offline Studio):** Non-causal restoration (e.g., MossFormer2 / VoiceFixer / Resemble Enhance).

### 3.2 The 10 Acoustic & Hardware Conditions
1. **Stationary Noise:** HVAC, laptop fan, air conditioner (+0 to +15 dB SNR).
2. **Non-Stationary Noise:** Mechanical keyboard clicks, café chatter, sirens.
3. **Wind & Plosive Buffeting:** Low-frequency transient overload.
4. **Reverberation:** Near-field treated room vs. far-field untreated conference room ($RT_{60}$ 0.4–1.2 s).
5. **Digital Clipping / Saturation:** Peak-clipped speech from hot preamp gain.
6. **Expressive & Non-Verbal Speech ([Meta EARS](../REFERENCES/datasets.md)):** Whispers, laughter, shouting, fast/slow reading (verifies no prosody crushing).
7. **Bluetooth HFP (8 kHz CVSD / 16 kHz mSBC):** Narrowband/wideband wireless headset degradation.
8. **Double-Talk / Acoustic Echo Leakage:** Simultaneous local + far-end speech.
9. **Multi-Speaker Babble:** Competing background talker at -5 to +10 dB SIR.
10. **Low-Cost MEMS vs. Studio Condenser:** Spectral coloration from laptop/webcam mics vs. reference condenser.

---

## 4. Realistic MVP KPI Targets (Mode 1 & Mode 2)

`[Engineering Recommendation]` Target thresholds for v1.0 commercial release (relative to Arm 1 Raw Unprocessed on internal 48 kHz / 16 kHz validation suites):

| Metric | Mode 1 Target (Ultra-Low-Latency) | Mode 2 Target (Balanced Studio) | Notes |
| :--- | :--- | :--- | :--- |
| **End-to-End Algorithmic + Buffer Latency** | **≤ 28 ms** (target 17–25 ms) | **≤ 55 ms** (target 33–50 ms) | Measured callback-to-virtual-mic |
| **CPU Utilization (Single Core, 48 kHz)** | **≤ 5%** (RTF ≤ 0.05) | **≤ 12%** (RTF ≤ 0.12) | Zero audio glitches / XRuns over 1 hr |
| **DNSMOS P.835 `BAK` Improvement** | **+0.8 to +1.2 MOS** (target ≥ 3.8) | **+1.0 to +1.4 MOS** (target ≥ 4.0) | Evaluated at 16 kHz |
| **DNSMOS P.835 `SIG` Preservation** | **≥ 3.3 MOS** (≤ 0.15 drop on clean) | **≥ 3.5 MOS** (≤ 0.10 drop on clean) | Prevents vocal hollowing |
| **ViSQOL v3 (48 kHz Fullband)** | **+0.4 to +0.8 MOS-LQO** over raw | **+0.6 to +1.0 MOS-LQO** over raw | Clean-speech pass-through ≥ 4.2 |
| **ECAPA-TDNN Speaker Similarity** | **≥ 0.90** cosine similarity | **≥ 0.92** cosine similarity | Prevents voice-identity drift |
| **ASR WER Delta (Whisper)** | **≤ +0.5% absolute** on clean; **≥ 25% relative WER reduction** on noisy | **≤ +0.3% absolute** on clean; **≥ 35% relative WER reduction** on noisy | Ensures consonant clarity |

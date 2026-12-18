# R&D Roadmap (v1.1 – v2.0)

*Last Updated: 2026-12-18*

This document outlines the post-MVP research and engineering tracks (`v1.1` through `v2.0`) to close hardware bandwidth gaps, room acoustics, microphone coloration, and multi-talker interference while maintaining strict commercial licensing hygiene.

---

## 1. Track 1 (v1.1): Causal Bandwidth Extension (Causal AP-BWE)
- **Objective:** Restore fullband 48 kHz presence and sibilance from 8 kHz (CVSD) and 16 kHz (mSBC / cheap USB webcam) inputs in real time.
- **Technical Approach:** Adapt **AP-BWE** (`MIT`, ConvNeXt-based parallel amplitude and phase prediction, `arXiv:2401.06387` — [Papers](../REFERENCES/papers.md); [GitHub Projects](../REFERENCES/github-projects.md)) from its offline/chunked baseline (18.1× RT CPU) into a **strictly causal streaming architecture** using causal ConvNeXt blocks with cached ring buffers.
- **Trigger Condition:** Automatically engage only when blind spectral-rolloff detection identifies a hard 4 kHz or 8 kHz Nyquist cliff (e.g., Bluetooth HFP).

## 2. Track 2 (v1.2): Causal BSRNN Dereverberation
- **Objective:** Suppress early and late room reflections in untreated offices/bedrooms without introducing metallic "underwater" gating.
- **Technical Approach:** Combine lightweight online **WPE** (`nara_wpe`, `MIT` — [GitHub Projects](../REFERENCES/github-projects.md)) for linear late-reverb prediction with a **causal Band-Split RNN (BSRNN)** residual dereverberation stage.
- **Licensing Gate:** `[Engineering Recommendation]` Per the [Licensing Register](../REFERENCES/licenses.md), BSRNN implementations vary in license (`espnet` Apache-2.0 vs. `magronp` MIT vs. `sungwon23` CC-BY-4.0). Only **Apache-2.0 / MIT** clean-room implementations trained on commercial-safe corpora ([Meta EARS](../REFERENCES/datasets.md), [DNS-5](../REFERENCES/datasets.md), [URGENT](../REFERENCES/datasets.md)) may enter the product branch.

## 3. Track 3 (v1.5): `dasp-pytorch` Neural Blind EQ & Microphone Matching
- **Objective:** Normalize thin, boxy, or resonant consumer MEMS/headset microphones toward a warm, balanced studio condenser curve without introducing neural vocoder artifacts or phase smearing.
- **Technical Approach:** Use **`dasp-pytorch`** (`Apache-2.0`, [GitHub Projects](../REFERENCES/github-projects.md)) to train a lightweight blind acoustic analyzer that predicts **interpretable DSP parameters** (minimum-phase parametric biquad EQ bands, soft-knee compressor, de-esser, and noise gate) rather than raw audio synthesis (referencing *Low-Latency Minimum-Phase FIR Neural EQ*, `arXiv:2409.18239` — [Papers](../REFERENCES/papers.md)).
- **Licensing Gate:** Explicitly avoid `DeepAFx-ST-dev` (Adobe Research Non-Commercial license — [Licenses](../REFERENCES/licenses.md)).

## 4. Track 4 (v2.0): Target Speaker Extraction (TSE)
- **Objective:** Isolate the primary enrolled user's voice in high-interference environments (open offices, cafés, gaming rooms with background talkers) where standard single-channel denoisers pass through competing speech.
- **Technical Approach:** Condition a causal enhancement backbone (e.g., causal DeepFilterNet / ZipEnhancer) on a lightweight **16-to-256-dim speaker enrollment embedding** (e.g., ECAPA-TDNN computed once during 5-second mic onboarding).
- **Risk Mitigation:** Enforce strict **ECAPA-TDNN speaker similarity (≥ 0.92)** and **Meta EARS expressive prosody** regression checks so enrollment conditioning does not suppress whispers, laughter, or pitch excursions.

## 5. Continuous Evaluation Track: URGENT & EARS CI Harness
- **Objective:** Prevent regressions across the 7 URGENT distortions (noise, reverb, clipping, BWE, codec, packet loss, wind) and expressive speech.
- **Technical Approach:** Automate the 5-arm × 10-condition [Benchmarking Matrix](./benchmarking.md) in CI using commercial-safe metrics (`ViSQOL v3`, `DNSMOS P.835`, `ECAPA-TDNN`, `Whisper WER`), gating model promotions on latency/RTF budgets (`Mode 1 ≤ 28 ms / ≤ 5% CPU`, `Mode 2 ≤ 55 ms / ≤ 12% CPU`).

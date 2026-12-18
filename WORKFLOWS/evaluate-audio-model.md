# Workflow: Evaluate an Audio Model

*Last Updated: 2026-12-18*

Use this runbook to scientifically benchmark a candidate neural model against our existing Mode 1 (`RNNoise v0.2` / `DF3-LL`), Mode 2 (`DeepFilterNet3` + `AP-BWE`), or Mode 3 (`MossFormer2` / `Resemble Enhance`) baselines.

## Prerequisites
- Activate [../SKILLS/audio-orchestration/SKILL.md](../SKILLS/audio-orchestration/SKILL.md) and route to the scientific audio QA / benchmarking specialist guidance.
- Confirm the candidate passed the license gate in [research-new-model.md](research-new-model.md).

## Actionable Checklist

1. **Assemble Diverse Evaluation Corpus**
   - [ ] Select clean + noisy/reverberant pairs covering Categories A–D ([../ARCHITECTURE/enhancement-pipeline.md](../ARCHITECTURE/enhancement-pipeline.md)): laptop MEMS + fan noise, Bluetooth HFP 8/16 kHz, budget ECM + 50/60 Hz hum + clipping, and studio XLR.
   - [ ] Include non-stationary noise (keyboard typing, speech babble, dishes), room reverb ($RT_{60} \in [0.3\text{ s}, 1.2\text{ s}]$), and multi-lingual/gender speech.

2. **Run Validated Full-Reference & Non-Intrusive Metrics**
   - [ ] **Never use withdrawn PESQ** (8/16 kHz) to judge 48 kHz models.
   - [ ] Run **ViSQOL v3** (48 kHz audio mode / 16 kHz speech mode) for intrusive perceptual quality.
   - [ ] Run **ESTOI** for intelligibility under modulated noise.
   - [ ] Run **DNSMOS P.835** (`SIG`, `BAK`, `OVRL`) and **UTMOS22** / **SCOREQ** for non-intrusive perceptual MOS.
   - [ ] *Internal R&D only:* Optionally inspect **NISQA** (`Noisiness`, `Coloration`, `Discontinuity`, `Loudness`), noting its weights are `CC BY-NC-SA 4.0` (never ship).
   - [ ] **Generative/BWE Guard:** Never use `SI-SDR` alone to penalize phase-regenerating models (`AP-BWE`, `Resemble Enhance`); pair with log-spectral distance (LSD) and perceptual MOS.

3. **Measure Real-Time Factor (RTF) & Tail Latency**
   - [ ] Benchmark streaming frame-by-frame execution (10 ms / 20 ms hops) on target reference CPUs (mid-range laptop i5/Ryzen 5, Apple Silicon, low-power ultrabook).
   - [ ] Verify mean $\text{RTF} < 0.15$ and p99 frame processing time $< 0.5 \times \text{hop}$ for Mode 1/2 candidates.

4. **Conduct Blind A/B or MUSHRA Listening Check**
   - [ ] Listen on studio headphones for musical noise, "underwater" pumping, consonant clipping ("t"/"s" loss), and reverb tail chatter.
   - [ ] Verify against ITU-R BS.1534 (MUSHRA) anchors (3.5 kHz / 7 kHz low-pass + hidden reference) when comparing close finalists.

5. **Record Decision & Update Ladder**
   - [ ] Document results with exact dataset, hardware, and metric versions.
   - [ ] Propose promotion or rejection in [../ARCHITECTURE/model-selection.md](../ARCHITECTURE/model-selection.md).

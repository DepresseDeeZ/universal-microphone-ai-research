# Workflow: Benchmark End-to-End Enhancement Quality

*Last Updated: 2026-12-18*

Use this runbook to run reproducible, scientifically valid end-to-end benchmarks across the full 5-stage pipeline (not just an isolated neural model).

## Prerequisites
- Activate [../SKILLS/audio-orchestration/SKILL.md](../SKILLS/audio-orchestration/SKILL.md) to route to scientific audio QA / benchmarking guidance.
- Review [../ARCHITECTURE/enhancement-pipeline.md](../ARCHITECTURE/enhancement-pipeline.md) and [../REFERENCES/glossary.md](../REFERENCES/glossary.md).

## Actionable Checklist

1. **Prepare Standardized 48 kHz Test Matrix**
   - [ ] Include all four hardware categories (A: Laptop MEMS, B: BT HFP 8/16 kHz & VPU, C: Budget USB/ECM + hum/clipping, D: Studio XLR).
   - [ ] Include clean reference tracks, synthetic noise/reverb mixes, and real-world recorded hardware samples.

2. **Execute Pipeline & Log Telemetry**
   - [ ] Run Mode 1 (`RNNoise v0.2` / `DF3-LL`), Mode 2 (`DF3` + conditional `AP-BWE`), and Mode 3 (`MossFormer2` / `Resemble Enhance`) with calibrated `DeviceProfile` settings.
   - [ ] Record end-to-end algorithmic + buffering latency (ms), CPU %, and p50/p99 RTF.
   - [ ] Verify output true-peak compliance $\le -1.0\text{ dBTP}$ (ITU-R BS.1770) and integrated loudness (`-18 LUFS` comms / `-16 LUFS` broadcast).

3. **Compute Validated Objective Metrics**
   - [ ] **ViSQOL v3** (48 kHz audio mode for fullband, 16 kHz speech mode for narrow/wideband).
   - [ ] **ESTOI** for intelligibility retention.
   - [ ] **DNSMOS P.835** (`SIG`, `BAK`, `OVRL`) and **UTMOS22** / **SCOREQ**.
   - [ ] **Excluded Metrics Check:** Confirm **no** withdrawn 8/16 kHz `PESQ` scores are reported for 48 kHz pipelines, and `SI-SDR` is never used alone on generative/BWE outputs.

4. **Check for Regressions Against Baselines**
   - [ ] Compare against raw bypassed input and `WebRTC APM` baseline.
   - [ ] Flag any Category D (Pro Studio) regression where `SIG` or `ViSQOL v3` drops relative to raw studio input.

5. **Archive Benchmark Report**
   - [ ] Store exact commit/config, hardware CPU/OS, dataset split, and metric tables (no extrapolated or unprinted numbers).

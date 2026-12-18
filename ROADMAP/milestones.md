# Release Milestones & Exit Criteria

*Last Updated: 2026-12-18*

This document defines the concrete acceptance gates for **MVP-A**, **MVP-B**, and **v1.1**. No milestone may be declared complete without verified benchmark output and license audit clearance.

## 1. Milestone Comparison

| Dimension | MVP-A (Core & User-Space Virtual Mic) | MVP-B (Windows System-Wide Release) | v1.1 (Studio & Hardware Expansion) |
| :--- | :--- | :--- | :--- |
| **Target Platforms** | Linux (PipeWire), macOS (dev-signed HAL), Windows (CLI/test harness) | Windows 10/11 (signed KMDF `.sys`), macOS (notarized HAL), Linux | All desktop platforms + NPU/GPU offload |
| **Enhancement Modes** | Mode 1 (`RNNoise v0.2` / `DF3-LL`), Mode 2 (`DF3` + conditional `AP-BWE`), Mode 3 CLI | Mode 1 & Mode 2 live + Mode 3 CLI | Mode 3 GUI + batch post-production |
| **Calibration** | 7-second guided wizard + passive fallback | Full OS metadata fingerprinting + 7s wizard + passive fallback | Multi-mic profile switching + room drift adaptation |
| **Driver / Signing** | User-space only (PipeWire + local macOS HAL) | **EV-signed + WHQL/Attestation Windows KMDF `ACX`/`WaveRT`** | Automated driver update & rollback channel |
| **App Integration** | Manual app selection | **Double-Processing Avoidance Wizard** (Discord/Zoom/Teams/Meet/OBS) | Browser extension / WebRTC constraint helper |

## 2. Exit Criteria per Milestone

### MVP-A Exit Criteria
`[Engineering Recommendation]`
1. **Wait-Free Compliance:** Zero allocations, locks, or syscalls verified on audio callback threads; zero underruns over a 60-minute continuous call stress test.
2. **Latency & RTF:**
   - Mode 1 end-to-end latency $\le 28\text{ ms}$; Mode 2 $\le 55\text{ ms}$.
   - Mean $\text{RTF} < 0.15$ on mid-range laptop CPU (e.g., Intel Core i5 / Apple M-series / Ryzen 5).
   - RTF watchdog fallback ladder transitions with 20 ms crossfade and zero clicks under 90% CPU load.
3. **Quality & Safety:**
   - Category A/B/C inputs show statistically significant gains in `DNSMOS P.835` (`BAK` and `OVRL`) and `ViSQOL v3` over raw and `WebRTC APM` baselines.
   - Category D (Pro Studio) inputs show zero perceptual degradation (`ViSQOL v3` and `SIG` within tolerance).
   - Output strictly $\le -1.0\text{ dBTP}$ across all test vectors.
4. **License Gate:** 100% `GREEN` SPDX compliance verified via [../REFERENCES/licenses.md](../REFERENCES/licenses.md).

### MVP-B Exit Criteria
`[Engineering Recommendation]`
1. **Windows Kernel Stability:** Thin KMDF `ACX`/`WaveRT` `.sys` driver passes HLK / Driver Verifier stress tests with zero BSODs across sleep/wake, USB hot-plug, and sample-rate changes.
2. **Signing & Distribution:** Valid EV Code Signature + Microsoft Attestation / WHQL submission accepted; clean install/uninstall without reboot traps.
3. **macOS Notarization:** Clean-room `AudioServerPlugIn` `.driver` notarized and validated inside `coreaudiod` sandbox.
4. **Double-Processing Wizard:** Accurately detects active Discord/Zoom/Teams/Chrome/OBS sessions and guides users to disable redundant DSP.

### v1.1 Exit Criteria
`[Engineering Recommendation]`
1. **Offline Mode 3:** Batch restoration pipeline (`MossFormer2_SE_48K` / `Resemble Enhance` / `A-SPADE`) integrated with `pykeio/ort` GPU EPs.
2. **NPU / GPU Offload:** Live Mode 2 NPU/GPU offload enabled *only* on hardware where end-to-end EP dispatch + compute beats CPU SIMD p99 latency.
3. **LE Audio Support:** Verified `LC3-SWB` (32 kHz) Bluetooth LE Audio device fingerprinting and conditional `AP-BWE` threshold tuning.

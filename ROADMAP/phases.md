# Engineering Roadmap: Phases 0–5

*Last Updated: 2026-12-18*

This roadmap sequences the R&D and implementation of the Universal AI Microphone Enhancement Engine into six progressive phases, separating core audio/ML validation from kernel-mode driver certification per [ADR-005](../ARCHITECTURE/decisions.md#adr-005-phased-delivery--mvp-a-core-first-then-mvp-b-windows-system-wide-driver).

```mermaid
flowchart LR
    P0["Phase 0: Research, Licensing & ADRs"] --> P1["Phase 1: Wait-Free Rust Core & 5-Stage Pipeline"]
    P1 --> P2["Phase 2: Fingerprinting & 7s Auto-Calibration"]
    P2 --> P3["Phase 3: MVP-A (Linux/macOS Virtual Mic + Win Harness)"]
    P3 --> P4["Phase 4: MVP-B (Signed Windows KMDF Driver + Wizard)"]
    P4 --> P5["Phase 5: v1.1+ (Mode 3 Studio, NPU EPs, LE Audio)"]
```

## Phase 0: Research, Licensing & Architecture Foundation (Complete)
- **Objective:** Establish verified scientific baselines, strict SPDX license hygiene, 5-stage pipeline spec, and formal ADRs.
- **Key Outputs:**
  - `REFERENCES/` registries ([licenses.md](../REFERENCES/licenses.md), [github-projects.md](../REFERENCES/github-projects.md), [glossary.md](../REFERENCES/glossary.md)).
  - `ARCHITECTURE/` specifications & `ADR-001` through `ADR-006`.
  - Automated repository validation and AI engineering skills (`SKILLS/`).

## Phase 1: Wait-Free Rust Core & 5-Stage Pipeline
- **Objective:** Build the zero-allocation Rust DSP + neural inference engine and verify Mode 1 (`RNNoise v0.2` / `DF3-LL`) and Mode 2 (`DeepFilterNet3` + conditional `AP-BWE`) in an offline/streaming harness.
- **Key Deliverables:**
  - Lock-free SPSC ring buffers + atomic parameter snapshots.
  - Deterministic Stage 1, 3, 4, 5 DSP primitives (HPF, hum notch, ±6 dB min-phase EQ, dynamic EQ, 4x warmth, split-band de-esser, phase rotator, soft-knee comp, VAD leveler, 1.5:1 expander, 4x true-peak limiter at `-1.0 dBTP`).
  - `sonos/tract` streaming integration + RTF watchdog fallback ladder.
  - Mode 3 offline CLI (`MossFormer2_SE_48K` / `Resemble Enhance` / `A-SPADE`).

## Phase 2: Device Fingerprinting & 7-Second Auto-Calibration
- **Objective:** Implement OS metadata fingerprinting (`IMMDevice`, CoreAudio `AudioObject`, PipeWire) and the 7-second guided + passive calibration engine.
- **Key Deliverables:**
  - Blind estimators: `IMCRA`, `WADA-SNR`, blind $RT_{60}$/`SRMR`, `ILTASS` deviation, rail-plateau clipping, 50/60 Hz hum, spectral edge detector.
  - Category A/B/C/D `DeviceProfile` synthesis with strict ±6 dB EQ clamping.

## Phase 3: MVP-A — Portable Core & User-Space Virtual Routing
- **Objective:** Ship a testable real-time virtual microphone on user-space platforms before incurring Windows kernel signing overhead.
- **Key Deliverables:**
  - **Linux:** Native PipeWire `Audio/Source` virtual node + `RTKit` priority.
  - **macOS:** Clean-room HAL `AudioServerPlugIn` `.driver` + `AudioWorkgroups` (development-signed).
  - **Windows:** `WASAPI IAudioClient3` capture + loopback `AEC3` + local WAV/loopback test harness.
  - End-to-end latency & perceptual QA (`ViSQOL v3`, `ESTOI`, `DNSMOS P.835`, MUSHRA).

## Phase 4: MVP-B — Windows System-Wide Signed Virtual Mic
- **Objective:** Deliver production-ready Windows 10/11 system-wide virtual microphone routing and double-processing protection.
- **Key Deliverables:**
  - Thin Windows KMDF `ACX`/`WaveRT` `.sys` virtual capture driver (MS-PL `Windows-driver-samples` base).
  - EV Code Signing + Microsoft Attestation / WHQL certification pipeline.
  - **Double-Processing Avoidance Wizard** for Discord, Zoom, Teams, Meet, OBS, and games.
  - Notarized macOS `AudioServerPlugIn` installer.

## Phase 5: v1.1+ — Offline Studio UI, NPU Offload & LE Audio
- **Objective:** Expand hardware acceleration and post-production workflows without compromising Mode 1/2 CPU reliability.
- **Key Deliverables:**
  - GUI / CLI batch Mode 3 Offline Studio restoration (`MossFormer2` / `Resemble Enhance` / `A-SPADE`).
  - `pykeio/ort` NPU/GPU Execution Provider offload (`DirectML`, `CoreML`, `QNN`) where EP dispatch overhead is amortized.
  - Bluetooth LE Audio (`LC3-SWB` / `TMAP`) profile tuning.

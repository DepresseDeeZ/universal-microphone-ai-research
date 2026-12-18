# Architecture Decision Records (ADRs)

*Last Updated: 2026-12-18*

This document records the six foundational architectural decisions governing the Universal AI Microphone Enhancement Engine.

---

## ADR-001: Hybrid DSP + Neural Architecture vs. Pure End-to-End Neural
- **Status:** Accepted
- **Context:** Pure end-to-end neural networks can denoise and dereverb speech, but using neural networks for DC removal, sub-sonic filtering, calibrated EQ, de-essing, or true-peak limiting is computationally wasteful, introduces unnecessary latency, and risks unpredictable out-of-distribution behavior.
- **Decision:** Adopt a **Hybrid DSP + Neural Architecture** ([enhancement-pipeline.md](enhancement-pipeline.md)) where deterministic DSP handles Stage 1 (Hygiene), Stage 3 (Calibrated Min-Phase EQ & Dynamic EQ), Stage 4 (De-esser, Phase Rotator, Soft-Knee Comp, VAD Leveler), and Stage 5 (Expander & True-Peak Limiter), while neural networks handle Stage 2 (Joint Denoise/Dereverb + conditional BWE).
- **Consequences:** Lower CPU usage, guaranteed `-1.0 dBTP` output compliance, deterministic ±6 dB tonal clamping, and trivial fallback if the neural worker throttles.

---

## ADR-002: Rust Core + `tract`/`ort` vs. C++/JUCE
- **Status:** Accepted
- **Context:** The daemon must run wait-free real-time audio threads, lock-free SPSC ring buffers, cross-platform OS HAL bindings (`WASAPI`/`CoreAudio`/`PipeWire`), and neural inference without memory-safety bugs in privileged audio paths.
- **Decision:** Build the core daemon and DSP engine in **Rust**, using `sonos/tract` for zero-dependency CPU streaming inference and `pykeio/ort` for optional GPU/NPU/offline Execution Providers.
- **Alternatives Considered:** C++20 with JUCE. Rejected for the core daemon because JUCE's GPLv3/commercial licensing adds cost/complexity and C++ lacks compile-time thread/memory-safety guarantees across lock-free ring buffers.
- **Consequences:** Memory-safe wait-free audio plumbing, single-binary distribution with `tract`, and MIT/Apache-2.0 licensing hygiene.

---

## ADR-003: Windows Thin KMDF `ACX`/`WaveRT` Virtual Mic Driver vs. APO-Only
- **Status:** Accepted
- **Context:** On Windows, Audio Processing Objects (APOs) attach to specific physical capture endpoints inside `audiodg.exe`. However, APOs are tied to vendor `.inf` files, can be bypassed or reset by Windows Updates and OEM driver reinstalls, cannot easily expose a unified "Universal AI Microphone" selectable across Discord/Zoom/OBS regardless of which physical mic is hot-swapped, and run inside a restricted COM host process.
- **Decision:** Implement a **thin Kernel-Mode KMDF `ACX`/`WaveRT` `.sys` virtual microphone driver** (based on MS-PL Microsoft `Windows-driver-samples`) that exposes a single persistent virtual capture device and shuttles raw PCM frames to/from the user-space Rust daemon.
- **Alternatives Considered:** APO-only injection (like Equalizer APO). Rejected as primary mechanism due to fragile `.inf` binding, OEM driver conflicts, and inability to seamlessly hot-swap physical mics behind one virtual endpoint.
- **Consequences:** Requires EV Code Signing and Microsoft Attestation/WHQL signing for Windows 10/11 distribution (deferred to MVP-B per ADR-005).

---

## ADR-004: Masking + DDSP for Live Streaming vs. Generative/Diffusion Vocoders
- **Status:** Accepted
- **Context:** Generative diffusion and flow-matching models (`AudioSR`, `SGMSE+`, `Resemble Enhance`) achieve impressive restoration on severely degraded audio, but require 30–100+ NFEs, non-causal windows, and high GPU compute, while risking phonetic hallucinations on consonants.
- **Decision:** Restrict **Live Streaming (Modes 1 & 2)** to causal **spectral masking / deep filtering + DDSP** (`DeepFilterNet3`, `DF3-LL`, `RNNoise v0.2`, conditional causal `AP-BWE`), and reserve **generative/diffusion restoration** strictly for **Offline Studio Mode (Mode 3)**.
- **Consequences:** Predictable < 55 ms live latency on CPU, zero phonetic hallucination in live calls, and clear separation of real-time vs. batch post-production workloads.

---

## ADR-005: Phased Delivery — MVP-A (Core First) Then MVP-B (Windows System-Wide Driver)
- **Status:** Accepted
- **Context:** Kernel-mode driver development, EV code signing, and WHQL certification carry significant schedule and operational overhead. Coupling core DSP/ML R&D to kernel driver debugging slows iteration.
- **Decision:** Execute in two major MVP milestones:
  - **MVP-A:** Cross-platform Rust DSP + ML core, 7-second calibration engine, offline Mode 3 CLI, and user-space virtual routing on Linux (`PipeWire`) / macOS (`AudioServerPlugIn` dev-signed) / local file & loopback harness on Windows.
  - **MVP-B:** Production-signed Windows KMDF `ACX`/`WaveRT` virtual microphone driver, Double-Processing Avoidance Wizard, and full installer.
- **Consequences:** De-risks acoustic quality, RTF performance, and calibration accuracy before incurring kernel driver signing and WHQL cycles.

---

## ADR-006: Strict Permissive SPDX License Policy
- **Status:** Accepted
- **Context:** Many popular audio projects and pretrained weights carry copyleft (`GPLv2`, `GPLv3`, `AGPL-3.0`) or Non-Commercial (`CC-BY-NC 4.0`, `Adobe Research NC`) terms—sometimes with permissive code licenses hiding NC weights (e.g., `Demucs-Denoiser`, `NISQA`).
- **Decision:** Enforce a **strict permissive SPDX policy** (`MIT`, `Apache-2.0`, `BSD-3-Clause`, `MS-PL` only) for **both source code and pretrained weights** in any shippable binary, tracked in [../REFERENCES/licenses.md](../REFERENCES/licenses.md). `RED` assets are strictly prohibited from commercial builds; clean-room implementations are required where OSS references are GPL (e.g., macOS `AudioServerPlugIn`).
- **Consequences:** Zero copyleft contamination or commercial licensing blockers at release time.

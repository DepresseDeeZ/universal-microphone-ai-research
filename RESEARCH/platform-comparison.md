# Platform Feasibility Matrix, Wireless Codecs & Rollout Strategy

*Last Updated: 2026-12-18*

This document compares cross-platform feasibility for system-wide virtual microphone deployment, evaluates Bluetooth HFP vs. LE Audio OS support, and analyzes the Option 1 vs. Option 2 starting platform trade-off.

---

## 1. Cross-Platform Feasibility Matrix

| Platform | System-Wide Virtual Mic | Low-Latency Audio API | Driver / Signing Barrier | Recommended Architecture | Commercial Feasibility |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Windows (10/11)** | **Yes** | `IAudioClient3` (128 samples / ~2.67 ms @ 48 kHz) + MMCSS `Pro Audio` | **High:** KMDF virtual driver (`SysVAD`/ACX) + EV Cert (~$280–$600+/yr) + Attestation / HLK | User-space Rust/C++ ML engine + shared-memory IPC to KMDF virtual mic driver | **High** (Primary desktop market) |
| **macOS** | **Yes** | Core Audio HAL + `os_workgroup_t` + `THREAD_TIME_CONSTRAINT_POLICY` | **Medium:** Apple Developer ID + Notarization; `root:wheel` install to `/Library/Audio/Plug-Ins/HAL/` (no Mac App Store) | Clean-room `AudioServerPlugIn` (no GPLv3 BlackHole) + XPC/Mach shared-memory ML daemon | **High** (Primary creator/desktop market) |
| **Linux** | **Yes** | PipeWire `quantum` 128–256 (2.67–5.33 ms) + `libpipewire-module-rt` / RTKit | **None:** Pure user-space | `libpipewire-module-filter-chain` (`Audio/Source`) or PipeWire SPA plugin | **High** (Fastest R&D & pro-Linux) |
| **Web (Browsers)** | **In-Tab / In-App Only** | `AudioWorklet` (128 samples / 2.67 ms) + WASM SIMD / WebGPU | **None** | `AudioWorklet` + `onnxruntime-web`; `MediaStreamTrackProcessor` (Chromium only, no Firefox) | **Medium** (Web-conferencing SDK / demo) |
| **Android** | **Blocked** (non-rooted) | AAudio / Oboe | **Blocked:** `MODIFY_AUDIO_ROUTING` / `CAPTURE_AUDIO_OUTPUT` are `signature\|privileged` | In-app SDK only (Oboe + LiteRT/ORT) | **Low** for system-wide; **High** for in-app SDK |
| **iOS** | **Blocked** | `AVAudioEngine` / `AVAudioSession` / AUv3 | **Blocked:** App Sandbox forbids 3P HAL plugins | In-app SDK / AUv3 plugin only | **Low** for system-wide; **High** for in-app SDK |

`[Proven Implementation]` Summary derived from OS audio documentation ([Official Documentation Index](../REFERENCES/official-documentation.md)).

---

## 2. Bluetooth HFP vs. LE Audio OS Support & Bandwidth

Wireless headsets represent a critical edge case for real-time microphone AI because classic Bluetooth Hands-Free Profile (**HFP**) severely bottlenecks audio bandwidth before any neural model receives the signal ([Bluetooth SIG Specifications](../REFERENCES/official-documentation.md)).

| Protocol / Codec | Sample Rate | Channel Config | OS Support Status | Engineering Impact |
| :--- | :--- | :--- | :--- | :--- |
| **Classic HFP — CVSD** | **8 kHz** (Narrowband) | Mono mic + mono playback | Universal (Windows, macOS, Linux, Android, iOS) | Hard 4 kHz Nyquist ceiling; severe aliasing/quantization noise; requires Bandwidth Extension (BWE) |
| **Classic HFP — mSBC** | **16 kHz** (Wideband) | Mono mic + mono playback | Universal (Windows, macOS, Linux, Android, iOS) | Hard 8 kHz Nyquist ceiling; sibilants (`/s/`, `/f/`) truncated; BWE required to restore 48 kHz presence |
| **HFP 1.9 — LC3-SWB** | **32 kHz** (Super-Wideband) | Mono mic + mono playback | Emerging (newer BT 5.3+ stacks/headsets) | 16 kHz Nyquist; major intelligibility jump over mSBC, still mono-only |
| **LE Audio (LC3 / TMAP)** | Up to **48 kHz** | **Stereo playback + concurrent mic** | **Windows 11 22H2+:** Yes<br>**Android 13+:** Yes<br>**Linux (BlueZ 5 / PipeWire):** Yes / evolving<br>**macOS / iOS:** **No** native standard LE Audio | Eliminates the HFP bandwidth cliff on supported OS/hardware; macOS/iOS users remain capped at HFP/proprietary Apple AAC/SCO extensions |

`[Proven Implementation]` Because **macOS and iOS lack native standard LE Audio support**, desktop/mobile pipelines cannot assume 48 kHz wireless input across all users and must gracefully adapt to 8/16 kHz HFP streams.

---

## 3. Starting Platform Trade-Off: Option 1 vs. Option 2

`[Engineering Recommendation]` Teams building a universal microphone AI product face a strategic sequencing decision between immediate commercial distribution and rapid R&D iteration:

### Option 1: Desktop-First (Windows KMDF + macOS `AudioServerPlugIn`)
- **Pros:** Directly addresses >90% of commercial desktop conferencing, podcasting, and streaming users; validates system-wide virtual mic UX (Zoom, Teams, Discord, OBS) from Day 1.
- **Cons:** High upfront systems engineering and compliance overhead before DSP/ML iteration—requires FIPS 140-2 EV certificate procurement, Windows KMDF `SysVAD`/ACX driver development + Attestation/HLK signing, and macOS clean-room `AudioServerPlugIn` + Notarization.

### Option 2: Linux / Web / SDK-First Prototype → Desktop Expansion
- **Pros:** Zero driver-signing friction. PipeWire `libpipewire-module-filter-chain` (`Audio/Source`) and Web `AudioWorklet` + `onnxruntime-web` allow immediate end-to-end testing of a shared Rust/C++ DSP + ML core (e.g., `sonos/tract` or `pykeio/ort`) in real calls within days.
- **Cons:** Delays validation of Windows `audiodg.exe`/KMDF IPC edge cases, Windows 11 24H2 audio stack quirks, and macOS `coreaudiod` `os_workgroup_t` scheduling until Phase 2.

### Recommendation
`[Engineering Recommendation]` **Build a platform-agnostic Rust/C++ audio engine (`libDF` / `tract` / `ort` + SPSC ring buffer) first**, validate it immediately on **Linux PipeWire** (and/or Web `AudioWorklet` for stakeholder demos), and **parallelize Windows KMDF + macOS `AudioServerPlugIn` driver shells** once the core DSP/ML latency budget is proven.

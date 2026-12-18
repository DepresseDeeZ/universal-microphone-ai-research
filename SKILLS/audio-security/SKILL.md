---
name: audio-security
description: "Use when auditing microphone privacy, OS audio permissions, neural model serialization safety (SafeTensors/ONNX/NNEF vs pickle), SHA-256 weight verification, Windows EV FIPS 140-2 driver signing, macOS notarization, or SPDX open-source and pretrained weight licensing compliance."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Audio Security & License Compliance

Microphone audio is among the most sensitive personal data a user generates. This skill enforces **local-first audio privacy**, **safe model & driver supply chains**, and **strict permissive SPDX licensing (`ADR-006`)** across both source code and pretrained model weights.

## Non-Negotiable Security & Privacy Invariants

1. **Zero Raw Audio Upload by Default:** All real-time denoising, dereverberation, calibration, and broadcast DSP execute strictly locally on the user's device. Raw or enhanced voice audio must never be uploaded, logged to disk unprompted, or transmitted in telemetry.
2. **Privacy-Safe Calibration & Telemetry:** Automatic calibration stores only anonymized acoustic parameters (1/3-octave EQ gains, estimated $RT_{60}$, WADA-SNR, hardware `VID/PID`). Opt-in telemetry may record RTF, xruns, and latency—never voice recordings, reconstructible spectral frames, or transcripts.
3. **Never Load `pickle` / `.pkl` / `.pt` in Production:** Untrusted PyTorch `pickle` checkpoints execute arbitrary code on deserialization (via `REDUCE` opcodes). Production binaries must load **SafeTensors**, **ONNX**, or **`.nnef`** formats only, verified against **pinned SHA-256 checksums** before session initialization.
4. **Minimal Kernel Attack Surface:** Windows kernel-mode drivers (`KMDF ACX/WaveRT`) must contain **zero DSP and zero ML**. Only raw PCM ring-buffer shuttling runs in kernel space; all parsing and inference stay in the unprivileged user-space Rust daemon.
5. **Dual-Layer SPDX Audit (`ADR-006`):** Audit **both source code AND pretrained model weights** independently against [licenses.md](../../REFERENCES/licenses.md). Permissive helper scripts frequently mask Non-Commercial (`CC-BY-NC`) weights.

## 1. Local-First Audio Privacy & Telemetry Boundaries

| Data Category | Storage / Transmission Policy | Examples |
| :--- | :--- | :--- |
| **Raw / Enhanced Voice PCM** | **Strictly RAM-only** during live streaming; never written to disk, crash dumps, or network sockets | Capture ring buffer, Stage 1–5 intermediate frames, virtual mic output |
| **Offline Mode 3 Files** | Explicit user-selected local input/output paths only; zero cloud upload | Podcast WAV/FLAC restoration CLI/UI |
| **Calibration Profiles** | Local JSON/TOML in app data; anonymized acoustic metadata only | 1/3-octave EQ gains, $RT_{60}$, WADA-SNR, `VID/PID`, category (`A`/`B`/`C`/`D`) |
| **Diagnostic Telemetry (Opt-In)** | Anonymized performance counters only; zero PII or reconstructible audio | `rtf_p50`, `rtf_p95`, `xrun_count`, `latency_ms`, `watchdog_tier`, `mode_id` |

## 2. OS Microphone Permissions & Sandboxing

| Platform | Required Permission / Entitlement | Security Hygiene |
| :--- | :--- | :--- |
| **macOS** | `NSMicrophoneUsageDescription` in `Info.plist` + Hardened Runtime `com.apple.security.device.audio-input` | Request mic access only when starting capture; `AudioServerPlugIn` runs inside `coreaudiod` sandbox—never spawn shells, load unsigned dylibs, or read user home files from the HAL plugin. |
| **Windows 10/11** | Windows Microphone Privacy (`ms-settings:privacy-microphone`) + App capability | Handle `E_ACCESSDENIED` gracefully on `IAudioClient3::Initialize`; surface a clear UI prompt without polling in a tight loop. |
| **Linux** | PipeWire / XDG Desktop Portal (`org.freedesktop.portal.ScreenCast` / audio permissions in Flatpak/Snap) | Run daemon as unprivileged user service (`systemd --user`); never require `root` or `CAP_SYS_ADMIN` (use `RTKit` D-Bus for `SCHED_FIFO`). |

## 3. Model Integrity & Safe Serialization

### Allowed vs. Prohibited Formats
- **Allowed Runtime Formats:**
  - **ONNX (`.onnx`)** for `pykeio/ort` and `sonos/tract`.
  - **NNEF (`.nnef`)** for `sonos/tract`.
  - **SafeTensors (`.safetensors`)** for weight distribution and offline conversion pipelines.
- **Prohibited in Production:** `.pkl`, `.pt`, `.pth`, `.ckpt`, `torch.load(..., weights_only=False)`, or models requiring custom Python/C++ `eval` ops.

### Pinned SHA-256 Verification Gate
1. Ship a signed manifest mapping `(model_id, version)` → `sha256_hex` and exact byte size.
2. Stream-hash the model file on disk in Rust before passing bytes or file paths to `sonos/tract` or `pykeio/ort`.
3. On any checksum mismatch or missing file, **abort model load**, log a security warning event (no path PII), and fall back cleanly to built-in `RNNoise v0.2` or deterministic DSP.
4. Never auto-download unverified weights over plain HTTP or from unpinned mutable URLs (`main` branch pointers).

## 4. Driver Signing & Supply-Chain Hygiene

### Windows (`ADR-005` MVP-B)
- Sign the minimal `KMDF ACX/WaveRT` `.sys` binary and installer `.cat` using an **EV Code Signing certificate stored on a FIPS 140-2 hardware token** (or HSM), followed by **Microsoft Partner Center Attestation / WHQL** signing for Windows 10/11 Secure Boot compatibility.
- Base the driver strictly on Microsoft `Windows-driver-samples` (`SysVAD` / `ACX`, `MS-PL`).
- Enable `/guard:cf` (Control Flow Guard), `/GS` (buffer security check), and Driver Verifier in CI.

### macOS
- Implement the `AudioServerPlugIn` `.driver` bundle **clean-room** from Apple's official sample (zero `GPLv3` BlackHole code).
- Sign with **Apple Developer ID** (`Developer ID Application` + `Developer ID Installer`) and **notarize** via `notarytool` before distribution.

### Dependency & Build Hygiene
- Run `cargo audit` (RustSec advisory DB) and `cargo deny check licenses advisories` in CI on every PR.
- Pin exact crate versions (`Cargo.lock`) and C/C++ submodule commit SHAs; never pull unpinned `git` branches into release builds.
- Never commit secrets, signing passwords, API tokens, or local machine paths (`C:\Users\...` or `/Users/...`) into repository files.

## 5. Strict SPDX License Allowlist & Denylist (`ADR-006`)

Only **`GREEN`** assets (`MIT`, `Apache-2.0`, `BSD-3-Clause`, `MS-PL`) are permitted in commercial shippable binaries.

| Classification | Policy | Key Assets & Notes (from [licenses.md](../../REFERENCES/licenses.md)) |
| :--- | :--- | :--- |
| **GREEN (Allow)** | Permitted for commercial bundling (verify **both** code & weights) | `DeepFilterNet 1/2/3` (`MIT`/`Apache-2.0`), `RNNoise v0.2` (`BSD-3-Clause`, retrained on public data), `WebRTC APM` (`BSD-3-Clause` + Google PATENTS), `AP-BWE` (`MIT`), `GTCRN` & `LiSenNet` (`MIT`), `VoiceFixer` / `Resemble Enhance` (`MIT`), `ClearerVoice` / `MossFormer2` (`Apache-2.0`), `sonos/tract` & `pykeio/ort` (`MIT`/`Apache-2.0`), `dasp-pytorch` (`Apache-2.0`), `nara_wpe` & `spade-declipping` (`MIT`), `Windows-driver-samples` (`MS-PL`), `ViSQOL v3` / `DNSMOS` / `UTMOS22` |
| **YELLOW (Gate)** | Requires explicit legal/provenance verification before bundling | `ZipEnhancer` (verify causal ModelScope card), `BSRNN` (license varies by repo: `espnet` Apache-2.0 vs `sungwon23` CC-BY-4.0 vs `magronp` MIT), `SCOREQ` (`CC-BY-4.0` attribution), `AudioSR`/`SGMSE+`/`StoRM` (`MIT`, offline-only), `Steinberg ASIO SDK` (proprietary/GPLv3—avoid) |
| **RED (Block)** | **Strictly prohibited** in commercial builds | **NC Weight Traps:** `Demucs-Denoiser` (`CC-BY-NC 4.0` weights behind MIT scripts), `NISQA` pretrained weights (`CC BY-NC-SA 4.0` behind MIT code), `DeepAFx-ST` (`Adobe Research NC`).<br>**Copyleft Traps:** `BlackHole` (`GPLv3`), `EasyEffects` (`GPLv3`), `NoiseTorch` (`GPLv3`), `Werman RNNoise` (`GPLv3`), `Equalizer APO` (`GPLv2`), `FxSound` (`AGPL-3.0`).<br>**Closed/Patent:** `PercepNet`, `Miipher`, `FINALLY` (unreleased Samsung weights), `POLQA` (paid OPTICOM OEM). |

## 6. Pre-Approval Security Verification Protocol

1. Confirm zero raw/enhanced audio egress or unprompted disk writes.
2. Confirm all model weights are `.onnx`, `.nnef`, or `.safetensors` with pinned SHA-256 verification.
3. Confirm both code and weights of every dependency are `GREEN` in [licenses.md](../../REFERENCES/licenses.md).
4. Confirm driver changes keep DSP/ML in user space and follow platform signing/notarization rules.

## References & Related Docs

- Detailed pre-release audit checklist: [security-and-license-checklist.md](references/security-and-license-checklist.md)
- Repository security policy: [SECURITY.md](../../SECURITY.md)
- Canonical SPDX register: [licenses.md](../../REFERENCES/licenses.md)
- Architecture Decision Records: [decisions.md](../../ARCHITECTURE/decisions.md)
- Architecture review workflow: [review-architecture.md](../../WORKFLOWS/review-architecture.md)

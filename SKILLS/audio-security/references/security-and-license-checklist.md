# Security, Privacy & License Audit Checklist

*Last Updated: 2026-12-18*

Use this operational checklist when onboarding a new crate, model checkpoint, virtual driver component, or telemetry event in the Universal AI Microphone Enhancement Engine.

## 1. Audio Privacy & Telemetry Gate

- [ ] **No Network Egress on Audio Path:** Confirm the Rust audio daemon and ML worker make zero outbound HTTP/WebSocket/DNS calls during capture, calibration, or enhancement.
- [ ] **Disk Isolation:** Confirm raw or enhanced PCM buffers are never written to temp files, crash dumps, or log files unless the user explicitly invokes an offline file-processing or local recording command.
- [ ] **Telemetry Allowlist:** Verify every telemetry field is strictly from the approved non-identifying set (`rtf_p50`, `rtf_p95`, `xrun_count`, `latency_ms`, `mode_id`, `watchdog_tier`, `vid_pid`, anonymized 1/3-octave EQ / $RT_{60}$ / WADA-SNR). Reject any payload containing audio samples, STFT frames, speaker embeddings, or usernames/file paths.

## 2. Model Supply-Chain & Deserialization Gate

- [ ] **Safe Format Only:** Confirm model artifact is `.onnx`, `.nnef`, or `.safetensors` (for offline conversion). Reject `.pkl`, `.pt`, `.pth`, `.ckpt`.
- [ ] **SHA-256 Pinning:** Verify the model's SHA-256 digest is pinned in the build/manifest and validated at load time before inference session creation.
- [ ] **No Remote Auto-Fetch on Boot:** Confirm missing or corrupted model files trigger a safe fallback (`RNNoise v0.2` or deterministic DSP) or an explicit user-initiated download over HTTPS with SHA-256 verification—never silent unverified downloads.

## 3. Driver & OS Permission Gate

- [ ] **Windows KMDF `ACX/WaveRT`:**
  - [ ] Confirm zero DSP, zero floating-point neural math, and zero dynamic allocations in kernel-mode `.sys` code.
  - [ ] Confirm driver is derived from `MS-PL` Microsoft `Windows-driver-samples` (`SysVAD` / `ACX`).
  - [ ] Confirm EV FIPS 140-2 hardware token signing + Microsoft Partner Center Attestation/WHQL workflow for release builds.
- [ ] **macOS `AudioServerPlugIn`:**
  - [ ] Confirm clean-room implementation from Apple's sample (zero `GPLv3` BlackHole code).
  - [ ] Confirm `NSMicrophoneUsageDescription` in `Info.plist`, Hardened Runtime, Apple Developer ID signing, and notarization.
- [ ] **Linux `PipeWire`:**
  - [ ] Confirm unprivileged user-space execution (`RTKit` D-Bus for RT scheduling, no `setuid` root, zero `GPLv3` EasyEffects/NoiseTorch code).

## 4. Dual-Layer SPDX License Gate (`ADR-006`)

Run this 4-step check for **every** new dependency or model:

1. **Code License Check:** Inspect `LICENSE` / `Cargo.toml` / `package.json`. Must be `MIT`, `Apache-2.0`, `BSD-3-Clause`, or `MS-PL`.
2. **Weights License Check:** Inspect the HuggingFace/ModelScope model card, GitHub `README.md`, and paper license terms **separately** from the code repo. Confirm commercial use is explicitly allowed (no `CC-BY-NC`, `CC BY-NC-SA`, or `Adobe Research NC`).
3. **Transitive Dependency Check:** Verify `cargo deny check licenses` passes with zero `GPL`, `LGPL` (static), `AGPL`, or `BUSL` surprises.
4. **Update Register:** Record any newly vetted asset in [licenses.md](../../../REFERENCES/licenses.md) before merging.

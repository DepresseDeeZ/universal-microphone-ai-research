# Security & Audio Privacy Policy

## Privacy-First Architecture Stance

This repository defines the research, architecture, and AI engineering skills for a **local-first Universal Microphone Enhancement Engine**. Microphone audio is among the most sensitive personal data a user generates.

### Non-Negotiable Invariants
1. **Zero Raw Audio Upload by Default:** All real-time denoising, dereverberation, calibration, and broadcast DSP execute strictly locally on the user's device. Raw or enhanced user voice audio must never be uploaded, logged to disk unprompted, or transmitted in telemetry.
2. **Privacy-Safe Calibration & Telemetry:** Automatic microphone calibration stores only anonymized spectral/acoustic parameters (e.g., 1/3-octave EQ gains, estimated $RT_{60}$, WADA-SNR, hardware `VID/PID`). Diagnostic telemetry (if opted in) may record latency, xruns, and RTF—never voice recordings or transcripts.
3. **Model Integrity & Safe Serialization:** Never load untrusted `.pkl` / PyTorch `pickle` checkpoints in production. Use ONNX / `.nnef` / SafeTensors formats verified against pinned SHA-256 checksums.
4. **Driver & Supply-Chain Security:** Windows kernel-mode virtual audio drivers must use minimal loopback-only code (zero DSP/ML in kernel space), signed via organizational EV FIPS 140-2 hardware tokens and Microsoft Partner Center. All dependencies must pass SPDX license and vulnerability audits.

## Reporting a Vulnerability

If you discover a security issue, credential leak, or unsafe dependency in this repository:
- **Do not** open a public issue with exploit details or secret material.
- Contact the repository maintainer privately via GitHub Security Advisories (`Security -> Advisories -> New draft security advisory`).
- Include affected file paths, reproduction steps, and potential impact.

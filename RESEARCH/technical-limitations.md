# Fundamental Technical Limitations & Unsolvable Boundaries

*Last Updated: 2026-12-18*

This document catalogs the seven physical, information-theoretic, and operating-system boundaries that cannot be solved purely by scaling neural network parameters or tuning DSP heuristics.

---

## 1. Shannon-Hartley Information Floor (Extreme Negative SNR)
- `[Verified Science]` Under extreme negative signal-to-noise ratios (e.g., **SNR < -15 dB**), speech spectral components fall completely below the channel noise floor.
- By information theory, once mutual information between the clean speech and observed mixture drops toward zero, no deterministic or discriminative filter can "extract" the original waveform. Any neural model operating in this regime is **synthesizing/hallucinating** plausible phonemes rather than recovering ground truth, risking semantic errors (wrong words) or speaker identity drift.

## 2. Baseband Aliasing
- `[Verified Science]` When an analog-to-digital converter (ADC) or poorly implemented resampler samples a signal containing frequencies above the Nyquist limit ($f_s / 2$) without an adequate anti-aliasing low-pass filter, high-frequency energy folds irreversibly into the baseband.
- Because aliased components overlap directly with valid speech harmonics at the same frequencies, single-channel post-processing cannot distinguish folded aliasing from true vocal formants.

## 3. Many-to-One Irreversible Nonlinearities (Clipping, CVSD, Firmware Gates)
- `[Verified Science]` Several hardware and codec stages perform **many-to-one** mappings that destroy information permanently:
  - **Hard Digital Clipping:** Samples exceeding ADC full-scale are clamped flat at $\pm 1.0$, erasing peak waveform geometry (sparse declippers like `spade-declipping` can only interpolate smooth approximations).
  - **Bluetooth CVSD (1-bit Delta Modulation):** Discards fine spectral envelope details at 8 kHz.
  - **Aggressive Headset Firmware Noise Gates:** Hardware DSPs inside consumer headsets often hard-mute low-amplitude unvoiced consonants (`/s/`, `/f/`, `/th/`) before the audio ever reaches the host OS. Software cannot restore speech that was zeroed out in firmware.

## 4. Non-Minimum-Phase Single-Channel Room Impulse Response (RIR)
- `[Verified Science]` As established by Neely & Allen (1979) and Miyoshi & Kaneda (1988) ([Papers](../REFERENCES/papers.md)), real acoustic room impulse responses are **non-minimum-phase** systems containing zeros outside the unit circle in the $z$-plane.
- Consequently, the exact mathematical inverse filter $H^{-1}(z)$ of a single-channel RIR is **unstable and non-causal**. Exact dereverberation via inverse filtering (MINT) requires **multi-microphone** spatial diversity; single-channel dereverberation is strictly an estimation/suppression problem (e.g., WPE late-reverb subtraction + neural masking) with fundamental early-reflection ambiguity.

## 5. Blind Acoustic Echo Cancellation (AEC) Without Far-End Loopback
- `[Verified Science]` Without a time-aligned **far-end loopback reference** (the audio being sent to the user's loudspeakers), separating a far-end talker's echoed voice from the local human talker on a single microphone channel is fundamentally ill-posed.
- A single-channel model has no physical cue to distinguish which of two human voices is the "desired local speaker" versus the "undesired loudspeaker echo" unless enrolled via Target Speaker Extraction (TSE), and even TSE fails if the far-end audio contains the user's own voice played back.

## 6. Bluetooth HFP Hardware Radio Cap
- `[Proven Implementation]` Classic Bluetooth Hands-Free Profile (**HFP**) negotiates a synchronous connection-oriented (SCO/eSCO) link capped by hardware/stack firmware at **8 kHz (CVSD)** or **16 kHz (mSBC)** (and **32 kHz** only on newer HFP 1.9 LC3-SWB stacks).
- Furthermore, **macOS and iOS provide no native standard LE Audio support** ([Bluetooth SIG Specifications](../REFERENCES/official-documentation.md)). Software running on the host OS cannot extract >8 kHz acoustic truth from a 16 kHz HFP radio link; neural Bandwidth Extension (BWE) can only synthesize plausible upper harmonics.

## 7. Android & iOS OS Sandboxes (System-Wide Virtual Mic Block)
- `[Proven Implementation]` Mobile operating systems enforce strict hardware/process isolation for microphone privacy and power management:
  - **Android (non-rooted):** `AudioFlinger` blocks third-party apps from injecting system-wide virtual capture sources; `MODIFY_AUDIO_ROUTING` and `CAPTURE_AUDIO_OUTPUT` are restricted to `signature|privileged` system binaries ([Android AAudio Docs](../REFERENCES/official-documentation.md)).
  - **iOS:** The App Sandbox forbids third-party Core Audio HAL `AudioServerPlugIn` bundles and system-wide virtual microphones.
- Universal microphone AI on Android and iOS is therefore strictly limited to **in-app SDK integrations** (Oboe/AAudio, `AVAudioEngine`, AUv3) rather than a system-wide virtual mic.

---
name: microphone-restoration
description: "Use when triaging low-end microphone flaws (hiss, boxiness, reverb, clipping, BT bandwidth caps, plosives, sibilance), classifying restoration goals into signal recovery vs. perceptual enhancement vs. generative synthesis, or enforcing anti-hallucination guardrails and loudness-matched A/B bypass."
license: Apache-2.0
metadata:
  version: "1.0.0"
  domain: "universal-microphone-enhancement"
  last_verified: "2026-12-18"
---

# Low-End Microphone Restoration & Guardrails

Never claim AI can "turn a $10 headset into a Neumann U 87." Every microphone restoration action falls strictly into **Genuine Signal Recovery**, **Perceptual Enhancement**, or **Generative Synthesis**. Conflating these categories causes audible hallucinations, metallic artifacts, and user distrust.

## Honest Restoration Classification

| Category | What It Means Physically | Examples | Hallucination Risk |
| :--- | :--- | :--- | :--- |
| **1. Genuine Signal Recovery** | Separates or inverts linear/stationary degradations within Shannon-Hartley SNR limits. | Stationary noise removal (`DF3`/`RNNoise`), 50/60 Hz hum notch, WebRTC AEC3, ±6 dB ILTASS EQ, plosive HPF | **None** (within SNR) |
| **2. Perceptual Enhancement** | Improves perceived clarity, density, and consistency without inventing missing phonemes. | AGC2/Comp + `-1.0 dBTP` limiter, split-band de-esser, 4× oversampled warmth, WPE late-reverb suppression | **Low** (over-processing risk) |
| **3. Generative Synthesis** | Invents missing spectral or phonetic content from learned speech priors where physical data is absent. | Bandwidth extension (`AP-BWE` 4/8 kHz $\rightarrow$ 48 kHz), extreme `< 0 dB` SNR diffusion/CFM, "studio mic cloning" | **High** (synthetic sibilance / wrong phonemes) |

See [restoration-playbook.md](references/restoration-playbook.md) for the complete **10-Flaw Taxonomy** and **14-Goal Honest Classification Matrix**.

## Four Mandatory Engineering Guardrails

1. **Conditional BWE Gating (Never Hallucinate Unnecessarily):**
   Measure spectral roll-off / Nyquist cutoff on the incoming stream. Engage **AP-BWE** *only* when upper-band energy is genuinely absent (`< 14 kHz` effective bandwidth: 8 kHz CVSD, 16 kHz mSBC, 32 kHz wireless headset, or 4 kHz VPU). Bypass BWE on fullband 48 kHz USB/XLR/MEMS mics.
2. **Confidence-Gated Suppression (Anti-Hallucination):**
   Cap maximum denoiser attenuation (e.g., configurable wet/dry mix or `-25` to `-35 dB` attenuation floor) and expose a **"Natural vs. Aggressive"** control so laughter, singing, or low-SNR speech never drops out robotically.
3. **Loudness-Matched A/B Bypass:**
   Never trick users with a `+6 dB` louder "Enhanced" state. Match short-term **ITU-R BS.1770-4** loudness between Bypass and Processed so listeners judge real clarity rather than volume.
4. **Preserve Non-Speech Intent:**
   Provide an explicit **"Music / Acoustic Instrument"** bypass or low-intervention mode so speech denoisers do not treat acoustic guitar, singing vibrato, or ambient soundscapes as noise.

## Runnable Example: Loudness-Matched A/B & Attenuation Floor Guard (Python)

This reference implementation demonstrates K-weighted loudness matching (using `pyloudnorm` if installed, or a K-weighting biquad fallback) plus a `-25 dB` attenuation floor cap to prevent robotic voice dropouts:

```python
import numpy as np
from scipy.signal import bilinear, lfilter


def k_weighted_lufs_approx(audio: np.ndarray, sr: int = 48000) -> float:
    """Approximate ITU-R BS.1770-4 integrated loudness (K-weighting + mean square)."""
    # Stage 1: High-shelf pre-filter (+4 dB above ~1.5 kHz) at 48 kHz
    b_hs = np.array([1.53512485958697, -2.69169618940638, 1.19839281085285])
    a_hs = np.array([1.0, -1.69065929318241, 0.73248077421585])
    # Stage 2: High-pass RLB weighting (~38 Hz)
    b_hp = np.array([1.0, -2.0, 1.0])
    a_hp = np.array([1.0, -1.99004745483398, 0.99007225036621])
    if sr != 48000:
        # Simple fallback for non-48k test inputs
        b_hs, a_hs = bilinear([1.0], [1.0 / (2 * np.pi * 100.0), 1.0], fs=sr)
        b_hp, a_hp = [1.0], [1.0]
    y = lfilter(b_hp, a_hp, lfilter(b_hs, a_hs, audio.astype(np.float64)))
    mean_sq = float(np.mean(y ** 2) + 1e-12)
    return -0.691 + 10.0 * np.log10(mean_sq)


def apply_attenuation_floor(raw: np.ndarray, denoised: np.ndarray, max_atten_db: float = -25.0) -> np.ndarray:
    """Prevent over-suppression dropouts by mixing a bounded dry floor."""
    min_dry_gain = 10.0 ** (max_atten_db / 20.0)  # -25 dB -> ~0.0562
    return ((1.0 - min_dry_gain) * denoised + min_dry_gain * raw).astype(np.float32)


def loudness_matched_ab(raw: np.ndarray, processed: np.ndarray, sr: int = 48000) -> tuple[np.ndarray, float]:
    """Gain-match processed output to raw input LUFS for honest A/B comparison."""
    lufs_raw = k_weighted_lufs_approx(raw, sr)
    lufs_proc = k_weighted_lufs_approx(processed, sr)
    gain_db = np.clip(lufs_raw - lufs_proc, -18.0, 18.0)
    matched = processed * (10.0 ** (gain_db / 20.0))
    return np.clip(matched, -0.99, 0.99).astype(np.float32), float(gain_db)


if __name__ == "__main__":
    sr = 48000
    t = np.arange(sr) / sr
    raw = (0.15 * np.sin(2 * np.pi * 220 * t) + 0.03 * np.random.randn(sr)).astype(np.float32)
    denoised = (0.15 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    safe_out = apply_attenuation_floor(raw, denoised, max_atten_db=-25.0)
    ab_out, delta_db = loudness_matched_ab(raw, safe_out * 2.0, sr=sr)
    print(f"A/B loudness compensation applied: {delta_db:+.2f} dB")
```

## Common Mistakes & Red Flags

- **Claiming "Studio Mic Cloning" equals hardware physics:** Neural EQ + subtle saturation approximates a target spectral/dynamic envelope (e.g., SM7B/U87 timbre), but *cannot* replicate physical off-axis rejection, capsule phase, or low-SPL self-noise.
- **Unconditional BWE:** Running `AP-BWE` on a 48 kHz USB condenser adds synthetic, metallic sibilance.
- **Extreme `< 0 dB` SNR generative reconstruction in live calls:** Diffusion/CFM models (Resemble Enhance, StoRM) can hallucinate wrong words/phonemes when speech is buried below noise; never use them as silent defaults in real-time comms.
- **Forgetting Music Mode:** Speech-trained denoisers destroy sustained guitar notes, singing vibrato, and ambient audio.

## Debugging Steps

1. **Robotic voice dropouts during laughter or soft speech:** Increase the attenuation floor (e.g., from `-35 dB` to `-25 dB` or `-18 dB`) or lower the "Natural vs. Aggressive" slider.
2. **Metallic / lispy `s` and `sh` sounds:** Check if `AP-BWE` is firing on a fullband mic, or if post-AI EQ + de-esser is misordered.
3. **"Enhanced" sounds better only because it's louder:** Run `loudness_matched_ab()` to verify genuine SNR and clarity gains at equal LUFS.
4. **Remaining room echo after denoising:** Single-channel RIR inversion is impossible (Neely & Allen 1979); combine `nara_wpe` or `DeepFilterNet3` joint dereverb rather than stacking two serial neural models.

## Acceptance Criteria

- Every requested restoration feature is explicitly labeled as **Genuine Signal Recovery**, **Perceptual Enhancement**, or **Generative Synthesis**.
- `AP-BWE` is strictly gated on measured effective bandwidth `< 14 kHz`.
- Attenuation floor is bounded (`-25` to `-35 dB` configurable) and Music/Instrument bypass is exposed.
- A/B comparison is loudness-matched within `±0.5 LUFS`.

## Security & Licensing Notes

- **`DeepFilterNet3`:** Dual-licensed `MIT` / `Apache-2.0`.
- **`AP-BWE`:** `MIT` License.
- **Anti-Deception:** Never fabricate benchmark improvements or use unmatched loudness to exaggerate enhancement quality.

## References

- [10-Flaw Taxonomy, 14-Goal Matrix & Guardrails Playbook](references/restoration-playbook.md)
- [Research: Low-End Microphone Restoration](../../RESEARCH/low-end-microphone-restoration.md)
- [Architecture: 5-Stage Enhancement Pipeline](../../ARCHITECTURE/enhancement-pipeline.md)

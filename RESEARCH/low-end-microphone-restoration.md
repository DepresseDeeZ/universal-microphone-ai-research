# Low-End Microphone Restoration: Flaw Taxonomy, Honest Classification & Guardrails

*Last Verified: 2026-12-18*

> **Scientific Honesty Principle:** Marketing copy often claims AI can "turn a $10 headset into a Neumann U 87." In reality, audio enhancement divides strictly into **Genuine Signal Recovery**, **Perceptual Enhancement**, and **Generative Synthesis**. Conflating these categories leads to audible hallucinations and user distrust.

---

## 1. Low-End Microphone Flaw Taxonomy `[Verified Science]`

| Flaw Category | Hardware / Acoustic Root Cause | Typical Affected Hardware |
| :--- | :--- | :--- |
| **1. High Self-Noise (Hiss)** | Cheap ECM JFET $1/f$ + thermal noise; Realtek ALC897 90 dB ADC | Budget USB mics, 3.5 mm headsets, laptop arrays |
| **2. Bandwidth Limitation** | BT HFP CVSD (≤4 kHz) / mSBC (≤8 kHz); VPU (4 kHz); 2.4 GHz headset (6.5–7 kHz) | AirPods/TWS in HFP, SteelSeries Nova 2.4 GHz, bone-conduction VPUs |
| **3. Spectral Tilt / Boxiness** | Tiny diaphragm resonance, closed-back headset boom placement, proximity effect | Laptop MEMS, gaming booms, cheap lavaliers |
| **4. Room Reverberation** | Un-treated room $RT_{60} > 0.4\text{ s}$ with distant omni/laptop mic | Built-in laptop mics, desk condensers >30 cm away |
| **5. Analog/Digital Clipping** | Low AOP or hot preamp gain hitting 0 dBFS / JFET rail | Budget USB mics, loud laughter/shouting |
| **6. Mains Hum & EMI** | Unshielded 3.5 mm cable, ground loops (50/60 Hz), motherboard GPU/VRM whine | Analog headsets on Realtek ALC897/1220/4080 |
| **7. Plosives & Wind** | Lack of pop filter; sub-120 Hz air blast on P/B/T | Close-mic headsets, bare desktop condensers |
| **8. Sibilance & Harshness** | Cheap capsule high-Q diaphragm breakup peak at 5–9 kHz | Budget condensers, bright ECMs |
| **9. Dynamic Range Extremes** | Talker moving off-axis or whispering vs shouting | Any un-compressed consumer mic |
| **10. Acoustic Echo & Packet Loss** | Speaker bleed into mic; VoIP/BT jitter buffer dropouts | Laptop speakers + mic, wireless headsets |

---

## 2. Honest Classification of 14 Enhancement Goals `[Verified Science]` / `[Engineering Recommendation]`

| # | Enhancement Goal | Classification | What Actually Happens | Primary Mechanism |
| :- | :--- | :--- | :--- | :--- |
| 1 | **Stationary Noise Removal** (fan, AC, hiss) | **Genuine Signal Recovery** | Separates broadband/tonal noise from speech within Shannon-Hartley SNR limits | DeepFilterNet 3 / RNNoise |
| 2 | **50/60 Hz Hum & EMI Removal** | **Genuine Signal Recovery** | Cancels narrowband electrical sinusoids with near-zero speech loss | Adaptive high-Q IIR notch bank |
| 3 | **Acoustic Echo Cancellation** | **Genuine Signal Recovery** | Subtracts known far-end speaker signal from mic capture | WebRTC AEC3 |
| 4 | **Frequency Response / Tilt Correction** | **Genuine Signal Recovery** | Inverts linear capsule coloration (within available SNR) | Dynamic / Parametric EQ + LTASS target |
| 5 | **Plosive & Wind Taming** | **Genuine Signal Recovery** | Attenuates non-vocal sub-120 Hz pressure transients | Dynamic HPF + transient detector |
| 6 | **Dynamic Leveling & Loudness** | **Perceptual Enhancement** | Stabilizes perceived volume and prevents clipping | AGC2 + Compressor + BS.1770 + Limiter (-1 dBTP) |
| 7 | **De-essing & Harshness Control** | **Perceptual Enhancement** | Tames 5–9 kHz capsule breakup peaks without dulling speech | Split-band dynamic de-esser |
| 8 | **Warmth / Harmonic Density** | **Perceptual Enhancement** | Adds subtle low-order harmonics to thin small-diaphragm ECMs | 4×-oversampled soft saturation |
| 9 | **Transient / Presence Shaping** | **Perceptual Enhancement** | Improves consonant clarity and broadcast punch | Envelope transient shaper + presence shelf |
| 10 | **Late Reverberation Suppression** | **Perceptual Enhancement** (Statistical) | Attenuates diffuse room tail; exact single-channel RIR inversion is impossible | WPE (`nara_wpe`) + DeepFilterNet 3 |
| 11 | **Declipping (Peak Reconstruction)** | **Perceptual Enhancement** / **Generative** | Interpolates plausible peaks over flat-topped clipped samples | A-SPADE / Janssen / neural declipper |
| 12 | **Bandwidth Extension (4/8 kHz $\rightarrow$ 48 kHz)** | **Generative Synthesis** | Synthesizes missing upper harmonics (>4 or >8 kHz) from learned speech priors | AP-BWE (`MIT`) / VoiceFixer |
| 13 | **Extreme Low-SNR Reconstruction** ($<0\text{ dB}$) | **Generative Synthesis** | Hallucinates phonemes where speech energy is masked below noise floor | Diffusion / CFM (Resemble Enhance, StoRM) |
| 14 | **"Studio Mic Cloning"** (e.g., SM7B/U87 timbre) | **Perceptual + Generative** | Approximates target spectral/dynamic envelope; cannot replicate physical off-axis rejection or capsule phase | Neural EQ (`dasp-pytorch`) + subtle saturation |

---

## 3. Mandatory Engineering Guardrails `[Engineering Recommendation]`

1. **Conditional BWE Gating (Never Hallucinate Unnecessarily):**
   - Measure spectral roll-off / Nyquist cutoff on the incoming stream. Only engage **AP-BWE** when upper-band energy is genuinely absent (e.g., 8 kHz CVSD, 16 kHz mSBC, 32 kHz wireless headset, or 4 kHz VPU). Running BWE on a full-band 48 kHz condenser risks inventing synthetic sibilance.
2. **Confidence-Gated Suppression (Anti-Hallucination):**
   - Cap maximum attenuation (e.g., configurable wet/dry mix or -25 to -35 dB floor) and expose a **"Natural vs. Aggressive"** slider so users do not get robotic voice dropouts during laughter, singing, or low-SNR speech.
3. **Loudness-Matched A/B Bypass:**
   - Never trick users with a +6 dB louder "Enhanced" state. Match ITU-R BS.1770 short-term loudness between Bypass and Processed so users judge real clarity rather than volume.
4. **Preserve Non-Speech Intent:**
   - Provide an explicit **"Music / Acoustic Instrument"** bypass or low-intervention mode so neural speech denoisers do not treat guitar, singing vibrato, or ambient soundscapes as noise.

---

*Cross-References:* [Audio Processing Fundamentals](./audio-processing-fundamentals.md) | [AI Audio Enhancement](./ai-audio-enhancement.md) | [Microphone Hardware](./microphone-hardware.md)

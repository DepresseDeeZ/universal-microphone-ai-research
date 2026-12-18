# Microphone Hardware Taxonomy & Acoustic Engineering Reference

*Last Verified: 2026-12-18*

> **Scope & Verification Policy:** All numerical specifications below are drawn from published manufacturer datasheets and official documentation ([Official Documentation Index](../REFERENCES/official-documentation.md)). Consumer products whose acoustic capsule or ADC specifications are not publicly disclosed by the manufacturer are explicitly marked **`Undisclosed`**—never inferred or extrapolated.

---

## 1. Transducer Physics & Signal-Chain Bottlenecks `[Verified Science]`

A microphone's acoustic ceiling is governed by its transducer physics before any software DSP or neural network touches the signal:

1. **Electret Condenser Microphones (ECM):** Found in most budget USB mics (e.g., HyperX SoloCast, Blue Yeti, Razer Seiren Mini), gaming headsets, and entry-level lavaliers. A permanently charged diaphragm forms a variable capacitor coupled to an internal Junction Field-Effect Transistor (JFET) impedance converter. Budget ECMs typically exhibit higher 1/f flicker noise, JFET thermal noise, and earlier THD onset under high SPL than large-diaphragm studio condensers.
2. **MEMS (Micro-Electro-Mechanical Systems):** Found in laptops, smartphones, TWS earbuds, and modern digital arrays. Silicon-etched diaphragms achieve tight unit-to-unit matching (ideal for beamforming) and high Acoustic Overload Points (AOP, up to 135 dB SPL), though small diaphragm area limits raw acoustic sensitivity compared to 1-inch studio capsules.
3. **Bone-Conduction / Voice Pickup Units (VPU):** Accelerometer-based sensors (e.g., Knowles V2S200D) that capture skull/tissue vibrations rather than airborne sound waves. They provide ~50 dB of ambient noise rejection but are physically band-limited (~4 kHz ±3 dB), requiring AI bandwidth extension for natural wideband speech.
4. **Dynamic (Moving-Coil) Microphones:** Passive electromagnetic transducers (e.g., Shure SM7B). Rugged with high SPL handling and natural off-axis rejection, but very low output sensitivity (-59.0 dBV/Pa), demanding clean, high-gain (~60 dB) preamplifiers.
5. **Large-Diaphragm Studio Condensers (LDC) & RF Condensers:** Externally polarized 48 V phantom-powered transducers (e.g., Rode NT1 5th Gen, Neumann U 87 Ai, Sennheiser MKH 416) with ultra-low self-noise (4–15 dBA) and wide, flat frequency response.

---

## 2. MEMS Microphones (Laptops, Phones, TWS, Arrays) `[Verified Science]`

| Model | Manufacturer | SNR (dBA) | Self-Noise (dBA) | Sensitivity | AOP (Max SPL) | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **IM73A135V01** | Infineon | 73 dBA | 21 dBA | -38 dBV/Pa | 135 dB SPL | Analog, ultra-low noise flagship MEMS |
| **IM69D130V01** | Infineon | 69 dBA | 25 dBA | -36 dBFS | 130 dB SPL | Digital PDM MEMS |
| **ICS-40730** | TDK InvenSense | 74 dBA | 20 dBA | -32 dBV/Pa (diff.) | 124 dB SPL | Differential analog output |
| **ICS-43434** | TDK InvenSense | 65 dBA | 29 dBA | -26 dBFS | 120 dB SPL | Digital I²S MEMS |
| **T5848** | TDK InvenSense | 68 dBA (HP) / 64 dBA (LP) | 26 / 30 dBA | Digital PDM | 133 dB SPL | Dual power mode (High-Perf / Low-Power) |
| **SPH0655LM4H-1** | Knowles | 66 dBA | 28 dBA | -26 dBFS | 132.5 dB SPL | Digital PDM MEMS |
| **SPH0645LM4H-B** | Knowles | 65 dBA | 29 dBA | -26 dBFS | 120 dB SPL | Digital I²S MEMS |
| **V2S200D** | Knowles | 64.5 dBA | — | Digital (VPU) | — | Bone-conduction VPU; **4 kHz ±3 dB** voice band; **~50 dB** ambient rejection |

---

## 3. Consumer USB, Gaming Headset & Lavalier Microphones `[Verified Science]`

| Device | Capsule / Type | Sample Rate / Bit Depth | Sensitivity | SNR / Self-Noise | Max SPL | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **HyperX SoloCast** | 14 mm ECM (Cardioid) | 16-bit/48 kHz default; **24-bit/96 kHz** (FW update) | -6 dBFS (1 V/Pa @ 1 kHz) | ≤-74 dBFS noise floor | — | Budget USB desktop ECM |
| **Blue Yeti** | 3 × 14 mm Condenser | 16-bit / 48 kHz | 4.5 mV/Pa | **`Undisclosed`** | 120 dB SPL | Multi-pattern USB condenser |
| **Razer Seiren Mini** | 14 mm Supercardioid Condenser | 16-bit / 48 kHz | 17.8 mV/Pa | **`Undisclosed`** | 120 dB SPL | Compact USB condenser |
| **HyperX Cloud / Cloud II / Cloud III** | Electret Condenser | Analog 3.5 mm / USB dongle | -39 to -42 dBV/Pa | **`Undisclosed`** | — | Boom headset mics; bandwidth/noise limited by boom proximity & dongle ADC |
| **SteelSeries Arctis Nova ClearCast Gen 2** | Bidirectional ECM | **32 kHz** (Nova 5); 2.4 GHz wireless | **`Undisclosed`** | **`Undisclosed`** | — | **100 Hz–6.5/7 kHz** bandwidth over 2.4 GHz wireless |
| **Boya BY-M1** | Omnidirectional Electret | Analog TRRS | -30 dBV/Pa | 74 dB SNR | — | 65 Hz–18 kHz frequency response |
| **Rode Lavalier II** | Omnidirectional Condenser | Analog TRS (locking) | -38 dBV/Pa | 67 dB SNR / 27 dBA self-noise | 120 dB SPL (10% THD) | 20 Hz–20 kHz frequency response |

### Undisclosed Consumer Hardware Benchmarks
For closed-ecosystem consumer devices, manufacturers do not publish standardized capsule SNR, self-noise, or sensitivity figures:
- **Apple MacBook Pro** (internal 3-mic beamforming array): **`Undisclosed`**
- **Apple EarPods** (inline ECM): **`Undisclosed`**
- **Apple AirPods Pro** (dual beamforming MEMS + inward mic): **`Undisclosed`**
- **Sony WF-1000XM5** (multi-mic + bone conduction): **`Undisclosed`**
- **Samsung Galaxy Buds** (internal/external MEMS + VPU): **`Undisclosed`**

---

## 4. Wireless Links, Bluetooth Profiles & Pro-Consumer Wireless `[Verified Science]`

### Bluetooth Audio Codec & Bandwidth Bottlenecks
Bluetooth Hands-Free Profile (HFP) historically imposes severe bandwidth and quantization bottlenecks before any host-side AI runs:

| Profile / Codec | Sample Rate | Effective Audio Bandwidth | Bitrate | Impact on Speech Quality |
| :--- | :--- | :--- | :--- | :--- |
| **BT HFP CVSD** | 8 kHz | **≤4 kHz** (Narrowband) | 64 kbps | Destroys sibilants (`s`, `f`, `th`); metallic/telephony sound |
| **BT HFP mSBC** | 16 kHz | **≤8 kHz** (Wideband) | 128 kbps | Missing upper harmonics (>8 kHz); audible SBC frame artifacts |
| **BT HFP 1.9 LC3-SWB** | 32 kHz | **~14 kHz** (Super-Wideband) | Variable | Major clarity jump; preserves most consonant energy |
| **BT LE Audio LC3** | Up to **48 kHz** | Fullband (up to ~20 kHz) | **16–320 kbps** | Near-wired transparency at higher bitrates |

### Pro-Consumer 2.4 GHz Wireless Systems
| System | Wireless Link | Internal Backup | EIN (Self-Noise) | SNR | Max SPL |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Rode Wireless PRO** | 48 kHz / 24-bit TX | **32-bit float** on-board | 22 dBA | 72 dB | 123.5 dB SPL |
| **DJI Mic 2** | 48 kHz / 24-bit | **32-bit float** on-board | 21 dBA | **`Undisclosed`** (standalone) | 120 dB SPL |

---

## 5. Reference Studio & Broadcast Microphones `[Verified Science]`

| Model | Type | Sensitivity | Self-Noise (EIN) | SNR | Max SPL | Key Requirement / Characteristic |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Shure SM7B** | Dynamic (Cardioid) | **-59.0 dBV/Pa** (150 Ω) | Passive (thermal) | — | >180 dB | Requires **~60 dB** clean preamp gain |
| **Shure MV7+** | Hybrid Dynamic (USB-C / XLR) | **-55 dBV/Pa** (XLR) | — | — | 128 dB SPL | **24-bit / 48 kHz** USB DSP + XLR |
| **Rode NT1 5th Gen** | 1" LDC (XLR / USB-C) | -32 dBV/Pa | **4 dBA** | 90 dB | 142 dB SPL | **32-bit float / 192 kHz** USB interface built-in |
| **Audio-Technica AT2020** | Side-address Condenser | -37 dBV/Pa | 20 dBA | 74 dB | 144 dB SPL | Entry studio condenser benchmark |
| **Neumann U 87 Ai** | Multi-pattern LDC | -28 to -31 dBV/Pa | **12 / 14 / 15 dBA** | **79–82 dB** | **117 / 127 dB SPL** | Reference broadcast/vocal standard |
| **Sennheiser MKH 416** | RF Condenser Shotgun | -32 dBV/Pa | **~13 dBA** | 81 dB | 130 dB SPL | Film/VO interference-tube directional rejection |

---

## 6. Preamplifiers, Onboard Codecs & Thermal Noise Limits `[Verified Science]`

### Fundamental Johnson-Nyquist Thermal Floor
For a standard **150 Ω** microphone source at room temperature (**293 K**) over a **20 kHz** audio bandwidth, the theoretical thermal noise floor is:
- **$-130.8\text{ to }-131\text{ dBu}$** (A-weighted / unweighted ~$-129\text{ to }-131\text{ dBu}$). No preamplifier can beat this physical floor without cooling the source or narrowing bandwidth.

### Interface & Motherboard ADC Comparison
| Hardware | Equivalent Input Noise (EIN) | ADC Dynamic Range / SNR | Real-World Bottlenecks |
| :--- | :--- | :--- | :--- |
| **Focusrite Scarlett 2i2 4th Gen** | **-127 dBu** | **116 dB** DR | Clean USB-C bus-powered studio standard |
| **RME Babyface Pro FS** | -129 dBu (mic) | **113.7 dB** mic SNR | Ultra-low jitter SteadyClock FS; reference drivers |
| **Realtek ALC4080 / ALC1220** | — | **110 dB** ADC SNR (datasheet) | Subject to **motherboard EMI** (GPU/VRM whine) and **DPC latency** spikes |
| **Realtek ALC897** | — | **90 dB** ADC SNR (datasheet) | High noise floor & poor high-gain preamp headroom on budget boards |

---

## 7. Engineering Implications for Universal AI Software `[Engineering Recommendation]`

1. **Software cannot fix physical clipping or thermal floors:** If a Realtek ALC897 or cheap ECM clips at the analog stage or drowns a -59 dBV/Pa dynamic mic in -70 dBFS noise, downstream DSP/AI must prioritize **declipping** and **denoising** before EQ/compression.
2. **Sample-rate & bandwidth awareness is mandatory:** A universal pipeline must inspect the incoming hardware profile—specifically detecting **8 kHz CVSD / 16 kHz mSBC Bluetooth** vs **32 kHz wireless headsets** vs **48 kHz wired USB/XLR**—so bandwidth extension (BWE) only activates when upper harmonics are genuinely absent.
3. **Motherboard EMI & 50/60 Hz hum:** Budget 3.5 mm analog inputs require narrow, adaptive notch filtering and DC-offset removal ahead of neural denoisers so steady electrical interference does not confuse speech-enhancement masks.

---

*Cross-References:* [Audio Processing Fundamentals](./audio-processing-fundamentals.md) | [Low-End Microphone Restoration](./low-end-microphone-restoration.md) | [Official Documentation](../REFERENCES/official-documentation.md)

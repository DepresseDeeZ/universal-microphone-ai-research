# Speech Enhancement & Acoustic Evaluation Datasets

*Last Verified: 2026-12-18*

| Dataset | Sample Rate | Scale & Contents | Primary Use | Source URL |
| :--- | :--- | :--- | :--- | :--- |
| **Meta EARS** (Interspeech 2024) | **48 kHz** | **100 hours** anechoic expressive speech; 107 diverse speakers (ages 18–75); 7 reading styles (whisper, loud, fast, slow, etc.), 22 emotions, non-verbal vocalizations | Training & evaluating full-band 48 kHz enhancement without crushing expressive human prosody | https://github.com/facebookresearch/ears_dataset |
| **URGENT 2024 / 2025 Corpora** | **8–48 kHz** | ~1,300+ hours speech (DNS5, LibriTTS, Common Voice, VCTK, WSJ) + ~250+ hours noise (DNS5, WHAM!) + simulated RIRs; **7 distortions** (noise, reverb, clipping, BWE, MP3/OGG codec, packet loss, wind) | Universal multi-distortion enhancement training & multi-metric benchmarking | https://github.com/urgent-challenge |
| **Microsoft DNS-4 / DNS-5** | 16 / **48 kHz** | Hundreds of hours of fullband speech, AudioSet/FreeSound noise, and measured/simulated RIRs | Real-time denoising, dereverberation, personalized SE, and DNSMOS training | https://github.com/microsoft/DNS-Challenge |
| **VoiceBank+DEMAND** | 48 kHz (often downsampled to 16 kHz) | 28/56 speaker clean speech mixed with DEMAND environmental noise | Legacy academic baseline (note: prone to saturation on modern models; insufficient alone) | https://datashare.ed.ac.uk/handle/10283/2791 |
| **ACE Challenge Corpus** | 16 / 48 kHz | Measured multi-room RIRs and noisy reverberant speech | Benchmarking blind $RT_{60}$ and DRR estimators | IEEE WASPAA 2015 |
| **Vibravox** | 48 kHz | Parallel airborne + body-conducted (throat/accelerometer/bone-conduction) speech | Training & evaluating VPU / bone-conduction EQ + BWE restoration | Referenced in Hauret et al. (`arXiv:2508.02974`) |

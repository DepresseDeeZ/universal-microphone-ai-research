# Workflow: Optimize a Real-Time Audio Pipeline

*Last Updated: 2026-12-18*

Use this runbook to eliminate audio dropouts, reduce tail latency, verify wait-free compliance, and safely evaluate inference runtime or quantization optimizations.

## Prerequisites
- Activate [../SKILLS/audio-orchestration/SKILL.md](../SKILLS/audio-orchestration/SKILL.md) to route to real-time OS audio & inference performance guidance.
- Review [../ARCHITECTURE/performance-strategy.md](../ARCHITECTURE/performance-strategy.md) and [../ARCHITECTURE/model-selection.md](../ARCHITECTURE/model-selection.md).

## Actionable Checklist

1. **Audit Wait-Free Callback Discipline (Ross Bencina Rules)**
   - [ ] Inspect the OS audio callback thread (`WASAPI`/`CoreAudio`/`PipeWire`) and confirm **zero** heap allocations (`malloc`/`Box`/`Vec::push`), **zero** mutexes/locks, and **zero** syscalls/logging.
   - [ ] Verify audio frames cross thread boundaries strictly via pre-allocated lock-free **SPSC Ring Buffers**.
   - [ ] Verify DSP/UI parameter updates use lock-free atomics (`ArcSwap` / atomic bitcasts) with no blocking reads on the worker or callback thread.

2. **Verify OS Real-Time Thread Scheduling**
   - [ ] **Windows:** Confirm `IAudioClient3` shared low-latency stream + `MMCSS` (`AvSetMmThreadCharacteristicsW("Pro Audio")`) on callback/worker threads.
   - [ ] **macOS:** Confirm `AUHAL` buffer sizing + `AudioWorkgroups` (`os_workgroup_join`) + Mach real-time constraints.
   - [ ] **Linux:** Confirm `PipeWire` quantum (128 or 256 samples at 48 kHz) + `RTKit` priority elevation.

3. **Profile Runtime & EP Dispatch Overhead (`tract` vs. `ort`)**
   - [ ] Measure per-10 ms-frame p50, p95, and p99 inference latency on target CPUs using `sonos/tract` (CPU SIMD).
   - [ ] If testing `pykeio/ort` GPU/NPU Execution Providers (`DirectML`, `CoreML`, `OpenVINO`, `CUDA`), measure **end-to-end dispatch + DMA transfer + kernel time**; reject GPU/NPU offload for live Mode 1/2 if EP overhead exceeds CPU SIMD execution.

4. **Test Quantization Safely (STFT Precision Guard)**
   - [ ] Keep STFT, iSTFT, and complex ERB mask multiplications in **`FP32`**.
   - [ ] If testing `FP16` backbone weights, verify zero spectral floor elevation or phase drift.
   - [ ] Never deploy `INT8` PTQ without QAT or per-channel calibration and passing [benchmark-enhancement.md](benchmark-enhancement.md) (`DNSMOS` + `ViSQOL v3` + listening check).

5. **Validate RTF Watchdog Fallback Ladder**
   - [ ] Simulate CPU saturation (e.g., 90% background load) and confirm the RTF watchdog steps down cleanly (`DF3 + AP-BWE` -> `DF3` -> `DF3-LL` -> `RNNoise v0.2` -> `WebRTC NS` -> `Bypass`) with 20 ms equal-power crossfades and zero buffer underruns.

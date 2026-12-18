# Workflow: Research a New Speech Enhancement Model

*Last Updated: 2026-12-18*

Use this runbook before proposing, prototyping, or adopting any new neural speech enhancement, dereverberation, or bandwidth extension model.

## Prerequisites
- Read [../AGENTS.md](../AGENTS.md) and activate [../SKILLS/audio-orchestration/SKILL.md](../SKILLS/audio-orchestration/SKILL.md) to route to the neural speech enhancement & licensing specialist guidance.
- Open [../REFERENCES/licenses.md](../REFERENCES/licenses.md) and [../REFERENCES/github-projects.md](../REFERENCES/github-projects.md).

## Actionable Checklist

1. **Verify Primary Sources & Sample Rate**
   - [ ] Locate the official paper (arXiv/IEEE/Interspeech/ICASSP) and official upstream GitHub/ModelScope repository.
   - [ ] Record native sample rate (`48 kHz` preferred; note if `16 kHz` or `44.1 kHz` requires resampling) and domain (STFT mask, deep filtering, time-domain, diffusion/CFM).
   - [ ] Tag all claims using `[Verified Science]`, `[Proven Implementation]`, or `[Experimental Research]`.

2. **Audit Code AND Pretrained Weights Licenses (Gate)**
   - [ ] Consult [../REFERENCES/licenses.md](../REFERENCES/licenses.md) and inspect both the repository `LICENSE` file and the **model card / checkpoint license** separately.
   - [ ] Reject any `CC-BY-NC`, `Adobe Research NC`, `GPL`, or `AGPL` asset for commercial MVP bundling (`RED` flag).
   - [ ] If `YELLOW` (e.g., `CC-BY-4.0` or model-card-dependent), document exact attribution or checkpoint verification requirements.

3. **Assess Causality, Lookahead & Streaming Compatibility**
   - [ ] Determine whether the architecture is strictly causal ($t \le t_0$) or requires future lookahead frames ($L \times \text{hop}$ ms).
   - [ ] Calculate total algorithmic latency: $\text{window} + \text{lookahead} + \text{hop}$ and verify against Mode 1 (`17–28 ms`) or Mode 2 (`33–55 ms`) budgets in [../ARCHITECTURE/model-selection.md](../ARCHITECTURE/model-selection.md).
   - [ ] Classify non-causal or multi-NFE diffusion/CFM models as **Mode 3 (Offline Studio Only)** per [ADR-004](../ARCHITECTURE/decisions.md#adr-004-masking--ddsp-for-live-streaming-vs-generative-vocoders).

4. **Check Compute & Runtime Compatibility**
   - [ ] Record parameter count, GMACs/s, and reported CPU/GPU Real-Time Factor (RTF).
   - [ ] Verify exportability to ONNX / `sonos/tract` or `pykeio/ort` without unsupported custom CUDA ops.
   - [ ] Check for `FP16`/`INT8` sensitivity in STFT/complex-mask layers per [../ARCHITECTURE/performance-strategy.md](../ARCHITECTURE/performance-strategy.md).

5. **Document & Register Findings**
   - [ ] Add verified project entry to [../REFERENCES/github-projects.md](../REFERENCES/github-projects.md) and license status to [../REFERENCES/licenses.md](../REFERENCES/licenses.md).
   - [ ] Hand off to [evaluate-audio-model.md](evaluate-audio-model.md) for objective & perceptual benchmarking.

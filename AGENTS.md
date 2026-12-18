# Universal Microphone AI Research — Agent Operating Instructions

This repository is the canonical R&D knowledge base and AI engineering skills ecosystem for the **Universal AI Microphone Enhancement Engine**.

> **Scope Boundary:** This repository contains research, architecture, workflows, and AI skills only. Do **not** implement the microphone enhancement application itself unless explicitly instructed by the user.

## Mandatory Rules for AI Agents

1. **Consult Specialist Skills First:** Before designing, researching, reviewing, or modifying audio pipelines, consult [SKILLS/audio-orchestration/SKILL.md](SKILLS/audio-orchestration/SKILL.md) to route to the relevant specialist skill(s) under `SKILLS/`.
2. **Epistemic Discipline:** Never fabricate benchmark scores, hardware specifications, or URLs. Distinguish `[Verified Science]`, `[Proven Implementation]`, `[Experimental Research]`, and `[Engineering Recommendation]`.
3. **Strict License Hygiene:** Before recommending any model, dataset, or library, verify both **code** and **pretrained weights** licenses in [REFERENCES/licenses.md](REFERENCES/licenses.md). Never introduce `CC-BY-NC` (e.g., Demucs-Denoiser, NISQA weights), `Adobe NC` (`DeepAFx-ST`), or `GPL`/`AGPL` dependencies into commercial-MVP proposals.
4. **Architecture & Decision Continuity:** Respect existing Architecture Decision Records in [ARCHITECTURE/decisions.md](ARCHITECTURE/decisions.md) unless explicitly proposing a superseding ADR with trade-off analysis.
5. **Scientific Validation:** Never use withdrawn PESQ (8/16 kHz) as a 48 kHz quality metric, and never use SI-SDR alone to judge phase-regenerating generative models. Follow [RESEARCH/benchmarking.md](RESEARCH/benchmarking.md).
6. **Repository Integrity:** After any edit, run `python VALIDATION/validate_repo.py` and confirm exit code `0`. Never commit secrets, tokens, or local user paths.

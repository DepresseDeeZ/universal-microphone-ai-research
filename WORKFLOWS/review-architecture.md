# Workflow: Review Architecture & Compliance

*Last Updated: 2026-12-18*

Use this runbook before approving any major architectural change, new dependency, driver design, or milestone gate.

## Prerequisites
- Activate [../SKILLS/audio-orchestration/SKILL.md](../SKILLS/audio-orchestration/SKILL.md).
- Read [../ARCHITECTURE/decisions.md](../ARCHITECTURE/decisions.md), [../REFERENCES/licenses.md](../REFERENCES/licenses.md), and [../AGENTS.md](../AGENTS.md).

## Actionable Checklist

1. **ADR Continuity Check**
   - [ ] Verify the proposal aligns with `ADR-001` through `ADR-006` in [../ARCHITECTURE/decisions.md](../ARCHITECTURE/decisions.md).
   - [ ] If any ADR is challenged, require a written trade-off analysis comparing at least 2 concrete alternatives before proposing a superseding ADR.

2. **Strict Permissive SPDX License Audit (`ADR-006`)**
   - [ ] Verify every proposed crate, C/C++ library, driver sample, and **pretrained model weight** is `GREEN` (`MIT`, `Apache-2.0`, `BSD-3-Clause`, `MS-PL`) in [../REFERENCES/licenses.md](../REFERENCES/licenses.md).
   - [ ] Confirm zero `GPLv2`/`GPLv3`/`AGPL-3.0` code (e.g., no BlackHole, EasyEffects, Equalizer APO, FxSound) and zero `CC-BY-NC` weights (e.g., no Demucs-Denoiser, NISQA weights).

3. **Real-Time & Latency Budget Audit**
   - [ ] Confirm zero allocations, locks, or syscalls on OS audio callback threads.
   - [ ] Confirm algorithmic + buffering latency fits Mode 1 (`17–28 ms`) or Mode 2 (`33–55 ms`) targets.
   - [ ] Confirm RTF watchdog fallback ladder preserves click-free audio under CPU contention.

4. **Scientific & Security Hygiene**
   - [ ] Confirm benchmark claims use `ViSQOL v3`, `ESTOI`, `DNSMOS P.835`, or `UTMOS22`/`SCOREQ` (never withdrawn PESQ for 48 kHz).
   - [ ] Confirm no secrets, tokens, or local user paths appear in docs or configs.
   - [ ] Run repository integrity validation (`python VALIDATION/validate_repo.py`) and confirm exit code `0`.

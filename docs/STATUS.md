# Status

_Updated at the end of every session by `/phase-wrap`. Keep it under ~40 lines._

**Current phase:** 4 — Evaluation (PR open)
**Branch:** `phase-4-eval`

## Done
- Phases 0–3 merged on main.
- Phase 4 harness run: `mac-m3pro-1797220435` on M3 Pro 18 GB via local `llama-omni-server`; 6/8 clips returned ok, 2 flagged `image_missing` as designed; cold `omni_init` 12.4 s.
- Phase 4 scoring: `harness/scoring.py` + `results/phase-4-findings.json` + `results/scores/<run>/{per_clip,requirements}.csv` + `results/charts/<run>-latency.png` + `results/README.md`.
- R1-R10 verdicts: pass 2 (R8, R10), partial 3 (R1, R5, R9), fail 1 (R2), deferred 4 (R3, R4, R6, R7).

## Next
1. Open PR for `phase-4-eval`, merge.
2. Phase 5 (demo) — likely a short screen recording of the Mac engine booting + Phase-2 online-demo evidence links.
3. Phase 6 (recommendation) — go-with-conditions story: engine solid, LS policy is the risk; three mitigations outlined.
4. Phase 7 (final REPORT.md + packaging).

## Open questions
- None blocking. Phase 5-7 are mostly writing.

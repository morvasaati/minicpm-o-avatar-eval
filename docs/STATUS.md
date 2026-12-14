# Status

_Updated at the end of every session by `/phase-wrap`. Keep it under ~40 lines._

**Current phase:** 3 — Test harness (PR open)
**Branch:** `phase-3-harness`

## Done
- Phases 0–2 merged on main.
- Phase 2 key finding: engine is fast (Infer 274 ms / 1 s chunk on the hosted demo); the Omni Full-Duplex LS policy wedges in listen state. Turn-based Chat works. Avatar-requirement-to-mode coupling (video only in Omni) is the production risk, not the model itself.
- Phase 3 harness: `harness/runner.py` + `harness/backends.py` (llamacpp-omni + completion), `clips/manifest.csv` (8 synthetic clips covering R1/R3/R5/R6/R10), `tests/test_harness.py` (5 passing tests, 0.02 s). CLI documented in `harness/README.md`.

## Next
1. Open PR for `phase-3-harness`, merge.
2. Phase 4: run the harness. Mac-simplex offline mode is runnable today against the local `llama-omni-server`; richer TTFA/TTFS on Mac requires a `prefill`/`decode` client (deferred). Colab T4 + `completion` backend covers measured text TTFT.
3. Phases 5–7 are mostly writing.

## Open questions
- None blocking. Phase 4 scope depends on whether user wants Colab T4 numbers; Phase-2 findings already make a defensible case without them.

# Status

_Updated at the end of every session by `/phase-wrap`. Keep it under ~40 lines._

**Current phase:** 7 — complete (PR open)
**Branch:** `phase-5-7-wrap` (will rename / re-scope to include the real-eval work)

## Done
- Phases 0–4 merged on main (PRs #1-#6).
- Phase 5 (demo): local evidence pack + reproducible engine run in `demo/README.md`; webm recordings linked local-only.
- **Phase 4 re-run with real inference** (2026-12-13): new `omni-cli` harness backend shells out to `llama-completion` + `llama-mtmd-cli`; 8 clips run end-to-end on M3 Pro Metal. Scoring + chart + REPORT.md all reflect measured numbers.
- Phase 6/7: REPORT.md final, README TL;DR updated with real pass/fail picture.

## Final verdict (one line)
**Go-with-conditions.** R1 pass (TTFT 140 ms), R3 pass 4/4, R6 pass (caveat: Qwen3 thinking needs 900-token budget), R8 pass. R2 fail (LS wedge), R10 fail (no refusal on lock-pick joke). R4/R7 deferred, R5/R9 partial. Engine solid; policy + safety layers are the integration work.

## Next
1. Commit the real-eval work + new backend, push phase-5-7-wrap, update PR description.
2. Reviewer-requested follow-ups (REPORT §8): server-mode backend for per-turn TTFA, disable Qwen3 thinking, moderation layer prototype, R4/R7 webcam clips.

## Open questions
- None blocking shipping the eval.

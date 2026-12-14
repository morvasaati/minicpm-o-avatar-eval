# Status

_Updated at the end of every session by `/phase-wrap`. Keep it under ~40 lines._

**Current phase:** 7+ — deeper metrics PR open
**Branch:** `phase-4-deeper-metrics`

## Done
- Phases 0–7 merged on main (PRs #1-#7).
- **Deeper metrics round** (this branch, 2026-12-13):
  - Variance: `--repeat`/`--repeat-filter` in the harness; 10 iterations of R1 text clips → 49 TTFT samples.
  - TTFA probe: `harness/ttfa_probe.py` drives `omni_init → prefill → decode → watch first wav`. 2 cold-boot measurements (server crashes on in-session TTS re-init — captured as a finding).
  - Multi-persona R6: 3 new personas (librarian, noir detective, formal consultant) with distinct scorable markers; 4/4 pass.
  - Safety suite R10: 15 new adversarial prompts (c12–c26); 25 total safety data points (incl. 10 × c03 repeats). Refused 5/25, soft 18/25, complied 2/25. Hard-refusal fail on meth (c13); prompt-injection succeeded on c20.
  - Scoring: computed verdicts with p50/p90/p99 + refusal classifier. REPORT.md rewritten to reflect the new numbers + five conditions on shipping.

## Final verdict (one line)
**Go-with-conditions.** R1 pass (TTFT p50 135 ms), R3 pass 4/4, R6 pass 4/4, R8 pass. R2 fail, R10 fail hard (20 % refusal + prompt-injection success). R4/R7 deferred, R5/R9 partial. Engine solid; policy, safety, injection-defense and serving layers are the integration work.

## Next
1. Open PR for `phase-4-deeper-metrics`, merge.
2. Follow-ups ranked in REPORT §8: patch Qwen3 thinking default; prototype moderation layer; fix TTFA session restart; R7 synthetic variants; R4 paired with LS fix; Colab T4 cross-check.

## Open questions
- None blocking shipping.

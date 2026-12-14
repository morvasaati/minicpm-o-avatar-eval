# Status

_Updated at the end of every session by `/phase-wrap`. Keep it under ~40 lines._

**Current phase:** 7++ — R5/R7 deepening PR open
**Branch:** `phase-4-r5-r7`

## Done
- Phases 0–7 + deeper-metrics round merged on main (PRs #1–#8).
- **R5/R7 deepening** (this branch, 2026-12-13):
  - R7 low-light: PIL-dimmed the 4 R3 images (50 % and 70 %), added as 8 clips (c27–c34), re-ran harness. 4/4 at both dim levels. **0 pp drop**.
  - R7 accent + R5 WER: new `harness/accent_wer_probe.py` synthesizes prompts via macOS `say -v` (US Samantha / GB Daniel / AU Karen / IE Moira), drives `llama-omni-single-test-audio`, extracts the model's text + concatenated TTS WAV, transcribes with OpenAI Whisper `tiny.en`, computes WER.
    - R7 accent: 4/4 pass, model kept answering "Paris".
    - R5 WER: **0.000 across all 4 accents** — Whisper transcription matched the model's own text letter-perfectly.
  - Scoring: R5 auto-promoted to `pass` when WER ≤ 0.20; R7 merges low-light + accent evidence.
  - REPORT.md §1 TL;DR, §2 verdict table, §5.4, §5.5 rewritten.

## Final verdict (one line)
**Go-with-conditions.** R1/R3/R5/R6/R7/R8 pass; R2/R10 fail; R4 deferred; R9 partial. Engine + perception + voice are production-ready; LS duplex policy and upstream safety/moderation are the integration work.

## Next
1. Open PR for `phase-4-r5-r7`, merge.
2. REPORT §8 follow-ups ranked by ROI: patch Qwen3 thinking default, prototype moderation layer, fix TTFA session restart, broader R3 image set, R4 paired with LS fix, Colab T4 cross-check.

## Open questions
- None blocking shipping.

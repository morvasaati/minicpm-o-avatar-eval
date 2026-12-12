# Status

_Updated at the end of every session by `/phase-wrap`. Keep it under ~40 lines._

**Current phase:** 1 — Desk research
**Branch:** `phase-1-research`

## Done
- Repo scaffolded: structure, plan, AI workflow (3 agents, 3 skills, 2 commands, hooks). _(PR #1)_
- Phase 0: `docs/requirements.md` filled with thresholds and rationale; assumptions set (EN, cloud, M3 Pro 18 GB); baseline = OpenAI Realtime API. Decisions D5–D8 logged.

## Next
1. Run `researcher` on the paper, the model repo, and OpenAI Realtime — three briefs in parallel, each writing its section of `docs/research-notes.md`.
2. Merge findings and fill the "Claims vs. what to verify" table.
3. Record the published efficiency numbers (TTFT, decoding speed, bf16 vs. int4 memory) as the anchors for Phase 4 projections.
4. Run `critic` in `numbers` mode on `docs/research-notes.md` before commit.

## Open questions
- None blocking Phase 1.
- Phase 2 will need: Colab/Kaggle account for the int4 run, HF token for weight download.

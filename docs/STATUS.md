# Status

_Updated at the end of every session by `/phase-wrap`. Keep it under ~40 lines._

**Current phase:** 2 — Environment setup
**Branch:** (next: `phase-2-env`)

## Done
- Repo scaffolded: structure, plan, AI workflow (3 agents, 3 skills, 2 commands, hooks). _(PR #1)_
- Phase 0: `docs/requirements.md` filled with thresholds and rationale; assumptions set (EN, cloud, M3 Pro 18 GB); baseline = OpenAI Realtime API. Decisions D5–D8 logged. _(PR #2)_
- Phase 1: `docs/research-notes.md` filled with sourced facts on paper (arXiv:2604.27393), model card, GitHub README, and OpenAI Realtime docs. Reference anchors (TTFT 0.58 s int4 on 4090, 11 GB int4, 1 Hz decision, EN/ZH realtime, Apache-2.0) recorded for later projection. Risks flagged: M3 Pro 18 GB sits between llama.cpp-omni's half- and full-duplex Mac mins; TTFA is unpublished; OpenAI vision is still-frame only. D9 locked spec-sheet-only baseline scope. _(PR #3)_

## Next
1. Decide whether we attempt full-duplex locally on the M3 Pro 18 GB (gray zone per the HF card) or scope local tests to half-duplex.
2. Set up llama.cpp-omni on the M3 Pro and record first-boot specs.
3. Decide Colab vs. Kaggle for the Nvidia path; grab an HF token.
4. Draft the reproducible notebook/scripts and READMEs for both paths.

## Open questions
- Full-duplex on M3 Pro 18 GB: works, degrades, or hard-fails? (Phase 2, first test.)
- HF account / token for weight download — do you have one?

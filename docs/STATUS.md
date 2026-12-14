# Status

_Updated at the end of every session by `/phase-wrap`. Keep it under ~40 lines._

**Current phase:** 2 — Environment setup (docs ready; runs pending)
**Branch:** `phase-2-env`

## Done
- Repo scaffolded: structure, plan, AI workflow (3 agents, 3 skills, 2 commands, hooks). _(PR #1)_
- Phase 0: `docs/requirements.md` filled with thresholds and rationale; assumptions set (EN, cloud, M3 Pro 18 GB); baseline = OpenAI Realtime API. Decisions D5–D8 logged. _(PR #2)_
- Phase 1: `docs/research-notes.md` filled with sourced facts on paper (arXiv:2604.27393), model card, GitHub README, and OpenAI Realtime docs. Reference anchors + risks captured. D9 locked spec-sheet-only baseline scope. _(PR #3)_
- Phase 2 docs: `setup/README.md`, `setup/mac.md` (Mac simplex via oneclick.sh), `setup/colab-int4.ipynb` (T4 AWQ smoke test), `setup/env-report.md` (results template). HF token saved to `.env` (gitignored) — needs rotation (was pasted in chat). Confirmed Docker installed (not running), WebRTC_Demo spec rules out duplex on M3 Pro. _(PR TBD)_

## Next
1. **User action — Mac path:** rotate the HF token, then run through `setup/mac.md` and paste results into `setup/env-report.md` (sections Hardware, Software versions, Path A).
2. **User action — Colab:** open `setup/colab-int4.ipynb` in Colab (GitHub tab → paste repo URL), set T4 runtime + `HF_TOKEN` secret, run all cells, paste results into `setup/env-report.md` Path B.
3. **User action — online demo:** 10 minutes qualitative at https://minicpmo45.modelbest.cn → Path C.
4. Once env-report.md has real numbers: amend PR with the measurements, or open a follow-up docs commit. Then Phase 3.

## Open questions
- None blocking docs. Three user actions above gate Phase 3.

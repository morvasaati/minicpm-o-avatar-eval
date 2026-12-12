---
name: phase-handoff
description: End-of-session routine for this repo - update docs/STATUS.md, log decisions in docs/DECISIONS.md, update the README status table, commit on the phase branch, and summarize. Use when the user runs /phase-wrap or says they're stopping for now.
---

# Phase handoff

The goal: the next session can start from `docs/STATUS.md` alone after `/clear`.

## Steps
1. **Check the branch.** If on `main`, stop and ask which phase branch to use.
2. **Update `docs/STATUS.md`** (keep it under ~40 lines):
   - Current phase and branch
   - Done this session (bullets, with file paths)
   - Next: the 1–3 concrete next steps
   - Open questions and blockers
3. **Log decisions** made this session in `docs/DECISIONS.md` (next D-number: what, why, what would change it). Only decisions the human made or approved.
4. **Update the README status table** if a phase finished (⬜ → 🟡 in progress → ✅ done).
5. **Check before committing:** no weights, raw clips, raw logs or `.env` staged (`git status`).
6. **Commit** with `type(scope): message`. If a phase finished, open a PR to `main`.
7. **Summarize** in at most 5 lines: what was done, what's next, and the PR link if any.

# CLAUDE.md

Project: evaluate MiniCPM-o 4.5 for a real-time conversational avatar (interview take-home).
The deliverable is a recommendation (go / no-go / go-with-conditions) backed by reproducible evidence.

## Where things live
- Plan: `docs/plan.md` · Status: `docs/STATUS.md` · Decisions: `docs/DECISIONS.md`
- Requirements and thresholds: `docs/requirements.md`
- Research notes: `docs/research-notes.md`
- Rubrics: `eval/rubrics/` · Results: `results/`

Read `docs/STATUS.md` at the start of every session. Don't load other docs unless the task needs them.

## Rules
1. **Never invent numbers.** Every number in docs or the report must come from a file in `results/`. If it doesn't exist yet, write `TBD`.
2. **No GPU.** Label every latency/throughput number as `measured (<hardware>)` or `projected`.
3. **Cite facts** about the model or APIs with a source (paper section, repo file, URL). Your built-in knowledge of MiniCPM-o may be wrong.
4. **Branches:** one per phase, `phase-N-<name>`. Never commit to or push `main`; open a PR.
5. **Commits:** `type(scope): message`, e.g. `feat(harness): add latency mode`. Types: feat, fix, docs, results, chore, test.
6. **Big outputs go to files** (logs, scores, research). Reply with a short summary and the file path.
7. **Don't commit** model weights, raw clips (faces/voices), raw logs or `.env`.

## Workflow
- Start each phase in plan mode and wait for human approval before writing code.
- Before committing anything in `REPORT.md` or `docs/` with numbers, double-check each number traces to a file in `results/` or a cited external source.

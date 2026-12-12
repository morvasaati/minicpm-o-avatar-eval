# AI Workflow

How Claude is used in this project, and how its work is checked.

## Two places
- **claude.ai Project:** thinking and writing: requirements, reading the paper, stress-testing the recommendation, drafting the report. Decisions get written into `docs/`.
- **Claude Code in this repo:** anything that touches files: code, running scripts, scoring, charts, commits.

The repo is the single source of truth.

## Subagents (`.claude/agents/`)
| Agent | Job | Why it's an agent |
|---|---|---|
| `researcher` | Facts from the paper, model repo and baseline docs, each with a quote and source | Keeps long, noisy reading out of the main context; can run 2–3 briefs in parallel |
| `scorer` | Scores batches of model outputs against a rubric, writes JSON | Parallel batches; clean context per batch |
| `critic` | Fresh-eyes check in one of three modes: `code`, `numbers`, `recommendation` | Independent review: it didn't write the work it's checking |

## Skills (`.claude/skills/`)
- `score-clip`: how to score one output against a rubric in `eval/rubrics/`, and the JSON format.
- `latency-analysis`: percentiles, component breakdown, measured vs. projected labeling, charts.
- `phase-handoff`: end-of-session routine: update STATUS, log decisions, commit, summarize.

## Commands (`.claude/commands/`)
- `/phase-start N`: load the phase plan and status, propose tasks in plan mode.
- `/phase-wrap`: run `phase-handoff`.

## Guardrails
- **Hooks** (`.claude/settings.json`): block commits/pushes on `main`; run `ruff` and `pytest` after edits to harness, eval or baseline code.
- **No invented numbers:** every number traces to `results/`; `critic` in `numbers` mode runs before report commits.
- **Judge validation:** I hand-label a sample; the scorer's agreement with my labels is reported next to its scores.

## Session loop
1. `/clear`, then `/phase-start N`.
2. Review and edit the proposed plan before any code is written.
3. Delegate research/scoring to subagents; build in the main session.
4. Review diffs; run `critic` on timing code and on numbers.
5. Commit on the phase branch, open a PR.
6. `/phase-wrap`, then `/clear` before the next phase.

## What stays human
Requirements and thresholds, test design, recording clips, hand labels, judging audio and turn-taking feel, and the final recommendation.

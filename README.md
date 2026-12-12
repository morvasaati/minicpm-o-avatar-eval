# minicpm-o-avatar-eval

Evaluating **MiniCPM-o 4.5** ([paper](https://arxiv.org/abs/2604.27393) · [model](https://huggingface.co/openbmb/MiniCPM-o-4_5)) as the perception and speech engine for a **real-time conversational avatar** that can see the person it's talking to.

## TL;DR

> _Recommendation goes here once Phase 6 is done: go / no-go / go-with-conditions, plus the 3–5 findings that drove it._

## Status

| Phase | Description | Status |
|---|---|---|
| 0 | Scope and requirements | ⬜ |
| 1 | Desk research | ⬜ |
| 2 | Environment setup | ⬜ |
| 3 | Test harness | ⬜ |
| 4 | Evaluation | ⬜ |
| 5 | Demo | ⬜ |
| 6 | Analysis and recommendation | ⬜ |
| 7 | Report and packaging | ⬜ |

Full plan: [`docs/plan.md`](docs/plan.md) · Current status: [`docs/STATUS.md`](docs/STATUS.md) · Decision log: [`docs/DECISIONS.md`](docs/DECISIONS.md)

## Constraints

- **No dedicated GPU.** Tests run the int4/GGUF build on free cloud GPUs (Colab/Kaggle) or Apple Silicon. Quality is measured directly; latency and throughput are measured on that hardware and **projected** to production, and labeled as such.
- Results that depend on hardware always name the hardware they were measured on.

## Repository layout

```
├── README.md            # this file
├── REPORT.md            # final report (Phase 7)
├── CLAUDE.md            # instructions for Claude Code in this repo
├── .claude/             # AI workflow: agents, skills, commands, hooks
├── docs/                # plan, requirements, research notes, decisions, status
├── setup/               # notebooks / scripts to run the model (Colab, Kaggle, Mac)
├── harness/             # streaming test harness (offline quality + latency modes)
├── baseline/            # hosted-API baseline pipeline
├── eval/                # rubrics, scoring, analysis
├── clips/               # test-clip manifest (raw media kept out of git)
├── results/             # summary CSVs, scores, charts (raw logs gitignored)
├── demo/                # avatar prototype + link to recorded video
└── tests/               # tests for harness timing logic
```

## Quickstart

```bash
git clone https://github.com/morvasaati/minicpm-o-avatar-eval.git
cd minicpm-o-avatar-eval
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add API keys for the baseline and scorer
```

Model setup instructions: [`setup/README.md`](setup/README.md).

## Reproducing the results

_To be filled in Phase 7: one command per step (run harness → score → analyze), plus how to rerun the latency harness on a production GPU._

## How I used AI

This project uses Claude as a working tool under a documented, reviewable workflow. Details: [`docs/ai-workflow.md`](docs/ai-workflow.md).

- **Three subagents** with narrow jobs: `researcher` (paper/repo/baseline facts, with quotes), `scorer` (rubric-based scoring of model outputs), `critic` (independent review of code, numbers and the recommendation).
- **Guardrails:** every number must trace to a file in `results/`; LLM-judge scores are validated against my hand labels and the agreement rate is reported; hooks block commits to `main` and run lint/tests on harness code.
- **My calls:** requirements and thresholds, test design, hand labels, audio/turn-taking judgments, and the final recommendation.

## License

MIT, see [LICENSE](LICENSE). MiniCPM-o 4.5 itself is licensed separately by its authors.

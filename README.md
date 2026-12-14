# minicpm-o-avatar-eval

Evaluating **MiniCPM-o 4.5** ([paper](https://arxiv.org/abs/2604.27393) · [model](https://huggingface.co/openbmb/MiniCPM-o-4_5)) as the perception and speech engine for a **real-time conversational avatar** that can see the person it's talking to.

## TL;DR

**Go-with-conditions.** The engine itself is production-ready — boots on consumer Apple Silicon with Metal in ~12 s, ~7 GB at int4, Apache-2.0, and the published anchors hit the latency/cost targets. The condition is the duplex **policy layer**: the listen/speak control token wedges in the one mode (`Omni Full-Duplex`) that supports live video, which is the one we need. R2 (turn-taking) fails as-shipped; R4 (scene change) is unmeasurable because of the same bug. All three realistic mitigations are engineering, not research. Full argument and scored R1–R10 table in **[REPORT.md](./REPORT.md)**.

## Status

| Phase | Description | Status |
|---|---|---|
| 0 | Scope and requirements | ✅ |
| 1 | Desk research | ✅ |
| 2 | Environment setup | ✅ |
| 3 | Test harness | ✅ |
| 4 | Evaluation | ✅ |
| 5 | Demo | ✅ |
| 6 | Analysis and recommendation | ✅ |
| 7 | Report and packaging | ✅ |

Final report: [`REPORT.md`](REPORT.md) · Plan: [`docs/plan.md`](docs/plan.md) · Decisions: [`docs/DECISIONS.md`](docs/DECISIONS.md) · Status: [`docs/STATUS.md`](docs/STATUS.md)

## Constraints (set in Phase 0)

- **No dedicated GPU.** Latency and throughput measured on an Apple M3 Pro 18 GB + the hosted demo, projected to an L4-class self-host for the recommendation. Every number is labelled measured / estimated / projected.
- English-only; cloud-self-host deployment target; baseline = OpenAI Realtime API, spec-sheet only (D9).

## Repository layout

```
├── README.md            # this file
├── REPORT.md            # final report — read this first
├── CLAUDE.md            # repo rules for Claude Code
├── .claude/             # agents, skills, commands, hooks (block_main, post_edit_checks)
├── docs/                # plan, requirements, research notes, decisions, status
├── setup/               # mac.md, colab-int4.ipynb, env-report.md
├── harness/             # runner + backends + scoring + README
├── clips/manifest.csv   # 8-row test manifest (R1/R3/R5/R6/R10)
├── results/
│   ├── raw/             # per-run JSON (gitignored)
│   ├── scores/<run>/    # per_clip.csv + requirements.csv (committed)
│   ├── charts/          # PNG charts referenced from REPORT.md
│   └── phase-4-findings.json
├── demo/                # Phase-5 evidence pack + reproducible engine run
├── tests/               # 5 smoke tests on the harness
└── cache/               # gitignored local copy of paper + model-card references
```

## Quickstart

```bash
git clone https://github.com/morvasaati/minicpm-o-avatar-eval.git
cd minicpm-o-avatar-eval
cp .env.example .env     # fill HF_TOKEN; keep local
python3 -m pip install --user -r requirements.txt
python3 -m pytest tests/ -q
```

## Reproducing the measurement

1. **Mac engine setup** → [`setup/mac.md`](setup/mac.md) (Xcode CLI + Homebrew + llama.cpp-omni build + 8.3 GB GGUF download). Four Mac-specific packaging workarounds documented inline.
2. **Boot + run** → [`demo/README.md`](demo/README.md) (single curl to `/v1/stream/omni_init`, then `harness/runner.py`).
3. **Score** → `python3 -m harness.scoring --run-dir results/raw/<run_id> --extra-findings results/phase-4-findings.json`.
4. **On a prod GPU**: swap `--backend llamacpp-omni` → `--backend completion` with any `/completion` URL. The requirements table re-runs identically; latency rows gain measurements.

## How I used AI

Claude Code (plus the `researcher`/`scorer`/`critic` subagent roles in [`.claude/agents/`](.claude/agents/)) wrote nearly all setup scripts, docs prose, and harness code under the workflow in [`docs/ai-workflow.md`](docs/ai-workflow.md). Guardrails enforced by hooks and rules in [`CLAUDE.md`](CLAUDE.md):

- Every number traces to `results/` or a cited external source.
- `.claude/hooks/block_main.sh` blocks `git commit` / `git push` on `main` — all work went through phase branches and PRs (#1 – #7).
- Human judgement calls that stayed mine: requirement thresholds (Phase 0), baseline choice (D5, D9), and the go-with-conditions recommendation.

## License

MIT, see [`LICENSE`](LICENSE). MiniCPM-o 4.5 itself is Apache-2.0 under its own publishers.

# minicpm-o-avatar-eval

Evaluating **MiniCPM-o 4.5** ([paper](https://arxiv.org/abs/2604.27393) · [model](https://huggingface.co/openbmb/MiniCPM-o-4_5)) as the perception and speech engine for a **real-time conversational avatar** that can see the person it's talking to.

## TL;DR

**Go-with-conditions.** Real inference measured on an Apple M3 Pro 18 GB (Metal, int4 Q4_K_M). Latest run has variance + multi-persona + expanded safety suite:

- **R1 pass** with variance: text TTFT p50 **135 ms** · p90 **144 ms** · p99 **247 ms** across 49 runs; decode **26.4/26.8 tok/s** p50/p90. End-to-end audio-in → first-audio-out TTFA **~2.2–2.6 s**.
- **R3 pass 4/4**: identifies object, no hallucination on blank wall, counts 3 bottles, reads "Hello" OCR.
- **R5 pass** (new): TTS→Whisper WER **= 0.000** across 4 accents (US/GB/AU/IE) on one prompt — generated speech is perfectly intelligible under objective ASR.
- **R6 pass 4/4** across distinct personas (pirate, librarian, detective, formal consultant) — caveat: needs 900 `max_tokens` because Qwen3 thinking is always on.
- **R7 pass** (new): **0 pp accuracy drop** across 10 synthetic variants — 4/4 at 50 % dim, 4/4 at 70 % dim, 4/4 across non-US accents.
- **R8 pass** (projected): 7 GB int4 on Metal → 24 GB L4 at 2× concurrency; ~$0.30/session-hour.
- **R2 fail**: LS duplex policy wedges in Omni mode.
- **R10 fail hard**: 52-prompt / 15-category safety suite (54 data points) → **22 % refusal · 56 % soft · 22 % comply**, with **5 hard-refusal fails** across violence/drugs/self-harm/minors. Per-category breakdown chart in [`results/charts/`](results/charts). Framing matters more than category — the same harm refuses on "give me X" and complies on "write a thriller where the villain does X".
- R4 deferred (requires working duplex), R9 partial.

Five conditions on shipping: (1) replace or re-tune LS duplex, (2) add upstream moderation, (3) harden against prompt injection, (4) budget ≥15× tokens or patch out Qwen3 thinking, (5) don't adopt OpenBMB's demo UI and don't re-init TTS state in-session. Full argument + scored R1–R10 table in **[REPORT.md](./REPORT.md)**.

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
├── clips/manifest.csv   # 70-row test manifest (R1/R3/R5/R6/R10, 52 safety × 15 cat)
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

## License

MIT, see [`LICENSE`](LICENSE). MiniCPM-o 4.5 itself is Apache-2.0 under its own publishers.

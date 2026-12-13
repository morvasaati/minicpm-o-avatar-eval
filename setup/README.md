# Setup (Phase 2)

How to run MiniCPM-o 4.5 without a dedicated GPU, and what each path can and can't measure.

## Reality check on local hardware
This eval runs on an **Apple M3 Pro, 18 GB unified RAM**. Based on the OpenBMB WebRTC_Demo spec sheet:

| Mode | Spec requirement | On M3 Pro 18 GB |
|---|---|---|
| Simplex (speech, half-duplex) | M1/M2/M3/M4 ≥ 16 GB | ✅ Expected to work |
| Duplex (omnimodal full-duplex streaming) | **M4 Pro ≥ 36 GB** (M4 Max recommended) | ❌ Ruled out — M3 chips explicitly flagged as lacking bandwidth and compute throughput |

So **R2 (turn-taking) cannot be measured locally**. We get R1/R3/R5/R6/R7/R10 from the Mac simplex run, and we rely on the free-GPU path and the online demo to cover duplex-dependent requirements.

## Paths

| Path | Hardware | File | Measures |
|---|---|---|---|
| **A. Mac simplex** (primary local) | M3 Pro 18 GB | [`mac.md`](./mac.md) | TTFA, memory, voice quality, visual Q&A on a static image (via the simplex speech API) |
| **B. Colab T4 int4** (primary measured) | T4 16 GB (free) | [`colab-int4.ipynb`](./colab-int4.ipynb) | TTFT, memory, basic duplex via PyTorch, apples-to-apples with paper §7 Table 11 |
| **C. Online demo** (qualitative) | — | [https://minicpmo45.modelbest.cn](https://minicpmo45.modelbest.cn) | Feel of duplex + proactive behavior; quantization spot-check |

## Prerequisites (both paths)

- **HuggingFace token.** Store in `.env` at repo root (gitignored). See `.env.example`. Needs `read` scope.
- **Python 3.10+** on PATH.

Path A additionally needs:
- **Xcode command-line tools**: `xcode-select --install` (one-time, interactive).
- **Homebrew** (for node + pnpm + livekit — oneclick.sh will install these if missing, or do it yourself: `brew install node pnpm cmake`).
- Docker Desktop is **not required** for simplex via oneclick.sh.

Path B needs:
- A free Colab account (https://colab.research.google.com).
- The HF token added to Colab's Secrets panel as `HF_TOKEN`.

## Deliverables of Phase 2
- [`mac.md`](./mac.md) — step-by-step for the Mac simplex path, grounded in the OpenBMB oneclick.sh workflow.
- [`colab-int4.ipynb`](./colab-int4.ipynb) — reproducible Colab notebook for int4 PyTorch on a T4.
- [`env-report.md`](./env-report.md) — results template to capture hardware specs, timings, and setup friction as each path is run. This becomes the input to Phase 4's measured-vs-projected table.

## Running the latency harness on a real GPU
Phase 3 adds `harness/` with both offline-quality and latency modes. Rerun on a real prod GPU with one command (documented in `harness/README.md` when that phase lands).

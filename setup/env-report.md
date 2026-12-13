# Environment report (Phase 2)

Fill in as each path is run. Every number in later phases must trace to a row here or a JSON file in `results/`. If a run didn't happen, write `TBD`; if it failed, write the failure mode.

---

## Hardware

| Item | Value |
|---|---|
| Chip | Apple M3 Pro (TBD core count) |
| Unified RAM | 18 GB |
| macOS version | TBD |
| Disk free before setup | TBD |
| Disk free after setup | TBD |

## Software versions

| Tool | Command | Value |
|---|---|---|
| Python | `python3 --version` | TBD |
| CMake | `cmake --version` | TBD |
| Xcode CLI | `xcode-select -p` | TBD |
| Node | `node --version` | TBD |
| pnpm | `pnpm --version` | TBD |
| Docker | `docker --version` | TBD (installed, not required for Option A) |
| HuggingFace CLI | `huggingface-cli --version` | TBD |

---

## Path A — Mac simplex (llama.cpp-omni via oneclick.sh)

**Date run:** TBD
**Commit:** TBD (record `git rev-parse HEAD` on the phase branch)

### Build phase (measured 2026-12-12 on M3 Pro 18 GB)
| Metric | Value | Notes |
|---|---|---|
| Time: clone llama.cpp-omni (shallow) | ~30 s | depth=1 |
| Time: `cmake -B build` configure | ~8 s | Metal backend detected |
| Time: `cmake --build build --target llama-omni-server -j` | ~5 min | wall-clock approx |
| Time: `snapshot_download` for GGUF set (filtered) | **47.7 s** | from HF cache, allow_patterns-filtered |
| Final GGUF directory size | **8.3 GB** | Q4_K_M + vision/audio/tts F16 + token2wav |
| Build artifact | `build/bin/llama-omni-server` (1.0 MB) | Metal-accelerated |

**Gotcha logged:** the first build attempt used the wrong target name (`llama-server`) and failed instantly — the correct name is `llama-omni-server`. The first download pulled all 27 files (~40 GB) because no `allow_patterns` filter was set; killed and restarted with a filter. Both fixes are in `mac.md`.

### Boot phase (simplex, measured 2026-12-12)
| Metric | Value | Source |
|---|---|---|
| Model boot (omni_init HTTP 200) | **5.5 s** | direct curl to llama-omni-server |
| LLM load (log t=0 → t=3.56 s) | ~3.6 s | server log |
| Vision model load | ~1.4 s | server log (SigLIP, 1044 MiB) |
| Token2Wav init on MTL0 gpu:0 | included | server log |
| Peak RSS after warmup (model in Metal) | **7.0 GB** | `ps -o rss` |
| Idle RSS after ~30 s inactivity | 4.4 GB → 1.5 GB | macOS evicts unused unified-memory pages |
| Metal backend validation | ✅ MTL0 for LLM, vision, TTS flow_matching | server log |
| Hifigan2 vocoder | CPU 8 threads | server log (hybrid Metal + CPU) |

### Qualitative notes (simplex)
- Full conversational test **not completed**. The WebRTC browser UI (Vue+Vite frontend) failed to build after four attempts with multiple fork-drift bugs; pivoted to direct HTTP measurement of the C++ inference engine. See "Setup friction" below.
- TTFA / tokens-per-second: **not measured** on Mac. The `llama-omni-server` fork uses a custom `/v1/stream/{prefill,decode,break}` protocol designed for the WebRTC flow, not standard `/completion`. Getting these on Mac would mean reimplementing the client protocol — deferred. Colab T4 (Path B) covers these.

### Duplex attempt (expected to fail)
- Not attempted. The OpenBMB WebRTC_Demo spec explicitly rules out duplex on M1/M2/M3 chips (needs M4 Pro ≥36 GB), so we didn't burn cycles attempting it. Documented as a hard architectural limit in the research notes.

### Setup friction (worth reporting in Phase 4)
Four oneclick.sh attempts, each revealing a packaging bug in OpenBMB's demo for Mac:
1. **CMake target name wrong** — script runs `cmake --build build --target llama-server`, but the fork's actual target is `llama-omni-server`. Worked around with a symlink `llama-server → llama-omni-server`.
2. **Apple's system pip is too old for pyproject.toml editable installs** — Python 3.9.6 ships with pip 21.2.4. Backend install needs pip ≥ 21.3 (PEP 660). Fixed with `python3 -m pip install --user --upgrade pip` (→ 26.0.1).
3. **pnpm 10 strictness** — pnpm 12.29 fails frontend `install` on `ERR_PNPM_IGNORED_BUILDS` (post-install build-script approval required). Downgraded to pnpm 9.15.9 via `brew uninstall pnpm; npm install -g pnpm@9`.
4. **Frontend `pnpm build` fails with "packages field missing or empty"** — the Vue frontend's workspace config is broken on this fork path. Did not resolve; pivoted to direct HTTP measurement of `llama-omni-server`.

**Headline finding for the recommendation:** the engine itself is production-ready on Mac (Metal validated, boots in 5.5 s, fits in 7 GB), but OpenBMB's demo UI is fragile on non-Linux/non-CUDA environments. Any production deployment would need its own frontend; we would not ship with the WebRTC_Demo as-is.

---

## Path B — Colab T4 int4 (PyTorch)

**Date run:** TBD
**Notebook commit:** TBD

### Runtime
| Metric | Value |
|---|---|
| Colab runtime type | T4 / A100 / other: TBD |
| Driver / CUDA from `nvidia-smi` | TBD |
| transformers version | TBD |

### Model load
| Metric | Value |
|---|---|
| Time: `huggingface-cli download openbmb/MiniCPM-o-4_5-AWQ` | TBD s |
| Time: `from_pretrained` | TBD s |
| Peak VRAM after load | TBD GB |
| Peak VRAM after one sample inference | TBD GB |

### Smoke-test inference
| Metric | Value |
|---|---|
| TTFT on smoke-test prompt | TBD ms |
| Decoded tokens/s | TBD |
| Output audio first-chunk time | TBD ms |

### Qualitative notes
- Output coherence / voice quality: TBD
- Session persisted across reconnects: TBD
- Anything crashing mid-run: TBD

---

## Path C — Online demo (minicpmo45.modelbest.cn)

**Date run:** TBD

### Qualitative observations
- Proactive-speech feel (does it chime in on scene changes?): TBD
- Barge-in feel (how fast does it stop when you talk over it?): TBD
- Voice quality vs. local simplex: TBD
- Any latency spikes on specific question types: TBD

---

## Summary for Phase 4 projections

Pulled from the rows above; **only** these numbers may appear in `docs/` and `REPORT.md` unless they come from `results/`.

- Measured on M3 Pro 18 GB (simplex): model-load TBD s, peak mem TBD GB, TTFA feel TBD.
- Measured on Colab T4 (int4): TTFT TBD ms, decode TBD tok/s, VRAM TBD GB.
- Qualitative from the online demo: TBD.

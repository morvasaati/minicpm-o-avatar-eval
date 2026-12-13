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

### Boot phase (simplex)
| Metric | Value |
|---|---|
| Time from `oneclick.sh start` to "https://localhost:8088 ready" | TBD s |
| Model-load time reported in `oneclick.sh logs` | TBD s |
| Peak unified memory during a 2-min conversation | TBD GB (via Activity Monitor) |
| Idle unified memory | TBD GB |

### Qualitative notes (simplex)
- TTFA feel (reply sounds "immediate" / "laggy" / "broken"): TBD
- Voice quality (Chelsie/Ethan or voice-cloned): TBD
- Any cut-off audio, artifacts, or stalls: TBD

### Duplex attempt (expected to fail)
- `CPP_MODE=duplex` behavior: starts / refuses / crashes / sustains but at RTF > 1: TBD
- Exact error (paste from `oneclick.sh logs`): TBD

### Setup friction (anything unexpected)
- TBD (include anything that took more than one command to fix)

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

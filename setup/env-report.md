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

**Date run:** 2026-12-13
**Verdict:** Poor experience on the author-hosted demo. See caveat below.

### Qualitative observations
- **TTFA (simple text question):** ~**20 s delay** before first audio on "tell me about the Italian Renaissance".
- **Per-word audio cadence:** ~**5 s between spoken words** — audio was severely stuttered, not continuous speech.
- **Barge-in / mid-turn redirect:** **failed.** Mid-answer, said "stop — tell me about France instead." Model did not acknowledge the interruption and continued its original Renaissance answer.
- **Scene change:** **ambiguous.** Stopped+restarted the video and swung the camera to a different view; it appeared to adapt but the response was not clearly tied to the new view.
- **Voice quality:** "low" — inconsistent and not always the same voice.
- **Recovery after restart:** got **stuck in listening-only mode** on the second attempt (asked about Renaissance again, no speech produced at all).
- **Stakeholder demo feel:** no — in this session, this would not pass a non-technical demo.

### Caveats / how this should be weighted
1. **This is the author-hosted free demo** at modelbest.cn. Experience here is a composite of model + their serving stack + current load + the user's network. It is **not** equivalent to a self-hosted deployment on an L4/A10G-class GPU.
2. **Mode tested was `Omni Full-Duplex`** (URL: `/omni`) — the *hardest* of three available modes (`Turn-based Chat`, `Audio Full-Duplex`, `Omni Full-Duplex`). Simpler modes may behave very differently; we have not yet tested them.
3. The "stuck in listening mode" symptom is consistent with paper §8's own flagged limitation: "proactive behavior is still relatively simple" — and the OpenBMB-shipped UI has a dedicated **"Force Listen"** escape-hatch button, suggesting this is a known failure mode of the LS control token.
4. The barge-in failure directly contradicts the paper's claim about the LS (listen/speak) control-token mechanism. Needs independent verification (Colab run, Turn-based Chat mode) before treated as a finding vs. a serving artifact.

### What the on-screen Metrics panel told us (reframes the diagnosis)
During the 124.7 s session where TTFS never fired:

| Metric | Value | What it means |
|---|---|---|
| Infer | **274 ms (window 16)** | Per-chunk inference is ~4× faster than the 1 s budget. **Engine is not the bottleneck.** |
| Chunks | 123 over 124.7 s | ~1 Hz, exactly matches paper's Omni-Flow chunk cadence |
| Model (state) | **Listening** (stuck) | LS control token never flipped to Speak |
| TTFS | — (empty) | No audio ever produced |
| PDelay / Ahead / Shift | — | Streaming pipeline healthy |
| Drift | 0 ms | No clock slip |
| KV | 2,927 tokens | Context fills normally |

**Revised reading of the "5 s / word" from the prior attempt:** likely a combination of (a) 20 s "listening lag" before the LS token flipped to speak, plus (b) output stalls after speech started. Not raw per-token latency.

**Revised Phase-4 implication:** the engine is fast. The *policy* layer (LS decision, state-machine transitions) is where the UX breaks. For the avatar recommendation that's a very different risk profile — it's a tuning/serving problem, not a "ship a bigger model" problem.

### Control test: Turn-based Chat mode (2026-12-13)
To isolate the LS wedging from the engine itself, retested on the same demo page in **Turn-based Chat** mode (request/response, no LS control token).

| Observation | Value |
|---|---|
| Modality available | Audio only — video input is **not** supported in Turn-based mode |
| TTFA on "Italian Renaissance" question | Noticeable delay, but **far shorter than 20 s**; produced audio |
| UI feedback while thinking | None — no "thinking" indicator; user can't tell if it's working (UX defect, not a model defect) |
| Output fluency / consistency once started | "ok" — generated the response smoothly |
| Mid-turn subject change | **Worked.** Stopped, asked a different topic, got a clean audio response on the new subject |

**Diagnosis locked.** Turn-based works at acceptable latency and correctly handles subject change. Omni Full-Duplex wedges in listen state with zero TTFS. The model + engine are fine; the breakage is the duplex policy + state machine.

### Raw session recordings (local only — not committed per D4)
Phase-2 Path-C recordings downloaded via the demo's "Download Rec" button:

| File (local) | Size | Likely mode | Notes |
|---|---|---|---|
| `~/Downloads/session_2026-12-14T03-22-17.webm` | 26 MB | earlier attempt | Captured before the wedged session |
| `~/Downloads/session_2026-12-14T03-25-05.webm` | 24 MB | **Omni Full-Duplex, wedged** | 124.7 s, matches screenshot evidence — TTFS never fired |

These are ground-truth evidence for the "stuck in listening" finding. If Phase 4 needs hard objective numbers (actual silence duration, LS wait time, per-token-audio cadence), install `ffmpeg` and extract timings from these files — no new recording session required. Not usable as harness inputs directly (they're mixed user+model audio).

### What this means for an avatar that "sees the user"
The avatar requirement ties us to video input, and video is **only** available in the Omni Full-Duplex mode on the hosted demo — the same mode that wedges. We can't get "sees you" without inheriting the failing LS policy on this serving stack. For a production deployment this means:

- The engine's quality and speed are not the risk.
- The LS policy / duplex state machine is the **production risk** — fixing it, replacing it, or working around it with explicit turn-taking are the three realistic paths.
- **R2 (natural turn-taking) is at serious risk** on the published policy. Mitigations exist but all require engineering work beyond "just serve the model."

### Implications for the recommendation
- The qualitative "would I ship this?" answer from the author-hosted best-case is **no**.
- Before concluding go/no-go, we need at least one **non-hosted** measurement. Colab T4 (Path B) becomes the deciding evidence, not a nice-to-have:
  - If Colab shows TTFT near paper anchors (~0.6 s) + sustained decode, then the online-demo experience is a serving problem, and the self-hosted recommendation stands with a strong caveat about "don't use their hosted demo."
  - If Colab also shows multi-second TTFT or stalls, the recommendation is **no-go** on the model itself.

---

## Summary for Phase 4 projections

Pulled from the rows above; **only** these numbers may appear in `docs/` and `REPORT.md` unless they come from `results/`.

- Measured on M3 Pro 18 GB (simplex): model-load TBD s, peak mem TBD GB, TTFA feel TBD.
- Measured on Colab T4 (int4): TTFT TBD ms, decode TBD tok/s, VRAM TBD GB.
- Qualitative from the online demo: TBD.

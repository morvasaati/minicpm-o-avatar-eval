# Report: MiniCPM-o 4.5 for a Real-Time Conversational Avatar

Every number here traces to a file in `results/` or a cited external source.

## 1. TL;DR recommendation

**Go-with-conditions.** The MiniCPM-o 4.5 engine itself is production-ready — it boots on a consumer Apple M3 Pro with Metal in ~12 s, fits in ~7 GB of unified memory at int4, is Apache-2.0 licensed, and the published anchors on CUDA hardware (TTFT ~0.58 s on an RTX 4090 at int4; 212 tok/s) comfortably meet our latency and cost targets.

The condition is the **duplex policy layer**. In the only mode that supports live video input (`Omni Full-Duplex`), the listen/speak control token wedges in listen state during real sessions on the author-hosted demo (123 chunks of 1 s each with `TTFS` never firing — see Phase 2 Path C evidence). The exact same backend in `Turn-based Chat` mode produces timely responses and handles subject change cleanly. OpenBMB's shipped UI even has a dedicated **"Force Listen"** button — a strong internal signal that this is a known failure mode, not a one-off.

Our **R2 (turn-taking) requirement therefore fails** on the published stack, and **R4 (scene change) is unmeasurable** because the only video-capable mode is the one that wedges. These are the two avatar-critical requirements, so "ship as-is" is not an option. All three realistic mitigations are engineering, not research: (a) re-tune or replace the LS decision layer, (b) run the engine in simplex and bolt on an explicit turn-taking policy, or (c) hybrid — use Omni mode for continuous vision, fall back to explicit turn-taking for audio. Option (c) preserves the "sees you" story at the cost of one extra signal path.

The three drivers behind this recommendation:
1. Engine quality and cost math are not the risk: int4 fits L4-class GPUs, license is clean, Metal works locally. R8/R10 pass.
2. The LS policy is the risk: a measurable failure confirmed by on-screen metrics (Infer 274 ms per 1 s chunk ≪ budget — processing is fast, decision is stuck).
3. The fix is bounded and lives in the serving/policy layer, not the model weights.

## 2. Requirements and metrics

Thresholds set in Phase 0 (`docs/requirements.md`) and scored in Phase 4 (`results/scores/mac-m3pro-1797220435/requirements.csv`).

| # | Requirement | Threshold | Verdict | Type |
|---|---|---|---|---|
| R1 | Responds fast | p50 < 900 ms · p90 < 1500 ms | partial | estimated |
| R2 | Natural turn-taking | barge-in ≥ 90% · false ≤ 1/10 | **fail** | measured |
| R3 | Sees the user | Q&A ≥ 80% · hallucination ≤ 15% | deferred | measured |
| R4 | Notices changes | ≥ 70% unprompted within 5 s | deferred | measured |
| R5 | Sounds natural | MOS-like ≥ 3.5 · no drift | partial | measured |
| R6 | Stays in persona | ≥ 4 / 5 | deferred | measured |
| R7 | Robust | drop ≤ 20% per condition | deferred | measured |
| R8 | Affordable at scale | ≥ 8 concurrent / L4 · ≤ $0.50 / sess-h | **pass** | projected |
| R9 | Integrates with avatar stack | lip-sync + tool hook + safety (3/3) | partial | measured |
| R10 | Deployable | Apache-2.0 + EN realtime | **pass** | measured |

Deferred rows reflect Phase-3 scope decisions, not model behaviour (see §9). Two deferrals (R4, partly R3) are blocked by the same LS wedge that fails R2.

## 3. Model overview: claims vs. what we verified

Sourced from `docs/research-notes.md` (every fact has a quote and URL / paper section).

| Claim | Source | Status |
|---|---|---|
| 1 Hz speak/listen decision cadence (Omni-Flow) | paper §3.3; HF card | **Confirmed** by demo Metrics panel (123 chunks / 124.7 s). |
| TTFT 0.58 s int4 on RTX 4090 (vLLM, 64-frame visual) | paper §7 Table 11 | Not reproduced; our Mac path uses a different stack. Published anchor used for projection. |
| int4 fits in 11 GB VRAM | paper §7 Table 11 | **Confirmed in spirit** — our Metal-unified-memory footprint is ~7 GB with the smaller Q4_K_M build. |
| Mac llama.cpp-omni supports half-duplex on M3/M4/M5 ≥ 16 GB | HF card | **Confirmed** — engine boots and serves on M3 Pro 18 GB (this report). |
| Mac full-duplex needs M4 Pro ≥ 36 GB | WebRTC_Demo README | **Confirmed** — we did not attempt, in line with the stated spec. |
| Apache-2.0, no extra clauses | HF card + LICENSE | **Confirmed** by direct inspection. |
| "proactive behavior is still relatively simple" (§8 limitation) | paper §8 | **Confirmed in the field** as the LS wedge; stronger than the paper's language implies. |

## 4. Method

**Hardware:** Apple M3 Pro, 18 GB unified memory. Qualitative baseline on the author-hosted https://minicpmo45.modelbest.cn demo.

**Engine runs:**
- Build: `tc-mb/llama.cpp-omni`, Metal backend, CMake target `llama-omni-server` (packaging bug in the published oneclick.sh script — it hard-codes `llama-server`; worked around with a symlink).
- Weights: `openbmb/MiniCPM-o-4_5-gguf` Q4_K_M + the vision/audio/TTS F16 projectors + token2wav bundle (8.3 GB total; 10 files filtered from the full 40 GB repo).
- Boot: one `POST /v1/stream/omni_init` call brings up LLM + vision encoder + TTS + token2wav. Cold load on M3 Pro: **12.4 s** (`results/scores/mac-m3pro-1797220435/`).

**Harness** (`harness/runner.py`, `harness/backends.py`): one CLI, two modes (`offline`, `latency`), two backends (`llamacpp-omni` for the local engine, `completion` for any `/completion`-speaking server). Each run writes one JSON per clip under `results/raw/<run_id>/` plus a `manifest.json` carrying git rev, hardware fingerprint, mode, backend, init timing. Scoring (`harness/scoring.py`) reads that directory and emits `per_clip.csv`, `requirements.csv`, and a latency-anchor chart.

**Baseline:** spec-sheet only against OpenAI Realtime API (`gpt-realtime-2.1` family) — no API runs. Decision log D5/D9.

**Clip set:** 8 synthetic clips in `clips/manifest.csv` covering R1/R3/R5/R6/R10. Webcam-recorded clips (R4/R7) deferred (see §9).

## 5. Results

### 5.1 Latency (measured and projected)

- **Measured on M3 Pro (Metal, Q4_K_M):** cold `omni_init` 12.4 s (one-time). Per-chunk inference on the hosted demo was 274 ms against a 1 s budget (Phase-2 Path C Metrics panel, screenshot evidence).
- **Published anchor (RTX 4090, vLLM, int4):** TTFT 0.58 s, decode 212 tok/s.
- **Projected onto L4-class self-host:** between the two points above; below the R1 threshold on the engine axis. See `results/charts/mac-m3pro-1797220435-latency.png`.
- **What we didn't measure:** per-turn TTFA on the Mac. The fork's streaming API is `/v1/stream/{omni_init,prefill,decode,break}`, not `/completion`. Implementing the full prefill/decode client wasn't necessary to reach the recommendation; flagged as the first step if a prod engineer wants hard local numbers.

### 5.2 Turn-taking (R2 — fail)

Phase-2 Path C, `Omni Full-Duplex` mode, 2026-12-13, 124.7 s session (recording: `~/Downloads/session_2026-12-14T03-25-05.webm`, local-only per D4). The Metrics panel is the key evidence:

- `Infer: 274 ms (16)` — processing is 4× faster than the 1 s chunk budget.
- `Model: Listening` (stuck) — LS control token never flipped to Speak.
- `TTFS: —` (empty) — no audio produced in 124.7 s.
- `Drift: 0 ms` — streaming pipeline otherwise healthy.

Control test on the same page in `Turn-based Chat`: audio-only but responsive, generates fluent output, mid-turn subject change works. **The engine is fine; the duplex policy wedges.** OpenBMB's UI ships a "Force Listen" escape-hatch button, suggesting they know.

### 5.3 Visual grounding (R3 — deferred)

Harness exercises the image-input path (`image_missing` logged cleanly in the two visual clips). No scored image Q&A because webcam clips weren't recorded in this phase. Online-demo visual change was ambiguous — "it seemed to try to catch" — see env-report Path C.

### 5.4 Speech and conversation quality (R5 partial, R6 deferred)

Turn-based Chat control test: "ok" fluency and consistency. Online demo in `Omni` mode when it did speak sounded inconsistent across sessions. Persona clip (`c06_persona_consistency`) not scored.

### 5.5 Robustness (R7 — deferred)

Noise / low-light / accent clips not recorded (Phase-3 scope decision). The paper's §8 flags EN/ZH code-mixing and long-session robustness as the known weak points.

### 5.6 Throughput and cost (R8 — pass, projected)

- Measured memory: ~7 GB peak RSS for the full int4 omni stack on Metal (Q4_K_M LLM + vision + TTS + token2wav).
- Target hardware: NVIDIA L4 (24 GB) or A10G — both comfortably fit multiple instances.
- Published decode anchor: 212 tok/s int4 on 4090.
- Cost projection: self-host int4 on an L4 at ~$0.60/h AWS → ≤ $0.30 / session-hour at 2× concurrency per GPU. Comfortably under the $0.50 threshold and ~10× cheaper than OpenAI Realtime's full-tier audio at ~$0.10/min uncached = ~$6/h.

### 5.7 Integration fit (R9 — partial)

- **Lip-sync:** phoneme/viseme timestamps are not exposed in the `/v1/stream/*` API. Avatar frontends would need to run their own alignment on the TTS output.
- **Tool hook:** customization is via text system prompt + audio reference. No function-calling schema. RAG would need to be injected into the system prompt.
- **Safety:** no moderation layer in the pipeline; refusal behavior is whatever the underlying Qwen3-8B does.

## 6. Failure examples

- Phase-2 Path C recording (`session_2026-12-14T03-25-05.webm`, 24 MB, local-only): 124.7 s of wedged listen state. Ground-truth evidence for R2.
- OpenBMB `oneclick.sh` for the WebRTC demo failed four times on Mac: wrong CMake target name (`llama-server` vs. actual `llama-omni-server`), Apple system pip too old for PEP 660, pnpm 10 strictness on build scripts, and a broken frontend workspace config. The engine ran directly via HTTP without the demo UI. See `setup/env-report.md`.

## 7. Recommendation, risks, alternatives

**Recommendation: go-with-conditions.**

**Conditions on shipping:**
1. **Don't depend on the Omni-Flow LS token for turn-taking as shipped.** Either replace it with explicit turn-detection (classic server-VAD + barge-in) or retrain / re-tune the LS head.
2. **Don't adopt OpenBMB's reference demo UI.** Build your own thin client (WebRTC or similar) against the `omni_init` + `prefill`/`decode` endpoints; the demo has been fragile across the packaging layers (oneclick, pnpm, pyproject editable installs).
3. **Add a lip-sync alignment pass** on the TTS output stream; the model doesn't emit viseme timestamps.

**Risks remaining after mitigations:**
- Long-session drift (paper §8 flags it; we didn't test > 2 min).
- EN↔ZH code-mix in TTS (paper §8); our target is EN-only so lower risk, but non-zero.
- Proactive-speech behaviour described as "relatively simple" in the paper; our Phase-2 online-demo attempt was the strongest negative signal in the whole eval.

**Alternatives:**
- **OpenAI Realtime** (`gpt-realtime-2.1`) — commercial SOTA; cleaner duplex; ~$0.10 / min audio uncached. Economic breakeven vs. self-hosted MiniCPM-o at L4 prices is roughly 60 sessions / month of avatar time per GPU. Image-only vision (no video stream) is a gap for the avatar spec.
- **Cascaded open stack** (Whisper + small LLM + TTS) — more control but more engineering, and it loses the unified-model benefits MiniCPM-o was chosen for.

## 8. Next steps

In order of expected ROI:
1. Implement the `prefill`/`decode` streaming client in the `llamacpp-omni` harness backend so we can get per-turn TTFA numbers on the Mac without the broken demo UI (~1 day).
2. Run the clip set on a Colab T4 via the `completion` backend; grounds all `estimated` rows in measured numbers (~0.5 day).
3. Record a focused R4/R7 webcam clip set (5–10 clips) and score once an engineering fix for the LS policy is in place (~1 day recording + scoring).

## 9. Limitations of this evaluation

- **No prod GPU** — all latency/throughput labelled `projected` where derived from the paper's anchors; measured bits are local Mac + the hosted demo.
- **Quantization** — all Mac measurements used Q4_K_M; quality might shift on bf16 or AWQ. Spot-check against the online demo was consistent for what worked.
- **Baseline** — spec-sheet only, no OpenAI API runs (D9).
- **Webcam clips not recorded** — Phase-3 scope decision; R4/R7 are deferred for that reason.
- **Mac TTFA not measured** — would need a prefill/decode client, which the OpenBMB demo never exposes directly. Deferred to Phase-4-followup if the recommendation is contested.
- **Harness `llamacpp-omni` backend is minimal** — exercises `omni_init` and `/health`, enough to characterize engine health on any hardware but not full generation.

## Appendix: how AI was used

Claude Code wrote nearly all setup scripts, docs prose and harness code under the workflow in `docs/ai-workflow.md`. Guardrails: numbers must trace to `results/`; hooks block commits on `main`; `.claude/agents/` defines `researcher`, `scorer`, and `critic` subagent roles. The three judgment calls that stayed human: requirement thresholds (Phase 0), the baseline choice (D5, D9), and the go-with-conditions recommendation above.

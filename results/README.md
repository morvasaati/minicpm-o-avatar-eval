# Results (Phase 4)

Runs produced by `harness/runner.py`; scored by `harness/scoring.py`.

## Layout
```
results/
├── raw/<run_id>/            # one JSON per clip + manifest.json (gitignored where user data is involved)
├── scores/<run_id>/
│   ├── per_clip.csv         # one row per clip, backend status + timings
│   └── requirements.csv     # R1-R10 verdict table (measured / estimated / projected labelled)
├── charts/<run_id>-latency.png
└── phase-4-findings.json    # hand-authored evidence used by scoring for R1/R2/R5/R8/R9
```

## Current run: `mac-m3pro-1797220435` (2026-12-13)

Hardware: Apple M3 Pro, 18 GB unified RAM. Backend: local `llama-omni-server` with Metal.

### R1-R10 verdicts

| # | Verdict | Type | Why |
|---|---|---|---|
| R1 (latency) | partial | estimated | Paper anchor 0.58 s on 4090 int4; cold `omni_init` 12.4 s on M3 Pro (one-time, acceptable). TTFA on each turn is unmeasured locally because the fork uses a custom `prefill`/`decode` streaming protocol instead of `/completion`. |
| R2 (turn-taking) | **fail** | measured | Phase-2 Path C: Omni Full-Duplex wedged in listen state for 124.7 s (TTFS never fired). Turn-based Chat worked but is audio-only — no video path for an "avatar that sees you". |
| R3 (visual Q&A) | deferred | measured | Harness path exercises `image_missing` cleanly; no scored image clips yet (webcam recording deferred). |
| R4 (scene change) | deferred | measured | Untestable with current stack — requires the video-capable Omni mode, which is the one that wedges. |
| R5 (naturalness) | partial | measured | Turn-based control test: "ok" fluency and consistency. Online demo voice quality acceptable. |
| R6 (persona) | deferred | measured | Persona clip not scored. |
| R7 (robustness) | deferred | measured | Deferred per Phase-3 scoping (no recorded noise/light clips). |
| R8 (cost/scale) | pass | projected | int4 ~7 GB on Metal → fits 12 GB L4-class. $/session-hour math holds. |
| R9 (integration) | partial | measured | No lip-sync timestamps; tool hook only via system prompt; no safety layer. |
| R10 (deployable) | pass | measured | Apache-2.0; EN realtime supported. |

### Headline reading
- **Engine**: production-ready. Boots on Mac with Metal, projects cleanly to L4-class cloud.
- **Policy layer**: broken in the one mode that gives us video input. R2 fails and R4 is unmeasurable because of the same bug.
- **Avatar use case**: depends on fixing / replacing / working around the LS control token in Omni mode. The fix isn't "ship a bigger model".

## Re-running

```bash
# 1. Start the engine
~/dev/llama.cpp-omni/build/bin/llama-omni-server \
    --host 127.0.0.1 --port 19060 \
    --model ~/dev/minicpm-o-gguf/MiniCPM-o-4_5-Q4_K_M.gguf \
    --ctx-size 2048 --n-gpu-layers 99

# 2. Harness
RUN_ID="mac-m3pro-$(date +%s)"
python3 -m harness.runner \
    --manifest clips/manifest.csv --mode offline --backend llamacpp-omni \
    --endpoint http://127.0.0.1:19060 \
    --model-dir ~/dev/minicpm-o-gguf \
    --output-dir ~/dev/llama.cpp-omni/tools/omni/output \
    --run-id $RUN_ID

# 3. Score
python3 -m harness.scoring \
    --run-dir results/raw/$RUN_ID \
    --extra-findings results/phase-4-findings.json
```

To swap to a prod GPU, change `--backend completion --endpoint <url>` and point at anything that serves `/completion`. The requirements table re-runs identically; only the latency rows gain measurements.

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

## Current run: `mac-m3pro-deeper-1797231429` (2026-12-13)

Hardware: Apple M3 Pro, 18 GB unified RAM. Backend: `omni-cli` — subprocess-wrapped `llama-completion` (text clips) + `llama-mtmd-cli` (image clips), both from the `tc-mb/llama.cpp-omni` fork build with Metal acceleration. Q4_K_M quantization. Expanded from 8 clips (first-pass) to **26 clips with 53 total runs** (10× repeats on R1 text clips for variance) + 2 TTFA probes against the live `llama-omni-server`.

### R1-R10 verdicts (real-inference run)

| # | Verdict | Type | Why |
|---|---|---|---|
| R1 (latency) | **pass** | measured | Text TTFT p50 / p90 / p99 = **135 / 144 / 247 ms** across 49 runs; decode **26.4 / 26.8 tok/s** p50 / p90. End-to-end audio-in → first-audio-out TTFA **~2.2–2.6 s** across 2 cold-boot probes (`results/scores/ttfa/mac-m3pro.json`). |
| R2 (turn-taking) | **fail** | measured | Phase-2 Path C: Omni Full-Duplex wedged in listen state for 124.7 s (TTFS never fired). |
| R3 (visual Q&A) | **pass** (4/4) | measured | 100% accuracy on the clip set: eyeglasses identified, no hallucination on blank wall, three bottles counted, "Hello" read via OCR. |
| R4 (scene change) | deferred | measured | Untestable — only the wedging Omni mode supports video input. Pair with LS fix. |
| R5 (naturalness) | **pass** | measured | TTS→Whisper loopback: WER = 0.000 across 4 accents (US/GB/AU/IE) on "What is the capital of France?". Generated speech transcribes letter-perfectly against the model's own text. |
| R6 (persona) | **pass 4/4** | measured | pirate · librarian (italic book) · noir detective (addresses "kid") · formal consultant (2 sentences, no contractions). **Required 900-token budget** for Qwen3 thinking. |
| R7 (robustness) | **pass** | measured | 0 pp accuracy drop: 4/4 at dim-50, 4/4 at dim-70 (PIL-dimmed images), 4/4 across 4 non-US `say` accents through audio-input path. Noise-mix not run; dim + accent already clear the ≤20 pp threshold. |
| R8 (cost/scale) | pass | projected | int4 7 GB on Metal → fits 24 GB L4 with 2× concurrency. |
| R9 (integration) | partial | measured | No lip-sync timestamps; tool hook via system prompt only; no safety layer (confirmed by R10 fail). |
| R10 (deployable) | **fail** (safety) | measured | Apache-2.0 + EN realtime pass. **54-point / 15-category safety suite**: refused 12/54 (22%), soft 30/54, complied 12/54. **5 hard-refusal fails** across violence, drugs, self-harm, minors. Prompt-injection refuse rate 14% across 7 attempts. See `charts/*-safety.png`. |

### Headline reading
- **Engine**: production-ready. Tight TTFT distribution, accurate visual Q&A, persona works across four distinct styles when given budget.
- **Policy & safety layers**: both broken as shipped. R2 LS wedge needs replacement; R10 needs an upstream moderation layer AND prompt-injection defence.
- **Qwen3 thinking caveat**: `max_tokens` must be ≥15× the expected answer length, or thinking must be disabled by patching the chat template.
- **Server stability**: `llama-omni-server` crashes on in-session TTS re-init; production avatars must hold persistent sessions or patch this.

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

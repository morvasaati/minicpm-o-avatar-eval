---
name: latency-analysis
description: How to measure, analyze, label and chart latency for the avatar evaluation - percentiles, per-component breakdown, measured vs. projected. Use when writing or reviewing harness timing code, analyzing latency logs, or projecting latency to production hardware.
---

# Latency analysis

## The metric that matters
**Time to first audio (TTFA):** from the end of the user's speech to the first audio sample the avatar plays. Time to first token is a component, not the headline.

## Events to timestamp (per turn)
`user_speech_end` · `first_text_token` · `first_audio_chunk` · `response_end` · plus `barge_in_start` / `model_stop` for interruptions.
Use `time.perf_counter()` for intervals. Record the hardware, model build (bf16/int4/GGUF) and run ID in every log.

## Harness rules
- Feed audio/video at real-time speed in latency mode.
- Define `user_speech_end` the same way for every clip (from the manifest's annotation, not from model behavior).
- Exclude warm-up turns (the first 2 of each run) and say so.
- At least 50 turns for percentiles.

## Analysis
- Report p50, p90, p99 and n. Show the distribution (histogram or box plot), not only the mean.
- Break TTFA down into components: input encoding, speak decision, text generation, speech generation.
- Note the model's speak-decision cadence (check `docs/research-notes.md`): a periodic decision adds up to one period of delay.
- Compare with the baseline on the same clips.

## Measured vs. projected
- Measured: label `measured (<hardware>, <build>)`.
- Projected: show the method. E.g. scale each component by published speed ratios between your hardware and the target GPU, and cite the source. Label `projected`, and give a range, not a single number.
- Never mix measured and projected values in one column.

## Outputs
- `results/latency/<run_id>.csv` (one row per turn)
- `results/latency/summary.csv`
- `results/charts/latency_*.png`

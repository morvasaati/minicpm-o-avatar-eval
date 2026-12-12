# Test Harness (Phase 3)

Feeds test clips to a system (MiniCPM-o or the baseline) and logs every output with timestamps.

## Two modes, one codebase
- **Offline quality mode** (`offline_quality.py`): feeds clips without real-time pacing. Runs on any hardware. Used for visual grounding, conversation quality and robustness.
- **Latency mode** (`latency.py`): feeds audio/video at real-time speed and timestamps events. Every result is tagged with hardware and build. One command to rerun on a production GPU.

Shared code goes in `common/` (clip loading, pacing, timestamping, JSON logging).

## Log format
One JSON file per clip in `results/raw/<run_id>/<clip_id>.json`, including: system, build, hardware, run_id, events with `perf_counter` timestamps, transcript, model text, audio output path, frame paths.

See `.claude/skills/latency-analysis/SKILL.md` for timing rules.

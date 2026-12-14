# Test Harness (Phase 3)

Feeds test clips to any MiniCPM-o-compatible backend and logs every output with timestamps.

## Modes, one codebase
- **`offline`**: feeds clips without real-time pacing. Fastest path; used for correctness/quality rubrics.
- **`latency`**: paces the clip's declared `user_speech_end_s` in wall-clock time, then measures call wall-time. Rerunnable one-command on a prod GPU.

## Backends
- **`llamacpp-omni`** — targets a running `llama-omni-server` (the fork OpenBMB ships for the WebRTC demo). On `init`, calls `/v1/stream/omni_init` once to force model-load + Metal/CUDA warmup; per-clip it currently probes `/health` (minimum viable surface — full `prefill`/`decode` streaming client is Phase-4 work).
- **`completion`** — talks to any llama.cpp-style `/completion` endpoint (standard llama-server, or a Colab notebook wrapping HF Transformers behind a trivial HTTP server).

## Run

```bash
# Mac local (requires llama-omni-server running on :19060, model dir on disk)
python3 -m harness.runner \
  --manifest clips/manifest.csv \
  --mode offline \
  --backend llamacpp-omni \
  --endpoint http://127.0.0.1:19060 \
  --model-dir ~/dev/minicpm-o-gguf \
  --output-dir ~/dev/llama.cpp-omni/tools/omni/output \
  --run-id mac-simplex-$(date +%s)

# Colab or any /completion endpoint
python3 -m harness.runner \
  --manifest clips/manifest.csv \
  --mode latency \
  --backend completion \
  --endpoint http://localhost:8080 \
  --run-id colab-t4-$(date +%s)
```

## Output

Per run, under `results/raw/<run_id>/`:
- `manifest.json` — run metadata (git rev, hardware, mode, backend, init time, clip count).
- `<clip_id>.json` for each clip: the clip row, per-event timestamps, backend result (status, http code, first-byte, total wall time, decoded tokens, raw response).

The JSON schema is stable across backends and modes; Phase-4 rubric scoring reads from these files.

## Tests
```bash
python3 -m pytest tests/test_harness.py -v
```

## Known limits (deferred)
- `llamacpp-omni` backend doesn't yet drive the `prefill`/`decode` streaming protocol end-to-end — only `omni_init` and `/health`. Phase 4 will extend if TTFA measurement is needed on the Mac path.
- Image files referenced in `clips/manifest.csv` (`clips/images/*.jpg`) are not checked in. A missing image is logged as `status=image_missing` rather than crashing, so the batch completes and Phase 4 can count the gap.

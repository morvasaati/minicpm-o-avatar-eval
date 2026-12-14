# Demo (Phase 5)

This phase was scoped down to a local-only evidence pack rather than a bespoke prototype. The reasons map to the Phase-4 findings:

- The Mac can only run **simplex** (half-duplex speech), per the OpenBMB WebRTC_Demo spec sheet. The `Omni Full-Duplex` mode (the one with live video — the avatar's whole premise) needs an M4 Pro ≥ 36 GB and is architecturally ruled out on our M3 Pro 18 GB.
- The packaged frontend (Vue + Vite + LiveKit) failed to build on Mac through four `oneclick.sh` attempts across multiple packaging bugs; see `setup/env-report.md` for the full chain.
- The hosted demo at https://minicpmo45.modelbest.cn worked in `Turn-based Chat` mode but wedged in `Omni Full-Duplex`.

Rather than build a prototype on a stack we would recommend not using (see REPORT §7), the "demo" is the evidence we collected while actually using the model.

## Recorded sessions (local only — not committed per D4)

Downloaded via the hosted demo's "Download Rec" button:

| File (local) | Mode | Duration | What it shows |
|---|---|---|---|
| `~/Downloads/session_2026-12-14T03-22-17.webm` | Omni Full-Duplex | ~2 min | Earlier attempt before the wedge |
| `~/Downloads/session_2026-12-14T03-25-05.webm` | Omni Full-Duplex | 124.7 s | **The wedged session.** Matches the Metrics-panel screenshot in `setup/env-report.md` — `Infer 274 ms per 1 s chunk` (engine fast), `Model: Listening` (stuck), `TTFS: —` (never spoke). This is the R2 ground-truth evidence. |

These sit on disk because they contain the operator's face and voice (D4). To extract objective timing from them, install `ffmpeg` and measure silence runs / speech-start timestamps against the file timeline.

## Local engine run (reproducible, no video)

Everything the harness needs for the measurement path:

```bash
# Prerequisites: ~/dev/llama.cpp-omni built with llama-omni-server target; ~/dev/minicpm-o-gguf/ populated (8.3 GB).
# See setup/mac.md for the exact clone + build + download commands (and the four Mac packaging gotchas worked around there).

~/dev/llama.cpp-omni/build/bin/llama-omni-server \
  --host 127.0.0.1 --port 19060 \
  --model ~/dev/minicpm-o-gguf/MiniCPM-o-4_5-Q4_K_M.gguf \
  --ctx-size 2048 --n-gpu-layers 99 &

# Boot the model (cold ~12 s on M3 Pro):
curl -X POST http://127.0.0.1:19060/v1/stream/omni_init \
  -H "Content-Type: application/json" \
  -d '{"media_type":2,"use_tts":true,"duplex_mode":false,"model_dir":"'$HOME'/dev/minicpm-o-gguf","tts_bin_dir":"'$HOME'/dev/minicpm-o-gguf/tts","tts_gpu_layers":100,"token2wav_device":"gpu:0","output_dir":"'$HOME'/dev/llama.cpp-omni/tools/omni/output","language":"en","vision_backend":"metal"}'

# Then the harness:
python3 -m harness.runner \
  --manifest clips/manifest.csv --mode offline --backend llamacpp-omni \
  --endpoint http://127.0.0.1:19060 \
  --model-dir ~/dev/minicpm-o-gguf \
  --output-dir ~/dev/llama.cpp-omni/tools/omni/output \
  --run-id mac-m3pro-$(date +%s)
```

That's enough to repeat the Phase-4 measurement (cold boot ~12 s, 6/8 clips OK, 2 image-missing by design).

## If the recommendation is accepted

The Phase-4 follow-ups (REPORT §8) list what a prototype demo would actually need: a thin WebRTC client against our own `omni_init` + `prefill` / `decode` endpoints, with an explicit turn-taking policy instead of the wedging LS token.

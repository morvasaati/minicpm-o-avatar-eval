# Setup (Phase 2)

How to run MiniCPM-o 4.5 without a dedicated GPU. Record the hardware for every run.

| Environment | Build | Use for |
|---|---|---|
| Google Colab / Kaggle (T4, 16GB) | int4 | Scripted batch tests, offline quality mode, latency on T4 |
| Apple Silicon Mac | llama.cpp-omni (GGUF) | Local half/full-duplex runs, live demo |
| Official online demo | — | Qualitative checks, quantization spot-checks |
| CPU-only | GGUF | Offline answer quality only (too slow for real time) |

## Files (added in Phase 2)
- `colab_minicpm_o.ipynb`: install, load int4, run duplex/streaming inference on a sample clip
- `mac_llamacpp_omni.md`: steps for llama.cpp-omni and the WebRTC demo
- `setup_issues.md`: every snag hit during setup (integration friction is a finding)

## Running the latency harness on a real GPU
_TBD: one command, documented here, so reviewers can confirm the projected numbers._

# Mac path: llama.cpp-omni simplex on M3 Pro 18 GB

**Target:** boot MiniCPM-o 4.5 in simplex (half-duplex speech) mode via OpenBMB's `oneclick.sh` script. This path builds `llama.cpp-omni` with Metal acceleration locally and downloads the GGUF weights (~8.3 GB).

**Why not duplex:** per the WebRTC_Demo README, full-duplex needs M4 Pro ≥ 36 GB and explicitly rules out M1/M2/M3 for bandwidth and compute. We document the duplex-attempt failure mode as a finding, not a defect to fix.

## 0. One-time prerequisites

Each command either does nothing (if already installed) or installs cleanly. Safe to re-run.

```bash
# Xcode command-line tools (compiler for llama.cpp-omni). Interactive dialog the first time.
xcode-select --install 2>/dev/null; xcode-select -p

# CMake, Node, pnpm. oneclick.sh will install if missing, but doing it up front avoids a mid-run prompt.
brew install cmake node pnpm

# Python is fine on system python3; a venv is optional.
python3 --version   # expect 3.10 or newer
```

## 1. Clone the WebRTC_Demo (which carries oneclick.sh)

The cookbook repo has lots of demos; sparse-checkout just the one we need.

```bash
mkdir -p ~/dev && cd ~/dev
git clone --filter=blob:none --no-checkout https://github.com/OpenSQZ/MiniCPM-V-CookBook.git
cd MiniCPM-V-CookBook
git sparse-checkout init --cone
git sparse-checkout set demo/web_demo/WebRTC_Demo
git checkout main
cd demo/web_demo/WebRTC_Demo
```

## 2. Download the GGUF weight set (~8.3 GB)

`oneclick.sh` will auto-download, but doing it in advance with `huggingface-cli` gives us a progress bar and a resume point if the network drops.

```bash
# One-time: install the HF CLI into your user site-packages.
python3 -m pip install --user "huggingface_hub[cli]"
export PATH="$HOME/Library/Python/$(python3 -c 'import sys; print(f\"{sys.version_info.major}.{sys.version_info.minor}\")')/bin:$PATH"

# Authenticate from .env in the eval repo.
set -a; source /Users/morvasaati/minicpm-o-avatar-eval/.env; set +a
huggingface-cli login --token "$HF_TOKEN" --add-to-git-credential

# Pull the whole GGUF repo (Q4_K_M + vision/audio/tts + token2wav)
mkdir -p ~/dev/minicpm-o-gguf
huggingface-cli download openbmb/MiniCPM-o-4_5-gguf --local-dir ~/dev/minicpm-o-gguf
```

Expected final layout (matches `oneclick.sh`'s expectations):

```
~/dev/minicpm-o-gguf/
├── MiniCPM-o-4_5-Q4_K_M.gguf        # LLM (~5 GB)
├── audio/MiniCPM-o-4_5-audio-F16.gguf
├── vision/MiniCPM-o-4_5-vision-F16.gguf
├── tts/MiniCPM-o-4_5-tts-F16.gguf
├── tts/MiniCPM-o-4_5-projector-F16.gguf
└── token2wav-gguf/{encoder,flow_matching,flow_extra,hifigan2,prompt_cache}.gguf
```

## 3. Build the C++ inference server (one-time)

The CMake target is **`llama-omni-server`** (not `llama-server`).

```bash
cd ~/dev/llama.cpp-omni
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --target llama-omni-server -j
ls -lh build/bin/llama-omni-server   # expect a small (~1 MB) executable
```

Metal acceleration is on by default on macOS; no flag needed.

## 4. Run the oneclick script in SIMPLEX mode

Three env-var overrides matter here:

- `CPP_MODE=simplex` — the default is `duplex`, which the M3 Pro can't sustain. Must override.
- `VISION_BACKEND=metal` — the default on Darwin is `coreml`, which requires an extra `coreml_minicpmo45_vit_all_f16.mlmodelc` file we didn't download. Metal (GPU) works with the F16 GGUF we already have.
- `LLAMACPP_ROOT` and `MODEL_DIR` — point to where we actually put things.

```bash
cd ~/dev/MiniCPM-V-CookBook/demo/web_demo/WebRTC_Demo

PYTHON_CMD=$(which python3) \
CPP_MODE=simplex \
VISION_BACKEND=metal \
LLAMACPP_ROOT=~/dev/llama.cpp-omni \
MODEL_DIR=~/dev/minicpm-o-gguf \
bash oneclick.sh start
```

First run installs livekit-server + sets up pnpm deps (~3–5 min). Subsequent runs skip these.

When it says ready, open **https://localhost:8088** in Safari or Chrome and grant webcam+mic permission.

## 4. Record results in the env-report

Fill in [`env-report.md`](./env-report.md) as the simplex run proceeds:
- Build time for `llama-server` (seconds).
- First-run model-load time (seconds).
- Peak unified-memory usage during a 2-minute conversation (Activity Monitor → Memory tab).
- Any errors or warnings in `bash oneclick.sh logs`.

## 5. Attempt duplex (expected to fail)

Change `CPP_MODE=simplex` to `CPP_MODE=duplex` and rerun. Capture:
- Whether it refuses to start, or starts but can't sustain RTF < 1.0.
- Which log file flagged the issue (`oneclick.sh logs`).

Paste those into env-report under "Duplex attempt — failure mode". A clean "won't start" or "won't sustain" with a quoted error is more useful than a long debug session.

## 6. Shutdown

```bash
cd ~/dev/MiniCPM-V-CookBook/demo/web_demo/WebRTC_Demo
bash oneclick.sh stop
```

## Troubleshooting (common snags)

- **`cmake not found`** → `brew install cmake`. Re-run oneclick.
- **`pnpm not found`** → `brew install pnpm`. Re-run oneclick.
- **`Metal not available`** → check `xcode-select -p` prints a path; if not, run `xcode-select --install` and reboot the shell.
- **Port 8021 occupied** → macOS system services take it sometimes. oneclick.sh defaults to port 8025 to avoid this; if the frontend is still waiting on 8021 after 2 min, see `oneclick.md` in the demo repo for port overrides.
- **`llama-server` segfaults** → check available RAM; close browser tabs and IDEs. 18 GB is tight for simplex.
- **GGUF file checksum mismatch** → the README explicitly warns that GGUF files were updated and old copies break. Delete `~/dev/minicpm-o-gguf` and re-pull.

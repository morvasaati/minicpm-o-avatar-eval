# Research Notes (Phase 1)

Sourced facts about MiniCPM-o 4.5 and the OpenAI Realtime baseline, gathered from
cached references and live docs on 2026-12-11.

Format: **fact** — "short supporting quote" — source (paper §, repo file, or URL).

---

## Model card and repo

**Identity.** openbmb/MiniCPM-o-4_5 on Hugging Face; code at github.com/OpenBMB/MiniCPM-o. Cache fetched 2026-12-11.

- **9B end-to-end omnimodal model** — "a 9B end-to-end omnimodal model" — [github README](https://github.com/OpenBMB/MiniCPM-o)
- **Component stack** — "based on SigLip2, Whisper-medium, CosyVoice2, and Qwen3-8B" — [HF model card](https://huggingface.co/openbmb/MiniCPM-o-4_5)
- **Dense connection** — "modality encoders/decoders and LLM are densely connected via hidden states" — HF card
- **Full-duplex via interleaved tokens** — "models text and speech tokens in an interleaved fashion" — HF card
- **TDM with ms-level sync** — "sync all the input and output streams on timeline in milliseconds" — HF card
- **Proactive decision at 1 Hz** — "decides at a frequency of 1Hz to speak or not" — HF card
- **Video input up to 10 fps** — "high-FPS videos (up to 10fps) in any aspect ratio" — HF card
- **Realtime speech is bilingual** — "bilingual real-time speech conversation ... in English and Chinese" — HF card
- **Text multilingual** — "multilingual capabilities on more than 30 languages" — HF card
- **Voice cloning via reference clip** — "voice cloning and role play via a simple reference audio clip" — HF card
- **No named voice presets** — not found in card; voices are controlled only by reference audio.
- **System-prompt + audio-prompt split** — "text system prompt, and a new audio system prompt to determine the assistant voice" — HF card
- **Published TTFT bf16** — "bf16 … 154.3 tokens/s … 0.6s TTFT … 19.0 GB" — HF card
- **Published TTFT int4** — "int4 … 212.3 tokens/s … 0.6s TTFT … 11.0 GB" — HF card
- **Realtime web demo bf16 needs 28 GB** — "Nvidia GPU with at least 28GB GPU memory" — HF card
- **Mac half-duplex path** — "Apple M3/M4/M5 chip with at least 16GB RAM" — HF card (llama.cpp-omni)
- **Mac full-duplex path** — "Apple M4 Max chip with at least 24GB RAM" — HF card (llama.cpp-omni)
- **Supported frameworks** — "vLLM, SGLang, llama.cpp and Ollama" — HF card
- **Transformers version pinned** — "transformers==4.51.0 is installed, as other versions may have compatibility issues" — HF card
- **Online demo** — https://minicpmo45.modelbest.cn — HF card / GH README
- **License: Apache-2.0 only** — "license: apache-2.0" (card frontmatter) + "open-sourced under the Apache-2.0 license" (body) — HF card
- **No additional OpenBMB user-agreement clause** — not found in either cached source.
- **Known limitations section** — not found in the cached model card body (README links `docs/minicpm_o4dot5_en.md#limitations`, which was not in cache).
- **GH README lead is MiniCPM-V 4.7, not 4.5** — the README's top section and variant table are for the sibling MiniCPM-V family; all 4.5-specific facts above come from the HF card.

---

## Paper

**Identity.** "MiniCPM-o 4.5: Towards Real-Time Full-Duplex Omni-Modal Interaction" · arXiv:2604.27393 · submitted 30 Apr 2026 · 10-page body. PDF cached locally.

### Duplex mechanism
- **Framework "Omni-Flow"** — "a unified streaming framework that aligns omni-modal inputs and outputs" — §1
- **Time-division multiplexing** — "Omni-Flow partitions the continuous interaction into fine-grained time windows of duration t" — §3
- **Chunk size = 1.0 s** — "a chunk size of 1.0 s provides the best balance" — §3.3
- **Short chunks degrade** — "When chunks become too short … substantial degradation" (<0.2 s) — §3.3
- **Binary listen/speak control token (LS)** — "the model first predicts a binary listen/speak control token before content generation" — §3.3
- **LS beats shared-space LT** — "LS outperforms LT, indicating that deciding whether to speak should be decoupled" — §3.3
- **Explicit chunk boundaries win in ablations** — "Explicitly marking the boundary between groups performs better" — §3.3
- **Removes external VAD** — "it naturally supports proactive behavior and reduces the reliance on external VAD modules" — §3.2
- **Backbone text rate ~3–4 Hz** — "it requires just 3-4 decoding steps per second" — §2
- **TAIL interleaving with look-ahead** — "the speech tokens of the last few text tokens in chunk k are deferred to chunk k + 1" — §3.4

### Video input
- **448×448 max streaming, 2240×2240 otherwise** — "max resolution of 448×448 for the full-duplex streaming mode and otherwise 2240×2240" — §2
- **Training FPS 1–5** — "sampling the frame rate uniformly from 1–5 FPS" — §5.3
- **Training resolution 0.2–0.4 MP** — "randomly setting the maximum frame resolution to 0.2–0.4 megapixels" — §5.3
- **SigLIP ViT (0.4B) + LLaVA-UHD** — "LLaVA-UHD image partitioning strategy to encode any aspect high-resolution images" — §2
- **16× token compression via resampler** — "compressed into 64 tokens by the resampler module … 16× token compression" — §2

### Audio input
- **Whisper Medium (0.3B) streaming** — "A Whisper Medium encoder (0.3B) encodes input audio in a chunk-based streaming fashion" — §2
- **50 → 10 tokens/s via 5× MLP compression** — "producing 50 feature tokens per second … resulting in 10 audio tokens per second" — §2

### Latency anchors
- **TTFT 0.59 s bf16 (vLLM, RTX 4090, 64-frame visual)** — "MiniCPM-o 4.5 BF16 … First-token Latency … 0.59" — §7 Table 11
- **TTFT 0.58 s int4 (same setup)** — "MiniCPM-o 4.5 INT4 … 0.58" — §7 Table 11
- **Decode 154.3 tok/s bf16 / 212.3 tok/s int4** — Table 11 — §7
- **llama.cpp-omni int4 RTF 0.21 on RTX 4090, 0.20 on DGX Spark** — Table 12 — §7
- **PyTorch bf16 OOMs on 4090; INT4 RTF 1.26 (not realtime)** — Table 12 — §7
- **Time-to-first-audio** — not found in paper (only text TTFT reported).

### Hardware
- **<12 GB RAM edge target** — "run efficiently on edge devices with less than 12GB RAM" — §1, §8
- **Cross-OS claim** — "compatibility across different operating systems, including macOS, Windows, and Linux" — §7
- **Named Apple Silicon SKU / Metal / MLX backend** — not found in paper.

### Languages
- **Realtime speech evaluated in EN + ZH only** — SeedTTS Test-ZH/EN — §6.3
- **ASR benchmarked EN + ZH** — §6.3
- **Other realtime-speech languages** — not found in paper.

### Limitations (paper §8)
- **Long-session robustness unclear** — "foundation capability and robustness in long, dynamic real-world streaming interactions still require further improvement" — §8
- **EN/ZH mispronunciation and code-mixing** — "mispronunciation or unintended mixing between English and Chinese" — §8
- **Web-demo latency under weak network** — "increased latency or missing output fragments under unstable network conditions" — §8
- **Proactive behavior is primitive** — "the model's proactive behavior is still relatively simple" — §8
- **TAIL sacrifices English WER** — "it slightly sacrifices recognition accuracy, especially on English WER" — §6.6

### Internal notes / conflicts
- INT4 memory = 11 GB with vLLM (Table 11) vs. 14 GB with PyTorch (Table 12) on the same 4090 — not a contradiction, but the quoted "int4 = 11 GB" is stack-specific.

---

## Baseline (OpenAI Realtime API — docs only, no API runs per D9)

**Identity.** `gpt-realtime-2.1` (GA) and `gpt-realtime-2.1-mini`; `gpt-realtime` / `gpt-realtime-2025-08-28` is Deprecated. Docs fetched 2026-12-11.

### Capabilities
- **Modalities** — "Input: text, audio, image" and "Output: text, audio" — [models/gpt-realtime-2.1](https://developers.openai.com/api/docs/models/gpt-realtime-2.1)
- **No native video stream** — "Native video streaming is a separate capability; we don't have a release timeline to share." — [community thread](https://community.openai.com/t/when-will-gpt-realtime-2-1-with-live-video-input-be-released-in-the-api/1392430/3)
- **Image attach per message** — "Attach images as `input_image` content parts with `image_url` using data URL format" — [realtime-conversations](https://developers.openai.com/api/docs/guides/realtime-conversations)
- **Context 128K, max output 32K** — models/gpt-realtime-2.1
- **Max session 60 min** — "Maximum session length is 60 minutes." — realtime-conversations

### Turn-taking
- **Server VAD on by default** — "voice activity detection (VAD) enabled … respond automatically." — realtime-conversations
- **Barge-in truncation (WebRTC/SIP)** — "Server automatically truncates unplayed audio when user interrupts" — realtime-conversations
- **Barge-in (WebSocket)** — client sends `conversation.item.truncate` with `audio_end_ms` — realtime-conversations

### Instructions, tools, persona
- **Instructions via `session.instructions`** — mutable mid-session — realtime-conversations
- **Voice locked after first audio** — "Most session properties can be updated at any time, except … voice … after the model has responded with audio once." — realtime-conversations
- **Function calling** — "The API supports function calling … triggering actions or pulling in new context." — [intro blog](https://openai.com/index/introducing-the-realtime-api/)
- **MCP support** — "enable MCP support in a Realtime API session by passing the URL of a remote MCP server" — [GPT-realtime blog](https://openai.com/index/introducing-gpt-realtime/)
- **Safety ID required** — `OpenAI-Safety-Identifier` header — [realtime guide](https://developers.openai.com/api/docs/guides/realtime)

### Pricing (fetched 2026-12-11, per 1M tokens)
- **gpt-realtime-2.1** — audio in $32 (cached $0.40) · audio out $64 · text in $4 (cached $0.40) · text out $24 · image in $5 (cached $0.50) — models/gpt-realtime-2.1
- **gpt-realtime-2.1-mini** — audio in $10 (cached $0.30) · audio out $20 · text in $0.60 (cached $0.06) · text out $2.40 · image in $0.80 (cached $0.08) — models/gpt-realtime-2.1-mini
- **Legacy 2024 figures ($0.06 in / $0.24 out per minute)** still appear in the intro blog — superseded, ignore for 2026 projections.

### Latency, limits, data
- **Stated latency** — not found in official docs.
- **Concurrent-session caps** — not found on official rate-limits page. Third-party reports Build 50 / Launch 300 / Grow 500 concurrent sessions ([forasoft blog](https://www.forasoft.com/blog/article/openai-realtime-api-pricing)) — unofficial anchor only.
- **No-training default** — "By default, data from … the API Platform (after March 1, 2023) isn't used for training" — [enterprise privacy](https://openai.com/enterprise-privacy/)
- **30-day retention default** — same source
- **ZDR gated** — "request zero data retention (ZDR) for eligible endpoints if you have a qualifying use-case" — same source

---

## Reference numbers for Phase 4 projections

Published anchors only. Every measurement in `results/` later will be compared against these.

### MiniCPM-o 4.5 anchors
| Anchor | Value | Setup | Source |
|---|---|---|---|
| TTFT bf16 | 0.59 s | RTX 4090 · vLLM · 64-frame visual | paper §7 Table 11 |
| TTFT int4 | 0.58 s | RTX 4090 · vLLM · 64-frame visual | paper §7 Table 11 |
| TTFA (time-to-first-audio) | not found | — | — |
| Decode bf16 | 154.3 tok/s | RTX 4090 · vLLM | paper §7 Table 11 · HF card |
| Decode int4 | 212.3 tok/s | RTX 4090 · vLLM | paper §7 Table 11 · HF card |
| Memory bf16 | 19 GB / 28 GB | vLLM bench / realtime web demo | paper §7 Table 11 · HF card |
| Memory int4 | 11 GB | vLLM / llama.cpp-omni | paper §7 Table 11 · HF card |
| RTF int4 llama.cpp-omni | 0.21 / 0.20 | RTX 4090 / DGX Spark | paper §7 Table 12 |
| Mac half-duplex | M3/M4/M5 ≥ 16 GB RAM | llama.cpp-omni | HF card |
| Mac full-duplex | M4 Max ≥ 24 GB RAM | llama.cpp-omni | HF card |
| Speak/listen decision rate | 1 Hz | Omni-Flow | HF card / paper §3.3 |
| Video input | up to 10 fps · 448×448 streaming | — | HF card / paper §2 |

### OpenAI Realtime anchors (fetched 2026-12-11)
| Anchor | Value | Source |
|---|---|---|
| Full-tier audio in | $32 / 1M tokens | models/gpt-realtime-2.1 |
| Full-tier audio out | $64 / 1M tokens | " |
| Full-tier image in | $5 / 1M tokens | " |
| Full-tier derived $/min audio | ~$0.10 uncached | derived |
| Mini-tier audio in / out | $10 / $20 / 1M tokens | models/gpt-realtime-2.1-mini |
| Mini-tier derived $/min audio | ~$0.03 uncached | derived |
| Stated latency | not found | docs |
| Session cap | 60 min | realtime-conversations |
| Context / output cap | 128K / 32K | models/gpt-realtime-2.1 |

---

## Implications flagged for later phases

1. **Local hardware gap (M3 Pro 18 GB).** HF card lists M3/M4/M5 ≥ 16 GB for *half-duplex* and M4 Max ≥ 24 GB for *full-duplex* on llama.cpp-omni. An M3 Pro 18 GB sits in the gray zone — above half-duplex min, below full-duplex min. Phase 2 must test whether full-duplex actually works on this machine; if not, our local runs are half-duplex only and R2 (turn-taking) can't be measured locally.
2. **Time-to-first-audio is not published.** The core avatar UX metric isn't in the paper or model card. Our Phase 4 TTFA numbers will be a first-of-kind measurement for this model and the recommendation leans heavily on them.
3. **OpenAI has no native video streaming.** The baseline sends still images per message. The avatar's "always sees the user" comparison is uneven — framing the comparison fairly (same frame cadence) matters.
4. **Pricing math changed.** The $0.06 / $0.24-per-min figure still circulating is 2024-era and now wrong. Use per-token-derived 2026 numbers ($0.10/min full, $0.03/min mini) for R8.
5. **1-second decision floor.** Omni-Flow's 1 Hz speak/listen cadence is architectural, not tunable (shorter chunks degrade). R1's p50 < 900 ms threshold is tight against this floor — expect borderline results.
6. **Bilingual realtime only.** EN is supported (D6), so no issue for this eval, but the model is ZH-biased in the paper's benchmarks.

---

## Claims vs. what we need to verify

| Claim | Source | Why it matters for the avatar | How we'll verify |
|---|---|---|---|
| TTFT 0.58 s (int4, 4090, vLLM) | paper §7 Table 11 | Published anchor for R1; measured TTFA is downstream | Measure TTFA on prod GPU with harness in latency mode |
| int4 fits in 11 GB | paper §7 Table 11 · HF card | R8 cost math assumes int4 on L4-class GPU | Load int4 on Colab T4 or L4; log peak VRAM |
| M3 Pro 18 GB sits between half- and full-duplex Mac mins | HF card | Decides whether local full-duplex testing is possible | Run llama.cpp-omni full-duplex on the M3 Pro; see if it boots and sustains |
| 1 Hz speak/listen decision rate | HF card · paper §3.3 | Hard floor for R2 barge-in latency | Instrument the duplex loop and log decide-ticks |
| Video up to 10 fps · 448×448 streaming | HF card · paper §2 | R3/R4 frame-cadence design | Stream the clip set at 1/3/10 fps; compare accuracy |
| Voice cloning from short reference clip | HF card | R5 voice consistency, R9 persona voices | Clone a target voice; measure speaker similarity |
| Apache-2.0, no extra clauses | HF card | R10 commercial self-host | Cross-check the `LICENSE` file in the GitHub repo |
| Occasional EN/ZH code-mixing | paper §8 | R5 TTS stability; may surface even in EN-only | Stress-test long EN-only prompts; count artifacts |
| Proactive behavior "simple" | paper §8 | R4 unprompted scene-change acknowledgement | Qualitative scene-change clips; count acknowledgements |
| TTFA is not published | paper | Core avatar UX metric is unanchored | Primary deliverable of Phase 4 latency mode |
| OpenAI handles vision as discrete frames, not video | community thread (Dec 2026) | Baseline comparison is uneven on continuous sight | Match our MiniCPM-o eval frame cadence to a plausible OpenAI frame-sample rate |
| OpenAI full-tier audio ~$0.10/min uncached (2026-12-11) | models/gpt-realtime-2.1 | R8 self-host break-even math | Build $/session-hour projection for self-host int4 on L4 and compare |
| OpenAI 60-min session cap | realtime-conversations | Avatars may need session rollover | Confirm MiniCPM-o has no analogous hard cap; test long session |
| Transformers 4.51.0 pin | HF card | Dependency friction in Phase 2 | Try newer Transformers; capture breakage mode |

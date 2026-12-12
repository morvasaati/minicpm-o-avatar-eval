# Decision Log

One entry per decision: what, why, and what would change it. Newest at the bottom.

---

### D1 · Frame the work as a product decision, not a benchmark
- **Why:** Public benchmarks are already on the model card. The open questions for an avatar are latency, turn-taking, visual grounding and cost.
- **Revisit if:** the reviewers ask for benchmark reproduction.

### D2 · No dedicated GPU: measure quality, project latency and throughput
- **Why:** No GPU available. The int4 build fits free cloud GPUs (T4, 16GB); Apple Silicon can run llama.cpp-omni.
- **Consequence:** latency/throughput are labeled `measured (<hardware>)` or `projected`; the latency harness is one command to rerun on a production GPU.

### D3 · Three subagents: researcher, scorer, critic
- **Why:** Subagents only where they add value: keeping noisy reading out of the main context, parallel scoring, and independent review. Specialized know-how lives in skills instead of extra agents.

### D4 · Raw clips stay out of git
- **Why:** They contain my face and voice. `clips/manifest.csv` is committed; raw media is stored privately and linked.

### D5 · Baseline is OpenAI Realtime API
- **Why:** MiniCPM-o is a unified duplex speech+vision model, so the fair comparison is another unified realtime service — not a cascaded ASR → LLM → TTS pipeline. OpenAI Realtime adds image input, matching the "sees the user" requirement.
- **Revisit if:** reviewers ask for a cascaded-pipeline baseline, or if Gemini Live's continuous-video mode materially changes the vision comparison.

### D6 · Target language is English only
- **Why:** Scope control for a take-home. The model card lists English and Chinese as the real-time-speech languages; picking one lets us hit each requirement harder instead of thinly covering both.
- **Revisit if:** the role is explicitly multilingual, or Chinese is required for the target deployment.

### D7 · Local test hardware is Apple M3 Pro, 18 GB; int4 GGUF via llama.cpp-omni
- **Why:** Only machine available. The int4 build is ~11 GB which fits in 18 GB unified RAM alongside the OS and demo stack, but it is tight — no headroom for bf16 or larger context windows locally.
- **Consequence:** every latency and throughput number is labeled `projected`; the harness exposes a one-command rerun on a production GPU to convert projections to measurements.

### D8 · Deployment target assumed cloud, self-hosted on a single GPU (L4/A10G class)
- **Why:** Typical avatar deployments live behind a managed cloud endpoint; single-GPU keeps the cost model simple and matches R8's threshold.
- **Revisit if:** the role calls for on-prem/edge, or multi-GPU is required to hit latency on prod.

### D9 · Baseline comparison is spec-sheet only — no OpenAI API spend
- **Why:** Running the clip set through OpenAI Realtime would cost roughly $20–40 at list price, which isn't justified for a take-home. Reading docs and published figures is free and still gives a defensible "how it stacks up" section.
- **Scope:** Phase 1 reads OpenAI's docs and pricing. Phases 3–4 compare MiniCPM-o *measurements* against OpenAI's *published* latency and pricing, not against our own runs through their API.
- **Revisit if:** interviewers explicitly ask for API-run comparisons, or free credits become available.

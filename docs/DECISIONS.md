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

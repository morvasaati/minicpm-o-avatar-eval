# Requirements and Metrics (Phase 0)

What a real-time avatar needs, how we measure it, and the threshold that counts as a pass.
**Type:** `measured` = tested directly · `estimated` = measured on available hardware and projected.

Thresholds below are **product targets**, not claims about MiniCPM-o. Measurements go into `results/` and are compared against these targets in Phase 6.

| # | Requirement | Metric | Pass threshold | Type | Priority |
|---|---|---|---|---|---|
| R1 | Responds fast | Time to first audio after user stops speaking, p50 / p90 | p50 < 900 ms · p90 < 1500 ms | estimated | Must |
| R2 | Natural turn-taking | Barge-in success rate; false interruptions per 10 turns | success ≥ 90% · false ≤ 1 / 10 turns | measured | Must |
| R3 | Sees the user | Visual-Q&A accuracy on 20-clip set; object-hallucination rate | accuracy ≥ 80% · hallucination ≤ 15% | measured | Must |
| R4 | Notices changes | Scene changes acknowledged unprompted within 5 s; on direct ask | ≥ 70% unprompted · 100% on ask | measured | Should |
| R5 | Sounds natural | Naturalness 1–5 (rubric); voice-consistency over 5 min | mean ≥ 3.5 · no audible drift | measured | Must |
| R6 | Stays in persona | Persona adherence on `conversation_quality` rubric | ≥ 4 / 5 | measured | Should |
| R7 | Robust | Accuracy drop under +10 dB noise / 50% dim light / non-native accent | each condition ≤ 20% absolute drop | measured | Should |
| R8 | Affordable at scale | Projected concurrent sessions per L4-class GPU; projected $/session-hour at public GPU pricing | ≥ 8 concurrent · ≤ $0.50 / session-hour | estimated | Must |
| R9 | Integrates with avatar stack | Phoneme/viseme or token-aligned audio timestamps; tool/system-prompt hook; safety controls present | Yes/No per item (3 of 3 = pass) | measured | Should |
| R10 | Deployable | License permits commercial self-hosting; English realtime speech supported | Yes/No (both = pass) | measured | Must |

## Why these thresholds
- **R1** reflects conversational UX literature: humans begin replies ~500–1000 ms after a turn ends; > 1.5 s feels sluggish on an avatar. Measured on Mac then projected to prod GPU.
- **R2** mirrors what hosted realtime services ship with; below 90% barge-in makes the avatar feel deaf.
- **R3/R4** are the "sees the user" bar — the only reason to pick a multimodal model over a cascade.
- **R7** 20% is a loose ceiling; stricter is nice but hard to hit on quantized models without re-training.
- **R8** $0.50/session-hour is the self-hosting break-even vs. OpenAI Realtime's ~$18/session-hour list (audio in+out). Hitting it is the business case.
- **R9** these are the three integration hooks a production avatar team cannot work around.
- **R10** both are table stakes; failing either is a hard no-go.

## Assumptions
- **Language:** English only. The model card lists real-time speech for English and Chinese; EN keeps scope tight for a take-home (see D6).
- **Deployment target:** cloud, self-hosted on a single GPU (L4/A10G class). On-prem is out of scope (see D8).
- **Local test hardware:** Apple M3 Pro, 18 GB unified RAM. int4 GGUF via llama.cpp-omni (~11 GB) is the only MiniCPM-o build that fits locally. No dedicated GPU is available; every R1/R8 number is labeled `projected` and the harness is designed for one-command rerun on a prod GPU (see D2, D7).
- **Quality on int4 ≈ quality on bf16:** spot-check against the official online demo (Phase 4 step 7). If the spot-check shows a gap, all quality numbers are flagged.

## Baseline
**OpenAI Realtime API** (`gpt-4o-realtime` family), unified speech-to-speech with image input and native turn-taking. Same test clips run through both MiniCPM-o and the baseline. Rationale and revisit conditions in `DECISIONS.md` D5.

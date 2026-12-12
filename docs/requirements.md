# Requirements and Metrics (Phase 0)

What a real-time avatar needs, how we measure it, and the threshold that counts as a pass.
**Type:** `measured` = tested directly · `estimated` = measured on available hardware and projected.

| # | Requirement | Metric | Pass threshold | Type | Priority |
|---|---|---|---|---|---|
| R1 | Responds fast | Time to first audio after user stops speaking (p50 / p90) | TBD (e.g. p50 < 1.0s) | estimated | Must |
| R2 | Natural turn-taking | Barge-in success rate; false interruptions per 10 turns | TBD | measured | Must |
| R3 | Sees the user | Visual-question accuracy; hallucination rate | TBD | measured | Must |
| R4 | Notices changes | Scene changes acknowledged (unprompted or on request) | TBD | measured | Should |
| R5 | Sounds natural | Naturalness 1–5; voice consistency over 5–10 min | TBD | measured | Must |
| R6 | Stays in persona | Persona adherence score on rubric | TBD | measured | Should |
| R7 | Robust | Accuracy drop under noise / low light / accents | TBD | measured | Should |
| R8 | Affordable at scale | Sessions per GPU; $/session-hour | TBD | estimated | Must |
| R9 | Integrates with avatar stack | Lip-sync timing available; tool/RAG hook; safety controls | Yes/No per item | measured | Should |
| R10 | Deployable | License allows commercial use; languages needed are supported | Yes/No | measured | Must |

## Assumptions
- Language: TBD
- Deployment: TBD (cloud vs. on-prem)
- Testing uses the quantized model on free/consumer hardware (see D2).

## Baseline
TBD: hosted realtime API or cascaded API pipeline (log the choice in `DECISIONS.md`).

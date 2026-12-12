# Baseline

A pipeline that needs no GPU, run on the same clips as MiniCPM-o for comparison.

**Choice:** _TBD in Phase 0_ (hosted realtime API such as OpenAI Realtime / Gemini Live, or a cascaded ASR → LLM → TTS pipeline). Logged in `docs/DECISIONS.md`.

The client writes logs in the same format as `harness/` so the same scoring and analysis code applies. API keys come from `.env`.

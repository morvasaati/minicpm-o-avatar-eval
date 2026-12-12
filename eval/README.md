# Evaluation

- `rubrics/`: scoring rubrics, one per metric. The single source of truth for labels.
- `labels/`: my hand labels (`<metric>.csv`: `clip_id,label`), used to validate the LLM scorer.
- `score.py` (Phase 4): runs or collects scorer output and computes agreement with hand labels.
- `analyze.py` (Phase 4): summary tables and charts into `results/`.

Scoring procedure: `.claude/skills/score-clip/SKILL.md`. Latency analysis: `.claude/skills/latency-analysis/SKILL.md`.

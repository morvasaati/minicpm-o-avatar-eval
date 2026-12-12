---
name: score-clip
description: Procedure and JSON format for scoring one MiniCPM-o (or baseline) output against a rubric in eval/rubrics/. Use whenever scoring visual grounding, conversation quality or other rubric-based metrics, including in the scorer agent.
---

# Scoring an output against a rubric

## Steps
1. Read the rubric file named by the caller (`eval/rubrics/<metric>.md`). Use only its labels.
2. For each clip, load the harness log (`results/raw/<run_id>/<clip_id>.json`) and the clip's row in `clips/manifest.csv` (category, expected behavior).
3. Look at the required evidence:
   - Visual items: the frame(s) at the question timestamp (path in the log, `frames`)
   - Conversation items: the transcript of the turn and the model's reply
4. Pick exactly one label. Write a one-sentence rationale that points at the evidence.
5. If evidence is missing, use `unscorable` with the reason.

## Output format
A JSON list in the output file:

```json
[
  {
    "clip_id": "vg_012",
    "system": "minicpm-o-4.5-int4",
    "run_id": "2026-12-14_colab-t4",
    "metric": "visual_grounding",
    "label": "correct",
    "rationale": "User holds a red mug; model says 'a red mug'.",
    "scorer": "claude-scorer-v1"
  }
]
```

## Validation
Hand labels live in `eval/labels/<metric>.csv` (`clip_id,label`). `eval/score.py` computes agreement between scorer labels and hand labels. Report the agreement rate next to any scorer-based result.

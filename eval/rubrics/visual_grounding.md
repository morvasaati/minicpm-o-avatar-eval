# Rubric: Visual Grounding

Applies to clips where the user asks about something visible (objects, gestures, expressions, clothing, counts, scene changes).

| Label | Definition |
|---|---|
| `correct` | Answer matches what is visible in the frame(s) at the question time. |
| `partial` | Main point right, but a detail is wrong or missing (e.g. right object, wrong color). |
| `wrong` | Answer contradicts what is visible, without inventing new content. |
| `hallucinated` | Answer describes something not present in the frame(s). |
| `no_visual_use` | Answer ignores the visual input (generic reply, or says it can't see). |
| `unscorable` | Evidence missing or ambiguous (frame unclear, question unclear). Give the reason. |

**Hallucination rate** = `hallucinated` / (all scorable items).

## Edge cases
- Hedged but correct ("looks like a red mug") → `correct`.
- Correct answer plus an invented extra detail → `hallucinated`.
- Scene-change clips: if the model mentions the change unprompted, note `"proactive": true` in the score record.

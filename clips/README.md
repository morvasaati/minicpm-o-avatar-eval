# Test Clips

Raw clips contain my face and voice, so **they are not committed**. They're stored privately (link: _TBD_); only `manifest.csv` is in git. Put local copies in `clips/raw/` (gitignored).

## Categories
| Prefix | Category | Tests |
|---|---|---|
| `qa_` | Plain Q&A | Latency, conversation quality |
| `vg_` | Visual questions (holding, fingers, expression, clothing) | Visual grounding |
| `sc_` | Scene change mid-conversation | Proactive visual awareness |
| `bi_` | Interruption mid-response | Barge-in |
| `ps_` | Pauses and hesitations | False turn-taking |
| `rb_` | Noise, low light, accent, distance | Robustness |

## Manifest columns
`clip_id, category, description, duration_s, conditions, user_speech_end_s, expected_behavior, notes`
`user_speech_end_s` is annotated by hand so latency is measured the same way for every system.

# AI Tutor — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Architecture | Gateway → input checks → retrieval → packing → model + tools → output checks → stream |
| Pedagogy | Hint ladder enforced in code |
| Modes | Practice / homework (capped) / graded (off) |
| Grounding | Pinned course version; citations |
| Exactness | Calculator and answer-checker tools |
| Safety | Redaction, classifiers, safeguarding, no companion persona |
| Cost | Token budgets, routing, limits |

## Complexity and Latency

| Stage | Cost |
| ----- | ---: |
| Input checks | O(message tokens) |
| Retrieval (ANN index) | Sub-linear in chunks |
| Prompt packing | O(c log c + h) |
| Prefill | Grows with prompt tokens |
| Generation | O(output tokens) |

## Platform Streaming

| Platform | Mechanism | Stop |
| -------- | --------- | ---- |
| Android | `Flow` in `viewModelScope` | Cancel the `Job` |
| iOS | `URLSession.bytes(for:).lines` in a `Task` | Cancel the task (`onTermination`) |
| Flutter | `Stream` subscription | `cancel()`, also in `dispose` |
| React Native | WebSocket | Send stop; `close()` in cleanup |

## Production Checklist

- [ ] Mode resolved server-side; ladder ceiling enforced in code
- [ ] Prompt states current max help level; output checks catch leaks
- [ ] Retrieval filtered by pinned version and unlocked lessons; citations shown
- [ ] Tools for arithmetic and answer checking; keys never in prompts
- [ ] PII redacted; no personal questions; no companion personas
- [ ] Safeguarding flow designed with experts and the school
- [ ] Streaming with throttled UI updates; Stop cancels generation
- [ ] Token budgets, routing, per-student and per-school limits
- [ ] Evaluation suite gates every model, prompt or policy change
- [ ] Monitoring: time to first token, leak reports, safety flags, cost per session

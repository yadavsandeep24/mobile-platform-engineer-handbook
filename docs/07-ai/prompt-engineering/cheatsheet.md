# Prompt Engineering — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Prompt parts | Role · task · context · constraints · format · examples |
| Format control | Few-shot examples or schema-constrained output |
| Accuracy on hard tasks | Step-by-step reasoning (costs latency) |
| Output handling | Parse → validate shape → validate meaning → repair once |
| Injection defense | Layers: input, prompt, output, actions, monitoring |
| Where prompts live | Server-side, versioned, evaluated |

## Cost Quick Reference

| Choice | Effect | Grows with |
| ------ | ------ | ---------: |
| Longer prompt | Higher TTFT and input cost | Prompt tokens |
| Few-shot examples | Recurring input tokens | Examples × requests |
| Step-by-step reasoning | Longer output, higher latency | Output tokens |
| Repair retries | 1 + f calls per request | Failure rate f |

## Technique Picker

| Problem | Technique |
| ------- | --------- |
| Output format drifts | Schema / JSON mode; one example |
| Wrong on multi-step logic | Step-by-step reasoning; separate answer field |
| Invents facts | Supply context; "use only the context"; allow "I don't know" |
| Too long | Concrete limits ("5 bullets, under 20 words") + max output tokens |
| Follows user's override | Restate rules after user text; validate output; limit actions |

## Validation by Platform

| Platform | Tooling |
| -------- | ------- |
| Android | `kotlinx.serialization` or `org.json` + meaning checks |
| iOS | `Codable` + `guard` checks |
| Flutter | `jsonDecode` + type tests, sealed result types |
| React Native | `unknown` + type guards |

## Production Checklist

- [ ] Prompts stored server-side with id, version, model, parameters, schema
- [ ] Untrusted text wrapped and labelled; no secrets in prompts
- [ ] Output validated for shape and meaning before use
- [ ] At most one repair; safe fallback on failure
- [ ] Evaluation set (including injection cases) gates every change
- [ ] Prompt and model versions logged with outputs and feedback
- [ ] Model output can't trigger sensitive actions without deterministic checks and user confirmation

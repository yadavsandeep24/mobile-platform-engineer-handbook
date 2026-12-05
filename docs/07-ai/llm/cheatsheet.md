# Large Language Models — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| What it does | Predicts the next token, repeatedly |
| Unit of everything | Tokens (limits, cost, speed) |
| Core mechanism | Causal attention in transformer layers |
| Randomness | Temperature, top-k, top-p |
| Perceived latency | Time to first token — so stream |
| Memory | Weights + KV cache per request |
| Key rule | Keys on the server; output is untrusted |

## Complexity Quick Reference

| Operation | Cost | Why |
| --------- | ---: | --- |
| Prefill attention | O(L · n² · d) | Each prompt token attends to all earlier ones |
| Decode step with KV cache | O(L · (n · d + d²)) | New token attends to n cached keys |
| Decode step without cache | O(L · n² · d) | Recomputes every earlier token |
| Generate m tokens | m sequential steps | Each token depends on the previous one |
| KV cache memory | O(L · n) | One key + value per token per layer |

## Sampling Settings

| Goal | Temperature | Notes |
| ---- | ----------: | ----- |
| Facts, extraction, code | 0 – 0.3 | Most predictable |
| Explanations, tutoring | 0.3 – 0.7 | Balanced |
| Brainstorming, stories | 0.7 – 1.0+ | Varied, more mistakes |

## Streaming by Platform

| Platform | Transport | Cancellation |
| -------- | --------- | ------------ |
| Android | `Flow` from an SSE reader | `viewModelScope` / `Job.cancel()` |
| iOS | `URLSession.bytes(for:)` → `AsyncThrowingStream` | `Task.cancel()` + `onTermination` |
| Flutter | `Stream<String>` | `StreamSubscription.cancel()` in `dispose` |
| React Native | `XMLHttpRequest.onprogress` | `xhr.abort()` in `useEffect` cleanup |

## Production Checklist

- [ ] All model calls go through a backend gateway; no provider keys in the app
- [ ] Answers stream; Stop cancels the generation server-side
- [ ] Prompt + max output fits the window; history trimmed or summarised
- [ ] Per-user and per-feature token budgets with alerts
- [ ] Prompt version and model version logged with every response
- [ ] TTFT, per-token time, error rate, and cost tracked as separate metrics
- [ ] Personal data redacted before prompts; output validated before use
- [ ] Fallback when the model is slow or down

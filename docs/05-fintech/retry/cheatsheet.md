# Retry — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Not sent | Retry |
| Ambiguous write | Same idempotency key, or inquire |
| 409 / 429 / 503 | Retry after delay |
| 4xx / declines | Don't retry technically |
| Backoff | Exponential, capped, jittered |
| Limits | Max attempts + deadline + budget |
| Ownership | One layer per dependency |
| Mobile | Retry on signals, not loops |

## Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Compute delay | O(1) | Shift, min, random |
| Retry loop | O(n) | At most *n* attempts |
| Total latency | O(c · n) | Waits approach the cap *c* |
| Budget check | O(1) | One counter |
| Amplification | O(aᴸ) | *a* attempts at *L* layers |

## Jitter Strategies

| Strategy | Delay |
| -------- | ----- |
| None | `min(c, b·2ⁿ)` |
| Full | `random(0, min(c, b·2ⁿ))` |
| Equal | `e/2 + random(0, e/2)` |
| Decorrelated | `min(c, random(b, prev·3))` |

## Production Checklist

- [ ] Shared retry library with policy configuration
- [ ] Ambiguous writes retried only with idempotency keys or inquiries
- [ ] Jitter on every backoff; `Retry-After` honoured
- [ ] Deadlines propagated across hops
- [ ] Retry budgets and circuit breakers per dependency
- [ ] One retrying layer per dependency, documented
- [ ] Hard declines never retried; dunning reason-aware
- [ ] Mobile retries triggered by connectivity, foreground or user action

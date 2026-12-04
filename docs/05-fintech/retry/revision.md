# Retry — Revision Sheet

## Remember These Concepts

* Retries hide transient failures, add load during correlated ones, and can duplicate payments.
* Classify: not sent (safe), ambiguous (idempotency key or inquiry), responded (follow status).
* Exponential backoff + jitter (full, equal, decorrelated), with caps.
* Attempt limits, propagated deadlines and `Retry-After`.
* Retry budgets bound amplification; circuit breakers stop calls to failing dependencies.
* One layer owns retries per dependency; others fail fast.
* Technical retries vs business retries; soft vs hard declines.
* Dunning: reason-aware schedules, notifications, grace periods.
* Mobile: retry on connectivity, foreground, background work or user action.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Transient failure | Brief failure likely to succeed on retry |
| Ambiguous failure | Request may have taken effect |
| Exponential backoff | Delay doubles each attempt, capped |
| Jitter | Randomness to spread retries |
| Thundering herd | Synchronized retries overwhelming a service |
| Retry budget | Token bucket limiting retries per success |
| Deadline | Absolute time by which an answer is needed |
| Soft / hard decline | May succeed later / never will |
| Dunning | Recovering failed recurring payments |

## Key Formulas / Rules

```
delay(n) = min(cap, base · 2ⁿ);  full jitter = random(0, delay(n))
E[full-jitter wait] = delay(n) / 2
P(success within n) = 1 − qⁿ        (independent failures only)
worst-case amplification = attemptsᴸᵃʸᵉʳˢ
retry only if: not sent, or (ambiguous and idempotent), or 409/429/503
```

## Related Chapters

* [Idempotency](../idempotency/README.md) — what makes retries safe
* [Payment Gateway](../payment-gateway/README.md) — inquiries and nested timeouts
* [Payment Routing](../payment-routing/README.md) — retrying on another route
* [Reliability](../../08-system-design/reliability/README.md) — breakers, bulkheads, SLOs

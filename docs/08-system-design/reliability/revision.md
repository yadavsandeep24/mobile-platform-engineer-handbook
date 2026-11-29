# Reliability — Revision Sheet

## Remember These Concepts

* Reliability = correct, on time, despite failures; availability is one part.
* SLI measures, SLO targets, error budget = 1 − SLO, SLA = external promise.
* Series: multiply availabilities; parallel: multiply unavailabilities (if independent).
* Every network call needs a timeout.
* Retry only transient failures of idempotent operations, with backoff, jitter, and a cap.
* Circuit breaker: closed → open (fail fast) → half-open (trial) → closed.
* Bulkheads isolate resources per dependency; load shedding protects critical work.
* Graceful degradation: cached data, simpler paths, hidden sections.
* Mobile builds can't be rolled back: staged rollouts, flags, kill switches, forced updates.
* A payment timeout is an unknown outcome — resolve with the idempotency key.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| SLI / SLO / SLA | Indicator / objective / agreement |
| Error budget | Allowed unreliability under the SLO |
| Burn rate | Speed of budget consumption |
| Cascading failure | Failure spreading through shared resources |
| Circuit breaker | Stops calls to a failing dependency |
| Bulkhead | Isolated resource pool |
| Load shedding | Rejecting low-priority work under overload |
| Graceful degradation | Reduced but working functionality |
| Staged rollout | Releasing to a growing share of users |
| Kill switch | Remote flag that disables a feature |

## Key Formulas / Rules

```
downtime per 30 days = (1 − A) × 43,200 minutes
error budget (requests) = (1 − SLO) × total requests
series:   A = A₁ × A₂ × … × Aₙ
parallel: A = 1 − (1 − A₁)(1 − A₂)…
retry only if: transient AND idempotent; backoff + jitter; cap attempts
```

## Related Chapters

* [Scalability](../scalability/README.md) — capacity and retry jitter
* [Observability](../observability/README.md) — measuring SLIs and detecting incidents
* [Payment System](../payment-system/README.md) — idempotency and reconciliation
* [Offline Sync](../offline-sync/README.md) — surviving network failures on device

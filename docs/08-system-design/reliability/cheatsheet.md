# Reliability — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Measure | SLIs → SLOs → error budgets |
| Contain | Timeouts, bulkheads, circuit breakers |
| Recover | Safe retries, failover, reconciliation |
| Protect | Load shedding, rate limits |
| Degrade | Cached data, simpler paths |
| Mobile | Staged rollouts, flags, kill switches, forced updates |

## Availability Quick Reference

| SLO | Downtime / 30 days | Downtime / year |
| --: | -----------------: | --------------: |
| 99% | 7.2 h | 3.65 days |
| 99.9% | 43.2 min | 8.8 h |
| 99.95% | 21.6 min | 4.4 h |
| 99.99% | 4.3 min | 53 min |

| Composition | Formula | Example |
| ----------- | ------- | ------- |
| Series | A₁ × A₂ | 3 × 99.9% ≈ 99.7% |
| Parallel | 1 − (1 − A)ⁿ | 2 × 99% = 99.99% |

## Retry Decision

| Failure | Retry? |
| ------- | ------ |
| Timeout / reset / 502 / 503 on idempotent call | Yes, backoff + jitter |
| Non-idempotent call without key | No — query status |
| 400 / 403 / 404 / 422 | No |
| 401 | Refresh credentials, then once |
| 429 / 503 with Retry-After | After the given delay |

## Production Checklist

- [ ] Timeouts on every network call, set from dependency latency
- [ ] Retries capped, jittered, idempotent only
- [ ] Circuit breakers and bulkheads on external dependencies
- [ ] Fallback defined for every optional dependency
- [ ] SLOs with burn-rate alerts for critical journeys
- [ ] Staged rollouts gated on crash-free rate and success metrics
- [ ] Kill switch per major feature; remote minimum version
- [ ] Failover and fallbacks tested with fault injection

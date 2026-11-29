# Analytics — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Unit of data | Event with ID, name, time, context, properties |
| Consistency | Tracking plan + generated SDKs + validation |
| Transport | Persisted queue, batched gzip uploads |
| Correctness | Dedupe by event ID, analyze by event time |
| Causation | Randomized A/B tests |
| Privacy | Pseudonymous IDs, minimal properties, consent |

## Experiment Quick Reference

| Baseline → target | Users per group (5%, 80% power) |
| ----------------- | ------------------------------: |
| 60% → 63% | ~4,100 |
| 60% → 61% | ~37,000 |

| Check | Why |
| ----- | --- |
| Stable hashed assignment | Same user, same group everywhere |
| Pre-registered metric | Avoid cherry-picking |
| Sample ratio check | Detect assignment or logging bugs |
| Guardrails | Catch hidden harm |
| Fixed duration | Avoid peeking bias |

## Client SDK Tools

| Platform | Tool |
| -------- | ---- |
| Android | Room queue + WorkManager uploads |
| iOS | Actor-based client + `BGTaskScheduler` |
| Flutter | `NavigatorObserver` screen tracking, bounded queue |
| React Native | Typed event map generated from the plan |

## Production Checklist

- [ ] Every event registered with owner, schema, and units
- [ ] Typed tracking functions generated per platform
- [ ] Persisted, bounded queue; batch + gzip; delete after ack
- [ ] Event IDs deduplicated; event-time partitions reprocessed for late data
- [ ] No personal data; amounts bucketed; consent enforced
- [ ] Metrics defined once in a semantic layer
- [ ] Revenue and payment counts from the ledger
- [ ] Data quality alerts on per-event volume changes

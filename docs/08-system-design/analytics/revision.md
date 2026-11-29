# Analytics — Revision Sheet

## Remember These Concepts

* Analytics = user behavior → funnels, retention, experiments; observability = system health.
* Events: event ID, plan-defined name, schema version, pseudonymous IDs, event time, context, typed properties.
* Tracking plan + generated typed SDKs + pipeline validation keep data consistent.
* SDKs persist, batch, compress, retry; delete only after acknowledgement.
* Anonymous ID → alias to user ID on sign-in; reset on sign-out.
* Dedupe by event ID; analyze by event time; reprocess late data.
* A/B tests: random stable assignment, pre-registered metric, adequate sample, guardrails, no peeking.
* No personal data in events; consent and retention enforced.
* Money truth comes from the ledger, not client events.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Event | Record that something happened |
| Tracking plan | Registry of events and their schemas |
| Funnel | Ordered steps with conversion rates |
| Cohort | Users grouped by start period |
| Retention | Share of a cohort that returns later |
| Sessionization | Grouping events into visits by inactivity gaps |
| Aliasing | Linking anonymous and user IDs |
| A/B test | Randomized controlled experiment |
| Guardrail metric | Metric that must not get worse |
| Sample ratio mismatch | Groups not matching the intended split |

## Key Formulas / Rules

```
step conversion = users at step ÷ users at previous step
overall conversion = users at last step ÷ users at first step
events/s = DAU × events per user ÷ 86,400
pooled z = (p₂ − p₁) ÷ √(p(1 − p)(1/n₁ + 1/n₂)),  p = (x₁ + x₂)/(n₁ + n₂)
n per group ≈ (1.96 + 0.84)² × (p₁q₁ + p₂q₂) ÷ (p₂ − p₁)²   (5% significance, 80% power)
```

## Related Chapters

* [Observability](../observability/README.md) — operational telemetry
* [Offline Sync](../offline-sync/README.md) — late events from offline devices
* [Payment System](../payment-system/README.md) — the ledger as financial truth
* [Scalability](../scalability/README.md) — batching and ingestion capacity

# Observability — Revision Sheet

## Remember These Concepts

* Monitoring answers known questions; observability supports new ones.
* Metrics detect, traces locate, logs explain — linked by trace IDs.
* Golden signals: latency, traffic, errors, saturation.
* Use percentiles (p50/p95/p99) from mergeable histograms, not averages.
* Propagate W3C `traceparent` from the app through every service.
* Structured logs with consistent context: event, version, platform, trace ID.
* Keep metric labels low-cardinality; IDs go in logs and traces.
* Client telemetry: bounded buffers, batching, sampling, no personal data.
* Alert on SLO burn rates for user-facing signals; causes go on dashboards.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Metric / log / trace | Aggregate number / event record / request path |
| Span | One timed operation within a trace |
| Trace context | IDs propagated between services |
| Golden signals | Latency, traffic, errors, saturation |
| Percentile | Value below which a given share of observations fall |
| Histogram | Counts per value bucket |
| Cardinality | Number of unique label combinations |
| Head / tail sampling | Decide at start / after completion |
| Burn rate | Error budget consumption speed |

## Key Formulas / Rules

```
p-th percentile (nearest rank) = value at position ceil(p/100 × n) when sorted
series count = product of label value counts
burn rate = observed error rate ÷ (1 − SLO)
budget lasts = window ÷ burn rate
traceparent = 00-<32 hex trace id>-<16 hex span id>-<flags>
```

## Related Chapters

* [Reliability](../reliability/README.md) — SLOs, error budgets, incident response
* [Analytics](../analytics/README.md) — product events and funnels
* [Scalability](../scalability/README.md) — saturation and capacity
* [Payment System](../payment-system/README.md) — payment funnels and partner monitoring

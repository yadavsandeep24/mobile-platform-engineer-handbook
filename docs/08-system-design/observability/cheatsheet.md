# Observability — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Metrics | Detect — cheap, aggregated |
| Traces | Locate — per-request path |
| Logs | Explain — structured context |
| Signals | Latency, traffic, errors, saturation |
| Alerts | SLO burn rate on user-facing signals |
| Mobile | Client SLIs, crashes, ANRs, start time, frames |

## Burn-Rate Quick Reference (30-day SLO)

| Window | Burn rate | Budget lasts | Action |
| ------ | --------: | -----------: | ------ |
| 1 h | 14.4× | ~2 days | Page |
| 6 h | 6× | 5 days | Page |
| 3 days | 1× | 30 days | Ticket |

## Mobile Telemetry Tools

| Platform | Tools |
| -------- | ----- |
| Android | Android vitals, JankStats, Perfetto, OkHttp interceptors, OpenTelemetry |
| iOS | MetricKit, `OSSignposter`, `Logger`, Instruments |
| Flutter | `addTimingsCallback`, DevTools, error handlers |
| React Native | Performance timings, error boundaries, Hermes profiling |

## Production Checklist

- [ ] Client-side SLIs for critical journeys
- [ ] Trace context propagated from app to every service
- [ ] Structured events with version, platform, trace ID
- [ ] Latency recorded as histograms; dashboards show p95/p99
- [ ] No IDs in metric labels; schema reviewed for personal data
- [ ] Bounded, batched, sampled client telemetry
- [ ] Burn-rate alerts; resource metrics on dashboards only
- [ ] Per-version dashboards gate staged rollouts

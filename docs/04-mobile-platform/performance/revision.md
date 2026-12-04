# Performance — Revision Sheet

## Remember These Concepts

* Dimensions: startup, responsiveness, memory, app size, network, power.
* Cold start matters most: process start → app init → first screen (TTID) → content (TTFD).
* Startup time = critical path, not the sum of all work. Defer, parallelize, shrink.
* Baseline Profiles compile hot code at install; R8 shrinks code; iOS: fewer dynamic frameworks, no static initializers.
* Measure release builds on representative (low-end and high-refresh) devices.
* Lab (benchmarks, traces, CI) prevents regressions; field (vitals, MetricKit) shows reality.
* Percentiles (p50, p90, p99) by device tier and version, never averages alone.
* Budgets with owners; CI gates; rollout gates.
* App size: App Bundles, R8, modern image formats, on-demand delivery.
* Battery: batch network work; the radio tail dominates small requests.
* On-device AI: size = params × bits ÷ 8; time to first token; thermal throttling.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Cold / warm / hot start | Process created / screen recreated / brought to front |
| TTID | Time to initial display (first frame) |
| TTFD | Time to full display (useful content) |
| Critical path | Longest dependent chain before a milestone |
| Baseline Profile | Shipped list of hot code compiled at install |
| Macrobenchmark | Jetpack library for startup and scroll benchmarks |
| Perfetto / Instruments | Tracing tools for Android / Apple platforms |
| MetricKit | Apple's real-user metrics and diagnostics |
| Android vitals | Play Console field quality metrics |
| Regression gate | Automated check that blocks performance regressions |
| Amdahl's law | Overall speedup limited by the part you don't speed up |

## Key Formulas / Rules

```
finish(task) = cost(task) + max(finish(dependency))      critical path = finish(first frame)
Amdahl: speedup = 1 / ((1 − p) + p / s)
nearest-rank percentile: sorted[ceil(p/100 × n) − 1]
gate: fail if (candidate_pX − baseline_pX) / baseline_pX > tolerance
model bytes = parameters × bits per weight / 8
radio time ≈ transfers × (transfer time + tail)
```

## Related Chapters

* [Rendering](../rendering/README.md) — frame budgets and jank
* [Android](../android/README.md) and [iOS](../ios/README.md) — startup and memory internals
* [Topological Sort](../../03-algorithms/09-topological-sort/README.md) — ordering startup tasks
* [Observability](../../08-system-design/observability/README.md) — field telemetry and percentiles

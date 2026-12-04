# Performance — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Startup | Critical path to first frame; defer, parallelize, shrink |
| Compilation | Baseline Profiles, R8; iOS: static linking, no static initializers |
| Measurement | Release builds; lab + field; percentiles by tier |
| Guarding | Budgets, CI gates, rollout gates |
| Size | App Bundles, image formats, on-demand delivery |
| Power | Batch network, avoid wake-ups, hardware decoding |

## Thresholds and Targets (approximate)

| Item | Value |
| ---- | ----: |
| Android vitals excessive cold / warm / hot start | 5 / 2 / 1.5 s |
| Apple's first-frame guidance | ~400 ms |
| Frame budget 60 / 120 Hz | 16.7 / 8.3 ms |
| Regression gate tolerance (starting point) | 5% |

## Complexity

| Computation | Cost |
| ----------- | ---: |
| Critical path over task graph | O(tasks + dependencies) |
| Startup class loading | O(classes on startup path) |
| Layout inflation | O(views in first screen) |
| Network on critical path | RTT × requests |

## Tools

| Need | Android | iOS | Flutter | React Native |
| ---- | ------- | --- | ------- | ------------ |
| Lab startup | Macrobenchmark | XCTest launch metric | `--trace-startup`, integration tests | Release build + native tools |
| Traces | Perfetto | Instruments | DevTools timeline | Hermes profiler + native tools |
| Field | Android vitals | MetricKit, Organizer | `FrameTiming` + custom | Custom telemetry |
| Memory | Profiler, LeakCanary | Instruments | DevTools Memory | Hermes heap snapshots |

## Production Checklist

- [ ] Budgets per device tier with named owners
- [ ] Startup benchmark and scroll benchmark gated in CI
- [ ] Size check on every merge
- [ ] Baseline Profile generated and verified
- [ ] SDKs initialized lazily; no network on the startup path
- [ ] `reportFullyDrawn()` / signposts mark real readiness
- [ ] Field dashboards by version and tier; rollout gated on p90
- [ ] Network batched; no polling; large downloads on Wi-Fi
- [ ] AI models downloaded on demand, quantized, released when idle

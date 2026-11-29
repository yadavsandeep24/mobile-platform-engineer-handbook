# Volume 8 – System Design

> *"A mobile app is the visible tip of a distributed system — and millions of phones are part of it."*

Volumes 1–3 explained how computers, data structures, and algorithms work. This volume zooms out to whole systems: the backends, networks, and millions of devices that together deliver a feature like "pay for a course" or "watch tonight's lesson offline".

Every chapter treats the mobile app as a first-class part of the system. Apps decide how much load the backend sees, whether failures cascade or stay small, what users experience when the network disappears, and what data is collected about them.

## Chapters

| Chapter | What you'll learn |
| ------- | ----------------- |
| [Scalability](./scalability/README.md) | Scaling out, capacity models, Little's law, and clients that don't create spikes |
| [Reliability](./reliability/README.md) | SLOs, error budgets, timeouts, retries, circuit breakers, and safe mobile releases |
| [Caching](./caching/README.md) | Cache layers, HTTP caching, invalidation, stampedes, and hit-rate math |
| [Observability](./observability/README.md) | Metrics, logs, traces, client telemetry, and burn-rate alerting |
| [Offline Sync](./offline-sync/README.md) | Local-first apps, outboxes, delta sync, conflicts, and CRDTs |
| [Notification System](./notification-system/README.md) | APNs and FCM, fan-out, tokens, preferences, and best-effort delivery |
| [Analytics](./analytics/README.md) | Event pipelines, tracking plans, funnels, cohorts, and experiments |
| [Payment System](./payment-system/README.md) | State machines, idempotency, double-entry ledgers, webhooks, and reconciliation |
| [Video Streaming](./video-streaming/README.md) | Adaptive bitrate, transcoding, CDNs, DRM, live latency, and QoE |

## How to Read This Volume

Read **Scalability**, **Reliability**, and **Caching** first — the later chapters build on their vocabulary. The remaining chapters can be read in any order; each one is a complete design study with a worked example, platform code, and a design decision.

Every chapter follows the book's structure: concepts and internal working, a step-by-step worked example, cost and capacity analysis, platform examples in Kotlin, Dart, Android, Flutter, iOS, and React Native, applications to FinTech, EdTech, and AI, and a Design Decision Lab.

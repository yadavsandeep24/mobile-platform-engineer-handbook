# System Design Interviews — Cheat Sheet

## At a Glance

| Step | Minutes (of 60) | Output |
| ---- | --------------: | ------ |
| 1. Requirements | 0–8 | Functional, non-functional, out of scope |
| 2. Scope and estimates | 8–12 | 3–4 numbers with arithmetic |
| 3. API contract | 12–20 | Calls, payloads, idempotency, pagination |
| 4. Client architecture | 20–35 | UI → state → repository → DB / sync → API |
| 5. Data and sync | (with 4) | Schema, pull and push, conflicts |
| 6. Deep dives | 35–52 | The 1–2 hardest parts |
| 7. Operate | 52–60 | Metrics, rollout, failure modes |

## Building Blocks

| Need | Building block |
| ---- | -------------- |
| Works offline | Local database as source of truth |
| Writes never lost | Outbox in the same transaction + background worker |
| Safe retries | Idempotency keys, backoff with jitter |
| Long lists | Cursor pagination + database cache (Paging 3 `RemoteMediator`) |
| Fresh data, app open | WebSocket / SSE with resume from last event ID |
| Reach closed app | FCM / APNs push → trigger sync |
| Big files | Pre-signed URLs, resumable uploads, background transfer |
| Change behaviour without release | Remote config, feature flags, server-driven UI |
| Old clients | Versioned API, additive changes, minimum version check |

## Trade-offs

| Choice | Pick A when… | Pick B when… |
| ------ | ------------ | ------------ |
| Local-first / online-first | Offline matters | Data must be live, or is huge |
| Push / pull | Freshness critical | Simplicity and battery matter |
| REST / GraphQL | Simple, cacheable resources | Many screens need different shapes of data |
| Optimistic / confirmed UI | Low stakes, reversible | Money, submissions, side effects |
| Last write wins / merge | Low-stakes data | Losing an edit is costly |

## Numbers

```
86,400 s/day ≈ 10⁵
1M DAU × 20 req/day ≈ 230 RPS average
Mobile RTT: tens of ms (good) → seconds (poor)
JSON quiz ≈ tens of KB · thumbnail ≈ tens of KB · 1 min video ≈ several MB
```

## Production Checklist

- [ ] Requirements, estimates and scope stated before designing
- [ ] Single source of truth on the client
- [ ] Every write survives process death (outbox / persisted work)
- [ ] Every retried request is idempotent; backoff has jitter
- [ ] Timeouts lead to an explicit unknown state for money
- [ ] API versioned; clients tolerate unknown fields
- [ ] Sync health metrics by app version; staged rollout with halt

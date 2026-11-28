# System Design Interviews — Revision Sheet

## Remember These Concepts

* The round measures ambiguity handling, trade-offs, depth and communication — there's no single right design.
* Mobile system design centres on the client: architecture, local storage, offline, sync, performance, API contract, old versions.
* Framework: requirements → scope and estimates → API → client architecture → data and sync → deep dives → operate.
* Non-functional requirements drive the design; state out-of-scope items aloud.
* The local database is the single source of truth; the network only writes into it.
* Outbox pattern: data + outbox row in one transaction; a worker sends and deletes on confirmation.
* Every request can fail, time out or arrive twice: idempotency keys, backoff with jitter, unknown states.
* Cursor pagination for changing feeds.
* Real-time: poll for minutes, sockets for seconds on screen, push when the app is closed.
* Conflict strategy depends on what losing an edit costs.
* Finish with metrics, rollout and backward compatibility.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Functional requirement | What the system does |
| Non-functional requirement | How well it must do it (offline, latency, reliability) |
| Source of truth | The one authoritative copy of a piece of data |
| Local-first | The app reads and writes local storage first, syncing later |
| Outbox | A local queue of pending writes, stored transactionally with the data |
| Idempotency key | A unique request ID that lets the server ignore repeats |
| Exponential backoff | Doubling the wait between retries, up to a cap |
| Jitter | Randomizing retry delays so clients don't retry in sync |
| Cursor pagination | Paging from an exact position marker, not a page number |
| Last write wins | The most recent write replaces earlier ones |
| Tombstone | A record marking a deletion, so sync doesn't resurrect data |

## Key Formulas / Rules

```
average RPS ≈ DAU × requests per user per day ÷ 86,400
peak RPS ≈ average × peak factor (often 2–10×)
backoff delay = random(0, min(cap, base × 2^attempt))     (full jitter)
retry only idempotent requests, only on timeouts / 5xx / 429
timeout ≠ failure → state is UNKNOWN → check status, don't redo
```

## Related Chapters

* [Big O](../../01-computer-science-foundations/04-big-o/README.md) — reasoning about growth in estimates
* [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md) — on-device storage budgets
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — races, atomicity and retries
* [Mobile Platform Interviews](../mobile-platform/README.md) — the device-level knowledge designs rely on
* [SDK Design Interviews](../sdk-design/README.md) — designing for other developers

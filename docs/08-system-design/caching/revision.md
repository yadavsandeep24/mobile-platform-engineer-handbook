# Caching — Revision Sheet

## Remember These Concepts

* A cache is a disposable copy that trades staleness for speed and lower load.
* Layers: memory → device disk / HTTP cache → CDN → server cache → database.
* Cache-aside is the default; write-through, write-back, write-around for writes.
* Evict with LRU / LFU / bytes; expire with TTL.
* Invalidate with TTLs, versioned keys, events, or ETag validation.
* HTTP: `max-age`, `stale-while-revalidate`, `ETag` → `304`, `public` / `private` / `no-store`.
* Origin load = miss rate × traffic: 90% → 99% hits = 10× less origin load.
* Prevent stampedes: coalescing, stale-while-refresh, jittered TTLs.
* Key = every input that changes the response; personal data never in shared caches.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Hit / miss | Found in cache / not found |
| TTL | Time an entry stays fresh |
| Cache-aside | App loads and stores on miss |
| Write-through / back / around | Write strategies |
| LRU / LFU | Eviction by recency / frequency |
| ETag | Version validator for conditional requests |
| 304 Not Modified | "Your cached copy is still valid" |
| Stale-while-revalidate | Serve stale now, refresh in background |
| Stampede | Many simultaneous misses on one key |
| Semantic cache | Reuse answers for similar AI queries |

## Key Formulas / Rules

```
average latency = h × hit + (1 − h) × miss
origin load     = (1 − h) × total requests
fresh if age < max-age; stale-serveable if age < max-age + stale-while-revalidate
key must include: resource, user (if personal), locale, version
personal → Cache-Control: private or no-store
```

## Related Chapters

* [CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md) — caching in hardware
* [HashMap](../../02-data-structures/09-hashmap/README.md) — LRU caches
* [Scalability](../scalability/README.md) — CDNs and reducing work
* [Offline Sync](../offline-sync/README.md) — durable data that isn't a cache

# Caching — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Default read pattern | Cache-aside |
| Default eviction | LRU bounded by bytes |
| Freshness | TTL / max-age |
| Validation | ETag → 304 |
| Mobile UX | Stale-while-revalidate |
| Never | Personal data in shared caches |

## HTTP Headers Quick Reference

| Header | Meaning |
| ------ | ------- |
| `Cache-Control: max-age=N` | Fresh for N seconds |
| `stale-while-revalidate=N` | Serve stale up to N s while refreshing |
| `public` / `private` | Shared caches allowed / device only |
| `no-store` | Never cache |
| `immutable` | Never revalidate (versioned assets) |
| `ETag` + `If-None-Match` | Validate → `304 Not Modified` |

## Hit Rate Quick Reference (2 ms hit, 200 ms miss)

| Hit rate | Latency | Origin share |
| -------: | ------: | -----------: |
| 90% | 21.8 ms | 10% |
| 95% | 11.9 ms | 5% |
| 99% | 4.0 ms | 1% |

## Caches by Platform

| Platform | HTTP cache | In-memory |
| -------- | ---------- | --------- |
| Android | OkHttp `Cache` | `LruCache` (bytes) |
| iOS | `URLCache` | `NSCache` (cost) |
| Flutter | HTTP client / packages | `ImageCache` limits |
| React Native | Native HTTP cache | Query libraries, module maps |

## Production Checklist

- [ ] Staleness tolerance decided per data type
- [ ] Keys include every response-shaping input, nothing more
- [ ] Personal responses `private` / `no-store`; CDN bypass for auth paths
- [ ] Immutable assets on versioned URLs with long max-age
- [ ] Coalesced misses and jittered TTLs
- [ ] In-memory caches bounded by bytes, trimmed on memory pressure
- [ ] Hit rates monitored per layer

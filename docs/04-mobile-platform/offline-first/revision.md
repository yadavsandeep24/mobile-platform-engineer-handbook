# Offline-First — Revision Sheet

## Remember These Concepts

* The local database is the single source of truth; the UI observes it; the network only writes to it.
* User writes go to the database + outbox in one transaction ([Offline Sync](../../08-system-design/offline-sync/README.md)).
* "Connected" isn't "online": use validated networks; respect metered and constrained connections.
* Connectivity APIs say when it's worth trying; requests still need timeouts, retries and the outbox.
* Storage by kind: key-value (settings), secure storage (secrets), database (records), files (media, models).
* Durable data in `filesDir` / Application Support; only re-creatable data in cache directories.
* Freshness: max-age (fresh), max-stale (show while refreshing); label old data.
* Migrations are explicit and tested; never destructive on databases with unsynced work.
* Downloads are a persistent state machine; eviction removes re-creatable data first, never pinned items.
* Sensitive caches: encrypted, time-stamped, wiped on logout.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Offline-first | Core features work from local data; network syncs in background |
| Single source of truth | One authoritative store the UI reads |
| Repository | Layer owning a dataset's reads, writes and refreshes |
| Validated network | System-confirmed internet access |
| Metered / constrained | Pay-per-use network / user asked to save data |
| max-age / max-stale | Freshness limits for cached data |
| Stale-while-revalidate | Show cached data while refreshing |
| Destructive migration | Dropping the database on schema mismatch |
| Pinned download | User-requested content never auto-evicted |
| LRU eviction | Remove least recently used items first |

## Key Formulas / Rules

```
age ≤ max-age                → show
max-age < age ≤ max-stale     → show + refresh (online) / show + banner (offline)
age > max-stale               → fetch first (online) / show + banner (offline)
evict: caches → prefetched (LRU) → ask user;  never: user work, pinned downloads
before large download: free space ≥ size + margin, network unmetered or user consent
indexed local read: O(log n + rows)
```

## Related Chapters

* [Offline Sync](../../08-system-design/offline-sync/README.md) — outboxes, cursors, conflicts
* [Caching](../../08-system-design/caching/README.md) — disposable copies and HTTP freshness
* [Android](../android/README.md) and [iOS](../ios/README.md) — background execution and storage
* [Performance](../performance/README.md) — storage, network and battery budgets

# Offline Learning — Revision Sheet

## Remember These Concepts

* Offline learning = content side; Offline Sync = edits and progress side.
* Packs with signed manifests (path, size, SHA-256 per asset).
* Pipeline: queue → constraints → Range download → hash while writing → atomic rename → record.
* Resume with `Range` + `If-Range`; on 200, start over.
* Updates: diff manifests by hash in O(a); keep old version until new is complete.
* Storage: cap = min(budget, free − reserve); plan in course order.
* Evict completed, least recently used, unpinned packs; never unsynced work.
* Durable locations, not caches; exclude iOS downloads from backup.
* Offline licences expire without check-ins; notes and progress remain.
* Signed packs make peer sharing safe; verify signature and hashes.
* Unmetered by default; sizes always visible.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Pack | Downloadable unit of content |
| Manifest | Signed list of assets with sizes and hashes |
| SHA-256 | Cryptographic hash used as a file fingerprint |
| Range request | Ask for part of a file |
| 206 Partial Content | Server sent the requested range |
| If-Range | Only honour Range if the file is unchanged |
| Atomic rename | All-or-nothing move within a filesystem |
| Reserve | Free space left for the phone itself |
| Persistent licence | DRM licence usable offline until expiry |

## Key Formulas / Rules

```
cap          = min(userBudget, freeSpace − reserve)
available    = cap − installed
diff         = keep if hash equal; download if new/changed; delete if absent
resume       = Range: bytes=<downloaded>-  + If-Range: <etag>
install      = write .part → hash → fsync → compare → rename → record
evict order  = completed ∧ ¬pinned, sorted by lastOpened ascending
```

## Related Chapters

* [Offline Sync](../../08-system-design/offline-sync/README.md) — syncing progress and edits
* [Caching](../../08-system-design/caching/README.md) — disposable copies vs durable downloads
* [HashMap](../../02-data-structures/09-hashmap/README.md) — O(1) lookups in manifest diffs
* [Video Learning](../video-learning/README.md) — lessons that get downloaded
* [Recommendation System](../recommendation-system/README.md) — choosing what to prefetch

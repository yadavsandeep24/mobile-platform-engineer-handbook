# Offline Learning — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Unit | Lesson or module pack |
| Trust | Signed manifest + SHA-256 per asset |
| Download | Queue, constraints, Range/If-Range, hash, atomic install |
| Update | Manifest diff by hash |
| Storage | Budget + reserve; LRU eviction; pinning |
| Licences | Persistent, expiring, renewed on check-in |
| Sharing | Peer copy accepted only after verification |

## Complexity

| Operation | Complexity |
| --------- | ---------: |
| Manifest diff | O(a) |
| Download asset | O(S) |
| Resume | O(S − downloaded) |
| SHA-256 while streaming | O(S), constant memory |
| Storage plan | O(n) |
| LRU eviction | O(p log p) |

## Platform Tools

| Platform | Background downloads | Storage location | Space check |
| -------- | -------------------- | ---------------- | ----------- |
| Android | WorkManager (unmetered, storage-not-low) | `filesDir` / `getExternalFilesDir` | `StorageManager.getAllocatableBytes` |
| iOS | Background `URLSession` download tasks | Application Support + `isExcludedFromBackup` | `volumeAvailableCapacityForImportantUsage` |
| Flutter | Plugins over native executors | `getApplicationSupportDirectory()` | Plugin over native APIs |
| React Native | Native download module + events | Document / Support directory | Native module |

## Production Checklist

- [ ] Manifests signed; public key in the app; every asset hashed
- [ ] Downloads resumable with Range + If-Range; 200 handled by restarting
- [ ] Hash while writing; fsync; atomic rename; then record
- [ ] Old pack version usable until the new one is fully installed
- [ ] Budget + reserve; course-order planning; clear "blocked" messages
- [ ] Eviction never touches unsynced work or pinned packs
- [ ] Durable storage, never caches; iOS backup exclusion
- [ ] Unmetered by default; sizes visible; mobile-data opt-in
- [ ] Licences expire and renew; peer packs verified
- [ ] Telemetry: offline availability, bytes per window, verification failures

# HashMap — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Lookup | Hash → bucket → compare few entries |
| Average cost | O(1) |
| Worst cost | O(n) (O(log n) with treeified buckets) |
| Resize | Double at load factor 0.75 |
| Key rules | Consistent `equals`/`hashCode`, immutable |
| Bounded variant | LRU cache |

## Complexity Quick Reference

| Operation | Average | Worst |
| --------- | ------: | ----: |
| put | O(1) amortized | O(n) |
| get / containsKey | O(1) | O(n) |
| remove | O(1) | O(n) |
| containsValue | O(n) | O(n) |
| iterate | O(capacity + n) | O(capacity + n) |
| resize | O(n) | O(n) |

## Maps by Platform

| Platform | Default | Ordered | Small / special | Cache |
| -------- | ------- | ------- | --------------- | ----- |
| Kotlin / Android | `HashMap` | `LinkedHashMap` (`mutableMapOf`) | `SparseArray`, `ArrayMap` | `LruCache` |
| Dart / Flutter | `Map` (`LinkedHashMap`) | default | `HashMap` (unordered) | `ImageCache` |
| Swift / iOS | `Dictionary` | — (sort keys) | — | `NSCache` |
| JS / React Native | `Map` | default | `WeakMap` | custom LRU |

## Production Checklist

- [ ] Keys are immutable with correct `equals`/`hashCode`
- [ ] Presize maps when the size is known
- [ ] Every cache has a bound (bytes or entries) and, if needed, a TTL
- [ ] Use `LruCache` / `NSCache` instead of unbounded maps
- [ ] Shared maps are confined, concurrent, or immutable snapshots
- [ ] Don't rely on `HashMap` / `Dictionary` iteration order
- [ ] Consider `SparseArray` / `ArrayMap` for small, hot Android maps

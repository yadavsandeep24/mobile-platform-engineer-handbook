# TreeSet — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Structure | Balanced BST (via `TreeMap`) |
| Elements | Unique, sorted by comparator |
| Cost | O(log n) per operation |
| Key queries | first, last, floor, ceiling, lower, higher, pollFirst, views |
| Gotcha | Comparator ties drop elements |
| Classic uses | Interval conflicts, next deadline, top k, earliest reminder |

## Complexity Quick Reference

| Operation | TreeSet | HashSet | Heap | Sorted array |
| --------- | ------: | ------: | ---: | -----------: |
| add | O(log n) | O(1) avg | O(log n) | O(n) |
| contains | O(log n) | O(1) avg | O(n) | O(log n) |
| remove(x) | O(log n) | O(1) avg | O(n) | O(n) |
| min / first | O(log n) | O(n) | O(1) | O(1) |
| pollFirst | O(log n) | O(n) | O(log n) | O(n) |
| floor / ceiling | O(log n) | O(n) | O(n) | O(log n) |
| rank | O(k) | — | — | O(log n) |

## Sorted Sets by Platform

| Platform | Type | Neighbor API |
| -------- | ---- | ------------ |
| Kotlin / Android | `TreeSet`, `sortedSetOf` | `floor`, `ceiling`, `headSet`, `pollFirst` |
| Kotlin (threads) | `ConcurrentSkipListSet` | same `NavigableSet` API |
| Dart / Flutter | `SplayTreeSet` (+ `SplayTreeMap` for neighbors) | `firstKeyAfter`, `lastKeyBefore` on the map |
| Swift / iOS | Sorted array | binary-search insert |
| JS / React Native | Sorted array | binary search; sort with `(a, b) => a - b` |

## Production Checklist

- [ ] Comparator has a unique tiebreaker
- [ ] Elements are immutable while in the set
- [ ] Overlap checks use floor and ceiling, not scans
- [ ] Time-ordered sets are pruned with `headSet(cutoff).clear()`
- [ ] Use a heap when only the min/max is needed
- [ ] Compound check-then-add is atomic under concurrency
- [ ] Leaderboard ranks use an order-statistic structure, not `headSet().size`

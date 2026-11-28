# TreeMap — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Structure | Balanced BST (red-black in Java) |
| Ordered queries | floor, ceiling, lower, higher, first, last, sub/head/tailMap |
| Cost | O(log n) per operation, O(log n + k) per range |
| Equality | Defined by the comparator |
| Static alternative | Sorted array + binary search |
| Persisted alternative | SQLite B-tree index |

## Complexity Quick Reference

| Operation | TreeMap | HashMap | Sorted array |
| --------- | ------: | ------: | -----------: |
| get | O(log n) | O(1) avg | O(log n) |
| put / remove | O(log n) | O(1) avg | O(n) |
| floor / ceiling | O(log n) | O(n) | O(log n) |
| first / last | O(log n) | O(n) | O(1) |
| range (k results) | O(log n + k) | O(n) | O(log n + k) |
| memory per entry | node (5 refs + color) | node + bucket | 1–2 array slots |

## Sorted Maps by Platform

| Platform | Type | Neighbor API |
| -------- | ---- | ------------ |
| Kotlin / Android | `TreeMap` / `sortedMapOf` | `floorKey`, `ceilingKey`, `subMap`, `descendingMap` |
| Dart / Flutter | `SplayTreeMap` | `firstKeyAfter`, `lastKeyBefore` |
| Swift / iOS | Sorted array | hand-written `lowerBound` |
| JS / React Native | Sorted array | hand-written binary search |
| Databases | Room / Core Data / Drift index | `WHERE … BETWEEN`, `ORDER BY`, `LIMIT` |

## Production Checklist

- [ ] Use a sorted structure only when queries need order
- [ ] Comparators break ties on a unique field; no subtraction comparisons
- [ ] Keys are immutable
- [ ] Static lookup tables are sorted arrays, sorted on the server
- [ ] Persisted range queries use indexes; check `EXPLAIN QUERY PLAN`
- [ ] Use keyset paging, not `OFFSET`, for long histories
- [ ] Binary search code is tested on empty, single, and boundary cases

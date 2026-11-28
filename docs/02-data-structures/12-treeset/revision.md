# TreeSet — Revision Sheet

## Remember These Concepts

* A sorted set keeps unique elements in order; `TreeSet` wraps a `TreeMap` (red-black tree).
* add, remove, contains, first, last, floor, ceiling, pollFirst: O(log n); ranges O(log n + k).
* The comparator defines uniqueness: `compare == 0` → treated as a duplicate.
* Always add a unique tiebreaker; keep elements immutable.
* `headSet`, `tailSet`, `subSet` are live views, not copies.
* Non-overlapping intervals: check only floor and ceiling neighbors.
* Heap if you only need the min; hash set for membership; sorted array for static data.
* Rank queries need an order-statistic tree (or Redis sorted sets).
* Dart: `SplayTreeSet`; Swift/JS: sorted arrays; concurrent: `ConcurrentSkipListSet`.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Sorted set | Unique elements in order |
| NavigableSet | Java interface with floor/ceiling/views |
| Floor / ceiling | Largest ≤ x / smallest ≥ x |
| Lower / higher | Largest < x / smallest > x |
| View | Live window onto part of a set |
| Half-open interval | [start, end): includes start, excludes end |
| Multiset | Set that allows duplicates |
| Order-statistic tree | BST storing subtree sizes for rank queries |
| Skip list | Layered linked list with O(log n) expected search |

## Key Formulas / Rules

```
overlap check for [s, e):
    floor   = largest booking with start ≤ s  → conflict if floor.end > s
    ceiling = smallest booking with start ≥ s → conflict if ceiling.start < e
top k:      add(x); if size > k: pollFirst()
prune:      headSet(cutoff).clear()
comparator: compareBy({ primary }, { uniqueId })
```

## Related Chapters

* [TreeMap](../11-treemap/README.md) — the tree underneath
* [HashSet](../10-hashset/README.md) — unordered sets
* [Heap](../13-heap/README.md) — min/max only, more compact
* [Priority Queue](../14-priority-queue/README.md) — scheduling by priority

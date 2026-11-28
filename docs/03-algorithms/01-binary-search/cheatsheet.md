# Binary Search — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Probe the middle, keep the half that can hold the answer |
| Needs | Sorted by the search key, O(1) indexing |
| Time | O(log n): ⌊log₂ n⌋ + 1 probes worst case |
| Space | O(1) iterative, O(log n) recursive |
| Forms | Exact match, lower bound, upper bound, predicate |
| Big idea | Any monotonic yes/no question → binary search on the answer |
| Main bugs | Mixed templates, `lo = mid`, overflow in `lo + hi`, unsorted input |

## The Template

```kotlin
var lo = 0; var hi = n                  // half-open
while (lo < hi) {
    val mid = (lo + hi) ushr 1
    if (!test(mid)) lo = mid + 1 else hi = mid
}
// lo = first index where test is true (n if none)
```

| Want | `test(mid)` |
| ---- | ----------- |
| Lower bound of x | `a[mid] >= x` |
| Upper bound of x | `a[mid] > x` |
| Last element ≤ x | upper bound − 1 |
| Exact match | lower bound, then check `a[lo] == x` |

## Complexity Quick Reference

| Operation | Time |
| --------- | ---: |
| Search sorted array | O(log n) |
| Count duplicates of x | O(log n) |
| Count in a range | O(log n) |
| Binary search on the answer | O(log R × cost of test) |
| Sort, then k searches | O(n log n + k log n) |
| Linear scan | O(n) |
| Insert into sorted array | O(n) |

## Platform APIs

| Platform | API | Missing key returns |
| -------- | --- | ------------------- |
| Kotlin / Java | `binarySearch`, `binarySearchBy`, `Collections.binarySearch` | `−(insertionPoint) − 1` |
| Android | `SparseArray`, `ArrayMap` use it internally | — |
| Dart | `package:collection` `binarySearch` / `lowerBound` | −1 / insertion point |
| Swift | None in stdlib; `swift-algorithms` `partitioningIndex(where:)` | insertion point |
| JavaScript | None built in; `findIndex` is linear | — |
| SQLite / Room | Indexed column (B-tree) | — |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| `while lo <= hi` with `hi = mid` | Use one template consistently |
| `lo = mid` | `lo = mid + 1` (or round `mid` up) |
| `(lo + hi) / 2` overflow | `lo + (hi - lo) / 2`, `Long` for value ranges |
| `>>> 1` on large JS numbers | `Math.floor((lo + hi) / 2)` |
| Data sorted by another key or comparator | Search with the same comparator; validate on load |
| Duplicates: "which one?" | Lower or upper bound, not exact match |
| Binary search on a linked list | Use an array, tree map or index |
| Non-monotonic predicate | Verify monotonicity; average noisy measurements |

## Production Checklist

- [ ] Data validated as sorted when it arrives from a server or config
- [ ] Same comparator for sorting and searching
- [ ] One shared, tested `lowerBound` / `firstTrue` helper
- [ ] Value-range searches use `Long` and the safe midpoint
- [ ] Boundary values (exact matches, one below, one above) unit-tested
- [ ] Database lookups use an index rather than loading and searching
- [ ] Linear scan kept for tiny arrays where it's simpler

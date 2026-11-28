# Sorting — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Goal | Order items by a key with a comparator |
| Stability | Equal items keep input order |
| Floor | ~n log₂ n comparisons for any comparison sort |
| Small or nearly sorted | Insertion sort (inside hybrids) |
| Production default | Platform sort (TimSort / dual-pivot quicksort) |
| Integer keys, small range | Counting sort, O(n + k) |
| Only the best k | Heap, O(n log k) |
| Live inserts | Binary-search the position, insert |

## Complexity Quick Reference

| Algorithm | Best | Average | Worst | Space | Stable |
| --------- | ---: | ------: | ----: | ----: | ------ |
| Insertion | O(n) | O(n²) | O(n²) | O(1) | Yes |
| Selection | O(n²) | O(n²) | O(n²) | O(1) | No |
| Merge | O(n log n) | O(n log n) | O(n log n) | O(n) | Yes |
| Quicksort | O(n log n) | O(n log n) | O(n²) | O(log n) | No |
| Heap sort | O(n log n) | O(n log n) | O(n log n) | O(1) | No |
| TimSort | O(n) | O(n log n) | O(n log n) | O(n) | Yes |
| Counting | O(n + k) | O(n + k) | O(n + k) | O(n + k) | Yes |

## Platform Sorts

| Platform | Call | Algorithm | Stable |
| -------- | ---- | --------- | ------ |
| Kotlin / Android | `sortedWith`, `sortBy`, `sortedBy` | TimSort | Yes |
| Kotlin primitives | `IntArray.sort()` | Dual-pivot quicksort | N/A |
| Dart | `List.sort` | Insertion + dual-pivot quicksort | **No** |
| Dart (stable) | `package:collection` `mergeSort` | Merge sort | Yes |
| Swift | `sort`, `sorted(by:)`, `sorted(using:)` | Merge-based (since Swift 5) | Yes in practice |
| JavaScript | `arr.sort(cmp)` | TimSort (V8) | Yes (ES2019+) |
| SQLite / Room | `ORDER BY` | Index order or internal sort | Add ID tie-breaker |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| `(a, b) -> a - b`, `(x - y).toInt()` | `compareBy`, `Long.compare`, `compareTo` |
| Comparator never returns 0 | Return 0 for equal items |
| Ties shuffle between runs or platforms | End with a unique ID tie-breaker |
| `[10, 9, 1].sort()` in JS | Always pass a comparator |
| `sort` mutates React state | `[...arr].sort(cmp)` |
| "Item 10" before "Item 2"; non-English names | Locale collation, numeric option |
| `localeCompare` with options per comparison | Reuse one `Intl.Collator` |
| Expensive key in comparator | Precompute keys once |
| Re-sorting for one new item | Binary-search insert / `SortedList` |
| Full sort for the top 10 | Heap of size 10, or `ORDER BY … LIMIT` |
| Big sort on the UI thread | Database sort, or background isolate / thread |

## Production Checklist

- [ ] Every sort order is total (unique tie-breaker)
- [ ] No subtraction comparators
- [ ] Display order uses collation; IDs and signatures use byte order
- [ ] Large lists sorted by the database or off the main thread
- [ ] Top-k uses a heap or `LIMIT`, not a full sort
- [ ] Live lists use binary-search inserts
- [ ] Cross-platform golden tests for shared orderings

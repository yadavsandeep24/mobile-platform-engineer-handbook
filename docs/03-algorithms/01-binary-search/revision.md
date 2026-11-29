# Binary Search — Revision Sheet

## Remember These Concepts

* Binary search probes the middle of a sorted window and keeps the half that can still hold the answer.
* Worst case ⌊log₂ n⌋ + 1 probes: 10 for a thousand, 20 for a million, 30 for a billion.
* Requirements: sorted by the **same key and comparator**, plus O(1) indexing.
* Lower bound = first `>= x`; upper bound = first `> x`; count of x = upper − lower.
* All forms are predicate search: find the first index where a monotonic test becomes true.
* Binary search on the answer: search over candidate values when "does v work?" flips once.
* Safe midpoint: `lo + (hi - lo) / 2` or `(lo + hi) ushr 1`.
* Iterative O(1) space; recursive O(log n) stack.
* Tiny arrays: linear scan ties or wins. Large arrays: binary search wins massively.
* One search on unsorted data: scan (O(n)) beats sort + search (O(n log n)).

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Probe | One look at `a[mid]` |
| Window | The range `lo..hi` where the answer can still be |
| Half-open interval | `lo until hi`: `lo` included, `hi` excluded |
| Loop invariant | A fact true before and after every iteration |
| Lower bound | First index with `a[i] >= x` (insertion point) |
| Upper bound | First index with `a[i] > x` |
| Insertion point | Where a missing value would go to keep the order |
| Monotonic predicate | A test that is false, then true, and never flips back |
| Binary search on the answer | Searching over candidate values instead of indexes |
| Bisect | Binary search over commits, builds or flags to find the first bad one |

## Key Formulas / Rules

```
Worst-case probes        = ⌊log₂ n⌋ + 1
Half-open template       lo = 0, hi = n, while lo < hi:
                           if !test(mid) lo = mid + 1 else hi = mid
Closed exact-match       lo = 0, hi = n - 1, while lo <= hi: lo = mid + 1 / hi = mid - 1
Safe mid                 lo + (hi - lo) / 2
Kotlin / Java missing    returns −(insertionPoint) − 1
"last ≤ x"               upperBound(x) − 1
Count in [from, to)      lowerBound(to) − lowerBound(from)
k searches on unsorted   sort once if k log n + n log n < k · n
```

## Related Chapters

* [Big O](../../01-computer-science-foundations/04-big-o/README.md) — what O(log n) means
* [CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md) — why tiny arrays favour linear scans
* [Arrays](../../02-data-structures/01-arrays/README.md) — O(1) indexing that binary search depends on
* [Sorting](../02-sorting/README.md) — producing sorted data
* [Prefix Sum](../05-prefix-sum/README.md) — running totals you can binary-search

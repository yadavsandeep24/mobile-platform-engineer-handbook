# Two Pointers — Revision Sheet

## Remember These Concepts

* Two pointers = two coordinated indexes; one pass instead of a nested loop.
* **Converging:** `left` at 0, `right` at n − 1; too small → `left++`, too big → `right--`. Needs sorted data.
* Safety argument: if `a[l] + a[r] > target`, `a[r]` is too big with every remaining partner.
* **Reader/writer:** copy kept elements to `write`; O(n) time, O(1) space, stable. Basis of `removeAll { }`.
* **One per sequence:** merge, intersect, difference, sync diff in O(n + m); works on streams.
* `removeAt` / `splice` inside a loop is O(n²).
* Hash set: pair search on unsorted data, O(n) time but O(n) memory.
* 3Sum: sort + n converging walks = O(n²).
* Three-way partition: `low`, `mid`, `high`; O(n), not stable.
* Both sequences must use the same ordering rule.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Converging pointers | Start at both ends, move towards each other |
| Reader / writer | One index reads every element, one marks the next write slot |
| Compaction | Moving kept elements forward to close gaps |
| Merge | Combining two sorted sequences into one |
| Intersection | Elements present in both sequences |
| Sync diff | Classifying keys as both, local-only, server-only |
| Stable | Keeps the original relative order of kept or equal elements |
| Three-way partition | Grouping into three categories in one pass |
| Changed span | Region between the common prefix and common suffix |

## Key Formulas / Rules

```
Pair search steps        ≤ n − 1
Reverse / palindrome     n / 2 comparisons
Merge / intersect / diff ≤ n + m steps
Reader/writer            write = 0; for read: if keep: a[write++] = a[read]
Dedupe sorted            keep if a[read] != a[write − 1]
3Sum                     O(n log n) sort + O(n²) walks
k-way merge              O(N log k) with a min-heap
```

## Related Chapters

* [Binary Search](../01-binary-search/README.md) — the other way to exploit sorted data
* [Sorting](../02-sorting/README.md) — producing sorted input, merge sort, reconciliation
* [Sliding Window](../03-sliding-window/README.md) — two pointers bounding a range
* [Fast & Slow Pointer](../06-fast-slow-pointer/README.md) — two pointers at different speeds
* [Dynamic Arrays](../../02-data-structures/02-dynamic-arrays/README.md) — why `removeAt` shifts elements

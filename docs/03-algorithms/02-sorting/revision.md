# Sorting — Revision Sheet

## Remember These Concepts

* Sorting orders items by a key and a comparator; sorted data enables binary search, merging and deduplication.
* **Stable** sorts keep equal items in input order; needed for multi-key sorting by successive sorts.
* Insertion sort: O(n²), O(n) on sorted input, best for tiny or nearly sorted arrays.
* Merge sort: O(n log n) always, stable, O(n) extra space.
* Quicksort: O(n log n) average, O(n²) worst, in place, unstable.
* Comparison sorts need at least log₂(n!) ≈ n log₂ n comparisons in the worst case.
* Counting / radix sort: O(n + k) for small integer keys, no comparisons.
* TimSort (JVM objects, V8): stable, adaptive, n − 1 comparisons on sorted input.
* Dart's `List.sort` is **not** stable; Swift's sort is merge-based since Swift 5.
* Comparators: never subtract, always return 0 for equal items, end with a unique tie-breaker.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Key | The value items are ordered by |
| Comparator | Returns negative / zero / positive for before / equal / after |
| Stable sort | Equal items keep their relative order |
| In-place sort | Needs only O(1) or O(log n) extra memory |
| Adaptive sort | Faster on partially sorted input |
| Inversion | A pair of items in the wrong order |
| Pivot | The value quicksort partitions around |
| Run | A stretch of input already in order (TimSort) |
| Total order | No two distinct items compare as equal |
| Collation | Locale-aware string ordering for humans |
| External merge sort | Sorting data larger than memory via sorted runs on disk |

## Key Formulas / Rules

```
Insertion sort comparisons ≈ n²/4 random, n − 1 sorted;  shifts = inversions
Merge sort: log₂ n levels × n work per level = O(n log n)
Comparison lower bound: log₂(n!) ≈ n log₂ n − 1.44 n
Quicksort worst case: n(n − 1)/2 comparisons, depth n
Counting sort: O(n + k), k = key range
Top-k with a heap: O(n log k)
Binary-search insert into sorted array: O(log n) compares + O(n) shift
```

## Related Chapters

* [Binary Search](../01-binary-search/README.md) — what sorted data makes possible
* [Two Pointers](../04-two-pointers/README.md) — merging and reconciling sorted lists
* [Heap](../../02-data-structures/13-heap/README.md) — heap sort and top-k selection
* [Big O](../../01-computer-science-foundations/04-big-o/README.md) — n log n versus n²
* [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md) — in-place versus copying sorts

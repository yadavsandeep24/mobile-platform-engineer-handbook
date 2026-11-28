# Prefix Sum — Revision Sheet

## Remember These Concepts

* `prefix[0] = 0`, `prefix[i + 1] = prefix[i] + a[i]`; n + 1 entries.
* Range sum of `a[l until r]` = `prefix[r] − prefix[l]`: O(1) after O(n) build.
* The leading zero removes the special case for ranges starting at 0.
* Count runs with sum k: hash map of prefix counts, starting `{0: 1}`; add `seen[prefix − k]`.
* Longest run with sum k: store the **first** index of each prefix value.
* Works with negative values (unlike sum-based sliding windows).
* Difference array: `diff[start] += d`, `diff[end] −= d`, then one prefix pass.
* 2D: `S[r2][c2] − S[r1][c2] − S[r2][c1] + S[r1][c1]`.
* Updates cost O(n); Fenwick tree for frequent updates (O(log n) both).
* Use `Long` / integer units: running totals overflow and floats cancel.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Prefix | The first i elements of a sequence |
| Prefix sum | Total of the first i elements |
| Range query | Sum over a contiguous range |
| Difference array | Array of changes; its prefix sum gives values |
| Summed-area table / integral image | 2D prefix sums |
| Fenwick tree (BIT) | Structure with O(log n) updates and prefix queries |
| Running balance | Prefix sum of signed amounts |
| Inclusive vs exclusive prefix | Whether `prefix[i]` includes element i |
| Cancellation | Precision loss when subtracting nearly equal floats |

## Key Formulas / Rules

```
Build                 prefix[i + 1] = prefix[i] + a[i]          O(n)
Range sum             prefix[r] − prefix[l]                      O(1)
Runs with sum k       count += seen[prefix − k]; seen[prefix]++  O(n)
Difference update     diff[s] += d; diff[e] −= d                 O(1)
2D build              S[r+1][c+1] = g[r][c] + S[r][c+1] + S[r+1][c] − S[r][c]
2D query              S[r2][c2] − S[r1][c2] − S[r2][c1] + S[r1][c1]
Int32 max in paise    2,147,483,647 ≈ ₹2.1 crore → use Long
```

## Related Chapters

* [Sliding Window](../03-sliding-window/README.md) — streaming windows; fails with negative values
* [Binary Search](../01-binary-search/README.md) — searching prefix sums (sampling, storage, chunking)
* [Arrays](../../02-data-structures/01-arrays/README.md) — the layout behind prefix arrays
* [HashMap](../../02-data-structures/09-hashmap/README.md) — counting prefix values
* [Dynamic Programming](../12-dynamic-programming/README.md) — prefix sums as the simplest DP table

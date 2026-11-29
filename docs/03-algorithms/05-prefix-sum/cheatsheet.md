# Prefix Sum — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Precompute running totals; ranges become subtractions |
| Layout | n + 1 entries, `prefix[0] = 0` |
| Range sum | `prefix[r] − prefix[l]` |
| Negative values | Fine (unlike sliding windows) |
| Runs with sum k | Prefix + hash map |
| Many range updates | Difference array |
| Grids | Summed-area table |
| Frequent updates | Fenwick / segment tree |

## Templates

```kotlin
// Build
val p = LongArray(a.size + 1)
for (i in a.indices) p[i + 1] = p[i] + a[i]
// Query [l, r)
val sum = p[r] - p[l]

// Count runs with sum k
val seen = HashMap<Long, Int>().apply { put(0L, 1) }
var pre = 0L; var count = 0
for (x in a) { pre += x; count += seen[pre - k] ?: 0; seen[pre] = (seen[pre] ?: 0) + 1 }

// Difference array
val diff = IntArray(n + 1)
for ((s, e, d) in updates) { diff[s] += d; diff[e] -= d }
```

## Complexity Quick Reference

| Operation | Time | Space |
| --------- | ---: | ----: |
| Build prefix array | O(n) | O(n) |
| Range sum | O(1) | — |
| Update one value | O(n) | — |
| Count runs with sum k | O(n) average | O(n) |
| u range updates + read all | O(u + n) | O(n) |
| 2D build / query | O(R·C) / O(1) | O(R·C) |
| Fenwick update / query | O(log n) / O(log n) | O(n) |

## Recognizing a Prefix Sum Problem

| Clue | Technique |
| ---- | --------- |
| "Total between any two dates / indexes" | Prefix array |
| "Number of subarrays summing to k" | Prefix + hash map |
| "Longest run with net zero" | Prefix + first-index map |
| "Add to every element in a range, many times" | Difference array |
| "Peak overlap / concurrency" | Difference array or sweep |
| "Offset of item i" (variable heights) | Prefix of heights |
| "Pick proportionally to weight" | Prefix of weights + binary search |
| "Sum of any rectangle" | Summed-area table |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| No leading zero, off-by-one | n + 1 entries, half-open ranges |
| `Int` running totals | `Long` / 64-bit integers |
| `Double` money totals | Integer minor units |
| Stale prefixes after edits | Rebuild, or Fenwick tree |
| Forgetting `seen[0] = 1` | Initialize with the empty prefix |
| Last index stored for "longest" | Store the first index |
| `getItemLayout` with unknown heights | Fix or measure heights first |

## Production Checklist

- [ ] 64-bit integer units for all cumulative totals
- [ ] Prefix arrays rebuilt (or versioned) when source data changes
- [ ] Deterministic ordering (tie-breakers) before computing running balances
- [ ] Rollups precomputed at write time for dashboards
- [ ] Fenwick/segment tree only when updates are frequent and n is large
- [ ] Boundary ranges (empty, full, single element) unit-tested

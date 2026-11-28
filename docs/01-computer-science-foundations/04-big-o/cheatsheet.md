# Big O — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Big O | How work grows with n — upper bound |
| Ω / Θ | Lower bound / tight bound |
| Cases | Best, average, worst — which input |
| Simplify | Keep the dominant term, drop constants |
| Sequential | Add: O(n) + O(n²) = O(n²) |
| Nested | Multiply: n × n = O(n²) |
| Halving | O(log n) |
| Amortized | Rare expensive steps averaged out |

## Growth at Real Sizes (steps)

| n | log n | n log n | n² |
| ---: | ---: | ---: | ---: |
| 1,000 | 10 | ~10,000 | 1,000,000 |
| 100,000 | 17 | ~1.7 M | 10 billion |
| 1,000,000 | 20 | ~20 M | 1 trillion |

## Key Formulas

```
1 + 2 + … + (n−1) = n(n−1)/2 → O(n²)
log₂ 1,000,000 ≈ 20     log₂ 1,000,000,000 ≈ 30
Doubling n: O(n) ×2 · O(n²) ×4 · O(n³) ×8
```

## Complexity Quick Reference

| Operation | Kotlin / Java | Dart | Swift | JS |
| --------- | :-----------: | :--: | :---: | :-: |
| Index access | O(1) | O(1) | O(1) | O(1) |
| Append | O(1) amort. | O(1) amort. | O(1) amort. | O(1) amort. |
| Insert / remove at front | O(n) | O(n) | O(n) | O(n) |
| `contains` on a list | O(n) | O(n) | O(n) | O(n) |
| Set / map lookup | O(1) avg | O(1) avg | O(1) avg | O(1) avg |
| Sorted map lookup | O(log n) `TreeMap` | O(log n) `SplayTreeMap` | — | — |
| Sort | O(n log n) | O(n log n) | O(n log n) | O(n log n) |
| String length | O(1) | O(1) | **O(n)** `count` | O(1) |

## Common Fixes

| Slow pattern | Complexity | Fix | New complexity |
| ------------ | ---------: | --- | -------------: |
| `contains` / `includes` on a list inside a loop | O(n × m) | Build a `HashSet` first | O(n + m) |
| Nested loop matching two lists by ID | O(n × m) | `associateBy` / map by ID | O(n + m) |
| String `+=` in a loop | O(n²) | `StringBuilder` / `buildString` / `join` | O(n) |
| `add(0, x)` / `removeAt(0)` in a loop | O(n²) | `ArrayDeque` / append + reverse | O(n) |
| Sort everything to get top k | O(n log n) | Heap of size k | O(n log k) |
| Unindexed query | O(n) | Database index | O(log n) |
| Build every list row | O(n) | Lazy lists (`LazyColumn`, `ListView.builder`, `FlatList`) | O(visible) |

## Production Checklist

- [ ] Know the largest realistic n for each feature (P99 and max users)
- [ ] No linear library calls inside loops over large data
- [ ] Per-frame and per-keystroke work is O(1) or O(visible), not O(n)
- [ ] Database queries on large tables use indexes
- [ ] Diffing and filtering of large lists run off the main thread
- [ ] Benchmarks at two data sizes catch superlinear regressions
- [ ] Untrusted input sizes are capped

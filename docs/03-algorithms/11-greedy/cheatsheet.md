# Greedy — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Locally best choice, never reconsidered |
| Shape | Sort by a rule, then one pass |
| Time | Usually O(n log n) |
| Correct when | Greedy-choice property + optimal substructure |
| Proof tool | Exchange argument |
| No proof? | Test against an exact solver |

## Template

```kotlin
val chosen = mutableListOf<Item>()
for (item in items.sortedWith(greedyRule)) {
    if (isCompatible(chosen, item)) chosen += item    // commit; never undone
}
```

## Greedy Rules That Work

| Problem | Rule | Time |
| ------- | ---- | ---: |
| Max non-overlapping intervals | Earliest finish | O(n log n) |
| Min rooms for intervals | By start; reuse earliest-free room (heap) | O(n log n) |
| Min maximum lateness | Earliest deadline | O(n log n) |
| Most items in a capacity | Smallest first | O(n log n) |
| Change, canonical coins | Largest first | O(k) |
| Fractional knapsack | Highest value per unit | O(n log n) |
| Minimum spanning tree | Cheapest safe edge (Kruskal / Prim) | O(E log E) |
| Shortest paths, w ≥ 0 | Closest unsettled node (Dijkstra) | O((V + E) log V) |
| Optimal prefix code | Merge two least frequent (Huffman) | O(n log n) |

## Greedy Rules That Fail

| Problem | Tempting rule | Counterexample | Use instead |
| ------- | ------------- | -------------- | ----------- |
| Max intervals | Earliest start | [0,10], [1,2], [3,4] | Earliest finish |
| Max intervals | Shortest first | [0,5], [4,6], [5,10] | Earliest finish |
| Change {1, 3, 4} | Largest first | 6 = 4+1+1 vs 3+3 | DP |
| 0/1 knapsack | Best ratio first | 86 vs 90 in the chapter | DP |
| Bin packing | First fit decreasing | Not always optimal | Accept, or solver |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| Rule doesn't match the objective | Write the objective first |
| Unproven rule shipped as "optimal" | Prove, or test vs exact; label heuristics |
| Floating-point times | Integer minutes / ms |
| Non-canonical denominations | DP, or verify with DP up to a bound |
| Feedback loops (routing) | Caps, smoothing, exploration |
| Ambiguous ties | Explicit tie-breakers |

## Production Checklist

- [ ] Objective defined precisely
- [ ] Proof or exact-solver comparison recorded
- [ ] Heuristics labelled in code and docs
- [ ] Integer units for times and money
- [ ] Deterministic tie-breaking
- [ ] Production metrics for heuristic quality

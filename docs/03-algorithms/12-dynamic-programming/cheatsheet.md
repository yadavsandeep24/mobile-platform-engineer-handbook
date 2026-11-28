# Dynamic Programming — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Store subproblem answers; never recompute |
| Needs | Optimal substructure + overlapping subproblems |
| Recipe | State, recurrence, base cases, order, reconstruction |
| Styles | Memoization (top-down), tabulation (bottom-up) |
| Cost | States × work per state |
| Memory trick | Rolling rows (lose reconstruction) |
| Main limit | Table size |

## Templates

```kotlin
// Edit distance, two rows
var prev = IntArray(m + 1) { it }; var cur = IntArray(m + 1)
for (i in 1..n) {
    cur[0] = i
    for (j in 1..m) cur[j] = minOf(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + if (a[i - 1] == b[j - 1]) 0 else 1)
    prev = cur.also { cur = prev }
}

// 0/1 knapsack, one row
val best = IntArray(W + 1)
for (i in sizes.indices) for (w in W downTo sizes[i]) best[w] = maxOf(best[w], best[w - sizes[i]] + values[i])
```

## Complexity Quick Reference

| Problem | Time | Space |
| ------- | ---: | ----: |
| Fibonacci | O(n) | O(1) |
| Edit distance | O(n·m) | O(m) value / O(n·m) edits |
| Bounded edit distance (≤ k) | O(k·n) | O(n) |
| LCS | O(n·m) | O(n·m) |
| Coin change (fewest) | O(k·A) | O(A) |
| Coin change (count ways) | O(k·A) | O(A) |
| 0/1 knapsack | O(n·W) | O(W) / O(n·W) to reconstruct |
| DP on a DAG | O(V + E) | O(V) |

## DP vs Greedy vs Backtracking

| If… | Use |
| --- | --- |
| A greedy choice is provably safe | Greedy |
| Subproblems overlap and the state space is small | DP |
| No overlap, or the state space is huge | Backtracking (small n) or a solver/heuristic |
| Need the number of solutions | DP (counting) |

## Platform Diffing

| Platform | API | Note |
| -------- | --- | ---- |
| Android | `DiffUtil` / `ListAdapter` | Myers' algorithm; cost grows with differences; runs off main thread in `ListAdapter` |
| iOS | `difference(from:)` → `CollectionDifference` | O(n·m) worst case; `inferringMoves()` |
| Flutter | `AnimatedList` + your diff | No built-in list diff |
| React Native | Keys + reconciliation | React diffs element trees by key, not by LCS |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| Recomputed subproblems | Memoize or tabulate |
| Upward knapsack loop | Iterate capacity downwards |
| Wrong loop order for counting | Coins outer = combinations; amounts outer = sequences |
| Table too large | Coarser units, bounded band, server |
| Need the solution, kept one row | Keep the full table or a choices table |
| Deep memoized recursion | Tabulate instead |
| Typo tolerance accepts other terms | Glossary check, length-scaled k |

## Production Checklist

- [ ] State count estimated at maximum realistic size
- [ ] Units chosen to keep tables small
- [ ] Reconstruction data kept when the solution is shown
- [ ] Tested against brute force on small inputs
- [ ] Heavy DPs run off the main thread
- [ ] Diff callbacks cheap and ID-based

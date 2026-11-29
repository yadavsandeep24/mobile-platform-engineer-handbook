# Dynamic Programming — Revision Sheet

## Remember These Concepts

* DP = solve each overlapping subproblem once, store it, build bigger answers from it.
* Needs optimal substructure + overlapping subproblems.
* Recipe: state → recurrence → base cases → evaluation order → reconstruction.
* Top-down (memoization) vs bottom-up (tabulation); same Big O.
* Evaluation order = a topological order of the state graph (must be acyclic).
* Time = states × work per state; memory = states stored.
* Rolling rows cut 2D memory to O(m) but lose reconstruction.
* 0/1 knapsack: loop capacity **downwards**; upwards = unbounded knapsack.
* Coin change and knapsack are pseudo-polynomial: units matter (rupees vs paise).
* Bounded edit distance (band of 2k + 1, early exit) answers "within k?" much faster.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| State | The parameters identifying a subproblem |
| Recurrence | How a state's answer follows from smaller states |
| Memoization | Caching results of a recursive function |
| Tabulation | Filling a table iteratively from base cases |
| Edit distance | Minimum insertions, deletions, replacements between strings |
| LCS | Longest common subsequence of two sequences |
| 0/1 knapsack | Maximize value under capacity, each item at most once |
| Pseudo-polynomial | Polynomial in a number's value, not its digit count |
| Rolling rows | Keeping only the rows still needed |
| Myers' algorithm | Diff algorithm whose cost depends on the number of differences |

## Key Formulas / Rules

```
Edit distance:  D[i][j] = min(D[i−1][j] + 1, D[i][j−1] + 1, D[i−1][j−1] + (a_i ≠ b_j))
LCS:            L[i][j] = L[i−1][j−1] + 1 if equal, else max(L[i−1][j], L[i][j−1])
Coin change:    best[a] = 1 + min over c of best[a − c]        O(k × A)
Ways (combos):  coins outer loop: ways[a] += ways[a − c]
0/1 knapsack:   for item: for w = W downTo s: best[w] = max(best[w], best[w − s] + v)
WER:            word-level edit distance ÷ reference word count
```

## Related Chapters

* [Greedy](../11-greedy/README.md) — the faster alternative when a greedy choice is provably safe
* [Backtracking](../10-backtracking/README.md) — exhaustive search when subproblems don't overlap
* [Topological Sort](../09-topological-sort/README.md) — evaluation order and DP on DAGs
* [Prefix Sum](../05-prefix-sum/README.md) — the simplest DP table
* [Two Pointers](../04-two-pointers/README.md) — linear diffs for sorted, keyed data

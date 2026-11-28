# Backtracking — Revision Sheet

## Remember These Concepts

* Backtracking = DFS over a tree of choices: choose, explore, unchoose.
* It checks partial solutions and abandons branches that can't succeed.
* Worst case is exponential: 2ⁿ subsets, n! permutations, kⁿ assignments.
* Pruning: feasibility checks and bounds (suffix sums); sort input so cuts come early.
* Ordering: most constrained variable first; it often matters more than anything else.
* Use one mutable partial solution; undo every change; copy only when recording.
* Skip equal options at the same node to avoid duplicate solutions.
* The number of solutions can itself be exponential: cap it.
* Ship with guardrails: input caps, budgets, cancellation, background threads, fallbacks.
* Consider DP (overlapping subproblems) or greedy (provably safe choices) first.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Partial solution | The choices made so far |
| Choice tree | All possible sequences of choices |
| Pruning | Cutting a branch that can't contain a solution |
| Feasibility check | Does the latest choice break a constraint? |
| Bound | Best-case test showing a branch can't succeed |
| Most constrained first | Assign the variable with the fewest options next |
| Graph coloring | Assign colors (slots) so adjacent nodes differ |
| NP-hard | No known algorithm solves every instance quickly |
| Node budget | Maximum number of search steps before stopping |

## Key Formulas / Rules

```
Subsets 2ⁿ · Permutations n! · Combinations C(n, k) · Assignments kⁿ
Each extra item doubles subset search: 20 → 30 items ≈ ×1,024
Template:  if complete: record copy
           for option: if consistent: choose; search(); unchoose
Bound (subset sum): stop if suffix[i] < remaining
Dedupe: at one node, skip v[j] when j > i and v[j] == v[j − 1]
```

## Related Chapters

* [DFS](../07-dfs/README.md) — the traversal backtracking is built on
* [Dynamic Programming](../12-dynamic-programming/README.md) — when subproblems overlap
* [Greedy](../11-greedy/README.md) — when one local choice is provably safe
* [Trie](../../02-data-structures/15-trie/README.md) — prefix pruning for word searches
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — running searches off the main thread

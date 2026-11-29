# Greedy — Revision Sheet

## Remember These Concepts

* Greedy = take the locally best choice, commit, never revisit; usually sort + one pass.
* Optimal only with the greedy-choice property + optimal substructure.
* Prove with an exchange argument, or test against an exact solver.
* Max non-overlapping intervals: earliest finish first (earliest start and shortest first fail).
* Min rooms = max overlap; assign with a min-heap of end times.
* Earliest deadline first minimizes maximum lateness.
* Largest-first change works for canonical systems (rupees), not for {1, 3, 4} or {1, 7, 10}.
* Fractional knapsack: greedy by ratio is optimal; 0/1 knapsack: it isn't (use DP).
* Smallest first maximizes the count of items that fit.
* Greedy decoding, BPE training, first-fit batching and routing are greedy heuristics.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Greedy choice | The locally best option at each step |
| Greedy-choice property | Some optimal solution contains the greedy choice |
| Optimal substructure | Optimal solutions contain optimal sub-solutions |
| Exchange argument | Transform any optimal solution into the greedy one without loss |
| Interval scheduling | Maximize non-overlapping intervals |
| Interval partitioning | Minimum resources to host all intervals |
| Canonical coin system | One where largest-first change is always optimal |
| Bin packing | Pack items into the fewest fixed-size bins (NP-hard) |
| Heuristic | A rule that's usually good but not guaranteed optimal |

## Key Formulas / Rules

```
Interval scheduling:  sort by end; accept if start ≥ lastEnd          O(n log n)
Rooms needed:         max over time of (#started − #ended)
EDF:                  sort by deadline → minimal maximum lateness
Change (canonical):   count_d = remaining ÷ d, largest d first        O(k)
Fractional knapsack:  sort by value/weight, take greedily, split last
First-fit decreasing: sort descending, place in first bin that fits
```

## Related Chapters

* [Dynamic Programming](../12-dynamic-programming/README.md) — exact answers when greedy fails
* [Backtracking](../10-backtracking/README.md) — exhaustive search for small hard problems
* [Sorting](../02-sorting/README.md) — the first step of most greedy algorithms
* [Heap](../../02-data-structures/13-heap/README.md) — room assignment, Huffman, Dijkstra
* [Union-Find](../../02-data-structures/17-union-find/README.md) — Kruskal's minimum spanning tree

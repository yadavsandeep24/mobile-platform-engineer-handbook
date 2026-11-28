# Big O — Revision Sheet

## Remember These Concepts

* Big O describes how work grows with input size n — not seconds on one machine.
* Keep the fastest-growing term; drop constants and smaller terms.
* O = upper bound, Ω = lower bound, Θ = tight bound.
* Best, average, and worst case are about *which input*; bounds are about *how cost grows*.
* Sequential code adds; nested code multiplies; halving gives log n.
* O(1) < O(log n) < O(n) < O(n log n) < O(n²) < O(2ⁿ) < O(n!).
* Amortized O(1): occasional expensive steps averaged over many cheap ones.
* Library calls count: `contains`, `indexOf`, `removeAt(0)`, string `+`, Swift `count` are O(n).
* Trading O(n) memory for a factor-of-n speedup (hash sets, indexes) is the most common fix.
* For small n, constants and cache behavior can matter more than Big O — measure.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| n | Input size |
| Basic step | An operation taking constant time |
| Big O | Upper bound on growth |
| Big Omega (Ω) | Lower bound on growth |
| Big Theta (Θ) | Tight bound: both upper and lower |
| Best / average / worst case | Cost for the luckiest / typical / unluckiest input |
| Amortized | Average cost per operation over a sequence |
| Logarithmic | Grows with the number of halvings: log₂ n |
| Quadratic | Grows with n²; typical of comparing all pairs |
| Recurrence | Equation relating cost at size n to smaller sizes |

## Key Formulas / Rules

```
f(n) = O(g(n))  ⇔  f(n) ≤ c · g(n) for all n ≥ n₀
1 + 2 + … + (n−1) = n(n−1)/2           → O(n²)
Halving from n to 1 takes log₂ n steps → O(log n)
T(n) = 2T(n/2) + O(n)                  → O(n log n)
T(n) = 2T(n−1) + O(1)                  → O(2ⁿ)
Doubling n: O(n) ×2 · O(n log n) ×~2.1 · O(n²) ×4 · O(n³) ×8
```

## Related Chapters

* [01 – Memory Fundamentals](../01-memory-fundamentals/README.md) — where O(1) array access comes from
* [02 – CPU Cache](../02-cpu-cache/README.md) — why equal Big O can mean very different speed
* [03 – Stack vs Heap](../03-stack-vs-heap/README.md) — recursion depth and stack space
* [05 – Space Complexity](../05-space-complexity/README.md) — the memory side of the same analysis

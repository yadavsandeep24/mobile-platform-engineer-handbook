# Fast & Slow Pointer — Revision Sheet

## Remember These Concepts

* Slow moves 1, fast moves 2. Fast reaches null → no cycle. They meet → cycle.
* Inside the loop the gap shrinks by 1 per step, so they meet within λ steps.
* Entrance: reset one pointer to the head, move both 1 step; they meet after μ steps.
* Loop length: walk once around from any loop node.
* Middle of a list: when fast reaches the end, slow is halfway.
* kth from the end: lead pointer k steps ahead, then move both.
* O(n) time, O(1) space; a visited set is O(n) space.
* Compare nodes with `===` / `identical`; keys and values with `==`.
* Many chains sharing tails: one coloring pass (O(n)) beats Floyd per chain.
* Multiple successors = a graph: use DFS with colors instead.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Single-successor chain | Each element has at most one "next" |
| Rho shape | A tail leading into a loop |
| μ (mu) | Tail length: steps from the start to the cycle entrance |
| λ (lambda) | Loop length |
| Floyd's algorithm | Tortoise-and-hare cycle detection |
| Brent's algorithm | Cycle detection with fewer function evaluations |
| Coloring pass | Marking nodes new / on path / done to validate many chains |
| Retain cycle | Objects strongly referencing each other in a loop (ARC leak) |
| Step cap | A maximum number of steps as a runtime safety net |

## Key Formulas / Rules

```
Phase 1:  slow = next(slow); fast = next(next(fast)); stop if fast ends or slow === fast
Meeting:  μ + a = k·λ  →  μ = k·λ − a
Phase 2:  a = head, b = meet; step both until equal → entrance (μ steps)
Phase 3:  count steps around the loop → λ
Detection time: O(μ + λ) ≤ O(n);  space O(1)
Middle:   while (fast != null && fast.next != null) → second middle for even n
```

## Related Chapters

* [Two Pointers](../04-two-pointers/README.md) — the general two-index technique
* [Linked List](../../02-data-structures/03-linked-list/README.md) — the structure most often checked
* [Circular Linked List](../../02-data-structures/05-circular-linked-list/README.md) — lists that loop on purpose
* [DFS](../07-dfs/README.md) — cycle detection in graphs with several successors
* [References](../../01-computer-science-foundations/06-references/README.md) — identity, ARC and retain cycles

# Coding Interviews — Revision Sheet

## Remember These Concepts

* A coding round is a proxy for real work: it scores problem solving, coding, verification and communication.
* The interviewer can only credit what you say out loud — narrate decisions, not keystrokes.
* Formats: algorithms, practical mobile, take-home, debugging, pair programming. Ask which one you're getting.
* Framework: clarify → examples → brute force → optimize → code → test → analyze.
* Optimizing means finding repeated work in the brute force and remembering it (often in a HashMap).
* Problem signals point to techniques: sorted → binary search; window → sliding window; top k → heap; dependencies → graph.
* Constraints point to a target complexity: 10⁵ suggests O(n log n) or better.
* Always state time **and** space complexity, with the reason.
* Test by tracing an example line by line, then edge cases: empty, one item, duplicates, boundaries, overflow.
* Money is integer minor units, never floating point.
* A tested simple solution plus a clear path to a better one beats an untested clever one.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Loop | The full set of interview rounds for one candidate |
| Brute force | The simplest correct solution, usually slow |
| Pattern | A reusable technique such as sliding window or two pointers |
| Edge case | An input at the boundary: empty, single, maximum, duplicate |
| Trace | Running the code by hand, tracking variable values |
| Rubric | The scoring dimensions and what each level looks like |
| Practical round | Building a real feature, often in an IDE |
| Take-home | A small project completed over a few days |
| LRU cache | Evicts the least recently used item; HashMap + doubly linked list |
| Debounce | Waiting for input to pause before acting |
| Token bucket | Rate limiter allowing bursts up to a capacity, refilled at a steady rate |

## Key Formulas / Rules

```
45-minute round ≈ 10 min clarify + approach · 20 min code · 10 min test + discuss
Constraint → target:  ~20 → O(2ⁿ) · ~5,000 → O(n²) · 10⁵–10⁶ → O(n log n) / O(n)
Brute force pairs: n(n−1)/2 → O(n²)
Split money: base = total / k, the first (total % k) people get base + 1
Sliding window: each element enters and leaves once → O(n)
```

## Related Chapters

* [Big O](../../01-computer-science-foundations/04-big-o/README.md) — the complexity analysis every round expects
* [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md) — the memory side of every answer
* [Arrays](../../02-data-structures/01-arrays/README.md) — binary search, two pointers and prefix sums
* [Dynamic Arrays](../../02-data-structures/02-dynamic-arrays/README.md) — amortized analysis
* [Mobile Platform Interviews](../mobile-platform/README.md) — the platform-depth round that often follows

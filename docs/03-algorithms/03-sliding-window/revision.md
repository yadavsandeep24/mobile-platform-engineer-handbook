# Sliding Window — Revision Sheet

## Remember These Concepts

* A sliding window keeps `left`, `right` and a summary; items enter on the right and leave on the left.
* Fixed windows (rolling sum, average, count): O(n), one add and one remove per step.
* Variable windows (expand and shrink): O(n) amortized; each item enters once and leaves once.
* "Shortest valid": grow until valid, shrink while valid. "Longest valid": grow, shrink until valid.
* Sum-based variable windows need **positive** values; negatives need prefix sums.
* Time windows: queue of timestamps, drop those older than `now − T`, use a monotonic clock.
* Sliding log limiter: exact, O(limit) memory. Fixed window counter: allows 2× bursts at boundaries.
* Monotonic deque: sliding window maximum/minimum in O(n).
* Running sums in integer units; floating-point sums drift and can lose small values.
* Kotlin's `windowed` re-reads every window: O(n·k).

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Window | A contiguous range of items, or a span of recent time |
| Summary | The state updated as items enter and leave (sum, counts, deque) |
| Fixed window | Window of constant size k |
| Variable window | Window that grows and shrinks to satisfy a condition |
| Amortized O(n) | Total work over the run is linear, even if one step does more |
| Sliding log | Rate limiter that stores each event's timestamp |
| Sliding window counter | Approximate limiter using current and previous interval counts |
| Monotonic deque | Deque kept in sorted order to answer window max/min |
| Ring buffer | Fixed array with a moving head; holds the last N items |
| Monotonic clock | A clock that never jumps backwards or forwards |
| EMA | Exponential moving average: O(1)-memory smoothing |

## Key Formulas / Rules

```
Fixed window:      sum += a[r]; if r ≥ k: sum -= a[r − k]
Variable window:   for r: add(a[r]); while valid: record; remove(a[l++])
Window length:     r − l + 1
Time window:       drop timestamps ≤ now − T, then count
Sliding counter:   estimate = current + previous × (1 − elapsed / T)
EMA:               avg = α·x + (1 − α)·avg
Work:              brute force O(n·k) or O(n²) → sliding O(n)
```

## Related Chapters

* [Two Pointers](../04-two-pointers/README.md) — the general two-index technique windows are built on
* [Prefix Sum](../05-prefix-sum/README.md) — range sums that also handle negative values
* [Deque](../../02-data-structures/08-deque/README.md) — the queue behind time windows and the monotonic deque
* [Circular Linked List](../../02-data-structures/05-circular-linked-list/README.md) — circular buffers
* [Big O](../../01-computer-science-foundations/04-big-o/README.md) — amortized analysis

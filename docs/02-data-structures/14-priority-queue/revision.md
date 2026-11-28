# Priority Queue — Revision Sheet

## Remember These Concepts

* A priority queue always returns the most urgent item; it's an abstract type, usually a binary heap.
* insert and poll O(log n); peek O(1); remove(item) O(n) in a plain heap.
* Heaps aren't stable — break ties with a sequence number.
* Never mutate priority in place: re-insert, use lazy deletion, or an indexed heap.
* Lazy deletion: mark cancelled, discard when polled; rebuild if stale entries pile up.
* Starvation: strict priority can block low work forever; aging or deadlines bound waits.
* Aging without corruption: fixed key = base × interval + enqueueTime.
* Timer queue: min-heap by due time, one timer for the head.
* `PriorityBlockingQueue` + `execute()`, not `submit()`.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Priority queue | ADT: insert, peek, poll most urgent |
| Stable ordering | Equal priorities leave in arrival order |
| Sequence number | Monotonic counter used as a tie-breaker |
| Lazy deletion | Mark and skip instead of searching |
| Indexed priority queue | Heap + item → index map; O(log n) updates |
| Decrease-key | Make an item more urgent |
| Starvation | Low-priority work never served |
| Aging | Waiting improves effective priority |
| Timer queue | Priority queue ordered by due time |
| Priority inversion | High-priority work blocked by low-priority work holding a resource |
| QoS | iOS quality-of-service scheduling class |

## Key Formulas / Rules

```
compare:         (priority, sequence)
aging key:       basePriority × agingInterval + enqueueTime   (ascending)
timer queue:     arm timer for peek().dueAt; on fire, poll while dueAt ≤ now
lazy deletion:   while top is cancelled: poll
rebuild when:    stale entries > live entries
```

## Related Chapters

* [Heap](../13-heap/README.md) — the implementation
* [Queue](../07-queue/README.md) — FIFO ordering
* [TreeSet](../12-treeset/README.md) — ordered alternative with removal by key
* [Graph](../16-graph/README.md) — Dijkstra's algorithm

# Queue — Revision Sheet

## Remember These Concepts

* A queue is FIFO: enqueue at the back, dequeue at the front.
* Dequeuing from index 0 of a plain array shifts everything — O(n).
* A ring buffer moves the head instead: O(1) at both ends, growth copies in queue order.
* Store `size` to tell empty from full.
* Linked queue: head + tail references; two-stack queue: amortized O(1).
* BFS = queue; DFS = stack.
* Bound queues; choose block, drop-oldest, or reject when full (backpressure).
* Main threads and event loops are FIFO queues; long tasks block everything behind them.
* Durable outbox + idempotency keys = safe offline payments.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| FIFO | First in, first out |
| Enqueue / dequeue | Add at back / remove from front |
| Ring buffer | Circular array with wrapping indexes |
| Backpressure | Slowing producers when consumers fall behind |
| Head-of-line blocking | A stuck front item stalls the rest |
| Dead-letter queue | Holding area for items that keep failing |
| Outbox | Persisted queue of outgoing work |
| Idempotency key | ID that lets the server ignore duplicate retries |
| Microtask queue | High-priority queue drained before each event |

## Key Formulas / Rules

```
back slot   = (head + size) % capacity
i-th item   = items[(head + i) % capacity]
dequeue     → x = items[head]; items[head] = null; head = (head + 1) % capacity; size--
two stacks  → dequeue: if outbox empty, move all inbox → outbox; pop outbox
queue growth per second = arrival rate − service rate
```

## Related Chapters

* [Stack](../06-stack/README.md) — last in, first out
* [Circular Linked List](../05-circular-linked-list/README.md) — wrapping structures
* [Deque](../08-deque/README.md) — both ends
* [Priority Queue](../14-priority-queue/README.md) — serve by priority, not arrival
* [Graph](../16-graph/README.md) — breadth-first search

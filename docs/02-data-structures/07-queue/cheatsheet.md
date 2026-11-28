# Queue — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Rule | First in, first out |
| Operations | enqueue, dequeue, peek — O(1) |
| Default implementation | Ring buffer |
| Trap | `removeAt(0)`, `removeFirst()` on arrays, JS `shift()` — O(n) |
| Classic uses | BFS, event loops, outboxes, uploads, schedulers |
| When full | Block, drop oldest, or reject |

## Complexity Quick Reference

| Operation | Naive array | Ring buffer | Linked | Two stacks |
| --------- | ----------: | ----------: | -----: | ---------: |
| enqueue | O(1) amortized | O(1) amortized | O(1) | O(1) |
| dequeue | O(n) | O(1) | O(1) | O(1) amortized |
| peek | O(1) | O(1) | O(1) | O(1) amortized |
| BFS | — | O(V + E) | O(V + E) | — |

## Queues by Platform

| Platform | In-memory | Concurrent / async | Durable |
| -------- | --------- | ------------------ | ------- |
| Kotlin / Android | `ArrayDeque` | `Channel`, `ArrayBlockingQueue` | WorkManager, Room outbox |
| Dart / Flutter | `ListQueue` | `StreamController` | `workmanager` plugin, SQLite |
| Swift / iOS | `Deque` (Swift Collections) | Serial `DispatchQueue`, `OperationQueue` | `BGTaskScheduler`, Core Data / SQLite |
| JS / React Native | Ring-buffer class | Event loop | SQLite / MMKV outbox |

## Production Checklist

- [ ] Use a ring buffer, never array-front removal, for large queues
- [ ] Bound in-memory queues and pick a full-queue policy
- [ ] Persist work that must survive process death
- [ ] Use idempotency keys so retries are safe
- [ ] Retry with backoff and jitter; dead-letter permanent failures
- [ ] Order per key (account, chat) to avoid head-of-line blocking
- [ ] Monitor depth and oldest-item age
- [ ] Keep long tasks off the main thread's queue

# Priority Queue — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Behavior | Poll returns the most urgent item |
| Implementation | Binary heap |
| Ties | Sequence number |
| Cancellation | Lazy deletion or indexed heap |
| Fairness | Aging or deadlines |
| Timers | Min-heap by due time, one timer |

## Complexity Quick Reference

| Operation | Heap | Indexed heap | Sorted array | Unsorted array |
| --------- | ---: | -----------: | -----------: | -------------: |
| insert | O(log n) | O(log n) | O(n) | O(1) |
| peek | O(1) | O(1) | O(1) | O(n) |
| poll | O(log n) | O(log n) | O(1) | O(n) |
| remove(item) | O(n) | O(log n) | O(n) | O(n) |
| change priority | O(n) | O(log n) | O(n) | O(1) |

## Priority Tools by Platform

| Platform | Data structure | Scheduling |
| -------- | -------------- | ---------- |
| Kotlin / Android | `PriorityQueue`, `PriorityBlockingQueue` | Executor + `execute()`, WorkManager expedited work |
| Dart / Flutter | `HeapPriorityQueue` | `SchedulerBinding.scheduleTask(…, Priority.idle)` |
| Swift / iOS | `Heap` (Swift Collections) | `queuePriority`, QoS, `Task(priority:)` |
| JS / React Native | Custom heap | `InteractionManager.runAfterInteractions` |

## Production Checklist

- [ ] Comparator uses (priority, sequence); no subtraction
- [ ] Priorities are immutable while queued
- [ ] Cancellation is O(1) (lazy) or O(log n) (indexed)
- [ ] Aging or deadlines prevent starvation; tested under urgent floods
- [ ] Timer queues arm one timer for the head
- [ ] `execute()` with `PriorityBlockingQueue`
- [ ] Wait time per priority level is monitored

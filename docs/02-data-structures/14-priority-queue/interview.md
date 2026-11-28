# Priority Queue — Interview Questions

## Beginner

1. What is a priority queue?
2. How is a priority queue different from a queue?
3. What data structure usually implements a priority queue, and why?
4. What do `peek` and `poll` cost in a heap-based priority queue?
5. Give three examples of priority queues in mobile apps.

## Intermediate

1. Why aren't equal-priority items served in arrival order, and how do you fix it?
2. Compare implementing a priority queue with an unsorted array, a sorted array, and a heap.
3. How do you cancel an item that's already in a priority queue?
4. What is a timer queue, and why does it need only one timer?
5. Why does `PriorityBlockingQueue` with `ThreadPoolExecutor.submit()` throw `ClassCastException`?

## Senior

1. What is starvation, and how does aging prevent it?
2. How does an indexed priority queue support decrease-key, and when do you need it?
3. What is priority inversion, and how do iOS and Android mitigate it?
4. How do Flutter's `SchedulerBinding` task priorities and iOS's `queuePriority` and QoS differ?
5. How would you implement aging without corrupting the heap?

## Staff Engineer

1. Design the download manager for an offline-first EdTech app.
2. Design a retry scheduler for payment status checks across millions of devices and a backend.
3. Design request scheduling for an AI service with free and paid tiers and both interactive and batch traffic.

---

# Model Interview Answers

## Beginner

### Q1. What is a priority queue?

**Answer**

A priority queue is a collection where each item has a priority, and removing an item always returns the most urgent one rather than the oldest. It supports inserting an item, peeking at the most urgent item, and polling (removing) it. It's an abstract data type — defined by behavior — and is usually implemented with a binary heap. Schedulers, download managers, and retry timers use it.

---

### Q2. How is a priority queue different from a queue?

**Answer**

A queue is first in, first out: items leave in arrival order. A priority queue orders items by priority, so a newly added urgent item can leave before items that have waited longer. With equal priorities, a well-designed priority queue falls back to arrival order. A queue suits fair processing of similar work; a priority queue suits work of differing urgency.

---

### Q3. What data structure usually implements a priority queue, and why?

**Answer**

A binary heap. It keeps the most urgent item at the root, so peeking is O(1), and both insertion and removal are O(log n) — a good balance when items arrive and leave continuously. It's stored compactly in an array. An unsorted array would make removal O(n), and a sorted array would make insertion O(n). Kotlin's `PriorityQueue` is a binary heap.

---

### Q4. What do `peek` and `poll` cost in a heap-based priority queue?

**Answer**

`peek` is O(1): it reads the root at index 0. `poll` is O(log n): it removes the root, moves the last element to the top, and sifts it down one path of the tree, whose height is about log₂ n. Insertion is also O(log n). Removing a specific item that isn't at the top costs O(n) because the heap must search for it.

---

### Q5. Give three examples of priority queues in mobile apps.

**Answer**

A download manager that fetches the lesson being watched before others; an image loader that loads on-screen thumbnails before prefetched ones; and a retry or reminder scheduler that processes the earliest due item next. Frameworks use them internally too: Flutter's scheduler runs tasks by priority, and iOS's `OperationQueue` orders ready operations by `queuePriority`.

---

## Intermediate

### Q1. Why aren't equal-priority items served in arrival order, and how do you fix it?

**Answer**

A binary heap only guarantees that each parent is at least as urgent as its children; the sift operations move elements around in ways that don't preserve insertion order among equals, so heaps aren't stable. To guarantee first-in-first-out among equal priorities, assign each item an increasing sequence number at insertion and compare by priority first and sequence second. The cost is one counter and one extra comparison.

---

### Q2. Compare implementing a priority queue with an unsorted array, a sorted array, and a heap.

**Answer**

An unsorted array inserts in O(1) (append) but must scan for the most urgent item, so peek and poll are O(n). A sorted array has the most urgent item at one end — O(1) peek and poll — but inserting requires shifting, O(n). A binary heap makes insert and poll O(log n) and peek O(1), which is best when insertions and removals are interleaved. A sorted array can win for tiny queues or when all items are known up front; a balanced tree wins when you need arbitrary removal by key.

---

### Q3. How do you cancel an item that's already in a priority queue?

**Answer**

Removing it directly from a heap requires finding it — O(n) — then fixing the heap. Lazy deletion is usually better: record the item as cancelled (in a set or with a flag) in O(1), and when `poll` returns a cancelled item, discard it and poll again. If cancellations are frequent, rebuild the heap occasionally so stale entries don't accumulate. Alternatively, an indexed heap keeps a map from item to array index and removes in O(log n).

---

### Q4. What is a timer queue, and why does it need only one timer?

**Answer**

A timer queue is a priority queue ordered by due time — a min-heap where the root is the next item to come due. The system only needs to wake up at the root's due time, so it arms a single OS timer for it. When that timer fires, it polls every item that's now due, processes them, and re-arms the timer for the new root. Thousands of pending retries or reminders therefore need one timer instead of thousands.

---

### Q5. Why does `PriorityBlockingQueue` with `ThreadPoolExecutor.submit()` throw `ClassCastException`?

**Answer**

`PriorityBlockingQueue` orders its elements by comparing them, so they must be `Comparable` (or a comparator must be supplied). `execute(task)` puts your `Runnable` into the queue as-is, so if your task class implements `Comparable`, it works. `submit(task)` wraps the task in a `FutureTask` to return a `Future`, and `FutureTask` isn't `Comparable`, so the queue fails when it tries to compare. Use `execute`, or override `newTaskFor` to return a comparable wrapper.

---

## Senior

### Q1. What is starvation, and how does aging prevent it?

**Answer**

Starvation happens when low-priority items never get served because higher-priority items keep arriving — the queue is working correctly by its rules, but some work waits forever. Aging improves an item's effective priority based on how long it has waited, so after enough time it outranks newer urgent work and gets served. That bounds the maximum wait. Alternatives include deadlines (earliest deadline first, with priority setting the deadline), reserved capacity per level, or weighted fair queuing. Verify the fix by monitoring the maximum and p99 wait per priority level.

---

### Q2. How does an indexed priority queue support decrease-key, and when do you need it?

**Answer**

An indexed priority queue keeps, alongside the heap array, a map from each item to its current index, updated on every swap during sifts. To change an item's priority, look up its index in O(1), update the priority, and sift up or down in O(log n); removal works the same way. You need it when priorities change often or items are removed often and lazy deletion would leave too many stale entries — for example Dijkstra's algorithm on dense graphs, or schedulers where tasks are re-prioritized as the user navigates.

---

### Q3. What is priority inversion, and how do iOS and Android mitigate it?

**Answer**

Priority inversion happens when a high-priority task waits for a resource, such as a lock, held by a low-priority task, and medium-priority tasks preempt the low-priority one — so the high-priority task is effectively delayed by medium-priority work. Priority inheritance fixes it by temporarily raising the lock holder's priority. On iOS, GCD and Swift concurrency propagate priority — for example, waiting on a queue or awaiting a task can boost the work being waited on — and `os_unfair_lock` supports priority inheritance; plain semaphores don't. On Android, the kernel scheduler and Java monitors don't generally do this for app threads, so avoid holding locks on low-priority threads that the main thread needs. Instruments and Perfetto system traces reveal inversions.

---

### Q4. How do Flutter's `SchedulerBinding` task priorities and iOS's `queuePriority` and QoS differ?

**Answer**

Flutter's `SchedulerBinding.scheduleTask` puts small callbacks into a priority queue that runs on the UI isolate between frames; priorities such as `touch`, `animation`, and `idle` decide which runs first, but all of them share one thread, so each task must be short. On iOS, `queuePriority` orders ready operations within one `OperationQueue`, while quality of service (`userInitiated`, `utility`, `background`) tells the operating system how to allocate CPU time, I/O, and energy across threads and processes. QoS affects actual thread scheduling; `queuePriority` and Flutter priorities only affect ordering within a queue.

---

### Q5. How would you implement aging without corrupting the heap?

**Answer**

The heap's order must not change while items wait, so don't recompute priorities in place. Instead, compute a fixed ordering key at insertion that already includes aging: for example `key = basePriority × agingInterval + enqueueTime`, ordered ascending. An item enqueued long ago has a small `enqueueTime`, so it eventually sorts ahead of newer items with better base priorities, and since the key never changes, the heap stays valid. Alternatively, use a few discrete levels with separate queues and periodically promote items that have waited too long, re-inserting them into a higher level.

---

## Staff Engineer

### Q1. Design the download manager for an offline-first EdTech app.

**Answer**

Persist download jobs (lesson ID, priority, enqueue time, state, bytes completed) in SQLite so they survive restarts, and schedule them with WorkManager or `BGTaskScheduler` under network and storage constraints. In memory, order runnable jobs in a priority queue keyed with aging (`base × interval + enqueueTime`) and a sequence tie-breaker. Run at most two downloads at once, use resumable HTTP range requests, and pause lower-priority downloads when a "watching now" job arrives rather than cancelling them. Respect Wi-Fi-only and data-saver settings, check free space before starting, and evict old downloads by LRU when storage is low. Expose progress via a `StateFlow` or stream for the UI. Monitor queue wait per priority, completion rate, retries, and bytes downloaded, and tune concurrency and aging remotely.

---

### Q2. Design a retry scheduler for payment status checks across millions of devices and a backend.

**Answer**

On each device, keep pending checks in a timer queue (min-heap by next attempt time) persisted with the payment record, arm one timer for the head, and use exponential backoff with full jitter capped at a maximum interval, so millions of devices don't retry in sync after an outage. Prefer push (webhooks to the backend, then a push notification or WebSocket to the app) and use polling only as a fallback. On the backend, store due times in an indexed table or a Redis sorted set keyed by due time, and have workers claim due entries atomically with leases so each retry runs once. Respect `Retry-After` headers and circuit breakers per payment provider. Every check is idempotent. Monitor the age of the oldest overdue retry, retry volume per provider, and success after N attempts, and alert when retries pile up.

---

### Q3. Design request scheduling for an AI service with free and paid tiers and both interactive and batch traffic.

**Answer**

Classify each request by tier and type, and give each class a latency target: paid interactive tightest, free interactive next, batch with hours of slack. Admit requests through per-tenant rate limits, then schedule with a priority queue keyed on deadline (arrival time plus the class's target) — earliest deadline first — so batch work runs when there's spare capacity but never starves, and reserve a share of capacity for paid tiers so free traffic spikes can't consume it. Within a model server, batch requests together for GPU efficiency, preferring requests with similar lengths, and use estimated output length for shortest-job-first ordering within a class. Shed load gracefully: return retry hints to free-tier requests before paid ones miss SLOs. Monitor queue wait, deadline misses, and utilization per class, and test with traffic replays before changing weights.

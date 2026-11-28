# Priority Queue — Homework

## Exercise 1

Insert these tasks into a priority queue ordered by (priority, sequence), where smaller priority is more urgent: A(p2), B(p0), C(p1), D(p0), E(p2), F(p1). Sequence numbers follow insertion order starting at 1. Give the poll order.

## Exercise 2

The same tasks are inserted into a heap ordered **only** by priority. Explain why the poll order among equal priorities might differ from Exercise 1, and why this matters for a payment retry queue.

## Exercise 3

A timer queue holds retries due at 10:00:05, 10:00:02, 10:00:09, and 10:00:02. At 10:00:00 a timer is armed. For what time? When it fires, which entries are polled? Then the second of those fails and is re-inserted with a 4-second backoff. When is the next timer?

## Exercise 4

A download manager uses strict priority. Every 10 seconds a new priority-0 download arrives, and each download takes 12 seconds. A priority-2 download was queued at time 0. When does it start? Propose an aging key that guarantees it starts within 2 minutes.

## Exercise 5

Find the bug and fix it.

```kotlin
val executor = ThreadPoolExecutor(2, 2, 0, TimeUnit.SECONDS, PriorityBlockingQueue())

class Job(val priority: Int) : Runnable, Comparable<Job> {
    override fun run() { /* … */ }
    override fun compareTo(other: Job) = priority - other.priority
}

val future = executor.submit(Job(1))
```

---

# Model Homework Answers

### Exercise 1

| Task | Priority | Seq |
| ---- | -------: | --: |
| A | 2 | 1 |
| B | 0 | 2 |
| C | 1 | 3 |
| D | 0 | 4 |
| E | 2 | 5 |
| F | 1 | 6 |

Poll order: **B, D, C, F, A, E** — by priority, and by sequence within each priority.

---

### Exercise 2

Without a sequence number, the heap only guarantees that a parent is no less urgent than its children. Sifting moves elements along paths in ways that ignore arrival order, so D could come out before B, or F before C — the result depends on the exact sequence of swaps.

For payment retries, arrival order often encodes fairness and correctness: the earlier failed payment should be retried first, and for the same account, retries may need to stay in order. Unstable ties can retry a newer payment before an older one. Adding the sequence number makes the order deterministic.

---

### Exercise 3

The heap's root is the earliest due time: arm the timer for **10:00:02**.

When it fires, poll every entry due at or before 10:00:02: **both** 10:00:02 entries (in sequence order). The remaining entries are 10:00:05 and 10:00:09.

The second one fails and is re-inserted at 10:00:02 + 4 s = 10:00:06. The heap now holds 10:00:05, 10:00:06, and 10:00:09, so the next timer is armed for **10:00:05**.

---

### Exercise 4

Under strict priority, a priority-0 download is always waiting: one arrives every 10 seconds, but each takes 12 seconds, so the backlog of urgent work never empties. The priority-2 download **never starts**.

Aging key, computed once at insertion: `key = priority × interval + enqueueTime`, ordered ascending (ties broken by sequence).

Everything with a smaller key runs first. With interval = 60 s, the priority-2 download has key 120, so every priority-0 download that arrived before t = 120 (at t = 0, 10, …, 110: 12 downloads × 12 s = 144 s of work) goes ahead of it. It starts at about 144 s, which misses the target.

With interval = **45 s**, its key is 90. Only the 9 urgent downloads that arrived at t = 0, 10, …, 80 have smaller keys: 9 × 12 s = 108 s of work. It starts at about **108 seconds**, within 2 minutes. In general, choose the interval from the expected rate of urgent work, and verify it by measuring the maximum wait per priority.

---

### Exercise 5

Two bugs:

1. `submit()` wraps `Job` in a `FutureTask`, which isn't `Comparable`, so `PriorityBlockingQueue` throws `ClassCastException` once it must compare queued tasks. Use `execute()` (or override `newTaskFor` to return a comparable `FutureTask`).
2. `priority - other.priority` can overflow for extreme values; use `compareValues` or `Integer.compare`, and add a sequence number for stable ordering.

```kotlin
private val seqGen = AtomicLong()

class Job(val priority: Int) : Runnable, Comparable<Job> {
    private val seq = seqGen.getAndIncrement()
    override fun run() { /* … */ }
    override fun compareTo(other: Job) = compareValuesBy(this, other, { it.priority }, { it.seq })
}

executor.execute(Job(1))
```

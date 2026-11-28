# Concurrency Basics — Revision Sheet

## Remember These Concepts

* Concurrency = overlapping tasks; parallelism = tasks at the same instant on different cores.
* Processes isolate memory; threads share the heap; coroutines are light tasks on threads.
* The main thread draws and handles input — never block it.
* Race conditions: read-modify-write (`count++`) and check-then-act.
* Synchronization gives atomicity, visibility, and ordering.
* `@Volatile` = visibility and ordering, not atomicity.
* Prefer immutability, confinement, and message passing; then atomics; then locks.
* Deadlock needs a circular wait — take locks in one global order.
* Amdahl's law: the serial part caps speedup.
* Dart and JS are single-threaded but still race across `await`; Swift actors are re-entrant at `await`.
* Structured concurrency: tasks belong to scopes, and cancellation flows down.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Thread | OS-scheduled execution unit with its own stack |
| Coroutine | Runtime-scheduled task that suspends without blocking a thread |
| Context switch | Saving one thread's state and restoring another's |
| Race condition | Result depends on timing of concurrent operations |
| Data race | Unsynchronized concurrent access, at least one a write |
| Atomic | Happens as one indivisible step |
| Happens-before | Guarantee that one action is visible to another |
| Mutex / lock | Allows one task at a time into a critical section |
| Compare-and-set (CAS) | Atomic "update only if unchanged" instruction |
| Deadlock | Tasks waiting on each other forever |
| Confinement | State touched by only one thread or actor |
| Actor | Object that processes one call at a time |
| Structured concurrency | Tasks scoped to a parent with shared cancellation |
| Backpressure | Slowing or rejecting producers when consumers fall behind |
| Single-flight | Many callers share one in-progress operation |

## Key Formulas / Rules

```
Amdahl: speedup = 1 / ((1 − p) + p / n)       p = 0.9, n = 8 → ≈ 4.7×, max 10×
CPU-bound pool ≈ number of cores; I/O-bound → more threads or coroutines
Deadlock prevention: one global lock order
Check-then-act → make it one atomic step (CAS, lock, or set before the first await)
```

## Related Chapters

* [02 – CPU Cache](../02-cpu-cache/README.md) — coherence, visibility, and false sharing
* [03 – Stack vs Heap](../03-stack-vs-heap/README.md) — thread stacks vs coroutine continuations
* [06 – References](../06-references/README.md) — shared mutable state and immutable values
* [04 – Big O](../04-big-o/README.md) — why parallelism doesn't change complexity

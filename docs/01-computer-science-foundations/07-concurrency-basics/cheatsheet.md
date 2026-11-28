# Concurrency Basics — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Concurrency | Overlapping tasks |
| Parallelism | Simultaneous tasks on several cores |
| Main thread | Input and drawing only |
| Race condition | Timing-dependent bug |
| Atomicity / visibility / ordering | What synchronization guarantees |
| `@Volatile` | Visibility, not atomicity |
| Deadlock | Circular wait on locks |
| Amdahl's law | Serial part caps speedup |

## Choosing a Tool

| Situation | Tool |
| --------- | ---- |
| Data never changes | Immutable values — no sync needed |
| State used by one screen | Confine to the main thread |
| Single counter or flag | `AtomicInteger` / `AtomicBoolean` |
| Replace a state object | `MutableStateFlow.update { it.copy(...) }` |
| Multi-step update in coroutines | `Mutex.withLock` |
| Pass data between tasks | `Channel` / `Flow` / isolate messages |
| Limit parallelism | `Semaphore`, `limitedParallelism(n)` |
| Expensive op many callers trigger | Single-flight (mutex + re-check) |

## Platforms

| | Kotlin / Android | Dart / Flutter | Swift / iOS | JS / React Native |
| --- | --- | --- | --- | --- |
| Lightweight tasks | Coroutines | `Future` / `async` | `Task`, `async let` | Promises / `async` |
| Parallelism | Dispatchers | Isolates | Task groups, GCD | Native modules |
| UI confinement | `Dispatchers.Main` | Main isolate | `@MainActor` | JS + UI threads |
| State protection | `Mutex`, atomics | Single thread per isolate | Actors, `Sendable` | Single JS thread |
| Scope / cancellation | `viewModelScope`, `coroutineScope` | `mounted` checks, cancel subscriptions | Task cancellation | `AbortController` |
| Race detection | Stress tests, Lincheck | Tests with fake async | Thread Sanitizer | Tests with fake timers |

## Key Formulas

```
Amdahl: 1 / ((1 − p) + p / n)
p = 0.9: 2 cores 1.8× · 4 cores 3.1× · 8 cores 4.7× · max 10×
```

## Complexity Quick Reference

| Operation | Approximate cost |
| --------- | ---------------: |
| Uncontended atomic / lock | ~10–50 ns |
| Contended lock | µs |
| Thread context switch | ~1–10 µs |
| Thread stack | ~0.5–1 MB reserved |
| Suspended coroutine | bytes–KB |

## Production Checklist

- [ ] No network, disk, or heavy CPU work on the main thread (StrictMode, Main Thread Checker)
- [ ] Every coroutine or task belongs to a lifecycle-bound scope; no `GlobalScope`
- [ ] Shared mutable state has one owner, or is guarded by an atomic or mutex
- [ ] Check-then-act sequences are atomic
- [ ] Locks taken in a consistent order; no suspending calls inside `synchronized`
- [ ] Parallelism and queues are bounded
- [ ] Payments use idempotency keys; token refresh is single-flight
- [ ] Race tests: Thread Sanitizer, stress tests, deterministic coroutine tests

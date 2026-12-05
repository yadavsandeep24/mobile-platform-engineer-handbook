# Kotlin Coroutines — Revision Sheet

## Remember These Concepts

* `suspend` functions compile to state machines; a `Continuation` holds saved state; `COROUTINE_SUSPENDED` frees the thread.
* `CoroutineContext` = `Job` + dispatcher + name + exception handler, combined with `+` and inherited by children.
* Builders: `launch` (Job), `async` (Deferred), `runBlocking` (blocks — tests/main only), `coroutineScope`, `supervisorScope`, `withContext`.
* Structured concurrency: parents wait for children; cancellation flows down; failures flow up unless supervised.
* Cancellation is cooperative: suspending calls check; CPU loops need `ensureActive()`/`yield()`; cleanup that suspends needs `NonCancellable`.
* `launch` exceptions → root `CoroutineExceptionHandler` (or crash); `async` exceptions → thrown at `await()`.
* Dispatchers: `Main` (UI), `Default` (CPU), `IO` (blocking), `limitedParallelism(n)` (bounded view).
* Flow: cold, sequential, context-preserving; `flowOn` moves upstream; `catch` handles upstream errors only.
* Backpressure: suspend (default), `buffer`, `conflate`, `collectLatest`.
* Hot: `StateFlow` (one value), `SharedFlow` (replay cache); `stateIn`/`shareIn` with `SharingStarted`.
* Channels: each element to exactly one receiver; close them.
* Shared state: `Mutex` (not reentrant), confinement, atomics / `MutableStateFlow.update`.
* Android: `viewModelScope`, `repeatOnLifecycle(STARTED)`, `collectAsStateWithLifecycle`, `CoroutineWorker`.
* Tests: `runTest`, virtual time, injected `TestDispatcher`s, `Dispatchers.setMain`.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Continuation | Object representing "the rest of the computation", resumed with a result |
| Suspension point | A call to a suspend function where the coroutine may pause |
| Job | Handle to a coroutine's lifecycle and position in the tree |
| SupervisorJob | Job whose children fail independently |
| Main-safe | Safe to call from the main thread; switches dispatchers internally |
| Cold / hot flow | Runs per collector / runs independently and multicasts |
| Backpressure | Handling a producer that is faster than its consumer |
| Conflation | Keeping only the newest unprocessed value |
| Confinement | Restricting state to one thread or single-parallelism dispatcher |
| Virtual time | Test clock that skips `delay`s deterministically |

## Key Formulas / Rules

```
child fails → cancel parent → cancel siblings → parent rethrows   (unless SupervisorJob / supervisorScope)
cancellation: parent → all descendants, always (supervision doesn't stop it)
handler only at the root; async errors surface at await()
catch specific exceptions in suspend code; never swallow CancellationException
flowOn affects operators ABOVE it; collect runs in the collector's context
plain: n·(produce + consume)    buffer: ≈ first produce + n·consume
UI: private MutableStateFlow → stateIn(viewModelScope, WhileSubscribed(5_000), initial) → repeatOnLifecycle
```

## Related Chapters

* [Kotlin](../kotlin/README.md) — the coroutine and Flow basics this chapter builds on
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threads, races, locks and deadlocks
* [Android](../../04-mobile-platform/android/README.md) — lifecycles, the main thread and ANRs
* [Kotlin Multiplatform](../../04-mobile-platform/kotlin-multiplatform/README.md) — coroutines shared with iOS
* [Java](../java/README.md) — threads, executors and the Java Memory Model underneath

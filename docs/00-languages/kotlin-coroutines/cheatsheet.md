# Kotlin Coroutines — Cheat Sheet

## At a Glance

| Need | Use |
| ---- | --- |
| Start work owned by a screen | `viewModelScope.launch { }` |
| Run things in parallel and combine | `coroutineScope { async {…}; async {…} }` |
| Partial results when some fail | `supervisorScope { }` |
| Blocking I/O | `withContext(Dispatchers.IO) { }` |
| Bound concurrency | `Semaphore(n)` or `dispatcher.limitedParallelism(n)` |
| Deadline | `withTimeout` / `withTimeoutOrNull` |
| Wrap a callback | `suspendCancellableCoroutine` / `callbackFlow` |
| UI state | `StateFlow` + `stateIn(…, WhileSubscribed(5_000), …)` |
| Collect in UI | `repeatOnLifecycle(STARTED)` / `collectAsStateWithLifecycle()` |
| Guaranteed background work | WorkManager `CoroutineWorker` |

## Builders

| Builder | Returns | Blocks thread? | Failure goes to |
| ------- | ------- | -------------- | --------------- |
| `launch` | `Job` | No | Parent / root handler |
| `async` | `Deferred<T>` | No | Parent; also thrown at `await()` |
| `runBlocking` | `T` | **Yes** | Caller |
| `coroutineScope` | `T` | No | Caller (siblings cancelled) |
| `supervisorScope` | `T` | No | Each child handles its own |
| `withContext` | `T` | No | Caller |

## Flow Operators by Purpose

| Purpose | Operators |
| ------- | --------- |
| Transform | `map`, `filter`, `transform`, `scan`, `distinctUntilChanged` |
| Limit | `take`, `first`, `takeWhile`, `drop` |
| Combine | `zip`, `combine`, `merge`, `flatMapConcat` / `Merge` / `Latest` |
| Context | `flowOn`, `buffer`, `conflate`, `collectLatest` |
| Errors / lifecycle | `catch`, `retry`, `onCompletion`, `onEach`, `onStart` |
| Make hot | `stateIn`, `shareIn` |

## Costs

| Operation | Cost |
| --------- | ---: |
| Launch | O(1), small allocation |
| Suspend / resume | O(1) |
| Cancel a tree of n | O(n) |
| Flow, k operators, n items | O(k·n) |
| `buffer(c)` | O(c) memory |
| `Channel.UNLIMITED` | Unbounded memory |

## Production Checklist

- [ ] No `GlobalScope`, no `runBlocking` in app code
- [ ] Scopes and dispatchers injected; tests use `runTest`
- [ ] Every suspend function main-safe
- [ ] No broad `catch` / `runCatching` swallowing `CancellationException`
- [ ] CPU loops call `ensureActive()` or `yield()`
- [ ] Root scopes have a `CoroutineExceptionHandler` that reports
- [ ] Flows collected with `repeatOnLifecycle` / `collectAsStateWithLifecycle`
- [ ] Hot flows use `WhileSubscribed` unless they must run forever
- [ ] Bounded buffers and channels; channels closed
- [ ] Long-lived coroutines named for debugging

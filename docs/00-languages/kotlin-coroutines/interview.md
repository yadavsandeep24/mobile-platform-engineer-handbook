# Kotlin Coroutines — Interview Questions

## Beginner

1. What problem do coroutines solve compared with threads and callbacks?
2. What does the `suspend` keyword mean?
3. What is the difference between `launch` and `async`?
4. What are `Dispatchers.Main`, `Dispatchers.IO` and `Dispatchers.Default` for?
5. What does it mean that cancellation is cooperative?

## Intermediate

1. How does a suspend function work under the hood?
2. What is a `CoroutineContext`, and how do children inherit it?
3. What is the difference between `coroutineScope` and `supervisorScope`?
4. Explain `flowOn`, and why you can't use `withContext` inside a `flow { }` builder.
5. Compare `buffer`, `conflate` and `collectLatest`.

## Senior

1. Explain exception propagation for `launch` vs `async`, and where `CoroutineExceptionHandler` applies.
2. How do you collect flows safely in Android UI, and what goes wrong otherwise?
3. When would you use `stateIn` vs `shareIn`, and how do you choose `SharingStarted`?
4. How do you protect shared mutable state in coroutine code?
5. How do you test coroutine code deterministically?

## Staff Engineer

1. Design the coroutine architecture (scopes, dispatchers, error handling, testing) for a large Android app.
2. Design a payment-status API in an SDK using coroutines, with timeouts, cancellation and observability.
3. After a coroutine migration, production shows ANRs, leaked screens and battery drain. How do you find and fix the causes at scale?

---

# Model Interview Answers

## Beginner

### Q1. What problem do coroutines solve compared with threads and callbacks?

**Answer**

Apps spend most of their time waiting for the network, disk or user, and the main thread must stay free while they wait. Threads are expensive — each has its own stack and scheduling cost — so you can't have thousands, and they have no built-in cancellation. Callbacks avoid blocking but lead to nested code, lost errors and manual cleanup. Coroutines let you write waiting code in a straight line, suspend without holding a thread, and cancel whole groups of work together when, for example, a screen closes.

---

### Q2. What does the `suspend` keyword mean?

**Answer**

`suspend` marks a function that may pause its execution without blocking the thread it runs on, and resume later with a result. While it's paused, the thread can do other work, such as drawing the UI. A suspend function can only be called from another suspend function or from a coroutine. Calling it looks like a normal function call, which keeps asynchronous code easy to read.

---

### Q3. What is the difference between `launch` and `async`?

**Answer**

Both start a new coroutine inside a scope. `launch` returns a `Job` and is used when you don't need a result — for example, saving a file. `async` returns a `Deferred<T>`, and calling `await()` gives you the result when it's ready, so it's used to run several things at once and combine their results. Errors in `launch` go to the parent straight away; errors in `async` are also delivered when you call `await()`.

---

### Q4. What are `Dispatchers.Main`, `Dispatchers.IO` and `Dispatchers.Default` for?

**Answer**

A dispatcher decides which thread or threads a coroutine runs on. `Dispatchers.Main` is Android's UI thread, used for updating views and light work. `Dispatchers.IO` is a large pool for blocking input/output such as files, databases and blocking network calls. `Dispatchers.Default` is sized to the number of CPU cores and is for computation like parsing or sorting. You switch between them for a block of code with `withContext`.

---

### Q5. What does it mean that cancellation is cooperative?

**Answer**

Cancelling a coroutine doesn't stop it forcibly; it sets a flag, and the coroutine stops the next time it checks. All suspending functions from the coroutines library, such as `delay` and `withContext`, check automatically and throw a `CancellationException`. Code that computes in a loop without suspending must check itself with `isActive`, `ensureActive()` or `yield()`. Otherwise it keeps running even after its screen has closed.

---

## Intermediate

### Q1. How does a suspend function work under the hood?

**Answer**

The compiler adds a hidden `Continuation` parameter — an object representing "the rest of the computation" — and changes the return type so the function can return either its result or a special `COROUTINE_SUSPENDED` marker. The body is split into numbered states at each suspension point, and local variables needed later are stored as fields of a continuation object on the heap. When a callee actually suspends, `COROUTINE_SUSPENDED` propagates up and the thread is released. When the awaited result is ready, `continuation.resumeWith(result)` re-enters the function at the saved state, usually via the coroutine's dispatcher. Calls that don't actually suspend return directly, so they cost about as much as a normal call. `suspendCancellableCoroutine` exposes this mechanism to turn callback APIs into suspend functions.

---

### Q2. What is a `CoroutineContext`, and how do children inherit it?

**Answer**

A `CoroutineContext` is an immutable, indexed set of elements, each with a unique key: typically a `Job`, a `CoroutineDispatcher`, a `CoroutineName` and optionally a `CoroutineExceptionHandler`. Contexts combine with `+`, where the right-hand element replaces one with the same key. A child coroutine starts from its parent scope's context, adds whatever is passed to the builder, and always gets a **new** `Job` whose parent is the scope's job — that link is what makes structured concurrency work. Passing a `Job()` explicitly to a builder replaces that link and breaks structure, which is a common bug. `withContext` creates a new context for a block and restores the original afterwards.

---

### Q3. What is the difference between `coroutineScope` and `supervisorScope`?

**Answer**

Both create a child scope inside a suspend function and suspend until all children finish. In `coroutineScope`, if any child fails, the scope cancels all other children and rethrows the exception — all-or-nothing, right for operations like "fetch price and inventory, both required". In `supervisorScope`, a child's failure doesn't cancel its siblings or the scope; each `async` failure is held until its `await()`, and each `launch` failure goes to an exception handler. That's right for independent widgets on a home screen. In both, cancelling the scope from outside still cancels every child: supervision only stops failures propagating upward.

---

### Q4. Explain `flowOn`, and why you can't use `withContext` inside a `flow { }` builder.

**Answer**

Flows preserve context: values are emitted in the collector's coroutine context, so the collector never receives values on an unexpected thread. Calling `withContext` around `emit` inside `flow { }` would break that guarantee, so the library detects it and throws an `IllegalStateException`. `flowOn(dispatcher)` is the supported way to move work: it runs every operator *above* it (the producer and upstream operators) in a separate coroutine on that dispatcher, connected to the downstream through a channel, while operators below run in the collector's context. Because of the channel, `flowOn` also introduces buffering between the two sides. A typical pattern is `repository.flow().map(::parse).flowOn(Dispatchers.Default)` collected on the main thread.

---

### Q5. Compare `buffer`, `conflate` and `collectLatest`.

**Answer**

By default a slow collector suspends the producer, so production and consumption never overlap: n items cost n × (produce + consume). `buffer(capacity)` runs the producer in a separate coroutine with a queue, so they overlap and every item is still processed — total time is roughly the first production plus n × consume, at the cost of O(capacity) memory. `conflate()` keeps only the newest unprocessed value, skipping intermediates — good for "latest price" or sensor readings. `collectLatest` cancels the collector's block for the previous value when a new one arrives, so only the latest finishes — good for search-as-you-type, where old results are useless. For events where every value matters, such as payments, use the default or `buffer`.

---

## Senior

### Q1. Explain exception propagation for `launch` vs `async`, and where `CoroutineExceptionHandler` applies.

**Answer**

Any child failure (other than `CancellationException`) cancels its parent unless the parent's job is a `SupervisorJob` or it runs in `supervisorScope`; the parent then cancels siblings and fails with the same exception, all the way up the tree. At a root, `launch` treats the exception as uncaught: it goes to the context's `CoroutineExceptionHandler`, or else to the thread's uncaught-exception handler, which crashes an Android app. `async` stores the exception in its `Deferred` and throws it from `await()`; a root `async` never consults the handler, so a failed, never-awaited `async` silently loses its error. Handlers only work on root coroutines or direct children of a supervisor — putting one on an inner `launch` does nothing. In practice: catch expected exceptions inside the coroutine, install a reporting handler on app-level scopes, and remember that `viewModelScope` has no handler, so an uncaught exception there crashes. Crash reports with `kotlinx.coroutines` frames and debug-mode coroutine names make the origin traceable.

---

### Q2. How do you collect flows safely in Android UI, and what goes wrong otherwise?

**Answer**

In Views, use `lifecycleScope.launch { repeatOnLifecycle(Lifecycle.State.STARTED) { flow.collect { … } } }` (in fragments, on `viewLifecycleOwner`); in Compose, use `collectAsStateWithLifecycle()`. These start collecting when the UI is visible and cancel when it stops, restarting on return. Collecting directly in `lifecycleScope.launch` keeps collecting until `onDestroy`, so a backgrounded app keeps processing location updates, sockets or database changes — wasting battery and possibly touching views that aren't visible. `launchWhenStarted` only paused the collector, keeping upstream resources alive, which is why it was deprecated. On the producer side, pair this with `stateIn(viewModelScope, WhileSubscribed(5_000), …)` so upstream work actually stops shortly after the UI stops collecting, but survives rotation. Verify with Android Studio's Energy/CPU profilers or logging in `onStart`/`onCompletion` of the upstream flow.

---

### Q3. When would you use `stateIn` vs `shareIn`, and how do you choose `SharingStarted`?

**Answer**

Both turn a cold flow into a hot one that runs a single upstream collection in a given scope and multicasts it. `stateIn` produces a `StateFlow`: it needs an initial value, always has a current value, conflates, and skips equal consecutive values — ideal for UI state. `shareIn` produces a `SharedFlow` with a configurable replay cache and no conflation by default — for streams where every element matters or there's no sensible initial value, such as a socket of messages shared by several consumers. `SharingStarted.Eagerly` starts immediately and never stops (app-wide data), `Lazily` starts at the first subscriber and never stops, and `WhileSubscribed(stopTimeoutMillis)` starts with the first subscriber and stops after the last leaves plus a timeout. For screens, `WhileSubscribed(5_000)` is the standard: rotation doesn't restart work, but backgrounding stops it. The scope must be appropriate — `viewModelScope` for screen data, an app scope for process-wide data.

---

### Q4. How do you protect shared mutable state in coroutine code?

**Answer**

First, avoid sharing: keep state in one place and expose it immutably, for example a `MutableStateFlow` updated with `update { }`, which applies changes atomically with compare-and-set retries. Second, **confinement**: run all mutations on one thread or on `dispatcher.limitedParallelism(1)` — `Dispatchers.Main` confinement for UI state is the most common case. Third, **`Mutex.withLock`**, which suspends waiters instead of blocking threads; it's needed when the critical section contains suspension points, because a read–suspend–write sequence can interleave with other coroutines even on one thread. `Mutex` isn't reentrant, so nested locking deadlocks. `synchronized` and Java locks remain fine for short, non-suspending sections but must never wrap a suspend call. Atomics suit simple counters and flags. Races don't show up in profilers; find them with stress tests on `Dispatchers.Default` and code review of shared `var`s.

---

### Q5. How do you test coroutine code deterministically?

**Answer**

Use `kotlinx-coroutines-test`. Write tests with `runTest`, which runs on a `TestScope` with a virtual clock: `delay`s complete instantly in real time but advance `currentTime`, so retry and polling logic with minutes of delays runs in milliseconds and the same way every time. Inject dispatchers into production classes (constructor parameters with sensible defaults) and pass `StandardTestDispatcher(testScheduler)` in tests so all work shares the virtual clock; hard-coded `Dispatchers.IO` makes tests slow and nondeterministic. Control execution with `runCurrent`, `advanceTimeBy` and `advanceUntilIdle`, use `backgroundScope` for never-ending collectors, and use `UnconfinedTestDispatcher` when you need eager collection. On Android, replace `Dispatchers.Main` with `Dispatchers.setMain` in a JUnit rule so `viewModelScope` works in local tests. For flows, assertion libraries such as Turbine make "expect these emissions in order" tests concise. `runTest` also fails the test on uncaught exceptions from child coroutines.

---

## Staff Engineer

### Q1. Design the coroutine architecture (scopes, dispatchers, error handling, testing) for a large Android app.

**Answer**

Define scopes by lifetime and provide them through dependency injection: an `ApplicationScope` (`SupervisorJob() + Dispatchers.Default + reportingHandler`) for process-wide work, `viewModelScope` for screens, `repeatOnLifecycle`/`collectAsStateWithLifecycle` for UI collection, and WorkManager `CoroutineWorker` for work that must survive the process. Inject a `DispatcherProvider` (or qualified dispatchers) so tests can replace them, and create bounded views with `limitedParallelism` for constrained resources like the database. Conventions: repositories expose main-safe suspend functions and `Flow`; `ViewModel`s expose one `StateFlow<UiState>` via `stateIn(WhileSubscribed(5_000))`; expected errors are modelled as results, unexpected ones reported by root handlers; broad catches rethrow `CancellationException`. Enforce with lint/detekt rules (no `GlobalScope`, no `runBlocking` outside tests, no hard-coded dispatchers in classes, no broad catch in suspend functions). Testing: `runTest` and a shared `MainDispatcherRule`. Observability: named long-lived coroutines, crash reports with coroutine debug info in internal builds, ANR rate and slow-frame metrics as release gates, plus a "background work after screen exit" metric. Roll out conventions module by module, starting with the highest-ANR features.

---

### Q2. Design a payment-status API in an SDK using coroutines, with timeouts, cancellation and observability.

**Answer**

Expose `fun observeStatus(paymentId: String): Flow<PaymentStatus>` as the primitive and `suspend fun awaitFinalStatus(paymentId: String, timeout: Duration): FinalResult` built on it, where `FinalResult` is sealed: `Captured`, `Failed(reason)`, `Unknown(reconcileToken)`. The flow prefers a push channel when available and falls back to polling with exponential backoff and jitter, retries only network errors, deduplicates with `distinctUntilChanged`, and completes at a final status. `awaitFinalStatus` wraps `first { it.isFinal }` in `withTimeoutOrNull`, mapping a timeout to `Unknown` — never `Failed`, because money may have moved. All work runs in the caller's scope, so cancelling the merchant's screen cancels polling; any SDK-internal background work runs in an SDK-owned `SupervisorJob` scope that is cleaned up on SDK shutdown. Provide a Java adapter returning a cancellable handle. SLOs: time-to-final-status p95, `Unknown` rate, polling requests per payment. Observability: structured events per attempt (latency, outcome, backoff), SDK version and wrapper type, with sampling. Roll out with server-controlled backoff parameters and feature flags so polling load can be tuned without an SDK release.

---

### Q3. After a coroutine migration, production shows ANRs, leaked screens and battery drain. How do you find and fix the causes at scale?

**Answer**

Start with data: Play Console ANR clusters with main-thread stacks, LeakCanary reports from internal builds, battery and wake-lock metrics, and Perfetto traces of slow interactions. Map symptoms to typical causes: ANRs from `runBlocking` or blocking calls on `Dispatchers.Main` (synchronous SDKs, disk reads in `init` blocks); leaks from `GlobalScope` or ad-hoc `CoroutineScope(Job())` coroutines capturing screens; battery drain from flows collected in `lifecycleScope` without `repeatOnLifecycle`, `SharingStarted.Eagerly` in screen-level code, and loops that swallow `CancellationException` and never stop. Use `DebugProbes` dumps in internal builds to list coroutines still alive after leaving a screen. Fix systemically: injected scopes and dispatchers, lint rules for the anti-patterns, shared helpers for UI collection, and main-safety audits of repositories with `StrictMode` in debug builds. Measure each fix by cohort with staged rollouts: ANR rate, leak counts per session, background CPU time. Publish per-team dashboards and make the lint rules blocking once the backlog is cleared, so regressions can't return.

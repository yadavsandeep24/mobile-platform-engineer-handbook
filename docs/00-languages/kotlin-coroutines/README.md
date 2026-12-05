# Kotlin Coroutines

> **Volume 0 – Languages**
>
> *"Write asynchronous code as if it were sequential — and let the scope clean up after you."*

---

## 1. Introduction

A customer pays ₹499 in a PayFlow-powered app. The bank hasn't confirmed yet, so the SDK has to poll for the payment status.

It must poll with backoff, survive flaky networks, stop as soon as the status is final, give up after a minute and report "unknown" (never "failed"), stop immediately if the user leaves the screen, and never block the UI thread.

With threads and callbacks, that's a page of timers, flags and `Handler`s, and every edge case is a bug waiting to happen. With **coroutines** it's a short `Flow` with `withTimeoutOrNull` around it ([§16](#16-fintech-example-payment-status-polling)).

The [Kotlin chapter](../kotlin/README.md#59-coroutines-and-structured-concurrency) introduced `suspend`, `launch`, `async`, dispatchers and `Flow`. This chapter goes underneath and around them:

* How suspension actually works, and what a `CoroutineContext` is.
* The full rules of structured concurrency, cancellation and exception propagation.
* Flow in depth: operators, `flowOn`, hot flows, backpressure — plus channels and `Mutex`.
* How to use coroutines correctly on Android, test them with virtual time, and debug them.

<!-- diagram: diagrams/01-big-picture.mmd -->
```mermaid
flowchart TB
    SC["CoroutineScope<br/>e.g. viewModelScope"] --> J1["Job: loadHome"]
    SC --> J2["Job: pollStatus"]
    J1 --> C1["child: profile"]
    J1 --> C2["child: timetable"]
    C1 --> DM["Dispatchers.Main<br/>1 UI thread"]
    C2 --> DI["Dispatchers.IO<br/>pool of threads"]
    J2 --> DD["Dispatchers.Default<br/>one thread per core"]
```

> **Note:** Threads, races, locks and the cost of context switches are explained from first principles in [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md). This chapter assumes them.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain continuations, the suspend state machine and `CoroutineContext`.
* Choose the right builder: `launch`, `async`, `runBlocking`, `coroutineScope`, `supervisorScope`, `withContext`.
* Reason about `Job` hierarchies, cancellation and exception propagation precisely.
* Pick dispatchers, including `limitedParallelism`, and keep the main thread free.
* Build Flow pipelines with `flowOn`, `stateIn`/`shareIn` and backpressure operators.
* Coordinate coroutines with channels, `Mutex`, semaphores and thread confinement.
* Integrate coroutines with Android lifecycles and WorkManager.
* Test coroutine code deterministically with `runTest` and virtual time, and debug it in production.

---

## 2. Why Were Coroutines Invented?

### The Idea Is Old

The word **coroutine** was coined by Melvin Conway in 1958: a subroutine that can pause and later continue, handing control back and forth with others. Languages such as Simula and Modula-2 had them; C#, Python and JavaScript popularized `async`/`await` in the 2010s. Kotlin made coroutines stable in version 1.3 (2018), with most of the machinery in a library (`kotlinx.coroutines`) rather than the language.

### The Android Problem They Solved

Mobile apps are mostly waiting: for the network, the disk, the user, the bank. The main thread must keep drawing frames while that waiting happens. Each earlier approach had a cost:

<!-- diagram: diagrams/02-evolution.mmd -->
```mermaid
flowchart TB
    T["Threads + Handler<br/>simple, but expensive,<br/>no cancellation"] --> CB["Callbacks<br/>nesting, lost errors,<br/>manual lifecycle"]
    CB --> RX["RxJava<br/>composable streams,<br/>steep learning curve"]
    RX --> CO["Coroutines + Flow<br/>sequential code,<br/>structured cancellation"]
```

| Approach | What went wrong |
| -------- | --------------- |
| Raw threads | Each OS thread reserves a stack (often around 1 MB of address space on Android) and costs scheduling time; thousands don't scale. No built-in cancellation. |
| `AsyncTask` (deprecated) | Leaked `Activity`s, lost results on rotation, serial execution surprises. |
| Callbacks | "Callback hell": nesting, errors delivered on random threads or not at all, manual unregistering. |
| `Future`/`CompletableFuture` | Blocking `get()`, awkward chaining, no lifecycle awareness. |
| RxJava | Powerful, composable — but a large API, hard-to-read stack traces, and easy-to-forget `dispose()` calls. |

Coroutines addressed all of these at once:

* **Cheap** — a suspended coroutine is a small heap object, not a thread ([§7](#7-time-complexity)).
* **Sequential syntax** — `val a = fetch(); val b = parse(a)` even though both suspend.
* **Structured** — every coroutine has an owner; cancelling the owner cancels everything below it.
* **Exceptions work normally** — `try`/`catch` around a suspend call catches its failure.

---

## 3. Problem Statement

> **How can a mobile app run many concurrent, long-waiting operations — on the right threads, cancellable as a group, with failures contained and visible — while the code still reads like a simple sequence of steps?**

### EduVerse

EduVerse downloads several lessons at once (but not too many), streams AI-tutor answers that the student can interrupt, syncs attendance offline, and loads a home screen whose widgets come from different services that fail independently.

### PayFlow

PayFlow polls payment status with backoff and a hard deadline, runs fraud and routing checks in parallel, serializes wallet updates, and exposes live status to merchant apps without leaking their screens.

### Engineering Challenge

| Application | Coroutine concern | What goes wrong without care |
| ----------- | ----------------- | ---------------------------- |
| Messaging App | Flow from a socket, collected per screen | Background screens keep processing messages |
| Video Streaming | Cancelling segment downloads | Bandwidth wasted on segments the user skipped |
| FinTech App | Timeouts and non-cancellable cleanup | "Failed" shown for a payment that succeeded |
| EdTech App | Bounded parallel downloads | 50 downloads at once starve the UI and the network |
| AI Assistant | Streaming + type-ahead | Old answers overwrite newer ones |

Engineers must decide:

* Who owns each coroutine, and what cancels it?
* Which dispatcher runs each piece of work?
* Should one failure cancel the siblings, or stay local?
* What happens when the producer is faster than the consumer?

---

## 4. Internal Working

### 4.1 Continuations and the State Machine

A `suspend` function is compiled with an extra hidden parameter: a **`Continuation`** — an object representing "the rest of the computation", with a `resumeWith(result)` method. Conceptually:

```kotlin
// What you write
suspend fun checkout(): String

// Roughly what the compiler generates (conceptual)
fun checkout(continuation: Continuation<String>): Any?   // returns the result, or COROUTINE_SUSPENDED
```

The body is split at each **suspension point** (each call to another suspend function) into numbered states. Local variables that live across a suspension point become fields of a continuation object. When a callee really suspends, it returns the special marker `COROUTINE_SUSPENDED` all the way up the call stack, which frees the thread. Later, someone calls `continuation.resume(value)`, and the function re-enters at the saved state.

<!-- diagram: diagrams/03-state-machine.mmd -->
```mermaid
sequenceDiagram
    participant M as main thread
    participant F as checkout()
    participant B as bank callback
    M->>F: call (label 0)
    F->>B: register continuation
    F-->>M: COROUTINE_SUSPENDED
    M->>M: free for other work
    B->>F: resume("CAPTURED")
    F->>F: jump to label 1
    F-->>M: completion: receipt
```

You can watch this happen using only the standard library's low-level API:

```kotlin
import kotlin.coroutines.*

var saved: Continuation<String>? = null

/** Suspends until someone calls saved.resume(...). */
suspend fun waitForBank(): String = suspendCoroutine { cont ->
    println("2. suspending: continuation saved, thread is free")
    saved = cont
}

suspend fun checkout(): String {
    println("1. checkout starts")
    val status = waitForBank()                       // suspension point → state 1
    println("4. resumed with $status")
    return "receipt for $status"
}

fun main() {
    val completion = Continuation<String>(EmptyCoroutineContext) { result ->
        println("5. coroutine completed: ${result.getOrNull()}")
    }
    ::checkout.startCoroutine(completion)            // runs until the first suspension
    println("3. main thread does other work")
    saved?.resume("CAPTURED")                        // the "callback" arrives: jump to state 1
}
```

Output:

```text
1. checkout starts
2. suspending: continuation saved, thread is free
3. main thread does other work
4. resumed with CAPTURED
5. coroutine completed: receipt for CAPTURED
```

What happens internally:

* `startCoroutine` runs `checkout` on the current thread until `waitForBank` suspends; `startCoroutine` then returns, and `main` carries on — step 3 runs *between* the two halves of `checkout`.
* `saved.resume("CAPTURED")` calls back into the state machine, which continues from the line after `waitForBank()` with `status` restored from the continuation.
* This is exactly how `kotlinx.coroutines` turns callbacks into suspend functions — `suspendCancellableCoroutine` is the production version, adding cancellation ([Kotlin homework 3](../kotlin/homework.md#exercise-3-1)).

> **Simplified model:** Real generated code also handles exceptions, reuses one continuation object per call, and avoids allocation when a call doesn't actually suspend. The idea — states + saved locals + resume — is what matters.

### 4.2 CoroutineContext

Every coroutine carries a **`CoroutineContext`**: an immutable, indexed set of **elements**, combined with `+`. The important ones:

| Element | Role |
| ------- | ---- |
| `Job` | Lifecycle, parent–child links, cancellation |
| `CoroutineDispatcher` | Which thread(s) run the coroutine |
| `CoroutineName` | A label shown in debuggers and thread names (debug mode) |
| `CoroutineExceptionHandler` | Last-resort handler for uncaught exceptions in `launch` |

A child inherits its parent's context, gets a **new `Job` that is a child of the parent's `Job`**, and overrides whatever you pass to the builder.

<!-- diagram: diagrams/04-context.mmd -->
```mermaid
flowchart TB
    P["parent context<br/>Job · Main · name=checkout"] --> PLUS["+ Dispatchers.Default<br/>+ CoroutineName fraud"]
    PLUS --> CH["child context<br/>new child Job · Default<br/>name=fraud"]
    CH --> E["one element per key:<br/>Job = lifecycle, cancellation<br/>Dispatcher = which threads<br/>CoroutineName = debugging<br/>ExceptionHandler = last resort"]
```

```kotlin
import kotlinx.coroutines.*
import kotlin.coroutines.ContinuationInterceptor
import kotlin.coroutines.coroutineContext

suspend fun describe(label: String) {
    val ctx = coroutineContext
    val dispatcher = ctx[ContinuationInterceptor].toString().substringBefore('@')
    println("$label: name=${ctx[CoroutineName]?.name}, dispatcher=$dispatcher")
}

fun main() = runBlocking(CoroutineName("checkout")) {
    describe("parent")
    val child = launch(Dispatchers.Default + CoroutineName("fraud-check")) {
        delay(10)
        describe("child")
    }
    println("children of parent job: ${coroutineContext.job.children.count()}")
    child.join()
    withContext(Dispatchers.IO) { describe("withContext") }
    println("children after join: ${coroutineContext.job.children.count()}")
}
```

Output:

```text
parent: name=checkout, dispatcher=BlockingEventLoop
children of parent job: 1
child: name=fraud-check, dispatcher=Dispatchers.Default
withContext: name=checkout, dispatcher=Dispatchers.IO
children after join: 0
```

What happens internally:

* `runBlocking` installs an event loop on the calling thread as its dispatcher.
* The child overrides both the dispatcher and the name; its `Job` is registered as a child of the parent's `Job` (count 1) and removed once complete (count 0).
* `withContext(Dispatchers.IO)` keeps the name but swaps the dispatcher for the duration of the block.

### 4.3 Builders and Scoping Functions

| Builder | Returns | Waits for children? | Use |
| ------- | ------- | ------------------- | --- |
| `launch` | `Job` | — (runs concurrently) | Fire-and-forget work owned by a scope |
| `async` | `Deferred<T>` | — | Concurrent work whose result you `await` |
| `runBlocking` | `T` | Yes, **blocking the thread** | `main` functions and legacy tests only — never on Android's main thread |
| `coroutineScope { }` | `T` | Yes, suspending | Parallel decomposition inside a suspend function; one failure cancels all |
| `supervisorScope { }` | `T` | Yes, suspending | Like `coroutineScope`, but child failures don't cancel siblings |
| `withContext(ctx) { }` | `T` | Yes, suspending | Switch dispatcher (or other context) for a block |

> **Clarification:** `launch` and `async` are extension functions on `CoroutineScope`, so they can only be called where a scope exists. That's deliberate: it forces every coroutine to have an owner. `coroutineScope` creates a scope *inside* a suspend function, tied to the caller.

### 4.4 Dispatchers and `withContext`

<!-- diagram: diagrams/05-dispatchers.mmd -->
```mermaid
flowchart TB
    UI["Main: button tapped"] -->|"withContext IO"| IO["IO pool<br/>read file, HTTP"]
    IO -->|"returns value"| UI2["Main: render result"]
    UI2 -->|"withContext Default"| DF["Default pool<br/>parse, sort, hash"]
    DF --> UI3["Main: update list"]
    IO ~~~ LP["IO.limitedParallelism 2<br/>at most 2 DB writes"]
```

| Dispatcher | Threads | For |
| ---------- | ------- | --- |
| `Dispatchers.Main` | Android's UI thread (needs `kotlinx-coroutines-android`) | UI updates, light work |
| `Dispatchers.Main.immediate` | Same, but runs immediately if already on the main thread | Avoids an extra frame of delay in UI code |
| `Dispatchers.Default` | A pool sized to CPU cores (at least 2) | CPU work: parsing, sorting, hashing, diffing |
| `Dispatchers.IO` | A larger elastic pool (by default up to 64 threads or the number of cores, whichever is larger) sharing threads with `Default` | Blocking I/O: files, JDBC/SQLite, blocking SDKs |
| `dispatcher.limitedParallelism(n)` | A view that runs at most `n` coroutines at once | Bounding a resource: a database, a rate-limited API |

```kotlin
import kotlinx.coroutines.*
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.atomic.AtomicInteger

fun main() = runBlocking {
    // At most 2 database writes at a time, carved out of the shared IO pool.
    val dbDispatcher = Dispatchers.IO.limitedParallelism(2)
    val running = AtomicInteger()
    var maxSeen = 0
    val threads = ConcurrentHashMap.newKeySet<String>()
    val jobs = List(10) {
        launch(dbDispatcher) {
            val now = running.incrementAndGet()
            synchronized(this@runBlocking) { maxSeen = maxOf(maxSeen, now) }
            threads += Thread.currentThread().name.substringBefore(" @")
            Thread.sleep(20)                      // a blocking write
            running.decrementAndGet()
        }
    }
    jobs.joinAll()
    println("max concurrent writes = $maxSeen")   // max concurrent writes = 2
    println("all on IO pool = ${threads.all { it.startsWith("DefaultDispatcher-worker") }}") // all on IO pool = true
}
```

What happens internally:

* `limitedParallelism(2)` doesn't create threads; it's a queue in front of the IO pool that lets at most two of its coroutines run at a time.
* `Default` and `IO` share one pool of worker threads (named `DefaultDispatcher-worker-N`), so switching between them with `withContext` often doesn't even change threads.
* `Thread.sleep` blocks a pool thread; on `IO` that's acceptable, on `Default` it would steal a CPU slot, and on `Main` it would freeze the UI.

**Main-safety rule:** a suspend function should be safe to call from the main thread. If it does blocking work, it switches itself: `suspend fun load() = withContext(io) { … }`. Callers then never need to think about threads. Room and Retrofit suspend functions already follow this rule.

---

## 5. Coroutine Representation: Jobs, Cancellation, Errors and Streams

### 5.1 Job Hierarchies and the Job Lifecycle

A **`Job`** is a handle to a coroutine's lifecycle. Jobs form a tree mirroring the scopes, which is what structured concurrency is built on.

<!-- diagram: diagrams/06-job-lifecycle.mmd -->
```mermaid
flowchart TB
    N["New<br/>lazy start only"] -->|"start"| A["Active"]
    A -->|"body finished"| CG["Completing<br/>waits for children"]
    CG --> CD["Completed"]
    A -->|"cancel or failure"| CL["Cancelling<br/>children cancelled,<br/>finally blocks run"]
    CG -->|"child fails"| CL
    CL --> CN["Cancelled"]
```

| State | `isActive` | `isCompleted` | `isCancelled` |
| ----- | :--------: | :-----------: | :-----------: |
| Active | true | false | false |
| Completing (waiting for children) | true | false | false |
| Cancelling | false | false | true |
| Cancelled | false | true | true |
| Completed | false | true | false |

Key rules:

* A parent is only **Completed** when all children are completed.
* `job.cancel()` moves a job to **Cancelling**, cancels its children, and runs `finally` blocks as each coroutine unwinds.
* `job.join()` suspends until the job is in a final state; `cancelAndJoin()` does both.
* A `Job()` you create yourself has no parent unless you pass one — `CoroutineScope(Job())` starts a new root. That's how app-level scopes are made, and also how coroutines accidentally escape structure ([§9](#9-advantages-and-risks)).

### 5.2 Cancellation in Depth

Cancellation is **cooperative**: a coroutine is only stopped when it reaches a point that checks. Every suspending function in `kotlinx.coroutines` (`delay`, `withContext`, `await`, channel operations, `yield`) checks and throws **`CancellationException`**. Code that never suspends must check itself.

| Tool | Behaviour |
| ---- | --------- |
| `isActive` | `false` once cancelled — use in loop conditions |
| `ensureActive()` | Throws `CancellationException` if cancelled |
| `yield()` | Checks cancellation and lets other coroutines on the dispatcher run |
| `withContext(NonCancellable) { }` | Runs suspending cleanup even though the coroutine is cancelled |
| `withTimeout(ms) { }` | Cancels the block and throws `TimeoutCancellationException` |
| `withTimeoutOrNull(ms) { }` | Cancels the block and returns `null` |

```kotlin
import kotlinx.coroutines.*

fun main() = runBlocking {
    // 1. A CPU loop ignores cancellation unless it checks.
    val stubborn = launch(Dispatchers.Default) {
        var i = 0L
        val end = System.currentTimeMillis() + 200
        while (System.currentTimeMillis() < end) i++      // never suspends, never checks
        println("stubborn finished anyway")
    }
    delay(20); stubborn.cancelAndJoin()

    // 2. The cooperative version.
    val polite = launch(Dispatchers.Default) {
        var hashed = 0
        while (true) {
            ensureActive()                                 // throws CancellationException once cancelled
            hashed++
            if (hashed % 1_000 == 0) yield()
        }
    }
    delay(20); polite.cancelAndJoin()
    println("polite cancelled = ${polite.isCancelled}")

    // 3. Cleanup that must suspend runs in NonCancellable.
    val upload = launch {
        try {
            delay(1_000)
        } finally {
            withContext(NonCancellable) {
                delay(10)                                  // e.g. tell the server the upload was aborted
                println("abort reported")
            }
        }
    }
    delay(20); upload.cancelAndJoin()

    // 4. Timeouts.
    println("result = ${withTimeoutOrNull(50) { delay(100); "late" }}")
    try {
        withTimeout(50) { delay(100) }
    } catch (e: TimeoutCancellationException) {
        println("timed out: ${e.message}")
    }
}
```

Output:

```text
stubborn finished anyway
polite cancelled = true
abort reported
result = null
timed out: Timed out waiting for 50 ms
```

What happens internally:

* `cancelAndJoin` on `stubborn` marks it cancelled, but nothing inside ever checks, so it runs its full 200 ms and prints. `cancelAndJoin` waits for that.
* In `polite`, `ensureActive()` throws on the first check after cancellation. The exception unwinds the coroutine, and because it's a `CancellationException`, it isn't reported as a failure.
* Inside a cancelled coroutine, any `delay` in a `finally` block would throw immediately. `NonCancellable` lets that one block suspend. Keep it short — it can't be interrupted.
* `withTimeout` is just cancellation with a timer. Catching `TimeoutCancellationException` is fine *at the call site of `withTimeout`*; don't catch the general `CancellationException` deeper inside.

> **Real hardware caveat:** Blocking calls (`Thread.sleep`, blocking socket reads, `File.readBytes`) don't check cancellation at all. Cancelling a coroutine stuck in one takes effect only when the call returns. Prefer APIs with suspending or interruptible variants, and use `runInterruptible { }` to make interruptible blocking calls respond to cancellation.

### 5.3 Exception Handling and Propagation

<!-- diagram: diagrams/07-exception-propagation.mmd -->
```mermaid
flowchart TB
    F["child throws"] --> Q{"parent's Job?"}
    Q -->|"Job"| R["parent cancelled<br/>siblings cancelled<br/>handler or caller sees it"]
    Q -->|"SupervisorJob"| S["only this child fails<br/>siblings keep running"]
    S --> K{"builder?"}
    K -->|"launch"| L["CoroutineExceptionHandler<br/>or thread's uncaught handler"]
    K -->|"async"| AW["stored in Deferred<br/>thrown at await"]
```

The rules:

1. When a child fails (throws anything except `CancellationException`), it **cancels its parent** — unless the parent's job is a **`SupervisorJob`** or the child runs in `supervisorScope`.
2. The parent cancels its other children, waits for them, then fails with the original exception.
3. At the root, an uncaught exception from **`launch`** goes to the context's **`CoroutineExceptionHandler`**, or to the thread's uncaught-exception handler (which **crashes** an Android app).
4. **`async`** stores its exception in the `Deferred`; it's thrown when someone calls `await()`. (Inside a regular `coroutineScope`, the failing `async` still cancels the scope immediately, by rule 1.)
5. A `CoroutineExceptionHandler` is only consulted at the **root** (or a direct child of a supervisor). Installing one on an inner `launch` does nothing.

```kotlin
import kotlinx.coroutines.*

fun main() = runBlocking {
    val handler = CoroutineExceptionHandler { _, e -> println("handler caught: ${e.message}") }

    // 1. Plain Job: one failure cancels the siblings and the scope.
    val scope = CoroutineScope(Job() + handler)
    val a = scope.launch { delay(50); println("widget A done") }
    val b = scope.launch { delay(10); throw IllegalStateException("widget B failed") }
    joinAll(a, b)
    println("A cancelled = ${a.isCancelled}, scope active = ${scope.isActive}")

    // 2. SupervisorJob: failures stay local.
    val supervisor = CoroutineScope(SupervisorJob() + handler)
    val c = supervisor.launch { delay(50); println("widget C done") }
    val d = supervisor.launch { delay(10); throw IllegalStateException("widget D failed") }
    joinAll(c, d)
    println("C cancelled = ${c.isCancelled}, supervisor active = ${supervisor.isActive}")

    // 3. async in a supervisor: the exception waits for await().
    val deferred = supervisor.async { delay(10); throw IllegalArgumentException("price lookup failed") }
    delay(30)
    println("nothing printed yet; awaiting...")
    try {
        deferred.await()
    } catch (e: IllegalArgumentException) {
        println("await threw: ${e.message}")
    }
}
```

Output:

```text
handler caught: widget B failed
A cancelled = true, scope active = false
handler caught: widget D failed
widget C done
C cancelled = false, supervisor active = true
nothing printed yet; awaiting...
await threw: price lookup failed
```

What happens internally:

* In the plain scope, B's failure cancels the scope's `Job`, which cancels A before it prints; the scope is now dead and can't launch anything new. The handler sees the failure once, at the root.
* Under `SupervisorJob`, D's failure goes straight to the handler; C finishes normally and the supervisor can keep launching.
* The failed `async` reports nothing until `await()` — which is why a never-awaited failed `async` in a supervisor can hide errors.

> **Clarification:** `viewModelScope` and `lifecycleScope` use `SupervisorJob() + Dispatchers.Main.immediate`. One failed `launch` doesn't cancel the others — but with no handler, its exception still crashes the app. Catch expected exceptions inside the coroutine.

### 5.4 Flow in Depth

A `Flow` is a cold, sequential, suspending stream. Each operator wraps the upstream in a new flow; nothing runs until a **terminal operator** (`collect`, `toList`, `first`, `launchIn`) is called, and then values are pulled through one at a time.

<!-- diagram: diagrams/08-flow-pipeline.mmd -->
```mermaid
flowchart TB
    P["flow - emit lesson ids"] --> M["map: id to title"]
    M --> FO["flowOn Default<br/>everything above runs here"]
    FO --> FI["filter · take 4"]
    FI --> C["collect<br/>runs in collector's context"]
    C -.->|"demand drives emission"| P
```

Two invariants keep flows predictable:

* **Sequential**: an emission and its processing by downstream operators complete before the next emission (unless you add `buffer`).
* **Context preservation**: a flow emits in the collector's context. You may not call `withContext` inside `flow { }`; use **`flowOn`**, which changes the dispatcher for everything *above* it.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*

fun lessonIds(): Flow<Int> = flow {
    println("  [producer runs on ${Thread.currentThread().name.substringBefore("-worker")}]")
    for (id in 1..6) emit(id)
}

fun main() = runBlocking {
    val titles = lessonIds()
        .map { "lesson-$it" }                 // upstream of flowOn: runs on Default
        .flowOn(Dispatchers.Default)
        .filter { !it.endsWith("3") }         // downstream: runs in the collector's context
        .take(4)
        .onEach { print("$it ") }
        .onCompletion { println() }
        .toList()
    println(titles.size)

    val runningTotal = (1..5).asFlow()
        .transform { if (it % 2 == 1) { emit(it); emit(it * 10) } }
        .scan(0) { acc, v -> acc + v }
        .toList()
    println(runningTotal)

    println(listOf(flowOf("a1", "a2"), flowOf("b1")).merge().toList().sorted())
    println(flowOf("Maths", "Physics").zip(flowOf(9, 10)) { s, h -> "$s@$h" }.toList())
    println(flowOf("c1", "c2").flatMapConcat { c -> flowOf("$c:intro", "$c:quiz") }.toList())
    println(flow { emit(1); throw java.io.IOException("socket closed") }.catch { emit(-1) }.toList())
}
```

Output:

```text
  [producer runs on DefaultDispatcher]
lesson-1 lesson-2 lesson-4 lesson-5 
4
[0, 1, 11, 14, 44, 49, 99]
[a1, a2, b1]
[Maths@9, Physics@10]
[c1:intro, c1:quiz, c2:intro, c2:quiz]
[1, -1]
```

What happens internally:

* `flowOn(Dispatchers.Default)` runs the producer and `map` in a separate coroutine on `Default`, connected to the downstream by a channel. The `filter`, `take` and `onEach` run in `runBlocking`'s thread.
* `take(4)` cancels the upstream after the fourth item, so `lesson-6` is never produced.
* `transform` can emit zero or many values per input; `scan` emits every intermediate accumulation (including the initial `0`).
* `merge` interleaves flows concurrently (order isn't guaranteed — hence `sorted()`); `zip` pairs items; `flatMapConcat` runs inner flows one after another (`flatMapMerge` runs them concurrently, `flatMapLatest` cancels the previous one).
* `catch` only handles exceptions from **upstream** operators. Exceptions thrown inside `collect` aren't caught by it.

### 5.5 Backpressure: `buffer`, `conflate` and `collectLatest`

**Backpressure** is what happens when the producer is faster than the collector. By default, Flow handles it by **suspending the producer** until the collector is ready — safe, but the two never overlap.

<!-- diagram: diagrams/09-backpressure.mmd -->
```mermaid
flowchart TB
    P["fast producer<br/>1 value / 100 ms"] --> Q{"slow collector<br/>300 ms / value"}
    Q -->|"default"| D["suspend producer<br/>all values, slowest"]
    Q -->|"buffer"| B["queue values<br/>all values, overlap work"]
    Q -->|"conflate"| C["keep only newest<br/>skip intermediates"]
    Q -->|"collectLatest"| L["cancel old work<br/>finish only the last"]
```

This example uses `runTest` and virtual time ([§5.9](#59-testing-with-virtual-time)), so the timings are exact:

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.test.*

/** A sensor that emits a reading every 100 ms. */
fun readings(): Flow<Int> = flow {
    for (i in 1..5) { delay(100); emit(i) }
}

fun main() = runTest {
    suspend fun run(label: String, flow: Flow<Int>) {
        val start = currentTime
        val seen = mutableListOf<Int>()
        flow.collect { delay(300); seen += it }          // slow UI work: 300 ms per item
        println("$label: $seen in ${currentTime - start} ms")
    }
    run("plain   ", readings())
    run("buffer  ", readings().buffer())
    run("conflate", readings().conflate())

    val start = currentTime
    val shown = mutableListOf<Int>()
    readings().collectLatest { delay(300); shown += it }   // restart on each new value
    println("latest  : $shown in ${currentTime - start} ms")
}
```

Output:

```text
plain   : [1, 2, 3, 4, 5] in 2000 ms
buffer  : [1, 2, 3, 4, 5] in 1600 ms
conflate: [1, 3, 5] in 1000 ms
latest  : [5] in 800 ms
```

What happens internally:

* **Plain**: each item costs 100 ms (produce) + 300 ms (collect) = 400 ms; 5 × 400 = 2000 ms.
* **`buffer()`** runs the producer in a separate coroutine with a queue (64 items by default), so producing overlaps collecting: 100 ms for the first item, then 5 × 300 ms = 1600 ms. Every value is still processed.
* **`conflate()`** keeps only the newest unprocessed value: while item 1 is being processed, 2 and 3 arrive and 2 is overwritten. Right for "latest location" or "latest price".
* **`collectLatest`** cancels the in-progress block when a new value arrives, so only the last value finishes: the last emission at 500 ms + 300 ms = 800 ms. Right for search-as-you-type ([§18](#18-ai-example-streaming-tokens-and-type-ahead)).

### 5.6 Hot Flows: `StateFlow`, `SharedFlow`, `stateIn` and `shareIn`

| Type | Holds a value? | Replays to new collectors | Typical use |
| ---- | -------------- | ------------------------- | ----------- |
| `StateFlow<T>` | Always, exactly one | The current value | UI state |
| `SharedFlow<T>` | No (optional replay cache) | `replay` most recent values (default 0) | Broadcasting to many collectors |
| `stateIn(scope, started, initial)` | Converts a cold flow into a `StateFlow` | | Repository data → UI state |
| `shareIn(scope, started, replay)` | Converts a cold flow into a `SharedFlow` | | One upstream shared by many collectors |

**`SharingStarted`** decides when the upstream runs: `Eagerly` (immediately, forever), `Lazily` (on the first collector, then forever), or `WhileSubscribed(stopTimeoutMillis)` (only while someone collects, plus a grace period — the usual choice for UI, typically 5,000 ms so rotation doesn't restart work).

<!-- diagram: diagrams/10-hot-flows.mmd -->
```mermaid
flowchart TB
    U["cold upstream<br/>exchangeRate flow"] --> SI["stateIn / shareIn<br/>in viewModelScope"]
    SI --> H["one hot flow<br/>one network subscription"]
    H --> C1["screen collector"]
    H --> C2["widget collector"]
    H --> C3["analytics collector"]
    SI ~~~ ST["SharingStarted:<br/>Eagerly · Lazily ·<br/>WhileSubscribed 5000"]
```

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.test.*

var requests = 0
fun exchangeRate(): Flow<Double> = flow {
    requests++                                     // one "network subscription" per collection
    emit(83.10); delay(1_000); emit(83.25)
}

fun main() = runTest {
    // Cold: two collectors → two upstream runs.
    exchangeRate().first(); exchangeRate().first()
    println("cold requests = $requests")

    // shareIn: one upstream run shared by all collectors.
    requests = 0
    val shared = exchangeRate().shareIn(backgroundScope, SharingStarted.Eagerly, replay = 1)
    val a = async { shared.take(2).toList() }
    val b = async { shared.take(2).toList() }
    println("${a.await()} ${b.await()} requests = $requests")

    // stateIn: a StateFlow with an initial value, started by the first subscriber.
    requests = 0
    val state: StateFlow<Double?> =
        exchangeRate().stateIn(backgroundScope, SharingStarted.WhileSubscribed(5_000), null)
    println("before subscribers: ${state.value}, requests = $requests")
    println("first non-null: ${state.filterNotNull().first()}, requests = $requests")

    // SharedFlow for events: no replay, so a late collector misses earlier events.
    val events = MutableSharedFlow<String>()
    val early = mutableListOf<String>()
    val job = launch { events.collect { early += it } }
    runCurrent()
    events.emit("receipt_ready")
    runCurrent()
    val late = withTimeoutOrNull(10) { events.first() }
    println("early saw $early, late saw $late")
    job.cancel()
}
```

Output:

```text
cold requests = 2
[83.1, 83.25] [83.1, 83.25] requests = 1
before subscribers: null, requests = 0
first non-null: 83.1, requests = 1
early saw [receipt_ready], late saw null
```

What happens internally:

* `shareIn` launches one collector of the cold flow in `backgroundScope` and multicasts each value; both `async` collectors get both values from a single upstream run.
* With `WhileSubscribed`, nothing runs until the first subscriber, so `requests` stays 0 and `value` is the initial `null`.
* `MutableSharedFlow()` with no replay delivers only to current collectors. The late collector times out with `null` — the root of the one-off-event problem in [§21](#21-design-decision-lab).

### 5.7 Channels

A **`Channel`** is a suspending queue between coroutines: `send` suspends when it's full, `receive` suspends when it's empty. Unlike a `SharedFlow`, each element goes to **exactly one** receiver — so channels are for handing off work, flows are for broadcasting data.

| Capacity | Behaviour |
| -------- | --------- |
| `RENDEZVOUS` (0, default) | `send` waits until a receiver takes the element |
| `BUFFERED` / a number | Queue of that size; `send` suspends when full |
| `CONFLATED` | Keeps only the latest element |
| `UNLIMITED` | Never suspends `send` (memory can grow without bound) |

<!-- diagram: diagrams/11-channels.mmd -->
```mermaid
flowchart TB
    P["produce<br/>send receipts 1..9"] --> CH["Channel<br/>capacity 4"]
    CH --> W1["worker 1<br/>for id in channel"]
    CH --> W2["worker 2"]
    CH --> W3["worker 3"]
    P -.->|"producer ends: close"| CH
```

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.channels.*

fun main() = runBlocking {
    // Producer → several workers (fan-out). Each receipt is processed exactly once.
    val receipts: ReceiveChannel<Int> = produce(capacity = 4) {
        for (id in 1..9) send(id)
    }                                                   // the channel closes when the producer finishes
    val processedBy = List(3) {
        async {
            val mine = mutableListOf<Int>()
            for (id in receipts) { delay(10); mine += id }   // suspends while empty, ends when closed
            mine
        }
    }.awaitAll()
    println("total processed = ${processedBy.sumOf { it.size }}")       // total processed = 9
    println("all distinct = ${processedBy.flatten().toSet().size == 9}") // all distinct = true

    // Rendezvous channel: send suspends until someone receives.
    val handoff = Channel<String>()
    launch { handoff.send("otp-482913"); println("sender resumed") }
    delay(50)
    println("received ${handoff.receive()}")
    delay(10)
    handoff.close()
    println(handoff.receiveCatching().isClosed)                          // true
}
```

Output:

```text
total processed = 9
all distinct = true
received otp-482913
sender resumed
true
```

What happens internally:

* `produce` is a builder that returns a `ReceiveChannel` and closes it when its block ends (or fails), so the workers' `for` loops terminate cleanly.
* The rendezvous `send` stays suspended for 50 ms until `receive` arrives — then "sender resumed" prints after the receiver.
* A channel is a **hot** resource: if nobody consumes it, a buffered producer may hold elements in memory forever. Always close channels or tie them to a scope.

> **Note:** For most app code, `Flow` is the better abstraction. `callbackFlow` and `channelFlow` use channels internally ([§18](#18-ai-example-streaming-tokens-and-type-ahead)); use raw channels for worker queues and producer–consumer pipelines.

### 5.8 Shared Mutable State: `Mutex`, Confinement and Atomics

Coroutines on `Default` or `IO` run in parallel, so they race on shared data exactly like threads. There's an extra trap: **a suspension point between a read and a write** lets other coroutines run in between, even on a single thread.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

class Wallet {
    private val mutex = Mutex()
    var balancePaise = 0L
        private set

    suspend fun credit(amount: Long) = mutex.withLock {   // suspends instead of blocking a thread
        val current = balancePaise
        yield()                                             // an await between read and write
        balancePaise = current + amount
    }
}

fun main() = runBlocking {
    // Unsafe: read-modify-write across a suspension point, no lock.
    var unsafe = 0L
    List(1_000) { launch(Dispatchers.Default) { val c = unsafe; yield(); unsafe = c + 100 } }.joinAll()
    println("unsafe lost updates = ${unsafe < 100_000}")           // unsafe lost updates = true

    val wallet = Wallet()
    List(1_000) { launch(Dispatchers.Default) { wallet.credit(100) } }.joinAll()
    println("mutex balance = ${wallet.balancePaise}")               // mutex balance = 100000

    // Thread confinement: all mutations go through one single-threaded dispatcher view.
    val ledgerThread = Dispatchers.Default.limitedParallelism(1)
    var confined = 0L
    List(1_000) { launch(Dispatchers.Default) { withContext(ledgerThread) { confined += 100 } } }.joinAll()
    println("confined balance = $confined")                        // confined balance = 100000
}
```

What happens internally:

* In the unsafe version, many coroutines read the same `unsafe` value, suspend at `yield()`, and then overwrite each other's results.
* **`Mutex`** is a coroutine lock: a coroutine waiting for it suspends rather than blocking a thread. Unlike `synchronized`, it's **not reentrant** — calling `withLock` on the same mutex inside itself deadlocks.
* **Confinement** removes sharing instead of locking it: `limitedParallelism(1)` guarantees one coroutine at a time touches `confined`. `Dispatchers.Main` is the classic confinement — UI state is only mutated there.
* For simple counters, `AtomicInteger`/`AtomicLong` (or `MutableStateFlow.update { }`, which retries atomically) need no lock at all. `synchronized` is still fine around short, **non-suspending** critical sections.

### 5.9 Testing with Virtual Time

`kotlinx-coroutines-test` provides **`runTest`**, which runs a test in a `TestScope` with a **virtual clock**: `delay` doesn't wait in real time, it advances the scheduler's clock. Tests with minutes of delays finish in milliseconds and are deterministic.

| API | Purpose |
| --- | ------- |
| `runTest { }` | Runs the test body; skips delays; fails on uncaught exceptions; times out (60 s real time by default) |
| `StandardTestDispatcher(testScheduler)` | Queues coroutines; they run only when the scheduler advances |
| `UnconfinedTestDispatcher(testScheduler)` | Starts coroutines eagerly — handy for collecting flows in tests |
| `advanceTimeBy(ms)` / `runCurrent()` / `advanceUntilIdle()` | Move virtual time forward / run what's due now / run everything |
| `currentTime` | Virtual time in milliseconds |
| `backgroundScope` | For coroutines that never end (hot flows); cancelled when the test ends |
| `Dispatchers.setMain(dispatcher)` | Replace `Dispatchers.Main` in JVM unit tests (Android) |

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.test.*

/** Production code takes its dispatcher as a parameter, so tests can replace it. */
class ReceiptRepository(private val io: CoroutineDispatcher = Dispatchers.IO) {
    suspend fun fetch(id: String): String = withContext(io) {
        delay(2_000)                                 // slow network
        "receipt-$id"
    }
}

class StatusPoller(private val scope: CoroutineScope) {
    val seen = mutableListOf<String>()
    fun start() = scope.launch {
        repeat(3) { attempt -> delay(5_000); seen += "poll-${attempt + 1}" }
    }
}

fun main() {
    runTest {
        val repo = ReceiptRepository(StandardTestDispatcher(testScheduler))
        val receipt = repo.fetch("r1")               // 2 s of virtual time, ~0 ms of real time
        println("$receipt at virtual $currentTime ms")
    }
    runTest {
        val poller = StatusPoller(this)
        poller.start()
        advanceTimeBy(5_001)
        println("after 5 s: ${poller.seen}")
        advanceTimeBy(5_000)
        println("after 10 s: ${poller.seen}")
        advanceUntilIdle()
        println("idle: ${poller.seen} at $currentTime ms")
    }
    val real = System.currentTimeMillis()
    runTest { delay(60_000) }
    println("a 60 s delay took < 1 s real time: ${System.currentTimeMillis() - real < 1_000}")
}
```

Output:

```text
receipt-r1 at virtual 2000 ms
after 5 s: [poll-1]
after 10 s: [poll-1, poll-2]
idle: [poll-1, poll-2, poll-3] at 15000 ms
a 60 s delay took < 1 s real time: true
```

What happens internally:

* All test dispatchers sharing `testScheduler` share one virtual clock. Because `ReceiptRepository` accepts its dispatcher, the test can substitute one on that clock. Code that hard-codes `Dispatchers.IO` would really sleep for 2 seconds.
* `advanceTimeBy(5_001)` runs every task due up to that time — the first poll at 5,000 ms — and stops.
* In real tests you'd use `assertEquals` instead of `println`, usually inside JUnit `@Test` functions, and libraries such as Turbine for asserting on flows.

> **Note:** On Android, call `Dispatchers.setMain(StandardTestDispatcher())` in a test rule before creating a `ViewModel` (and `Dispatchers.resetMain()` after), because `viewModelScope` uses `Dispatchers.Main`, which doesn't exist in local JVM tests.

### 5.10 Debugging Coroutines

* **Debug mode**: run with the JVM property `-Dkotlinx.coroutines.debug` (enabled automatically when assertions are on in debug builds) to append `@coroutine-name#id` to thread names and add coroutine creation frames to stack traces.
* **`CoroutineName`**: name long-lived coroutines (`launch(CoroutineName("status-poller"))`) so logs and dumps are readable.
* **Android Studio debugger**: the Coroutines tab shows running and suspended coroutines with their states and stacks when the debugger is attached.
* **`DebugProbes`** (`kotlinx-coroutines-debug`): `DebugProbes.dumpCoroutines()` prints every live coroutine and where it's suspended — a quick way to find coroutines that never end.
* **Production**: install a `CoroutineExceptionHandler` on app-level scopes that reports to crash reporting, include coroutine names in breadcrumbs, and track metrics such as "work still running at screen exit".
* **System traces** (Perfetto) show main-thread blocking regardless of whether coroutines or threads caused it.

---

## 6. Step-by-Step Execution

Let's trace EduVerse's home screen. Four widgets load in parallel under `supervisorScope`. Announcements fail; recommendations are too slow and get a 250 ms budget. The screen must still render. Virtual time makes every timestamp exact.

<!-- diagram: diagrams/12-home-trace.mmd -->
```mermaid
flowchart TB
    T0["t=0 · supervisorScope<br/>starts 4 async children"] --> T1["t=100 · profile = Asha"]
    T1 --> T2["t=200 · announcements throws<br/>siblings keep running<br/>fallback text shown"]
    T2 --> T3["t=250 · recommendations timeout<br/>withTimeoutOrNull → null"]
    T3 --> T4["t=300 · timetable done<br/>scope returns the home model"]
```

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.test.*

/** Awaits, or returns a fallback on failure — without swallowing cancellation. */
suspend fun <T> Deferred<T>.awaitOr(fallback: (Throwable) -> T): T =
    try { await() } catch (e: CancellationException) { throw e } catch (e: Exception) { fallback(e) }

fun TestScope.log(msg: String) = println("[t=$currentTime] $msg")

fun main() = runTest {
    val home = supervisorScope {
        val profile = async { delay(100); "Asha" }
        val timetable = async { delay(300); "3 lessons" }
        val announcements = async<String> { delay(200); throw RuntimeException("CMS down") }
        val recommendations = async { withTimeoutOrNull(250) { delay(400); "5 courses" } }
        log("4 children started")

        val p = profile.await();                                     log("profile = $p")
        val a = announcements.awaitOr { "hidden (${it.message})" }; log("announcements = $a")
        val r = recommendations.await() ?: "skipped (slow)";        log("recommendations = $r")
        val t = timetable.await();                                   log("timetable = $t")
        listOf(p, t, a, r)
    }
    log("home ready: $home")
}
```

Output:

```text
[t=0] 4 children started
[t=100] profile = Asha
[t=200] announcements = hidden (CMS down)
[t=250] recommendations = skipped (slow)
[t=300] timetable = 3 lessons
[t=300] home ready: [Asha, 3 lessons, hidden (CMS down), skipped (slow)]
```

**Step 1:** `runTest` creates a `TestScope` whose scheduler controls virtual time, starting at 0.

**Step 2:** `supervisorScope` creates a child scope with a supervisor job. Each `async` creates a child `Deferred`; with the test dispatcher they're queued, not yet running. `log` prints at t=0.

**Step 3:** `profile.await()` suspends the scope's body. The scheduler now runs the queued children until each hits its `delay`, recording wake-up times 100, 200, 250 (the timeout) and 300.

**Step 4:** Virtual time jumps to 100. `profile` completes, which resumes the body: it logs `profile = Asha` and calls `announcements.await()`, suspending again.

**Step 5:** At 200, `announcements` throws. In a regular `coroutineScope` this would cancel all siblings and the whole screen. Under `supervisorScope`, only this child fails; the exception is stored in its `Deferred`. `awaitOr` rethrows nothing but `CancellationException`, so it returns the fallback text.

**Step 6:** At 250, `withTimeoutOrNull`'s timer fires inside `recommendations`. It cancels the inner `delay(400)` and returns `null` — a normal completion, not a failure. The body maps `null` to `"skipped (slow)"`.

**Step 7:** At 300, `timetable` completes; the body builds the list. `supervisorScope` waits for all children (all are done) and returns the list.

**Step 8:** If the user had left the screen at t=150, the `viewModelScope` above this code would be cancelled. That cancellation flows down through `supervisorScope` to every child — supervision only stops *failures* from spreading upward, not *cancellation* from spreading downward.

---

## 7. Time Complexity

Coroutines don't change the Big-O of your algorithms; they change the cost of **waiting** and of **concurrency**.

| Operation | Cost | Why |
| --------- | ---: | --- |
| Launch a coroutine | O(1), one small allocation | A `Job` + continuation object, queued on a dispatcher |
| Suspend and resume | O(1) | Return `COROUTINE_SUSPENDED`; later one `resumeWith` call and a dispatch |
| Call a suspend function that doesn't suspend | ~ a normal call | Returns its value directly — no dispatch |
| `withContext` to another dispatcher | O(1) plus a thread hand-off | Skipped entirely if the dispatcher is the same |
| Cancel a scope with n descendants | O(n) | Each child job is notified |
| Flow with k operators, n items | O(k · n) | Each item passes through each operator |
| `buffer`/`flowOn` boundary | O(1) per item + channel overhead | An extra coroutine and queue between stages |

Why thousands of coroutines are cheap: a thread that blocks waiting holds an OS thread and its stack; a suspended coroutine holds only its continuation. So waiting for n operations needs O(n) small objects, not O(n) threads:

```kotlin
import kotlinx.coroutines.*
import java.util.concurrent.atomic.AtomicInteger

fun main() = runBlocking {
    val done = AtomicInteger()
    val start = System.currentTimeMillis()
    val jobs = List(100_000) {
        launch {
            delay(1_000)                         // 100,000 coroutines waiting at the same time
            done.incrementAndGet()
        }
    }
    jobs.joinAll()
    println("completed = ${done.get()}")                                            // completed = 100000
    println("about one second, not 100,000 threads: ${System.currentTimeMillis() - start < 5_000}") // true
}
```

What happens internally:

* All 100,000 coroutines run on the single `runBlocking` thread. Each suspends in `delay`, which registers a timer and frees the thread. After about a second they all resume.
* The same with 100,000 platform threads would exhaust memory or the OS thread limit on a phone.

> **Clarification:** Coroutines make *waiting* cheap, not *computing*. CPU-bound work is still limited by cores: 100,000 coroutines hashing on `Dispatchers.Default` take as long as the hashing takes on that many cores.

---

## 8. Space Complexity

| Item | Memory | Notes |
| ---- | -----: | ----- |
| Suspended coroutine | Tens to a few hundred bytes plus captured variables (approximate) | Grows with the depth of the suspended call chain: one continuation per suspended frame |
| `Job` tree of n coroutines | O(n) | Parents keep references to active children |
| `buffer(capacity)` | O(capacity) | Default 64 items |
| `Channel.UNLIMITED` | Unbounded | A slow consumer can exhaust memory — prefer bounded capacities |
| `SharedFlow(replay = r)` | O(r) | Replay cache retained as long as the flow is reachable |
| `StateFlow` | O(1) | One current value |

Memory rules that matter on mobile:

* **A coroutine keeps alive everything it captures** until it finishes. A never-ending coroutine in a long-lived scope that captures a `Fragment` leaks it — the same leak as an anonymous `Runnable` ([Java §8](../java/README.md#8-memory-and-space)).
* **Hot flows and channels are resources.** `shareIn(…, SharingStarted.Eagerly)` in an application scope runs forever; use `WhileSubscribed` for screen-level data.
* **Deep recursion still uses the thread stack** while running; only *suspended* state moves to the heap.

---

## 9. Advantages and Risks

### Advantages

* Asynchronous code reads sequentially, with normal `try`/`catch`/`finally`.
* Structured concurrency gives automatic cleanup: cancel the owner, everything stops.
* Very cheap concurrency for I/O-bound work.
* First-class Android support (`viewModelScope`, `lifecycleScope`, Room, WorkManager, Compose).
* Deterministic tests with virtual time.

### Risks and Pitfalls

| Pitfall | What goes wrong | Fix |
| ------- | --------------- | --- |
| `GlobalScope.launch` | No owner: leaks, can't cancel, untestable | Lifecycle scopes or an injected app scope |
| Blocking on `Dispatchers.Main` | Jank, ANRs | `withContext(Dispatchers.IO)`; main-safe suspend functions |
| `runBlocking` in app code | Blocks a thread; on Main, freezes the app (can deadlock) | Make the caller suspend, or launch |
| Catching `Exception`/`Throwable` or `runCatching` around suspend calls | Swallows `CancellationException`; cancelled work keeps running | Catch specific types; rethrow `CancellationException` |
| CPU loop without checks | Ignores cancellation | `ensureActive()` / `yield()` |
| Collecting in `lifecycleScope.launch` without `repeatOnLifecycle` | Collects while the app is in the background | `repeatOnLifecycle(STARTED)` or `collectAsStateWithLifecycle` |
| Handler on an inner `launch` | Never called | Install on the root scope |
| Failed `async` never awaited (in a supervisor) | Error silently lost | Always `await`, or use `launch` |
| `CoroutineScope(Job())` inside a function | Breaks structure — work escapes its caller | `coroutineScope { }` |
| `Mutex` re-entered | Deadlock | Restructure; `Mutex` isn't reentrant |
| Hard-coded dispatchers | Slow, flaky tests | Inject dispatchers |

---

## Part II — Platform Examples

Sections 10–15 compare coroutines with each platform's concurrency model or connect them to it. Sections 16–18 show coroutine solutions for each domain.

---

## 10. Kotlin Coroutines vs Swift Concurrency

Swift's `async`/`await` (Swift 5.5+) is a close relative of Kotlin coroutines: both are cooperative, structured and cancellation-aware. Swift adds **actors** and compile-time data-race checking.

<!-- diagram: diagrams/13-swift-mapping.mmd -->
```mermaid
flowchart TB
    P1["suspend fun ⇄ async func"] ~~~ P2["coroutineScope + async ⇄<br/>async let · TaskGroup"]
    P2 ~~~ P3["Job.cancel · ensureActive ⇄<br/>Task.cancel · checkCancellation"]
    P3 ~~~ P4["Flow ⇄ AsyncSequence"]
    P4 ~~~ P5["Mutex · limitedParallelism 1 ⇄<br/>actor"]
    P5 ~~~ P6["Dispatchers.Main ⇄ MainActor"]
```

| Kotlin | Swift | Difference to remember |
| ------ | ----- | ---------------------- |
| `suspend fun` | `async func` | Swift marks every call site with `await` |
| `coroutineScope { async {…} }` | `async let` / `withTaskGroup` | Both structured |
| `launch` in a scope | `Task { }` | An unstructured `Task` inherits the actor and priority but isn't a child |
| `Job.cancel()`, `ensureActive()` | `task.cancel()`, `Task.checkCancellation()` | Both cooperative |
| `CancellationException` | `CancellationError` | |
| `Flow` | `AsyncSequence` / `AsyncStream` | Swift has fewer built-in operators |
| `Mutex`, confinement | `actor` | The compiler enforces actor isolation |
| `Dispatchers.Main` | `@MainActor` | Swift checks main-actor isolation at compile time |
| Library (`kotlinx.coroutines`) | Built into the language and runtime | |

The same patterns in Swift:

```swift
func loadProfile() async throws -> String {
    try await Task.sleep(nanoseconds: 100_000_000)
    return "Asha"
}

func loadTimetable() async throws -> [String] {
    try await Task.sleep(nanoseconds: 150_000_000)
    return ["Maths 9:00", "Physics 10:00"]
}

// async let ≈ async { } inside coroutineScope { }
func loadHome() async throws -> String {
    async let profile = loadProfile()
    async let timetable = loadTimetable()
    return "\(try await profile): \(try await timetable)"
}

print(try await loadHome())                                   // Asha: ["Maths 9:00", "Physics 10:00"]

// Cancellation is cooperative: Task.sleep throws CancellationError.
let download = Task {
    for chunk in 0..<10 {
        try Task.checkCancellation()
        print("downloading chunk \(chunk)")
        try await Task.sleep(nanoseconds: 40_000_000)
    }
}
try await Task.sleep(nanoseconds: 100_000_000)
download.cancel()
if case .failure(let error) = await download.result {
    print("download stopped: \(error is CancellationError)")  // download stopped: true
}

// actor ≈ Mutex or thread confinement, enforced by the compiler.
actor Wallet {
    private(set) var balancePaise = 0
    func credit(_ amount: Int) { balancePaise += amount }
}
let wallet = Wallet()
await withTaskGroup(of: Void.self) { group in
    for _ in 0..<1_000 { group.addTask { await wallet.credit(100) } }
}
print(await wallet.balancePaise)                               // 100000
```

What happens internally:

* `async let` starts a child task immediately; `try await profile` waits for it. If `loadHome` throws or is cancelled, its child tasks are cancelled — the same structured guarantee as `coroutineScope`.
* `Task.sleep` throws `CancellationError` when the task is cancelled, just as `delay` throws `CancellationException`. The download prints chunks 0–2 and stops.
* Each `await wallet.credit` hops onto the actor, which runs one call at a time — no lock in user code, and the compiler rejects unsynchronized access to `balancePaise` from outside.

---

## 11. Dart Example: Futures, Streams and Isolates

Dart's model is different at the root: each **isolate** has one thread, its own heap and an event loop. `async`/`await` interleaves work on that one thread; true parallelism means another isolate, which shares no memory.

| Kotlin | Dart | Difference to remember |
| ------ | ---- | ---------------------- |
| `suspend fun` returning `T` | `Future<T>` + `async`/`await` | A Dart `Future` starts running as soon as it's created |
| `awaitAll` / `coroutineScope` | `Future.wait` | No structured cancellation in Dart |
| `Job.cancel()` | — (Futures can't be cancelled); `StreamSubscription.cancel()` | Cancel streams, or pass a cancellation token |
| `Flow` | `Stream` | Single-subscription ≈ cold, broadcast ≈ hot |
| `Dispatchers.Default` | `Isolate.run` / `compute` | Separate heap; data is copied or transferred |
| Shared memory + `Mutex` | No shared memory | No data races within an isolate |

```dart
import 'dart:async';
import 'dart:isolate';

Future<String> loadProfile() =>
    Future.delayed(const Duration(milliseconds: 100), () => 'Asha');
Future<List<String>> loadTimetable() => Future.delayed(
    const Duration(milliseconds: 150), () => ['Maths 9:00', 'Physics 10:00']);

int sumOfSquares(int n) {
  var total = 0;
  for (var i = 1; i <= n; i++) {
    total += i * i;
  }
  return total;
}

Future<void> main() async {
  // Future.wait ≈ awaitAll: both run concurrently on one event loop.
  final results = await Future.wait([loadProfile(), loadTimetable()]);
  print('${results[0]}: ${results[1]}');           // Asha: [Maths 9:00, Physics 10:00]

  // A Future can't be cancelled; a StreamSubscription can.
  final ticks = Stream.periodic(const Duration(milliseconds: 40), (i) => i);
  final seen = <int>[];
  final sub = ticks.listen(seen.add);
  await Future<void>.delayed(const Duration(milliseconds: 100));
  await sub.cancel();
  print('chunks before cancel: $seen');            // chunks before cancel: [0, 1]

  // CPU work goes to another isolate (like Dispatchers.Default, but no shared memory).
  print(await Isolate.run(() => sumOfSquares(1000)));   // 333833500
}
```

What happens internally:

* Both futures are created — and start — before `Future.wait` is called; the event loop runs their timers concurrently on one thread.
* Cancelling the subscription stops the periodic stream; there's no equivalent for a single `Future`, so Dart code passes flags or uses packages for cancellable operations. Kotlin's structured cancellation has no direct Dart counterpart.
* `Isolate.run` spawns a short-lived isolate, runs the function on another thread with its own heap, and sends the result back as a message.

---

## 12. Android Example

*Android-only: these snippets need AndroidX Lifecycle, Compose, WorkManager and `kotlinx-coroutines-android`.*

| Scope / API | Lifetime | Use for |
| ----------- | -------- | ------- |
| `viewModelScope` | Until `ViewModel.onCleared()` | Loading data, user actions |
| `lifecycleScope` | Until the `LifecycleOwner` is destroyed | One-off UI work |
| `repeatOnLifecycle(STARTED)` | Restarts the block each time the UI starts; cancels on stop | Collecting flows in Views |
| `collectAsStateWithLifecycle()` | Same, for Compose | Collecting flows in Compose |
| `CoroutineWorker` | Survives process death; constraints and retries | Guaranteed background work |

<!-- diagram: diagrams/14-repeat-on-lifecycle.mmd -->
```mermaid
flowchart TB
    C["onCreate<br/>lifecycleScope.launch"] --> R["repeatOnLifecycle STARTED"]
    R --> S1["onStart → collect flow"]
    S1 --> ST["onStop → collection cancelled"]
    ST --> S2["onStart again → collect again"]
    S2 --> D["onDestroy → whole block ends"]
```

```kotlin
class PaymentStatusViewModel(
    private val repository: PaymentRepository,
    private val io: CoroutineDispatcher = Dispatchers.IO,   // injected for tests
) : ViewModel() {

    private val paymentId = MutableStateFlow<String?>(null)

    /** Polls only while the UI is subscribed (plus 5 s for rotation). */
    val status: StateFlow<PaymentStatus?> = paymentId
        .filterNotNull()
        .flatMapLatest { id -> repository.pollStatus(id) }   // a new id cancels the old polling
        .flowOn(io)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)

    fun track(id: String) { paymentId.value = id }

    fun refund(id: String) {
        viewModelScope.launch {
            try {
                repository.refund(id)                         // main-safe suspend fun
            } catch (e: IOException) {
                // show a retry message; CancellationException still propagates
            }
        }
    }
}

// Fragment / Activity with Views
override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
    viewLifecycleOwner.lifecycleScope.launch {
        viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
            viewModel.status.collect { status -> render(status) }   // cancelled in onStop
        }
    }
}

// Compose
@Composable
fun PaymentStatusScreen(viewModel: PaymentStatusViewModel) {
    val status by viewModel.status.collectAsStateWithLifecycle()
    Text(text = status?.name ?: "Checking…")
}

// Guaranteed work
class ReceiptUploadWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result = try {
        ReceiptUploader.from(applicationContext).uploadPending()
        Result.success()
    } catch (e: IOException) {
        Result.retry()
    }
}
```

What happens internally:

* `flatMapLatest` cancels the previous polling flow whenever a new payment ID arrives — no stale status can overwrite the new one.
* `WhileSubscribed(5_000)` stops polling 5 seconds after the screen stops collecting (app backgrounded), but survives rotation, where the new screen subscribes within milliseconds.
* `repeatOnLifecycle` is a suspend function that launches the block when the lifecycle reaches `STARTED` and cancels it when it falls below — then relaunches on the next start.
* `CoroutineWorker.doWork` runs on `Dispatchers.Default` by default; if WorkManager stops the work (constraints no longer met), the coroutine is cancelled.
* Testing: replace `Dispatchers.Main` with `Dispatchers.setMain(StandardTestDispatcher())`, inject a test dispatcher for `io`, and use `runTest` ([§5.9](#59-testing-with-virtual-time)).

More on Android lifecycles: [Android](../../04-mobile-platform/android/README.md).

---

## 13. Flutter Example: Cancelling Kotlin Work from Dart

*Android-only: the Kotlin side of a Flutter plugin, plus its Dart counterpart.*

A Dart `Future` from `invokeMethod` can't be cancelled, so when a Flutter screen closes, the Kotlin coroutine behind it keeps running unless the plugin offers explicit cancellation. A common pattern is a request ID plus a `cancel` method:

```kotlin
class LessonDownloadPlugin : FlutterPlugin, MethodChannel.MethodCallHandler {
    private lateinit var channel: MethodChannel
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val jobs = mutableMapOf<String, Job>()           // touched only on the main thread

    override fun onAttachedToEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        channel = MethodChannel(binding.binaryMessenger, "eduverse/downloads")
        channel.setMethodCallHandler(this)
    }

    override fun onMethodCall(call: MethodCall, result: MethodChannel.Result) {
        val requestId = call.argument<String>("requestId")
        if (requestId == null) {
            result.error("ARG", "requestId required", null)
            return
        }
        when (call.method) {
            "download" -> {
                val lessonId = call.argument<String>("lessonId").orEmpty()
                jobs[requestId] = scope.launch {
                    try {
                        val path = withContext(Dispatchers.IO) { LessonStore.download(lessonId) }
                        result.success(path)
                    } catch (e: CancellationException) {
                        result.error("CANCELLED", "download cancelled", null)
                        throw e
                    } catch (e: IOException) {
                        result.error("NETWORK", e.message, null)
                    } finally {
                        jobs.remove(requestId)
                    }
                }
            }
            "cancel" -> {
                jobs[requestId]?.cancel()
                result.success(null)
            }
            else -> result.notImplemented()
        }
    }

    override fun onDetachedFromEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        channel.setMethodCallHandler(null)
        scope.cancel()                                        // engine gone: stop everything
    }
}
```

```dart
// Dart side
import 'package:flutter/services.dart';

const _channel = MethodChannel('eduverse/downloads');

Future<String?> downloadLesson(String requestId, String lessonId) =>
    _channel.invokeMethod<String>('download', {'requestId': requestId, 'lessonId': lessonId});

Future<void> cancelDownload(String requestId) =>
    _channel.invokeMethod<void>('cancel', {'requestId': requestId});

// In a State's dispose(): cancelDownload(myRequestId);
```

What happens internally:

* Each download is a child of the plugin's scope, keyed by a request ID the Dart side chose. The map is only touched on the main thread (`Dispatchers.Main.immediate`, where channel calls arrive), so it needs no lock.
* Cancelling the `Job` cancels `LessonStore.download` at its next suspension point; the `CancellationException` handler still answers the Dart `Future` (so it doesn't hang) and rethrows to finish cancelling.
* `onDetachedFromEngine` cancels every outstanding download — structured cleanup at the plugin boundary.

---

## 14. iOS Example: Coroutines Across Kotlin Multiplatform

With [Kotlin Multiplatform](../../04-mobile-platform/kotlin-multiplatform/README.md), coroutine-based shared code is called from Swift. The boundary is where the two concurrency models meet.

```kotlin
// commonMain — shared by Android and iOS
class PaymentStatusRepository(private val api: PaymentApi) {
    /** One-shot: exported to Swift as an async function (via a completion handler). */
    suspend fun currentStatus(paymentId: String): PaymentStatus = api.status(paymentId)

    /** Stream: Swift can't consume Flow directly. */
    fun observe(paymentId: String): Flow<PaymentStatus> = flow {
        while (true) {
            val status = api.status(paymentId)
            emit(status)
            if (status.isFinal) break
            delay(2_000)
        }
    }
}
```

```swift
// iOS app
import Shared

let repository = PaymentStatusRepository(api: PaymentApiKt.create())
let status = try await repository.currentStatus(paymentId: "pay_1")
```

What happens internally:

* Kotlin/Native exports `suspend` functions to Objective-C with a completion handler; Swift imports those as `async` functions, so `try await` works. Cancelling the Swift `Task`, however, doesn't cancel the Kotlin coroutine by default.
* `Flow` has no direct Swift equivalent. Teams either expose a small Kotlin wrapper (a `watch(onEach:onComplete:)` function that returns a cancellable handle backed by a `Job`) or use community tools such as SKIE or KMP-NativeCoroutines, which generate `AsyncSequence` adapters with cancellation wired through.
* On iOS, `Dispatchers.Main` maps to the main queue, and Kotlin/Native's memory manager lets coroutines move objects between threads freely.

> **Note:** Swift's own concurrency model is covered in [Swift](../swift/README.md); [§10](#10-kotlin-coroutines-vs-swift-concurrency) compares the two.

---

## 15. React Native Example: The JS Event Loop Meets Coroutines

React Native's JavaScript runs on a **single JS thread with an event loop** — like a Dart isolate: Promises interleave work on one thread, and nothing blocks except long synchronous code. Native modules do their heavy lifting on native threads; on Android, coroutines are a natural fit.

| Kotlin coroutines | JavaScript (Hermes) |
| ----------------- | ------------------- |
| `suspend fun` | `async function` / `Promise` |
| `coroutineScope` + `async` | `Promise.all` |
| `Job.cancel()` | `AbortController` (where supported), or ignore late results |
| `Flow` | Event emitters, observables |
| Many threads via dispatchers | One JS thread; native threads behind modules |

*Android-only: the Kotlin side of a Turbo Module that streams status events.*

```kotlin
class PayFlowStatusModule(context: ReactApplicationContext) : NativePayFlowStatusSpec(context) {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    private val watchers = ConcurrentHashMap<String, Job>()

    override fun getName() = NAME

    override fun startWatching(paymentId: String) {
        watchers.remove(paymentId)?.cancel()
        watchers[paymentId] = scope.launch {
            PayFlow.statusFlow(paymentId).collect { status ->
                emitOnStatus(Arguments.createMap().apply {      // generated event emitter (New Architecture)
                    putString("paymentId", paymentId)
                    putString("status", status.name)
                })
            }
        }
    }

    override fun stopWatching(paymentId: String) {
        watchers.remove(paymentId)?.cancel()
    }

    override fun invalidate() {
        scope.cancel()
        super.invalidate()
    }

    companion object { const val NAME = "PayFlowStatus" }
}
```

```tsx
// usePaymentStatus.ts
import { useEffect, useState } from 'react';
import PayFlowStatus from './NativePayFlowStatus';

export function usePaymentStatus(paymentId: string): string | null {
  const [status, setStatus] = useState<string | null>(null);

  useEffect(() => {
    const subscription = PayFlowStatus.onStatus((event) => {
      if (event.paymentId === paymentId) setStatus(event.status);
    });
    PayFlowStatus.startWatching(paymentId);
    return () => {
      subscription.remove();                    // stop receiving events
      PayFlowStatus.stopWatching(paymentId);    // cancel the Kotlin coroutine
    };
  }, [paymentId]);

  return status;
}
```

What happens internally:

* The Kotlin `Flow` is collected in a coroutine on `Default`; each value is sent to JS as an event. The event object crosses from the ART heap to the JS heap; the coroutine, its `Job` and the flow stay native.
* The `useEffect` cleanup does both halves of cancellation: it removes the JS listener and tells native code to cancel the coroutine. Without `stopWatching`, the native poller would keep running after the component unmounts.
* The event emitter shown (`emitOnStatus` / `onStatus`) is the kind Codegen generates from an `EventEmitter` declared in the module's TypeScript spec in recent React Native versions; older modules use `RCTDeviceEventEmitter` instead.

More: [React Native](../../04-mobile-platform/react-native/README.md).

---

## 16. FinTech Example: Payment Status Polling

PayFlow polls with exponential backoff, retries network errors, removes duplicate statuses, stops at a final status, and gives up after a deadline with "unknown" — never "failed". Virtual time makes the schedule visible.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.test.*
import java.io.IOException

enum class Status {
    PENDING, AUTHORIZED, CAPTURED, FAILED;
    val isFinal get() = this == CAPTURED || this == FAILED
}

/** Fake gateway with a scripted sequence of statuses; null means a network error. */
class Gateway(private val script: List<Status?>) {
    var calls = 0
    suspend fun status(paymentId: String): Status {
        delay(200)                                              // request latency
        val s = script[minOf(calls++, script.lastIndex)]
        return s ?: throw IOException("timeout")
    }
}

/** Polls with backoff until a final status; network errors are retried. */
fun Gateway.pollStatus(paymentId: String): Flow<Status> = flow {
    var wait = 1_000L
    while (true) {
        val status = try { status(paymentId) } catch (e: IOException) { null }
        if (status != null) {
            emit(status)
            if (status.isFinal) return@flow
        }
        delay(wait)
        wait = minOf(wait * 2, 8_000)
    }
}.distinctUntilChanged()

fun main() = runTest {
    val ok = Gateway(listOf(Status.PENDING, null, Status.PENDING, Status.AUTHORIZED, Status.CAPTURED))
    val final = withTimeoutOrNull(60_000) {
        ok.pollStatus("pay_1").onEach { println("[t=$currentTime] $it") }.first { it.isFinal }
    }
    println("final = $final after ${ok.calls} calls")

    val stuck = Gateway(listOf(Status.PENDING))
    val start = currentTime
    val result = withTimeoutOrNull(30_000) { stuck.pollStatus("pay_2").first { it.isFinal } }
    println("stuck: ${result ?: "UNKNOWN - reconcile later"} after ${stuck.calls} calls, ${currentTime - start} ms")
}
```

Output:

```text
[t=200] PENDING
[t=7800] AUTHORIZED
[t=16000] CAPTURED
final = CAPTURED after 5 calls
stuck: UNKNOWN - reconcile later after 6 calls, 30000 ms
```

What happens internally:

* Calls happen at 200, 1,400 (network error, skipped), 3,600 (`PENDING` again — removed by `distinctUntilChanged`), 7,800 and 16,000 ms, with waits doubling 1 → 2 → 4 → 8 s.
* `first { it.isFinal }` cancels the polling flow as soon as `CAPTURED` arrives — no extra request.
* For the stuck payment, `withTimeoutOrNull(30_000)` cancels the flow mid-`delay` and returns `null`. The app shows "processing — we'll notify you" and reconciles later; it must not tell the user the payment failed, because the money may have moved.
* In the app this flow sits behind `flatMapLatest` in a `ViewModel` ([§12](#12-android-example)), so leaving the screen cancels it too.

---

## 17. EdTech Example: Parallel Lesson Downloads

EduVerse downloads a course's lessons for offline use, at most two at a time, reporting progress, and stops everything if the student cancels.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit
import kotlinx.coroutines.test.*

data class Progress(val lessonId: String, val percent: Int)

suspend fun download(lessonId: String, chunks: Int, progress: MutableSharedFlow<Progress>) {
    for (chunk in 1..chunks) {
        delay(100)                                               // one chunk over the network
        progress.emit(Progress(lessonId, chunk * 100 / chunks))
    }
}

fun main() = runTest {
    val lessons = mapOf("L1" to 2, "L2" to 4, "L3" to 2, "L4" to 2, "L5" to 4)
    val progress = MutableSharedFlow<Progress>(extraBufferCapacity = 64)
    val completed = mutableListOf<String>()
    val watcher = launch { progress.filter { it.percent == 100 }.collect { completed += it.lessonId } }

    val permits = Semaphore(2)                                   // at most 2 downloads at once
    val start = currentTime
    coroutineScope {
        lessons.forEach { (id, chunks) -> launch { permits.withPermit { download(id, chunks, progress) } } }
    }
    println("all 5 done in ${currentTime - start} ms, order = $completed")

    // The student cancels midway: unfinished downloads stop at their next suspension point.
    completed.clear()
    val batch = launch {
        lessons.forEach { (id, chunks) -> launch { permits.withPermit { download(id, chunks, progress) } } }
    }
    advanceTimeBy(250)
    batch.cancelAndJoin()
    println("after cancel at 250 ms: completed = $completed, batch cancelled = ${batch.isCancelled}")
    watcher.cancel()
}
```

Output:

```text
all 5 done in 800 ms, order = [L1, L2, L3, L4, L5]
after cancel at 250 ms: completed = [L1], batch cancelled = true
```

What happens internally:

* All five coroutines start, but the `Semaphore` lets only two hold a permit. L1 (200 ms) and L2 (400 ms) run first; L3 takes L1's permit at 200 ms; L4 and L5 start at 400 ms. Total: 800 ms instead of 1,400 ms sequentially, without flooding the network.
* `withPermit` releases the permit in a `finally`, so a failed or cancelled download never leaks a permit.
* Cancelling `batch` cancels all its children: L2 and L3 stop mid-download, and L4/L5 are cancelled while still waiting for a permit.
* `Dispatchers.IO.limitedParallelism(2)` is an alternative bound, but it limits *threads running*, not *downloads in progress*: a suspended download releases its thread. The semaphore bounds the downloads themselves.
* In production, each lesson would be a WorkManager job so downloads survive the app being closed.

---

## 18. AI Example: Streaming Tokens and Type-Ahead

EduVerse's AI tutor SDK delivers tokens through a listener. `callbackFlow` turns it into a `Flow`, so streaming, budgets and cancellation compose with everything else.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.test.*

/** A third-party streaming SDK with a listener API (the kind you wrap, not write). */
class TutorSdk(private val scope: CoroutineScope) {
    interface Listener { fun onToken(t: String); fun onDone(); fun onError(e: Throwable) }
    var openStreams = 0
    fun stream(prompt: String, listener: Listener): () -> Unit {
        openStreams++
        val job = scope.launch {
            for (t in listOf("Photo", "synthesis ", "turns ", "light ", "into ", "sugar.")) { delay(50); listener.onToken(t) }
            listener.onDone()
        }
        return { job.cancel(); openStreams-- }                        // the SDK's "cancel" handle
    }
}

/** callbackFlow adapts the listener; awaitClose guarantees the SDK stream is closed. */
fun TutorSdk.answer(prompt: String): Flow<String> = callbackFlow {
    val cancel = stream(prompt, object : TutorSdk.Listener {
        override fun onToken(t: String) { trySend(t) }
        override fun onDone() { close() }
        override fun onError(e: Throwable) { close(e) }
    })
    awaitClose { cancel() }
}

fun main() = runTest {
    val sdk = TutorSdk(backgroundScope)
    val text = sdk.answer("photosynthesis?").toList().joinToString("")
    println("$text | open streams = ${sdk.openStreams}")

    val firstThree = sdk.answer("q").take(3).toList().joinToString("")
    println("budgeted: \"$firstThree\" | open streams = ${sdk.openStreams}")

    // Type-ahead: answer only the latest query; older requests are cancelled.
    val queries = flow { emit("ph"); delay(30); emit("pho"); delay(30); emit("photo") }
    val shown = mutableListOf<String>()
    queries.collectLatest { q ->
        shown += "$q -> " + sdk.answer(q).take(2).toList().joinToString("")
    }
    println("$shown | open streams = ${sdk.openStreams}")
}
```

Output:

```text
Photosynthesis turns light into sugar. | open streams = 0
budgeted: "Photosynthesis turns " | open streams = 0
[photo -> Photosynthesis ] | open streams = 0
```

What happens internally:

* `callbackFlow` gives the block a channel: listener callbacks `trySend` into it, and `close()` ends the flow normally (or with an error).
* `awaitClose { cancel() }` suspends until the flow is finished **or the collector is cancelled**, then runs the cleanup. That's why `openStreams` is 0 even after `take(3)` cut the stream short — no leaked network stream, no wasted tokens.
* `collectLatest` cancels the answer for `"ph"` when `"pho"` arrives 30 ms later (before its first token at 50 ms), and the same for `"pho"`. Only `"photo"` completes, so a slow old answer can never overwrite a newer one.
* `trySend` never suspends; with the default buffer, a burst of tokens is queued. For a UI that only shows the latest partial text, `.conflate()` downstream would drop intermediate states.

---

## 19. Company Lens

| Company | Hypothetical scenario |
| ------- | --------------------- |
| **Google** | If designing a Jetpack library, you would make every suspend function main-safe and expose data as `Flow`, documenting which dispatcher (if any) callers must use. |
| **Stripe** | If designing payment confirmation in a mobile SDK, you would poll with backoff inside `withTimeoutOrNull` and report timeouts as "unknown, reconcile" rather than failure. |
| **Razorpay** | If designing a checkout SDK used inside merchant apps, you would run SDK work in an SDK-owned `SupervisorJob` scope and cancel it when the checkout UI closes. |
| **PhonePe** | If designing a transaction-history screen with live updates, you would share one upstream with `shareIn(…, WhileSubscribed(5_000))` so multiple widgets don't open multiple sockets. |
| **Physics Wallah** | If designing offline lecture downloads, you would bound parallelism with a `Semaphore`, report progress as a `Flow`, and hand long downloads to WorkManager. |
| **Teachmint** | If designing live-class chat, you would collect the message flow with `repeatOnLifecycle(STARTED)` so backgrounded apps stop processing messages. |

---

## 20. Architecture Insight

A Staff Engineer treats coroutines as an **ownership and lifetime system**, not just a threading library. The design question is always: *which scope owns this work, and what event ends it?*

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Failure isolation | `coroutineScope` — all-or-nothing | `supervisorScope` — partial results |
| Stream sharing | Cold flows — simple, per-collector work | `stateIn`/`shareIn` — shared work, lifecycle to manage |
| Backpressure | Suspend / `buffer` — every value | `conflate` / `collectLatest` — freshness over completeness |
| Shared state | `Mutex` — flexible | Confinement — simpler, no deadlocks |
| Dispatchers | Hard-coded — less code | Injected — testable, configurable |

How experienced teams apply this:

* **Provide scopes and dispatchers through dependency injection**; ban `GlobalScope` and `runBlocking` in app code with lint.
* **Make every suspend function main-safe** and every repository return `Flow` for observable data.
* **Decide failure semantics per screen**: which widgets may fail independently (`supervisorScope`), which must succeed together (`coroutineScope`).
* **Review every broad `catch`** in suspend code for swallowed cancellation.
* **Test with `runTest`** and virtual time; treat flaky coroutine tests as a sign of hard-coded dispatchers.
* **Instrument**: name long-lived coroutines, report uncaught exceptions from root scopes, and alert on ANR regressions.

Experienced engineers ask:

> "If the user leaves right now, what keeps running — and should it?"

---

## 21. Design Decision Lab

**Scenario:** When a PayFlow payment is captured, the checkout screen must navigate to the receipt screen exactly once. The status arrives in the `ViewModel` from the polling flow.

**Should the team:**

* **Option A** — Emit a one-off event, `NavigateToReceipt(id)`, on a `MutableSharedFlow` (or a `Channel`) that the UI collects?
* **Option B** — Put `receiptId` into the screen's `UiState`; the UI navigates when it sees it and then calls `viewModel.onReceiptShown()`, which clears it?

<!-- diagram: diagrams/15-events-decision.mmd -->
```mermaid
flowchart TB
    Start["payment captured:<br/>navigate to receipt"] --> A
    Start --> B
    subgraph A["Option A — SharedFlow event"]
        A1["emit NavigateToReceipt"] --> A2["lost if no collector,<br/>e.g. during rotation"]
    end
    subgraph B["Option B — part of UiState"]
        B1["state.receiptId = r1"] --> B2["UI navigates, then calls<br/>onReceiptShown"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A looks natural, but timing breaks it. A `SharedFlow` with no replay drops the event if no collector is active at that moment — for example during rotation, or while the app is briefly in the background and `repeatOnLifecycle` has stopped collecting ([§5.6](#56-hot-flows-stateflow-sharedflow-statein-and-sharein)). Adding replay makes the event fire again after rotation. A `Channel` delivers each event once, but an event can still be received during a lifecycle transition and lost before the UI acts on it.

Option B makes the navigation part of state, which `StateFlow` never loses: whenever the UI collects, it sees `receiptId` and navigates, then acknowledges so the state is cleared. It survives rotation, process-death restoration (if saved in `SavedStateHandle`) and tests trivially — assert on state, not on timing.

Android's architecture guidance recommends **Option B**: model UI events as state, and have the UI report back when it has handled them.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* A suspend function compiles to a state machine; suspension saves state in a continuation and frees the thread.
* A `CoroutineContext` combines a `Job`, a dispatcher, a name and an exception handler; children inherit and override it.
* Structured concurrency: parents wait for children, cancellation flows down, failures flow up unless a supervisor stops them.
* Cancellation is cooperative — check with `ensureActive`/`yield`, clean up with `NonCancellable`, bound with timeouts.
* `launch` reports uncaught exceptions to the root handler; `async` holds them until `await`.
* Flow is cold and sequential; `flowOn` moves upstream work, `stateIn`/`shareIn` make it hot, and `buffer`/`conflate`/`collectLatest` handle backpressure.
* Channels hand work to exactly one receiver; `Mutex`, confinement and atomics protect shared state.
* On Android, use `viewModelScope`, `repeatOnLifecycle` and `CoroutineWorker`; test with `runTest` and injected dispatchers.

**Next chapters:** [Swift](../swift/README.md) · [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) · [Android](../../04-mobile-platform/android/README.md)

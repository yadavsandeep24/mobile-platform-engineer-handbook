# Swift Concurrency — Interview Questions

## Beginner

1. What is a suspension point, and how is suspending different from blocking?
2. What is the difference between `Task {}` and `Task.detached {}`?
3. How does cancellation work in Swift Concurrency?
4. When would you use `async let` instead of a task group?
5. What does the SwiftUI `.task` modifier do?

## Intermediate

1. What is the cooperative thread pool, and why must you never block inside async code?
2. What happens when one child of a `withThrowingTaskGroup` throws?
3. What is actor reentrancy, and how do you write actor code that is safe despite it?
4. How do you wrap a completion-handler API with a continuation, and what are the rules?
5. How do you turn a delegate API into an `AsyncStream`, and how do you choose a buffering policy?

## Senior

1. What does `Sendable` check, and what is region-based isolation in Swift 6?
2. How do `@MainActor` and custom global actors work, and when would you create one?
3. What are task-local values, and how does priority escalation work?
4. How do you test async code reliably?
5. How do you profile and debug Swift Concurrency problems in production apps?

## Staff Engineer

1. Plan the migration of a large iOS app from GCD and completion handlers to Swift Concurrency and the Swift 6 language mode.
2. Design the concurrency architecture of a payments SDK: idempotent payments, status polling and cancellation.
3. Define the guidelines, review checklist and production signals for async code in a 50-engineer iOS organisation.

---

# Model Interview Answers

## Beginner

### Q1. What is a suspension point, and how is suspending different from blocking?

**Answer**

A suspension point is an `await`: a place where the current task may pause until a result is ready. When a task suspends, Swift saves its local state on the heap and gives the thread back so it can run other tasks; when the result arrives, the task continues, possibly on a different thread. Blocking means the thread itself waits and can do nothing else, like `Thread.sleep` or a semaphore wait. Suspending lets a few threads serve thousands of waiting tasks; blocking wastes a thread for the whole wait.

---

### Q2. What is the difference between `Task {}` and `Task.detached {}`?

**Answer**

Both create a new top-level (unstructured) task that runs independently of the code that created it. `Task {}` inherits the creator's actor, priority and task-local values — so a `Task {}` started in a `@MainActor` view model runs on the main actor. `Task.detached {}` inherits none of these: it runs on the global thread pool with the priority you give it. Neither is cancelled automatically when its creator is, so you keep the handle if you need to cancel it. Prefer `Task {}`, and use `Task.detached` only when you deliberately want to leave the current context.

---

### Q3. How does cancellation work in Swift Concurrency?

**Answer**

Cancellation is cooperative: calling `cancel()` on a task sets a flag on it and on all of its structured children, but nothing is stopped by force. Cancellation-aware functions such as `Task.sleep` and `URLSession` notice the flag and throw. Your own long-running code checks `Task.isCancelled` or calls `try Task.checkCancellation()`. For a legacy API with its own cancel method, `withTaskCancellationHandler` runs your cancel code as soon as the task is cancelled.

---

### Q4. When would you use `async let` instead of a task group?

**Answer**

Use `async let` when you know at compile time how many things to run in parallel, especially if they return different types — for example loading a profile and a streak together for a home screen. Use a task group when the number of tasks depends on data, such as downloading every lesson in a list. Both create structured child tasks that are cancelled with the parent and finished before the scope exits. A group also lets you process results in completion order and limit how many run at once.

---

### Q5. What does the SwiftUI `.task` modifier do?

**Answer**

`.task { }` starts an async task when the view appears and cancels it automatically when the view disappears, so work is tied to what's on screen. `.task(id:)` also cancels and restarts the task when the id changes, which is ideal for loading data for a selected item. The task inherits the main actor, so it can update view state directly. This removes most of the manual task management UIKit code needs.

---

## Intermediate

### Q1. What is the cooperative thread pool, and why must you never block inside async code?

**Answer**

Non-actor async code runs on a pool with roughly one thread per CPU core. It is "cooperative" because it relies on tasks returning their thread at suspension points instead of holding it. The pool doesn't grow when threads block, which avoids GCD's thread explosion, but means a blocking call removes one of very few threads: with 8 threads, 16 tasks that each block for 200 ms take two rounds instead of one, and unrelated tasks and actor work wait too. The compiler rejects some blocking APIs in async contexts (for example `Thread.sleep`), but not blocking hidden inside synchronous functions, semaphores or C libraries. Move unavoidable blocking work to a dedicated `DispatchQueue` and bridge it with a continuation.

---

### Q2. What happens when one child of a `withThrowingTaskGroup` throws?

**Answer**

The error is delivered when the parent iterates the group (`next()` or `for try await`). If the error leaves the group's body, the group cancels all remaining children and then waits for every one of them to finish before rethrowing — a group never leaves children running. Children that are suspended in cancellation-aware calls stop quickly; children that ignore cancellation delay the rethrow. If you want best-effort behaviour where one failure doesn't stop the others, catch errors inside each child (or use a non-throwing `withTaskGroup`) and return them as values. Results arrive in completion order, so collect or sort them if order matters.

---

### Q3. What is actor reentrancy, and how do you write actor code that is safe despite it?

**Answer**

An actor runs one piece of code at a time, but when a method hits an `await`, the actor can run other queued calls before the first one resumes. So state checked before an `await` may be different afterwards — two `pay(400)` calls on a 500 balance can both pass the check and drive the balance to -300. Swift made actors reentrant to avoid deadlocks. To stay safe, do the check and the state change in one synchronous stretch with no `await` between (for example, reserve funds before the fraud check), re-check invariants after every `await`, and deduplicate concurrent work by storing an in-flight `Task` in the actor so later callers await it. Complexity-wise, all calls to one actor are serialised, so a hot actor becomes a bottleneck like a lock.

---

### Q4. How do you wrap a completion-handler API with a continuation, and what are the rules?

**Answer**

Call `withCheckedContinuation` (or `withCheckedThrowingContinuation`) inside an `async` function; in its closure, start the legacy call and resume the continuation from its callback with `resume(returning:)`, `resume(throwing:)` or `resume(with: result)`. The calling task suspends without blocking a thread until resumed. The rule is **exactly once**: never resuming leaks the task forever (the checked version logs a warning), and resuming twice crashes. Make every callback path resume, including error and early-return paths, and avoid APIs that may call back multiple times — use `AsyncStream` for those. Objective-C methods with a trailing completion block already get an `async` version from the importer.

---

### Q5. How do you turn a delegate API into an `AsyncStream`, and how do you choose a buffering policy?

**Answer**

Create the stream with `AsyncStream.makeStream(of:bufferingPolicy:)` (Swift 5.9), keep the continuation in an adapter object that is the delegate, `yield` each delegate callback, `finish()` when the source ends, and set `onTermination` to stop the underlying producer (unregister, close the socket, stop the sensor). The buffering policy decides what happens when values arrive faster than the consumer reads: `.unbounded` keeps all (memory can grow without limit), `.bufferingNewest(n)` keeps the latest n — right for locations, prices and progress — and `.bufferingOldest(n)` keeps the first n. `AsyncStream` is designed for one consumer. Note that `onTermination` fires on finish, consumer cancellation, or release of the last reference — a `break` alone doesn't stop a stream something else still holds.

---

## Senior

### Q1. What does `Sendable` check, and what is region-based isolation in Swift 6?

**Answer**

`Sendable` marks types whose values may cross isolation domains — between tasks, actors and the main actor. Structs and enums with `Sendable` stored properties, actors, `final` classes with immutable `Sendable` state, and `@Sendable` closures qualify; `@unchecked Sendable` is a promise backed by your own locking. In the Swift 6 language mode, violations are errors, and global mutable variables must be isolated or immutable. Region-based isolation (SE-0414) relaxes this safely: the compiler tracks which values could be reachable from more than one domain, and lets you send even a non-`Sendable` value if the sender never uses it again (the `sending` keyword formalises this for parameters and results). Diagnostics like "sending 'cart' risks causing data races" come from this analysis, which runs after type checking — so `swiftc -typecheck` can pass while a full build fails. For migration, `-strict-concurrency=complete` gives the same checks as warnings in Swift 5 mode (sound since Swift 5.10).

---

### Q2. How do `@MainActor` and custom global actors work, and when would you create one?

**Answer**

A global actor is a single shared actor you attach by attribute to types, methods, properties or closures; everything annotated with it shares one serial executor. `@MainActor`'s executor is the main thread, so annotating view models and UI types makes the compiler prove UI state is only touched on the main thread, and calls from elsewhere need `await` (an actor hop). A custom global actor (`@globalActor actor DatabaseActor { static let shared = … }`) is useful when several types must share one serialisation domain — for example all SQLite access, or all access to a non-thread-safe C library. Trade-offs: each hop costs latency, so batch work per hop, and a busy global actor serialises everything on it. Swift 6.2 added an option to make a module main-actor-isolated by default, so check build settings when reasoning about where code runs. Use Instruments' Swift Actors instrument to see queue depth and contention.

---

### Q3. What are task-local values, and how does priority escalation work?

**Answer**

A `@TaskLocal` static property holds a value bound for a scope with `$value.withValue(_:)`. It's visible to that task and inherited by child tasks and `Task {}`, but not by `Task.detached`, which makes it ideal for request IDs, trace spans and logging context without threading parameters through every call. Priority escalation prevents priority inversion: when a higher-priority task awaits a lower-priority task (via `await task.value`, or work queued behind it on an actor), the runtime raises the lower task's current priority; its base priority is unchanged. It only works when the dependency is visible to the runtime — blocking on a `DispatchSemaphore` hides it, which is one reason never to block on async work. In production, priority problems show up as UI work waiting behind background tasks in the Swift Tasks instrument.

---

### Q4. How do you test async code reliably?

**Answer**

Write `async` test functions in Swift Testing (`@Test`) or XCTest and `await` results directly. Inject dependencies — a scripted actor standing in for the network — so tests are deterministic, and inject time: short intervals, or a `Clock` abstraction so tests advance time instead of sleeping. Explicitly test cancellation (start a task, cancel it, assert `CancellationError` and that no further work happens) and timeouts, since those are the paths that leak in production. Use `#expect(throws:)` with async closures, or `await fulfillment(of:timeout:)` for callback-based code in XCTest. Run the suite with Thread Sanitizer to catch races in code the compiler can't check, such as `@unchecked Sendable` types, and avoid fixed sleeps as synchronisation — they make tests slow and flaky on CI.

---

### Q5. How do you profile and debug Swift Concurrency problems in production apps?

**Answer**

Use Instruments' Swift Concurrency template (Swift Tasks and Swift Actors, Xcode 14+) to see task lifetimes and states, how many tasks are created, and actor queue depth; tasks still alive after a screen closes are unstructured leaks, and long actor queues mean contention. Use the Hangs instrument and Time Profiler for main-thread stalls, which often come from heavy synchronous work on the main actor. Thread Sanitizer finds runtime races in unchecked code, and the Memory Graph Debugger finds tasks or closures keeping objects alive. To expose code that blocks the cooperative pool, Apple has described running with `LIBDISPATCH_COOPERATIVE_POOL_STRICT=1`. In production, track hang rate, crash signatures from continuation misuse ("resumed more than once"), and custom `os_signpost` intervals around critical async flows.

---

## Staff Engineer

### Q1. Plan the migration of a large iOS app from GCD and completion handlers to Swift Concurrency and the Swift 6 language mode.

**Answer**

**Phase 0 — measure:** enable `-strict-concurrency=complete` as warnings in every module and record the warning count per module as a dashboard; record baseline hang rate and threading-related crash rate. **Phase 1 — foundations:** migrate leaf modules first (networking, persistence, utilities): add `async` APIs alongside the completion-handler ones, wrap legacy SDKs with checked continuations at the module edge, make models `Sendable` value types, and turn shared mutable singletons into actors or locked types. **Phase 2 — features:** feature teams adopt the async APIs, annotate view models `@MainActor`, replace `DispatchQueue.main.async` with isolation, and replace stored completion handlers with `.task` or stored, cancellable `Task`s. **Phase 3 — flip:** switch each module to the Swift 6 language mode once its warnings are zero; use `@preconcurrency import` for third-party modules that aren't annotated yet. **Budgets and rollout:** no new `@unchecked Sendable` without a review comment explaining the synchronisation; ship behind feature flags where behaviour changes; roll out via TestFlight and phased App Store releases, watching hang rate, crash-free sessions and continuation-misuse crashes at each stage, with the old code paths kept until the new ones are stable.

---

### Q2. Design the concurrency architecture of a payments SDK: idempotent payments, status polling and cancellation.

**Answer**

The public API is `async throws(PaymentError)` with `Sendable` request and result types, plus a thin completion-handler facade for Objective-C, Flutter and React Native hosts. Internally a `PaymentCoordinator` actor owns all payment state, keyed by idempotency key; it performs state transitions **before** any `await` (created → processing) so reentrant calls see the reservation, and stores in-flight `Task`s so a double tap awaits the same attempt instead of starting another. Retries reuse the same idempotency key with exponential backoff and jitter. Status polling is a structured function that races a polling loop against a deadline in a task group; the host screen's task owns it, so leaving cancels it. Legacy bank SDKs are wrapped in checked continuations with every callback path tested, and `withTaskCancellationHandler` forwards cancellation to SDKs that support it. **SLOs and signals:** payment success rate, p95 time-to-final-status, duplicate-charge rate (must be zero, verified server-side by idempotency keys), SDK-attributed hangs and crashes. **Testing and rollout:** inject the gateway and clock for deterministic tests, run Thread Sanitizer in CI, and roll out new flows behind remote flags to a beta merchant cohort first.

---

### Q3. Define the guidelines, review checklist and production signals for async code in a 50-engineer iOS organisation.

**Answer**

**Guidelines:** prefer structured concurrency (`async let`, task groups, `.task`); every unstructured `Task` has an owner that stores and cancels it; UI types are `@MainActor`; shared mutable state lives in actors with no `await` between check and update; blocking calls never run in async code; legacy APIs are bridged once, at module edges, with checked continuations or `AsyncStream` with an explicit buffering policy; long work checks cancellation. **Review checklist:** Who owns and cancels this task? What can change at each `await` inside this actor? Is every continuation resumed exactly once on every path? Is this `@unchecked Sendable` justified with a lock? Is this stream's buffer bounded and its producer stopped in `onTermination`? Is time injected for tests? **Tooling:** Swift 6 language mode per module, lint rules for `Task.detached`, `DispatchSemaphore` and `DispatchQueue.main.async` in new code, Thread Sanitizer in CI, and Instruments Swift Concurrency traces in the performance playbook. **Production signals:** main-thread hang rate, crash signatures for continuation misuse and `EXC_BAD_ACCESS` in collections, battery and network usage per session (leaked polling shows up here), and API request rates after screen exits. Review the signals monthly and turn recurring issues into lint rules or shared helpers.

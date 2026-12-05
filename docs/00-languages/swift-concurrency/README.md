# Swift Concurrency

> **Volume 0 – Languages**
>
> *"Concurrency is not about doing many things at once — it's about proving which things may happen at once."*

---

## 1. Introduction

PayFlow's payment-status screen polls the server every two seconds until a UPI payment succeeds or fails. In production, the polling never stops: a student pays for a course, closes the screen, and the app keeps polling for an hour, draining battery and hammering the API. A week later, a merchant reports that a customer was charged twice — two taps on "Pay" both passed a balance check inside an actor that was supposed to make that impossible.

Meanwhile, EduVerse's offline downloads freeze the whole app for seconds at a time. Nothing is wrong with the network; a decryption library makes a blocking call inside `async` code and starves Swift's thread pool.

All three bugs live in code that uses `async`/`await`. Swift Concurrency removes whole classes of bugs, but it has its own rules: what a suspension point allows, which tasks are cancelled with their parent, when an actor lets other calls in, and what the cooperative thread pool expects from your code.

The [Swift chapter](../swift/README.md#48-swift-concurrency) introduced `async`/`await`, `Task`, task groups, actors, `Sendable` and `@MainActor`. This chapter goes underneath them: how tasks are scheduled, how cancellation really propagates, why actors are reentrant, how Swift 6 proves code is race-free, how to bridge callbacks and delegates, and how to test and profile concurrent code. For threads, races and locks in general, see [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md).

<!-- diagram: diagrams/01-callbacks-vs-structured.mmd -->
```mermaid
flowchart TB
    subgraph CB["callbacks + GCD"]
        C1["fetchUser { … }"] --> C2["fetchCourses { … }"]
        C2 --> C3["completion on ?? thread<br/>called 0, 1 or 2 times"]
    end
    subgraph SC["async/await"]
        S1["let user = try await fetchUser()"] --> S2["let courses = try await …"]
        S2 --> S3["return · errors throw<br/>cancellation propagates"]
    end
    CB ~~~ SC
```

> **Note:** Code in this chapter is compiled with a Swift 6 compiler in the **Swift 6 language mode** (`-swift-version 6`), so every data-race check is an error. Minimum versions for each API are given where they matter.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain suspension points, the cooperative thread pool, and why blocking calls starve it.
* Choose between structured children, `Task {}` and `Task.detached`, and predict what each inherits.
* Make code cancellable with `Task.isCancelled`, `checkCancellation()` and `withTaskCancellationHandler`.
* Use `async let`, `withTaskGroup` and `withThrowingTaskGroup`, and predict what happens when a child fails.
* Find and fix actor reentrancy bugs, and use `@MainActor` and custom global actors.
* Read Swift 6 data-race diagnostics and make types `Sendable` the right way.
* Bridge callback and delegate APIs with continuations and `AsyncStream`, choosing a buffering policy.
* Use `@TaskLocal`, combine async code with GCD, Combine and SwiftUI, test it, and profile it with Instruments.

---

## 2. Why Was Structured Concurrency Invented?

### The Problem: Callbacks and Queues Don't Compose

Before Swift 5.5, iOS concurrency meant threads, **Grand Central Dispatch (GCD)** queues and completion handlers. GCD (2009) made it easy to run work in the background, but every asynchronous step became a callback:

```swift
import Foundation

struct User: Sendable { let id: Int }
struct Course: Sendable { let title: String }
enum APIError: Error { case offline }

// Callback style: each step nests, and every path must remember to call completion.
func fetchUser(_ completion: @escaping @Sendable (Result<User, Error>) -> Void) {
    DispatchQueue.global().async { completion(.success(User(id: 7))) }
}
func fetchCourses(for user: User, _ completion: @escaping @Sendable (Result<[Course], Error>) -> Void) {
    DispatchQueue.global().async { completion(.success([Course(title: "Algebra"), Course(title: "Optics")])) }
}

func loadHomeCallbacks(_ completion: @escaping @Sendable (Result<[String], Error>) -> Void) {
    fetchUser { userResult in
        switch userResult {
        case .failure(let error): completion(.failure(error))      // forget this → caller hangs
        case .success(let user):
            fetchCourses(for: user) { coursesResult in
                completion(coursesResult.map { $0.map(\.title) })   // which thread? the caller must guess
            }
        }
    }
}

// async/await style: the same flow reads top to bottom; errors propagate with `throws`.
func fetchUser() async throws -> User { User(id: 7) }
func fetchCourses(for user: User) async throws -> [Course] {
    [Course(title: "Algebra"), Course(title: "Optics")]
}
func loadHome() async throws -> [String] {
    let user = try await fetchUser()
    let courses = try await fetchCourses(for: user)
    return courses.map(\.title)
}

@main
struct Demo {
    static func main() async throws {
        let viaCallbacks: [String] = try await withCheckedThrowingContinuation { c in
            loadHomeCallbacks { c.resume(with: $0) }
        }
        print(viaCallbacks)
        print(try await loadHome())
    }
}
```

Output:

```
["Algebra", "Optics"]
["Algebra", "Optics"]
```

Both functions do the same work. The callback version has problems the compiler can't see:

| Callback problem | Consequence |
| ---------------- | ----------- |
| A path forgets to call `completion` | The caller waits forever (a "hang") |
| A path calls `completion` twice | UI updates twice; payments may be submitted twice |
| No standard thread for the callback | Every caller re-dispatches to the main queue "just in case" |
| Errors travel as values, by convention | Easy to drop or forget |
| No cancellation | Work continues after the screen closes unless each API invents its own token |
| No parent–child relationship | Nobody waits for background work or knows it exists |
| Thread explosion | Blocking work on concurrent queues makes GCD create more and more threads |

### Swift's Answer: Structured Concurrency

**Structured concurrency** applies the idea of structured programming (blocks and functions instead of `goto`) to concurrent work: every task has a parent scope, children can't outlive it, errors propagate upward, and cancellation propagates downward. Combined with compiler-checked isolation (actors, `Sendable`), it lets the compiler reason about concurrency the way it already reasons about types.

<!-- diagram: diagrams/02-history.mmd -->
```mermaid
flowchart TB
    T["NSThread, locks<br/>manual threads"] --> G["2009 · GCD<br/>queues + blocks"]
    G --> C["2019 · Combine<br/>reactive streams"]
    C --> A["2021 · Swift 5.5<br/>async/await, actors, Sendable"]
    A --> N["2023 · Swift 5.9<br/>makeStream, discarding groups"]
    N --> S["2024 · Swift 6<br/>data-race safety mode"]
```

> **Clarification:** GCD and Combine are not deprecated. They are still the right tools in some places (§4.10), and Swift Concurrency runs on top of the same OS thread machinery. What changed is the default way to write new asynchronous Swift code.

---

## 3. Problem Statement

> **How can a mobile app run many overlapping asynchronous operations — network calls, downloads, streams, timers — so that work stops when it's no longer needed, shared state is never corrupted, the main thread stays responsive, and the compiler can prove it?**

### EduVerse

Opening a course starts a dozen operations: lesson metadata, thumbnails, progress sync, an AI tutor stream, and background downloads. All of them must stop when the student leaves, and none may block scrolling.

### PayFlow

A checkout runs fraud checks, a bank authorization, and status polling with a deadline. Two taps must never produce two charges, and a status poll must never outlive its screen.

### Engineering Challenge

| Application | Concurrency risk | Tool in this chapter |
| ----------- | ---------------- | -------------------- |
| Messaging App | Typing indicators and message streams outlive the chat screen | `AsyncStream`, `.task` cancellation |
| Video Streaming | Prefetching segments blocks the pool | Suspending APIs, no blocking calls |
| FinTech App | Concurrent payments pass the same balance check | Actor reentrancy rules |
| EdTech App | One failed download aborts or hides the others | Task groups with per-child error handling |
| AI Assistant | Token generation continues after the user leaves | `onTermination`, cancellation |

Engineers must decide:

* Should this work be a **child** of the current task, or live on its own?
* Which **actor** owns this state, and what can change at each `await`?
* What should happen to buffered values when the consumer is slower than the producer?
* How will we **test** timing-dependent code without flaky sleeps?

---

## 4. Internal Working

### 4.1 Suspension Points and the Cooperative Thread Pool

Every `await` marks a **potential suspension point**. If the awaited work isn't ready, the current task **suspends**: its local state is saved in heap-allocated **async frames**, and the thread is handed back to run something else. When the result arrives, the task is scheduled again — possibly on a different thread.

<!-- diagram: diagrams/03-suspension.mmd -->
```mermaid
sequenceDiagram
    participant T1 as Thread 1
    participant T2 as Thread 2
    participant N as Network
    T1->>T1: Task A runs
    T1->>N: await fetch
    Note over T1: A suspended, frame on heap
    T1->>T1: Task B runs
    N-->>T2: response ready
    T2->>T2: Task A resumes
```

Tasks that aren't on an actor run on a **cooperative thread pool** with roughly one thread per CPU core. It's called cooperative because it relies on tasks giving threads back at suspension points instead of blocking them. The pool deliberately doesn't grow, which avoids GCD's thread explosion — but it means a blocking call holds one of very few threads.

```swift
import Foundation

let cores = ProcessInfo.processInfo.activeProcessorCount
let jobs = cores * 2                       // twice as many jobs as pool threads

func run(_ label: String, _ work: @escaping @Sendable () async -> Void) async {
    let start = Date()
    await withTaskGroup(of: Void.self) { group in
        for _ in 0..<jobs { group.addTask { await work() } }
    }
    let rounds = Date().timeIntervalSince(start) / 0.2
    print(label, rounds >= 2 ? "needed 2+ rounds" : "finished in about 1 round")
}

/// A synchronous legacy API that blocks its thread (e.g. a semaphore wait or sync I/O).
func legacyDecryptBlocking() { Thread.sleep(forTimeInterval: 0.2) }

@main
struct Demo {
    static func main() async {
        // Suspends: the thread is returned to the pool while waiting.
        await run("Task.sleep:") { try? await Task.sleep(nanoseconds: 200_000_000) }
        // Blocks: the thread is held, so only `cores` jobs make progress at once.
        await run("blocking call:") { legacyDecryptBlocking() }
    }
}
```

Output on an 8-core Mac:

```
Task.sleep: finished in about 1 round
blocking call: needed 2+ rounds
```

What happens internally:

* With `Task.sleep`, all 16 tasks suspend at once; their threads are free, and all 16 wake together after 200 ms.
* With the blocking call, each task holds its thread for 200 ms. Only 8 run at a time, so the work takes two rounds — and anything else that needs the pool (including resuming work for actors) waits too.
* `Task.yield()` voluntarily suspends a long-running task so others can use the thread.

<!-- diagram: diagrams/13-pool-starvation.mmd -->
```mermaid
flowchart TB
    J["16 jobs · 8 threads"] --> S["await Task.sleep<br/>threads freed while waiting"]
    J --> B["blocking call<br/>threads held"]
    S --> S2["all 16 wait together<br/>≈ 1 round"]
    B --> B2["8 run, 8 queue<br/>≈ 2 rounds"]
    B2 --> X["UI hops and actors<br/>wait too"]
```

The compiler catches some blocking calls. Calling `Thread.sleep(forTimeInterval:)` directly in an `async` function is rejected:

```
error: class method 'sleep' is unavailable from asynchronous contexts; Use Task.sleep(until:clock:) instead.
```

It can't see blocking hidden inside a synchronous function, a semaphore wait, synchronous file or network I/O, or a C library. Those need to run outside the pool — for example on a dedicated `DispatchQueue` bridged with a continuation (§4.10).

> **Real hardware caveat:** The pool's width is an implementation detail of the OS. Apple's WWDC 2021 session on Swift concurrency internals describes an environment variable, `LIBDISPATCH_COOPERATIVE_POOL_STRICT=1`, that limits the pool to one thread to expose code that relies on blocking for progress.

### 4.2 Tasks: Structured, Unstructured and Detached

A **task** is the unit of asynchronous work. Tasks form a tree:

| Kind | Created with | Parent? | Cancelled with parent? | Awaited by parent? |
| ---- | ------------ | ------- | ---------------------- | ------------------ |
| Child (structured) | `async let`, task group `addTask` | Yes | Yes | Yes, before the scope exits |
| Unstructured | `Task { }` | No | No | Only if someone awaits `.value` |
| Detached | `Task.detached { }` | No | No | Only if someone awaits `.value` |

<!-- diagram: diagrams/04-task-tree.mmd -->
```mermaid
flowchart TB
    P["parent task<br/>screen load"] --> AL["async let profile"]
    P --> G["task group"]
    G --> G1["child: lesson 1"]
    G --> G2["child: lesson 2"]
    P -.->|"not a child"| U["Task { } · unstructured<br/>inherits context only"]
    P -.->|"not a child"| D["Task.detached<br/>inherits nothing"]
```

`Task {}` and `Task.detached {}` differ in what they **inherit** from the code that creates them:

```swift
enum Trace {
    @TaskLocal static var requestID = "none"
}

@MainActor
func screenLoad() async {
    await Trace.$requestID.withValue("req-42") {
        // Task {}: inherits the actor (MainActor here), priority and task-local values.
        let child = Task {
            MainActor.assertIsolated()           // traps if not on the main actor
            return "Task: \(Trace.requestID), base priority \(Task.basePriority!)"
        }
        // Task.detached: inherits nothing — no actor, default priority, no task locals.
        let detached = Task.detached(priority: .background) {
            "detached: \(Trace.requestID), base priority \(Task.basePriority!)"
        }
        print(await child.value)
        print(await detached.value)

        // Priority escalation: a medium-priority task awaiting a background task raises it.
        let slow = Task.detached(priority: .background) {
            try? await Task.sleep(for: .milliseconds(50))
            return "escalated: base \(Task.basePriority!), now \(Task.currentPriority)"
        }
        print(await slow.value)
    }
}

@main
struct Demo {
    static func main() async {
        await screenLoad()
    }
}
```

Output:

```
Task: req-42, base priority TaskPriority.medium
detached: none, base priority TaskPriority.background
escalated: base TaskPriority.background, now TaskPriority.medium
```

What happens internally:

* `Task {}` inherits the current **actor** (here `@MainActor`, which `assertIsolated()` confirms), the **priority**, and **task-local values**. That's why `Task {}` inside a SwiftUI view model can update UI state.
* `Task.detached` inherits none of them: it runs on the global pool with the priority you pass, and `@TaskLocal` values fall back to their defaults.
* A **task-local** (`@TaskLocal`) is a value bound for the duration of a scope and visible to that task and every task it creates (except detached ones) — useful for request IDs, tracing spans and logging context. Bind it with `$value.withValue(_:)`.
* **Priority escalation:** when a medium-priority task awaits a background-priority task, the runtime raises the awaited task's current priority so the higher-priority waiter isn't stuck behind it. `basePriority` stays as created.

<!-- diagram: diagrams/05-task-inheritance.mmd -->
```mermaid
flowchart TB
    Ctx["creating context<br/>@MainActor · medium · requestID"] --> T["Task { }"]
    Ctx --> D["Task.detached { }"]
    T --> T2["same actor<br/>same priority<br/>same task locals"]
    D --> D2["no actor<br/>given or default priority<br/>no task locals"]
    T2 ~~~ X["neither is cancelled<br/>with its creator"]
    D2 ~~~ X
```

> **Note:** Prefer structured children. Use `Task {}` to bridge from synchronous code (a button action, a `viewDidAppear`) into async code, and store the handle if the work must be cancelled. Use `Task.detached` rarely — mostly when you explicitly need to escape the current actor and drop task-local context.

### 4.3 Cancellation

Cancellation in Swift is **cooperative**: `cancel()` sets a flag on the task and its structured children. Nothing is interrupted forcibly. Code reacts in one of three ways:

| Mechanism | Use when |
| --------- | -------- |
| Cancellation-aware APIs (`Task.sleep`, `URLSession`, `AsyncStream` iteration) | Most I/O — they stop and throw (or end) on cancellation |
| `Task.isCancelled` / `try Task.checkCancellation()` | CPU-bound loops and between steps of long work |
| `withTaskCancellationHandler` | Wrapping a legacy API that has its own cancel method |

```swift
import Foundation

/// A legacy, callback-based download that can be cancelled through a handle.
final class LegacyDownload: @unchecked Sendable {
    private let lock = NSLock()
    private var cancelled = false
    func start(_ done: @escaping @Sendable (Bool) -> Void) {
        DispatchQueue.global().asyncAfter(deadline: .now() + 0.3) { [self] in
            done(!lock.withLock { cancelled })            // true = finished, false = cancelled
        }
    }
    func cancel() { lock.withLock { cancelled = true } }
}

func download() async -> Bool {
    let legacy = LegacyDownload()
    // The handler runs immediately when the task is cancelled, even mid-await.
    return await withTaskCancellationHandler {
        await withCheckedContinuation { c in legacy.start { c.resume(returning: $0) } }
    } onCancel: {
        legacy.cancel()
    }
}

/// CPU-bound work must check for cancellation itself.
func checksum(_ chunks: Int) async throws -> Int {
    var sum = 0
    for i in 0..<chunks {
        try Task.checkCancellation()                       // throws CancellationError
        sum &+= i
        if i % 1_000 == 0 { await Task.yield() }           // let other tasks run
    }
    return sum
}

@main
struct Demo {
    static func main() async {
        let d = Task { await download() }
        try? await Task.sleep(for: .milliseconds(50))
        d.cancel()
        print("download finished:", await d.value)

        let c = Task { try await checksum(10_000_000) }
        c.cancel()
        do { _ = try await c.value } catch { print("checksum:", type(of: error)) }

        // Children inherit cancellation; an unstructured Task inside does not.
        @Sendable func cancelledLater() async -> Bool {
            try? await Task.sleep(for: .milliseconds(50))         // look after cancel() has happened
            return Task.isCancelled
        }
        let parent = Task {
            async let child = cancelledLater()
            let unstructured = Task { await cancelledLater() }
            return (await child, await unstructured.value)
        }
        parent.cancel()
        let (child, unstructured) = await parent.value
        print("child cancelled:", child, "· unstructured cancelled:", unstructured)
    }
}
```

Output:

```
download finished: false
checksum: CancellationError
child cancelled: true · unstructured cancelled: false
```

What happens internally:

* `withTaskCancellationHandler` runs `onCancel` **immediately** when the task is cancelled — even while the operation is suspended — on whatever thread called `cancel()`. That's why the handler must be `Sendable` and the legacy object thread-safe.
* `checksum` checks the flag every iteration; without `checkCancellation()` it would run to completion after being cancelled.
* `async let child` is a structured child, so it sees the parent's cancellation. The `Task {}` created inside the parent is unstructured and keeps running: cancellation does not flow into it.

<!-- diagram: diagrams/06-cancellation.mmd -->
```mermaid
flowchart TB
    C["task.cancel()"] --> F["isCancelled = true<br/>on task + children"]
    C -.->|"not propagated"| U["unstructured Task { }<br/>keeps running"]
    F --> R{"how does<br/>code react?"}
    R -->|"I/O"| S["Task.sleep, URLSession<br/>throw at once"]
    R -->|"legacy API"| H["cancel handler<br/>onCancel runs now"]
    R -->|"CPU loop"| L["checkCancellation()<br/>each iteration"]
```

> **Clarification:** Different APIs report cancellation differently. `Task.sleep` throws `CancellationError`; `URLSession` throws `URLError(.cancelled)`; non-throwing code may just return early. When deciding whether an error is "the user left", check `Task.isCancelled` rather than matching one error type.

### 4.4 `async let` and Task Groups

`async let` starts a fixed number of children, possibly with different result types. A **task group** starts a dynamic number of children with the same result type.

```swift
enum FetchError: Error { case serverDown(String) }

func fetch(_ name: String, ms: Int, fails: Bool = false) async throws -> String {
    do {
        try await Task.sleep(for: .milliseconds(ms))
    } catch {
        print("  \(name) cancelled")                       // sibling was cancelled
        throw error
    }
    if fails { throw FetchError.serverDown(name) }
    return name
}

@main
struct Demo {
    static func main() async {
        // 1. async let: a fixed number of children with different result types
        async let profile = fetch("profile", ms: 30)
        async let streak = fetch("streak", ms: 10)
        print("home:", (try? await [profile, streak]) ?? [])

        // 2. withThrowingTaskGroup: the first error cancels the remaining children
        do {
            let all = try await withThrowingTaskGroup(of: String.self) { group in
                group.addTask { try await fetch("timetable", ms: 10) }
                group.addTask { try await fetch("grades", ms: 20, fails: true) }
                group.addTask { try await fetch("videos", ms: 500) }
                var results: [String] = []
                for try await name in group { results.append(name) }   // rethrows the first error
                return results
            }
            print(all)
        } catch {
            print("group failed:", error)
        }

        // 3. withTaskGroup (non-throwing): collect partial results, errors become values
        let report = await withTaskGroup(of: (String, Bool).self) { group in
            for (name, fails) in [("quiz-1", false), ("quiz-2", true), ("quiz-3", false)] {
                group.addTask {
                    let result = try? await fetch(name, ms: 5, fails: fails)
                    return (name, result != nil)
                }
            }
            var ok: [String] = []
            for await (name, success) in group where success { ok.append(name) }
            return ok.sorted()
        }
        print("synced:", report)
    }
}
```

Output:

```
home: ["profile", "streak"]
  videos cancelled
group failed: serverDown("grades")
synced: ["quiz-1", "quiz-3"]
```

What happens internally:

* When a child of `withThrowingTaskGroup` throws and the error leaves the group's body, the group **cancels all remaining children and waits for them** before rethrowing. That's why `videos cancelled` prints before `group failed`.
* Iterating a group yields results in **completion order**, not the order tasks were added.
* `withTaskGroup` (non-throwing) suits "best effort" work: each child turns its own error into a value, so one failure can't stop the others.
* An `async let` that goes out of scope without being awaited is implicitly **cancelled and awaited** — you can't accidentally leak it.

<!-- diagram: diagrams/07-group-failure.mmd -->
```mermaid
sequenceDiagram
    participant P as Parent
    participant G as grades
    participant V as videos
    P->>G: addTask
    P->>V: addTask
    G-->>P: throws serverDown
    P->>V: cancel
    V-->>P: CancellationError
    Note over P: rethrows serverDown
```

> **Note:** `withDiscardingTaskGroup` and `withThrowingDiscardingTaskGroup` (Swift 5.9; iOS 17 / macOS 14 runtime) are for children whose results you don't need, such as a server accepting connections. They release each child as soon as it finishes instead of keeping its result until iterated.

### 4.5 Actors and Reentrancy

An actor guarantees that only one piece of code runs **inside** it at a time. It does **not** guarantee that a method runs from start to finish without interruption. At each `await` inside an actor method, the actor is free to run other queued calls. This is **actor reentrancy**, and it's the source of PayFlow's double charge:

```swift
func fraudCheck() async {
    try? await Task.sleep(for: .milliseconds(20))      // remote call: a suspension point
}

actor BuggyWallet {
    var balance = 500
    func pay(_ amount: Int) async -> Bool {
        guard balance >= amount else { return false }  // 1. check
        await fraudCheck()                             // 2. suspend — other calls run here!
        balance -= amount                              // 3. act on a stale check
        return true
    }
}

actor SafeWallet {
    var balance = 500
    func pay(_ amount: Int) async -> Bool {
        guard balance >= amount else { return false }
        balance -= amount                              // reserve before suspending
        await fraudCheck()
        // (on fraud failure: balance += amount to release the reservation)
        return true
    }
}

@main
struct Demo {
    static func main() async {
        let buggy = BuggyWallet()
        async let a = buggy.pay(400)
        async let b = buggy.pay(400)
        print("buggy:", await a, await b, "balance", await buggy.balance)

        let safe = SafeWallet()
        async let c = safe.pay(400)
        async let d = safe.pay(400)
        let results = [await c, await d]
        print("safe:", results.sorted { !$0 && $1 }, "balance", await safe.balance)
    }
}
```

Output:

```
buggy: true true balance -300
safe: [false, true] balance 100
```

What happens internally:

* Call A checks `500 >= 400`, then suspends at `fraudCheck()`. The actor is now idle, so call B enters, also sees `500`, and suspends. Both resume and subtract: `-300`.
* `SafeWallet` changes state **before** suspending (a reservation), so the second call sees `100` and fails. On a failed fraud check it would release the reservation.
* Swift chose reentrant actors to avoid deadlocks: a non-reentrant actor waiting on a call that needs the same actor would never finish.

<!-- diagram: diagrams/08-reentrancy.mmd -->
```mermaid
sequenceDiagram
    participant A as pay 400 · A
    participant W as Wallet actor
    participant B as pay 400 · B
    A->>W: balance 500 ≥ 400 ✓
    A->>W: await fraudCheck
    B->>W: balance 500 ≥ 400 ✓
    B->>W: await fraudCheck
    A->>W: balance = 100
    B->>W: balance = -300
```

Rules for actor code:

* Treat every `await` inside an actor as "the world may have changed": re-check invariants after it.
* Do the check and the state change in one synchronous stretch, with no `await` between them.
* To deduplicate concurrent requests for the same key, store an in-flight `Task` in the actor and let later callers await it.

### 4.6 `@MainActor` and Global Actors

A **global actor** is a single, app-wide actor that you can attach to types, functions and properties with an attribute. `@MainActor` is the built-in one whose executor is the main thread. You can declare your own:

```swift
/// A global actor: one shared serial executor for everything annotated with it.
@globalActor
actor DatabaseActor {
    static let shared = DatabaseActor()
}

@DatabaseActor
final class LessonStore {                     // all state confined to DatabaseActor
    private var rows: [Int: String] = [:]
    func save(_ id: Int, _ title: String) { rows[id] = title }
    func count() -> Int { rows.count }
    nonisolated let name = "lessons.sqlite"   // immutable: readable from anywhere
}

@MainActor
final class DownloadsViewModel {
    private(set) var label = "idle"
    let store: LessonStore
    init(store: LessonStore) { self.store = store }

    func saveAll() async {
        label = "saving"                       // main actor
        for id in 1...3 {
            await store.save(id, "Lesson \(id)")   // hop to DatabaseActor and back
        }
        label = "saved \(await store.count()) to \(store.name)"
    }
}

func backgroundRefresh(model: DownloadsViewModel) async {
    // From non-isolated code, touching main-actor state needs a hop.
    let label = await MainActor.run { model.label }
    print("background saw:", label)
}

@main
struct Demo {
    static func main() async {
        let store = LessonStore()              // the implicit init is nonisolated
        let model = DownloadsViewModel(store: store)
        await model.saveAll()
        await backgroundRefresh(model: model)
    }
}
```

Output:

```
background saw: saved 3 to lessons.sqlite
```

What happens internally:

* Every member of `LessonStore` is isolated to `DatabaseActor`, so all database access is serialised on one executor, even across several classes annotated with it.
* `await store.save(...)` from the main actor is an **actor hop**: the call is queued on `DatabaseActor`, and when it finishes the task hops back to the main actor.
* `nonisolated let` marks immutable state that any context can read without `await`.
* `MainActor.run { }` executes a closure on the main actor from non-isolated code. Inside isolated code, prefer marking the function `@MainActor` instead.

<!-- diagram: diagrams/09-isolation-domains.mmd -->
```mermaid
flowchart TB
    M["@MainActor<br/>view models, UI"] -->|"await · Sendable"| DB["@DatabaseActor<br/>LessonStore"]
    M -->|"await · Sendable"| W["actor instance<br/>Wallet"]
    N["nonisolated code<br/>cooperative pool"] -->|"await MainActor.run"| M
    W -->|"await"| N
```

> **Note:** Swift 6.2 added opt-in settings sometimes called "approachable concurrency", including making a whole module `@MainActor` by default and running non-isolated `async` functions on the caller's actor (`nonisolated(nonsending)`, with `@concurrent` to opt out). Which thread a non-isolated async function runs on therefore depends on toolchain version and build settings — check them before reasoning about it.

### 4.7 `Sendable` and Swift 6 Data-Race Safety

`Sendable` marks types that can safely cross **isolation domains** (actors, tasks, the main actor). In the Swift 6 language mode the compiler enforces it. This file is accepted in Swift 5 mode without a single warning:

```swift
final class Cart {                                  // mutable class: not Sendable
    var items: [String] = []
}

var retryCount = 0                                  // global mutable state

actor CheckoutActor {
    func submit(_ cart: Cart) { print(cart.items) }
}

func checkout(cart: Cart, actor: CheckoutActor) async {
    await actor.submit(cart)                        // sends a non-Sendable value into an actor
    cart.items.append("upsell")                     // …and keeps using it here
}

func retry() {
    var attempts = 0
    Task {
        attempts += 1                               // captured var mutated concurrently
    }
    print(attempts)
}
```

The first diagnostic in Swift 6 mode (from the type checker) is about the global variable:

```
error: var 'retryCount' is not concurrency-safe because it is nonisolated global shared mutable state
note: convert 'retryCount' to a 'let' constant to make 'Sendable' shared state immutable
note: add '@MainActor' to make var 'retryCount' part of global actor 'MainActor'
note: disable concurrency-safety checks if accesses are protected by an external synchronization mechanism
```

After making `retryCount` `@MainActor`, **region-based isolation analysis** — which tracks which values might be reachable from more than one domain — reports the other two:

```
error: sending 'cart' risks causing data races
note: sending 'cart' to actor-isolated instance method 'submit' risks causing data races
      between actor-isolated code and code in the current isolation context

error: sending value of non-Sendable type '() async -> ()' risks causing data races
note: access can happen concurrently
```

A fixed version uses a value type and returns results instead of sharing a variable:

```swift
struct Cart: Sendable {                              // value type: each side gets its own copy
    var items: [String] = []
}

actor CheckoutActor {
    func submit(_ cart: Cart) -> Int { cart.items.count }
}

func checkout(cart: Cart, actor: CheckoutActor) async -> Cart {
    var cart = cart
    let submitted = await actor.submit(cart)         // a copy crosses into the actor
    cart.items.append("upsell")                      // our copy changes; the actor's doesn't
    print(submitted, cart.items.count)
    return cart
}

func retry() async -> Int {
    let attempts = Task { 1 }                        // return values instead of sharing a var
    return await attempts.value
}

@main
struct Demo {
    static func main() async {
        _ = await checkout(cart: Cart(items: ["Algebra"]), actor: CheckoutActor())
        print(await retry())
    }
}
```

Output:

```
1 2
1
```

<!-- diagram: diagrams/10-sendable-decision.mmd -->
```mermaid
flowchart TB
    Q["type must cross<br/>actors or tasks"] --> V{"can it be<br/>a value type?"}
    V -->|"yes"| S["struct / enum<br/>Sendable fields → Sendable"]
    V -->|"no"| M{"mutable state?"}
    M -->|"no"| F["final class<br/>let Sendable fields"]
    M -->|"yes"| A{"async access OK?"}
    A -->|"yes"| AC["actor"]
    A -->|"no"| L["lock inside +<br/>@unchecked Sendable"]
```

What the compiler accepts as `Sendable`:

* Structs and enums whose stored properties are all `Sendable` (implicitly, for non-public types).
* Actors, always.
* `final` classes with only immutable (`let`) `Sendable` properties.
* `@Sendable` closures that capture only `Sendable` values.
* Anything marked `@unchecked Sendable` — a promise you must keep with a lock or other synchronisation.

Swift 6 also allows sending a non-`Sendable` value **once**, if the compiler can prove the sender never touches it again (the `sending` keyword and region-based isolation). The `cart` error appears only because `checkout` keeps using `cart` after sending it.

> **Note:** Version guide — `Sendable` checking: Swift 5.5+, as warnings with `-strict-concurrency=complete` (Xcode: *Strict Concurrency Checking = Complete*). Complete, sound checking: Swift 5.10. Errors and region-based isolation with `sending`: Swift 6 language mode. Use `@preconcurrency import` for modules that predate concurrency annotations.

> **Clarification:** `swiftc -typecheck` does not run region-based isolation analysis, which happens in a later compiler pass. Verify concurrency code with a full compile (`swiftc -c` or a build) — a file can type-check cleanly and still fail to build.

### 4.8 `AsyncSequence` and `AsyncStream`

An **`AsyncSequence`** is a sequence whose elements arrive over time, consumed with `for await`. **`AsyncStream`** (and `AsyncThrowingStream`) is the standard way to create one from push-based sources: delegates, callbacks, notifications, sockets.

```swift
/// A delegate-based legacy API, like CLLocationManager or a WebSocket client.
protocol PriceFeedDelegate: AnyObject {
    func feed(didUpdate paise: Int)
    func feedDidClose()
}
final class LegacyPriceFeed: @unchecked Sendable {   // vendor documents it as thread-safe
    weak var delegate: PriceFeedDelegate?
    func start(ticks: [Int]) {
        for t in ticks { delegate?.feed(didUpdate: t) }
        delegate?.feedDidClose()
    }
    func stop() { print("feed stopped") }
}

/// Adapter: turns delegate callbacks into an AsyncStream.
final class PriceFeedAdapter: PriceFeedDelegate {
    private let continuation: AsyncStream<Int>.Continuation
    let prices: AsyncStream<Int>

    init(policy: AsyncStream<Int>.Continuation.BufferingPolicy) {
        (prices, continuation) = AsyncStream.makeStream(of: Int.self, bufferingPolicy: policy)
    }
    func feed(didUpdate paise: Int) {
        let result = continuation.yield(paise)            // reports enqueued / dropped
        if case .dropped(let old) = result { print("  dropped", old) }
    }
    func feedDidClose() { continuation.finish() }
    func onTermination(_ handler: @escaping @Sendable () -> Void) {
        continuation.onTermination = { _ in handler() }
    }
}

@main
struct Demo {
    static func main() async {
        for policy in [AsyncStream<Int>.Continuation.BufferingPolicy.unbounded, .bufferingNewest(2)] {
            let feed = LegacyPriceFeed()
            let adapter = PriceFeedAdapter(policy: policy)
            feed.delegate = adapter
            feed.start(ticks: [8_310, 8_312, 8_309, 8_315])   // all ticks arrive before anyone reads
            var seen: [Int] = []
            for await price in adapter.prices { seen.append(price) }
            print(seen)
        }

        // onTermination: stop the producer when the consumer goes away
        let feed = LegacyPriceFeed()
        let adapter = PriceFeedAdapter(policy: .unbounded)
        adapter.onTermination { feed.stop() }
        let prices = adapter.prices                        // AsyncStream is Sendable
        let reader = Task { for await _ in prices {} }
        reader.cancel()                                    // cancelling the reader terminates the stream
        await reader.value
    }
}
```

Output:

```
[8310, 8312, 8309, 8315]
  dropped 8310
  dropped 8312
[8309, 8315]
feed stopped
```

What happens internally:

* `AsyncStream.makeStream(of:bufferingPolicy:)` (Swift 5.9) returns the stream and its **continuation** separately, which fits delegate objects nicely. `yield` reports whether a value was enqueued or dropped.
* The **buffering policy** decides what happens when values arrive faster than they're read: `.unbounded` keeps everything (memory can grow without limit), `.bufferingNewest(n)` keeps the latest `n` (ideal for prices, locations, progress), `.bufferingOldest(n)` keeps the first `n` and drops new ones.
* `onTermination` runs when the stream finishes, when the consuming task is cancelled, or when the last reference to the stream is released. Use it to stop the underlying producer.

> **Clarification:** `break`ing out of `for await` does **not** by itself terminate a stream that something else still references. Tested on the Swift 6.4 toolchain: a stream created inline in the `for` loop terminated right after the `break`, while a stream also held in a local variable stayed alive until that variable was released. Tie a producer's lifetime to the consuming task's cancellation, not to `break`.
* `AsyncStream` is designed for **one consumer**: if several tasks iterate the same stream, each value goes to only one of them. For several consumers, give each its own stream or use a broadcasting abstraction.

<!-- diagram: diagrams/11-stream-buffering.mmd -->
```mermaid
flowchart TB
    P["producer yields<br/>8310 · 8312 · 8309 · 8315"] --> U["unbounded<br/>keeps all four"]
    P --> N["bufferingNewest 2<br/>keeps 8309 · 8315"]
    P --> O["bufferingOldest 2<br/>keeps 8310 · 8312"]
    U --> UR["memory grows<br/>if the reader stalls"]
    N --> NR["latest state<br/>prices, location"]
```

> **Note:** Many system APIs already provide async sequences: `NotificationCenter.notifications(named:)`, `URLSession.bytes(for:)`, `FileHandle.bytes`, and Combine publishers' `.values` (§4.10). The open-source `swift-async-algorithms` package adds operators such as `debounce`, `throttle`, `merge` and `zip`.

### 4.9 Continuations: Wrapping Legacy APIs

A **continuation** suspends an async function until callback-based code resumes it. It's the bridge from completion handlers to `async`.

```swift
import Foundation

enum BankError: Error { case declined }

/// Legacy SDK: calls back on its own queue, exactly once.
final class LegacyBankSDK: @unchecked Sendable {
    func authorize(paise: Int, completion: @escaping @Sendable (String?, Error?) -> Void) {
        DispatchQueue.global().asyncAfter(deadline: .now() + 0.05) {
            paise <= 100_000 ? completion("auth_\(paise)", nil) : completion(nil, BankError.declined)
        }
    }
}

extension LegacyBankSDK {
    func authorize(paise: Int) async throws -> String {
        try await withCheckedThrowingContinuation { continuation in
            authorize(paise: paise) { code, error in
                // Every path resumes exactly once.
                if let code {
                    continuation.resume(returning: code)
                } else {
                    continuation.resume(throwing: error ?? BankError.declined)
                }
            }
        }
    }
}

/// Non-throwing variant for APIs that can't fail.
func currentRate() async -> Double {
    await withCheckedContinuation { continuation in
        DispatchQueue.main.async { continuation.resume(returning: 83.1) }
    }
}

@main
struct Demo {
    static func main() async {
        let sdk = LegacyBankSDK()
        print(try! await sdk.authorize(paise: 49_900))
        do { _ = try await sdk.authorize(paise: 900_000) } catch { print(error) }
        print(await currentRate())
    }
}
```

Output:

```
auth_49900
declined
83.1
```

What happens internally:

* `withCheckedThrowingContinuation` suspends the task and passes a continuation to the closure. The closure starts the legacy call and returns; the task stays suspended without blocking any thread.
* The callback calls `resume(returning:)` or `resume(throwing:)`, and the task is scheduled to continue.
* A continuation must be resumed **exactly once**. The checked variant traps if resumed twice and logs a warning if it is destroyed without being resumed (the awaiting task would otherwise hang forever). `withUnsafeContinuation` skips those checks; use it only after measuring a need.

<!-- diagram: diagrams/12-continuation-bridge.mmd -->
```mermaid
flowchart TB
    A["await sdk.authorize()"] --> W["withCheckedThrowingContinuation"]
    W --> L["legacy authorize(completion:)"]
    L --> R{"callback"}
    R -->|"code"| RS["resume(returning:)"]
    R -->|"error"| RT["resume(throwing:)"]
    RS --> Back["caller resumes"]
    RT --> Back
    R -.->|"never / twice"| Bug["leak warning / crash"]
```

> **Note:** Objective-C methods whose last parameter is a completion block are imported as `async` automatically (see the [Swift chapter](../swift/README.md#49-interop-with-objective-c-and-c)). Continuations are for Swift callback APIs, delegates that report one result, and C libraries.

### 4.10 Working with GCD and Combine

Async code still meets GCD queues and Combine publishers. The bridges are small:

```swift
import Combine
import Foundation

/// GCD: wrap work submitted to a serial queue as an async call.
let imageQueue = DispatchQueue(label: "eduverse.thumbnails")

func renderThumbnail(_ id: Int) async -> String {
    await withCheckedContinuation { continuation in
        imageQueue.async { continuation.resume(returning: "thumb-\(id).jpg") }
    }
}

@main
struct Demo {
    static func main() async {
        print(await renderThumbnail(42))

        // Combine → async: any Publisher is an AsyncSequence through `.values` (iOS 15+).
        let source = [90, 92, 95].publisher                   // a finite Combine publisher
            .map { "score \($0)" }
        for await value in source.values { print(value) }

        // Async → Combine: wrap an async call in a Future when Combine code needs it.
        let future = Future<String, Never> { promise in
            Task { promise(.success(await renderThumbnail(7))) }
        }
        for await value in future.values { print("future:", value) }
    }
}
```

Output:

```
thumb-42.jpg
score 90
score 92
score 95
future: thumb-7.jpg
```

| From | To | Bridge |
| ---- | -- | ------ |
| GCD queue | async | `withCheckedContinuation` + `queue.async` |
| Blocking/legacy library | async | Dedicated `DispatchQueue` + continuation, so the pool stays free |
| Combine publisher | async | `publisher.values` (iOS 15+) |
| async | Combine | `Future` with a `Task` inside, or a `PassthroughSubject` fed from a task |
| async | GCD-based caller | `Task { … }` then call back on the queue the caller expects |

Avoid mixing models inside one component. In particular, never block a thread waiting for async work (`DispatchSemaphore.wait()` on a `Task`): it can deadlock the pool and hides the dependency from priority escalation, causing **priority inversion**.

### 4.11 SwiftUI and the `.task` Modifier

SwiftUI ties tasks to view lifetime. `.task { }` starts when the view appears and is cancelled when it disappears; `.task(id:)` also cancels and restarts when the id changes; `.refreshable { }` keeps the pull-to-refresh spinner until its async closure returns. Tasks started from a `View` body inherit the main actor. The full example is in §14.

### 4.12 Testing Async Code

Swift Testing (`@Test`) and XCTest both support `async` test functions, so tests can `await` results directly. The status poller from §16 has tests like these:

```swift
import Testing
@testable import PayFlowStatus

actor ScriptedAPI: StatusAPI {
    private var script: [PaymentStatus]
    private(set) var calls = 0
    init(_ script: [PaymentStatus]) { self.script = script }
    func status(of paymentID: String) async throws -> PaymentStatus {
        calls += 1
        return script.isEmpty ? .pending : script.removeFirst()
    }
}

@Suite struct StatusPollerTests {
    @Test func returnsFirstFinalStatus() async throws {
        let api = ScriptedAPI([.pending, .pending, .failed(reason: "declined")])
        let poller = StatusPoller(api: api, interval: .milliseconds(1), timeout: .seconds(5))
        let status = try await poller.finalStatus(of: "p1")
        #expect(status == .failed(reason: "declined"))
        #expect(await api.calls == 3)
    }

    @Test func timesOutWhenAlwaysPending() async {
        let poller = StatusPoller(api: ScriptedAPI([]), interval: .milliseconds(1),
                                  timeout: .milliseconds(20))
        await #expect(throws: PollError.timedOut) {
            try await poller.finalStatus(of: "p2")
        }
    }

    @Test func cancellationStopsPolling() async throws {
        let api = ScriptedAPI([])
        let poller = StatusPoller(api: api, interval: .milliseconds(5), timeout: .seconds(5))
        let task = Task { try await poller.finalStatus(of: "p3") }
        try await Task.sleep(for: .milliseconds(30))
        task.cancel()
        await #expect(throws: CancellationError.self) { try await task.value }
    }
}
```

Result of `swift test`:

```
✔ Test returnsFirstFinalStatus() passed after 0.004 seconds.
✔ Test timesOutWhenAlwaysPending() passed after 0.020 seconds.
✔ Test cancellationStopsPolling() passed after 0.031 seconds.
✔ Suite StatusPollerTests passed after 0.031 seconds.
```

Practices that keep async tests fast and reliable:

* **Inject dependencies** (here a scripted `StatusAPI` actor) instead of calling real services.
* **Inject time**: pass short intervals, or abstract the clock (`any Clock<Duration>`) so tests can control it instead of sleeping.
* Test **cancellation and timeouts** explicitly; they are the paths that leak in production.
* `#expect(throws:)` accepts an `async` closure; in XCTest, `await fulfillment(of:timeout:)` waits for expectations.
* Run tests with **Thread Sanitizer** (`-sanitize=thread`, or the scheme's Diagnostics tab) to catch races in code the compiler can't check, such as `@unchecked Sendable` types.

### 4.13 Profiling with Instruments

| Tool | What it shows |
| ---- | ------------- |
| Instruments **Swift Concurrency** template (Swift Tasks and Swift Actors instruments, Xcode 14+) | Every task's lifetime and state (running, suspended, waiting), task creation counts, actor queues and contention |
| **Hangs** / Time Profiler | Main-thread blocks and the code causing them |
| **Thread Sanitizer** | Runtime data races in unchecked code |
| Xcode **Memory Graph Debugger** | Tasks and closures keeping objects alive |
| `os_signpost` / `OSSignposter` intervals | Your own timing spans, visible in Instruments |

Signals to look for: thousands of short-lived tasks (too fine-grained), tasks that are "alive" long after a screen closed (unstructured leaks), long actor queues (contention on one actor), and the main actor busy with non-UI work.

---

## 5. Task and Executor Representation

Under the hood, Swift Concurrency is built from a few runtime objects:

| Object | What it holds |
| ------ | ------------- |
| **Task** | A heap object: status flags (cancelled, priority, escalation), a link to its parent, child records, task-local values, and the current job |
| **Async frame** | The local variables of a suspended `async` function. Allocated from a per-task allocator that behaves like a stack, so frames are cheap to create and free |
| **Job** | A schedulable piece of a task — the code between two suspension points |
| **Executor** | Decides where jobs run. The **global concurrent executor** is the cooperative pool; each actor has a **serial executor**; `@MainActor`'s executor is the main dispatch queue |
| **Continuation** | A handle that resumes a suspended task from outside |
| **Task-local storage** | A per-task linked stack of bound `@TaskLocal` values, copied by reference into child tasks |

What this means in practice:

* An `await` that doesn't need to suspend (the actor is free, the value is ready) can continue without a thread switch.
* Switching between two actors is a **hop**: the job is enqueued on the target executor. Many small hops between the main actor and a background actor add latency; batch work per hop.
* Runtime caveats when comparing platforms: on the **JVM**, Kotlin coroutines compile suspend functions into state machines with heap continuation objects, and dispatchers are thread pools you choose. In the **Dart VM**, each isolate has a single thread with an event loop; futures are callbacks on that loop. In **Swift**, the runtime owns the pool and actors provide serial executors, and the compiler checks isolation.

---

## 6. Step-by-Step Execution

Follow PayFlow's status poller (§16) as it waits for a payment that is pending twice and then succeeds, with a 20 ms poll interval and a 1 s deadline.

<!-- diagram: diagrams/14-status-poller.mmd -->
```mermaid
flowchart TB
    F["finalStatus(of:)"] --> G["throwing task group"]
    G --> P["child 1: poll<br/>pending → sleep → poll"]
    G --> T["child 2: sleep timeout<br/>then throw timedOut"]
    P --> W{"first to finish"}
    T --> W
    W --> C["cancelAll()<br/>loser stops"]
    F -.->|"caller cancelled"| C
```

**Step 1:** `finalStatus(of: "pay_1")` enters `withThrowingTaskGroup` and adds two children: the polling loop and the deadline. Both inherit the caller's priority and task-locals.

**Step 2:** Child 1 awaits `api.status`. The `FakeGateway` actor is free, so the call runs immediately and returns `.pending` (call 1). Child 1 then suspends in `Task.sleep(for: 20 ms)`; its thread returns to the pool.

**Step 3:** Child 2 is suspended in `Task.sleep(for: 1 s)` the whole time, costing no thread.

**Step 4:** After 20 ms, child 1 resumes on any pool thread, polls again (call 2, `.pending`), and sleeps again.

**Step 5:** Call 3 returns `.succeeded(transactionID: "txn_pay_1")`. Child 1 returns it.

**Step 6:** The group's `next()` delivers the first result. The `defer` runs `cancelAll()`, which flags child 2; its `Task.sleep` throws `CancellationError` immediately.

**Step 7:** The group waits for child 2 to finish (structured concurrency never leaves a child running), then returns the status. Output: `succeeded(transactionID: "txn_pay_1") after 3 polls`.

**Step 8 (alternative):** If the user leaves the screen, SwiftUI cancels the `.task` running `finalStatus`. Cancellation flows into the group and both children; `Task.sleep` throws, the group rethrows `CancellationError`, and polling stops — the bug from §1 can't happen.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Create a task / child | O(1) | One allocation + scheduling; small but not free — don't spawn per element of a 100,000-item array |
| `await` with no suspension | O(1) | Continues on the same thread |
| Suspend and resume | O(1) | Save/restore frame, enqueue a job |
| Actor hop | O(1) + queueing | Waits behind every job already queued on that actor |
| Task group with n children | O(n) work | Each child is a task; results buffered until iterated |
| `cancel()` on a tree | O(children) | Flags propagate to every structured descendant |
| `AsyncStream.yield` | O(1) | Append to buffer or resume the waiting consumer |
| Continuation resume | O(1) | Enqueue the suspended task |

**Best case:** work is coarse-grained (each task does meaningful I/O or computation), suspension points are where real waiting happens, and parallel children speed things up up to the core count.

**Worst case:** contention on one actor turns parallel work into serial work — n callers awaiting one actor take O(n) time in sequence, just like a lock. Blocking calls in the pool turn "wait concurrently" into "wait in batches of core-count". [Amdahl's law](../../01-computer-science-foundations/07-concurrency-basics/README.md#amdahls-law-the-limit-of-parallelism) still limits total speedup.

---

## 8. Space Complexity

| Item | Memory | Notes |
| ---- | -----: | ----- |
| Suspended task | Task object + async frames | Far smaller than a thread's stack (typically hundreds of KB to MB per thread) |
| Task group | O(n) children + buffered results | Discarding groups free children as they finish |
| `AsyncStream` `.unbounded` | O(values not yet read) | Grows without limit if the consumer stalls |
| `.bufferingNewest(k)` | O(k) | Bounded; drops old values |
| Actor | One object + its queue of pending jobs | Queue grows with contention |
| Captured values | Retained by the task until it ends | A long-running task capturing `self` keeps `self` alive |

Key consequences for mobile:

* Thousands of suspended tasks are affordable; thousands of blocked threads are not. This is why async I/O scales on phones.
* Every unstructured task that never ends is a memory leak plus the objects it captured. A `for await` over notifications inside `Task {}` in a view controller keeps the controller alive forever unless the task is cancelled.
* Choose a bounded buffering policy for any high-frequency stream (sensor data, prices, progress).

---

## 9. Advantages and Risks

### Advantages

* **Readable control flow:** async code reads like synchronous code, with `throws` for errors.
* **Structured lifetimes:** children can't outlive their scope; cancellation and errors propagate automatically.
* **Compile-time safety:** actors, `Sendable` and Swift 6 mode turn data races into build errors.
* **Efficient scheduling:** a fixed-size pool and cheap suspension avoid thread explosion.
* **Platform integration:** SwiftUI `.task`, `URLSession`, `NotificationCenter` and Objective-C imports all speak async.

### Risks and Common Pitfalls

| Pitfall | Symptom | Fix |
| ------- | ------- | --- |
| Actor reentrancy | Checks pass twice; double charges; stale state | No `await` between check and update; reserve first; re-check after `await` |
| Blocking the cooperative pool | App-wide stalls, slow actors | Use suspending APIs; move blocking work to a dedicated queue |
| Unstructured tasks leaking | Work continues after screens close; objects never freed | Prefer `.task` and structured children; store and cancel `Task` handles |
| Priority inversion | High-priority work waits on low-priority work invisibly | Never block on async work with semaphores; await instead so escalation works |
| Continuation misuse | Hangs (never resumed) or crashes (resumed twice) | Resume on every path; use the checked variant |
| `@unchecked Sendable` lies | Races the compiler can't see | Use real synchronisation; run Thread Sanitizer |
| Main actor overload | Janky scrolling | Keep heavy work in non-isolated or background-actor code |
| Ignoring cancellation | Wasted battery, data and server load | Check `Task.isCancelled` in loops; wire `onTermination` and cancel handlers |
| Relying on `break` to stop a stream | Producer keeps running while the stream is still referenced | Cancel the consuming task, or `finish()` the continuation explicitly |

---

## Part II — Platform Examples

---

## 10. Swift Concurrency vs Kotlin Coroutines

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

suspend fun fetch(name: String, ms: Long, fails: Boolean = false): String {
    delay(ms)                                             // Swift: try await Task.sleep(for:)
    if (fails) throw IllegalStateException("$name down")
    return name
}

class Wallet {                                            // Swift: actor Wallet
    private val mutex = Mutex()
    var balance = 500
        private set
    suspend fun pay(amount: Int): Boolean = mutex.withLock {   // held across the delay: no reentrancy
        if (balance < amount) return@withLock false
        delay(20)                                         // fraud check
        balance -= amount
        true
    }
}

fun main() = runBlocking {
    // async/await inside coroutineScope ≈ async let / task group
    val home = coroutineScope {
        val profile = async { fetch("profile", 30) }
        val streak = async { fetch("streak", 10) }
        listOf(profile.await(), streak.await())
    }
    println("home: $home")

    // A failing child cancels its siblings (structured concurrency)
    try {
        coroutineScope {
            launch { try { fetch("videos", 500) } catch (e: CancellationException) { println("  videos cancelled"); throw e } }
            launch { fetch("grades", 20, fails = true) }
        }
    } catch (e: IllegalStateException) { println("scope failed: ${e.message}") }

    // Timeout ≈ racing a deadline child in a task group
    println(withTimeoutOrNull(50) { fetch("slow", 1_000) } ?: "timed out")

    // Mutex across suspension: both payments are serialised
    val wallet = Wallet()
    val results = listOf(async { wallet.pay(400) }, async { wallet.pay(400) }).awaitAll()
    println("wallet: ${results.sorted()} balance ${wallet.balance}")

    // Flow ≈ AsyncSequence: a cold stream of values consumed with collect / toList
    val prices = flowOf(8310, 8312, 8309, 8315).map { it / 100.0 }
    println(prices.toList())
}
```

Output:

```
home: [profile, streak]
  videos cancelled
scope failed: grades down
timed out
wallet: [false, true] balance 100
[83.1, 83.12, 83.09, 83.15]
```

| Concept | Swift | Kotlin |
| ------- | ----- | ------ |
| Suspending function | `async` | `suspend` |
| Start top-level work | `Task { }` | `scope.launch { }` |
| Structured scope | task group, `async let` | `coroutineScope`, `async` |
| Unstructured escape hatch | `Task.detached` | `GlobalScope.launch` (discouraged) |
| Where code runs | Actors / executors, chosen by isolation | `Dispatchers.Main`, `IO`, `Default`, chosen explicitly |
| Shared mutable state | `actor` (reentrant) | `Mutex` (not reentrant, held across suspension), single-thread dispatcher |
| Cancellation | Cooperative flag; `CancellationError` | Cooperative; `CancellationException` (must be rethrown) |
| Timeout | Race a deadline child | `withTimeout` / `withTimeoutOrNull` |
| Streams | `AsyncSequence`, `AsyncStream` | `Flow`, `callbackFlow`, `Channel` |
| Context propagation | `@TaskLocal` | `CoroutineContext` elements |
| Race checking | Compile-time (`Sendable`, Swift 6) | None at compile time |

What happens internally:

* Both languages compile suspending functions into resumable state, and both cancel cooperatively. The big difference is **where code runs**: Kotlin picks a dispatcher explicitly; Swift derives it from isolation (actor, main actor, or the global pool).
* Kotlin's `Mutex.withLock` holds the lock across `delay`, so the two payments are serialised and the balance ends at 100 — the opposite default to Swift's reentrant actors, with the opposite risk (deadlock instead of interleaving).
* See [Kotlin Multiplatform](../../04-mobile-platform/kotlin-multiplatform/README.md) for how Kotlin `suspend` functions are exposed to Swift.

---

## 11. Swift Concurrency vs Dart Futures and Isolates

```dart
import 'dart:async';
import 'dart:isolate';

Future<String> fetch(String name, int ms, {bool fails = false}) async {
  await Future<void>.delayed(Duration(milliseconds: ms));
  if (fails) throw StateError('$name down');
  return name;
}

int checksum(int n) {                         // CPU-heavy work
  var sum = 0;
  for (var i = 0; i < n; i++) {
    sum = (sum + i) & 0x7fffffff;
  }
  return sum;
}

Future<void> main() async {
  // Future.wait ≈ async let / task group — but there is no structured cancellation:
  try {
    await Future.wait([fetch('grades', 20, fails: true), fetch('videos', 100)]);
  } catch (e) {
    print('wait failed: $e');                 // 'videos' keeps running in the background
  }

  // Timeout ≈ racing a deadline; the underlying future is not cancelled either.
  final slow = await fetch('slow', 500).timeout(const Duration(milliseconds: 50),
      onTimeout: () => 'timed out');
  print(slow);

  // Isolate.run ≈ moving CPU work off the main actor — a separate heap, results copied back.
  print(await Isolate.run(() => checksum(10000000)));

  // Stream + subscription ≈ AsyncStream; cancel() ≈ onTermination.
  final controller = StreamController<int>(onCancel: () => print('feed stopped'));
  final sub = controller.stream.listen(print);
  controller.add(8310);
  await Future<void>.delayed(Duration.zero);
  await sub.cancel();
}
```

Output:

```
wait failed: Bad state: grades down
timed out
133223616
8310
feed stopped
```

| Concept | Swift | Dart |
| ------- | ----- | ---- |
| Async value | `async` function / `Task` | `Future` |
| Threads | Shared-memory pool, actors | One thread per **isolate**, no shared memory |
| Parallel CPU work | Child tasks on the pool | `Isolate.run` / `compute` — data copied between heaps |
| Parallel waits | Task group | `Future.wait` |
| Cancellation | Built in, propagates | Futures can't be cancelled; cancel stream subscriptions |
| Timeout | Deadline child + cancel | `.timeout()` — the original work keeps running |
| Streams | `AsyncSequence` | `Stream`, `StreamController` |
| Races | Prevented by compiler checks | Impossible inside an isolate by design |

What happens internally:

* A Dart isolate runs one event loop on one thread, so two async functions interleave at `await` but never run simultaneously — no data races, but the same reentrancy-style logic bugs as actors.
* `Future.wait` failed as soon as `grades` threw, but `videos` kept running; Dart has no structured cancellation, so cancellation must be designed in (subscriptions, flags).

---

## 12. Android

An Android `ViewModel` bridging a callback API into a stream — the Kotlin counterpart of the `AsyncStream` adapter in §4.8:

```kotlin
import android.net.ConnectivityManager
import android.net.Network
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.conflate
import kotlinx.coroutines.flow.stateIn

/** callbackFlow ≈ AsyncStream: bridges a callback API into a stream. */
fun ConnectivityManager.onlineStatus(): Flow<Boolean> = callbackFlow {
    val callback = object : ConnectivityManager.NetworkCallback() {
        override fun onAvailable(network: Network) { trySend(true) }    // ≈ continuation.yield
        override fun onLost(network: Network) { trySend(false) }
    }
    registerDefaultNetworkCallback(callback)
    awaitClose { unregisterNetworkCallback(callback) }                 // ≈ onTermination
}.conflate()                                                           // ≈ .bufferingNewest(1)

class DownloadsViewModel(connectivity: ConnectivityManager) : ViewModel() {
    /** Collected only while the UI observes it; cancelled with viewModelScope. */
    val online: StateFlow<Boolean> = connectivity.onlineStatus()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), initialValue = true)
}
```

| Swift / iOS | Kotlin / Android |
| ----------- | ---------------- |
| `AsyncStream` + continuation | `callbackFlow` + `trySend` |
| `onTermination` | `awaitClose { }` |
| `.bufferingNewest(1)` | `.conflate()` |
| `.task` cancelled when the view disappears | `viewModelScope`; `stateIn(WhileSubscribed)` stops collection when the UI stops observing |
| `@MainActor` view model | `viewModelScope` uses `Dispatchers.Main.immediate` |

What happens internally:

* `callbackFlow` registers the callback only when collection starts, and `awaitClose` unregisters it when the collector is cancelled — the same lifetime rules as `AsyncStream`'s `onTermination`.
* `SharingStarted.WhileSubscribed(5_000)` keeps the upstream alive for 5 seconds after the last observer leaves, so a rotation doesn't restart it.

---

## 13. Flutter

A Flutter app consumes a Swift `AsyncStream` through an `EventChannel`, and calls an async Swift function through a `MethodChannel`.

Swift side (compiles in the Swift 6 language mode):

```swift
@preconcurrency import Flutter
import UIKit

/// Native download progress as an AsyncStream (from URLSession delegates in a real app).
func downloadProgress(lessonID: Int) -> AsyncStream<Double> {
    AsyncStream { continuation in
        let producer = Task {
            for step in 1...4 {
                try? await Task.sleep(for: .milliseconds(100))
                continuation.yield(Double(step) / 4)
            }
            continuation.finish()
        }
        continuation.onTermination = { _ in producer.cancel() }
    }
}

/// Forwards an AsyncStream to Dart through an EventChannel.
/// Flutter calls handlers on the main thread, so the class is @MainActor; `@preconcurrency`
/// on the conformance tells Swift 6 the Objective-C protocol predates concurrency annotations.
@MainActor
final class DownloadStreamHandler: NSObject, @preconcurrency FlutterStreamHandler {
    private var forwarding: Task<Void, Never>?

    func onListen(withArguments arguments: Any?,
                  eventSink events: @escaping FlutterEventSink) -> FlutterError? {
        let lessonID = arguments as? Int ?? 0
        forwarding = Task {                                    // inherits the main actor: sinks need the main thread
            for await fraction in downloadProgress(lessonID: lessonID) {
                events(fraction)
            }
            events(FlutterEndOfEventStream)
        }
        return nil
    }

    func onCancel(withArguments arguments: Any?) -> FlutterError? {
        forwarding?.cancel()                                   // Dart cancelled its subscription
        forwarding = nil
        return nil
    }
}

@MainActor
func registerDownloadChannels(messenger: FlutterBinaryMessenger) {
    FlutterEventChannel(name: "eduverse/download-progress", binaryMessenger: messenger)
        .setStreamHandler(DownloadStreamHandler())

    // An async Swift function behind a MethodChannel: reply from a Task.
    FlutterMethodChannel(name: "eduverse/storage", binaryMessenger: messenger)
        .setMethodCallHandler { @MainActor call, result in        // invoked on the main thread
            guard call.method == "freeBytes" else { return result(FlutterMethodNotImplemented) }
            Task {
                let bytes = await freeDiskBytes()
                result(bytes)                                  // reply exactly once
            }
        }
}

func freeDiskBytes() async -> Int64 {
    let values = try? URL(fileURLWithPath: NSHomeDirectory())
        .resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey])
    return values?.volumeAvailableCapacityForImportantUsage ?? 0
}
```

Dart side:

```dart
import 'package:flutter/widgets.dart';
import 'package:flutter/services.dart';

const _progress = EventChannel('eduverse/download-progress');
const _storage = MethodChannel('eduverse/storage');

/// Each listen() calls Swift's onListen; cancelling the subscription calls onCancel,
/// which cancels the Swift Task forwarding the AsyncStream.
Stream<double> downloadProgress(int lessonId) => _progress
    .receiveBroadcastStream(lessonId)
    .map((event) => (event as num).toDouble());

Future<int> freeBytes() async => await _storage.invokeMethod<int>('freeBytes') ?? 0;

class DownloadBar extends StatelessWidget {
  const DownloadBar({super.key, required this.lessonId});
  final int lessonId;

  @override
  Widget build(BuildContext context) {
    return StreamBuilder<double>(            // unsubscribes when the widget is disposed
      stream: downloadProgress(lessonId),
      builder: (context, snapshot) => Text('${((snapshot.data ?? 0) * 100).round()}%'),
    );
  }
}
```

What happens internally:

* Dart's `listen` triggers Swift's `onListen`, which starts a main-actor `Task` that forwards each progress value to the event sink. Cancelling the Dart subscription calls `onCancel`, which cancels the Swift task; the stream's `onTermination` then cancels the producer.
* Flutter's iOS embedding predates Swift Concurrency. In Swift 6 mode a plain conformance fails with errors such as `reference to var 'FlutterEndOfEventStream' is not concurrency-safe` and `sending 'events' risks causing data races`. Marking the handler `@MainActor`, conforming with `@preconcurrency`, and importing with `@preconcurrency import Flutter` tells the compiler the callbacks arrive on the main thread; Swift inserts a runtime check that they really do.
* Each method call must be answered with `result` exactly once — the same rule as a continuation.

---

## 14. iOS Example

EduVerse's timetable with SwiftUI's task modifiers and a UIKit controller that manages its own tasks:

```swift
import SwiftUI
import UIKit
import Observation

struct ClassSession: Identifiable, Sendable { let id: Int; let subject: String }

protocol TimetableService: Sendable {
    func sessions(for day: Date) async throws -> [ClassSession]
}

@MainActor
@Observable
final class TimetableModel {
    private(set) var sessions: [ClassSession] = []
    private(set) var isOffline = false
    private let service: any TimetableService

    init(service: any TimetableService) { self.service = service }

    func load(day: Date) async {
        do {
            sessions = try await service.sessions(for: day)
        } catch {
            guard !Task.isCancelled else { return }        // superseded by a newer day
            isOffline = true
        }
    }

    /// Observes app foregrounding for the lifetime of the calling task.
    func refreshOnForeground(day: Date) async {
        let foregrounds = NotificationCenter.default.notifications(
            named: UIApplication.willEnterForegroundNotification)
        for await _ in foregrounds {                       // ends when the task is cancelled
            await load(day: day)
        }
    }
}

struct TimetableView: View {
    @State private var model: TimetableModel
    @State private var day = Date()

    init(service: any TimetableService) {
        _model = State(initialValue: TimetableModel(service: service))
    }

    var body: some View {
        List(model.sessions) { Text($0.subject) }
            .task(id: day) {                               // cancels and restarts when `day` changes
                await model.load(day: day)
            }
            .task {                                        // lives as long as the view is on screen
                await model.refreshOnForeground(day: day)
            }
            .refreshable {                                 // spinner stays until this returns
                await model.load(day: day)
            }
            .overlay { if model.isOffline { Text("Offline") } }
    }
}

/// UIKit: the controller owns its tasks and cancels them explicitly.
final class TimetableViewController: UIViewController {
    private let model: TimetableModel
    private var tasks: [Task<Void, Never>] = []

    init(model: TimetableModel) {
        self.model = model
        super.init(nibName: nil, bundle: nil)
    }
    required init?(coder: NSCoder) { fatalError("not used") }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        tasks.append(Task { [model] in await model.load(day: Date()) })
        tasks.append(Task { [model] in await model.refreshOnForeground(day: Date()) })
    }

    override func viewWillDisappear(_ animated: Bool) {
        super.viewWillDisappear(animated)
        tasks.forEach { $0.cancel() }                      // otherwise the observer task runs forever
        tasks.removeAll()
    }
}
```

What happens internally:

* `.task(id: day)` cancels the old load and starts a new one when the student picks another day, so a slow response for Monday can't overwrite Tuesday's timetable; `guard !Task.isCancelled` keeps the superseded load from showing "Offline".
* The second `.task` iterates `NotificationCenter.notifications(named:)`, an `AsyncSequence` that never ends on its own. SwiftUI cancels it when the view disappears, which ends the loop.
* In UIKit nothing does that automatically, so the controller stores its tasks and cancels them in `viewWillDisappear`. Capturing `[model]` instead of `self` keeps the tasks from retaining the controller.
* Profile with the Swift Concurrency template: after leaving the screen, no tasks from it should remain alive.

---

## 15. React Native and the JavaScript Event Loop

JavaScript runs your code on **one thread** with an event loop. `async`/`await` interleaves at each `await` like an actor, but there is no parallelism and no built-in cancellation:

```ts
// One JS thread: async functions interleave at each `await`, but never run in parallel.
const sleep = (ms: number, signal?: AbortSignal) =>
  new Promise<void>((resolve, reject) => {
    const t = setTimeout(resolve, ms);
    signal?.addEventListener('abort', () => { clearTimeout(t); reject(new Error('aborted')); });
  });

let balance = 500;
async function pay(amount: number): Promise<boolean> {     // same reentrancy bug as the Swift actor
  if (balance < amount) return false;
  await sleep(20);                                          // other calls run here
  balance -= amount;
  return true;
}

async function main() {
  console.log(await Promise.all([pay(400), pay(400)]), 'balance', balance);

  // Promise.all ≈ a task group, but a failure does NOT cancel the others — pass a signal yourself.
  const controller = new AbortController();
  const slow = sleep(500, controller.signal).then(() => 'videos', () => 'videos aborted');
  const failing = sleep(10).then(() => { throw new Error('grades down'); });
  try {
    await Promise.all([slow, failing]);
  } catch (e) {
    controller.abort();                                     // manual "cancel siblings"
    console.log('all failed:', (e as Error).message, '·', await slow);
  }
}
main();
```

Output (compiled with `tsc`, run with Node):

```
[ true, true ] balance -300
all failed: grades down · videos aborted
```

The React Native hook equivalent of SwiftUI's `.task(id:)`:

```ts
import { useEffect, useState } from 'react';

type Lesson = { id: number; title: string };

/** Loads lessons; aborting on unmount ≈ SwiftUI cancelling a .task. */
export function useLessons(courseId: number): Lesson[] | 'loading' | 'error' {
  const [state, setState] = useState<Lesson[] | 'loading' | 'error'>('loading');

  useEffect(() => {
    const controller = new AbortController();          // ≈ the Task handle
    setState('loading');
    fetch(`https://api.example.com/courses/${courseId}/lessons`, { signal: controller.signal })
      .then((r) => r.json() as Promise<Lesson[]>)
      .then(setState)
      .catch((e: unknown) => {
        if ((e as Error).name !== 'AbortError') setState('error');   // ≈ guard !Task.isCancelled
      });
    return () => controller.abort();                   // cleanup ≈ task.cancel()
  }, [courseId]);

  return state;
}
```

| Concept | Swift | JavaScript / React Native |
| ------- | ----- | ------------------------- |
| Threads for your code | Pool + actors | One JS thread (Hermes) |
| Reentrancy at `await` | Yes, inside actors | Yes, everywhere |
| Data races | Prevented at compile time | Impossible in JS; possible in native modules |
| Parallel waits | Task group | `Promise.all` / `allSettled` |
| Cancellation | Built in, propagates | `AbortController` passed by hand |
| Tie work to UI lifetime | `.task`, `.task(id:)` | `useEffect` cleanup |

What happens internally:

* The JavaScript wallet shows the same `-300` bug as the Swift actor in §4.5: a single thread doesn't prevent logic races across `await`.
* `Promise.all` rejects on the first failure but leaves the other promises running; aborting them is your job.
* Native modules run on native threads, outside the JS heap. A Swift TurboModule implementation can use Swift Concurrency internally and resolve the JS `Promise` from a task (see the [Swift chapter](../swift/README.md#15-swift-and-react-native)).

---

## 16. FinTech Example

PayFlow's payment-status poller: polls until a final status, gives up at a deadline, and stops immediately when cancelled. It lives in a Swift package so it can be tested (§4.12).

```swift
public enum PaymentStatus: Sendable, Equatable {
    case pending
    case succeeded(transactionID: String)
    case failed(reason: String)
}

public enum PollError: Error, Equatable { case timedOut }

public protocol StatusAPI: Sendable {
    func status(of paymentID: String) async throws -> PaymentStatus
}

/// Polls until the payment leaves `.pending`, the timeout fires, or the caller cancels.
public struct StatusPoller: Sendable {
    let api: any StatusAPI
    let interval: Duration
    let timeout: Duration

    public init(api: any StatusAPI, interval: Duration, timeout: Duration) {
        self.api = api
        self.interval = interval
        self.timeout = timeout
    }

    public func finalStatus(of paymentID: String) async throws -> PaymentStatus {
        try await withThrowingTaskGroup(of: PaymentStatus.self) { group in
            group.addTask {                                     // child 1: the polling loop
                while true {
                    let status = try await api.status(of: paymentID)
                    if status != .pending { return status }
                    try await Task.sleep(for: interval)         // throws when cancelled
                }
            }
            group.addTask {                                     // child 2: the deadline
                try await Task.sleep(for: timeout)
                throw PollError.timedOut
            }
            defer { group.cancelAll() }                         // whoever finishes first wins
            guard let first = try await group.next() else { throw PollError.timedOut }
            return first
        }
    }
}
```

Demo (`swift run StatusDemo`):

```swift
import PayFlowStatus

/// Fake gateway: pending for the first `pendingPolls` calls, then a final status.
actor FakeGateway: StatusAPI {
    private(set) var calls = 0
    let pendingPolls: Int
    init(pendingPolls: Int) { self.pendingPolls = pendingPolls }
    func status(of paymentID: String) async throws -> PaymentStatus {
        calls += 1
        return calls <= pendingPolls ? .pending : .succeeded(transactionID: "txn_\(paymentID)")
    }
}

let quick = FakeGateway(pendingPolls: 2)
let poller = StatusPoller(api: quick, interval: .milliseconds(20), timeout: .seconds(1))
print(try await poller.finalStatus(of: "pay_1"), "after", await quick.calls, "polls")

let stuck = FakeGateway(pendingPolls: .max)
let impatient = StatusPoller(api: stuck, interval: .milliseconds(20), timeout: .milliseconds(100))
do {
    _ = try await impatient.finalStatus(of: "pay_2")
} catch {
    print(error)
}

// The user leaves the screen: cancelling the caller stops polling.
let slow = FakeGateway(pendingPolls: .max)
let task = Task { try await StatusPoller(api: slow, interval: .milliseconds(20), timeout: .seconds(5)).finalStatus(of: "pay_3") }
try await Task.sleep(for: .milliseconds(70))
task.cancel()
_ = try? await task.value
let callsAtCancel = await slow.calls
try await Task.sleep(for: .milliseconds(100))
print("polls stopped:", await slow.calls == callsAtCancel)
```

Output:

```
succeeded(transactionID: "txn_pay_1") after 3 polls
timedOut
polls stopped: true
```

What happens internally:

* The group races two children; `group.next()` returns whichever finishes first, and `defer { group.cancelAll() }` stops the other — the pattern from §6.
* A timeout is just a child that sleeps and throws. The same shape implements "first response wins" across two payment routes.
* Cancelling the caller propagates into both children, so polling stops at the next suspension point; the demo confirms no further calls reach the gateway.
* In production, add jitter to the interval, back off on errors, and prefer server push (webhooks to the backend, then a push or socket to the app) when available.

---

## 17. EdTech Example

EduVerse downloads a course's lessons in parallel, retries flaky ones with exponential backoff, reports progress as a stream, and keeps going when one lesson fails.

```swift
struct Lesson: Sendable { let id: Int; let failuresBeforeSuccess: Int }
enum DownloadError: Error { case network(lesson: Int) }

/// Simulated flaky CDN: each lesson fails a set number of times before succeeding.
actor FlakyCDN {
    private var attempts: [Int: Int] = [:]
    func fetch(_ lesson: Lesson) async throws -> Int {
        try await Task.sleep(for: .milliseconds(10))
        let attempt = attempts[lesson.id, default: 0] + 1
        attempts[lesson.id] = attempt
        if attempt <= lesson.failuresBeforeSuccess {
            throw DownloadError.network(lesson: lesson.id)
        }
        return lesson.id * 10                                   // megabytes saved
    }
}

/// Retries with exponential backoff; cancellation aborts the wait immediately.
func withRetry<T: Sendable>(attempts: Int, base: Duration,
                            _ work: @Sendable () async throws -> T) async throws -> T {
    var delay = base
    for _ in 1..<attempts {
        do { return try await work() }
        catch where !(error is CancellationError) {
            try await Task.sleep(for: delay)                    // 5 ms, 10 ms, 20 ms …
            delay *= 2
        }
    }
    return try await work()                                     // last attempt: errors propagate
}

enum Progress: Sendable { case saved(lesson: Int, mb: Int), failed(lesson: Int) }

/// Downloads every lesson in parallel and reports progress as a stream for the UI.
func downloadCourse(_ lessons: [Lesson], cdn: FlakyCDN) -> AsyncStream<Progress> {
    AsyncStream { continuation in
        let work = Task {
            await withTaskGroup(of: Progress.self) { group in
                for lesson in lessons {
                    group.addTask {
                        do {
                            let mb = try await withRetry(attempts: 3, base: .milliseconds(5)) {
                                try await cdn.fetch(lesson)
                            }
                            return .saved(lesson: lesson.id, mb: mb)
                        } catch {
                            return .failed(lesson: lesson.id)       // one failure doesn't stop the rest
                        }
                    }
                }
                for await event in group { continuation.yield(event) }
            }
            continuation.finish()
        }
        continuation.onTermination = { _ in work.cancel() }       // leaving the screen cancels downloads
    }
}

@main
struct Demo {
    static func main() async {
        let lessons = [Lesson(id: 1, failuresBeforeSuccess: 0),
                       Lesson(id: 2, failuresBeforeSuccess: 2),     // succeeds on the 3rd try
                       Lesson(id: 3, failuresBeforeSuccess: 5)]     // gives up after 3 tries
        var savedMB = 0, failed: [Int] = []
        for await event in downloadCourse(lessons, cdn: FlakyCDN()) {
            switch event {
            case .saved(_, let mb): savedMB += mb
            case .failed(let id): failed.append(id)
            }
        }
        print("saved \(savedMB) MB, failed lessons: \(failed)")
    }
}
```

Output:

```
saved 30 MB, failed lessons: [3]
```

What happens internally:

* A non-throwing `withTaskGroup` keeps one failed lesson from cancelling the others; each child converts its final error into a `.failed` event.
* `withRetry` sleeps 5 ms, then 10 ms between attempts; lesson 2 succeeds on its third attempt, lesson 3 gives up after three.
* The UI consumes an `AsyncStream<Progress>`. When the student leaves, the stream terminates and `onTermination` cancels the whole download tree — retries and sleeps included.
* For large files, pair this with a background `URLSession` so downloads continue while the app is suspended.

---

## 18. AI Example

EduVerse's AI tutor streams tokens, fails fast if the first token is slow, and batches UI updates so the screen doesn't re-render for every token.

```swift
enum TutorError: Error { case firstTokenTimeout }

/// Stand-in for a streaming HTTP response (e.g. server-sent events from a model API).
func tokenStream(_ tokens: [String], firstDelay: Duration, gap: Duration) -> AsyncThrowingStream<String, Error> {
    let (stream, continuation) = AsyncThrowingStream.makeStream(of: String.self)
    let producer = Task {
        do {
            try await Task.sleep(for: firstDelay)
            for token in tokens {
                continuation.yield(token)
                try await Task.sleep(for: gap)
            }
            continuation.finish()
        } catch {
            continuation.finish(throwing: error)
        }
    }
    continuation.onTermination = { _ in producer.cancel() }        // consumer gone → stop generating
    return stream
}

/// Fails if the first token takes longer than `limit`; afterwards streams freely.
func withFirstTokenTimeout(_ source: AsyncThrowingStream<String, Error>,
                           limit: Duration) -> AsyncThrowingStream<String, Error> {
    let (stream, continuation) = AsyncThrowingStream.makeStream(of: String.self)
    let relay = Task {
        let watchdog = Task {
            try await Task.sleep(for: limit)
            continuation.finish(throwing: TutorError.firstTokenTimeout)
        }
        defer { watchdog.cancel() }
        do {
            for try await token in source {
                watchdog.cancel()                                  // first token arrived in time
                continuation.yield(token)
            }
            continuation.finish()
        } catch {
            continuation.finish(throwing: error)
        }
    }
    continuation.onTermination = { _ in relay.cancel() }
    return stream
}

@MainActor
final class TutorViewModel {
    private(set) var answer = ""
    private(set) var renders = 0

    /// Batches tokens so the UI re-renders every few tokens, not on every one.
    func show(_ stream: AsyncThrowingStream<String, Error>, batch: Int) async {
        var pending = ""
        var count = 0
        do {
            for try await token in stream {
                pending += token
                count += 1
                if count % batch == 0 { flush(&pending) }
            }
            flush(&pending)
        } catch {
            answer = "Tutor is busy — please retry (\(error))"
            renders += 1
        }
    }
    private func flush(_ pending: inout String) {
        guard !pending.isEmpty else { return }
        answer += pending
        pending = ""
        renders += 1
    }
}

@main
struct Demo {
    @MainActor
    static func main() async {
        let tokens = ["A ", "lens ", "bends ", "light ", "to ", "focus ", "it."]
        let fast = TutorViewModel()
        await fast.show(withFirstTokenTimeout(tokenStream(tokens, firstDelay: .milliseconds(10), gap: .milliseconds(5)),
                                              limit: .milliseconds(200)), batch: 3)
        print(fast.answer, "· renders:", fast.renders)

        let slow = TutorViewModel()
        await slow.show(withFirstTokenTimeout(tokenStream(tokens, firstDelay: .seconds(2), gap: .milliseconds(5)),
                                              limit: .milliseconds(50)), batch: 3)
        print(slow.answer)
    }
}
```

Output:

```
A lens bends light to focus it. · renders: 3
Tutor is busy — please retry (firstTokenTimeout)
```

What happens internally:

* `withFirstTokenTimeout` relays the source stream and runs a watchdog task. The first token cancels the watchdog; if the watchdog fires first, it finishes the stream with `firstTokenTimeout`.
* When the outer stream ends, `onTermination` cancels the relay, which stops iterating the source, whose own `onTermination` cancels the producer — cancellation flows all the way back to the "network".
* `TutorViewModel` is `@MainActor`, so token handling is UI-safe; batching every 3 tokens means 3 renders for 7 tokens instead of 7.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a feed, you would load sections with a task group and tie each to the view's `.task`, so scrolling away cancels unneeded requests. |
| **Stripe** | If designing an iOS payments SDK, you would serialise payment state in an actor and reserve state before any `await`, so double taps can't double-charge. |
| **Adyen** | If designing payment-method lookups, you would race regional endpoints in a task group and cancel the losers once one answers. |
| **Razorpay** | If designing status polling, you would bound it with a deadline child and stop it with structured cancellation when checkout closes. |
| **PhonePe** | If designing a UPI collect flow, you would wrap the bank SDK's callbacks in checked continuations and test every resume path. |
| **Physics Wallah** | If designing offline lecture downloads, you would report progress through an `AsyncStream` with a bounded buffer and cancel the tree when the user leaves. |
| **Teachmint** | If designing live-class chat, you would bridge the socket delegate to an `AsyncStream` and finish it in `onTermination` to close the socket. |

---

## 20. Architecture Insight

A Staff Engineer designs concurrency as **ownership**: every piece of work has an owner whose lifetime bounds it, and every piece of mutable state has one isolation domain.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Task lifetime | Structured children — automatic cancellation | Unstructured tasks — flexible, must be managed |
| Shared state | Actor — compiler-checked, reentrant | Lock (`Mutex`, iOS 18+) — synchronous, no `await` inside |
| Isolation | Many small actors — parallelism, more hops | One actor / main actor — simpler, contention |
| Streams | Bounded buffer — drops values | Unbounded — complete, memory risk |
| Bridging | Continuations at the edges | Rewriting legacy code natively |
| Language mode | Swift 6 — races are errors | Swift 5 + warnings — gradual migration |

How experienced teams apply this:

* **Tie work to UI lifetime** with `.task` / stored handles; ban fire-and-forget `Task {}` in review unless the reason is written down.
* **Keep actors small and synchronous inside**: the critical sections have no `await`; suspension happens outside or after state is consistent.
* **Bridge legacy APIs once**, at module edges, with checked continuations or `AsyncStream`, and test every resume path.
* **Make time injectable** so polling, retries and timeouts are testable without sleeps.
* **Watch production signals**: hang rate, tasks alive after screen exit (in profiling), and crashes from continuation misuse.

Experienced engineers ask:

> "Who owns this task, what cancels it, and what can change at each `await`?"

---

## 21. Design Decision Lab

**Scenario:** After a UPI payment, PayFlow's SDK must show the final status. The backend exposes a status endpoint; push notifications are unreliable on some devices.

**Should the team:**

* **Option A** — Start a repeating `Timer` that launches a new `Task {}` for each poll and updates the UI when a final status arrives?
* **Option B** — Run one structured `finalStatus(of:)` call (§16) from the screen's `.task`, racing a polling loop against a deadline in a task group?

<!-- diagram: diagrams/15-polling-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow: show final<br/>payment status"] --> A
    Start --> B
    subgraph A["Option A — Timer + Task per poll"]
        A1["simple to add"] --> A2["polls outlive the screen<br/>overlapping requests"]
    end
    subgraph B["Option B — one structured task"]
        B1["group: poll + deadline"] --> B2["cancelled with .task<br/>testable, bounded"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is quick to write, but each poll is an unstructured task: nothing cancels it when the screen closes, slow responses overlap with new polls, and two polls can deliver results out of order. Stopping it requires remembering to invalidate the timer and cancel every in-flight task. Testing needs real time.

Option B has exactly one owner — the screen's `.task`. Leaving the screen cancels everything; polls never overlap because the loop awaits each one; the deadline is explicit; and the logic is a pure async function that tests can drive with a scripted API and short intervals (§4.12).

Production SDKs choose **Option B**, adding backoff and jitter, and switching to push updates when the device supports them.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [Swift](../swift/README.md) | The language basics this chapter builds on |
| [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) | Threads, races, locks and atomics |
| *The Swift Programming Language* — "Concurrency" (swift.org) | Official guide |
| Swift Evolution proposals SE-0296, SE-0304, SE-0306, SE-0414 | async/await, structured concurrency, actors, region-based isolation |
| WWDC sessions on Swift concurrency (2021–2024) | Internals, Instruments, Swift 6 migration |

---

## Chapter Summary

* Every `await` is a potential suspension point; suspended tasks give their thread back to a cooperative pool of about one thread per core — so never block inside async code.
* Structured children (`async let`, task groups) are awaited and cancelled with their parent; `Task {}` inherits actor, priority and task-locals but not cancellation; `Task.detached` inherits nothing.
* Cancellation is a cooperative flag: use cancellation-aware APIs, `checkCancellation()`, and `withTaskCancellationHandler` for legacy cancel methods.
* A throwing task group cancels the remaining children on the first error and waits for them before rethrowing.
* Actors are reentrant: state can change at every `await`, so check and update without suspending in between.
* `@MainActor` and custom global actors define isolation domains; Swift 6 mode uses `Sendable` and region-based isolation to reject data races at compile time.
* `AsyncStream` and continuations bridge delegates and callbacks; choose a buffering policy and resume exactly once.
* Test with injected dependencies and time, and profile with the Swift Concurrency instruments, Hangs and Thread Sanitizer.

**Next chapters:** [Swift](../swift/README.md) · [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) · [iOS](../../04-mobile-platform/ios/README.md)

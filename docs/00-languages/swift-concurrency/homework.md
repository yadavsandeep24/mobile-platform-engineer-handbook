# Swift Concurrency — Homework

## Exercise 1

Predict the three lines this program prints. For each of `A`, `B` and `C`, explain what it inherited from the parent task: the task-local value, and cancellation.

```swift
enum Log { @TaskLocal static var screen = "app" }

func work(_ name: String) async -> String {
    try? await Task.sleep(for: .milliseconds(30))
    return "\(name):\(Log.screen):\(Task.isCancelled ? "cancelled" : "ran")"
}

@main
struct Demo {
    static func main() async {
        let parent = Task {
            await Log.$screen.withValue("quiz") {
                async let a = work("A")
                let b = Task { await work("B") }
                let c = Task.detached { await work("C") }
                return [await a, await b.value, await c.value]
            }
        }
        parent.cancel()
        for line in await parent.value { print(line) }
    }
}
```

## Exercise 2

EduVerse's API client refreshes its auth token inside an actor. When three requests start at once, this code performs three refreshes instead of one. Running it prints `refreshes: 3`. Explain why, and fix it so concurrent callers share a single refresh.

```swift
actor TokenStore {
    private var token: String?
    private(set) var refreshes = 0

    func validToken() async -> String {
        if let token { return token }
        let fresh = await refresh()          // suspension: other callers get in here
        token = fresh
        return fresh
    }

    private func refresh() async -> String {
        refreshes += 1
        try? await Task.sleep(for: .milliseconds(20))
        return "tok_\(refreshes)"
    }
}

@main
struct Demo {
    static func main() async {
        let store = TokenStore()
        await withTaskGroup(of: String.self) { group in
            for _ in 1...3 { group.addTask { await store.validToken() } }
        }
        print("refreshes:", await store.refreshes)
    }
}
```

## Exercise 3

A legacy Bluetooth scanner reports signal strength through a delegate (`scanner(didMeasure:)`) and has `start()` and `stop()` methods. Wrap it in an `AsyncStream<Int>` so that:

* a burst of readings delivers only the most recent one to a slow consumer, and
* the scanner stops when the screen consuming the stream goes away.

Explain why relying on `break` inside `for await` is not enough to stop the scanner.

## Exercise 4

This code compiles in the Swift 5 language mode. In the Swift 6 mode it fails with:

```
error: passing closure as a 'sending' parameter risks causing data races between code
in the current isolation context and concurrent execution of the closure
```

```swift
final class QuizProgress {
    var answered: [Int] = []
}

func saveAnswers(_ ids: [Int]) async {
    let progress = QuizProgress()
    await withTaskGroup(of: Void.self) { group in
        for id in ids {
            group.addTask { progress.answered.append(id) }
        }
    }
    print(progress.answered.count)
}
```

Explain the race, then fix it in two different ways.

## Exercise 5

Write a generic helper `withTimeout(_ limit: Duration, _ operation:)` that returns the operation's result, or throws `TimeoutError` if it takes longer than `limit`. When the timeout fires, the operation must be cancelled; when the operation finishes first, the timer must be cancelled. Demonstrate both outcomes.

---

# Model Homework Answers

### Exercise 1

Output:

```
A:quiz:cancelled
B:quiz:ran
C:app:ran
```

* **A** is an `async let`, a structured child: it inherits the task-local `screen = "quiz"` and the parent's cancellation, so `Task.isCancelled` is `true`. (Its `Task.sleep` also threw early, which `try?` ignored.)
* **B** is an unstructured `Task {}`: it inherits the task-local value (and actor and priority), but **not** cancellation, so it ran normally.
* **C** is `Task.detached`: it inherits nothing, so the task-local falls back to its default `"app"`, and it isn't cancelled either.
* The parent was cancelled right after creation, but cancellation is just a flag; the parent still ran its body and returned all three strings.

### Exercise 2

All three calls find `token == nil`, then suspend at `await refresh()`. Because actors are **reentrant**, each suspension lets the next caller in, and each one starts its own refresh. The fix stores the in-flight refresh as a `Task` **before** the first suspension, so later callers await that task instead of starting another:

```swift
actor TokenStore {
    private var token: String?
    private var inFlight: Task<String, Never>?
    private(set) var refreshes = 0

    func validToken() async -> String {
        if let token { return token }
        if let inFlight { return await inFlight.value }      // join the refresh already running
        let task = Task { await refresh() }                  // created before any suspension
        inFlight = task
        let fresh = await task.value
        token = fresh
        inFlight = nil
        return fresh
    }

    private func refresh() async -> String {
        refreshes += 1
        try? await Task.sleep(for: .milliseconds(20))
        return "tok_\(refreshes)"
    }
}

@main
struct Demo {
    static func main() async {
        let store = TokenStore()
        let tokens = await withTaskGroup(of: String.self) { group in
            for _ in 1...3 { group.addTask { await store.validToken() } }
            var all: [String] = []
            for await t in group { all.append(t) }
            return all
        }
        print(tokens, "refreshes:", await store.refreshes)
    }
}
```

Output:

```
["tok_1", "tok_1", "tok_1"] refreshes: 1
```

* `inFlight = task` happens synchronously, with no `await` between the check and the assignment — the core rule for actor code.
* Later callers `await inFlight.value`; awaiting a task's value from several places is allowed.
* In production, also clear `inFlight` on failure (with a throwing `Task`), and expire `token` when the server says it's invalid.

### Exercise 3

```swift
/// Legacy Bluetooth-style scanner: reports signal strength through a delegate.
protocol ScannerDelegate: AnyObject { func scanner(didMeasure rssi: Int) }

final class LegacyScanner: @unchecked Sendable {      // vendor documents it as thread-safe
    weak var delegate: ScannerDelegate?
    private(set) var isScanning = false
    func start() { isScanning = true }
    func stop() { isScanning = false; print("scanner stopped") }
    func simulate(_ values: [Int]) { values.forEach { delegate?.scanner(didMeasure: $0) } }
}

final class SignalStream: ScannerDelegate {
    let values: AsyncStream<Int>
    private let continuation: AsyncStream<Int>.Continuation

    init(scanner: LegacyScanner) {
        (values, continuation) = AsyncStream.makeStream(of: Int.self, bufferingPolicy: .bufferingNewest(1))
        continuation.onTermination = { _ in scanner.stop() }   // consumer gone → stop hardware
        scanner.delegate = self
        scanner.start()
    }
    func scanner(didMeasure rssi: Int) { continuation.yield(rssi) }
}

@main
struct Demo {
    static func main() async {
        let scanner = LegacyScanner()
        let signal = SignalStream(scanner: scanner)
        scanner.simulate([-80, -72, -65])          // burst before the UI reads: keep only the newest
        let values = signal.values
        let reader = Task {                         // the screen's task
            for await rssi in values { print("latest rssi:", rssi) }
        }
        try? await Task.sleep(for: .milliseconds(10))
        reader.cancel()                             // screen closes → stream terminates
        await reader.value
        print("scanning:", scanner.isScanning)
    }
}
```

Output:

```
latest rssi: -65
scanner stopped
scanning: false
```

* `.bufferingNewest(1)` keeps only the newest reading, so the burst `-80, -72, -65` delivers `-65`. For a signal-strength indicator, stale readings are useless.
* `onTermination` calls `scanner.stop()`. Cancelling the consuming task (what SwiftUI does to a `.task` when the view disappears) terminates the stream, so the hardware stops.
* `break` isn't enough: `onTermination` runs when the stream finishes, its consuming task is cancelled, or the **last reference** to it is released. Here `SignalStream` and the local `values` still reference the stream, so after a `break` the scanner would keep running until those references disappear. Cancel the consumer, or call `finish()` explicitly.
* `@unchecked Sendable` on the scanner is needed because the `onTermination` closure is `@Sendable`; it's only correct because the vendor documents the scanner as thread-safe.

### Exercise 4

Each child task runs concurrently on the pool, and every child appends to the same non-`Sendable` class instance. Two `append` calls can run at the same moment on different threads and corrupt the array — a data race. Swift 6 rejects sending the closure (which captures `progress`) into concurrent children.

```swift
actor QuizProgress {
    private(set) var answered: [Int] = []
    func record(_ id: Int) { answered.append(id) }
}

func saveAnswers(_ ids: [Int]) async -> Int {
    let progress = QuizProgress()                  // actors are Sendable: safe to share
    await withTaskGroup(of: Void.self) { group in
        for id in ids {
            group.addTask { await progress.record(id) }
        }
    }
    return await progress.answered.count
}

// Alternative without shared state: children return values, the parent collects them.
func collectAnswers(_ ids: [Int]) async -> [Int] {
    await withTaskGroup(of: Int.self) { group in
        for id in ids { group.addTask { id } }
        var all: [Int] = []
        for await id in group { all.append(id) }
        return all.sorted()
    }
}

@main
struct Demo {
    static func main() async {
        print(await saveAnswers(Array(1...100)))
        print(await collectAnswers([3, 1, 2]))
    }
}
```

Output:

```
100
[1, 2, 3]
```

* **Fix 1 — an actor:** `QuizProgress` becomes an actor, so every `record` call is serialised; actors are always `Sendable`, so children may capture it.
* **Fix 2 — no shared state:** each child returns its value and the parent, which is the only code touching `all`, collects them. This is usually simpler and faster, because there is no actor hop per element.
* Marking the class `@unchecked Sendable` would silence the error without fixing the race; only do that with a real lock inside.

### Exercise 5

```swift
struct TimeoutError: Error {}

/// Runs `operation`, or throws `TimeoutError` if it takes longer than `limit`.
func withTimeout<T: Sendable>(_ limit: Duration,
                              _ operation: @escaping @Sendable () async throws -> T) async throws -> T {
    try await withThrowingTaskGroup(of: T.self) { group in
        group.addTask { try await operation() }
        group.addTask {
            try await Task.sleep(for: limit)
            throw TimeoutError()
        }
        defer { group.cancelAll() }                 // stop whichever child is still running
        guard let result = try await group.next() else { throw TimeoutError() }
        return result
    }
}

func quote(after ms: Int) async throws -> Double {
    try await Task.sleep(for: .milliseconds(ms))
    return 83.1
}

@main
struct Demo {
    static func main() async {
        print(try! await withTimeout(.milliseconds(200)) { try await quote(after: 10) })
        do {
            _ = try await withTimeout(.milliseconds(20)) { try await quote(after: 1_000) }
        } catch {
            print(type(of: error))
        }
    }
}
```

Output:

```
83.1
TimeoutError
```

* The task group races the operation against a sleeping child. `group.next()` returns the first child to finish — a value, or a thrown `TimeoutError`.
* `defer { group.cancelAll() }` cancels the loser. When the operation wins, the timer's `Task.sleep` throws `CancellationError`, which nobody observes; when the timer wins, the operation is cancelled and stops at its next suspension point.
* The group always waits for both children before returning. If the operation ignores cancellation (for example, a blocking call), the helper can't return until it finishes — another reason to make long work cancellation-aware.
* The operation is `@Sendable` and its result `Sendable` because it runs in a child task, possibly on another thread.

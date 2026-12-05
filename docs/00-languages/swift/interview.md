# Swift — Interview Questions

## Beginner

1. What is the difference between `let` and `var`, and what does type inference do?
2. What is an optional, and what are the safe ways to unwrap one?
3. What is the difference between a struct and a class in Swift?
4. What is an enum with associated values, and why is it useful?
5. What is a protocol, and what does a protocol extension add?

## Intermediate

1. Explain copy-on-write. Which types use it, and what does it cost?
2. What is a retain cycle, and when should you use `weak` versus `unowned`?
3. What is the difference between `some` and `any`?
4. Compare `do`/`catch`, `try?`, `try!` and `Result`.
5. What is the difference between escaping and non-escaping closures, and what does a capture list do?

## Senior

1. How do actors prevent data races, and what is actor reentrancy?
2. What does `@MainActor` guarantee, and how do you keep UI code on the main thread?
3. What does `Sendable` mean, and how would you migrate a large app to the Swift 6 language mode?
4. Explain Swift's method dispatch kinds and how they affect performance.
5. How do you find and fix memory leaks and excessive ARC traffic in a Swift app?

## Staff Engineer

1. Design the public API and distribution of an iOS payments SDK used from Swift, Objective-C, Flutter and React Native apps.
2. How would you structure a large Swift codebase into modules, and what language features enforce the boundaries?
3. Define a language-level quality bar and rollout plan for adopting Swift Concurrency across a 50-engineer iOS organisation.

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between `let` and `var`, and what does type inference do?

**Answer**

`let` declares a constant that can't be reassigned after it's set, and `var` declares a variable that can change. Swift prefers `let`, and the compiler warns when a `var` is never mutated. Type inference means the compiler works out a type from the initial value — `let count = 3` is an `Int` — so you don't have to write it. Inference happens entirely at compile time, so the result is exactly as strongly typed as if you had written the annotation.

---

### Q2. What is an optional, and what are the safe ways to unwrap one?

**Answer**

An optional (`T?`) holds either a value of type `T` or `nil`; it's actually an enum with cases `.some(T)` and `.none`. A non-optional type can never be `nil`, so the compiler makes you handle missing values explicitly. Safe ways to unwrap are `if let` (use the value in one branch), `guard let` (exit early if `nil`), optional chaining `a?.b` (the whole expression becomes `nil`), and `??` (supply a default). Force unwrapping with `!` crashes the app when the value is `nil`, so it should stay out of production code paths.

---

### Q3. What is the difference between a struct and a class in Swift?

**Answer**

A struct is a value type: assigning or passing it makes an independent copy. A class is a reference type: assigning it copies a reference, so both names point at one shared object on the heap. Classes support inheritance, `deinit` and identity checks with `===`, and are memory-managed by ARC; structs have none of these. Swift recommends structs by default for data, and classes when you need shared identity or a lifecycle, such as a view model.

---

### Q4. What is an enum with associated values, and why is it useful?

**Answer**

It is an enum whose cases can carry data, such as `case downloading(progress: Double)` or `case failed(reason: String)`. Each value is exactly one case, and its data exists only in that case. This makes impossible states unrepresentable — a download can't be both finished and failed. Combined with `switch`, which must handle every case, the compiler tells you every place to update when a new case is added.

---

### Q5. What is a protocol, and what does a protocol extension add?

**Answer**

A protocol is a list of requirements — properties and methods — that a type promises to provide, similar to an interface in Kotlin or Java. Structs, enums and classes can all conform. A protocol extension adds method implementations that every conforming type gets automatically, so shared behaviour is written once. For example, a `PaymentMethod` protocol can require `fee(onPaise:)` and an extension can provide `total(forPaise:)` for every payment method.

---

## Intermediate

### Q1. Explain copy-on-write. Which types use it, and what does it cost?

**Answer**

Copy-on-write lets a value type behave like a copy without paying for one until it's needed. `Array`, `Dictionary`, `Set` and `String` store their elements in a heap buffer; copying the struct copies only a reference (O(1)) and increments the buffer's reference count. When a copy is mutated, Swift checks whether the buffer is uniquely referenced; if it's shared, it copies all elements (O(n)) and then writes. The pitfall is triggering that O(n) copy inside a loop — for example, mutating a local copy of a model's array on every iteration. Custom types can implement the same behaviour with a class-backed storage and `isKnownUniquelyReferenced`.

---

### Q2. What is a retain cycle, and when should you use `weak` versus `unowned`?

**Answer**

ARC frees an object when its strong reference count reaches zero. A retain cycle is a loop of strong references — for example, a view controller owns a timer, the timer owns a closure, and the closure captures the view controller — so no count ever reaches zero and the objects leak. Break the loop by making one link non-owning. `weak` becomes `nil` when the object dies, so it's an optional and is always safe; use it for delegates and most closure captures. `unowned` is non-optional and traps if accessed after the object dies, so use it only when the referenced object is guaranteed to outlive the reference, such as a child pointing to its owning parent.

---

### Q3. What is the difference between `some` and `any`?

**Answer**

`some P` is an opaque type: one specific concrete type that conforms to `P`, known to the compiler but hidden from the caller. Because the type is fixed, there's no boxing and calls can be dispatched statically and specialised; SwiftUI's `var body: some View` relies on this. `any P` is an existential: a box (40 bytes on 64-bit, plus a heap allocation if the value doesn't fit in three words) that can hold any conforming type and dispatches through a witness table. Use `any` when you genuinely need different types in one place, like `[any PaymentMethod]`, and prefer generics or `some` in performance-sensitive paths.

---

### Q4. Compare `do`/`catch`, `try?`, `try!` and `Result`.

**Answer**

`do`/`catch` handles errors from `try` calls with pattern matching, so different errors can get different recovery. `try?` converts any error to `nil`, which is concise but discards the reason — acceptable for "optional" work like reading a cache, not for payments. `try!` crashes if an error is thrown, so it belongs only where failure is impossible. `Result<Success, Failure>` stores success or failure as a value, useful in callbacks, caches and APIs that cross into Objective-C. Swift 6 adds typed throws (`throws(PaymentError)`) so callers know the exact error type without casting.

---

### Q5. What is the difference between escaping and non-escaping closures, and what does a capture list do?

**Answer**

A non-escaping closure (the default for parameters) must run before the function returns, as with `map` or `sorted`; the compiler can keep its captures on the stack and it can't create retain cycles. An `@escaping` closure is stored and called later — completion handlers, stored callbacks — so its captured variables move to a heap context that lives as long as the closure. Closures capture variables by reference, so they see later changes. A capture list such as `[count]` copies the value at creation time, and `[weak self]` or `[unowned self]` changes how strongly the closure holds an object, which is how you prevent cycles in escaping closures.

---

## Senior

### Q1. How do actors prevent data races, and what is actor reentrancy?

**Answer**

An actor is a reference type whose mutable state can only be touched from inside the actor, and the actor runs one task at a time. Calls from outside are asynchronous (`await actor.method()`), so callers queue up instead of racing; the compiler rejects synchronous access to actor state from outside. Actors are **reentrant**: when code inside an actor hits an `await`, the actor can run other queued calls before the first one resumes. So any assumption made before an `await` — "the cache doesn't contain this key" — may be false afterwards. Production patterns are to re-check state after each `await`, keep critical sections synchronous, and deduplicate work by storing in-flight `Task`s. Debug ordering issues with Instruments' Swift Concurrency template, which shows tasks and actor activity.

---

### Q2. What does `@MainActor` guarantee, and how do you keep UI code on the main thread?

**Answer**

`@MainActor` is a global actor that represents the main thread. Marking a type, method or property with it means the compiler only allows access from main-actor-isolated code or via `await`, so UI state can't be mutated from a background thread — a guarantee checked at compile time rather than with `DispatchQueue.main.async` discipline. Annotate view models and UI-facing types with `@MainActor`, keep network and decoding work in non-isolated async functions that return `Sendable` values, and let the task resume on the main actor to update state. The trade-off is that heavy synchronous work inside main-actor code still blocks the UI, so watch for hangs with Instruments' Time Profiler and the Hangs instrument, and move CPU-heavy work off the main actor.

---

### Q3. What does `Sendable` mean, and how would you migrate a large app to the Swift 6 language mode?

**Answer**

`Sendable` marks types whose values can safely cross concurrency domains. Value types whose stored properties are all `Sendable` conform automatically; actors are always `Sendable`; a class is `Sendable` only if it's `final` with immutable `Sendable` properties, or if you assert `@unchecked Sendable` and protect it yourself. In the Swift 6 language mode, sending non-`Sendable` state across tasks or actors is a compile error. To migrate: enable complete concurrency checking as warnings module by module, starting with leaf modules (models, utilities) and moving toward the app target; convert shared mutable classes to structs or actors; mark UI types `@MainActor`; wrap legacy callback APIs with continuations; and use `@preconcurrency import` for dependencies not yet annotated. Switch each module's language mode to 6 only when it is warning-free, and track the remaining warnings as a dashboard metric.

---

### Q4. Explain Swift's method dispatch kinds and how they affect performance.

**Answer**

Static dispatch calls a known function directly and allows inlining; it's used for structs, enums, `final` classes and members, specialised generics, and protocol-extension methods that aren't protocol requirements. Vtable dispatch is used for overridable class methods — one indirect call through the class's table. Witness-table dispatch is used when calling through `any P` or an unspecialised generic — an indirect call plus possible boxing. Message dispatch (`objc_msgSend`) is used for `@objc dynamic` members and Objective-C classes, enabling swizzling and KVO at the cost of a runtime lookup. In hot paths, prefer value types, `final`, and generics or `some` over `any`; enable whole-module optimisation so the compiler can see more code. Confirm with Instruments' Time Profiler rather than guessing — most dispatch overhead only matters in tight loops.

---

### Q5. How do you find and fix memory leaks and excessive ARC traffic in a Swift app?

**Answer**

For leaks, use Xcode's Memory Graph Debugger to see which objects are alive and the reference paths keeping them alive, and Instruments' Leaks and Allocations instruments to watch memory over repeated navigation (open and close a screen twenty times; its instances should return to zero). Common causes are escaping closures capturing `self`, strong delegates, `Timer`s and notification observers never invalidated, and long-lived tasks capturing view controllers. Fix with `[weak self]`, `weak` delegates, cancelling tasks in `viewDidDisappear`, and invalidating timers. For ARC traffic, the Time Profiler shows `swift_retain`/`swift_release` hot spots; reduce them by using structs instead of classes in hot loops, avoiding unnecessary copies of class references, and marking classes `final`. Add automated leak checks to UI tests (asserting a weak reference becomes `nil` after a screen is dismissed) so regressions are caught in CI.

---

## Staff Engineer

### Q1. Design the public API and distribution of an iOS payments SDK used from Swift, Objective-C, Flutter and React Native apps.

**Answer**

I would build a **Swift-first core**: `async throws(PaymentError)` entry points, `Sendable` structs for requests and receipts, money in integer minor units, and payment states as enums with associated values, with all mutable state inside an actor that also enforces idempotency keys. On top of it sits a thin `@objc` facade with completion handlers and Objective-C-friendly types (status codes plus optional fields) for Objective-C hosts; the Flutter plugin and React Native TurboModule call that facade, so there is one implementation. The **budgets** would be: zero force-unwraps (enforced by lint), a binary size budget for the framework, and a cold-start cost budget for SDK initialisation, measured in CI. Distribute as an XCFramework built with library evolution (`BUILD_LIBRARY_FOR_DISTRIBUTION`) so it works across compiler versions, and via Swift Package Manager as a binary target. **SLOs and observability**: payment success rate, SDK-caused crash rate (crash-free sessions attributable to the SDK), and p95 latency of `pay()`, reported through an opt-in, privacy-reviewed telemetry channel. **Rollout**: semantic versioning, deprecations with `@available(*, deprecated)` for at least one major version, remote kill switches for new payment paths, and staged rollouts with merchants on a beta channel first.

---

### Q2. How would you structure a large Swift codebase into modules, and what language features enforce the boundaries?

**Answer**

I would split the app into Swift packages by layer and feature: foundation modules (`Models`, `Networking`, `Persistence`, `DesignSystem`), feature modules (`Checkout`, `Quiz`, `Downloads`) that depend only on foundations and on small interface modules, and a thin app target that wires them together. **Access control** enforces boundaries: `internal` by default, `public` only for the module's API, `package` (Swift 5.9+) for internals shared within a package, and no `open` unless subclassing is intended. Protocols in interface modules let features depend on abstractions instead of each other, and dependency injection supplies implementations. The benefits are faster incremental builds, parallel compilation, testable modules and clear ownership. I'd track build-time per module and the dependency graph as **observability signals**, add CI checks that reject forbidden dependencies (for example a feature importing another feature), and migrate gradually: extract leaf modules first, then features, measuring clean and incremental build times after each step.

---

### Q3. Define a language-level quality bar and rollout plan for adopting Swift Concurrency across a 50-engineer iOS organisation.

**Answer**

The **quality bar**: new code uses `async`/`await` instead of completion handlers; UI types are `@MainActor`; shared mutable state lives in actors or `Sendable` value types; no new `@unchecked Sendable` without a review comment explaining the synchronisation; every long-running task is cancellable and cancelled on screen exit; `withChecked…Continuation` (never the unsafe variant) for legacy bridges. **Tooling**: complete concurrency checking enabled as warnings everywhere, warnings-as-errors in modules that have migrated, lint rules for `DispatchQueue.main.async` in new code, and the Instruments Swift Concurrency template in the performance playbook. **Rollout**: start with an enablement team migrating foundation modules (networking, persistence) and publishing async APIs and patterns; then feature teams migrate their modules in priority order; each module flips to the Swift 6 language mode when clean. **Signals**: concurrency warning count per module (burned down weekly), crash rate from threading issues (`EXC_BAD_ACCESS` in collections, main-thread checker violations), main-thread hang rate, and leak counts from UI tests. **Risk management**: migrate behind feature flags where behaviour changes, keep both API shapes during transition, and roll out through TestFlight and phased App Store releases, watching crash and hang dashboards before each stage.

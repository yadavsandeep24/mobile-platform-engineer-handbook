# Kotlin — Interview Questions

## Beginner

1. What is the difference between `val` and `var`?
2. How does Kotlin's null safety work?
3. What does a `data class` generate for you?
4. What is the difference between `==` and `===` in Kotlin?
5. What is a coroutine, in simple terms?

## Intermediate

1. What is a smart cast, and when doesn't it work?
2. What is a sealed interface, and why is it useful with `when`?
3. Explain `launch` vs `async`, and what dispatchers do.
4. What is the difference between a cold `Flow` and a `StateFlow`?
5. What are `in` and `out` in Kotlin generics, and what does `reified` do?

## Senior

1. Explain structured concurrency and how cancellation propagates.
2. Why is catching exceptions in coroutines dangerous, and how should you do it?
3. How do you expose UI state from a `ViewModel` with coroutines and Flow, and why?
4. What are platform types, and how do you handle Java interop safely?
5. How do you design a Kotlin library API that Java callers can use comfortably?

## Staff Engineer

1. Design the async API of a payments SDK used from Kotlin, Java, Flutter and React Native.
2. Your team wants to share business logic between Android and iOS with Kotlin Multiplatform. How do you evaluate and roll it out?
3. A large app has frequent ANRs, leaks and "zombie" background work after migrating to coroutines. How do you diagnose and fix it platform-wide?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between `val` and `var`?

**Answer**

`val` declares a read-only reference that is assigned once, like a `final` variable in Java. `var` declares a reference that can be reassigned. `val` doesn't make the object itself immutable: a `val list = mutableListOf<String>()` can still have items added. Kotlin style prefers `val` by default, because values that never change are easier to reason about and safer across threads.

---

### Q2. How does Kotlin's null safety work?

**Answer**

Kotlin's type system distinguishes nullable types (`String?`) from non-null types (`String`). The compiler won't let you assign `null` to a `String` or call a method on a `String?` until you handle the `null` case. You do that with a safe call (`name?.length`), the Elvis operator for a default (`name ?: "Guest"`), an `if (name != null)` check that smart casts, or `!!`, which asserts non-null and throws if you're wrong. Because these are compile-time checks, most `NullPointerException`s become compiler errors instead of crashes.

---

### Q3. What does a `data class` generate for you?

**Answer**

For the properties in its primary constructor, a `data class` generates `equals` and `hashCode` (comparing values), a readable `toString`, `componentN` functions for destructuring (`val (id, title) = lesson`), and `copy` for creating a modified copy. This removes the boilerplate that Java classes need for value objects. Data classes are best with `val` properties, because mutating a property used in `hashCode` breaks hash-based collections. Note that `copy` is shallow: nested objects are shared, not duplicated.

---

### Q4. What is the difference between `==` and `===` in Kotlin?

**Answer**

`==` checks structural equality: it calls `equals`, and handles `null` safely. `===` checks referential equality: whether both sides are the very same object. So two strings with the same characters are `==` but may not be `===`. This is the reverse of Java, where `==` on objects means identity, which is why Kotlin avoids Java's classic string-comparison bug.

---

### Q5. What is a coroutine, in simple terms?

**Answer**

A coroutine is a piece of work that can pause and resume later without blocking a thread. When it waits — for a network response or a timer — it suspends and frees its thread to do other work, then continues where it left off. That lets you write asynchronous code that reads top to bottom, like normal sequential code, instead of nesting callbacks. Coroutines are much cheaper than threads, so an app can run thousands of them.

---

## Intermediate

### Q1. What is a smart cast, and when doesn't it work?

**Answer**

A smart cast is the compiler automatically treating a variable as a more specific type after a check: after `if (x is String)` or `if (name != null)`, you can use `x` as a `String` or `name` as non-null without casting. It works only when the compiler can prove the value can't change between the check and the use: local `val`s, local `var`s not captured by a lambda that modifies them, and `val` properties without custom getters in the same module. It doesn't work for `var` properties, `open` or custom-getter properties, or properties from another module, because another thread or override could change the value. The fix is to copy into a local `val` (`val current = state`) or use `?.let`. Smart casts have no runtime cost beyond the original check.

---

### Q2. What is a sealed interface, and why is it useful with `when`?

**Answer**

A sealed interface (or class) restricts which types may implement it: all direct subtypes must be declared in the same module and package, so the compiler knows the complete list. A `when` expression over it is therefore checked for exhaustiveness without an `else`: if you add a new state, every `when` that doesn't handle it fails to compile. That's ideal for UI states and domain results such as `Idle`, `Processing`, `Success`, `Failed`, where forgetting a case means a blank screen or a wrong message. Each subtype can carry different data — `Failed(reason, retryable)` — and smart casts give access to it in each branch. Adding an `else` defeats the purpose.

---

### Q3. Explain `launch` vs `async`, and what dispatchers do.

**Answer**

Both start a coroutine in a scope. `launch` returns a `Job` and is for work whose result you don't need (fire-and-forget, though still owned by the scope). `async` returns a `Deferred<T>`, and `await()` suspends until the value is ready; it's used to run things in parallel and combine results. Exceptions in `launch` propagate to the parent immediately; in `async` they're also delivered when you call `await`. A dispatcher decides which thread(s) a coroutine runs on: `Dispatchers.Main` is Android's UI thread, `Dispatchers.IO` is a large pool for blocking I/O, and `Dispatchers.Default` is sized to CPU cores for computation. `withContext(Dispatchers.IO) { … }` switches for a block and returns, which is how you make a function main-safe.

---

### Q4. What is the difference between a cold `Flow` and a `StateFlow`?

**Answer**

A cold `Flow` built with `flow { }` does nothing until collected, and runs its producer code separately for each collector — collect it twice and a network-backed flow makes two requests. A `StateFlow` is hot: it always holds exactly one current value, exists independently of collectors, gives new collectors the latest value immediately, and conflates — fast updates may skip intermediate values. `StateFlow` is the standard container for UI state in a `ViewModel`, and `stateIn` converts a cold flow into one. For one-off events that must not be dropped or replayed, use `SharedFlow` or a `Channel` (or model the event as state).

---

### Q5. What are `in` and `out` in Kotlin generics, and what does `reified` do?

**Answer**

`out T` declares that a type only produces `T` (returns it), which makes it covariant: a `Source<CardPayment>` can be used as a `Source<Payment>`. `in T` declares that a type only consumes `T` (accepts it as input), which makes it contravariant: a `Sink<Payment>` can be used as a `Sink<CardPayment>`. Kotlin declares this once on the type, unlike Java's `? extends`/`? super` at every use; read-only `List<out E>` is covariant while `MutableList<E>` is invariant. Generics are erased at runtime, so normally you can't check `x is T`. A `reified` type parameter, allowed only in `inline` functions, keeps `T` available because the body is copied into each call site with the real type — that's how `filterIsInstance<String>()` works.

---

## Senior

### Q1. Explain structured concurrency and how cancellation propagates.

**Answer**

Structured concurrency means every coroutine runs inside a scope and has a parent, forming a tree. Three rules follow: a parent completes only after all its children; cancelling a parent cancels all its children; and when a child fails with an exception, it cancels its parent, which cancels the remaining siblings, and the exception propagates up. `coroutineScope { }` applies these rules locally — if one `async` fails, the others are cancelled and the error is rethrown — while `supervisorScope` and `SupervisorJob` stop child failures from cancelling siblings, which is why `viewModelScope` uses a `SupervisorJob`. Cancellation is cooperative: it's delivered as a `CancellationException` at suspension points, so CPU-bound loops must call `ensureActive()` or `yield()`. In production this guarantees that leaving a screen stops its network calls and that no work outlives its owner. You can inspect live coroutines with Android Studio's coroutine debugger and `kotlinx-coroutines-debug` dumps.

---

### Q2. Why is catching exceptions in coroutines dangerous, and how should you do it?

**Answer**

Coroutines are cancelled by throwing `CancellationException` from suspension points. A broad `catch (e: Exception)` or `runCatching { }` inside a coroutine catches that too, so a cancelled coroutine keeps running — a retry loop spins forever, a poller outlives its screen, or a cancelled request reports an error to the user. The rules: catch specific exception types (`IOException`, `HttpException`); if you must catch broadly, rethrow `CancellationException` first; and don't wrap suspend calls in `runCatching` unless you rethrow cancellation. For uncaught failures, install a `CoroutineExceptionHandler` on root scopes for logging, remembering it doesn't apply to `async` (whose exceptions surface at `await`). Detect problems with lint/detekt rules for broad catches in suspend functions, and look for unexpectedly long-running coroutines in coroutine dumps or traces.

---

### Q3. How do you expose UI state from a `ViewModel` with coroutines and Flow, and why?

**Answer**

Expose a single read-only `StateFlow<UiState>`, where `UiState` is an immutable data class (or sealed type) describing everything the screen renders. Build it by combining data sources — usually Room or repository `Flow`s plus small private `MutableStateFlow`s for things like `refreshing` — and convert with `stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), initial)`. The UI collects with `collectAsStateWithLifecycle` (Compose) or `repeatOnLifecycle(STARTED)` (Views), so collection stops in the background. Actions are functions on the `ViewModel` that launch in `viewModelScope`. This gives one source of truth, consistent snapshots, survival across rotation, automatic cancellation in `onCleared`, and easy testing with `runTest` and Turbine-style assertions. The 5-second timeout keeps upstream alive through configuration changes but stops work shortly after the user leaves. Watch recomposition counts in the Layout Inspector if state objects change too often.

---

### Q4. What are platform types, and how do you handle Java interop safely?

**Answer**

When Kotlin calls Java code without nullability annotations, it can't know whether a value may be `null`, so it uses a platform type, written `String!` in diagnostics. Kotlin lets you treat it as `String` or `String?`; if you choose non-null and the value is `null`, the generated check throws a `NullPointerException` at the assignment or later where it's used. Safe handling: annotate Java code (`@Nullable`/`@NonNull` from AndroidX or JetBrains, or package-level defaults), and at boundaries with unannotated libraries, immediately declare the Kotlin type explicitly — usually nullable — and validate (`requireNotNull(x) { "context" }`). Wrap unannotated legacy APIs in a small Kotlin adapter so platform types never spread through the codebase. Crash reports showing NPEs from `Intrinsics.checkNotNull…` in Kotlin code are the production signal that a platform type was assumed non-null.

---

### Q5. How do you design a Kotlin library API that Java callers can use comfortably?

**Answer**

Use `@JvmOverloads` for functions and constructors with default arguments, `@JvmStatic` on companion factory functions, `const val` or `@JvmField` for constants, and `@file:JvmName` to give top-level functions a sensible class name. Add `@Throws` to functions that throw exceptions Java callers should handle, because Kotlin has no checked exceptions. `suspend` functions and `Flow` are unusable from Java, so provide adapters: callback-based functions using `fun interface` listeners (so Java lambdas work) that return a cancellable handle, or `CompletableFuture`/`ListenableFuture` wrappers where the minimum API level allows. Avoid exposing Kotlin-specific types like `Result`, value classes or `Unit`-returning lambdas (Java sees `Function1<…, Unit>` and must `return Unit.INSTANCE`) in the Java surface. Verify with a Java sample module compiled in CI and a binary-compatibility validator, since adding a default parameter can change generated signatures.

---

## Staff Engineer

### Q1. Design the async API of a payments SDK used from Kotlin, Java, Flutter and React Native.

**Answer**

Build one Kotlin core with coroutines and expose layered facades. The core API: `suspend fun createPayment(request): PaymentResult` (sealed: `Captured`, `Declined`, `Unknown(reconcileKey)`), and `fun observeStatus(id): Flow<PaymentStatus>`, all main-safe, with an SDK-owned scope (`SupervisorJob`) for SDK-internal work and caller-owned scopes for caller work. The Java facade wraps each `suspend`/`Flow` API in `fun interface` callbacks returning a `Cancellable`, with documented callback threads (main by default). The Flutter plugin maps calls to `MethodChannel` and status flows to `EventChannel`, cancelling collection in `onCancel`; the React Native Turbo Module maps calls to Promises and status to event emitters, cancelling its scope in `invalidate()`. Cross-cutting: idempotency keys generated by the core, timeouts with `withTimeout`, retries only for network errors, and no swallowed cancellation. Budgets: SDK size after R8, cold-start cost (lazy initialization), main-thread time per call. SLOs: payment success rate, unknown-state rate and resolution time, crash-free sessions per SDK version. Observability: structured events with SDK version, wrapper type (native/Java/Flutter/RN) and latency histograms. Roll out with staged releases, sample apps per wrapper in CI, and an API-compatibility gate.

---

### Q2. Your team wants to share business logic between Android and iOS with Kotlin Multiplatform. How do you evaluate and roll it out?

**Answer**

Start from the problem: duplicated logic that drifts — validation, payment state machines, sync rules, networking models — not UI. Evaluate with a pilot: one self-contained module (for example, offline sync or pricing rules) shared behind a narrow API, with native UI on both sides. Measure iOS developer experience (build times, debugging, Swift API quality — sealed types and `Flow` need wrappers or tools such as SKIE), binary size added to the iOS app, runtime performance and memory with Kotlin/Native's GC, and CI cost. Define success criteria up front: defect parity or better, reduced duplicate bugs, iOS build-time increase under an agreed budget, and iOS engineers able to read and change the shared code. Organizationally, shared modules need joint Android–iOS ownership, code review from both, and Swift-facing API reviews. Roll out module by module behind the existing interfaces so each step is reversible, ship the shared code behind feature flags, and compare crash and correctness metrics per platform between old and shared implementations. Details in [Kotlin Multiplatform](../../04-mobile-platform/kotlin-multiplatform/README.md).

---

### Q3. A large app has frequent ANRs, leaks and "zombie" background work after migrating to coroutines. How do you diagnose and fix it platform-wide?

**Answer**

Diagnose with data: Play Console ANR clusters and their main-thread stacks, LeakCanary reports from internal builds, Perfetto/system traces for main-thread blocking, and coroutine dumps for long-lived coroutines. Typical root causes: blocking calls (disk, `runBlocking`, synchronous SDKs) on `Dispatchers.Main`; `GlobalScope` or ad-hoc `CoroutineScope()`s with no owner; broad `catch`/`runCatching` swallowing `CancellationException`; collecting flows in `lifecycleScope` without `repeatOnLifecycle`; and lambdas capturing `Activity`/`View` in long-lived scopes. Fix platform-wide: provide injected scopes and dispatchers (app scope, `viewModelScope`, test dispatchers) through DI; add lint/detekt rules banning `GlobalScope`, `runBlocking` in app code, and broad catches in suspend functions; make repositories main-safe; and standardize UI collection helpers. Enforce `StrictMode` in debug builds. Track ANR rate, leak counts per build and the number of active coroutines at screen exit as SLO-style metrics, gate releases on ANR regressions with staged rollouts, and publish per-team dashboards so fixes have owners.

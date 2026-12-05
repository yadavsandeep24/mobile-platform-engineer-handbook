# Dart — Interview Questions

## Beginner

1. What is the difference between `var`, `final` and `const` in Dart?
2. What does sound null safety mean?
3. What is the difference between `?.`, `??` and `!`?
4. What is a `Future`, and what do `async` and `await` do?
5. What is the difference between an `Exception` and an `Error` in Dart?

## Intermediate

1. Explain Dart's event loop, including the microtask queue and the event queue.
2. What are sealed classes and patterns, and why are they useful for UI state?
3. What is the difference between JIT and AOT compilation in Dart, and how does each relate to Flutter?
4. How do mixins work, and in what order are their methods called?
5. What is the difference between a `Future` and a `Stream`, and between single-subscription and broadcast streams?

## Senior

1. Why doesn't `async` keep the UI smooth during heavy work, and what do you use instead?
2. What can go wrong when passing a closure to `Isolate.run`?
3. How do you find and prevent memory leaks in a Dart or Flutter app?
4. When would you use `late`, and what are its risks?
5. Compare platform channels and FFI. When do you use each?

## Staff Engineer

1. How would you design the public Dart API of a payments SDK so it can evolve without breaking merchants?
2. How would you roll out stricter analysis options and async lints across a large Flutter monorepo?
3. Compare Dart isolates, Kotlin coroutines, Swift concurrency and JavaScript workers for a cross-platform team choosing a concurrency standard.

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between `var`, `final` and `const` in Dart?

**Answer**

`var` declares a variable whose type is inferred from its initializer and which can be reassigned later, but only with values of that same type. `final` declares a variable that can be assigned only once, but its value may be computed at runtime, such as `final now = DateTime.now()`. `const` declares a compile-time constant: its value must be known when the code is compiled, and identical `const` values are shared as one canonical object. In Flutter, `const` widgets are created once and reused across rebuilds, which saves work.

---

### Q2. What does sound null safety mean?

**Answer**

It means that types are non-nullable by default: a variable of type `String` can never hold `null`, and you must write `String?` to allow it. The compiler checks every use, so you can't call a method on a possibly-null value without handling the null case first. "Sound" means the guarantee holds at runtime too: if the type says non-null, the value really is non-null. This removes a whole class of null-pointer crashes before the app ships, and has been mandatory since Dart 3.

---

### Q3. What is the difference between `?.`, `??` and `!`?

**Answer**

`a?.b` accesses `b` only if `a` is not null; otherwise the whole expression is `null`. `a ?? b` returns `a` if it isn't null and `b` otherwise, so it supplies a default value. `a!` tells the compiler "this is not null" and converts `String?` to `String`; if `a` actually is null, it throws an error at runtime. The first two are safe; `!` moves the check from compile time to runtime and should be rare.

---

### Q4. What is a `Future`, and what do `async` and `await` do?

**Answer**

A `Future` represents a value, or an error, that will be available later, such as the result of a network call. Marking a function `async` makes it return a `Future`, and inside it `await` pauses the function until another future completes, without blocking the rest of the app. While it waits, the isolate keeps handling taps and drawing frames. When the awaited future completes, the function resumes where it left off.

---

### Q5. What is the difference between an `Exception` and an `Error` in Dart?

**Answer**

An `Exception` represents an expected failure the program should handle, such as a timeout, a bad input format or a declined payment. An `Error` represents a programming bug, such as passing an invalid argument (`ArgumentError`), reading past the end of a list (`RangeError`) or using an object in the wrong state (`StateError`). You catch specific exceptions with `on SomeException catch (e)` and recover. Errors should usually be fixed in the code rather than caught.

---

## Intermediate

### Q1. Explain Dart's event loop, including the microtask queue and the event queue.

**Answer**

Each isolate runs one thread of Dart code with an event loop and two queues. The event queue holds outside events: timers, I/O completions, taps, platform channel replies and frame callbacks. The microtask queue holds short internal follow-ups, such as resuming an `async` function after its future completes, or callbacks from `scheduleMicrotask`. After the current synchronous code finishes, the loop runs *all* microtasks before it takes the next event. So in `Timer.run(a); scheduleMicrotask(b);`, `b` runs before `a`. Mobile relevance: a long synchronous function or an endless chain of microtasks delays frames and taps, because nothing else on that isolate runs until it finishes. At 60 Hz the frame budget is about 16 ms.

---

### Q2. What are sealed classes and patterns, and why are they useful for UI state?

**Answer**

A `sealed` class (Dart 3) can only be subclassed in its own library, so the compiler knows every subtype. A `switch` over a sealed type is **exhaustive**: if a case is missing, it's a compile error. Patterns let a `switch` check a type and destructure its fields in one step, such as `QuizReady(:final questions)`. For UI state, this models `Loading`, `Ready(data)` and `Error(message)` so each state carries only the data it needs, and nobody can build a "loading with an error and data" combination. When someone adds a new state, every screen that renders the state fails to compile until it handles it. Cost: a switch is a sequence of type checks, effectively O(number of cases), which is trivial.

---

### Q3. What is the difference between JIT and AOT compilation in Dart, and how does each relate to Flutter?

**Answer**

JIT (just-in-time) compilation compiles code to machine code while the program runs. Dart uses it in debug builds on the Dart VM, which allows hot reload: the VM swaps in changed code while keeping the heap, so app state survives. AOT (ahead-of-time) compilation produces native ARM machine code at build time. Flutter release builds use it: startup is faster, there's no compiler in memory, unused code is tree-shaken, and it complies with iOS's ban on runtime code generation. The consequence: never judge performance in debug mode, because JIT plus assertions can be several times slower. Measure in profile or release mode.

---

### Q4. How do mixins work, and in what order are their methods called?

**Answer**

A mixin is a reusable set of members applied to a class with `with`, such as `class CheckoutScreen extends Screen with Analytics, Retry`. Dart **linearizes** the mixins: it builds a chain of superclasses in which `Analytics` is applied on top of `Screen`, then `Retry` on top of that. Calling `log` runs `Retry.log` first, and each `super.log` call moves one step down the chain: `Retry`, then `Analytics`, then `Screen`. `mixin Analytics on Screen` restricts the mixin to subclasses of `Screen`, which is what allows it to call `super.log`. Mixins add no runtime cost beyond normal method calls, because the chain is built at compile time.

---

### Q5. What is the difference between a `Future` and a `Stream`, and between single-subscription and broadcast streams?

**Answer**

A `Future` delivers one value or one error, once. A `Stream` delivers a sequence of values (and possibly errors) over time, then a done event, as with download progress, chat messages or AI tokens. A single-subscription stream allows exactly one listener and buffers events until it listens; HTTP response bodies and `async*` generators are like this. A broadcast stream allows many listeners and doesn't buffer, so events with no listener are lost; it suits app-wide events like connectivity changes. In both cases `listen` returns a `StreamSubscription` that must be cancelled, or the callback and everything it captures stays in memory.

---

## Senior

### Q1. Why doesn't `async` keep the UI smooth during heavy work, and what do you use instead?

**Answer**

`async` doesn't create a thread. It only lets a function pause at `await` while it waits for something else, such as the network, and resume later as a microtask on the **same** isolate. CPU work inside an `async` function, such as `jsonDecode` on a 6 MB string or resizing an image in Dart, still runs synchronously on the main isolate and blocks frames. For CPU work longer than about a frame, use `Isolate.run` (or Flutter's `compute`), which runs it in another isolate with its own heap and returns the result. For repeated work, keep a long-lived worker isolate and talk to it through ports, to avoid paying spawn cost each time. Measure first: Flutter DevTools' Performance view shows long frames on the UI thread, and the CPU profiler shows which Dart functions cause them. Remember that messages are copied, so very large inputs cost time to send. Sometimes the better fix is to stream-parse, paginate, or move the work to the server.

---

### Q2. What can go wrong when passing a closure to `Isolate.run`?

**Answer**

The closure, and everything it captures, is copied into the new isolate. Three things go wrong in practice. First, the closure can capture far more than intended. In the Dart VM, closures in one scope may share a single context object, so a closure that only uses `scores` can still drag in a `Completer`, `StreamSubscription` or socket captured by another closure in the same function. Sending then fails with "object is unsendable". Second, capturing `this` in a widget or controller copies the whole object graph reachable from it, which is slow and may also fail. Third, large captured data is copied, which costs time and memory proportional to its size. The fix is to call a top-level or static function from a small helper, such as `Future<int> sumInIsolate(List<int> xs) => Isolate.run(() => sum(xs));`, so the closure sees only its parameters. Remember too that mutations in the worker don't affect the main isolate: they happen to a copy.

---

### Q3. How do you find and prevent memory leaks in a Dart or Flutter app?

**Answer**

Dart uses a tracing garbage collector, so cycles aren't a problem. Leaks happen when a GC root still reaches an object that should be dead. Typical causes: an uncancelled `StreamSubscription` to a long-lived service, a `Timer.periodic` never cancelled, a listener added to a global `ChangeNotifier` and never removed, a static cache that grows forever, or a closure stored globally that captures a `BuildContext` or `State`. To find them, use Flutter DevTools' Memory view: take heap snapshots before and after opening and closing a screen many times, and look for `State` or controller instances whose count keeps rising, then follow their retaining path. Flutter's `leak_tracker` can report widgets that weren't disposed in tests. Prevention: own every resource (whoever calls `listen` cancels in `dispose`), enable the `cancel_subscriptions` and `close_sinks` lints, bound caches by size, and prefer framework helpers like `StreamBuilder` that manage subscriptions for you.

---

### Q4. When would you use `late`, and what are its risks?

**Answer**

`late` declares a non-nullable variable that's initialized after its declaration. It has two legitimate uses. One is a field that's guaranteed to be set before first use but can't be set in the constructor, such as an `AnimationController` created in `initState`. The other is **lazy initialization**: `late final x = expensive();` runs the initializer only on first read. The risk is that `late` turns a compile-time guarantee into a runtime check: reading it before assignment throws `LateInitializationError`, and assigning a `late final` twice throws too. Teams often add `late` just to silence the compiler, which hides real "might not be set yet" bugs, for example a field set in an async callback that may not have finished. Prefer a constructor parameter, a nullable type with explicit handling, or a sealed state class. In review, every `late` should come with a reason why it's always set before it's read.

---

### Q5. Compare platform channels and FFI. When do you use each?

**Answer**

Platform channels send a message (method name plus arguments encoded with `StandardMessageCodec`) from Dart to a handler written in Kotlin or Swift. The handler runs on the platform main thread, and the reply completes a Dart `Future`. They're asynchronous, can reach any platform or vendor API, and need code on both platforms. Each call pays for encoding, a thread hop and decoding. FFI (`dart:ffi`) calls C functions directly and synchronously from Dart, with no codec and no hop, using one binding for all platforms. But it reaches only C APIs, requires manual management of native memory, and blocks the calling isolate while the C code runs. Use channels (preferably generated with Pigeon for type safety) for OS services, payment SDKs and anything only available in Kotlin or Swift. Use FFI (with `ffigen`) for C or C++ libraries called frequently or needing synchronous results: crypto, codecs, tokenizers, SQLite. Profile with DevTools and the platform profilers (Android Studio Profiler, Instruments) to see the per-call overhead in real use.

---

## Staff Engineer

### Q1. How would you design the public Dart API of a payments SDK so it can evolve without breaking merchants?

**Answer**

Start by making the public surface small and deliberate. Export only an `api.dart` library, and keep everything else under `lib/src/`. Use class modifiers: `final class` for types merchants use but shouldn't subclass (the client, configuration), `interface class` or `abstract interface class` for types they may implement in tests, and `sealed` for result types like `PaymentResult` so `switch` is exhaustive. Be aware that adding a subtype to a public sealed class is itself a breaking change, because merchant switches stop compiling. Decide that policy explicitly: either treat new results as a major version, or include an `Unknown`/`Other` case from day one. Use extension types for identifiers (`IdempotencyKey`, `MerchantId`) so they can't be mixed up, and named parameters with defaults so new options can be added without breaking calls. Generate platform interop with Pigeon, and version it with the native SDKs. Follow semantic versioning strictly, run API-diff checks in CI, and set the minimum SDK constraint conservatively, since it decides which language features merchants need. Operationally, add structured errors with stable codes, and track SDK version adoption, crash-free sessions and error-code rates per version. Roll out through beta releases and staged pub.dev versions, with a deprecation window of at least one major version.

---

### Q2. How would you roll out stricter analysis options and async lints across a large Flutter monorepo?

**Answer**

Treat it as a migration with a budget, not a big-bang change. First measure: run `dart analyze` with the target settings (`strict-casts`, `strict-inference`, `strict-raw-types`, `unawaited_futures`, `discarded_futures`, `avoid_dynamic_calls`, `cancel_subscriptions`) on every package and record the count per package and per rule. Put a shared config in an internal lint package so every package includes it. Enable rules with zero or few violations everywhere immediately, and fix them with `dart fix --apply` where possible. For noisy rules, turn them on as warnings for new code first. CI fails if a package's violation count goes *up* (a ratchet), and owning teams burn down the backlog per package. Prioritize by risk: unawaited futures and dynamic calls in payment and auth code first, cosmetic rules last. Track signals that show the value: crash-free sessions, the number of unhandled async errors reported by crash tooling, and violation counts trending to zero. Communicate with examples of real incidents the rules would have prevented, and allow explicit, reviewed suppressions (`unawaited(...)` or an ignore comment with a reason) rather than blanket ignores.

---

### Q3. Compare Dart isolates, Kotlin coroutines, Swift concurrency and JavaScript workers for a cross-platform team choosing a concurrency standard.

**Answer**

They solve different problems, so a single standard is really a set of shared principles. **Dart** runs async I/O on one isolate's event loop, and CPU parallelism in isolates with separate heaps and copied messages: no data races, but copying costs and no shared caches. **Kotlin coroutines** are lightweight tasks on thread-pool dispatchers that share one heap, with structured concurrency (scopes cancel their children). They're fast for sharing data, but shared mutable state needs `Mutex`, atomics or confinement to a thread. **Swift concurrency** uses `async`/`await`, structured tasks and **actors** that serialize access to their state, with `Sendable` checking at compile time (stricter in Swift 6). **JavaScript** in React Native has one JS thread with an event loop; parallel work needs worklets or threads from libraries, or native modules, and passes copied messages, much like isolates. The shared standard I'd set: I/O is async and cancellable everywhere; anything over about a frame never runs on the UI thread or isolate; cancellation is tied to screen lifetime (`viewModelScope`, task cancellation, `dispose`, `useEffect` cleanup); and shared mutable state is avoided by default, using messages, actors or immutable snapshots. Make it observable with frame-time and jank metrics per platform, ANR and hang rates, and main-thread blocking traces. Roll it out as lint rules and review checklists per language.

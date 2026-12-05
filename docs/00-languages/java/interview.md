# Java — Interview Questions

## Beginner

1. What is the difference between a primitive type and a reference type in Java?
2. Why should you use `equals` instead of `==` to compare strings?
3. What is a `NullPointerException`, and why is it so common in Java code?
4. What is the difference between an interface and an abstract class?
5. What is the difference between checked and unchecked exceptions?

## Intermediate

1. How does Java code end up running on an Android device?
2. Why must you override `hashCode` when you override `equals`?
3. Explain generics invariance, type erasure and the PECS rule.
4. What is autoboxing, and what does it cost on mobile?
5. What are records and sealed interfaces, and can you use them on Android?

## Senior

1. How can a Java Android app leak an `Activity`, and how do you find and fix it?
2. Explain the Java Memory Model, `volatile` and happens-before.
3. How do you safely run background work in a Java Android codebase?
4. How do you decide which modern Java features and APIs are safe for your minimum API level?
5. How should a Java API be designed so Kotlin callers get correct types?

## Staff Engineer

1. Your SDK core is Java and integrated by thousands of merchants. Design a migration strategy to Kotlin.
2. Design the money and idempotency model for a payments SDK written in Java.
3. Crash reports show NPEs are the top crash cause across a large Java codebase. What is your plan?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between a primitive type and a reference type in Java?

**Answer**

A primitive type (`int`, `long`, `double`, `boolean` and four others) stores its value directly in the variable. A reference type (any class, interface, array or `String`) stores a reference — essentially an address — to an object on the heap, which the garbage collector manages. Primitives can't be `null` and can't be used as generic type arguments, so Java wraps them in classes like `Integer`. Copying a primitive copies the value; copying a reference makes two variables point at the same object.

---

### Q2. Why should you use `equals` instead of `==` to compare strings?

**Answer**

For reference types, `==` checks whether two variables point to the same object, not whether the objects contain the same characters. Two strings with identical text can be different objects — for example, one read from the network and one written in code — so `==` returns `false`. `equals` compares the content. The same applies to boxed numbers such as `Integer`, where `==` happens to work for small cached values and fails for larger ones.

---

### Q3. What is a `NullPointerException`, and why is it so common in Java code?

**Answer**

A `NullPointerException` is thrown when code calls a method or reads a field through a reference that is `null`. It's common because Java's type system doesn't record whether a reference may be `null`: `String name` can always be `null`, and the compiler doesn't warn you. Values from maps, databases, JSON and Android APIs are frequently `null`. Teams reduce NPEs with nullability annotations, `Optional` return values, checks at boundaries, or by moving code to Kotlin.

---

### Q4. What is the difference between an interface and an abstract class?

**Answer**

An interface is a contract: it lists methods that implementing classes must provide, and a class can implement many interfaces. An abstract class is a partial class: it can have fields, constructors and implemented methods, but a class can extend only one. Since Java 8, interfaces can also have `default` methods, but they still can't hold instance state. Use an interface for a capability ("can authorize payments") and an abstract class for shared implementation among closely related classes.

---

### Q5. What is the difference between checked and unchecked exceptions?

**Answer**

Checked exceptions, such as `IOException`, extend `Exception` and must be caught or declared with `throws`; the compiler enforces it. They represent expected failures like a network timeout. Unchecked exceptions extend `RuntimeException`, such as `NullPointerException` or `IllegalArgumentException`, and don't need to be declared; they usually signal bugs. `Error`s like `OutOfMemoryError` are also unchecked and shouldn't be caught.

---

## Intermediate

### Q1. How does Java code end up running on an Android device?

**Answer**

`javac` compiles `.java` files into JVM bytecode in `.class` files. The Android Gradle Plugin passes all app and library bytecode to D8 or R8, which desugar newer language features, shrink and optimize (R8), and convert everything to DEX bytecode. The DEX files go into the APK or app bundle. On the device, ART runs DEX using an interpreter, a JIT compiler that records which methods are hot, and an ahead-of-time compiler (`dex2oat`) that compiles hot methods to native code using profiles — including Baseline Profiles shipped with the app. Startup speed depends heavily on how much code is AOT-compiled.

---

### Q2. Why must you override `hashCode` when you override `equals`?

**Answer**

`HashMap` and `HashSet` first use `hashCode` to pick a bucket, then `equals` to compare within it. If two objects are equal but have different hash codes, they land in different buckets, so `map.get(equalKey)` looks in the wrong bucket and returns `null`, and a set can hold "duplicates". The contract is: equal objects must have equal hash codes (unequal objects may collide). The hash should be computed from the same fields as `equals`, and those fields shouldn't change while the object is a key. Records generate both correctly.

---

### Q3. Explain generics invariance, type erasure and the PECS rule.

**Answer**

Invariance means `List<CardPayment>` is not a subtype of `List<Payment>`; otherwise you could add a `UpiPayment` through the `List<Payment>` view and corrupt the card list. Erasure means type arguments exist only at compile time: at runtime both are a plain `List`, so you can't do `new T()` or `instanceof List<String>`. Wildcards restore flexibility: PECS — "Producer `extends`, Consumer `super`" — means use `List<? extends Payment>` when you only read `Payment`s and `List<? super CardPayment>` when you only add `CardPayment`s. `Collections.copy(List<? super T> dest, List<? extends T> src)` is the classic example.

---

### Q4. What is autoboxing, and what does it cost on mobile?

**Answer**

Autoboxing is the automatic conversion from a primitive to its wrapper (`int` → `Integer` via `Integer.valueOf`), and unboxing is the reverse. Each boxed value outside the small cache (−128 to 127 for `Integer`) is a separate heap object of roughly 16 bytes plus a reference, versus 4 bytes in an `int[]`. A `List<Integer>` of a million values therefore uses several times more memory, scatters data across the heap (poor cache locality) and creates GC work. On Android this matters in lists, analytics buffers and ML feature vectors; use primitive arrays, `SparseIntArray`, or primitive streams. Unboxing `null` also throws `NullPointerException`.

---

### Q5. What are records and sealed interfaces, and can you use them on Android?

**Answer**

A record (Java 16) is an immutable data class: `record Payment(String id, long amount)` generates a constructor, accessors, `equals`, `hashCode` and `toString`, and a compact constructor can validate. A sealed interface (Java 17) lists its permitted subtypes, so a switch over it can be exhaustive with no `default` — ideal for states like `Approved`/`Declined`. On Android, both depend on the toolchain: recent AGP/D8 versions desugar records and accept Java 17 sources, but you should verify with your AGP version and minimum API level; pattern matching for `switch` needs separate verification. Kotlin's `data class` and `sealed interface` give the same modelling on all Android versions.

---

## Senior

### Q1. How can a Java Android app leak an `Activity`, and how do you find and fix it?

**Answer**

A leak happens when something that lives longer than the `Activity` keeps a reference to it, so the GC can't free it after `onDestroy`. Common causes: a `static` field holding the `Activity`, a `View` or a `Context`; a non-static inner class or anonymous `Runnable` (which implicitly references the outer `Activity`) posted to a `Handler` with a delay or running on a background thread; listeners registered with a system service or singleton and never unregistered. Detect leaks with LeakCanary in debug builds, which dumps the heap and shows the reference chain, and with the Android Studio Memory Profiler's heap dump. Fix by using static nested classes or `WeakReference`, the application `Context` for long-lived objects, lifecycle-aware components (`LiveData.observe(owner, …)`, `ViewModel`), and unregistering in the matching lifecycle callback. Track retained-instance counts in CI with LeakCanary's instrumentation tests.

---

### Q2. Explain the Java Memory Model, `volatile` and happens-before.

**Answer**

The Java Memory Model defines when one thread's writes are guaranteed visible to another. Without synchronization, compilers and CPUs may reorder instructions and keep values in registers or caches, so a reader can see a stale flag or a partially constructed object. A happens-before edge guarantees that everything before the write is visible after the read: unlocking a monitor happens-before the next lock of it, a `volatile` write happens-before subsequent reads of that field, `Thread.start` happens-before the started thread's actions, and a thread's actions happen-before another thread's successful `join`. `volatile` gives visibility and ordering, not atomicity — `count++` on a `volatile` still races; use `AtomicInteger` or a lock. Classic bugs are double-checked locking without `volatile` and a "stop" flag that never stops a loop. Thread-safety bugs rarely show up in profilers; use code review, `@GuardedBy` annotations and stress tests.

---

### Q3. How do you safely run background work in a Java Android codebase?

**Answer**

Choose by lifetime. Work tied to a screen runs on an `ExecutorService` owned by a `ViewModel`, delivers results with `LiveData.postValue` or a main-thread `Handler`, and is shut down in `onCleared`. Work that must finish even if the app is killed, such as uploads or sync, goes to WorkManager with constraints and retries. Never block the main thread with disk or network: it causes jank and, after about 5 seconds, ANRs; `StrictMode` in debug builds flags accidental main-thread I/O. Size pools deliberately (I/O-bound vs CPU-bound), name threads for debugging, and don't create unbounded thread pools. Measure with Android Studio's CPU Profiler or system traces (Perfetto) to see main-thread blocking, and monitor ANR rates in Play Console. For new code, Kotlin coroutines with `viewModelScope` give the same structure with less code.

---

### Q4. How do you decide which modern Java features and APIs are safe for your minimum API level?

**Answer**

Separate syntax from library. Syntax features like `var`, switch expressions and text blocks are compiled away by `javac` and D8, so they work if your AGP supports the source level. Library APIs (`java.time`, `java.util.stream`, newer `Map`/`List` methods) must exist on the device: either the device's API level provides them or core library desugaring backports them — check the official desugaring API list. Some features, like virtual threads, aren't available on Android at all. Enforce this mechanically: Android Lint's `NewApi` check, CI builds at your minimum SDK, and running instrumented tests on an emulator at that level. A `NoSuchMethodError` or `NoClassDefFoundError` from old devices in crash reports is the production signal that something slipped through.

---

### Q5. How should a Java API be designed so Kotlin callers get correct types?

**Answer**

Annotate every public parameter, return value and field with nullability (`androidx.annotation.Nullable`/`NonNull` or JetBrains annotations), or mark whole packages non-null by default. Without annotations Kotlin sees platform types (`String!`), so null-safety is lost and NPEs move into Kotlin code. Prefer single-abstract-method interfaces for callbacks so Kotlin can pass lambdas, return immutable collections, avoid overloading that becomes ambiguous with lambdas, and avoid names that are Kotlin keywords (`in`, `object`, `when`), which force backticks. Use getter/setter naming so Kotlin sees properties. Verify by writing a small Kotlin sample against the API in CI, and use API-compatibility tooling (for example a binary-compatibility validator or Metalava) to catch breaking changes.

---

## Staff Engineer

### Q1. Your SDK core is Java and integrated by thousands of merchants. Design a migration strategy to Kotlin.

**Answer**

The constraint is binary and source compatibility for Java and Kotlin merchants, so the migration is invisible from outside. First, freeze the public API surface with an API-compatibility check in CI (a dumped API file reviewed on every change) and annotate all public Java types for nullability — this alone improves Kotlin integrations. Second, write all new modules in Kotlin with Java-friendly APIs (`@JvmOverloads`, `@JvmStatic`, `@JvmField` where appropriate, `@Throws` for checked-exception expectations, and callback interfaces alongside `suspend`/`Flow` APIs). Third, convert internal classes leaf-first, behind unchanged public signatures, with Java sample apps and contract tests running in CI. Budgets: SDK size delta (the Kotlin stdlib is usually already present, but measure the AAR and a sample app's APK after R8), method count and startup time. Roll out through staged releases with crash-free-session and integration-error SLOs per SDK version, and keep a deprecation window of several releases before removing anything Java-specific. Observability: SDK-reported version, exception types by version, and merchant-side build failures reported through support channels.

---

### Q2. Design the money and idempotency model for a payments SDK written in Java.

**Answer**

Represent money as an immutable value type: a `long` in minor units plus an ISO currency code, or `BigDecimal` with a currency-defined scale — never `double`. Validate in the constructor (non-negative where required, scale matches currency) and do all fee and split arithmetic with explicit rounding modes, recording the rounding policy. Every payment intent gets a client-generated idempotency key (a UUID) persisted before the first network call; retries with exponential backoff and jitter reuse that key, so a lost response never causes a double charge. The SDK treats a timeout as "unknown", not "failed", and reconciles by querying status with the same key. Server-side, the key maps to the stored result for a defined window. SLOs: duplicate-charge rate effectively zero, status-resolution latency, and retry success rate. Observability: attempt counts per payment, unknown-state durations and reconciliation outcomes. Roll out behind a flag, comparing duplicate and unknown-state rates between cohorts.

---

### Q3. Crash reports show NPEs are the top crash cause across a large Java codebase. What is your plan?

**Answer**

Treat it as a platform problem, not individual bugs. Measure first: group NPE crashes by top frame and module, and rank by affected users. Short term, fix the top clusters and add boundary validation (`Objects.requireNonNull` with messages) where data enters — network parsing, database reads, intent extras, Java APIs from the framework. Medium term, make nullability machine-checked: annotate public APIs, enable a nullness checker in CI (for example NullAway or the IDE's inspections as build errors) package by package, and default packages to non-null. Long term, migrate high-crash modules to Kotlin, where nullability is in the type system, starting with the data and parsing layers. Track the NPE crash rate per release and module as an SLO with a target, gate releases on regressions with staged rollouts, and report progress per team so ownership is clear.

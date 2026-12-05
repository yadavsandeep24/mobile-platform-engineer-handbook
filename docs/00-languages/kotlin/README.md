# Kotlin

> **Volume 0 – Languages**
>
> *"Everything Java can do, with the nulls caught by the compiler and the threads replaced by coroutines."*

---

## 1. Introduction

A student opens EduVerse on the bus. The home screen needs three things at once: their profile, today's timetable and new announcements.

The connection is slow. One request fails. The student rotates the phone, then switches to WhatsApp and back.

The app must load the three in parallel, show what arrived, cancel what's no longer needed, survive rotation, never update a destroyed screen, and never crash on a missing field.

In Java, that's executors, callbacks, `null` checks and lifecycle bookkeeping. In **Kotlin**, it's a few lines:

```kotlin
viewModelScope.launch {
    val profile = async { api.profile() }
    val timetable = async { api.timetable() }
    _state.value = HomeState(profile.await(), timetable.await())
}
```

**Kotlin** is a statically typed language from JetBrains that compiles to JVM bytecode (and, with Kotlin Multiplatform, to native code and JavaScript). It's 100% interoperable with Java, has **null safety** built into its type system, and replaces threads and callbacks with **coroutines**.

Since 2019, Android development has been **Kotlin-first**: new Jetpack libraries, Jetpack Compose and Google's samples are designed for Kotlin.

<!-- diagram: diagrams/01-kotlin-targets.mmd -->
```mermaid
flowchart TB
    S["Checkout.kt<br/>Kotlin source"] --> F["K2 compiler frontend<br/>parse · resolve · type-check"]
    F --> JVM["JVM backend<br/>.class bytecode"]
    F --> N["Kotlin/Native<br/>LLVM machine code"]
    F --> W["Kotlin/JS · Wasm"]
    JVM --> A["Android: D8/R8 → DEX → ART"]
    N --> I["iOS framework<br/>called from Swift"]
    W --> B["browser / web"]
```

> **Simplified model:** This chapter assumes you've read (or can skim) [Java](../java/README.md), because Kotlin runs on the same runtime: the same GC, threads, exceptions and bytecode. It focuses on what Kotlin adds and how that changes mobile code.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how Kotlin compiles for Android, the JVM and (via Kotlin Multiplatform) iOS.
* Use `val`/`var`, type inference, null safety, smart casts and the not-null assertion correctly.
* Model data with data classes, sealed interfaces, objects, enums and value classes.
* Use extension functions, scope functions, generics with `in`/`out`, and `reified`.
* Choose between lists and sequences, and between read-only and mutable collections.
* Handle errors with exceptions, `Result` and sealed results — without swallowing cancellation.
* Write coroutines with structured concurrency, dispatchers, cancellation and Flow.
* Design Kotlin APIs that Java, Dart, Swift and React Native callers can use.

---

## 2. Why Was Kotlin Invented?

### The Problem: Java Was Holding Teams Back

By 2010, JetBrains had millions of lines of Java in its IDEs. Java was stable but slow to evolve. Java 7 had no lambdas (they arrived in Java 8, in 2014), and the language kept its biggest problems:

* **`NullPointerException`** everywhere, because any reference may be `null`.
* **Boilerplate**: getters, setters, `equals`, `hashCode`, `toString`, builders.
* **Verbose concurrency**: threads, callbacks, futures.

Other JVM languages existed — Scala and Groovy — but Scala compiled slowly and was complex, and Groovy was dynamically typed. JetBrains wanted a pragmatic language with Java-level tooling, fast compilation and **seamless Java interop**, so teams could adopt it one file at a time.

### Why Android Adopted It

Android was stuck on an old subset of Java for years. Kotlin gave Android developers modern features without waiting for new devices, because it compiles to the same bytecode that runs on every Android version.

<!-- diagram: diagrams/02-history.mmd -->
```mermaid
flowchart TB
    A["2011 · JetBrains announces Kotlin<br/>a better language for the JVM"] --> B["2016 · Kotlin 1.0<br/>stable, full Java interop"]
    B --> C["2017 · Google I/O<br/>official Android language"]
    C --> D["2018 · coroutines stable<br/>Kotlin 1.3"]
    D --> E["2019 · Android goes Kotlin-first<br/>Jetpack APIs designed for Kotlin"]
    E --> F["2023 · Kotlin Multiplatform stable"]
    F --> G["2024 · Kotlin 2.0<br/>K2 compiler"]
```

| Java pain | Kotlin's answer |
| --------- | --------------- |
| Any reference may be `null` | `String` vs `String?` checked by the compiler |
| Boilerplate data classes | `data class` generates `equals`, `hashCode`, `toString`, `copy` |
| Callbacks and executors | Coroutines: sequential-looking async code |
| Utility classes (`StringUtils`) | Extension functions |
| Checked exceptions everywhere | No checked exceptions; `Result` and sealed types |
| Verbose lambdas (pre-Java 8) | First-class functions and trailing lambdas |

---

## 3. Problem Statement

> **How can a mobile team write concurrent, lifecycle-aware, null-safe code that runs on every Android version, interoperates with existing Java, and can share logic with iOS?**

### EduVerse

EduVerse loads lessons, syncs attendance offline, streams AI-tutor answers and plays video. Every one of those is asynchronous, must be cancellable, and must never touch a destroyed screen.

### PayFlow

PayFlow's SDK models payment states that must be handled exhaustively (no forgotten "pending" case), retries network calls idempotently, and must still be callable from merchants' Java code.

### Engineering Challenge

| Application | Kotlin feature | Why it matters |
| ----------- | -------------- | -------------- |
| Messaging App | Flow | Live message streams that stop when the screen closes |
| Video Streaming | Coroutines + cancellation | Stop downloading segments the user scrolled past |
| FinTech App | Sealed interfaces + value classes | Exhaustive payment states, type-safe money |
| EdTech App | Null safety | Optional fields in offline data can't crash the app |
| AI Assistant | Flow + `withTimeout` | Stream tokens, stop on cancel, enforce latency budgets |

Engineers must decide:

* Where can a value be missing, and who handles it?
* Which coroutine scope owns each piece of work?
* Cold `Flow` or hot `StateFlow`?
* How will Java and Swift callers see this API?

---

## 4. Internal Working

### 4.1 From Source to Running Code

1. You write `.kt` files. Unlike Java, a file can contain many classes and **top-level** functions.
2. **kotlinc** (the Kotlin compiler; the current generation is called **K2**) parses, resolves and type-checks the code once in a shared frontend.
3. The **JVM backend** emits ordinary `.class` files — the same format `javac` produces.
4. On Android, D8/R8 convert those classes to DEX and ART runs them, exactly as for Java ([Java §4](../java/README.md#4-internal-working)).
5. The **Kotlin standard library** (`kotlin-stdlib`) ships inside the app. R8 removes the parts you don't use.

There's no "Kotlin VM". At runtime, Kotlin code is JVM code.

### 4.2 What Kotlin Features Compile To

Most Kotlin conveniences are code the compiler writes for you:

<!-- diagram: diagrams/03-compiles-to.mmd -->
```mermaid
flowchart TB
    D["data class Lesson"] --> D1["equals · hashCode · toString<br/>copy · componentN"]
    D1 ~~~ E
    E["fun String.maskCard()"] --> E1["static maskCard(String)<br/>in a FileKt class"]
    E1 ~~~ N
    N["non-null param: String"] --> N1["Intrinsics null check<br/>at public entry"]
    N1 ~~~ C
    C["companion object"] --> C1["static Companion field<br/>holding a singleton"]
```

| Kotlin | Compiles to (roughly) |
| ------ | --------------------- |
| `val name: String` property | Private field + `getName()` (and `setName()` for `var`) |
| `data class` | `equals`, `hashCode`, `toString`, `copy`, `component1()`… |
| Top-level `fun` in `Pay.kt` | `public static` method in class `PayKt` |
| Extension `fun String.mask()` | Static method taking the receiver as its first parameter |
| Non-null parameter in a public function | A call to `Intrinsics.checkNotNullParameter` at entry |
| `object Analytics` | Class with a static `INSTANCE`, created when the class initializes |
| `companion object` | Nested class plus a static `Companion` field |
| `inline fun` | Body copied into each call site; lambda arguments aren't allocated |
| `suspend fun` | Function with an extra `Continuation` parameter, compiled to a state machine |

> **Clarification:** Null safety is enforced by the **compiler**, not the runtime. At public boundaries Kotlin adds cheap checks so that `null` from Java fails fast at the boundary rather than deep inside Kotlin code.

### 4.3 How Coroutines Work Underneath

A **coroutine** is a computation that can **suspend** — pause without blocking its thread — and resume later, possibly on another thread.

The compiler transforms each `suspend` function into a **state machine**. Local variables that must survive a suspension are stored in a **continuation** object on the heap. When the awaited result arrives, the coroutine library calls the continuation, which jumps to the next state.

<!-- diagram: diagrams/04-coroutine-state-machine.mmd -->
```mermaid
flowchart TB
    S0["state 0<br/>call loadProfile()"] -->|"suspends:<br/>save locals in continuation"| T["thread is free<br/>for other work"]
    T -->|"result ready:<br/>resume continuation"| S1["state 1<br/>call loadTimetable()"]
    S1 -->|"suspends again"| T2["thread is free"]
    T2 -->|"resume"| S2["state 2<br/>combine and return"]
```

That's why coroutines are cheap: a suspended coroutine is a small heap object, not a blocked thread with a stack of its own. You can have hundreds of thousands of them.

> **Note:** The language provides only `suspend` and continuations. `launch`, `async`, `Flow`, dispatchers and `delay` come from the **kotlinx.coroutines** library, which Android projects add as a dependency.

### 4.4 Tooling: Gradle, kotlinc and KSP

```kotlin
// app/build.gradle.kts (simplified)
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

kotlin {
    jvmToolchain(17)                 // JDK used to compile; also sets the JVM bytecode target
}

dependencies {
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
}
```

* **Gradle** with the Kotlin Gradle Plugin runs `kotlinc` and `javac` together, so Kotlin and Java files can reference each other in one module ([Java §4.4](../java/README.md#44-tooling-javac-gradle-d8-and-r8)).
* **KSP** (Kotlin Symbol Processing) is the Kotlin-native replacement for Java annotation processing (kapt). Room, Moshi and Hilt can generate code with it.
* For quick experiments, `kotlinc Hello.kt -include-runtime -d hello.jar && java -jar hello.jar` compiles and runs a file outside Android.

> **Note:** Version numbers above are examples. Use the versions your project's version catalog pins.

### 4.5 Kotlin Multiplatform in One Page

**Kotlin Multiplatform (KMP)** compiles shared Kotlin code for several targets. A typical mobile setup shares business logic — networking, validation, caching, payment state machines — while keeping native UI (or sharing UI with Compose Multiplatform).

* **`commonMain`** contains code that only uses multiplatform libraries.
* **`expect`** declares an API in common code; each platform provides an **`actual`** implementation.
* On iOS, Kotlin/Native compiles the shared code into a framework that Swift imports.

<!-- diagram: diagrams/05-kmp-expect-actual.mmd -->
```mermaid
flowchart TB
    C["commonMain<br/>expect fun deviceId(): String<br/>shared business logic"] --> A["androidMain<br/>actual fun deviceId()<br/>uses Android APIs"]
    C --> I["iosMain<br/>actual fun deviceId()<br/>uses Foundation / UIKit"]
    A --> AA["Android app<br/>Kotlin, JVM bytecode"]
    I --> IA["iOS app<br/>Swift calls the framework"]
```

```kotlin
// commonMain
expect fun platformName(): String

class Greeting {
    fun greet(): String = "Hello from ${platformName()}"
}

// androidMain
actual fun platformName(): String = "Android ${android.os.Build.VERSION.SDK_INT}"

// iosMain
actual fun platformName(): String =
    platform.UIKit.UIDevice.currentDevice.systemName() + " " +
        platform.UIKit.UIDevice.currentDevice.systemVersion
```

What happens internally:

* The compiler checks that every `expect` has a matching `actual` in each target.
* `androidMain` compiles to JVM bytecode; `iosMain` compiles with Kotlin/Native to machine code, with direct access to Apple frameworks through generated bindings (`platform.UIKit`).

The full story — module structure, Swift interop, memory model and trade-offs — is in [Kotlin Multiplatform](../../04-mobile-platform/kotlin-multiplatform/README.md).

---

## 5. Language Representation

### 5.1 `val`, `var` and Type Inference

* **`val`** declares a read-only reference (assigned once). **`var`** declares a mutable one. Prefer `val`.
* **Type inference**: the compiler works out the type from the right-hand side. Kotlin is still statically typed — the type is fixed at compile time.

```kotlin
val merchant = "chai-point"        // inferred String
var attempts = 0                   // inferred Int
val amountPaise: Long = 49_950     // explicit type; underscores for readability
attempts += 1
// merchant = "metro"              // compile error: val cannot be reassigned
```

> **Clarification:** `val` means the *reference* can't change, not that the object is immutable. `val cart = mutableListOf<String>()` can still have items added.

Kotlin has no primitive types in its syntax: `Int`, `Long`, `Double` are classes. The compiler uses JVM primitives (`int`, `long`) wherever it can and boxes only when needed — for nullable types (`Int?`) and generics (`List<Int>`).

### 5.2 Null Safety

In Kotlin, `String` can never be `null`; `String?` can. The compiler won't let you call `length` on a `String?` until you've handled the `null` case.

<!-- diagram: diagrams/06-null-operators.mmd -->
```mermaid
flowchart TB
    V["phone: String?"] --> SC["phone?.length<br/>Int? — null if phone is null"]
    V --> EL["phone ?: 'none'<br/>default when null"]
    V --> IF["if (phone != null)<br/>smart cast to String"]
    V --> BB["phone!!<br/>String, or throws NPE"]
    SC ~~~ EL
    IF ~~~ BB
```

| Operator | Meaning |
| -------- | ------- |
| `x?.foo()` | **Safe call**: call `foo` if `x` isn't null, otherwise the result is `null` |
| `x ?: y` | **Elvis**: use `x` if not null, otherwise `y` (which can be `return` or `throw`) |
| `if (x != null)` | **Smart cast**: inside the block, `x` is treated as non-null |
| `x?.let { … }` | Run the block only when `x` isn't null |
| `x!!` | **Not-null assertion**: "I promise it isn't null" — throws `NullPointerException` if it is |

```kotlin
data class Student(val name: String, val guardianPhone: String?)

/** Counts digits in the guardian's phone number, or 0 if there is no student or phone. */
fun guardianDigits(student: Student?): Int {
    val phone = student?.guardianPhone ?: return 0   // safe call + Elvis with early return
    return phone.count { it.isDigit() }              // phone is a non-null String here
}

fun main() {
    val asha = Student("Asha", "+91 98765 43210")
    val ravi = Student("Ravi", null)
    println(guardianDigits(asha))                    // 12
    println(guardianDigits(ravi))                    // 0
    println(guardianDigits(null))                    // 0
    println(ravi.guardianPhone?.length)              // null
    println(ravi.guardianPhone.orEmpty().length)     // 0

    val label = asha.guardianPhone?.let { "Call $it" } ?: "No guardian phone"
    println(label)                                   // Call +91 98765 43210

    try {
        println(ravi.guardianPhone!!.length)
    } catch (e: NullPointerException) {
        println("!! threw NullPointerException")     // !! threw NullPointerException
    }
}
```

What happens internally:

* `student?.guardianPhone ?: return 0` compiles to two ordinary `null` comparisons. There's no wrapper object like Java's `Optional`, so null safety costs nothing at runtime.
* After the Elvis, the compiler knows `phone` is a `String`, so `phone.count` needs no check.
* `!!` compiles to a null check that throws. Every `!!` in production code is a potential crash — treat it as a code-review flag.

> **Note:** Values coming from Java without nullability annotations are **platform types** (`String!`), where Kotlin can't help ([§10](#10-java-example-kotlin-and-java-interop)).

### 5.3 Classes: Data, Sealed, Object, Enum and Value Classes

| Kind | Use it for |
| ---- | ---------- |
| `class` | Behaviour and state. **Final by default**; mark `open` to allow subclassing |
| `data class` | Data holders: generated `equals`/`hashCode`/`toString`/`copy`/destructuring |
| `sealed interface` / `sealed class` | A closed set of states: `when` can be exhaustive |
| `object` | A singleton |
| `companion object` | Factory methods and constants tied to a class |
| `enum class` | A fixed set of constants with properties |
| `value class` | A type-safe wrapper with no allocation in most uses (`Paise`, `UserId`) |

```kotlin
@JvmInline
value class Paise(val value: Long) {
    init { require(value >= 0) { "amount must be non-negative" } }
    operator fun plus(other: Paise) = Paise(value + other.value)
    override fun toString() = "₹%d.%02d".format(value / 100, value % 100)
}

data class Lesson(val id: String, val title: String, val minutes: Int)

object Analytics {                                   // one instance, created on first use
    private val events = mutableListOf<String>()
    fun log(event: String) { events += event }
    fun count() = events.size
}

class QuizSession private constructor(val quizId: String, val questions: Int) {
    companion object {
        /** Factory: one question per five minutes of lesson. */
        fun forLesson(lesson: Lesson) = QuizSession("quiz-${lesson.id}", lesson.minutes / 5)
    }
}

enum class Plan(val monthly: Paise) { FREE(Paise(0)), PLUS(Paise(19_900)), PRO(Paise(49_900)) }

fun main() {
    val l1 = Lesson("ph-101", "Photosynthesis", 25)
    val l2 = l1.copy(title = "Photosynthesis (revised)")
    println(l1)                                      // Lesson(id=ph-101, title=Photosynthesis, minutes=25)
    println(l1 == l2)                                // false
    println(l1 == l2.copy(title = "Photosynthesis")) // true
    val (id, title) = l1                             // destructuring: component1(), component2()
    println("$id / $title")                          // ph-101 / Photosynthesis

    val quiz = QuizSession.forLesson(l1)
    println("${quiz.quizId} has ${quiz.questions} questions")  // quiz-ph-101 has 5 questions

    Analytics.log("lesson_open")
    Analytics.log("quiz_start")
    println(Analytics.count())                       // 2

    println(Plan.entries.map { "${it.name}=${it.monthly}" })   // [FREE=₹0.00, PLUS=₹199.00, PRO=₹499.00]
    println(Paise(49_950) + Paise(50))               // ₹500.00
}
```

What happens internally:

* `==` in Kotlin calls `equals` (structural equality). `===` checks identity. That fixes Java's most common string-comparison bug.
* `copy` creates a new object with some fields changed — the idiomatic way to "modify" immutable state.
* `Paise` is a **value class**: in most positions the compiler passes a raw `long`, so you get type safety (`Paise` can't be confused with a user ID) without an allocation. It's boxed when used as a nullable type, a generic argument, or through an interface.
* Classes are `final` unless marked `open`, which keeps hierarchies deliberate and lets the compiler optimize.

### 5.4 `when`, Sealed Types and Smart Casts

`when` is Kotlin's `switch`. Over a sealed type it's **exhaustive**: add a new state and every `when` that doesn't handle it stops compiling.

```kotlin
sealed interface PaymentState {
    data object Idle : PaymentState
    data class Processing(val paymentId: String) : PaymentState
    data class Success(val paymentId: String, val receipt: String) : PaymentState
    data class Failed(val reason: String, val retryable: Boolean) : PaymentState
}

fun render(state: PaymentState): String = when (state) {
    PaymentState.Idle -> "Pay now"
    is PaymentState.Processing -> "Processing ${state.paymentId}..."   // smart cast to Processing
    is PaymentState.Success -> "Paid: ${state.receipt}"
    is PaymentState.Failed -> if (state.retryable) "Retry (${state.reason})" else "Failed: ${state.reason}"
}

fun main() {
    listOf(
        PaymentState.Idle,
        PaymentState.Processing("pay_1"),
        PaymentState.Success("pay_1", "RCPT-77"),
        PaymentState.Failed("bank timeout", retryable = true),
    ).forEach { println(render(it)) }
}
```

Output:

```text
Pay now
Processing pay_1...
Paid: RCPT-77
Retry (bank timeout)
```

What happens internally:

* `is PaymentState.Processing` checks the type, and the compiler **smart casts** `state` inside that branch, so `state.paymentId` needs no cast.
* `data object` gives a singleton a readable `toString()` (`Idle`), useful in logs.
* No `else` branch is needed, and you shouldn't add one: an `else` would silently swallow future states.

### 5.5 Extension Functions and Scope Functions

An **extension function** adds a function to an existing type without inheriting from it. It's resolved at compile time and compiled to a static method, so it can't access private members.

**Scope functions** (`let`, `apply`, `also`, `run`, `with`) run a block with an object in scope:

| Function | Object inside block | Returns | Typical use |
| -------- | ------------------- | ------- | ----------- |
| `let` | `it` | Block result | Transform, or run only if non-null with `?.let` |
| `apply` | `this` | The object | Configure an object |
| `also` | `it` | The object | Side effects such as logging |
| `run` | `this` | Block result | Compute something from the object |
| `with(x)` | `this` | Block result | Group calls on one object |

```kotlin
/** Formats paise as rupees. Compiles to a static method taking the Long as a parameter. */
fun Long.asRupees(): String = "₹%d.%02d".format(this / 100, this % 100)

/** Masks all but the last four digits of a card number. */
fun String.maskCard(): String = "**** " + takeLast(4)

class ReceiptBuilder {
    var merchant = ""
    var amountPaise = 0L
    var note: String? = null
    fun build() = "$merchant: ${amountPaise.asRupees()}" + (note?.let { " ($it)" } ?: "")
}

fun main() {
    println(49_950L.asRupees())                              // ₹499.50
    println("4242424242424242".maskCard())                   // **** 4242

    val receipt = ReceiptBuilder().apply {                   // configure, returns the builder
        merchant = "chai-point"
        amountPaise = 4_000
    }.also { println("audit: building for ${it.merchant}") } // audit: building for chai-point
        .build()
    println(receipt)                                         // chai-point: ₹40.00

    val length = receipt.let { it.length }                   // transform
    println(length)                                          // 18
}
```

What happens internally:

* `49_950L.asRupees()` compiles to something like `PayKt.asRupees(49950L)` — no wrapper object.
* `let`, `apply` and `also` are `inline` functions, so the lambdas you pass are copied into the call site; there's no lambda allocation.

> **Clarification:** Scope functions are for readability. Long chains of nested `let`/`apply` make code harder to read than plain `if` statements — use them where they make intent clearer.

### 5.6 Generics and Variance

Kotlin generics work like Java's (and are erased at runtime too), with two improvements:

* **Declaration-site variance.** Instead of writing `? extends T` at every use, a type declares once that it only produces `T` (`out T`) or only consumes `T` (`in T`).
* **`reified` type parameters** in `inline` functions keep the type available at runtime.

<!-- diagram: diagrams/07-variance-in-out.mmd -->
```mermaid
flowchart TB
    O["Source&lt;out T&gt;<br/>T only returned"] --> O1["Source&lt;CardPayment&gt;<br/>is a Source&lt;Payment&gt;"]
    I["Sink&lt;in T&gt;<br/>T only accepted"] --> I1["Sink&lt;Payment&gt;<br/>is a Sink&lt;CardPayment&gt;"]
    O1 ~~~ L
    I1 ~~~ M
    L["List&lt;out E&gt;<br/>read-only"] --> L1["List&lt;CardPayment&gt;<br/>is a List&lt;Payment&gt;"]
    M["MutableList&lt;E&gt;<br/>invariant"] --> M1["no subtyping"]
```

```kotlin
interface Source<out T> { fun next(): T }        // producer: T only in "out" positions
interface Sink<in T> { fun put(item: T) }        // consumer: T only in "in" positions

open class Payment(val amountPaise: Long)
class CardPayment(amountPaise: Long, val last4: String) : Payment(amountPaise)

class CardFeed(private val cards: List<CardPayment>) : Source<CardPayment> {
    private var index = 0
    override fun next(): CardPayment = cards[index++ % cards.size]
}

class Ledger : Sink<Payment> {
    private val items = mutableListOf<Payment>()
    val total: Long get() = items.sumOf { it.amountPaise }
    override fun put(item: Payment) { items += item }
}

fun <T> pump(from: Source<T>, to: Sink<T>, times: Int) = repeat(times) { to.put(from.next()) }

/** reified: T is known at runtime because the body is inlined at each call site. */
inline fun <reified T> List<Any>.only(): List<T> = filterIsInstance<T>()

fun main() {
    val feed: Source<Payment> = CardFeed(listOf(CardPayment(100, "4242"), CardPayment(250, "1881")))
    val ledger = Ledger()
    val cardSink: Sink<CardPayment> = ledger         // a Sink<Payment> accepts CardPayments too
    pump(feed, ledger, 3)
    cardSink.put(CardPayment(50, "0005"))
    println(ledger.total)                            // 500

    val mixed: List<Any> = listOf(1, "UPI", 2.5, "CARD")
    println(mixed.only<String>())                    // [UPI, CARD]
}
```

What happens internally:

* `Source<CardPayment>` is assignable to `Source<Payment>` because `out` guarantees `Source` never accepts a `T` — it's **covariant**.
* `Sink<Payment>` is assignable to `Sink<CardPayment>` because `in` guarantees it never returns a `T` — it's **contravariant**.
* Kotlin's read-only `List<out E>` is covariant, so a `List<CardPayment>` is a `List<Payment>`. `MutableList<E>` is invariant, as Java's `List` is.
* `only<String>()` works because the inlined body contains the real type: `filterIsInstance<String>()` becomes an `instanceof String` check.

Compare with Java's use-site wildcards in [Java §5.4](../java/README.md#54-generics-erasure-and-variance).

### 5.7 Collections and Sequences

Kotlin splits every collection interface in two:

* **Read-only** — `List`, `Set`, `Map`: no mutating methods.
* **Mutable** — `MutableList`, `MutableSet`, `MutableMap`.

Underneath, they're the same Java classes (`ArrayList`, `LinkedHashMap`, …), so complexity is identical to [Java §7](../java/README.md#7-performance-and-time-complexity).

**Sequences** are lazy pipelines, like Java streams: each element flows through every step, and the pipeline can stop early.

<!-- diagram: diagrams/08-sequence-vs-list.mmd -->
```mermaid
flowchart TB
    subgraph L["List: eager"]
        L1["map all n<br/>new list"] --> L2["filter all n<br/>new list"] --> L3["first()"]
    end
    subgraph S["Sequence: lazy"]
        S1["element 1 → map → filter ✗"] --> S2["element 2 → map → filter ✗"] --> S3["... element k → filter ✓<br/>stop"]
    end
    L ~~~ S
```

```kotlin
fun main() {
    val methods: List<String> = listOf("UPI", "CARD", "WALLET", "CARD")
    println(methods.groupingBy { it }.eachCount())           // {UPI=1, CARD=2, WALLET=1}
    println(methods.associateWith { it.length })             // {UPI=3, CARD=4, WALLET=6}

    val cart = mutableListOf("notebook")
    val readOnly: List<String> = cart                        // a read-only *view*
    cart += "pen"
    println(readOnly)                                        // [notebook, pen]

    var mappedEager = 0
    val eager = (1..1_000_000).map { mappedEager++; it * 3 }.first { it % 7 == 0 }
    var mappedLazy = 0
    val lazy = (1..1_000_000).asSequence().map { mappedLazy++; it * 3 }.first { it % 7 == 0 }
    println("$eager $lazy")                                  // 21 21
    println("eager mapped $mappedEager, lazy mapped $mappedLazy") // eager mapped 1000000, lazy mapped 7
}
```

What happens internally:

* `listOf` and `mutableListOf` return Java collections; `List<String>` just hides mutating methods at compile time.
* **Read-only is not immutable**: `readOnly` sees the new item because it's the same object as `cart`. For true immutability, copy (`toList()`) or use a persistent-collections library.
* The eager version builds a million-element intermediate list before `first` runs. The sequence maps only 7 elements. For small collections (most UI lists), plain lists are faster because sequences add per-step overhead.

### 5.8 Errors: Exceptions and `Result`

Kotlin uses the JVM's exceptions but has **no checked exceptions**: the compiler never forces you to catch. Instead, idiomatic Kotlin uses:

* **`require` / `check` / `error`** for preconditions (`IllegalArgumentException` / `IllegalStateException`).
* **`Result<T>`** and `runCatching` for operations that may fail.
* **Sealed result types** when callers must handle specific failures.

```kotlin
import java.io.IOException

class InsufficientFunds(val shortfallPaise: Long) : Exception("short by $shortfallPaise paise")

/** Debits an account. Throws if the amount is invalid or larger than the balance. */
fun debit(balancePaise: Long, amountPaise: Long): Long {
    require(amountPaise > 0) { "amount must be positive" }
    if (amountPaise > balancePaise) throw InsufficientFunds(amountPaise - balancePaise)
    return balancePaise - amountPaise
}

fun fetchBalance(userId: String): Result<Long> = runCatching {
    if (userId == "offline") throw IOException("no network")
    50_000L
}

fun main() {
    println(debit(50_000, 20_000))                           // 30000
    try {
        debit(10_000, 15_000)
    } catch (e: InsufficientFunds) {
        println(e.message)                                   // short by 5000 paise
    }

    println(fetchBalance("riya").map { it / 100 }.getOrElse { -1 })   // 500
    val failed = fetchBalance("offline")
    println(failed.isFailure)                                // true
    println(failed.exceptionOrNull()?.message)               // no network
    println(failed.fold(onSuccess = { "₹${it / 100}" }, onFailure = { "Balance unavailable" })) // Balance unavailable
}
```

What happens internally:

* `runCatching` wraps the block in `try`/`catch (Throwable)` and returns `Result.success` or `Result.failure`.
* `Result` is a value class, so a successful `Result<Long>` adds little overhead.

> **Real hardware caveat — coroutines:** `runCatching` catches **everything**, including `CancellationException`, which coroutines use to stop. Catching it inside a coroutine can keep a cancelled coroutine running. In suspend code, catch specific exceptions, or rethrow `CancellationException` ([§9](#9-advantages-and-risks)).

### 5.9 Coroutines and Structured Concurrency

* **`suspend fun`** — a function that can pause without blocking its thread. It can only be called from another suspend function or a coroutine.
* **`launch`** — start a coroutine that returns a `Job` (fire-and-forget, no result).
* **`async`** — start a coroutine that returns a `Deferred<T>`; `await()` gets the result.
* **Dispatcher** — decides which thread(s) run it: `Dispatchers.Main` (Android UI thread), `Dispatchers.IO` (blocking I/O), `Dispatchers.Default` (CPU work).
* **`CoroutineScope`** — owns coroutines and cancels them together.

**Structured concurrency** means every coroutine has a parent scope:

* A parent doesn't complete until all its children complete.
* Cancelling a parent cancels all children.
* If a child fails, the parent cancels the other children and propagates the error.

<!-- diagram: diagrams/09-structured-concurrency.mmd -->
```mermaid
flowchart TB
    VM["viewModelScope<br/>cancelled in onCleared"] --> P["launch: loadHome"]
    P --> C1["async: profile"]
    P --> C2["async: timetable"]
    P --> C3["async: announcements"]
    C2 -.->|"throws"| X["parent cancels<br/>profile and announcements"]
    X -.-> E["exception reaches<br/>loadHome's caller"]
```

```kotlin
import kotlinx.coroutines.*

suspend fun loadProfile(): String { delay(100); return "Asha" }
suspend fun loadTimetable(): List<String> { delay(150); return listOf("Maths 9:00", "Physics 10:00") }

fun main() = runBlocking {
    val start = System.currentTimeMillis()
    val home = coroutineScope {
        val profile = async { loadProfile() }
        val timetable = async { loadTimetable() }
        "${profile.await()}: ${timetable.await()}"
    }
    println(home)                                                      // Asha: [Maths 9:00, Physics 10:00]
    println("parallel: ${System.currentTimeMillis() - start < 240}")   // parallel: true

    val download = launch {
        repeat(10) { chunk ->
            println("downloading chunk $chunk")
            delay(40)                                  // a suspension point: cancellation is checked here
        }
    }
    delay(100)
    download.cancelAndJoin()
    println("download cancelled: ${download.isCancelled}")             // download cancelled: true

    println(withTimeoutOrNull(50) { loadTimetable() })                 // null
    val onIo = withContext(Dispatchers.IO) { Thread.currentThread().name.startsWith("DefaultDispatcher") }
    println("ran on IO pool: $onIo")                                   // ran on IO pool: true
}
```

Output:

```text
Asha: [Maths 9:00, Physics 10:00]
parallel: true
downloading chunk 0
downloading chunk 1
downloading chunk 2
download cancelled: true
null
ran on IO pool: true
```

What happens internally:

* The two `async` children run concurrently on the single `runBlocking` thread: while one is suspended in `delay`, the other runs. Total time is ~150 ms, not ~250 ms.
* **Cancellation is cooperative.** `cancelAndJoin` marks the job cancelled; the next `delay` throws `CancellationException` inside the coroutine, which unwinds it. A tight CPU loop with no suspension points must check `isActive` or call `ensureActive()`.
* `withTimeoutOrNull` cancels the block after 50 ms and returns `null`.
* `withContext(Dispatchers.IO)` switches thread pools for a block and switches back afterwards — the standard way to call blocking APIs from a coroutine.

> **Note:** `runBlocking` blocks the current thread and is for `main` functions and tests only. On Android, use `viewModelScope`, `lifecycleScope` or an injected scope ([§12](#12-android-example)). Threads, races and locks are covered in [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md).

### 5.10 Flow, StateFlow and SharedFlow

A **`Flow<T>`** is an asynchronous stream of values — Kotlin's answer to RxJava observables and Dart's `Stream`.

* A plain `flow { }` is **cold**: its code runs separately for each collector, and only while it's collected.
* **`StateFlow<T>`** is **hot**: it always holds one current value, shares it with all collectors, and **conflates** — slow collectors see only the latest value. It's the standard holder of UI state.
* **`SharedFlow<T>`** is hot with no required current value — good for one-off events.

<!-- diagram: diagrams/10-flow-cold-hot.mmd -->
```mermaid
flowchart TB
    subgraph Cold["cold: flow builder"]
        F["flow - emit 3,2,1,0"] --> A1["collector A<br/>own run"]
        F --> B1["collector B<br/>own run"]
    end
    subgraph Hot["hot: MutableStateFlow"]
        S["value = 'processing'"] --> A2["collector A<br/>latest value"]
        S --> B2["collector B<br/>latest value"]
    end
    Cold ~~~ Hot
```

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*

fun quizTimer(seconds: Int): Flow<Int> = flow {
    for (s in seconds downTo 0) {
        emit(s)
        delay(10)
    }
}

fun main() = runBlocking {
    println(quizTimer(3).toList())                           // [3, 2, 1, 0]
    println(quizTimer(5).filter { it % 2 == 0 }.map { "T-$it" }.toList()) // [T-4, T-2, T-0]

    val state = MutableStateFlow("idle")
    val seen = mutableListOf<String>()
    val collector = launch { state.collect { seen += it } }
    delay(10)                                                // collector receives "idle"
    state.value = "processing"
    delay(10)
    state.value = "authorizing"                              // set twice with no suspension in between:
    state.value = "success"                                  // the collector only sees the latest
    delay(10)
    collector.cancel()
    println(seen)                                            // [idle, processing, success]
}
```

What happens internally:

* `quizTimer(3)` does nothing until `toList()` collects it; calling `quizTimer(3)` twice and collecting both would run two independent timers.
* `filter` and `map` on a `Flow` are lazy operators that build a new `Flow`; nothing runs until a terminal operator (`collect`, `toList`, `first`).
* `StateFlow` skipped `"authorizing"` because it holds only the latest value — exactly right for UI state, wrong for events that must each be handled.
* Cancelling the collector's coroutine stops collection; a cold upstream would be cancelled with it.

---

## 6. Step-by-Step Execution

Let's trace PayFlow's checkout, which runs a fraud check and a route lookup in parallel, and see what structured concurrency does when one fails.

<!-- diagram: diagrams/11-checkout-trace.mmd -->
```mermaid
sequenceDiagram
    participant S as checkout scope
    participant F as fraud
    participant R as route
    S->>F: async
    S->>R: async
    F-->>S: throws at 100 ms
    S->>R: cancel
    R-->>S: cancelled
    Note over S: rethrows to caller
```

```kotlin
import kotlinx.coroutines.*

class FraudCheckFailed(message: String) : Exception(message)

suspend fun fraudScore(amountPaise: Long): Int {
    delay(100)
    if (amountPaise > 10_000_000) throw FraudCheckFailed("amount too large to score")
    return 12
}

suspend fun pickRoute(method: String): String {
    try {
        delay(300)
        return "$method-primary"
    } catch (e: CancellationException) {
        println("  route lookup cancelled")
        throw e                                      // always rethrow cancellation
    }
}

suspend fun checkout(amountPaise: Long, method: String): String = coroutineScope {
    val score = async { fraudScore(amountPaise) }
    val route = async { pickRoute(method) }
    "approved via ${route.await()} (risk ${score.await()})"
}

fun main() = runBlocking {
    println(checkout(49_950, "upi"))
    try {
        println(checkout(500_000_000, "card"))
    } catch (e: FraudCheckFailed) {
        println("declined: ${e.message}")
    }
}
```

Output:

```text
approved via upi-primary (risk 12)
  route lookup cancelled
declined: amount too large to score
```

**Step 1:** `runBlocking` creates a coroutine on the main thread and calls `checkout(49_950, "upi")`.

**Step 2:** `coroutineScope` creates a child scope. `async { fraudScore }` and `async { pickRoute }` start two child coroutines. Neither blocks: each runs until its first `delay`, where it suspends and stores its state in a continuation.

**Step 3:** `route.await()` suspends `checkout` until the route is ready. At 100 ms the fraud check resumes and returns 12; at 300 ms the route returns `"upi-primary"`. `score.await()` returns immediately because it's already complete. The scope returns the string.

**Step 4:** The second call starts the same two children with ₹50,00,000 (500,000,000 paise).

**Step 5:** At 100 ms, `fraudScore` throws `FraudCheckFailed`. Its `async` child fails, and because it's a child of `coroutineScope`, the failure **cancels the scope**.

**Step 6:** Cancelling the scope cancels its other child. `pickRoute` is suspended in `delay(300)`, so `delay` throws `CancellationException`. The `catch` prints `route lookup cancelled` and rethrows, letting the coroutine finish as cancelled.

**Step 7:** Once every child has finished, `coroutineScope` rethrows the original `FraudCheckFailed` to its caller. No coroutine is left running in the background — the route lookup didn't keep a network connection open for 200 ms longer than needed.

**Step 8:** `main` catches `FraudCheckFailed` and prints the decline.

> **Note:** If you need children to fail independently (one failed widget shouldn't cancel the others), use `supervisorScope` or a `SupervisorJob`. `viewModelScope` uses a `SupervisorJob`, so one failed `launch` doesn't cancel the rest of the `ViewModel`'s work.

---

## 7. Performance and Time Complexity

Kotlin's collections are Java's collections, so their Big-O is identical ([Java §7](../java/README.md#7-performance-and-time-complexity)). What changes is the cost of Kotlin's abstractions:

| Feature | Runtime cost | Why |
| ------- | -----------: | --- |
| Null safety (`?.`, `?:`) | ~0 | Compiles to plain null comparisons |
| `inline` higher-order functions (`map`, `let`, `forEach`) | No lambda allocation | The lambda body is copied into the call site |
| Non-inline lambda that captures variables | One allocation per creation | A closure object holds the captured values |
| `List.map { }.filter { }` | O(n) time, O(n) extra space per step | Each step allocates a full intermediate list |
| `Sequence` pipeline | O(n) time, O(1) extra space; can stop early | Elements flow one at a time, but each step adds overhead |
| `List<Int>` | One boxed `Integer` per element | Generics erase to `Object`; use `IntArray` for large numeric data |
| `value class` | Usually no allocation | Passed as the underlying value; boxed in generic/nullable positions |
| Coroutine suspension | One continuation object per suspended call chain | State machine fields on the heap instead of a thread stack |

Why the asymptotics matter:

* `list.map {}.filter {}.take(10)` over n items does **O(n)** work even though you need 10. `asSequence()` stops once 10 pass the filter, so the work is proportional to how far it scans, not to n.
* `items.find { it.id == id }` inside a loop over m items is **O(n × m)**. Build `associateBy { it.id }` once — O(n) — then each lookup is O(1) average.
* `string +=` in a loop is O(n²) for the same reason as in Java; use `buildString { }`.

---

## 8. Memory and Space

The memory model is the JVM's: objects on the heap, a garbage collector, leaks when unwanted objects stay reachable. See [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) and [Java §8](../java/README.md#8-memory-and-space). Kotlin-specific points:

* **Coroutines are heap objects.** A suspended coroutine holds its continuation and every captured variable. A coroutine that never finishes keeps everything it references alive.
* **Scopes are the leak boundary.** `GlobalScope.launch { … }` has no owner and outlives screens; if it captures a `Fragment` or `View`, that screen leaks. Use `viewModelScope` (cancelled in `onCleared`) or `lifecycleScope` (cancelled on destroy).
* **Lambdas capture.** A lambda referencing `this` inside an `Activity` holds the `Activity`. Registering it with a longer-lived object leaks the screen, just as with Java anonymous classes.
* **`lateinit var`** avoids nullable fields but throws `UninitializedPropertyAccessException` if read too early; it doesn't save memory.
* **`by lazy`** allocates a small holder object and, by default, synchronizes the first access. Use `lazy(LazyThreadSafetyMode.NONE)` for values only touched on one thread.
* **Boxing**: `Int?`, `List<Int>` and generic `T` box; `IntArray` and non-null `Int` don't.

Profile with the Android Studio Memory Profiler and LeakCanary; coroutine debugging is supported in Android Studio's debugger (the Coroutines tab) when `kotlinx-coroutines-debug` information is available.

---

## 9. Advantages and Risks

### Advantages

* **Null safety** catches the most common Java crash at compile time.
* **Concise** — data classes, inference, extension functions and default arguments remove boilerplate.
* **Coroutines and Flow** make asynchronous code sequential, cancellable and lifecycle-aware.
* **Full Java interop** — adopt one file at a time; every Java library works.
* **Multiplatform** — share business logic with iOS and other targets.

### Risks and Interview Pitfalls

| Pitfall | What goes wrong | Fix |
| ------- | --------------- | --- |
| `!!` everywhere | Brings back NPE crashes | Model nullability properly; use `?:`, `requireNotNull` with a message |
| Platform types from Java | `null` slips into non-null Kotlin code | Annotate Java; declare `String?` at the boundary |
| `runCatching` / `catch (e: Exception)` in coroutines | Swallows `CancellationException`; cancelled work keeps running | Catch specific types, or rethrow `CancellationException` |
| `GlobalScope` | Work outlives screens; leaks; untestable | Lifecycle or injected scopes |
| Blocking calls on `Dispatchers.Main` | Jank and ANRs | `withContext(Dispatchers.IO)` |
| `data class` with `var` used as a `HashMap` key | Mutating it changes `hashCode`; entry is lost | Use `val` in keys |
| `StateFlow` for one-off events | Conflation drops events; replays on rotation | `SharedFlow`/`Channel`, or model events as state |
| Cold flow collected twice | Expensive work (network) runs twice | `stateIn` / `shareIn` |
| `lateinit` read before init | `UninitializedPropertyAccessException` | Constructor injection, `by lazy`, nullable type |
| `else` in a `when` over a sealed type | New states silently fall into `else` | Omit `else`; let the compiler enforce exhaustiveness |

---

## Part II — Platform Examples

Sections 10–15 compare Kotlin with, or connect it to, each platform language. Sections 16–18 show Kotlin code for each domain.

---

## 10. Java Example: Kotlin and Java Interop

Many PayFlow merchants call the SDK from Java. Kotlin features that Java doesn't have — default arguments, companion objects, top-level functions, `suspend` — need help to look natural from Java.

<!-- diagram: diagrams/12-kotlin-java-interop.mmd -->
```mermaid
flowchart TB
    K["Kotlin API"] --> O["default params<br/>@JvmOverloads"]
    K --> S["companion fun<br/>@JvmStatic"]
    K --> F["constants<br/>const / @JvmField"]
    O ~~~ T
    F ~~~ SU
    K --> T["throws IOException<br/>@Throws"]
    K --> SU["suspend fun<br/>callback adapter"]
```

```kotlin
// PayFlow.kt
@file:JvmName("PayFlowUtils")              // Java sees top-level functions in class PayFlowUtils

import kotlinx.coroutines.*
import java.io.IOException

/** A single-method interface Java callers can implement with a lambda. */
fun interface StatusListener {
    fun onStatus(status: String)
}

class PayFlowClient @JvmOverloads constructor(
    val merchantId: String,
    val timeoutMs: Long = 10_000,
    val sandbox: Boolean = false,
) {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    @JvmField val sdkVersion = "3.2.0"      // a public field instead of getSdkVersion()

    companion object {
        const val MAX_RETRIES = 3            // a static final constant
        @JvmStatic fun sandbox(merchantId: String) = PayFlowClient(merchantId, sandbox = true)
    }

    /** Kotlin callers: suspend API. */
    suspend fun status(paymentId: String): String {
        delay(50)
        return "CAPTURED"
    }

    /** Java callers: the same work as a callback. The returned Job can be cancelled. */
    fun statusAsync(paymentId: String, listener: StatusListener): Job =
        scope.launch { listener.onStatus(status(paymentId)) }

    /** @Throws makes Java treat this as a checked exception it must handle. */
    @Throws(IOException::class)
    fun refund(paymentId: String) {
        if (paymentId.isBlank()) throw IOException("blank payment id")
    }

    fun close() = scope.cancel()
}

@JvmName("formatPaise")
fun Long.toRupeeString(): String = "₹%d.%02d".format(this / 100, this % 100)
```

```java
// MerchantApp.java
import java.io.IOException;
import java.util.concurrent.CountDownLatch;

public class MerchantApp {
    public static void main(String[] args) throws InterruptedException {
        PayFlowClient live = new PayFlowClient("m_1");             // @JvmOverloads
        PayFlowClient test = PayFlowClient.sandbox("m_2");         // @JvmStatic
        System.out.println(live.getTimeoutMs() + " " + test.getSandbox() + " "
                + live.sdkVersion + " " + PayFlowClient.MAX_RETRIES); // 10000 true 3.2.0 3
        System.out.println(PayFlowUtils.formatPaise(49_950L));     // ₹499.50

        CountDownLatch done = new CountDownLatch(1);
        live.statusAsync("pay_1", status -> {                      // lambda → fun interface
            System.out.println("status " + status);                // status CAPTURED
            done.countDown();
        });
        done.await();

        try {
            live.refund("");
        } catch (IOException e) {                                  // required by @Throws
            System.out.println("refund failed: " + e.getMessage()); // refund failed: blank payment id
        }
        live.close();
        test.close();
    }
}
```

What happens internally:

* `@JvmOverloads` generates constructors for each trailing default: `(String)`, `(String, long)`, `(String, long, boolean)`.
* Without `@JvmStatic`, Java would write `PayFlowClient.Companion.sandbox("m_2")`.
* `const val` inlines the value and exposes a static final field; `@JvmField` exposes the property as a field with no getter.
* A `Boolean` property named `sandbox` gets the getter `getSandbox()`; only properties whose names start with `is` keep that name (`isSandbox()`).
* Java can't call `suspend fun status` sensibly — it would have to pass a `Continuation`. So SDKs add an adapter: a callback (as here), a `CompletableFuture` via `kotlinx.coroutines.future` (API 24+ on Android), or a cancellable handle.
* Kotlin has no checked exceptions; without `@Throws`, Java code couldn't write `catch (IOException e)` around `refund`, because javac would say the exception is never thrown.

The other direction — Java code as seen from Kotlin, platform types and nullability annotations — is in [Java §10](../java/README.md#10-kotlin-example-java-and-kotlin-interop).

---

## 11. Dart Example: Kotlin vs Dart

Kotlin and Dart are close relatives in spirit: both have sound null safety, sealed classes, `async` code and concise syntax. The biggest difference is the concurrency model.

| Topic | Kotlin | Dart |
| ----- | ------ | ---- |
| Null safety | `String?`, `?.`, `?:`, `!!` | `String?`, `?.`, `??`, `!` |
| Async value | `suspend fun` returning `T` | `Future<T>` with `async`/`await` |
| Async stream | `Flow<T>` (cold) / `StateFlow` (hot) | `Stream<T>` (single-subscription / broadcast) |
| Threads | Coroutines on thread pools with shared memory | One event loop per isolate; isolates share no memory |
| Cancellation | Structured: cancel the scope | Cancel a `StreamSubscription`; `Future`s can't be cancelled |
| Data classes | `data class` | Classes + code generation, or records for tuples |
| Closed hierarchies | `sealed interface` + `when` | `sealed class` + `switch` |
| Extension functions | `fun String.mask()` | `extension on String { … }` |

The same quiz timer as a Kotlin `Flow` ([§5.10](#510-flow-stateflow-and-sharedflow)) and a Dart `Stream`:

```dart
Stream<int> quizTimer(int seconds) async* {
  for (var s = seconds; s >= 0; s--) {
    yield s;
    await Future<void>.delayed(const Duration(milliseconds: 10));
  }
}

Future<void> main() async {
  print(await quizTimer(3).toList());                       // [3, 2, 1, 0]
  final labels =
      await quizTimer(5).where((s) => s.isEven).map((s) => 'T-$s').toList();
  print(labels);                                            // [T-4, T-2, T-0]
}
```

What happens internally:

* Dart's `async*` + `yield` is the twin of Kotlin's `flow { emit() }`: both are lazy and run only when listened to (a single-subscription `Stream` is cold like a `Flow`).
* Kotlin coroutines can run in parallel on several threads sharing objects, so shared mutable state still needs care. Dart code in one isolate is single-threaded, so there are no data races — but CPU-heavy work must move to another isolate to keep frames smooth.
* On Flutter's Android side, Kotlin plugins bridge the two ([§13](#13-flutter-example-a-kotlin-plugin)); code generators such as Pigeon produce type-safe Kotlin and Dart APIs for the channel.

---

## 12. Android Example

*Android-only: these snippets need the Android SDK, AndroidX and Jetpack Compose.*

The modern Android pattern: a `ViewModel` exposes immutable `StateFlow` UI state; Compose collects it lifecycle-aware; Room provides suspend and `Flow` APIs; WorkManager runs guaranteed background work.

<!-- diagram: diagrams/13-android-scopes.mmd -->
```mermaid
flowchart TB
    W["work to run"] --> Q{"how long<br/>must it live?"}
    Q -->|"while UI is visible"| L["lifecycleScope +<br/>repeatOnLifecycle"]
    Q -->|"across rotation,<br/>until screen closes"| V["viewModelScope"]
    Q -->|"must finish even if<br/>app is killed"| WM["WorkManager<br/>CoroutineWorker"]
    Q -->|"whole process"| AP["app-level scope<br/>injected, SupervisorJob"]
```

```kotlin
// Room DAO: suspend for one-shot calls, Flow for observable queries
@Dao
interface LessonDao {
    @Query("SELECT * FROM lesson WHERE day = :day ORDER BY startsAt")
    fun observeDay(day: String): Flow<List<LessonEntity>>

    @Upsert
    suspend fun upsertAll(lessons: List<LessonEntity>)
}

// UI state as one immutable value
data class TimetableUiState(
    val lessons: List<LessonEntity> = emptyList(),
    val refreshing: Boolean = false,
    val error: String? = null,
)

class TimetableViewModel(
    private val dao: LessonDao,
    private val api: TimetableApi,
) : ViewModel() {
    private val refreshing = MutableStateFlow(false)
    private val error = MutableStateFlow<String?>(null)

    val uiState: StateFlow<TimetableUiState> =
        combine(dao.observeDay("today"), refreshing, error) { lessons, isRefreshing, err ->
            TimetableUiState(lessons, isRefreshing, err)
        }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), TimetableUiState())

    fun refresh() {
        viewModelScope.launch {
            refreshing.value = true
            try {
                dao.upsertAll(api.today())              // Retrofit suspend fun; Room writes off the main thread
                error.value = null
            } catch (e: IOException) {
                error.value = "Offline — showing saved timetable"
            } finally {
                refreshing.value = false
            }
        }
    }
}

@Composable
fun TimetableScreen(viewModel: TimetableViewModel) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    LazyColumn {
        items(state.lessons, key = { it.id }) { lesson -> Text(lesson.title) }
    }
}

// Guaranteed work: sync attendance even if the app is closed
class AttendanceSyncWorker(context: Context, params: WorkerParameters) :
    CoroutineWorker(context, params) {
    override suspend fun doWork(): Result =
        try {
            AttendanceRepository.from(applicationContext).pushPending()
            Result.success()
        } catch (e: IOException) {
            Result.retry()                              // WorkManager retries with backoff
        }
}
```

What happens internally:

* The Room `Flow` re-emits whenever the `lesson` table changes, so after `upsertAll` the UI updates automatically — the database is the single source of truth (offline-first).
* `stateIn(…, WhileSubscribed(5_000), …)` turns the cold combined flow into a hot `StateFlow`. It stops upstream collection 5 seconds after the last collector leaves, which keeps it alive across rotation but stops work when the user leaves the screen.
* `collectAsStateWithLifecycle` collects only while the screen is at least `STARTED`, so a backgrounded app doesn't keep processing updates.
* `viewModelScope` is cancelled in `onCleared`; Room's suspend functions and Retrofit's suspend functions are main-safe — they move their blocking work off the main thread themselves.
* `catch (e: IOException)` catches only network errors, so `CancellationException` still propagates when the `ViewModel` is cleared.

More on processes, lifecycles and the main thread: [Android](../../04-mobile-platform/android/README.md).

---

## 13. Flutter Example: A Kotlin Plugin

*Android-only: this is the Android side of a Flutter plugin.*

The same PayFlow plugin as in [Java §13](../java/README.md#13-flutter-example-a-java-platform-channel), in Kotlin, adding an `EventChannel` that streams payment status from a `Flow`:

```kotlin
import io.flutter.embedding.engine.plugins.FlutterPlugin
import io.flutter.plugin.common.EventChannel
import io.flutter.plugin.common.MethodCall
import io.flutter.plugin.common.MethodChannel
import kotlinx.coroutines.*

class PayFlowPlugin : FlutterPlugin, MethodChannel.MethodCallHandler, EventChannel.StreamHandler {
    private lateinit var methods: MethodChannel
    private lateinit var events: EventChannel
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private var statusJob: Job? = null

    override fun onAttachedToEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        methods = MethodChannel(binding.binaryMessenger, "payflow/sdk").also { it.setMethodCallHandler(this) }
        events = EventChannel(binding.binaryMessenger, "payflow/status").also { it.setStreamHandler(this) }
    }

    override fun onMethodCall(call: MethodCall, result: MethodChannel.Result) {
        when (call.method) {
            "deviceRiskScore" -> scope.launch {
                val score = withContext(Dispatchers.Default) { DeviceSignals.computeRiskScore() }
                result.success(score)                        // back on the main thread
            }
            else -> result.notImplemented()
        }
    }

    override fun onListen(arguments: Any?, sink: EventChannel.EventSink) {
        val paymentId = arguments as? String
        if (paymentId == null) {
            sink.error("ARG", "paymentId required", null)
            return
        }
        statusJob = scope.launch {
            PayFlowStatus.observe(paymentId).collect { status -> sink.success(status.name) }
            sink.endOfStream()
        }
    }

    override fun onCancel(arguments: Any?) {
        statusJob?.cancel()                                  // Dart cancelled its subscription
    }

    override fun onDetachedFromEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        methods.setMethodCallHandler(null)
        events.setStreamHandler(null)
        scope.cancel()
    }
}
```

```dart
// Dart side
import 'dart:async';
import 'package:flutter/services.dart';

StreamSubscription<String> watchPayment(String paymentId) {
  return const EventChannel('payflow/status')
      .receiveBroadcastStream(paymentId)       // calls onListen on the Kotlin side
      .cast<String>()
      .listen((status) => print('status: $status'));
}

// Later, e.g. in a State's dispose(): subscription.cancel() — triggers onCancel in Kotlin.
```

What happens internally:

* `onListen` runs when the Dart side starts listening; the Kotlin `Flow` is collected in a coroutine and each value is sent through the sink.
* Cancelling the Dart `StreamSubscription` calls `onCancel`, which cancels the collecting coroutine — and therefore the upstream `Flow` (for example, a polling loop or a socket).
* `Dispatchers.Main.immediate` keeps sink calls on the platform main thread, which channel APIs require; heavy work is moved to `Dispatchers.Default` with `withContext`.

---

## 14. iOS Example: Kotlin vs Swift, and KMP

Kotlin and Swift are strikingly similar — both modern, null-safe languages of the 2010s:

| Kotlin | Swift | Difference to remember |
| ------ | ----- | ---------------------- |
| `String?`, `?.`, `?:`, `!!` | `String?`, `?.`, `??`, `!` | `if let` / `guard let` ≈ smart casts |
| `data class` (reference type) | `struct` (value type) | Swift structs are copied; Kotlin data classes are shared references |
| `sealed interface` + `when` | `enum` with associated values + `switch` | Both exhaustive |
| `interface` | `protocol` | Swift protocols can have associated types |
| Extension functions | Extensions | Swift extensions can also add protocol conformances |
| `suspend fun` + coroutines | `async` functions + `Task` | Both structured; Swift adds actors and compile-time data-race checks |
| `Flow` | `AsyncSequence` / Combine | |
| Garbage collection | ARC | Swift needs `weak` to break cycles; Kotlin's GC handles cycles |

The payment state from [§5.4](#54-when-sealed-types-and-smart-casts) in Swift:

```swift
enum PaymentState {
    case idle
    case processing(paymentId: String)
    case success(paymentId: String, receipt: String)
    case failed(reason: String, retryable: Bool)
}

func render(_ state: PaymentState) -> String {
    switch state {
    case .idle: return "Pay now"
    case .processing(let id): return "Processing \(id)..."
    case .success(_, let receipt): return "Paid: \(receipt)"
    case .failed(let reason, let retryable): return retryable ? "Retry (\(reason))" : "Failed: \(reason)"
    }
}

print(render(.failed(reason: "bank timeout", retryable: true)))   // Retry (bank timeout)
```

With **Kotlin Multiplatform**, the Kotlin version can be *shared* and called from Swift:

```swift
// iOS app — Shared is the framework built from the KMP module
import Shared

let repository = TimetableRepository()
let lessons = try await repository.today()   // a Kotlin suspend fun, called with async/await
```

What happens internally:

* Kotlin/Native exports `suspend` functions to Objective-C as functions with a completion handler, and Swift 5.5+ lets you call those with `await`.
* A Kotlin `sealed interface` appears in Swift as a class hierarchy, not a Swift `enum`, so Swift's `switch` can't check it for exhaustiveness without extra tooling. `Flow` also has no direct Swift equivalent; teams wrap it or use community tools such as SKIE or KMP-NativeCoroutines.
* Kotlin/Native objects on iOS are managed by Kotlin's own garbage collector, while Swift objects use ARC; references crossing the boundary are tracked by both.

More: [Kotlin Multiplatform](../../04-mobile-platform/kotlin-multiplatform/README.md) and [iOS](../../04-mobile-platform/ios/README.md).

---

## 15. React Native Example: A Kotlin Turbo Module

*Android-only: this is the Android side of a React Native native module.*

The same `PayFlowDevice` Turbo Module spec as in [Java §15](../java/README.md#15-react-native-example-a-java-native-module), implemented in Kotlin with coroutines:

```ts
// NativePayFlowDevice.ts — the spec Codegen reads
import type { TurboModule } from 'react-native';
import { TurboModuleRegistry } from 'react-native';

export interface Spec extends TurboModule {
  riskScore(merchantId: string): Promise<number>;
}

export default TurboModuleRegistry.getEnforcing<Spec>('PayFlowDevice');
```

```kotlin
// PayFlowDeviceModule.kt — extends the base class Codegen generated from the spec
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import kotlinx.coroutines.*

class PayFlowDeviceModule(context: ReactApplicationContext) : NativePayFlowDeviceSpec(context) {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    override fun getName() = NAME

    override fun riskScore(merchantId: String, promise: Promise) {
        scope.launch {
            try {
                promise.resolve(DeviceSignals.computeRiskScore(merchantId).toDouble())
            } catch (e: CancellationException) {
                throw e                                   // module torn down: don't reject
            } catch (e: Exception) {
                promise.reject("RISK_ERROR", e)
            }
        }
    }

    override fun invalidate() {                           // React instance is being destroyed
        scope.cancel()
        super.invalidate()
    }

    companion object {
        const val NAME = "PayFlowDevice"
    }
}
```

```tsx
// useRiskScore.ts
import { useEffect, useState } from 'react';
import PayFlowDevice from './NativePayFlowDevice';

export function useRiskScore(merchantId: string): number | null {
  const [score, setScore] = useState<number | null>(null);

  useEffect(() => {
    let active = true;
    PayFlowDevice.riskScore(merchantId)
      .then((s) => { if (active) setScore(s); })
      .catch(() => { if (active) setScore(null); });
    return () => {
      active = false;                         // cleanup: ignore late results after unmount
    };
  }, [merchantId]);

  return score;
}
```

What happens internally:

* The JS call goes through JSI to the generated C++ glue and into Kotlin. The `Promise` object lives on the JS heap (managed by Hermes); the coroutine and its scope live on the ART heap. Neither garbage collector can see the other's objects, so `invalidate()` must cancel native work explicitly.
* Each call launches a coroutine in the module's own scope, with a `SupervisorJob` so one failed call doesn't cancel others.
* The `active` flag is the JS-side mirror of structured cancellation: the native work may still finish, but its result is ignored once the component is gone.

More: [React Native](../../04-mobile-platform/react-native/README.md).

---

## 16. FinTech Example: Type-Safe Money and Idempotent Retries

```kotlin
import kotlinx.coroutines.*
import java.io.IOException
import java.util.UUID

@JvmInline
value class Paise(val value: Long) {
    init { require(value > 0) { "amount must be positive" } }
    override fun toString() = "₹%d.%02d".format(value / 100, value % 100)
}

sealed interface ChargeResult {
    data class Captured(val chargeId: String, val attempts: Int) : ChargeResult
    data class Declined(val reason: String) : ChargeResult
    data class Unknown(val idempotencyKey: String) : ChargeResult   // reconcile later — never assume failure
}

class DeclinedException(reason: String) : Exception(reason)

/** A fake bank: the first response is lost after the money has moved. */
class FlakyBank(private val limit: Paise) {
    private val chargesByKey = mutableMapOf<String, String>()
    var calls = 0
        private set

    suspend fun charge(idempotencyKey: String, amount: Paise): String {
        delay(20)                                                    // network latency
        calls++
        chargesByKey[idempotencyKey]?.let { return it }              // same key → same charge
        if (amount.value > limit.value) throw DeclinedException("over limit")
        val id = "ch_${chargesByKey.size + 1}"
        chargesByKey[idempotencyKey] = id
        if (calls == 1) throw IOException("response lost")
        return id
    }

    val chargeCount get() = chargesByKey.size
}

/** Retries IOExceptions with exponential backoff. Other exceptions, including cancellation, propagate. */
suspend fun <T> retryIo(times: Int, initialDelayMs: Long, block: suspend () -> T): T {
    var delayMs = initialDelayMs
    repeat(times - 1) { attempt ->
        try {
            return block()
        } catch (e: IOException) {
            println("attempt ${attempt + 1} failed (${e.message}); retrying in $delayMs ms")
            delay(delayMs)
            delayMs *= 2
        }
    }
    return block()
}

suspend fun pay(bank: FlakyBank, amount: Paise): ChargeResult {
    val key = UUID.randomUUID().toString()                           // one key per logical payment
    val callsBefore = bank.calls
    return try {
        val id = withTimeout(2_000) { retryIo(times = 3, initialDelayMs = 50) { bank.charge(key, amount) } }
        ChargeResult.Captured(id, bank.calls - callsBefore)
    } catch (e: DeclinedException) {
        ChargeResult.Declined(e.message ?: "declined")
    } catch (e: IOException) {
        ChargeResult.Unknown(key)
    } catch (e: TimeoutCancellationException) {
        ChargeResult.Unknown(key)
    }
}

fun main() = runBlocking {
    val bank = FlakyBank(limit = Paise(10_000_000))                  // ₹1,00,000
    for (amount in listOf(Paise(49_950), Paise(25_000_000))) {
        val message = when (val result = pay(bank, amount)) {
            is ChargeResult.Captured -> "$amount captured as ${result.chargeId} after ${result.attempts} calls"
            is ChargeResult.Declined -> "$amount declined: ${result.reason}"
            is ChargeResult.Unknown -> "$amount status unknown, reconcile ${result.idempotencyKey}"
        }
        println(message)
    }
    println("charges created: ${bank.chargeCount}")
}
```

Output:

```text
attempt 1 failed (response lost); retrying in 50 ms
₹499.50 captured as ch_1 after 2 calls
₹250000.00 declined: over limit
charges created: 1
```

What happens internally:

* `Paise` is a value class: it's passed as a `long` at runtime but can't be confused with any other `Long`, and its `init` block rejects non-positive amounts.
* The first charge creates `ch_1` on the "bank", then throws as if the mobile network dropped the response. `retryIo` waits 50 ms and retries **with the same idempotency key**, so the bank returns `ch_1` instead of charging twice.
* `DeclinedException` isn't an `IOException`, so it isn't retried — retrying a business decline is pointless and can trigger fraud rules.
* `withTimeout` bounds the whole operation. If it expires, the result is `Unknown`, not `Declined`: the money may have moved, so the app must reconcile with the key rather than tell the user the payment failed.
* `when` over the sealed `ChargeResult` is exhaustive, so adding a new outcome forces every screen to handle it.

---

## 17. EdTech Example: Offline Attendance Sync

EduVerse lets teachers mark attendance offline and syncs when the network returns. A `StateFlow` of connectivity drives the sync.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*

class AttendanceSync(private val online: StateFlow<Boolean>) {
    private val pending = ArrayDeque<String>()
    val uploaded = mutableListOf<String>()

    fun mark(record: String) { pending.addLast(record) }
    val pendingCount get() = pending.size

    /** Each time connectivity becomes true, drain the queue in order. */
    suspend fun run() {
        online.filter { it }.collect {
            while (pending.isNotEmpty() && online.value) {
                val record = pending.first()
                delay(10)                                  // upload
                uploaded += record
                pending.removeFirst()                      // remove only after success
                println("synced $record")
            }
        }
    }
}

fun main() = runBlocking {
    val online = MutableStateFlow(false)
    val sync = AttendanceSync(online)
    val worker = launch { sync.run() }

    sync.mark("asha:present")
    sync.mark("ravi:absent")
    delay(30)
    println("offline, pending = ${sync.pendingCount}")    // offline, pending = 2

    online.value = true
    delay(50)
    sync.mark("meera:present")
    online.value = false
    delay(10)
    online.value = true                                    // reconnect triggers another drain
    delay(50)

    worker.cancel()
    println("uploaded = ${sync.uploaded}")                // uploaded = [asha:present, ravi:absent, meera:present]
}
```

Output:

```text
offline, pending = 2
synced asha:present
synced ravi:absent
synced meera:present
uploaded = [asha:present, ravi:absent, meera:present]
```

What happens internally:

* `online.filter { it }` lets only `true` values through. Because `StateFlow` emits its current value on collection and then each change, the sync drains whenever the device comes online.
* Records are removed from the queue only after a successful upload, so an interrupted sync retries them — at-least-once delivery. The server must therefore deduplicate, typically with a record ID ([Offline Sync](../../08-system-design/offline-sync/README.md)).
* In a real app the queue lives in Room and the drain runs in a `CoroutineWorker` with a network constraint, so it survives process death.

---

## 18. AI Example: Streaming Tutor Answers

EduVerse's AI tutor streams its answer token by token. The student can tap "Stop", and the app enforces a latency budget.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*

/** Simulates a streaming model response. Cold: each collection starts a new "request". */
fun tutorAnswer(question: String): Flow<String> = flow {
    val tokens = listOf("Plants ", "use ", "sunlight ", "to ", "make ", "glucose", ".")
    for (token in tokens) {
        delay(40)                                          // time to the next token
        emit(token)
    }
}

fun main() = runBlocking {
    val full = StringBuilder()
    tutorAnswer("How do plants make food?").collect { full.append(it) }
    println(full)                                          // Plants use sunlight to make glucose.

    val partial = StringBuilder()
    val streaming = launch {
        tutorAnswer("How do plants make food?")
            .onCompletion { cause -> println("stream closed, cancelled = ${cause is CancellationException}") }
            .collect { partial.append(it) }
    }
    delay(100)                                             // the student taps "Stop"
    streaming.cancelAndJoin()
    println("shown: \"$partial\"")                         // shown: "Plants use "

    println(tutorAnswer("q").take(3).toList().joinToString(""))   // Plants use sunlight

    val answer = withTimeoutOrNull(150) { tutorAnswer("q").toList().joinToString("") }
    println(answer ?: "too slow, showing cached summary")  // too slow, showing cached summary
}
```

Output:

```text
Plants use sunlight to make glucose.
stream closed, cancelled = true
shown: "Plants use "
Plants use sunlight 
too slow, showing cached summary
```

What happens internally:

* Cancelling the collecting coroutine cancels the `flow` producer at its next `delay`, so a real implementation would close the HTTP stream and stop paying for tokens.
* `onCompletion` runs whether the flow finished normally, failed or was cancelled — the place to log metrics such as tokens received and time to first token.
* `take(3)` cancels the upstream after three tokens: a simple token budget.
* `withTimeoutOrNull` enforces an end-to-end latency budget and lets the UI fall back gracefully.

---

## 19. Company Lens

| Company | Hypothetical scenario |
| ------- | --------------------- |
| **Google** | If designing a Jetpack-style library, you would expose `suspend` functions and `Flow`, make them main-safe, and keep a Java-friendly surface where Java callers are expected. |
| **Stripe** | If designing a payments SDK in Kotlin, you would model outcomes as a sealed type that includes an "unknown, reconcile" state, so apps never show a false failure. |
| **Adyen** | If designing a drop-in checkout used from Java and Kotlin, you would add `@JvmOverloads` and `@JvmStatic` to builders and test the API from a Java sample app in CI. |
| **Razorpay** | If designing payment-status updates, you would expose a `Flow` that cancels with the merchant's scope, plus a callback adapter returning a cancellable handle. |
| **Physics Wallah** | If designing offline lecture downloads, you would run them in `CoroutineWorker`s with network constraints and cancel visible-screen work with `viewModelScope`. |
| **Teachmint** | If designing shared attendance logic for Android and iOS, you would put validation and sync in a Kotlin Multiplatform module and keep native UI. |

---

## 20. Architecture Insight

A Staff Engineer uses Kotlin's type system and coroutine structure to make **wrong code hard to write**: nulls are explicit, states are exhaustive, and every piece of async work has an owner.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Errors | Exceptions — concise, but invisible in signatures | Sealed results — explicit, more code |
| Async API | `suspend` + `Flow` — idiomatic for Kotlin | Callbacks — usable from Java, harder to cancel |
| State | One `StateFlow<UiState>` — consistent snapshots | Many flows — finer updates, risk of inconsistent combinations |
| Sharing | Kotlin Multiplatform — one implementation | Native per platform — idiomatic, duplicated |
| Abstractions | Extension/scope functions everywhere — terse | Plain code — more readable for newcomers |

How experienced teams apply this:

* **Ban `GlobalScope` and unexplained `!!`** with lint rules (detekt or custom lint).
* **Inject dispatchers and scopes**, so tests can use `runTest` and virtual time.
* **Model domain outcomes as sealed types**, and keep exceptions for unexpected failures.
* **Never swallow `CancellationException`** — review every broad `catch` in suspend code.
* **Design the Java and Swift view of public APIs deliberately**, and test it from those languages.

Experienced engineers ask:

> "Who owns this coroutine, and what cancels it?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's SDK needs to deliver live payment-status updates (`PENDING → AUTHORIZED → CAPTURED`, or `FAILED`) to merchant apps. Most merchants use Kotlin; a significant minority use Java.

**Should the team:**

* **Option A** — Expose only a listener interface (`addStatusListener` / `removeStatusListener`), which works the same from Java and Kotlin?
* **Option B** — Expose `fun observeStatus(paymentId: String): Flow<PaymentStatus>` as the primary API, plus a thin callback adapter for Java that returns a `Cancellable` handle?

<!-- diagram: diagrams/14-sdk-api-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow SDK:<br/>payment status updates"] --> A
    Start --> B
    subgraph A["Option A — listener callbacks only"]
        A1["works from Java"] --> A2["manual unregister<br/>leaks, threading bugs"]
    end
    subgraph B["Option B — Flow + callback adapter"]
        B1["Flow cancels with scope"] --> B2["adapter returns<br/>a Cancellable for Java"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is universal, but every merchant must remember to unregister. A forgotten `removeStatusListener` in an `Activity` leaks the screen and keeps polling the network. Threading is ambiguous (which thread calls the listener?), and Kotlin merchants have to wrap it in `callbackFlow` themselves.

Option B gives Kotlin merchants structured cancellation: `lifecycleScope.launch { sdk.observeStatus(id).collect { … } }` stops automatically when the screen goes away, and Flow operators (`first { it.isFinal }`, `timeout`) come for free. The Java adapter collects the same flow internally on a scope the SDK owns and returns a handle whose `cancel()` stops it, so Java merchants are no worse off than with listeners. There's one implementation to test, and both APIs share it.

Production Kotlin SDKs usually choose **Option B**: Kotlin-first primitives with a deliberately designed Java facade.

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

* Kotlin compiles to the same JVM bytecode as Java, so it shares the runtime, GC, threads and collections — and interoperates with Java fully.
* Null safety is in the type system: `String` vs `String?`, with `?.`, `?:`, smart casts — and `!!` as a crash risk.
* Data classes, sealed interfaces with exhaustive `when`, objects and value classes model domains precisely.
* `out`/`in` give declaration-site variance; `reified` keeps types at runtime in inline functions.
* Read-only collections aren't immutable; sequences are lazy and help for large or early-terminating pipelines.
* There are no checked exceptions; use `Result` or sealed results, and never swallow `CancellationException`.
* Coroutines with structured concurrency make async work cancellable and owned; `Flow` and `StateFlow` model streams and UI state.
* Kotlin Multiplatform shares Kotlin code with iOS through `expect`/`actual` and native frameworks.

**Next chapters:** [Swift](../swift/README.md) · [Kotlin Multiplatform](../../04-mobile-platform/kotlin-multiplatform/README.md) · [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md)

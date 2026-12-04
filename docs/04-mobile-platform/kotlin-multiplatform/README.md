# Kotlin Multiplatform

> **Volume 4 – Mobile Platform**
>
> *"Share the rules, not necessarily the screens."*

---

## 1. Introduction

PayFlow's checkout validates every payment before sending it: the UPI ID must look right, the amount must be positive, and it must be under the per-payment limit. Android and iOS each implemented these rules — in Kotlin and in Swift.

A merchant reports that iOS customers paying **₹19.99** are charged **₹19.98**.

The investigation finds the cause in one line of Swift:

* Android parsed the text `"19.99"` into integer paise: 19 × 100 + 99 = **1999**.
* iOS converted the text to a `Double` and multiplied by 100. In binary floating point, 19.99 × 100 is 1998.9999999999998, and converting to an integer truncates it to **1998**.

Both teams had read the same specification. Each wrote correct-looking code. Over two years of separate changes, the two implementations had drifted.

PayFlow's fix was not to make the iOS team more careful. It was to **write the rules once**. With **Kotlin Multiplatform (KMP)**, the validation, money parsing, idempotency keys and checkout logic live in one Kotlin module. Android uses it as a normal Kotlin library. iOS uses the same code compiled to native machine code and packaged as a framework. The screens stay native: Jetpack Compose on Android, SwiftUI on iOS.

This chapter explains how KMP works — source sets, `expect`/`actual`, the two compilers, Swift interop, memory management and distribution — and how to decide what to share.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    R["payment rules<br/>UPI ID · amount · limits"] --> A["Android · Kotlin<br/>parses text to paise"]
    R --> I["iOS · Swift<br/>Double × 100, truncated"]
    A --> OK["₹19.99 → 1999 paise"]
    I --> BUG["₹19.99 → 1998 paise"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what KMP shares and how it differs from Flutter and React Native.
* Organize code into `commonMain` and platform source sets.
* Use `expect` and `actual` to reach platform APIs from shared code.
* Explain how Kotlin compiles to JVM bytecode for Android and native code for iOS.
* Describe how Swift sees Kotlin APIs, and the interop rough edges.
* Explain how Kotlin/Native's garbage collector coexists with Swift's ARC.
* Plan an incremental KMP adoption with golden test vectors.

---

## 2. Why Was Kotlin Multiplatform Invented?

### The Problem: Business Logic Written Twice

Native apps give the best platform experience, but every rule — validation, pricing, sync, retries, caching — is written twice. Two implementations drift, as PayFlow found. Bugs are fixed on one platform and not the other.

### Earlier Answers

| Approach | Shares | Gives up |
| -------- | ------ | -------- |
| Two native apps | Nothing | Consistency, development speed |
| Web views | Everything (HTML) | Native feel and performance |
| Flutter / React Native | UI and logic | Native UI frameworks; adds a runtime and a new language for native teams |
| Shared C++ core | Logic | Developer ergonomics: C++ tooling, memory safety, hand-written bindings |
| **Kotlin Multiplatform** | Logic (and optionally UI) | Some Swift interop friction; iOS teams read Kotlin |

<!-- diagram: diagrams/02-sharing-spectrum.mmd -->
```mermaid
flowchart TB
    N["share nothing<br/>two native apps"] --> L["share logic · KMP<br/>native UI on each side"]
    L --> U["share logic + UI<br/>Compose Multiplatform"]
    U ~~~ F["share everything<br/>Flutter · React Native"]
```

### Kotlin's Path to Multiplatform

* **Kotlin** (JetBrains, 1.0 in 2016) became Google's preferred Android language in 2019.
* **Kotlin/Native** (first announced in 2017) compiles Kotlin to native binaries through LLVM, the compiler infrastructure behind Clang and Swift — so Kotlin could run on iOS without a virtual machine.
* **Kotlin Multiplatform** became stable in November 2023 (Kotlin 1.9.20). Google announced official support for using KMP to share business logic in 2024, and several Jetpack libraries — including Room, DataStore and Lifecycle — now support it.
* **Compose Multiplatform**, JetBrains' port of Jetpack Compose to iOS and desktop, adds optional shared UI. Its iOS support became stable in 2025.

> **Clarification:** KMP is not a UI framework. Its default use is **shared logic with native UI**. Shared UI with Compose Multiplatform is a separate, optional choice.

---

## 3. Problem Statement

> **How can Android and iOS apps share business logic — with one implementation, one test suite and native performance — while each keeps its native UI and platform integrations?**

### EduVerse

Quiz scoring, the timetable model, offline sync and the API client are the same on both platforms. The lesson player, downloads and widgets are deeply platform-specific.

### PayFlow

Payment validation, money parsing, idempotency keys, retry policy and the checkout state machine must behave **identically** on Android and iOS. Card entry, UPI intents and secure key storage stay native.

### Engineering Challenge

| Application     | Good to share | Keep native |
| --------------- | ------------- | ----------- |
| Messaging App | Message models, sync, encryption protocol | Notifications, UI |
| Video Streaming | Catalogue, entitlement rules, analytics | Player, DRM |
| FinTech App | Validation, money math, checkout state machine | Card entry, Keystore / Keychain |
| EdTech App | Scoring, sync, API client, caching | Downloads, lesson player |
| AI Assistant | Prompt building, tokenization, conversation state | Model runtime bindings, UI |

Engineers must decide:

* Which layers to share, and in what order?
* How shared code reaches platform APIs?
* How the iOS team consumes, debugs and reviews Kotlin code?
* How the shared module is built, versioned and delivered to Xcode?

---

## 4. Internal Working

### Source Sets

A KMP module is organized into **source sets**: folders of code compiled for particular targets.

<!-- diagram: diagrams/03-source-sets.mmd -->
```mermaid
flowchart TB
    C["commonMain<br/>pure Kotlin · coroutines<br/>serialization · Ktor"] --> A["androidMain<br/>Android SDK · JVM"]
    C --> I["iosMain<br/>Foundation · UIKit<br/>via cinterop"]
    I --> IA["iosArm64"]
    I --> IS["iosSimulatorArm64"]
```

| Source set | Can use | Compiled for |
| ---------- | ------- | ------------ |
| `commonMain` | Kotlin standard library and multiplatform libraries (kotlinx.coroutines, kotlinx.serialization, Ktor, SQLDelight) | Every target |
| `androidMain` | Everything above plus the Android SDK and JVM libraries | Android |
| `iosMain` | Everything above plus Apple frameworks (Foundation, UIKit, Security) through Kotlin's Objective-C interop | All iOS targets |
| `iosArm64Main`, `iosSimulatorArm64Main` … | Target-specific code (rarely needed) | One iOS architecture |
| `commonTest` | Test code that runs on every target | Every target |

Code in `commonMain` can't call `java.util.UUID` or `NSUUID` — neither exists on every platform. That's what `expect`/`actual` is for.

### expect and actual

Common code **declares** what it needs with `expect`. Each platform source set **provides** it with `actual`.

<!-- diagram: diagrams/05-expect-actual.mmd -->
```mermaid
flowchart TB
    E["commonMain<br/>expect fun newIdempotencyKey"] --> A["androidMain<br/>actual · UUID.randomUUID"]
    E --> I["iosMain<br/>actual · NSUUID"]
    A --> U["shared code calls it<br/>without knowing the platform"]
    I --> U
```

```kotlin
// commonMain
expect fun newIdempotencyKey(): String

// androidMain
actual fun newIdempotencyKey(): String = java.util.UUID.randomUUID().toString()

// iosMain
actual fun newIdempotencyKey(): String = platform.Foundation.NSUUID().UUIDString()
```

The compiler checks that every `expect` has an `actual` on every target. Prefer **interfaces with platform implementations injected** for anything bigger than a function or two — they're easier to fake in tests.

### Two Compilers, One Source

<!-- diagram: diagrams/04-compilation.mmd -->
```mermaid
flowchart TB
    SRC["commonMain + androidMain"] --> JVM["Kotlin/JVM<br/>bytecode → D8 → DEX"]
    SRC2["commonMain + iosMain"] --> KN["Kotlin/Native<br/>IR → LLVM → ARM64"]
    JVM --> AAR["AAR / module<br/>in the Android app"]
    KN --> FW["framework + ObjC header<br/>in the iOS app"]
```

| Target | Compiler | Output | Runtime |
| ------ | -------- | ------ | ------- |
| Android | Kotlin/JVM | JVM bytecode → DEX | ART, like any Kotlin code |
| iOS | Kotlin/Native | ARM64 machine code via LLVM, packaged as a framework with an Objective-C header | A small Kotlin/Native runtime with its own garbage collector |

On Android, the shared module is just another Kotlin library — no bridge, no overhead. On iOS, Swift calls Kotlin through the generated Objective-C interface, and both run as native code in the same process.

### How Swift Sees Kotlin

Kotlin/Native exports an **Objective-C header**, which Swift imports. Objective-C is less expressive than Kotlin, so some features arrive simplified.

<!-- diagram: diagrams/06-swift-interop.mmd -->
```mermaid
flowchart TB
    K["Kotlin API<br/>sealed interface · suspend fun<br/>Flow · generics"] --> H["Objective-C header<br/>classes · protocols<br/>completion handlers"]
    H --> S["Swift view<br/>class hierarchy · async throws<br/>Flow needs a wrapper"]
```

| Kotlin | Swift sees | Notes |
| ------ | ---------- | ----- |
| `class`, `interface` | class, protocol | Names may get a module prefix |
| `Int`, `Long`, `Boolean` | `Int32`, `Int64`, `Bool` | Kotlin `Int` is 32-bit |
| `String`, `List`, `Map` | `String`, `[T]`, `[K: V]` | Bridged (may copy) |
| Default arguments | Not available — pass every argument | Tools like SKIE can generate overloads |
| `sealed interface` | Protocol plus subclasses | `switch` needs a `default`, unless SKIE generates enums |
| `object` / `data object` | Class with a `shared` instance | |
| `suspend fun` | `async throws` function (via a completion handler) | Only `CancellationException` and `@Throws`-declared exceptions propagate; others crash |
| `Flow<T>` | An interface with no native Swift iteration | Wrap it (SKIE, KMP-NativeCoroutines) as an `AsyncSequence` |
| Generics on functions | Erased | Class generics are partially kept |
| Top-level functions | Static methods on a `FileNameKt` class | e.g. `IdsKt.newIdempotencyKey()` |

> **Note:** JetBrains is developing **Swift export**, which generates Swift-native APIs directly instead of going through Objective-C. Until it's stable, many teams use the open-source **SKIE** plugin to improve sealed classes, default arguments, enums and Flows on the Swift side.

### Memory: A Tracing GC Meets ARC

<!-- diagram: diagrams/07-memory.mmd -->
```mermaid
flowchart TB
    SW["Swift object · ARC"] -->|"strong ref"| KO["Kotlin object<br/>in K/N heap"]
    KO --> GC["K/N tracing GC<br/>collects cycles"]
    SW -.->|"ref released"| FREE["Kotlin object collectable<br/>at next GC"]
```

* Kotlin objects on iOS live in the **Kotlin/Native heap**, managed by a **tracing garbage collector** (the default memory manager since Kotlin 1.7.20). Like the JVM's GC, it collects cycles.
* When Swift holds a Kotlin object, it's an ARC reference that keeps the object alive. When Swift releases it, the object becomes collectable at the next GC.
* Kotlin objects can be shared freely between threads; the old "freezing" rules of the original Kotlin/Native memory model are gone.

> **Real hardware caveat:** A cycle that crosses the boundary — a Swift object holding a Kotlin object whose callback strongly captures the Swift object — can't be collected by either system. Use `[weak self]` in Swift closures passed to Kotlin, exactly as in the [iOS chapter](../ios/README.md#retain-cycles).

### Threads and Coroutines

* Shared code uses **kotlinx.coroutines**. `Dispatchers.Main` maps to the Android main thread and to the iOS main queue.
* Calling a `suspend` function from Swift runs it under Swift's `async` machinery; the completion arrives on the main thread by default.
* Long work in shared code should use `Dispatchers.Default` or `Dispatchers.IO` (available on Kotlin/Native too), just like on Android.

### Distribution to iOS

<!-- diagram: diagrams/09-distribution.mmd -->
```mermaid
flowchart TB
    G["Gradle builds<br/>iosArm64 + simulator"] --> X["XCFramework<br/>PayFlowShared"]
    X --> SPM["Swift Package<br/>binary target"]
    X --> POD["CocoaPods"]
    SPM --> APP["Xcode app imports<br/>PayFlowShared"]
    POD --> APP
```

| Method | How | Good for |
| ------ | --- | -------- |
| Direct integration | An Xcode build phase runs Gradle to build the framework | One repository, mobile engineers on both platforms |
| Swift Package Manager | Publish an XCFramework as a binary target | Separate iOS repository; iOS engineers never run Gradle |
| CocoaPods | Gradle plugin generates a podspec | Existing CocoaPods projects |

Export **one umbrella framework** per app. Each Kotlin/Native framework embeds its own runtime and standard library, and types from two separate frameworks aren't compatible with each other.

---

## 5. Shared Module Representation

### What Goes Where

<!-- diagram: diagrams/08-layers.mmd -->
```mermaid
flowchart TB
    UIA["Android UI<br/>Compose · ViewModel"] --> D["shared domain<br/>validation · use cases"]
    UII["iOS UI<br/>SwiftUI · ObservableObject"] --> D
    D --> DATA["shared data<br/>repositories · SQLDelight · Ktor"]
    DATA --> PL["platform services<br/>Keystore · Keychain · files"]
```

| Layer | Location | Example |
| ----- | -------- | ------- |
| UI | Native (`androidApp`, `iosApp`) | Compose screens, SwiftUI views |
| Presentation | Native, or shared with care | Android `ViewModel`, Swift `ObservableObject` |
| Domain | `commonMain` | `PaymentValidator`, `CheckoutUseCase` |
| Data | `commonMain` with platform drivers | Repositories, SQLDelight or Room, Ktor client |
| Platform services | `androidMain` / `iosMain` behind interfaces | Keystore/Keychain, file paths, UUIDs |

### Project Layout

```
payflow/
  shared/
    src/commonMain/kotlin/com/payflow/shared/   validation, checkout, models
    src/androidMain/kotlin/...                   actual implementations for Android
    src/iosMain/kotlin/...                       actual implementations for iOS
    src/commonTest/kotlin/...                    tests that run on JVM and iOS simulator
  androidApp/                                    Compose UI, depends on :shared
  iosApp/                                        SwiftUI app, imports PayFlowShared.framework
```

### Runtime Caveats

* **JVM / ART:** on Android, shared code is ordinary Kotlin on ART. Android Studio profilers and LeakCanary work as usual.
* **Swift / ARC:** on iOS, Kotlin objects are GC-managed, Swift objects are ARC-managed; profile with Instruments, which shows the Kotlin heap as native allocations.
* **Dart VM:** a Flutter app can still use a KMP module through platform channels: directly in Kotlin on Android, through the framework on iOS ([Flutter example](#13-flutter-example)).

---

## 6. Step-by-Step Execution

Priya pays ₹19.99 in PayFlow's iOS app. The SwiftUI screen calls the shared `CheckoutUseCase` (see the [Kotlin example](#10-kotlin-example)).

<!-- diagram: diagrams/10-worked-example.mmd -->
```mermaid
flowchart TB
    T["SwiftUI tap → Task"] --> C["try await checkout.pay"]
    C --> V["shared validator<br/>₹19.99 → 1999 paise"]
    V --> K["actual newIdempotencyKey<br/>NSUUID on iOS"]
    K --> API["Swift PaymentApi<br/>creates payment"]
    API --> R["Submitted · back on<br/>MainActor for UI"]
```

**Step 1 — Build time:** Gradle compiles `commonMain` + `iosMain` with Kotlin/Native for `iosArm64` and `iosSimulatorArm64`, links each into a framework and packages them as `PayFlowShared.xcframework` with an Objective-C header. Xcode links it like any framework.

**Step 2 — Tap:** Priya taps **Pay**. The SwiftUI view model starts a `Task` on the main actor and calls `try await checkout.pay(vpa: "priya@okbank", amountText: "19.99", idempotencyKey: …)`.

**Step 3 — Crossing:** Swift calls the Objective-C method generated for the suspend function. Kotlin/Native starts the coroutine; the Swift `Task` suspends until Kotlin calls the completion handler.

**Step 4 — Shared parsing:** `parseRupeesToPaise("19.99")` runs in Kotlin: the regex splits "19" and "99", giving 19 × 100 + 99 = **1999** paise. It's the same code Android runs, so the floating-point bug can't exist on one platform only.

**Step 5 — Shared validation:** `PaymentValidator` checks the UPI ID pattern and the limit: 1999 is positive and under ₹1,00,000. Result: `Valid`.

**Step 6 — Platform API:** The idempotency key comes from `newIdempotencyKey()`, whose `actual` on iOS uses `NSUUID`.

**Step 7 — Network:** The `PaymentApi` implementation (shared Ktor code, or a platform client injected at startup) creates the payment. The server de-duplicates by idempotency key if the request is retried.

**Step 8 — Back to Swift:** The coroutine returns `CheckoutOutcome.Submitted("pay_…")`. Kotlin calls the completion handler, the Swift `await` resumes on the main actor, and the view shows "Processing…" until PayFlow's server confirms the payment.

---

## 7. Time Complexity

### Runtime

Shared code runs as native code on both platforms, so its algorithmic cost is the same as hand-written Kotlin or Swift: `parseRupeesToPaise` is O(length of the text), validation is O(length of the UPI ID).

| Cost | Android | iOS |
| ---- | ------- | --- |
| Calling shared code | Normal Kotlin call | Objective-C message send into native Kotlin — small, constant |
| Passing strings and collections | No conversion | Bridged between Kotlin and Swift types; O(size) when copied |
| Suspend call from Swift | — | Coroutine start + completion handler; constant overhead |
| Garbage collection | ART | Kotlin/Native GC, with pauses proportional to live heap work |

> **Clarification:** Don't cross the boundary in tight loops with large collections. Pass a request into shared code and get one result back, rather than calling Kotlin once per list item from Swift.

### Build Time

Kotlin/Native compilation and linking are slower than Kotlin/JVM, and each iOS architecture is built separately. Teams build only the simulator architecture during development, enable Kotlin/Native's compilation caches, and build release XCFrameworks in CI.

---

## 8. Space Complexity

| Item | Size | Grows with |
| ---- | ---: | ---------- |
| Kotlin/Native runtime + used standard library | A few MB (approximate) in the iOS binary | Mostly fixed per framework |
| Your shared code | Comparable to equivalent Swift | Code size |
| Each extra framework | Another runtime copy | Number of K/N frameworks — so use one umbrella |
| Android | No extra runtime | Shared code is ordinary Kotlin |

Dead-code elimination removes unused standard-library code, and release builds strip debug symbols (keep the dSYMs for crash symbolication).

---

## 9. Advantages and Risks

**Advantages:**

* One implementation of business rules, tested once, on both platforms.
* Native UI and native platform integrations remain fully available.
* No extra runtime or bridge on Android; native code on iOS.
* Incremental adoption: start with one module inside existing apps.
* Android engineers already know Kotlin; the ecosystem (coroutines, serialization, Ktor, SQLDelight, Room) is multiplatform.

**Risks:**

* **Swift ergonomics** — default arguments, sealed classes, Flows and generics are clumsy without tooling.
* **iOS team buy-in** — iOS engineers must read, review and debug Kotlin.
* **Build complexity** — Gradle in the iOS build, slower Kotlin/Native builds, XCFramework publishing.
* **Debugging across languages** — stepping from Swift into Kotlin needs extra tooling.
* **Exceptions** — an undeclared Kotlin exception thrown into Swift crashes the app.
* **Over-sharing** — forcing platform-specific behaviour into common code produces leaky abstractions.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

PayFlow's shared module (`commonMain`), with the Android `actual` for idempotency keys.

```kotlin
// commonMain — compiled for Android (JVM bytecode) and iOS (native code via LLVM)
package com.payflow.shared

/** Outcome of validating a payment form. */
sealed interface ValidationResult {
    data object Valid : ValidationResult
    data class Invalid(val field: String, val reason: String) : ValidationResult
}

/**
 * Parses rupee text such as "1,499.50" into paise without floating point.
 * Returns null for anything that isn't a plain amount with at most two decimals.
 */
fun parseRupeesToPaise(text: String): Long? {
    val clean = text.trim().removePrefix("₹").replace(",", "")
    val match = Regex("""^(\d{1,9})(?:\.(\d{1,2}))?$""").matchEntire(clean) ?: return null
    val rupees = match.groupValues[1].toLong()
    val paise = match.groupValues[2].padEnd(2, '0').toLong()
    return rupees * 100 + paise
}

/** Shared rules: the same code decides validity on Android and iOS. */
class PaymentValidator(private val maxPaise: Long = 1_00_000_00L) {      // ₹1,00,000 by default
    private val vpaPattern = Regex("""^[A-Za-z0-9.\-_]{2,256}@[A-Za-z]{2,64}$""")

    fun validate(vpa: String, amountPaise: Long?): ValidationResult = when {
        !vpaPattern.matches(vpa) -> ValidationResult.Invalid("vpa", "Not a valid UPI ID")
        amountPaise == null -> ValidationResult.Invalid("amount", "Not a valid amount")
        amountPaise <= 0 -> ValidationResult.Invalid("amount", "Amount must be positive")
        amountPaise > maxPaise -> ValidationResult.Invalid("amount", "Above the per-payment limit")
        else -> ValidationResult.Valid
    }
}
```

```kotlin
// commonMain — Ids.kt
package com.payflow.shared

/** Platform-specific: each target supplies a secure random UUID for idempotency keys. */
expect fun newIdempotencyKey(): String
```

```kotlin
// androidMain — Ids.kt
package com.payflow.shared

import java.util.UUID

actual fun newIdempotencyKey(): String = UUID.randomUUID().toString()
```

Running the shared rules against PayFlow's test cases on the JVM:

```kotlin
import com.payflow.shared.PaymentValidator
import com.payflow.shared.newIdempotencyKey
import com.payflow.shared.parseRupeesToPaise

fun main() {
    val v = PaymentValidator()
    val cases = listOf(
        "priya@okbank" to "499.50",
        "priya" to "100",
        "priya@okbank" to "0",
        "shop@ybl" to "1,50,000",
        "shop@ybl" to "19.99",
        "shop@ybl" to "12.345",
    )
    for ((vpa, amount) in cases) {
        val paise = parseRupeesToPaise(amount)
        println("$vpa, $amount -> paise=$paise ${v.validate(vpa, paise)}")
    }
    println("double bug: ${(19.99 * 100).toLong()} paise")
    println("key length: ${newIdempotencyKey().length}")
}
```

Output:

```
priya@okbank, 499.50 -> paise=49950 Valid
priya, 100 -> paise=10000 Invalid(field=vpa, reason=Not a valid UPI ID)
priya@okbank, 0 -> paise=0 Invalid(field=amount, reason=Amount must be positive)
shop@ybl, 1,50,000 -> paise=15000000 Invalid(field=amount, reason=Above the per-payment limit)
shop@ybl, 19.99 -> paise=1999 Valid
shop@ybl, 12.345 -> paise=null Invalid(field=amount, reason=Not a valid amount)
double bug: 1998 paise
key length: 36
```

What happens internally:

* `parseRupeesToPaise` never touches floating point: it splits the text into whole rupees and up to two paise digits, so ₹19.99 is exactly 1999. The last lines show the floating-point version producing 1998.
* `"1,50,000"` (Indian digit grouping for one and a half lakh) parses to 15,000,000 paise, which is over the ₹1,00,000 limit.
* Everything except `newIdempotencyKey` is pure Kotlin, so it compiles unchanged for iOS. `commonTest` runs these same cases on the JVM and on the iOS simulator.

---

## 11. Dart Example

A Flutter app that can't use the KMP module directly might reimplement the rules in Dart. If it does, **golden test vectors** — one shared file of inputs and expected outputs — keep the implementations honest.

```dart
/// The same rules written in Dart — what a Flutter team maintains if it can't share Kotlin.
/// Shared golden test vectors keep the two implementations honest.
int? parseRupeesToPaise(String text) {
  var clean = text.trim().replaceAll(',', '');
  if (clean.startsWith('₹')) clean = clean.substring(1);
  final m = RegExp(r'^(\d{1,9})(?:\.(\d{1,2}))?$').firstMatch(clean);
  if (m == null) return null;
  return int.parse(m.group(1)!) * 100 + int.parse((m.group(2) ?? '').padRight(2, '0'));
}

String validate(String vpa, int? paise, {int maxPaise = 10000000}) {
  if (!RegExp(r'^[A-Za-z0-9.\-_]{2,256}@[A-Za-z]{2,64}$').hasMatch(vpa)) {
    return 'Invalid(field=vpa, reason=Not a valid UPI ID)';
  }
  if (paise == null) return 'Invalid(field=amount, reason=Not a valid amount)';
  if (paise <= 0) return 'Invalid(field=amount, reason=Amount must be positive)';
  if (paise > maxPaise) return 'Invalid(field=amount, reason=Above the per-payment limit)';
  return 'Valid';
}

/// Golden vectors, normally loaded from a JSON file both test suites read.
const vectors = [
  ('priya@okbank', '499.50', 'Valid'),
  ('priya', '100', 'Invalid(field=vpa, reason=Not a valid UPI ID)'),
  ('priya@okbank', '0', 'Invalid(field=amount, reason=Amount must be positive)'),
  ('shop@ybl', '1,50,000', 'Invalid(field=amount, reason=Above the per-payment limit)'),
  ('shop@ybl', '19.99', 'Valid'),
  ('shop@ybl', '12.345', 'Invalid(field=amount, reason=Not a valid amount)'),
];

void main() {
  var failures = 0;
  for (final (vpa, amount, expected) in vectors) {
    final actual = validate(vpa, parseRupeesToPaise(amount));
    if (actual != expected) failures++;
    print('${actual == expected ? 'PASS' : 'FAIL'} $vpa, $amount -> $actual');
  }
  print('$failures failures; 19.99 as double × 100 = ${(19.99 * 100).toInt()} paise');
}
```

Output:

```
PASS priya@okbank, 499.50 -> Valid
PASS priya, 100 -> Invalid(field=vpa, reason=Not a valid UPI ID)
PASS priya@okbank, 0 -> Invalid(field=amount, reason=Amount must be positive)
PASS shop@ybl, 1,50,000 -> Invalid(field=amount, reason=Above the per-payment limit)
PASS shop@ybl, 19.99 -> Valid
PASS shop@ybl, 12.345 -> Invalid(field=amount, reason=Not a valid amount)
0 failures; 19.99 as double × 100 = 1998 paise
```

<!-- diagram: diagrams/11-golden-vectors.mmd -->
```mermaid
flowchart TB
    V["vectors.json<br/>input → expected"] --> KT["commonTest<br/>runs on JVM and iOS"]
    V --> DT["Dart tests<br/>Flutter app"]
    V --> BE["backend tests<br/>server rules"]
    KT --> SAME["all must agree"]
    DT --> SAME
    BE --> SAME
```

* Dart's `int` is 64-bit on mobile, so paise arithmetic is exact, like Kotlin's `Long`.
* The vectors are the specification in executable form. If the backend, the KMP module and the Dart code all pass the same file, they agree.
* Dart's records (`(vpa, amount, expected)`) and destructuring in the `for` loop keep the test table compact.

---

## 12. Android Example

On Android, the shared module is just a Kotlin dependency. The UI layer stays native: a Jetpack `ViewModel` exposing `StateFlow`.

```kotlin
// commonMain
package com.payflow.shared

import kotlin.coroutines.cancellation.CancellationException

/** The network layer each app provides (Ktor in shared code, or a platform client). */
interface PaymentApi {
    /** Creates a payment and returns its id; the server de-duplicates on [idempotencyKey]. */
    suspend fun createPayment(vpa: String, amountPaise: Long, idempotencyKey: String): String
}

sealed interface CheckoutOutcome {
    data class Rejected(val field: String, val reason: String) : CheckoutOutcome
    data class Submitted(val paymentId: String) : CheckoutOutcome
    data class Failed(val message: String) : CheckoutOutcome
}

/** One checkout attempt: validate locally with shared rules, then submit once. */
class CheckoutUseCase(
    private val api: PaymentApi,
    private val validator: PaymentValidator = PaymentValidator(),
) {
    suspend fun pay(vpa: String, amountText: String, idempotencyKey: String = newIdempotencyKey()): CheckoutOutcome {
        val paise = parseRupeesToPaise(amountText)
        return when (val v = validator.validate(vpa, paise)) {
            is ValidationResult.Invalid -> CheckoutOutcome.Rejected(v.field, v.reason)
            ValidationResult.Valid -> try {
                CheckoutOutcome.Submitted(api.createPayment(vpa, requireNotNull(paise), idempotencyKey))
            } catch (e: CancellationException) {
                throw e                                   // never swallow cancellation
            } catch (e: Exception) {
                CheckoutOutcome.Failed(e.message ?: "Network error")   // errors become values for Swift
            }
        }
    }
}
```

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.payflow.shared.CheckoutOutcome
import com.payflow.shared.CheckoutUseCase
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

/** Android UI layer: native ViewModel and Compose UI, shared rules underneath. */
class PayViewModel(private val checkout: CheckoutUseCase) : ViewModel() {
    private val _outcome = MutableStateFlow<CheckoutOutcome?>(null)
    val outcome: StateFlow<CheckoutOutcome?> = _outcome.asStateFlow()

    private var busy = false

    fun pay(vpa: String, amountText: String) {
        if (busy) return                                   // ignore double taps
        busy = true
        viewModelScope.launch {
            try {
                _outcome.value = checkout.pay(vpa, amountText)
            } finally {
                busy = false
            }
        }
    }
}
```

What happens internally:

* `kotlin.coroutines.cancellation.CancellationException` is in the common standard library, so the catch block compiles for every target. Rethrowing it keeps structured cancellation working when the ViewModel is cleared.
* Network failures become a `Failed` value instead of an exception. That matters on iOS: an undeclared Kotlin exception crossing into Swift terminates the app.
* With a fake `PaymentApi` that returns `"pay_" + amountPaise`, `pay("priya@okbank", "19.99")` returns `Submitted(paymentId=pay_1999)`, `"19.999"` returns `Rejected(field=amount, …)`, and an API that throws "timeout" returns `Failed(message=timeout)`.
* Only `busy` and the `StateFlow` are Android-specific; Compose collects `outcome` with `collectAsStateWithLifecycle()`.

---

## 13. Flutter Example

A Flutter app can reuse PayFlow's KMP rules: on Android, the plugin calls the Kotlin module directly; on iOS, it calls the same code through the KMP framework.

```dart
import 'package:flutter/services.dart';

/// A Flutter app reusing PayFlow's KMP module: on Android the plugin calls the shared
/// Kotlin directly; on iOS it calls the same code through the KMP framework.
class SharedPaymentRules {
  static const _channel = MethodChannel('payflow/shared_rules');

  /// Returns null when valid, or the reason it is not.
  static Future<String?> validate({required String vpa, required String amountText}) async {
    final reply = await _channel.invokeMapMethod<String, Object?>(
      'validate',
      {'vpa': vpa, 'amountText': amountText},
    );
    return reply?['valid'] == true ? null : reply?['reason'] as String? ?? 'Unknown';
  }
}
```

* The Android plugin's handler calls `PaymentValidator().validate(...)` and replies with a map; the iOS plugin does the same in Swift through `PayFlowShared`.
* It's a pragmatic bridge for apps that already have KMP logic. For a new Flutter-only app, pure Dart plus golden vectors is usually simpler.
* For typed contracts, generate the channel with Pigeon ([Flutter](../flutter/README.md)).

---

## 14. iOS Example

The SwiftUI side of PayFlow's checkout, calling the shared module. The class and method names follow Kotlin/Native's Objective-C export rules.

```swift
import SwiftUI
import PayFlowShared

/// Native SwiftUI state on top of shared Kotlin logic.
@MainActor
final class PayModel: ObservableObject {
    @Published var message = ""
    private let checkout: CheckoutUseCase

    init(api: PaymentApi) {
        // Default arguments aren't exported to Objective-C, so pass every parameter.
        checkout = CheckoutUseCase(api: api, validator: PaymentValidator(maxPaise: 1_00_000_00))
    }

    func pay(vpa: String, amountText: String) {
        Task {
            do {
                let outcome = try await checkout.pay(
                    vpa: vpa, amountText: amountText,
                    idempotencyKey: IdsKt.newIdempotencyKey())   // top-level function in Ids.kt
                switch outcome {
                case let s as CheckoutOutcomeSubmitted: message = "Processing \(s.paymentId)…"
                case let r as CheckoutOutcomeRejected:  message = r.reason
                case let f as CheckoutOutcomeFailed:    message = "Try again: \(f.message)"
                default:                                message = "Unexpected result"
                }
            } catch {
                message = "Cancelled"            // only CancellationException reaches Swift here
            }
        }
    }
}
```

* A `suspend fun` becomes `async throws` in Swift. Because `pay` turns network errors into values, the only error Swift sees is cancellation.
* The sealed interface arrives as a protocol with subclasses named `CheckoutOutcomeSubmitted` and so on. Swift can't prove the `switch` is exhaustive, hence `default`. SKIE can generate a Swift enum (`onEnum(of:)`) so the compiler checks exhaustiveness.
* Kotlin `Long` is `Int64` in Swift; the literal `1_00_000_00` is inferred as `Int64` here.
* Top-level functions live on a class named after their file — here, shared code places `newIdempotencyKey` in `Ids.kt`, so Swift calls `IdsKt.newIdempotencyKey()`.

> **Note:** Unlike the other Swift snippets in this volume, this one wasn't compiled for this book: it needs the Kotlin/Native-built framework. Its names follow the documented Kotlin/Native export rules.

---

## 15. React Native Example

React Native apps can use KMP code too: the TurboModule's Android side calls the Kotlin module directly, and the iOS side calls the KMP framework from Objective-C++ or Swift.

```ts
import type { TurboModule } from 'react-native';
import { TurboModuleRegistry } from 'react-native';

/** Validation rules implemented once in Kotlin Multiplatform, exposed to JavaScript. */
export interface Spec extends TurboModule {
  /** Returns null when valid, otherwise the reason. Sync: pure in-memory computation. */
  validatePayment(vpa: string, amountText: string): string | null;
}

export default TurboModuleRegistry.getEnforcing<Spec>('PayFlowRules');
```

* Validation is pure computation on short strings, so a synchronous TurboModule method is appropriate ([React Native](../react-native/README.md)).
* Amounts cross the boundary as **text**, and the shared Kotlin code parses them to paise. JavaScript never does money arithmetic with floating-point numbers.
* One rule set now serves the native apps and the React Native merchant SDK.

---

## 16. FinTech Example

### What PayFlow Shares, and What It Doesn't

| Shared in KMP | Why |
| ------------- | --- |
| Money parsing and formatting (paise, Indian grouping) | Must be identical; floating-point bugs are costly |
| Payment validation and limits | One specification, one implementation |
| Checkout state machine (created → pending → succeeded/failed) | Same transitions and retry rules everywhere ([Payment System](../../08-system-design/payment-system/README.md)) |
| Retry policy and idempotency keys | Same backoff and de-duplication behaviour |
| API models and serialization | One schema, kotlinx.serialization |

| Kept native | Why |
| ----------- | --- |
| Card entry UI | Platform text input, accessibility, autofill, screenshot protection |
| UPI intent hand-off | Android Intents and iOS URL schemes differ completely |
| Key storage and signing | Android Keystore and iOS Secure Enclave, behind an `expect`/interface |
| Biometric prompts | Platform APIs and UX |

The rule: **share what must be identical; keep native what must feel native or touches secure hardware.**

---

## 17. EdTech Example

EduVerse adopts KMP in stages:

<!-- diagram: diagrams/12-adoption.mmd -->
```mermaid
flowchart TB
    S1["1 · validation rules<br/>pure logic"] --> S2["2 · models + serialization"]
    S2 --> S3["3 · networking + repositories"]
    S3 --> S4["4 · persistence · offline sync"]
    S4 --> S5["5 · optional shared UI"]
```

| Stage | Shared module | Proof of value |
| ----- | ------------- | -------------- |
| 1 | Quiz scoring rules | Identical scores on both platforms; one test suite |
| 2 | API models with kotlinx.serialization | Schema changes made once |
| 3 | Ktor API client and repositories | Retries, auth refresh and caching behave the same |
| 4 | Offline sync engine with SQLDelight or Room | One outbox and conflict policy ([Offline Sync](../../08-system-design/offline-sync/README.md)) |
| 5 | Optional: settings screens in Compose Multiplatform | Only if the team wants shared UI |

Each stage ships independently and can stop there. The lesson player and downloads stay native throughout.

---

## 18. AI Example

* **Share prompt construction and conversation state.** The tutor's system prompt, context window trimming and message history rules live in `commonMain`, so both apps send identical requests.
* **Share tokenization estimates.** A shared token-count estimator decides when to summarize history before hitting the model's context limit.
* **Keep model runtimes native.** On-device inference uses platform runtimes (for example, Core ML on iOS and LiteRT on Android), exposed to shared code through an interface: `interface LocalModel { suspend fun generate(prompt: String): String }`.
* **Stream with Flows carefully.** A shared `Flow<String>` of tokens needs a wrapper (SKIE or KMP-NativeCoroutines) to become a Swift `AsyncSequence`.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing guidance for sharing logic between Android and iOS, you would recommend sharing data and domain layers while keeping native UI. |
| **Stripe** | If designing mobile payments SDKs, you would consider sharing validation and API models across platforms, verified by golden test vectors. |
| **PhonePe** | If designing UPI flows on both platforms, you would share amount parsing and limits so both apps reject the same inputs. |
| **Juspay** | If designing a payments core consumed by native, Flutter and React Native apps, you would share the core logic once and keep thin framework bindings. |
| **Teachmint** | If designing quiz scoring for Android and iOS, you would put the scoring rules in a shared module with one test suite. |
| **Physics Wallah** | If designing offline sync for lecture progress, you would share the sync engine while keeping the video player native. |

---

## 20. Architecture Insight

A Staff Engineer decides **what must be identical** and shares exactly that.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Scope | Share domain logic only — low risk | Share data, presentation and UI — more reuse, more coupling |
| Platform access | `expect`/`actual` — simple | Interfaces with injected implementations — testable, flexible |
| Swift API | Raw Objective-C export — no tooling | SKIE or Swift export — idiomatic Swift, extra dependency |
| Delivery | Direct Gradle integration — one repo | XCFramework via SPM — iOS team isolated from Gradle |
| UI | Native UI — best fidelity | Compose Multiplatform — shared UI, less native feel on iOS |

How experienced teams apply this:

* **Start with pure logic** that has a clear specification and painful drift (money, validation, scoring).
* **Design the shared API for Swift**: no default arguments in public APIs, errors as values, sealed results, no raw Flows.
* **Put golden vectors and `commonTest` in CI** on both JVM and iOS simulator.
* **Give iOS engineers ownership** of the Swift-facing API and code review rights on shared code.
* **Ship one umbrella framework** and version it like any library ([SDK Engineering](../sdk-engineering/README.md)).

Experienced engineers ask:

> "If Android and iOS ever behave differently here, is that a bug? If yes, it should be shared."

---

## 21. Design Decision Lab

**Scenario:** PayFlow's payment rules have drifted between its native Android and iOS apps, causing the ₹19.98 bug and two other inconsistencies this year. Leadership asks whether to rewrite the apps.

**Should the team:**

* **Option A** — Rewrite both apps in Flutter or React Native, sharing UI and logic?
* **Option B** — Move payment rules, models and networking into a Kotlin Multiplatform module, keeping native UI and native secure integrations?

<!-- diagram: diagrams/13-share-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow rules drift<br/>between platforms"] --> A
    Start --> B
    subgraph A["Option A — full rewrite"]
        A1["Flutter or RN<br/>UI + logic"] --> A2["rewrite certified screens ·<br/>big-bang risk"]
    end
    subgraph B["Option B — KMP logic"]
        B1["share rules · models ·<br/>networking"] --> B2["native UI stays ·<br/>one source of truth"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A would eliminate drift too, but it's a big-bang rewrite of certified payment screens, UPI and 3-D Secure integrations, accessibility and security reviews — months of risk to fix a problem in the logic layer. It also changes the UI technology for both native teams at once.

Option B targets the actual problem. The rules that drifted move into one module with one test suite and golden vectors; the Android app uses it as a normal library, and the iOS app links it as a framework. Card entry, UPI hand-offs and Keystore/Keychain stay native. It can start with one module next sprint and grow layer by layer. The cost is Swift interop friction and Gradle in the iOS build, which tooling (SKIE, XCFramework distribution) reduces.

Production teams facing logic drift choose **Option B**.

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

* KMP shares Kotlin logic across Android and iOS while keeping native UI by default; Compose Multiplatform optionally shares UI.
* Code is organized into source sets: `commonMain` for shared code, `androidMain` and `iosMain` for platform code.
* `expect`/`actual` (or injected interfaces) let shared code reach platform APIs.
* Android compiles shared code to JVM bytecode; iOS compiles it with Kotlin/Native through LLVM into a framework.
* Swift sees Kotlin through an Objective-C header: suspend becomes `async throws`, sealed types become subclasses, default arguments and Flows need care.
* Kotlin/Native's tracing GC coexists with ARC; cross-boundary cycles still need `weak`.
* Adopt incrementally, starting with logic that must be identical, and verify with golden test vectors.

**Next chapters:** [Rendering](../rendering/README.md) · [SDK Engineering](../sdk-engineering/README.md) · [Offline-First](../offline-first/README.md)

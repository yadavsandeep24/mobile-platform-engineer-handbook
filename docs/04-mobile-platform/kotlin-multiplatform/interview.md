# Kotlin Multiplatform — Interview Questions

## Beginner

1. What is Kotlin Multiplatform?
2. How is KMP different from Flutter and React Native?
3. What is `commonMain`?
4. What do `expect` and `actual` do?
5. Does KMP make the Android app slower?

## Intermediate

1. How is shared Kotlin code compiled for iOS?
2. How does Swift see Kotlin APIs, and what are the rough edges?
3. How do Kotlin/Native memory management and ARC work together?
4. How do you call a suspend function or collect a Flow from Swift?
5. How do you deliver the shared module to an iOS app?

## Senior

1. What would you share first in an existing pair of native apps, and why?
2. How do you design a shared API that iOS engineers enjoy using?
3. How do you test shared code and keep platforms consistent?
4. What happens when shared Kotlin code throws an exception into Swift, and how do you prevent crashes?
5. When would you choose `expect`/`actual` versus interfaces with dependency injection?

## Staff Engineer

1. Make the case for or against adopting KMP at PayFlow, and plan the rollout.
2. Design the build, versioning and ownership model for a shared module used by Android, iOS and a React Native SDK.
3. Compare KMP, Flutter and React Native for EduVerse's next three years, and recommend an architecture.

---

# Model Interview Answers

## Beginner

### Q1. What is Kotlin Multiplatform?

**Answer**

Kotlin Multiplatform is a technology from JetBrains for sharing Kotlin code across platforms, mainly Android and iOS. You write business logic — validation, networking, data storage, state machines — once in a shared module. Android uses it as a normal Kotlin library, and iOS uses the same code compiled to native machine code as a framework. Each app usually keeps its own native UI.

---

### Q2. How is KMP different from Flutter and React Native?

**Answer**

Flutter and React Native share the UI and the logic: Flutter draws its own UI with Dart, and React Native drives native views from JavaScript. KMP, by default, shares only the logic and leaves the UI native, so Android keeps Jetpack Compose and iOS keeps SwiftUI. KMP adds no runtime on Android and runs as native code on iOS, without a JavaScript engine or a separate rendering engine. If a team wants shared UI too, Compose Multiplatform can add it, but that's optional.

---

### Q3. What is `commonMain`?

**Answer**

`commonMain` is the source set for code shared by every target. It can use only the Kotlin standard library and multiplatform libraries, such as kotlinx.coroutines and kotlinx.serialization — not Android APIs or Apple frameworks. Platform-specific code goes in `androidMain` and `iosMain`, which can use their platform's APIs and see everything in `commonMain`.

---

### Q4. What do `expect` and `actual` do?

**Answer**

`expect` declares, in common code, something the shared code needs but can't implement without platform APIs — for example, `expect fun newIdempotencyKey(): String`. Each platform source set then provides an `actual` implementation: Android might use `java.util.UUID`, iOS `NSUUID`. The compiler checks that every target has an `actual`, so shared code can call the function without knowing which platform it runs on.

---

### Q5. Does KMP make the Android app slower?

**Answer**

No. On Android, shared code is compiled by the normal Kotlin/JVM compiler and runs on ART like any other Kotlin code, with no bridge and no extra runtime. The only differences are architectural — for example, shared code can't use Android-only libraries directly. The iOS side does add a small Kotlin/Native runtime to the app binary.

---

## Intermediate

### Q1. How is shared Kotlin code compiled for iOS?

**Answer**

The Kotlin/Native compiler turns Kotlin into an intermediate representation and then uses LLVM — the same compiler infrastructure behind Clang and Swift — to generate ARM64 machine code for each iOS target (devices and simulators). The output is linked into a framework with an Objective-C header describing the public API, usually packaged as an XCFramework containing every architecture. A small Kotlin/Native runtime, including a garbage collector, is linked in. Swift imports the framework like any Objective-C framework.

---

### Q2. How does Swift see Kotlin APIs, and what are the rough edges?

**Answer**

Swift sees Kotlin through the generated Objective-C header, so Kotlin features are translated into what Objective-C can express:

* Classes and interfaces become classes and protocols. Kotlin `Int` becomes `Int32` and `Long` becomes `Int64`.
* Default arguments aren't exported.
* Sealed classes become ordinary class hierarchies, so Swift `switch` statements need a `default`.
* `suspend` functions become `async throws` functions.
* Generics on functions are erased.
* Flows have no native Swift iteration.
* Top-level functions appear on a class named after their file.

Tools like SKIE improve this (exhaustive enums for sealed types, default-argument overloads, Flows as `AsyncSequence`), and JetBrains' Swift export aims to generate Swift APIs directly.

---

### Q3. How do Kotlin/Native memory management and ARC work together?

**Answer**

Kotlin objects on iOS live in Kotlin/Native's heap and are managed by a tracing garbage collector, which collects cycles; the old freezing rules for sharing objects between threads are gone in the current memory model. When Swift holds a Kotlin object, it's an ARC-retained reference that keeps the object alive as a GC root; when Swift releases it, the object becomes collectable. Cycles entirely within Kotlin are fine, but a cycle crossing the boundary — Swift holding Kotlin, Kotlin holding a Swift closure that captures the Swift object strongly — can't be collected by either system. So Swift closures passed to Kotlin use `[weak self]`, and Kotlin callbacks are cleared when screens close.

---

### Q4. How do you call a suspend function or collect a Flow from Swift?

**Answer**

A `suspend` function is exported as an Objective-C method with a completion handler, which Swift imports as `async throws`, so Swift calls it with `try await` inside a `Task`. Cancellation propagates as an error, and other exceptions only propagate if declared with `@Throws`. A `Flow` has no direct Swift equivalent, so teams either expose a callback-based wrapper from shared code (a `collect` function that takes a closure and returns a cancellable handle) or use SKIE or KMP-NativeCoroutines to present it as an `AsyncSequence`. In SwiftUI, the collection runs in a `.task` modifier, so it's cancelled when the view disappears.

---

### Q5. How do you deliver the shared module to an iOS app?

**Answer**

Three common ways. **Direct integration:** an Xcode build phase runs a Gradle task that builds the framework for the current architecture — simplest in a single repository. **Swift Package Manager:** CI builds an XCFramework and publishes it as a binary target, so iOS engineers consume a versioned package and never run Gradle. **CocoaPods:** the KMP CocoaPods plugin generates a podspec. Whatever the method, export one umbrella framework so there's a single Kotlin runtime and one set of types, and archive dSYMs for crash symbolication.

---

## Senior

### Q1. What would you share first in an existing pair of native apps, and why?

**Answer**

I'd start with **pure logic that has a clear specification, little platform dependency and a history of drift**: money parsing and formatting, validation rules, pricing or scoring, and the API models. These give immediate value (bugs fixed once), are easy to test with golden vectors, and don't touch UI or threading. The next layer is networking and repositories (Ktor, serialization), then persistence and sync. UI and deeply platform-specific features (media, payments UI, background work) stay native. I'd pick a first module small enough to ship in a sprint or two, so the team learns the build and Swift interop on low-risk code.

---

### Q2. How do you design a shared API that iOS engineers enjoy using?

**Answer**

Design the public API **for Swift first**:

* Avoid default arguments in public signatures, or provide explicit overloads.
* Return errors as sealed result values instead of throwing; where throwing is unavoidable, declare `@Throws`.
* Expose `suspend` functions rather than raw Flows, or wrap Flows with SKIE or KMP-NativeCoroutines.
* Avoid generic-heavy and Kotlin-specific types (`Pair`, `Result`, inline classes) at the boundary.
* Use clear names that read well in Swift.

Add SKIE for exhaustive `switch` on sealed types, and keep the exported surface small with explicit `export` lists. Most importantly, iOS engineers review the Swift-facing API in code review and own a small Swift wrapper layer if needed.

---

### Q3. How do you test shared code and keep platforms consistent?

**Answer**

Unit tests live in `commonTest` and run on every target in CI — on the JVM and on the iOS simulator — so platform-specific `actual` implementations and Kotlin/Native behaviour are covered. Golden test vectors (a JSON file of inputs and expected outputs) are loaded by `commonTest`, by any remaining non-Kotlin implementations (Dart, backend) and by integration tests, so every implementation agrees with one executable specification. Platform integration is tested in each app: Android instrumentation tests and XCTest calling the framework. I'd also run the shared module's tests on every pull request that changes either app, because a change in shared code is a change to both apps.

---

### Q4. What happens when shared Kotlin code throws an exception into Swift, and how do you prevent crashes?

**Answer**

For regular functions, a Kotlin exception propagating into Objective-C or Swift terminates the app, because Objective-C has no compatible exception handling. Functions annotated with `@Throws(SomeException::class)` are exported with an error parameter, so Swift sees them as `throws` and can `catch` the declared exceptions; undeclared ones still crash. Suspend functions propagate `CancellationException` (and `@Throws`-declared exceptions) as Swift errors. The robust pattern is to catch exceptions at the shared API boundary and return sealed result types, rethrowing only `CancellationException`, and to add a lint or code review rule that every public function is either total or `@Throws`-annotated.

---

### Q5. When would you choose `expect`/`actual` versus interfaces with dependency injection?

**Answer**

`expect`/`actual` suits small, stateless platform primitives with one obvious implementation per platform: a UUID, the current time in a specific format, a platform name, or a typealias. Interfaces with injected implementations suit anything with state, side effects or a need to fake in tests: storage, secure key access, networking, analytics, clocks. Interfaces also allow different implementations per app or build variant and let iOS engineers implement them in Swift. In practice, large KMP codebases use `expect`/`actual` sparingly and inject most platform services through constructors or a DI framework such as Koin.

---

## Staff Engineer

### Q1. Make the case for or against adopting KMP at PayFlow, and plan the rollout.

**Answer**

**The case for:** PayFlow's costliest bugs this year were behaviour differences between platforms in money parsing and validation — logic, not UI. KMP fixes exactly that without rewriting certified native payment screens, adds no runtime on Android, and runs natively on iOS. Android engineers already know Kotlin.

**The case against:** iOS engineers must learn Kotlin and Gradle, Swift interop needs care, and builds get more complex.

**Mitigation:** SKIE, XCFramework distribution via SPM, and iOS ownership of the Swift-facing API.

**Rollout:**

* Phase 1 (one quarter): money and validation module with golden vectors, behind no flag since behaviour should be identical; measure defect rates.
* Phase 2: API models and the checkout state machine.
* Phase 3: networking and retry policy.

Success metrics are cross-platform behaviour bugs, time to ship rule changes, iOS binary size increase (budgeted), build times and engineer satisfaction surveys. Exit criteria let us stop after any phase with the value already delivered.

---

### Q2. Design the build, versioning and ownership model for a shared module used by Android, iOS and a React Native SDK.

**Answer**

**Repository:** a mono-repo with Gradle modules for shared code; the Android app depends on them directly. CI builds an umbrella XCFramework per release and publishes it as a versioned Swift package; the React Native SDK's native sides depend on the same versions.

**Versioning:** semantic versioning of the shared module, with an API compatibility check (binary-compatibility validator for the Kotlin API, plus a diff of the exported Objective-C header) failing CI on accidental breaking changes.

**Ownership:** a platform team owns the module's architecture and release; feature teams contribute through code review with required reviewers from both Android and iOS; the Swift-facing API needs iOS approval.

**Quality gates:** `commonTest` on JVM and iOS simulator, golden vectors, size budget for the framework, and build-time monitoring.

**Releases:** consumers upgrade on a regular cadence; deprecations last two minor versions.

**Observability:** shared code tags telemetry with the module version, so a regression can be traced to a shared release across all three consumers. See [SDK Engineering](../sdk-engineering/README.md).

---

### Q3. Compare KMP, Flutter and React Native for EduVerse's next three years, and recommend an architecture.

**Answer**

**Context:** EduVerse has mature native apps with deep platform features (background downloads, DRM video, widgets, offline sync), separate Android and iOS teams, and growing duplication in business logic.

| | KMP | Flutter | React Native |
| --- | --- | --- | --- |
| Shares | Logic (UI optional) | UI + logic | UI + logic |
| Migration | Incremental, low risk | Rewrite or add-to-app | Rewrite or brownfield |
| Native features | Fully native | Through plugins | Through native modules |
| Team skills | Kotlin (Android already) | Dart (new for all) | TypeScript (web skills) |
| Runtime cost | None on Android, small on iOS | Engine in both apps | Hermes in both apps |

**Recommendation:** adopt KMP for the shared data, domain and sync layers, keeping native UI where platform quality matters most. Evaluate Compose Multiplatform for simple, low-risk screens (settings, profile) later. Reconsider a full cross-platform UI framework only if staffing forces one UI team; even then, the KMP logic layer remains useful underneath.

**Measures:** cross-platform defect rate, feature lead time, crash-free users and app size. Review the decision annually against those numbers.

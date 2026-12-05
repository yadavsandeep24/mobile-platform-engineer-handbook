# SDK Engineering

> **Volume 4 – Mobile Platform**
>
> *"An SDK is a guest in someone else's app. Good guests are small, quiet and never break anything."*

---

## 1. Introduction

PayFlow's mobile SDK lets merchants accept payments in their own apps with a few lines of code. Thousands of apps embed it. One Tuesday, PayFlow ships **version 2.5.0** — a "small minor release" that adds an optional `currency` parameter and updates a networking library.

By Wednesday, three merchants have escalated:

* **A crash:** a merchant's in-house checkout library, compiled against PayFlow 2.4.0, crashes with `NoSuchMethodError` the moment it calls `PayFlow.charge(...)`. The new optional parameter changed the method's binary signature.
* **A broken build:** PayFlow now depends on a new major version of OkHttp. The merchant's app — and two other SDKs it uses — expect the old one. Gradle picks one version for the whole app, and something breaks.
* **A size jump:** the merchant's download grew by 6 MB, because the SDK now bundles resources for every payment method, used or not.

Nothing in PayFlow's own tests failed. Its sample app worked perfectly. But **an SDK doesn't run in its own app — it runs inside thousands of other people's apps**, sharing their process, threads, memory, dependencies, startup time and download size, and it can't control when they update.

That's **SDK engineering**: designing, building, versioning and shipping libraries that other developers embed — with stable APIs, binary compatibility, minimal dependencies, tight size and performance budgets, safe defaults, and releases that never surprise anyone.

This chapter covers SDK API design, source and binary compatibility, semantic versioning and deprecation, dependency management, initialization and threading contracts, size budgets, distribution on each platform, privacy requirements, and release pipelines. The [SDK Design interview round](../../09-interview/sdk-design/README.md) chapter covers how these ideas are tested in interviews.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    R["PayFlow SDK 2.5.0<br/>'a small minor release'"] --> A["crash: NoSuchMethodError<br/>in a merchant's library"]
    R --> B["build failure:<br/>OkHttp version conflict"]
    R --> C["merchant app<br/>grew by 6 MB"]
    A --> Q["an SDK runs inside<br/>other people's apps"]
    B --> Q
    C --> Q
```

### Learning Objectives

After completing this chapter, you will be able to:

* Design a small, typed, Java- and Swift-friendly public API.
* Distinguish source from binary compatibility, and keep both.
* Apply semantic versioning and a deprecation policy.
* Minimize and manage dependencies to avoid conflicts.
* Define initialization, threading and error contracts.
* Package and distribute SDKs for Android, iOS, Flutter and React Native.
* Build a release pipeline with API, size and integration checks.

---

## 2. Why Is SDK Engineering Different?

### Your Code, Their App

An application team controls its whole app: its dependencies, threads, release schedule and users' versions. An SDK team controls none of that. Its code runs inside apps built by other teams, with different architectures, dependency versions, minimum OS versions, obfuscation settings and release cadences.

### SDK Problems Become Everyone's Problems

Mobile SDKs — analytics, payments, maps, ads, crash reporting — are everywhere, and many early ones behaved badly: heavy initialization at app launch, crashes in the host app, large downloads, battery drain and undisclosed data collection. Because one SDK ships in thousands of apps, one bug becomes thousands of incidents.

### The Platforms Pushed Back

* **Privacy:** since 2024, Apple requires apps to declare data use and "required reason" API use in **privacy manifests**, and commonly used third-party SDKs must ship their own privacy manifest and a code signature.
* **Store quality:** Android vitals and App Store metrics hold the **app** responsible for crashes, ANRs and startup — including those caused by its SDKs — so app teams now scrutinize every SDK they add.
* **Store policies:** Google Play's SDK Index surfaces SDK versions with known issues, and data-safety declarations must include what SDKs collect.

### Lessons the Industry Learned

* Keep the public API **small**: everything public is a promise.
* Treat **binary compatibility** as seriously as functionality — host apps often contain other libraries compiled against your older versions.
* **Initialize lazily**, run off the main thread, and never crash the host.
* Depend on as little as possible.
* Make every release **measurable**: API diff, size diff, startup impact.

---

## 3. Problem Statement

> **How can a team build a library that thousands of different apps embed — and keep it small, fast, safe and compatible across years of releases, platforms and host-app configurations?**

### EduVerse

EduVerse embeds third-party SDKs (video, analytics, crash reporting) and needs rules for accepting them. It also wants to offer a "live class" SDK that partner schools can embed in their own apps.

### PayFlow

PayFlow's payments SDK ships for Android, iOS, Flutter and React Native. It must never crash or slow down merchant apps, keep card data inside its own secure UI, stay compatible across minor versions, and support older OS versions for years.

### Engineering Challenge

| SDK type | Main risk to host apps | Key discipline |
| -------- | ---------------------- | -------------- |
| Messaging SDK | Background work, battery | Lifecycle-aware, deferrable work |
| Video player SDK | Size, memory | Modular artifacts, resource limits |
| FinTech (payments) SDK | Crashes in checkout, security | Never throw, secure UI, long support windows |
| EdTech (live class) SDK | Startup cost, permissions | Lazy init, permission prompts only when needed |
| AI SDK | Model size, memory, privacy | Separate model delivery, capability checks |

Engineers must decide:

* What exactly is public, and how will it evolve?
* Which dependencies are worth their conflict risk?
* What does the SDK do at app start — ideally nothing?
* How is each release checked for compatibility, size and performance?

---

## 4. Internal Working

### The SDK Lives Inside the Host

<!-- diagram: diagrams/02-sdk-in-app.mmd -->
```mermaid
flowchart TB
    subgraph APP["merchant app process"]
        H["merchant code"] --> API["PayFlow public API"]
        API --> CORE["SDK internals"]
        CORE --> DEP["shared dependencies<br/>OkHttp · coroutines"]
        H --> DEP
    end
    CORE --> SRV["PayFlow servers"]
```

| Shared with the host | Consequence for the SDK |
| -------------------- | ----------------------- |
| Process and memory | A crash or leak in the SDK is the host's crash or leak |
| Main thread | Any blocking work janks the host's UI ([Rendering](../rendering/README.md)) |
| Startup | Initialization cost adds to the host's cold start ([Performance](../performance/README.md)) |
| Dependencies | One version of each library for the whole app |
| Download size | Every byte counts against the host |
| Obfuscation (R8) | SDK code is shrunk with the host's rules plus the SDK's consumer rules |
| Permissions and privacy declarations | The host must declare what the SDK uses |

### Designing the Public API

<!-- diagram: diagrams/03-api-surface.mmd -->
```mermaid
flowchart TB
    IN["initialize · config object"] --> CALL["startCheckout · order token"]
    CALL --> OUT["result value<br/>Pending · Cancelled · Failed"]
    OUT --> MT["delivered on main thread<br/>exactly once"]
    CALL ~~~ NO["never: throw into host ·<br/>block main thread · leak Activity"]
```

| Principle | Why | Example |
| --------- | --- | ------- |
| Minimal surface | Everything public must be supported forever | `initialize`, `startCheckout`, result types — internals stay `internal` |
| Configuration objects | New options don't change method signatures | `PayFlowConfig.Builder(key).environment(SANDBOX)` |
| Results as values | Host code can't forget to catch | `sealed class CheckoutResult` |
| Explicit threading contract | Hosts know where callbacks run | "Callbacks on the main thread, exactly once" |
| Idiomatic per platform | Feels native to each language | Kotlin + Java-friendly overloads; Swift `async`; Dart `Future`; TS `Promise` |
| No global side effects | Hosts stay in control | No auto-initializing content providers without an opt-out |

Kotlin's **explicit API mode** (`explicitApi()`) forces every public declaration to state its visibility, so nothing becomes public by accident.

### Source and Binary Compatibility

<!-- diagram: diagrams/04-compat-kinds.mmd -->
```mermaid
flowchart TB
    CH["API change"] --> SC{"callers still<br/>compile?"}
    SC -->|"yes"| BC{"compiled callers<br/>still link and run?"}
    SC -->|"no"| BRK["source break → major"]
    BC -->|"yes"| OK["compatible → minor or patch"]
    BC -->|"no"| BIN["binary break → major<br/>or keep old signature"]
```

* **Source compatible:** code that compiled against the old version still compiles against the new one.
* **Binary compatible:** code **already compiled** against the old version still links and runs with the new one, without recompiling.

Binary compatibility matters because host apps contain other libraries — a merchant's internal checkout module, another SDK — compiled against your older version and never recompiled.

| Change | Source | Binary (JVM) |
| ------ | :----: | :----------: |
| Add a new class or method | ✓ | ✓ |
| Add a parameter with a default value (Kotlin) | ✓ | ✗ — old signature disappears |
| Same, with `@JvmOverloads` | ✓ | ✓ — old signature kept |
| Add an abstract method to a public interface | ✗ for implementers | ✗ |
| Add a property to a public Kotlin `data class` | ✗ | ✗ — constructor and `copy`/`componentN` change |
| Change a return type | ✗ | ✗ |
| Rename or remove anything public | ✗ | ✗ |

<!-- diagram: diagrams/05-default-param.mmd -->
```mermaid
flowchart TB
    V1["2.4.0: charge(long)"] --> M["merchant library compiled<br/>calls charge(long)"]
    V2["2.5.0: charge(long, String)"] --> R["runtime: charge(long)<br/>not found"]
    M --> R
    R --> FIX["@JvmOverloads keeps<br/>charge(long) in 2.5.0"]
```

On iOS, distributing binary frameworks requires **library evolution** (`BUILD_LIBRARY_FOR_DISTRIBUTION`), which produces a stable `.swiftinterface`. With it, public structs and enums are **resilient** by default: the SDK can add stored properties and enum cases later, and client code must handle unknown enum cases with `@unknown default`. Types marked `@frozen` give up that flexibility for speed.

**Tooling:** JetBrains' binary-compatibility validator (being built into the Kotlin Gradle plugin as ABI validation) and Metalava dump the public API to a file checked into the repository; CI fails when it changes unexpectedly. On Swift, `swift package diagnose-api-breaking-changes` compares APIs between versions.

### Semantic Versioning

<!-- diagram: diagrams/06-semver.mmd -->
```mermaid
flowchart TB
    C["release contents"] --> B{"breaking change?"}
    B -->|"yes"| MAJ["MAJOR · 3.0.0"]
    B -->|"no"| A{"new API?"}
    A -->|"yes"| MIN["MINOR · 2.5.0"]
    A -->|"no"| PAT["PATCH · 2.4.2"]
```

| Part | Bump when | Merchants can |
| ---- | --------- | ------------- |
| **MAJOR** (3.0.0) | Any source or binary break | Plan a migration |
| **MINOR** (2.5.0) | New, backward-compatible API | Upgrade freely |
| **PATCH** (2.4.2) | Backward-compatible fixes | Upgrade immediately |

Merchants declare ranges like `^2.4.0` (`>=2.4.0 <3.0.0`) in pub and npm, and package managers pick versions inside them. A breaking change in a minor release silently breaks everyone who trusted the range.

### Deprecation

<!-- diagram: diagrams/11-deprecation.mmd -->
```mermaid
flowchart TB
    A["2.6: add checkout()"] --> D["deprecate startPayment()<br/>compiler warning + docs"]
    D --> W["2.6 → 2.9: both work<br/>telemetry tracks usage"]
    W --> R["3.0: remove startPayment()"]
```

APIs are never removed suddenly. The replacement ships first; the old API is marked deprecated (with a compiler warning naming the replacement) for a published period — for example, at least two minor versions or six months; SDK telemetry shows who still calls it; removal happens only in the next major version, with a migration guide.

### Dependencies

<!-- diagram: diagrams/07-dependency-conflict.mmd -->
```mermaid
flowchart TB
    APP["merchant app"] --> OK4["OkHttp 4.12"]
    APP --> SDK["PayFlow SDK"]
    SDK --> OK5["OkHttp 5.x"]
    OK4 --> RES["Gradle resolves<br/>one version: 5.x"]
    OK5 --> RES
    RES --> X["merchant code built for 4.x<br/>may break"]
```

* **Gradle** resolves each library to a single version for the whole app, by default the highest requested. If the SDK needs OkHttp 5 and the app (or another SDK) is written against OkHttp 4, one of them runs against a version it wasn't built for.
* **Swift Package Manager** also allows only one version of each package; incompatible requirements fail resolution, blocking the merchant's build.

Rules:

* Depend on as little as possible; prefer platform APIs (`HttpURLConnection`/`URLSession`) or a small internal implementation for simple needs.
* When a dependency is worth it, support a wide, compatible version range and test against the oldest and newest.
* Avoid exposing dependency types in your public API — then you can't change them without a major version.
* **Shading** (relocating a private copy of a library into your package) avoids conflicts but duplicates code and size; reserve it for small libraries.

### Initialization, Threading and Errors

* **Initialization** stores configuration and nothing else. Network, disk and heavy objects are created on first use. Auto-initialization (a content provider on Android) must be optional, or avoided.
* **Threading:** all public methods are safe to call from the main thread and return quickly; work runs on the SDK's own threads or the caller's coroutine context; callbacks arrive on the main thread, exactly once.
* **Errors:** the SDK never throws into host code from callbacks or async APIs. Failures are typed values with stable error codes and human-readable messages.
* **Kill switches:** remote configuration can disable a problematic feature (a new payment method) without a new SDK release.

### Size

Every SDK has a **size budget**: the download-size increase measured in a sample app after the host's R8 or Swift optimizations. Techniques: modular artifacts (core plus optional payment methods), no bundled fonts or large images, vector assets, consumer R8 rules that keep only what's needed, and no unused dependencies.

### Distribution

<!-- diagram: diagrams/09-artifacts.mmd -->
```mermaid
flowchart TB
    SRC["PayFlow source"] --> AAR["Android: AAR + POM<br/>R8 rules · Maven"]
    SRC --> XC["iOS: XCFramework<br/>privacy manifest · SPM"]
    AAR ~~~ PUB["Flutter: federated<br/>plugin · pub.dev"]
    XC ~~~ NPM["React Native: npm<br/>codegen spec"]
    SRC --> PUB
    SRC --> NPM
```

| Platform | Package | Channel | Must include |
| -------- | ------- | ------- | ------------ |
| Android | AAR + POM | Maven Central (signed) | Consumer R8/ProGuard rules, sources jar, dependency metadata, Baseline Profile |
| iOS | XCFramework (or source) | Swift Package Manager; CocoaPods (whose central Specs repository is being made read-only) | Privacy manifest (`PrivacyInfo.xcprivacy`), code signature, library-evolution `.swiftinterface`, dSYMs |
| Flutter | Federated plugin packages | pub.dev | Platform interface package, per-platform implementations |
| React Native | npm package | npm | Codegen spec, `peerDependencies` on `react-native`, native code for both platforms |

---

## 5. SDK Representation

### The Public API Is a Checked-In File

```
// payflow-sdk/api/payflow-sdk.api  (generated, reviewed in every pull request)
public final class com/payflow/sdk/PayFlow {
	public static final fun initialize (Landroid/content/Context;Lcom/payflow/sdk/PayFlowConfig;)V
	public static final fun startCheckout (Landroid/app/Activity;Ljava/lang/String;Lcom/payflow/sdk/CheckoutCallback;)V
	public static final fun startCheckout (Landroid/app/Activity;Ljava/lang/String;Lcom/payflow/sdk/CheckoutCallback;Ljava/lang/String;)V
}
```

Any pull request that changes this file is, by definition, an API change and gets extra review: is it additive (minor) or breaking (major)?

### Anatomy of an SDK Release

| Element | Purpose |
| ------- | ------- |
| Public API dump | Detects accidental API changes |
| Version and changelog | Tells merchants what changed and whether it's safe |
| Compatibility matrix | Supported OS versions, Kotlin/Swift/Flutter/RN versions |
| Size report | Download-size impact in a reference app |
| Performance report | Startup and checkout timings in a reference app |
| Privacy declarations | Data collected, required-reason APIs, privacy manifest |
| Migration guide | For deprecations and major versions |

### Runtime Caveats

* **JVM / ART:** the host's R8 shrinks and renames SDK classes; anything accessed by reflection or serialization needs consumer keep rules shipped in the AAR.
* **Swift:** library evolution adds indirection to non-frozen types; the cost is small, and the flexibility is essential for binary SDKs.
* **Dart VM:** a Flutter plugin's Dart code is compiled into the host app; breaking Dart API changes affect source compatibility only, but native-side changes follow Android and iOS rules.
* **Hermes:** a React Native SDK's JS is bundled into the host's bundle; native parts must match the host's React Native version and architecture ([React Native](../react-native/README.md)).

---

## 6. Step-by-Step Execution

PayFlow re-runs the 2.5.0 release — adding an optional `currency` parameter — with a proper pipeline.

<!-- diagram: diagrams/08-release-pipeline.mmd -->
```mermaid
flowchart TB
    PR["change merged"] --> API["API diff · binary check"]
    API --> SZ["size diff in sample app"]
    SZ --> IT["integration tests<br/>across OS and host versions"]
    IT --> BETA["beta to design partners"]
    BETA --> GA["general availability<br/>monitor by SDK version"]
```

**Step 1 — The change:** An engineer changes `fun charge(amountPaise: Long)` to `fun charge(amountPaise: Long, currency: String = "INR")`. Kotlin callers still compile — it's source compatible.

**Step 2 — API check:** CI regenerates the public API dump. The diff shows `charge(J)` removed and `charge(JLjava/lang/String;)` added. The check fails: removing a signature is a binary break, not allowed in a minor version.

**Step 3 — Fix:** The engineer adds `@JvmOverloads`, which generates the old `charge(long)` overload alongside the new one. The API dump now shows only an **addition**. CI passes ([Kotlin example](#10-kotlin-example) shows the real failure and fix).

<!-- diagram: diagrams/10-worked-example.mmd -->
```mermaid
flowchart TB
    CH["add currency param"] --> CK["ABI check fails:<br/>charge(long) removed"]
    CK --> FX["add @JvmOverloads ·<br/>check passes"]
    FX --> SZ["size +40 KB · OK"]
    SZ --> BT["beta merchants · no<br/>new crashes"]
    BT --> GA["2.5.0 GA · staged"]
```

**Step 4 — Dependency check:** The OkHttp upgrade is a new major version, which would force merchants onto it. The team reverts to the existing compatible OkHttp range and schedules the upgrade for PayFlow 3.0.

**Step 5 — Size check:** CI builds a reference merchant app with R8, with and without the SDK. The increase is +40 KB versus 2.4.1, within budget. The bundled payment-method resources move to an optional module.

**Step 6 — Integration tests:** Sample apps on several host configurations — minimum and latest Android and iOS versions, different Kotlin versions, R8 full mode, a Flutter host and a React Native host — run checkout end to end on a device farm.

**Step 7 — Beta:** Design-partner merchants receive 2.5.0-beta.1 and ship it to internal testers. SDK telemetry, tagged with the SDK version, shows no new errors or startup regressions.

**Step 8 — Release:** 2.5.0 is published with a changelog ("Added: optional `currency` parameter. No breaking changes."), size and performance reports, and an updated privacy manifest. Dashboards compare crash and error rates for 2.5.0 against 2.4.1 as merchants adopt it.

---

## 7. Time Complexity

An SDK's "time cost" is mostly what it adds to the host:

| Cost | Target | Grows with |
| ---- | -----: | ---------- |
| `initialize()` on the main thread | Effectively zero (store config) | Anything done eagerly: I/O, network, class loading |
| First use (lazy initialization) | Small, off the main thread | Size of the object graph built |
| Per-call overhead | Constant | Validation, logging, thread hops |
| Callback delivery | One main-thread post | — |
| Host build time | Minimal | Annotation processors, code generation, large dependency trees |

The [Performance](../performance/README.md#7-time-complexity) chapter's critical-path rule applies directly: any work the SDK does before the host's first frame is on the host's critical path. That's why `initialize()` should do nothing expensive, and why first-use initialization should start when the feature is about to be needed (for example, when the cart screen opens), not at app launch.

---

## 8. Space Complexity

| Item | Budget (example) | How to control |
| ---- | ---------------: | -------------- |
| Download-size increase (per ABI, after R8) | < 1.5 MB | Modular artifacts, no bundled assets, consumer R8 rules |
| Native libraries | Avoid, or per-ABI only | App Bundles split ABIs; keep C/C++ small |
| Memory at idle | ~0 | Nothing allocated before first use |
| Memory during checkout | < 30 MB | Release UI and caches after the flow |
| Transitive dependencies | Few, compatible ranges | Prefer platform APIs |

Size is measured, not estimated: build a reference app with and without the SDK, with release optimizations, and compare download sizes per device configuration.

---

## 9. Advantages and Risks

**Advantages of disciplined SDK engineering:**

* Merchants upgrade confidently within a major version, so fixes reach users quickly.
* Fewer support escalations and integration failures.
* Small, fast SDKs are chosen over heavier competitors.
* Privacy and store compliance are handled once, centrally.

**Risks:**

* **Binary breaks** — default parameters, interface methods, data class changes.
* **Dependency conflicts** — new major versions of shared libraries.
* **Eager initialization** — startup cost and crashes before the host's first frame.
* **Crashing the host** — exceptions escaping into host code, leaked Activities, main-thread work.
* **Size creep** — every feature bundled for every merchant.
* **Obfuscation issues** — missing consumer keep rules break reflection under R8.
* **Privacy gaps** — undeclared data collection or missing privacy manifests blocking App Store review.
* **Long tails** — old SDK versions live in apps for years; security fixes need backports.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

A real binary-compatibility failure. A merchant library is compiled against PayFlow 2.4.0, then run with two candidate 2.5.0 builds.

```kotlin
// PayFlow SDK 2.4.0
package com.payflow.sdk

object PayFlow {
    /** Charges [amountPaise]; returns a payment id. */
    fun charge(amountPaise: Long): String = "pay_${amountPaise}_INR"
}
```

```kotlin
// PayFlow SDK 2.5.0 — "just adds an optional parameter"
package com.payflow.sdk

object PayFlow {
    fun charge(amountPaise: Long, currency: String = "INR"): String = "pay_${amountPaise}_$currency"
}
```

```kotlin
// PayFlow SDK 2.5.0 — keeps the old signature in the binary
package com.payflow.sdk

object PayFlow {
    @JvmOverloads
    fun charge(amountPaise: Long, currency: String = "INR"): String = "pay_${amountPaise}_$currency"
}
```

```kotlin
// A merchant app (or another library) compiled against PayFlow 2.4.0
import com.payflow.sdk.PayFlow

fun main() {
    println(PayFlow.charge(49_900))
}
```

Running the merchant code, compiled once against 2.4.0, with each SDK build on the classpath:

```
== merchant compiled against 2.4.0, running with 2.4.0
pay_49900_INR
== merchant compiled against 2.4.0, running with 2.5.0 (default parameter)
Exception in thread "main" java.lang.NoSuchMethodError: 'java.lang.String com.payflow.sdk.PayFlow.charge(long)'
	at MerchantKt.main(merchant.kt:5)
== merchant compiled against 2.4.0, running with 2.5.0 (@JvmOverloads)
pay_49900_INR
```

What happens internally:

* Kotlin compiles a default parameter into **one** JVM method, `charge(long, String)`, plus a synthetic helper `charge$default(...)` that fills in defaults. Callers compiled against 2.5.0 call the helper; callers compiled against 2.4.0 still reference `charge(long)`, which no longer exists — hence `NoSuchMethodError` at runtime.
* `@JvmOverloads` tells the compiler to also emit `charge(long)`, which forwards to the full method. `javap` on the fixed build shows all three: `charge(long, java.lang.String)`, `charge$default(...)` and `charge(long)`.
* A source-level test suite can't catch this, because the tests are recompiled. Only an API dump check or running old compiled clients against the new build reveals it.

---

## 11. Dart Example

Semantic versioning as code: compute the next version from a release's changes, and check what a caret constraint accepts.

```dart
/// A semantic version: MAJOR.MINOR.PATCH.
class Version implements Comparable<Version> {
  const Version(this.major, this.minor, this.patch);
  factory Version.parse(String s) {
    final p = s.split('.').map(int.parse).toList();
    return Version(p[0], p[1], p[2]);
  }
  final int major, minor, patch;

  @override
  int compareTo(Version o) =>
      major != o.major ? major - o.major : minor != o.minor ? minor - o.minor : patch - o.patch;
  @override
  String toString() => '$major.$minor.$patch';
}

enum Change { bugFix, addedApi, removedOrChangedApi }

/// The next version a release must have, given the most serious change it contains.
Version nextVersion(Version current, Iterable<Change> changes) {
  if (changes.contains(Change.removedOrChangedApi)) return Version(current.major + 1, 0, 0);
  if (changes.contains(Change.addedApi)) return Version(current.major, current.minor + 1, 0);
  return Version(current.major, current.minor, current.patch + 1);
}

/// Caret constraint as used by pub (and npm for versions ≥ 1.0.0): ^2.4.0 means >=2.4.0 <3.0.0.
bool allowsCaret(Version base, Version candidate) =>
    candidate.compareTo(base) >= 0 && candidate.major == base.major;

void main() {
  final current = Version.parse('2.4.1');
  print(nextVersion(current, [Change.bugFix]));                          // 2.4.2
  print(nextVersion(current, [Change.bugFix, Change.addedApi]));         // 2.5.0
  print(nextVersion(current, [Change.addedApi, Change.removedOrChangedApi])); // 3.0.0

  final constraint = Version.parse('2.4.0');                             // merchant declares ^2.4.0
  for (final v in ['2.3.9', '2.4.0', '2.9.3', '3.0.0']) {
    print('^$constraint accepts $v: ${allowsCaret(constraint, Version.parse(v))}');
  }
}
```

Output:

```
2.4.2
2.5.0
3.0.0
^2.4.0 accepts 2.3.9: false
^2.4.0 accepts 2.4.0: true
^2.4.0 accepts 2.9.3: true
^2.4.0 accepts 3.0.0: false
```

* The most serious change decides the bump; a release with one breaking change is a major release no matter how many fixes it contains.
* `^2.4.0` accepts every 2.x release from 2.4.0 up. That's why a breaking change shipped as 2.5.0 reaches merchants automatically — the range promised it was safe.
* For `0.x` versions, pub and npm treat the minor number as breaking (`^0.4.0` means `<0.5.0`), which is one reason SDKs should reach 1.0 before wide adoption.

---

## 12. Android Example

PayFlow's Android public API: a builder-based configuration, results as values, Java-friendly overloads, lazy initialization and a main-thread callback contract.

```kotlin
package com.payflow.sdk

import android.app.Activity
import android.content.Context
import android.os.Handler
import android.os.Looper
import java.util.concurrent.Executors

/** Immutable configuration; new options get defaults so existing callers keep compiling. */
class PayFlowConfig private constructor(
    val publishableKey: String,
    val environment: Environment,
    val telemetryEnabled: Boolean,
) {
    enum class Environment { SANDBOX, PRODUCTION }

    /** Java-friendly builder: adding a setter later is a compatible change. */
    class Builder(private val publishableKey: String) {
        private var environment = Environment.PRODUCTION
        private var telemetryEnabled = true
        fun environment(value: Environment) = apply { environment = value }
        fun telemetryEnabled(value: Boolean) = apply { telemetryEnabled = value }
        fun build() = PayFlowConfig(publishableKey, environment, telemetryEnabled)
    }
}

/** Every outcome is a value; the SDK never throws into the merchant's code. */
sealed class CheckoutResult {
    class Pending(val paymentId: String) : CheckoutResult()
    object Cancelled : CheckoutResult()
    class Failed(val code: String, val message: String) : CheckoutResult()
}

fun interface CheckoutCallback { fun onResult(result: CheckoutResult) }

object PayFlow {
    @Volatile private var config: PayFlowConfig? = null
    @Volatile private var appContext: Context? = null
    private val worker = Executors.newSingleThreadExecutor { r -> Thread(r, "payflow-sdk") }
    private val main = Handler(Looper.getMainLooper())

    /** Cheap and idempotent: stores config only. No network, disk or threads at app start. */
    @JvmStatic
    fun initialize(context: Context, config: PayFlowConfig) {
        this.config = config
        appContext = context.applicationContext        // never hold an Activity: it would leak
    }

    /** Callbacks always arrive on the main thread, exactly once. */
    @JvmStatic
    @JvmOverloads
    fun startCheckout(activity: Activity, orderToken: String, callback: CheckoutCallback, locale: String? = null) {
        val cfg = config ?: return callback.onResult(CheckoutResult.Failed("NOT_INITIALIZED", "Call PayFlow.initialize first"))
        worker.execute {
            val result = try {
                CheckoutResult.Pending("pay_${orderToken.takeLast(6)}_${cfg.environment}_${locale ?: "default"}")   // stand-in for the real flow
            } catch (e: Exception) {
                CheckoutResult.Failed("INTERNAL", e.message ?: "Unexpected error")
            }
            main.post { if (!activity.isFinishing) callback.onResult(result) }
        }
    }
}
```

What happens internally:

* The builder and private constructor mean new options never change a public constructor's signature — a common binary break with data classes.
* Result classes are plain classes, not `data class`es: adding a field to a public data class changes its constructor, `copy` and `componentN` methods, breaking binaries.
* `@JvmStatic` gives Java callers `PayFlow.initialize(...)` instead of `PayFlow.INSTANCE.initialize(...)`; `@JvmOverloads` keeps the 3-argument `startCheckout` when the optional `locale` is added.
* The executor's thread is created lazily on the first `execute`, so `initialize` does no thread or I/O work at app start. Callbacks are posted to the main looper; the `isFinishing` check avoids delivering results to a closing screen. (A production SDK also handles configuration changes and process death, as in [Android §16](../android/README.md#16-fintech-example).)
* The AAR ships `consumer-rules.pro` (via `consumerProguardFiles`) with keep rules for anything accessed reflectively, so the merchant's R8 doesn't strip it.

---

## 13. Flutter Example

A federated Flutter plugin: an app-facing package delegates to a platform interface that platform packages implement.

```dart
import 'package:flutter/services.dart';
import 'package:plugin_platform_interface/plugin_platform_interface.dart';

/// payflow_platform_interface: the contract every platform implementation extends.
abstract class PayFlowPlatform extends PlatformInterface {
  PayFlowPlatform() : super(token: _token);
  static final Object _token = Object();

  static PayFlowPlatform _instance = MethodChannelPayFlow();
  static PayFlowPlatform get instance => _instance;

  /// Platform packages (payflow_android, payflow_ios, payflow_web) register themselves here.
  static set instance(PayFlowPlatform value) {
    PlatformInterface.verifyToken(value, _token);   // must extend, not implement, so new methods stay compatible
    _instance = value;
  }

  /// New methods get a default body, so existing platform implementations keep compiling.
  Future<String?> startCheckout(String orderToken) =>
      throw UnimplementedError('startCheckout() has not been implemented.');
}

/// Default implementation over a method channel.
class MethodChannelPayFlow extends PayFlowPlatform {
  static const _channel = MethodChannel('payflow');

  @override
  Future<String?> startCheckout(String orderToken) =>
      _channel.invokeMethod<String>('startCheckout', {'orderToken': orderToken});
}

/// payflow (the app-facing package): a small, stable API that delegates to the platform.
class PayFlow {
  static Future<String?> startCheckout(String orderToken) =>
      PayFlowPlatform.instance.startCheckout(orderToken);
}
```

* **Federation** splits a plugin into an app-facing package (`payflow`), a platform interface package (`payflow_platform_interface`) and per-platform packages (`payflow_android`, `payflow_ios`). Platforms can be added or released independently.
* `verifyToken` ensures implementations **extend** the base class rather than **implement** it. Because they inherit default method bodies, adding a method to the interface is a non-breaking change — the same evolution problem as adding a method to a Java interface, solved by convention.
* Merchants depend only on `payflow`; its Dart API follows semantic versioning, and native changes follow the Android and iOS rules above ([Flutter](../flutter/README.md#16-fintech-example)).

---

## 14. iOS Example

A Swift SDK built with library evolution: resilient types that can grow, deprecations with a named replacement, and clients that handle future enum cases.

```swift
import Foundation

/// Public configuration. Not @frozen: new stored properties can be added in later releases.
public struct PayFlowConfiguration: Sendable {
    public var publishableKey: String
    public var environment: Environment
    public var telemetryEnabled: Bool

    public enum Environment: Sendable { case sandbox, production }

    public init(publishableKey: String, environment: Environment = .production, telemetryEnabled: Bool = true) {
        self.publishableKey = publishableKey
        self.environment = environment
        self.telemetryEnabled = telemetryEnabled
    }
}

/// Non-frozen enum: a future release may add cases (e.g. `.requiresAction`),
/// so clients must handle unknown cases.
public enum CheckoutResult: Sendable {
    case pending(paymentId: String)
    case cancelled
    case failed(code: String, message: String)
}

public final class PayFlow: Sendable {
    public static let shared = PayFlow()
    private init() {}

    public func checkout(orderToken: String) async -> CheckoutResult {
        .pending(paymentId: "pay_\(orderToken.suffix(6))")             // stand-in for the real flow
    }

    @available(*, deprecated, renamed: "checkout(orderToken:)", message: "Will be removed in 4.0")
    public func startPayment(orderToken: String) async -> CheckoutResult {
        await checkout(orderToken: orderToken)
    }
}
```

A merchant's code handles results, including cases added in future SDK versions:

```swift
import PayFlowSDK

func handle(_ result: CheckoutResult) -> String {
    switch result {
    case .pending(let id): return "processing \(id)"
    case .cancelled: return "cancelled"
    case .failed(let code, _): return "failed \(code)"
    @unknown default: return "update the app"        // a newer SDK added a case
    }
}
```

* Compiled with `-enable-library-evolution` (Xcode's `BUILD_LIBRARY_FOR_DISTRIBUTION`), the SDK emits a `.swiftinterface`, so the binary framework works with apps built by newer Swift compilers.
* Because `CheckoutResult` isn't `@frozen`, a client `switch` without `@unknown default` gets the compiler warning *"switch covers known cases, but 'CheckoutResult' may have additional unknown values; this is an error in the Swift 6 language mode"*. The SDK can add `.requiresAction` in 3.1 without breaking anyone.
* `@available(*, deprecated, renamed:)` produces a warning with a fix-it pointing to `checkout(orderToken:)`, starting the deprecation clock.
* The XCFramework also ships `PrivacyInfo.xcprivacy` declaring collected data types and any required-reason APIs (such as `UserDefaults`), and is code-signed so apps can verify its origin.

---

## 15. React Native Example

The JavaScript face of PayFlow's React Native SDK: a thin, typed wrapper over the TurboModule ([React Native §16](../react-native/README.md#16-fintech-example)) that never throws into merchant code.

```ts
import { Platform } from 'react-native';
import Native from './NativePayFlow';

/** Stable error codes merchants can switch on; new codes may be added in minor versions. */
export type PayFlowErrorCode = 'NOT_INITIALIZED' | 'NETWORK' | 'DECLINED' | 'UNSUPPORTED_PLATFORM' | (string & {});

export type CheckoutOutcome =
  | { status: 'pending'; paymentId: string }
  | { status: 'cancelled' }
  | { status: 'failed'; code: PayFlowErrorCode };

/** The public JS API: a thin, typed wrapper that never throws into merchant code. */
export async function startCheckout(orderToken: string, idempotencyKey: string): Promise<CheckoutOutcome> {
  if (Platform.OS !== 'android' && Platform.OS !== 'ios') return { status: 'failed', code: 'UNSUPPORTED_PLATFORM' };
  try {
    const r = await Native.startCheckout(orderToken, idempotencyKey);
    if (r.status === 'pending' && r.paymentId) return { status: 'pending', paymentId: r.paymentId };
    if (r.status === 'cancelled') return { status: 'cancelled' };
    return { status: 'failed', code: r.status };
  } catch (e: unknown) {
    const code = typeof e === 'object' && e !== null && 'code' in e ? String((e as { code: unknown }).code) : 'NETWORK';
    return { status: 'failed', code };
  }
}
```

* The `(string & {})` member keeps autocomplete for known codes while telling merchants that new codes can appear — the TypeScript equivalent of Swift's `@unknown default`.
* The package declares `react-native` as a **peer dependency** (the host provides it) and includes a `codegenConfig` in `package.json`, so the host's build generates the native glue for its own React Native version.
* The native modules wrap the same Android and iOS SDKs, so fixes land in one core; the JS layer follows semantic versioning on its own API.

---

## 16. FinTech Example

### What Makes a Payments SDK Special

| Requirement | Design |
| ----------- | ------ |
| Card data never touches the host | The SDK's own native card UI; the host receives only a token or payment ID — the host's compliance scope stays small |
| Never charge twice | Idempotency keys on every payment request; retries reuse them ([Reliability](../../08-system-design/reliability/README.md)) |
| Never claim success without the server | Results are `Pending(paymentId)`; the merchant's server confirms via webhook ([Payment System](../../08-system-design/payment-system/README.md)) |
| Long support windows | Old major versions get security fixes for a published period, because merchants update slowly |
| Remote control | Per-payment-method kill switches and minimum-version enforcement for critical security fixes |
| Secure transport | TLS with a pinning strategy that has backup pins and a remote override, so a certificate rotation can't brick old SDK versions |
| Tamper resistance | Server-side verification; device attestation where available; nothing secret embedded in the SDK |

The deepest rule: **the SDK is a client like any other** — it can be decompiled and modified, so the server must enforce everything that matters.

---

## 17. EdTech Example

### EduVerse's Third-Party SDK Intake

EduVerse embeds SDKs for video, crash reporting and analytics. Every new SDK goes through an intake review:

<!-- diagram: diagrams/12-intake.mmd -->
```mermaid
flowchart TB
    S["proposed SDK"] --> C1["size and startup cost"]
    S --> C2["dependencies · conflicts"]
    S --> C3["privacy · data collected"]
    C1 --> G{"within budgets?"}
    C2 --> G
    C3 --> G
    G -->|"yes"| W["wrap behind own interface<br/>lazy init · kill switch"]
    G -->|"no"| X["reject or negotiate"]
```

| Check | Pass criteria |
| ----- | ------------- |
| Size | Measured download-size increase within the team's budget |
| Startup | No main-thread work at launch; auto-initialization can be disabled |
| Dependencies | No conflicting major versions; few transitive libraries |
| Stability | Crash-free in a test build; vendor's release notes show compatible versioning |
| Privacy | Data collected is documented, matches EduVerse's policies for minors, privacy manifest present |
| Control | Wrapped behind EduVerse's own interface; remote kill switch; can be removed without touching features |
| Maintenance | Active releases; support for EduVerse's minimum OS versions |

Wrapping each SDK behind an internal interface means EduVerse can initialize it lazily, stub it in tests and benchmarks, and replace the vendor later without touching feature code.

---

## 18. AI Example

### Designing an On-Device AI SDK

If EduVerse packaged its tutor as an SDK for partner apps:

* **Separate model delivery from code.** The SDK artifact stays small; models download on demand with their own versions, checksums and storage rules ([Offline-First](../offline-first/README.md)). API versions and model versions evolve independently.
* **Capability detection.** `TutorSdk.capabilities()` reports whether the device can run the model (memory, NPU, OS version), so hosts can fall back to a server model or hide the feature.
* **Streaming APIs, idiomatic per platform.** `Flow<String>` in Kotlin, `AsyncThrowingStream<String, Error>` in Swift, `Stream<String>` in Dart, an event subscription in React Native — all cancellable, because a student leaving the screen must stop generation.
* **Resource contracts.** Document peak memory, and release the model on memory pressure and when idle ([Android §18](../android/README.md#18-ai-example), [iOS §18](../ios/README.md#18-ai-example)).
* **Privacy by default.** On-device processing, no prompt logging unless the host opts in, and clear declarations for app-store privacy forms.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing a payments SDK used by thousands of apps, you would check every release's public API for binary breaks and publish size and compatibility reports. |
| **Adyen** | If designing SDKs across many platforms, you would keep one payment core per OS and generate thin bindings for each framework. |
| **Razorpay** | If designing a checkout SDK for merchants on old Android versions, you would keep a long support window and backport security fixes to older majors. |
| **Juspay** | If designing a payments SDK that merchants update slowly, you would add remote kill switches per payment method and minimum-version enforcement for security fixes. |
| **Cashfree** | If designing SDKs for Flutter and React Native merchants, you would publish federated and TurboModule packages over shared native SDKs. |
| **Google** | If designing guidance for third-party SDKs, you would require lazy initialization and documented data collection. |

---

## 20. Architecture Insight

A Staff Engineer treats an SDK's public API and runtime behaviour as **contracts with thousands of teams** who can't be coordinated.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| API size | Rich API — flexible for merchants | Minimal API — easier to keep compatible |
| Dependencies | Use popular libraries — faster development | Few or none — fewer conflicts, more code to own |
| Packaging | One artifact — simple | Modular artifacts — smaller apps, more combinations to test |
| Breaking changes | Fix design mistakes quickly | Deprecate, then break only in majors — slower, trusted |
| Distribution | Source — transparent, compiler-version-proof | Binary — faster builds, needs library evolution and signing |

How experienced teams apply this:

* **API dumps in the repository**, checked on every pull request; breaking changes need explicit approval and a major version.
* **Reference host apps** in CI measuring size, startup and integration on many configurations.
* **A published support policy**: supported OS versions, support windows for majors, deprecation periods.
* **Telemetry by SDK version** (opt-in and privacy-reviewed) to see adoption, errors and deprecated-API usage.
* **No surprises**: lazy initialization, no main-thread work, no exceptions into host code, documented threading.

Experienced engineers ask:

> "If a merchant upgrades without reading the changelog, what is the worst thing this release can do to their app?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's `startPayment(orderToken:)` API is poorly named; the team wants it to be `checkout(orderToken:)` everywhere. The SDK is at version 2.5.

**Should the team:**

* **Option A** — Rename it in 2.6, since the change is small and the new name is clearly better?
* **Option B** — Add `checkout(orderToken:)` in 2.6, deprecate `startPayment` with a warning naming the replacement, track its usage, and remove it in 3.0 with a migration guide?

<!-- diagram: diagrams/13-rename-decision.mmd -->
```mermaid
flowchart TB
    Start["startPayment should<br/>become checkout"] --> A
    Start --> B
    subgraph A["Option A — rename in 2.6"]
        A1["old name gone"] --> A2["merchant builds break ·<br/>compiled libraries crash"]
    end
    subgraph B["Option B — deprecate"]
        B1["add checkout · deprecate<br/>startPayment"] --> B2["remove in 3.0 ·<br/>migration guide"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A breaks source compatibility for every merchant who upgrades within `^2.5.0`, and breaks binary compatibility for every compiled library that calls the old name — producing build failures and runtime crashes in a release labelled as safe. Merchants learn not to trust minor versions and stop upgrading, which means security fixes stop reaching users.

Option B costs a little: two names for a few releases, and a migration guide. Merchants see a compiler warning with a fix-it, migrate at their own pace, and telemetry shows when usage of the old name is low enough. Version 3.0 then removes it, bundled with other planned breaking changes, so merchants migrate once.

Production SDK teams choose **Option B**.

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

* An SDK runs inside other people's apps, sharing their process, main thread, startup, dependencies and download size.
* Keep the public API small, typed and idiomatic; use configuration objects and result values; document threading.
* Binary compatibility is separate from source compatibility: Kotlin default parameters, interface methods and data classes break binaries; `@JvmOverloads` and library evolution help.
* Semantic versioning is a promise: breaking changes only in major versions, after a deprecation period.
* Minimize dependencies; one version of each library exists per app.
* Initialize lazily, never block the main thread, never throw into host code, and stay within a measured size budget.
* Ship with API checks, size reports, privacy manifests and staged releases, and monitor by SDK version.

**Next chapters:** [SDK Design Interview](../../09-interview/sdk-design/README.md) · [Kotlin Multiplatform](../kotlin-multiplatform/README.md) · [Performance](../performance/README.md)

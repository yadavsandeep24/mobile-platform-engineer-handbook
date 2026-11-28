# SDK Design Interviews

> **Volume 9 – Interview**
>
> *"An app has users. An SDK has developers — and every mistake in its API ships inside thousands of other apps."*

---

## 1. Introduction

PayFlow is interviewing a staff-level mobile engineer for its SDK team. The prompt:

> *"Design PayFlow's mobile checkout SDK that merchants embed in their Android and iOS apps."*

**Candidate A** lists features. A `PayFlow` singleton with 40 public methods, initialized with an `Activity`. A callback interface the merchant registers globally. Debug logging that prints the full request, card details included. A dependency on the latest versions of three popular networking and JSON libraries.

Every one of those decisions is a problem. The singleton holding an `Activity` leaks it. A global callback is lost when the process dies. The logs put card numbers in the merchant's crash reports. The dependencies clash with whatever versions the merchant already uses.

**Candidate B** starts with a question: *"Who integrates this, and what do their first ten lines of code look like?"* They write the integration snippet first, then design a small public API to support it: one initialization call, one way to present checkout, a closed set of result types. They spell out which thread callbacks arrive on, how the SDK survives rotation and process death, what it adds to app size and startup time, what it logs (no personal or card data), and how it will evolve without breaking merchants who never update.

<!-- diagram: diagrams/01-two-designs.mmd -->
```mermaid
flowchart TB
    Q["Design PayFlow's<br/>checkout SDK"]
    Q --> A["Candidate A<br/>a singleton with 40 public<br/>methods and Activity in init"]
    Q --> B["Candidate B<br/>starts with the merchant's<br/>first ten lines of code"]
    A --> AR["Leaks, hard to evolve,<br/>hard to integrate"]
    B --> BR["Small surface, clear threading,<br/>versioned, observable"]
```

An **SDK** (software development kit) is a library other developers embed in their apps. An **SDK design interview** asks you to design one — its public API, its behaviour inside a host app, and how it evolves. It's common for roles on payments, analytics, maps, ads, chat, video and platform teams, and it tests a different skill from app development: **designing for developers you'll never meet, in apps you don't control.**

This chapter connects to [References](../../01-computer-science-foundations/06-references/README.md) (leaks and lifecycle), [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) (threading contracts) and [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md) (footprint budgets).

### Learning Objectives

After completing this chapter, you will be able to:

* Explain why SDK design is different from app design: you run inside someone else's process.
* Apply a seven-step framework, starting from the integrator's first ten lines.
* Design a small, typed, hard-to-misuse public API in Kotlin, Swift, Dart and TypeScript.
* Define threading, lifecycle and error contracts explicitly.
* Budget an SDK's footprint: app size, startup time, memory and dependencies.
* Explain source versus binary compatibility, semantic versioning and deprecation.
* Design security, privacy and observability for code running in apps you don't own.

---

## 2. Why Do Companies Run SDK Design Rounds?

### You Run in Someone Else's House

An app team controls its whole app. An SDK team controls only its own code, which runs **inside the host app's process**: on its main thread, in its memory, adding to its download size and startup time. If the SDK crashes, the host app crashes — and the merchant's users leave the one-star review.

<!-- diagram: diagrams/02-sdk-in-host.mmd -->
```mermaid
flowchart TB
    subgraph Host["Merchant app process"]
        direction TB
        H["Merchant's own code"]
        S["PayFlow SDK"]
        O["Other SDKs<br/>analytics, ads, maps"]
        Shared["Shared: main thread · memory ·<br/>app size · startup time · crashes"]
        H --- Shared
        S --- Shared
        O --- Shared
    end
```

### Public APIs Are Forever

Once a public method ships in a popular SDK, thousands of apps call it. Changing or removing it breaks all of them, and merchants update SDKs slowly — some never. An observation often called **Hyrum's Law** says that with enough users, every observable behaviour of an API ends up being depended on by somebody, documented or not.

So SDK teams need engineers who:

* Design the smallest API that does the job.
* Make wrong usage hard (types, required parameters, safe defaults).
* State the contract — threads, lifecycle, errors — explicitly.
* Think about compatibility and deprecation from day one.
* Treat developer experience as a product.

> **Clarification:** Some companies fold SDK design into the system design round. The framework here works in either: when asked to "design X" for a company whose product is an SDK, cover the developer-facing API, not just the backend.

---

## 3. Problem Statement

> **How do you design a library that thousands of developers can integrate correctly, that behaves well inside apps you don't control, and that can evolve for years without breaking them?**

### EduVerse

EduVerse partners with school apps that want to embed its video lessons and AI tutor. Those apps have their own design systems, analytics and login. An EduVerse SDK must fit into all of them — themeable, light, respectful of the host's privacy obligations to children — without forcing a rewrite.

### PayFlow

PayFlow's checkout SDK sits on the most sensitive screen in a merchant's app. It must never double-charge, never leak card data, never block the main thread, and keep working on merchants' apps that haven't updated the SDK in two years. Its API is effectively PayFlow's product for developers.

### Engineering Challenge

| SDK type | The hard part |
| -------- | ------------- |
| Payments | Security, idempotency, unknown states, compliance scope |
| Analytics | Batching, offline queue, battery, privacy and consent |
| Image loading | Memory, caching, cancellation, lifecycle |
| Chat or video | Real-time connections, background behaviour, permissions |
| Feature flags | Startup latency, caching, consistency, safe defaults |
| AI assistant | Streaming, cancellation, cost reporting, model delivery |

Candidates must decide:

* How small can the public API be?
* Drop-in UI, headless API, or both?
* Which threads, lifecycles and failure modes must the contract cover?
* What will the SDK cost the host app in size, startup and memory?
* How will it change over five years without breaking anyone?

---

## 4. How the Round Works

<!-- diagram: diagrams/03-round-variants.mmd -->
```mermaid
flowchart TB
    R["SDK design round"]
    R --> D["Design an SDK<br/>for payments, analytics,<br/>chat, video"]
    R --> P["Design one public API<br/>a logger, an image loader,<br/>a feature-flag client"]
    R --> V["Review a bad API<br/>find the problems,<br/>propose fixes"]
```

| Variant | Example prompt | What they're looking for |
| ------- | -------------- | ------------------------ |
| Design an SDK | "Design an analytics SDK" | Full picture: API, internals, footprint, evolution |
| Design one public API | "Design the API for an image loading library" | Naming, types, defaults, threading, misuse resistance |
| Review a bad API | "Here's our SDK's interface. What would you change?" | Spotting leaks, ambiguous threading, breaking-change traps |

The interviewer often plays a **merchant developer**: "I'm integrating this. How do I show the checkout? What happens if my user rotates the phone?" Answering with code — the integration snippet — is usually the most convincing response.

---

## 5. The Framework, Step by Step

<!-- diagram: diagrams/04-framework.mmd -->
```mermaid
flowchart TB
    S1["1 · Integrator journey<br/>who integrates, first 10 lines"]
    S2["2 · Public API surface<br/>small, typed, hard to misuse"]
    S3["3 · Threading and lifecycle<br/>contract"]
    S4["4 · Errors and results"]
    S5["5 · Footprint<br/>size, startup, dependencies"]
    S6["6 · Security and privacy"]
    S7["7 · Versioning, compatibility,<br/>observability"]
    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7
```

| Step | Questions to answer |
| ---- | ------------------- |
| **1. Integrator journey** | Who integrates (a solo developer? a big bank's team)? Which platforms and languages (Kotlin, Java, Swift, Objective-C, Flutter, React Native)? What do the first ten lines look like? How long to "hello world"? |
| **2. Public API surface** | What's the smallest set of types and calls? Are inputs typed so wrong usage doesn't compile? Are defaults safe? |
| **3. Threading and lifecycle** | Which methods can be called from which thread? Which thread do callbacks arrive on? What survives rotation and process death? Does the SDK hold any `Activity` or view controller? |
| **4. Errors and results** | How are outcomes reported — typed results, exceptions, error codes? Which errors can the integrator act on? |
| **5. Footprint** | How much does it add to app size and startup? Does it start work at app launch? Which dependencies does it pull in, and can they conflict with the host's versions? |
| **6. Security and privacy** | What data is collected, stored and logged? How are keys handled? What do app store privacy disclosures need to say? |
| **7. Versioning, compatibility and observability** | How are changes versioned? How are APIs deprecated? How does the SDK team know it's healthy in thousands of apps? |

### Layers Inside the SDK

<!-- diagram: diagrams/05-layered-sdk.mmd -->
```mermaid
flowchart TB
    P["Public API · stable, tiny<br/>initialize · present · result types"]
    P --> UI["Drop-in UI<br/>internal"]
    P --> C["Core · internal<br/>state machine, validation"]
    UI --> C
    C --> N["Network · internal<br/>retries, idempotency"]
    C --> St["Storage · internal<br/>encrypted, minimal"]
    C --> T["Telemetry · internal<br/>sampled, no PII"]
```

Keep the **public layer tiny** and everything else `internal` (Kotlin), `internal`/non-`public` (Swift), private to the package (Dart `src/`) or unexported (TypeScript). Every public type is a promise; internal code can be rewritten freely.

---

## 6. Worked Example

**Prompt:** *"Design PayFlow's checkout SDK for Android and iOS."*

**Step 1 — Integrator journey.** Start with what the merchant writes. On Android:

```kotlin
// In Application.onCreate — cheap: stores config, starts no network calls.
PayFlow.initialize(
    context = this,
    config = PayFlowConfig.Builder(publishableKey = "pk_live_…").build(),
)

// In the checkout screen.
private val checkout = registerForActivityResult(CheckoutContract()) { result ->
    when (result) {
        is CheckoutResult.Success -> showReceipt(result.paymentId)
        is CheckoutResult.Pending -> showPending(result.paymentId)
        is CheckoutResult.Failed -> showError(result.message)
        CheckoutResult.Cancelled -> Unit
    }
}

fun onPayClicked(orderId: String) = checkout.launch(CheckoutRequest(orderId))
```

Three calls. Everything else is optional.

**Step 2 — Public API surface.** The `orderId` comes from the **merchant's server**, which created the order with PayFlow using a secret key. The app only ever holds a **publishable key**, which can't move money on its own. That split keeps secrets off devices and stops a modified app from changing the amount.

**Step 3 — Threading and lifecycle.** The contract, written in the docs:

* All public methods may be called from any thread; results are delivered on the main thread.
* `initialize` does no I/O and starts no network calls, so it doesn't slow the host's startup.
* Checkout runs in an SDK-owned activity. The result returns through the **Activity Result API**, so it survives rotation and process death, and the SDK never holds a reference to the merchant's activity.

**Step 4 — Errors and results.** Payment outcomes are **values**, not exceptions: `Success`, `Pending`, `Cancelled`, `Failed(code, message)`. A declined card isn't exceptional in a payments SDK — it's a normal outcome the merchant must handle. Exceptions are reserved for programming errors, like a missing `initialize` call, which fail fast in debug builds.

<!-- diagram: diagrams/07-result-types.mmd -->
```mermaid
flowchart TB
    R["CheckoutResult"]
    R --> S["Success<br/>paymentId"]
    R --> P["Pending<br/>paymentId · confirm later"]
    S ~~~ C
    P ~~~ F
    R --> C["Cancelled<br/>user closed the sheet"]
    R --> F["Failed<br/>code · message"]
```

**The trust rule.** The app-side result is for **display**. The merchant fulfils the order only when **their server** receives PayFlow's webhook, because a client result can be lost (the app is killed) or forged (a modified app).

<!-- diagram: diagrams/06-checkout-sequence.mmd -->
```mermaid
flowchart TB
    O["1 · Merchant server creates the order<br/>with PayFlow · secret key"]
    O --> A["2 · App calls SDK present with the order ID"]
    A --> S["3 · SDK pays PayFlow<br/>with an idempotency key"]
    S --> R["4a · SDK returns Success<br/>app shows the receipt · display only"]
    S --> W["4b · PayFlow webhook<br/>to the merchant server"]
    W --> F["5 · Merchant server<br/>fulfils the order"]
```

**Step 5 — Footprint.** Budget and measure:

| Budget | Example target | How to enforce |
| ------ | -------------- | -------------- |
| Download size added | Under a stated limit, such as 1 MB | Size check in CI on a sample app |
| Startup cost of `initialize` | No I/O, negligible time | Macrobenchmark / Instruments on a sample app |
| Transitive dependencies | As few as possible; no forced versions of popular libraries | Dependency report in CI |
| Memory when idle | Close to zero; nothing cached until checkout | Heap dump in a sample app |

**Step 6 — Security and privacy.** Card data goes directly from the SDK's UI to PayFlow's tokenization endpoint, so the merchant's servers never see it (which helps keep their compliance scope small). No card data or personal data in logs, even at debug level. Provide what app store privacy disclosures need — including an Apple privacy manifest for the SDK.

**Step 7 — Versioning, compatibility and observability.** Semantic versioning; an API compatibility check in CI that fails the build on unintended public API changes; deprecations announced with replacements at least one major version before removal. The SDK sends sampled, anonymous health telemetry — SDK version, integration errors, crash signatures in SDK code — so the team knows when a release breaks something in apps it has never seen.

---

## 7. Depth Expected: Compatibility and Versioning

This is where SDK rounds separate senior from staff candidates.

<!-- diagram: diagrams/08-compatibility.mmd -->
```mermaid
flowchart TB
    Ch["Change to the public API"]
    Ch --> Src{"Does integrator<br/>code still compile?"}
    Src -->|"no"| SB["Source-breaking ·<br/>major version"]
    Src -->|"yes"| Bin{"Do apps built against<br/>the old version still link?"}
    Bin -->|"no"| BB["Binary-breaking ·<br/>major version"]
    Bin -->|"yes"| OK["Compatible ·<br/>minor or patch"]
```

* **Source compatibility:** integrators' code still compiles against the new version.
* **Binary compatibility:** apps (or other libraries) compiled against the old version still work with the new one without recompiling. This matters because another SDK in the host app may have been compiled against your old version.

| Change | Source-compatible? | Binary-compatible? |
| ------ | :----------------: | :----------------: |
| Add a new class or method | Usually ✓ | ✓ |
| Add a parameter with a default value (Kotlin) | ✓ | ✗ (the method signature changes; `@JvmOverloads` helps Java callers) |
| Add a property to a public Kotlin `data class` | Often ✓ | ✗ (constructor, `copy` and `componentN` change) |
| Add a case to a public sealed type or enum | ✗ for exhaustive `when` / `switch` | Depends on platform |
| Rename or remove anything public | ✗ | ✗ |

Tools exist for exactly this: the Kotlin binary-compatibility-validator plugin and Metalava record the public API and fail the build when it changes unexpectedly; Swift has `swift package diagnose-api-breaking-changes`. Kotlin's **explicit API mode** forces every public declaration to be marked `public` deliberately.

<!-- diagram: diagrams/09-semver.mmd -->
```mermaid
flowchart TB
    V["MAJOR . MINOR . PATCH<br/>3 . 4 . 1"]
    V --> Ma["MAJOR · breaking change<br/>migration guide required"]
    V --> Mi["MINOR · new features<br/>backward compatible"]
    V --> Pa["PATCH · bug fixes only"]
    Ma ~~~ Mi ~~~ Pa
```

> **Note:** Adding a case to a result type is a real dilemma: it breaks integrators' exhaustive `when` or `switch`. Options: document that new cases may be added and ask integrators to include an `else` branch; reserve new cases for major versions; or, in Swift libraries built with library evolution enabled, rely on non-frozen enums, which require `@unknown default`.

---

## 8. Common Mistakes

| Mistake | Why it hurts | What to do instead |
| ------- | ------------ | ------------------ |
| Designing internals first | The API ends up shaped by implementation, not integrators | Write the integration snippet first |
| Huge public surface | Every public type is a forever promise | Make everything `internal` by default |
| Holding an `Activity`, `Context` or view controller | Leaks the host's screens | Use the application context; use lifecycle-safe result APIs |
| Global callbacks | Lost on process death; leak listeners | Activity Result API, async/await, scoped listeners |
| Unclear threading | Integrators update UI from a background thread | Document and enforce: results on main |
| Throwing for normal outcomes | Forces try/catch for a declined card | Typed results for outcomes; exceptions for misuse |
| Work at app launch | Slows every host app's startup | Lazy initialization; no I/O in `initialize` |
| Heavy or pinned dependencies | Version conflicts and size bloat | Few dependencies, wide version ranges, or shading |
| Logging sensitive data | Card numbers in crash reports | Never log personal or card data; redact by default |
| Public `data class` config | Adding a field breaks binary compatibility | Builders or classes with stable constructors |
| No compatibility checks | Accidental breaking changes | API dump checks in CI; semantic versioning |

---

## 9. Scoring Rubric

<!-- diagram: diagrams/10-rubric.mmd -->
```mermaid
flowchart TB
    S["SDK design feedback"]
    S --> D["Developer experience<br/>easy, hard to misuse"]
    S --> C["Contract<br/>threading, errors, lifecycle"]
    D ~~~ F
    C ~~~ E
    S --> F["Footprint<br/>size, startup, deps"]
    S --> E["Evolution<br/>versioning, compatibility"]
```

| Dimension | Strong signal | Weak signal |
| --------- | ------------- | ----------- |
| **Developer experience** | Starts from the integration snippet; small, typed API; safe defaults | API mirrors internal classes; many required steps |
| **Contract** | Threading, lifecycle and error behaviour stated explicitly | "It's asynchronous" with no detail |
| **Host safety** | No leaks, no main-thread work, no crashes escaping, no launch-time cost | Ignores that it runs in someone else's app |
| **Footprint** | Budgets size, startup, memory and dependencies | Doesn't mention them |
| **Security and privacy** | Key split, no sensitive logging, privacy disclosures | Secrets in the app; verbose logging |
| **Evolution** | Source vs binary compatibility, semver, deprecation, compatibility tooling | "We'll just release a new version" |

| Level | What "strong" looks like |
| ----- | ------------------------ |
| Mid-level | A clean API with typed results and sensible threading |
| Senior | Full contract, lifecycle safety, footprint budgets, versioning |
| Staff | Multi-platform strategy (native, Flutter, React Native wrappers), compatibility tooling, telemetry, support and deprecation policy across years |

---

## Part II — Platform Examples

---

## 10. Kotlin Example

The public types behind the integration in [§6](#6-worked-example), written in **explicit API mode** so every public declaration is deliberate:

```kotlin
/** Outcome of a checkout. Delivered on the main thread. */
public sealed interface CheckoutResult {
    public class Success(public val paymentId: String) : CheckoutResult
    public class Pending(public val paymentId: String) : CheckoutResult
    public class Failed(public val code: ErrorCode, public val message: String) : CheckoutResult
    public object Cancelled : CheckoutResult
}

public enum class ErrorCode { NETWORK, DECLINED, INVALID_REQUEST, UNKNOWN }

public enum class Environment { SANDBOX, PRODUCTION }

/** SDK configuration. Built with [Builder] so new options can be added without breaking callers. */
public class PayFlowConfig private constructor(
    public val publishableKey: String,
    public val environment: Environment,
    public val debugLogging: Boolean,
) {
    public class Builder(private val publishableKey: String) {
        private var environment: Environment = Environment.PRODUCTION
        private var debugLogging: Boolean = false

        public fun environment(value: Environment): Builder = apply { environment = value }
        public fun debugLogging(enabled: Boolean): Builder = apply { debugLogging = enabled }

        public fun build(): PayFlowConfig {
            require(publishableKey.startsWith("pk_")) {
                "PayFlow: use a publishable key (pk_…). Secret keys must never ship in an app."
            }
            return PayFlowConfig(publishableKey, environment, debugLogging)
        }
    }
}
```

What happens internally, and why it's shaped this way:

* `CheckoutResult` is a **sealed interface**, so the compiler checks that integrators handle every case in a `when`.
* The result classes aren't `data class`es, so adding a field later doesn't change `copy` or `componentN` signatures and break binary compatibility.
* `PayFlowConfig` uses a **builder** with a private constructor. Adding an option means adding a builder method — existing callers, in Kotlin or Java, keep compiling and linking.
* `require` fails fast with an actionable message if someone pastes a secret key. Good SDK error messages tell the developer exactly how to fix the problem.
* `Environment` defaults to `PRODUCTION` while `debugLogging` defaults to `false`: safe defaults mean forgetting an option can't leak data.

---

## 11. Dart Example

The same result contract in Dart 3, using a **sealed class** so integrators get exhaustive `switch` checks:

```dart
/// Outcome of a checkout.
sealed class CheckoutResult {
  const CheckoutResult();
}

final class CheckoutSuccess extends CheckoutResult {
  const CheckoutSuccess(this.paymentId);
  final String paymentId;
}

final class CheckoutPending extends CheckoutResult {
  const CheckoutPending(this.paymentId);
  final String paymentId;
}

final class CheckoutCancelled extends CheckoutResult {
  const CheckoutCancelled();
}

final class CheckoutFailed extends CheckoutResult {
  const CheckoutFailed(this.code, this.message);
  final String code;
  final String message;
}

// What an integrator writes — the analyzer flags a missing case:
String describe(CheckoutResult result) => switch (result) {
      CheckoutSuccess(:final paymentId) => 'Paid · $paymentId',
      CheckoutPending(:final paymentId) => 'Confirming · $paymentId',
      CheckoutCancelled() => 'Cancelled',
      CheckoutFailed(:final message) => 'Failed · $message',
    };
```

What happens internally: `sealed` means all subtypes must live in the same library, so the analyzer knows the complete set and can check `switch` expressions for exhaustiveness. `final class` stops integrators from subclassing the results, which keeps the SDK free to add fields later. Package layout matters too: public API in `lib/payflow_checkout.dart`, implementation under `lib/src/`, which integrators shouldn't import.

---

## 12. Android Example

Why the Activity Result API rather than a callback:

```kotlin
/** Launches PayFlow checkout and returns a [CheckoutResult]. Survives rotation and process death. */
public class CheckoutContract : ActivityResultContract<CheckoutRequest, CheckoutResult>() {

    override fun createIntent(context: Context, input: CheckoutRequest): Intent =
        Intent(context, CheckoutActivity::class.java).putExtra(EXTRA_REQUEST, input)

    override fun parseResult(resultCode: Int, intent: Intent?): CheckoutResult =
        intent?.let(CheckoutResults::fromIntent) ?: CheckoutResult.Cancelled

    internal companion object {
        const val EXTRA_REQUEST = "com.payflow.checkout.REQUEST"
    }
}

@Parcelize
public class CheckoutRequest(public val orderId: String) : Parcelable
```

What happens internally:

* `registerForActivityResult` registers the contract with the merchant's activity **result registry**. When `CheckoutActivity` finishes, the system delivers the result back to that registry, even if the merchant's activity was recreated after rotation or process death.
* A callback stored in an SDK singleton would hold a reference to the merchant's activity (a leak) and would be gone after process death (a lost payment result).
* `CheckoutActivity` and `CheckoutResults` are `internal`: the merchant sees only the contract, the request and the result.
* `initialize` uses `context.applicationContext`, never an activity, so the SDK can't leak a screen. Many SDKs used a `ContentProvider` to initialize automatically at launch; that adds startup cost to every host app, so explicit or lazy initialization (or Jetpack App Startup, which the host can control) is the more considerate choice.

---

## 13. Flutter Example

Most Flutter SDKs wrap the native SDKs as a **plugin**.

<!-- diagram: diagrams/11-flutter-bridge.mmd -->
```mermaid
flowchart TB
    D["Dart API<br/>PayFlowCheckout.start"] --> Ch["MethodChannel<br/>com.payflow.checkout/v1"]
    Ch --> A["Android plugin<br/>Kotlin SDK"]
    Ch --> I["iOS plugin<br/>Swift SDK"]
    A ~~~ N["Typed alternative:<br/>Pigeon generates both sides"]
```

```dart
import 'package:flutter/services.dart';

sealed class CheckoutResult {
  const CheckoutResult();
}

final class CheckoutSuccess extends CheckoutResult {
  const CheckoutSuccess(this.paymentId);
  final String paymentId;
}

final class CheckoutPending extends CheckoutResult {
  const CheckoutPending(this.paymentId);
  final String paymentId;
}

final class CheckoutCancelled extends CheckoutResult {
  const CheckoutCancelled();
}

final class CheckoutFailed extends CheckoutResult {
  const CheckoutFailed(this.code, this.message);
  final String code;
  final String message;
}

class PayFlowCheckout {
  static const _channel = MethodChannel('com.payflow.checkout/v1');

  /// Presents the native checkout. Payment outcomes are returned, never thrown.
  static Future<CheckoutResult> start({required String orderId}) async {
    try {
      final reply = await _channel.invokeMapMethod<String, Object?>(
        'startCheckout',
        {'orderId': orderId},
      );
      return switch (reply) {
        {'status': 'success', 'paymentId': final String id} => CheckoutSuccess(id),
        {'status': 'pending', 'paymentId': final String id} => CheckoutPending(id),
        {'status': 'cancelled'} => const CheckoutCancelled(),
        {'status': 'failed', 'code': final String code, 'message': final String message} =>
          CheckoutFailed(code, message),
        _ => const CheckoutFailed('unknown', 'Unexpected reply from the native SDK'),
      };
    } on PlatformException catch (e) {
      return CheckoutFailed(e.code, e.message ?? 'Platform error');
    }
  }
}
```

What happens internally:

* `invokeMapMethod` sends the method name and arguments through the platform channel to the Android and iOS plugin code, which calls the native SDK and replies with a map.
* Dart 3 **map patterns** check both the keys and the value types, so a malformed reply falls through to a safe `CheckoutFailed` instead of crashing with a cast error.
* The channel name includes `/v1`, so a future incompatible protocol can use a new channel while old Dart code keeps working.
* Hand-written channels are stringly typed. **Pigeon** generates type-safe Dart, Kotlin and Swift code from one definition, which removes a whole class of mismatch bugs — a good point to raise.

---

## 14. iOS Example

A Swift API that offers `async`/`await` for modern callers and a completion handler for older code:

```swift
import UIKit

public enum CheckoutResult: Sendable {
    case success(paymentID: String)
    case pending(paymentID: String)
    case cancelled
    case failed(code: PayFlowErrorCode, message: String)
}

public enum PayFlowErrorCode: String, Sendable {
    case network, declined, invalidRequest, unknown
}

public struct CheckoutRequest: Sendable {
    public let orderID: String
    public init(orderID: String) { self.orderID = orderID }
}

@MainActor
public enum PayFlowCheckout {
    /// Presents checkout from `presenter` and returns the outcome. Never throws for payment outcomes.
    public static func present(_ request: CheckoutRequest, from presenter: UIViewController) async -> CheckoutResult {
        await withCheckedContinuation { continuation in
            let sheet = CheckoutViewController(request: request) { result in
                continuation.resume(returning: result)
            }
            presenter.present(sheet, animated: true)
        }
    }

    /// Completion-handler variant for callers that don't use Swift concurrency.
    public static func present(
        _ request: CheckoutRequest,
        from presenter: UIViewController,
        completion: @escaping @MainActor (CheckoutResult) -> Void
    ) {
        Task { completion(await present(request, from: presenter)) }
    }
}

final class CheckoutViewController: UIViewController {
    private let request: CheckoutRequest
    private var onFinish: ((CheckoutResult) -> Void)?

    init(request: CheckoutRequest, onFinish: @escaping (CheckoutResult) -> Void) {
        self.request = request
        self.onFinish = onFinish
        super.init(nibName: nil, bundle: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("init(coder:) is not supported") }

    func finish(with result: CheckoutResult) {
        onFinish?(result)
        onFinish = nil // guarantees the continuation is resumed exactly once
        dismiss(animated: true)
    }
}
```

What happens internally:

* `@MainActor` makes the API safe to call from UI code and guarantees UI work happens on the main thread; callers on other actors simply `await`.
* `withCheckedContinuation` bridges the view controller's callback into `async`. A continuation must be resumed **exactly once** — setting `onFinish` to `nil` after the first call enforces that, and the "checked" variant reports misuse in debug builds.
* `CheckoutViewController` isn't `public`, so the SDK can redesign its UI freely. The presenter is used only to present; the SDK doesn't store it, so there's no retain cycle with the merchant's screens.
* Distribution and compliance points for the interview: ship via Swift Package Manager and an XCFramework; build with library evolution enabled if you ship binaries; include a privacy manifest (`PrivacyInfo.xcprivacy`) describing the data the SDK collects.

---

## 15. React Native Example

A React Native SDK wraps the native SDKs as a **TurboModule** with a typed spec, then exposes an idiomatic JS API.

<!-- diagram: diagrams/12-rn-turbomodule.mmd -->
```mermaid
flowchart TB
    W["JS wrapper<br/>startCheckout → CheckoutResult"]
    W --> Spec["TS spec · NativePayFlowCheckout<br/>read by codegen"]
    Spec --> JSI["JSI · TurboModule"]
    JSI --> K["Android · Kotlin SDK"]
    JSI --> Sw["iOS · Swift SDK"]
```

```ts
// NativePayFlowCheckout.ts — the codegen spec for the native module.
import type { TurboModule } from 'react-native';
import { TurboModuleRegistry } from 'react-native';

export type NativeCheckoutReply = {
  status: string; // 'success' | 'pending' | 'cancelled' | 'failed'
  paymentId?: string;
  code?: string;
  message?: string;
};

export interface Spec extends TurboModule {
  startCheckout(orderId: string): Promise<NativeCheckoutReply>;
}

export default TurboModuleRegistry.getEnforcing<Spec>('PayFlowCheckout');
```

```ts
// index.ts — the public API integrators use.
import NativePayFlowCheckout from './NativePayFlowCheckout';

export type CheckoutResult =
  | { kind: 'success'; paymentId: string }
  | { kind: 'pending'; paymentId: string }
  | { kind: 'cancelled' }
  | { kind: 'failed'; code: string; message: string };

const missingPaymentId = (): CheckoutResult => ({
  kind: 'failed',
  code: 'unknown',
  message: 'Native SDK returned no payment ID',
});

/** Presents the native checkout. Payment outcomes are returned, never thrown. */
export async function startCheckout(orderId: string): Promise<CheckoutResult> {
  try {
    const r = await NativePayFlowCheckout.startCheckout(orderId);
    switch (r.status) {
      case 'success':
        return r.paymentId ? { kind: 'success', paymentId: r.paymentId } : missingPaymentId();
      case 'pending':
        return r.paymentId ? { kind: 'pending', paymentId: r.paymentId } : missingPaymentId();
      case 'cancelled':
        return { kind: 'cancelled' };
      default:
        return { kind: 'failed', code: r.code ?? 'unknown', message: r.message ?? 'Payment failed' };
    }
  } catch (e: unknown) {
    return { kind: 'failed', code: 'native_error', message: e instanceof Error ? e.message : String(e) };
  }
}
```

What happens internally:

* React Native's **codegen** reads the `Spec` interface and generates the native Kotlin/Java and Objective-C++ interfaces, so the JS and native signatures can't drift apart.
* `getEnforcing` throws at startup if the native module isn't linked — a clear integration error instead of a mysterious `undefined` later.
* Calls go through **JSI** directly to the native module; the returned promise resolves on the JS thread.
* The public `CheckoutResult` is a **discriminated union**, so TypeScript narrows on `kind` and integrators get compile-time checks. Strings and numbers from JS land on the JS heap; the native SDK's objects and UI live on the native heap, and the module must not hold JS callbacks longer than the call.

---

## 16. FinTech Example

Security questions dominate payment SDK rounds:

| Concern | Design |
| ------- | ------ |
| Keys | Only a publishable key in the app; secret keys stay on the merchant's server |
| Amount tampering | The amount is fixed in the order the merchant's server created; the app passes only the order ID |
| Card data | Collected in SDK-owned UI and sent straight to tokenization; never passes through the merchant's code or servers |
| Fulfilment | Only on the server-to-server webhook; the client result is for display |
| Logs and crash reports | No card or personal data, ever; redaction in the logging layer, not left to call sites |
| Screen security | Card entry screen blocks screenshots (`FLAG_SECURE`) and hides content in the app switcher |
| Certificate pinning | Weigh carefully: a pinned certificate that rotates can break every app that hasn't updated the SDK — pin to a backup key too, or rely on standard TLS plus server-side checks |
| UPI and app-switch flows | Payment confirmed in another app; the SDK must recover state when the host process is killed in between |

The certificate pinning row is a classic staff-level discussion: it protects against some attacks, but in an SDK, a bad pin is an outage you can't fix in apps that never update.

---

## 17. EdTech Example

**Prompt:** *"Design an EduVerse SDK that partner school apps use to embed video lessons and the AI tutor."*

| Concern | Design |
| ------- | ------ |
| Identity | The host app authenticates the student; its server exchanges that for a short-lived EduVerse token. The SDK never sees the host's passwords |
| Theming | Accept the host's colours, fonts and dark mode through a theme object; default to the system theme |
| UI choice | Drop-in lesson player and tutor screens, plus headless APIs for hosts that build their own UI |
| Offline | Optional download API with storage limits the host controls |
| Analytics | Emit typed events (lesson started, quiz completed) to a host-provided listener, so the school uses its own analytics and consent rules |
| Children's privacy | No third-party trackers in the SDK; data collection minimized and documented for the host's compliance |
| Footprint | Video player and AI tutor as separate modules, so a host that needs only video doesn't ship the tutor |

The modular split in the last row is a strong point: SDK size is a cost every host pays, so let them pay only for what they use.

---

## 18. AI Example

**Prompt:** *"Design the API of an AI tutor SDK."*

<!-- diagram: diagrams/13-ai-stream-api.mmd -->
```mermaid
sequenceDiagram
    participant App
    participant SDK as Tutor SDK
    participant API as Model backend
    App->>SDK: collect ask(question)
    SDK->>API: open stream
    API-->>SDK: token · token · token
    SDK-->>App: Token events
    App->>SDK: cancel collection
    SDK->>API: cancel request
```

```kotlin
/** Streams a tutor answer. Cancelling collection cancels the request upstream. */
public interface TutorClient {
    public fun ask(question: String): Flow<TutorEvent>
}

public sealed interface TutorEvent {
    public class Token(public val text: String) : TutorEvent
    public class Done(public val inputTokens: Int, public val outputTokens: Int) : TutorEvent
}

internal fun interface Cancellable {
    fun cancel()
}

internal interface StreamingTransport {
    fun stream(
        question: String,
        onToken: (String) -> Unit,
        onDone: (inputTokens: Int, outputTokens: Int) -> Unit,
        onError: (Throwable) -> Unit,
    ): Cancellable
}

internal class StreamingTutorClient(private val transport: StreamingTransport) : TutorClient {
    override fun ask(question: String): Flow<TutorEvent> = callbackFlow {
        val call = transport.stream(
            question,
            onToken = { trySend(TutorEvent.Token(it)) },
            onDone = { input, output ->
                trySend(TutorEvent.Done(input, output))
                close()
            },
            onError = { close(it) },
        )
        awaitClose { call.cancel() } // collector cancelled → stop the request and stop paying for tokens
    }
}
```

What happens internally:

* `Flow` is **cold**: nothing happens until the app collects it, and each collection is one request.
* `callbackFlow` adapts the transport's callbacks into the flow. `awaitClose` runs when the flow completes or the collector is cancelled — for example, when `viewModelScope` is cancelled because the student left the screen — and cancels the network stream.
* `Done` reports token usage, so hosts can show limits or attribute cost. Errors terminate the flow with an exception the app handles with `catch`.
* The Swift equivalent returns an `AsyncThrowingStream<TutorEvent, Error>` whose `onTermination` handler cancels the request; Dart returns a `Stream` whose subscription cancellation does the same; TypeScript can expose an async iterator plus an `AbortSignal`.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual interview process or internal implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing an SDK round for a payments platform, you would expect a publishable/secret key split, typed results and an explicit discussion of the client result versus the server webhook. |
| **Adyen** | If designing an SDK round for a global payments company, you might ask how one SDK supports many local payment methods without every merchant shipping all of them. |
| **Razorpay** | If designing an SDK round for a checkout used by many small merchants, you would probe the integration experience: how few lines it takes, and how errors guide a first-time developer. |
| **Juspay** | If designing an SDK round for a payments SDK embedded in large apps, you would focus on host safety: startup cost, main-thread use and recovering from app switches during UPI flows. |
| **Google** | If designing a round for a widely used Android library, you would expect binary-compatibility tooling, deprecation cycles and API review discipline. |
| **Teachmint** | If designing a round for an embeddable classroom module, you might ask how it adopts a host school app's theme and analytics without collecting children's data itself. |

---

## 20. Architecture Insight

SDK design is the discipline of **minimizing what you promise and keeping every promise**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Drop-in UI vs headless | Fast integration, consistent quality | Full control for the host, more work for them |
| Small vs rich API | Easy to learn and evolve | Covers more cases out of the box |
| Few vs many dependencies | Small, no conflicts, more code to own | Faster to build, conflict and size risk |
| Callbacks vs coroutines/async | Works from Java and Objective-C | Idiomatic for Kotlin and Swift callers |
| Native SDKs + wrappers vs one cross-platform core | Best per-platform experience | One implementation, but an extra runtime in every host |
| Strict validation vs permissive | Errors found at integration time | Fewer integration hiccups, more surprises later |

Principles experienced SDK teams follow:

* **Write the integration code first.** Then design the API that makes it possible.
* **Everything is internal until proven necessary.** A public declaration is a forever promise.
* **Be a good guest.** No launch-time work, no main-thread work, no leaks, no crashes escaping, no sensitive logs.
* **State the contract.** Threads, lifecycle, errors and data collection in the docs and in the types.
* **Automate compatibility.** API dumps in CI, semantic versioning, documented deprecation windows.
* **Observe from the outside.** Sampled health telemetry by SDK version, and a sample app tested on every release.

Experienced interviewers ask themselves:

> "If ten thousand developers integrate what this person designed, how many support tickets will we get?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's first SDK release is planned. Small merchants want to launch checkout in a day. Large merchants want complete control over the look and flow to match their brand.

**Should the team ship:**

* **Option A** — A **drop-in UI**: one call presents PayFlow's own checkout screens?
* **Option B** — A **headless API**: functions to tokenize cards, confirm payments and poll status, with the merchant building all UI?

<!-- diagram: diagrams/14-dropin-headless.mmd -->
```mermaid
flowchart TB
    Q{"What do most<br/>merchants need?"}
    Q -->|"launch fast"| A["Option A · drop-in UI<br/>one call, PayFlow's screens"]
    Q -->|"full brand control"| B["Option B · headless API<br/>merchant builds the UI"]
    A --> L["Layered: drop-in UI<br/>built on the headless core"]
    B --> L
    L --> R["Both audiences served,<br/>one core to maintain"]
```

**Discussion:** Option A gives fast, consistent integrations and lets PayFlow own the sensitive card-entry UI — which helps security and compliance — but large merchants may reject it because it doesn't match their brand. Option B gives full control but makes every merchant rebuild card entry, validation, error states and accessibility, with more room for mistakes, and pulls card handling closer to their code.

Many payment SDKs end up **layered**: a headless core that owns networking, idempotency and state, with a drop-in UI built on top of it, plus a middle option of embeddable, themeable components (for example, a card-entry field the merchant places in their own screen). One core means one place for security fixes and one state machine.

For a first release with limited time, start with the drop-in UI built on an internal headless core, and expose the headless layer publicly once its API has stabilized — because once public, it's forever. The real lesson: **design internals as if they'll become public, but don't make them public until you're ready to support them for years.**

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [References](../../01-computer-science-foundations/06-references/README.md) | Why holding a host's Activity or view controller leaks it |
| [System Design Interviews](../system-design/README.md) | Idempotency, retries and sync behind the SDK |

---

## Chapter Summary

* An SDK runs inside someone else's app: their process, main thread, memory, size and crash rate.
* Public APIs are forever — keep the surface small and everything else internal.
* Design from the integrator's first ten lines, then the API, threading and lifecycle contract, errors, footprint, security and privacy, and evolution.
* Report normal outcomes (declined, cancelled) as typed results; reserve exceptions for misuse.
* Never hold a host's Activity or view controller; use lifecycle-safe result APIs that survive process death.
* Budget app size, startup cost, memory and dependencies, and enforce them in CI.
* Understand source versus binary compatibility, use semantic versioning and automate API compatibility checks.
* For payments: publishable keys in the app, amounts fixed server-side, card data to tokenization, fulfilment on webhooks.

**Next chapters:** [Behavioral Interviews](../behavioral/README.md) · [Staff Engineer Interviews](../staff-engineer/README.md) · [References](../../01-computer-science-foundations/06-references/README.md)

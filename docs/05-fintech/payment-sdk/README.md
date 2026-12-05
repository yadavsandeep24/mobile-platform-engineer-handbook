# Payment SDK

> **Volume 5 – FinTech**
>
> *"A payment SDK is code you ship into apps you don't control, on release schedules you don't set, handling money you can't afford to lose."*

---

## 1. Introduction

PayFlow's engineers fix a bug in their UPI flow on Monday. On Tuesday the fix is live on their servers. But EduVerse's Android app still bundles PayFlow SDK version 4.2, which has the bug — and EduVerse won't ship a new app version for three weeks. After that, some students won't update their app for months.

That's the defining constraint of a **payment SDK**: it's PayFlow's code, running inside EduVerse's app, inside EduVerse's process, on students' phones, shipped on EduVerse's schedule. PayFlow can't hot-fix it, can't see its crashes directly, and can't force anyone to upgrade.

Yet the SDK is the most important part of PayFlow for most merchants. It keeps card numbers out of their code (so they stay out of PCI DSS scope), runs 3-D Secure challenges natively, launches UPI apps correctly on Android and iOS, survives the OS killing the app mid-payment, and turns a dozen payment methods into one consistent checkout.

Volume 9's [SDK Design](../../09-interview/sdk-design/README.md#6-worked-example) interview chapter walks through the public API of PayFlow's checkout SDK — `initialize`, an Activity Result contract, a Swift async API, a TurboModule. This chapter goes inside the SDK: its layers and modules, its internal checkout state machine, process-death recovery, server-driven configuration and kill switches, dependency and size budgets, threading, privacy-safe telemetry, cross-platform wrappers and release engineering for a long tail of versions.

<!-- diagram: diagrams/01-sdk-in-app.mmd -->
```mermaid
flowchart TB
    subgraph APP["EduVerse app process"]
        MC["merchant code<br/>screens · backend calls"] --> SDK["PayFlow SDK<br/>card fields · 3DS · UPI ·<br/>wallets · status"]
    end
    SDK --> API["PayFlow APIs<br/>publishable key + client token"]
    MC --> MB["EduVerse backend<br/>secret key"]
    MB --> API
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain why payment providers ship SDKs and what responsibilities an SDK takes from merchants.
* Design an SDK's layers: public API, UI components, core and platform modules.
* Model checkout inside the SDK as an explicit state machine with effects.
* Recover a payment in progress after process death on Android and iOS.
* Use server-driven configuration and kill switches to change behaviour without app releases.
* Keep binary size, dependencies and startup cost within budgets.
* Collect privacy-safe telemetry and plan releases for a long tail of SDK versions.
* Wrap native SDKs for Flutter and React Native.

---

## 2. Why Do Payment Providers Ship SDKs?

### APIs Alone Push Too Much onto Merchants

A gateway's HTTP API is enough for a server. On a phone, a merchant integrating "just the API" would have to:

* Build card fields, and then receive card numbers in their own code — putting their app and possibly backend into PCI DSS scope ([Cards §4](../cards/README.md#4-internal-working)).
* Integrate a certified EMV 3-D Secure SDK and render challenges.
* Detect and launch UPI apps differently on Android and iOS ([UPI §4](../upi/README.md#4-internal-working)).
* Integrate Google Pay and Apple Pay.
* Handle app switches, process death, retries, idempotency keys and status polling correctly.

Every merchant would get some of this wrong, and payment bugs cost money.

### The SDK Moves Hard, Risky Work to the Provider

| Responsibility | Without SDK | With SDK |
| -------------- | ----------- | -------- |
| Card data | Merchant code handles PANs | SDK views send PANs to the vault |
| 3-D Secure | Merchant integrates and certifies | Built in |
| UPI launching | Merchant learns each platform's rules | Built in |
| Idempotency, retries, polling | Merchant implements | Built in, consistent |
| UX consistency | Varies per merchant | Tested flows, localized copy |
| Telemetry | Provider blind to client failures | Provider sees stage-level metrics |

### But It Runs Somewhere the Provider Doesn't Control

Unlike PayFlow's servers, the SDK can't be deployed at will. Its constraints shape everything in this chapter:

* **Someone else's app** — must not crash it, bloat it, slow its startup or conflict with its dependencies.
* **Someone else's release cycle** — fixes reach users only when the merchant updates and users install the update.
* **Someone else's process** — the OS can kill it at any time, especially while the user is in a UPI or banking app.

---

## 3. Problem Statement

> **How do we build a mobile SDK that collects payments safely and consistently inside thousands of different merchant apps — surviving app switches and process death, staying small and conflict-free, observable without leaking data, and changeable without waiting for app releases?**

### EduVerse

EduVerse wants to add cards, UPI and wallets with a few days of work, keep its app small for low-end Android phones, and never touch card data.

### PayFlow

PayFlow ships SDKs for Android, iOS, Flutter and React Native to thousands of merchants with very different apps, update habits and dependency stacks. It must support old SDK versions for years.

### Engineering Challenge

| Application | SDK need | Hardest part |
| ----------- | -------- | ------------ |
| Messaging App | Pay inside chat | Tiny footprint in a huge app |
| Video Streaming | Subscriptions on TV and mobile | Many platforms, one behaviour |
| FinTech App | White-label checkout | Deep theming without breaking flows |
| EdTech App | Low-end devices, flaky networks | Size, memory, process death |
| AI Assistant | Agent-triggered checkout | Human confirmation inside SDK UI |

Engineers must decide:

* How much UI does the SDK own?
* How is checkout state kept correct across app switches and process death?
* What can change from the server, and what needs an SDK release?
* How do we know what's happening on devices without collecting sensitive data?

---

## 4. Internal Working

### Layers

<!-- diagram: diagrams/02-layers.mmd -->
```mermaid
flowchart TB
    PUB["public API<br/>small · stable · versioned"] --> UI["UI components<br/>sheet · fields · theming"]
    PUB --> CORE["core<br/>state machine · networking ·<br/>idempotency · retries"]
    UI --> CORE
    CORE --> MOD["platform modules<br/>3DS · UPI · wallets"]
    CORE --> TEL["telemetry + config"]
```

| Layer | Responsibility | Changes |
| ----- | -------------- | ------- |
| **Public API** | The types and functions merchants call | Rarely; breaking changes only in major versions |
| **UI components** | Drop-in sheet, card fields, method list, theming | Often, behind the stable API |
| **Core** | Checkout state machine, networking, idempotency keys, retries, status polling | Carefully; most correctness lives here |
| **Platform modules** | 3DS SDK integration, UPI app detection and launch, Google Pay, Apple Pay | With platform changes |
| **Telemetry and config** | Redacted events, remote configuration, kill switches | Continuously, mostly server-side |

Keeping the public API **small** is the single most valuable design choice: everything not public can be refactored freely; everything public must be supported for years.

### Integration Styles

<!-- diagram: diagrams/03-integration-styles.mmd -->
```mermaid
flowchart TB
    DI["drop-in sheet<br/>SDK owns all UI"] --> E1["fastest integration<br/>least customization"]
    EL["elements<br/>SDK fields in merchant layout"] --> E2["custom look,<br/>card data still in SDK views"]
    HL["headless API<br/>merchant builds all UI"] --> E3["full control,<br/>more work · cards excluded"]
```

* **Drop-in:** one call presents a complete checkout sheet. Most merchants start here.
* **Elements:** SDK-owned components (card field, UPI app picker, wallet button) placed in the merchant's own layout and styled with theme tokens. Card data stays inside SDK views.
* **Headless:** the merchant builds the UI and calls the SDK's core for state, networking and app launching. Card collection is still done by SDK components, because a headless card form would put PANs in merchant code.

### Modular Artifacts

<!-- diagram: diagrams/04-modules.mmd -->
```mermaid
flowchart TB
    CORE["payflow-core<br/>required"] --> CARD["payflow-cards<br/>fields + 3DS SDK"]
    CORE --> UPI["payflow-upi<br/>app detection + launch"]
    CORE --> WAL["payflow-wallets<br/>Google Pay / Apple Pay"]
    CORE --> UIK["payflow-ui<br/>drop-in sheet"]
```

A merchant that only accepts UPI shouldn't ship a 3DS SDK, and a merchant without Google Pay shouldn't pull in its dependencies. Splitting the SDK into a required **core** and optional **modules** (separate Maven artifacts on Android, separate Swift Package products on iOS) lets merchants include only what they use. Modules register themselves with the core, so the core never depends on them.

### The Checkout State Machine

<!-- diagram: diagrams/05-state-machine.mmd -->
```mermaid
flowchart TB
    ID["idle"] --> CO["confirming"]
    CO --> AC["awaiting action<br/>3DS · UPI app · redirect"]
    CO --> PO["polling status"]
    AC --> PO
    PO --> DN["done · paid / failed"]
    PO --> PE["pending<br/>handed back to merchant"]
    CO --> ER["error · retryable"]
    ER --> CO
```

Inside the SDK, checkout is an explicit state machine driven by events — the user tapping Pay, the server returning a next action, the user returning from a UPI app, a status poll result. A **reducer** takes the current state and an event and returns the new state plus a list of **effects** to perform (call the API, open the UPI app, schedule a poll, deliver the result).

Why this matters in an SDK:

* **Every path is visible.** "What happens if a status result arrives after the user cancelled?" has one answer in one place: events that don't apply to the current state are ignored.
* **State is serializable.** The state is plain data, so it can be saved and restored after process death.
* **Testable without devices.** The reducer is a pure function; tests feed events and check states and effects.

The SDK ends checkout with one of a few results — completed, pending, cancelled, failed — and the merchant **still confirms on its server** before fulfilling ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working)).

### Surviving Process Death

<!-- diagram: diagrams/06-process-death.mmd -->
```mermaid
flowchart TB
    A["SDK opens UPI app<br/>saves orderId, attemptId, stage"] --> K["OS kills merchant app<br/>to free memory"]
    K --> R["user returns · app restarts<br/>activity recreated"]
    R --> RS["SDK restores saved state"]
    RS --> PO["resume status polling<br/>same attempt, no new payment"]
```

On low-memory phones, Android often kills a backgrounded app while the user is in their UPI or banking app; iOS can terminate suspended apps too. When the user returns, the app restarts, and an SDK that kept state only in memory has forgotten the payment. The user sees a fresh checkout and may pay again.

Robust SDKs save a small snapshot — order ID, attempt ID, stage, idempotency key — before every app switch:

* **Android:** `SavedStateHandle` in the SDK's `ViewModel` (saved into the Activity's instance state), and the Activity Result API, which delivers results to the recreated Activity.
* **iOS:** a small file or `UserDefaults` entry in the SDK's own namespace, plus state restoration hooks if the merchant uses them.

On restore, the SDK resumes **polling the same attempt** — it never creates a new one.

### Server-Driven Configuration and Kill Switches

<!-- diagram: diagrams/07-remote-config.mmd -->
```mermaid
flowchart TB
    S["SDK starts"] --> C["use cached config<br/>or safe defaults"]
    C --> F["fetch config in background<br/>signed · versioned"]
    F --> AP["apply on next checkout"]
    AP --> KS["kill switches · method order ·<br/>timeouts · copy"]
```

Because SDK releases reach users slowly, anything likely to need changing quickly is controlled from the server:

* **Kill switches** — disable a buggy flow ("UPI intent on SDK < 5.1.0") and fall back to a safe alternative (QR or collect).
* **Method availability and order** — driven by routing health ([Payment Routing §4](../payment-routing/README.md#4-internal-working)).
* **Timeouts and polling schedules.**
* **Copy and localization** for error messages.

Rules for SDK config: always ship safe built-in defaults; never block checkout waiting for config; cache the last good config; verify integrity (fetched over TLS from PayFlow's endpoint, optionally signed); target rules by SDK version, platform and merchant; and keep the set of remotely controllable behaviours small and tested — remote config can break apps too.

### The Version Long Tail

<!-- diagram: diagrams/08-version-tail.mmd -->
```mermaid
flowchart TB
    R["SDK 5.0 released"] --> M["merchants adopt over months"]
    M --> APPS["their users update apps<br/>over more months"]
    APPS --> T["months later: many devices<br/>still on 3.x and 4.x"]
    T --> D["server must support<br/>old versions · kill switches"]
```

Two delays stack: merchants adopt a new SDK version over months, and their users update the app over further months. The server side must therefore keep supporting old SDK versions' API calls for a long time, and every SDK request carries its version so the server can adapt responses and target kill switches.

Versioning follows **semantic versioning**: patch versions fix bugs, minor versions add features compatibly, major versions may break the public API. Deprecations are announced with warnings in the IDE (`@Deprecated`, `@available(*, deprecated)`), documentation and a timeline.

### Dependencies and Size

<!-- diagram: diagrams/09-dependencies.mmd -->
```mermaid
flowchart TB
    APP["merchant app<br/>OkHttp 4.x · Kotlin 1.9"] --> CF{"SDK brings<br/>its own versions?"}
    CF -->|"pinned, heavy deps"| X["conflicts · duplicate classes ·<br/>bigger app"]
    CF -->|"few deps, wide ranges,<br/>or internal copies"| OK["builds cleanly"]
```

Every library the SDK depends on becomes the merchant's dependency too. If the SDK requires a newer version of a networking library than the app uses, the build either fails or silently upgrades the app's copy. SDK teams therefore:

* Keep dependencies few, and prefer platform APIs (`HttpURLConnection` / `URLSession`) or widely used libraries with broad version ranges.
* Avoid heavy frameworks for small conveniences.
* Ship consumer shrinking rules (R8/ProGuard keep rules) so merchants' builds don't strip what the SDK needs.
* Track **binary size** per module as a release gate.
* Do **no work at app startup** beyond storing configuration: no network calls, no disk scans in `Application.onCreate` or `application(_:didFinishLaunchingWithOptions:)`.

### Threading Contract

<!-- diagram: diagrams/11-threading.mmd -->
```mermaid
flowchart TB
    CALL["merchant calls SDK<br/>on main thread"] --> BG["network, crypto, disk<br/>on background threads"]
    BG --> MAIN["results posted to<br/>main thread"]
    MAIN --> CB["merchant callback<br/>safe to update UI"]
```

A documented threading contract prevents a whole class of merchant bugs: public calls are safe from the main thread and never block it; all I/O happens on background threads; every callback or result is delivered on the main thread, so merchants can update UI directly.

### Privacy-Safe Telemetry

<!-- diagram: diagrams/10-telemetry.mmd -->
```mermaid
flowchart TB
    EV["SDK event<br/>stage · latency · error code"] --> RD["redact<br/>no PAN, CVV, PIN, PII"]
    RD --> SM["sample · batch"]
    SM --> UP["upload when online<br/>small payloads"]
    UP --> DB["PayFlow dashboards<br/>per SDK version"]
```

Without telemetry, PayFlow can't see that version 4.2's UPI flow fails on one Android vendor's phones. With careless telemetry, it might collect card numbers. SDK telemetry records **stages and outcomes** — "3DS challenge shown", "UPI app returned no result", latency, error codes, SDK and OS version — never payment credentials or unnecessary personal data. Events are redacted at the source, batched, sampled and uploaded opportunistically. Merchants are told what's collected, and app-store privacy declarations (Google Play's data safety section, Apple's privacy manifests and nutrition labels) must reflect the SDK's collection, so PayFlow documents it precisely.

### Cross-Platform Wrappers

<!-- diagram: diagrams/12-cross-platform.mmd -->
```mermaid
flowchart TB
    FL["Flutter plugin<br/>Dart API"] --> CH["platform channels"]
    RN["React Native module<br/>TS API"] --> TM["TurboModule · JSI"]
    CH --> AND["Android SDK · Kotlin"]
    CH --> IOS["iOS SDK · Swift"]
    TM --> AND
    TM --> IOS
```

Flutter and React Native SDKs should **wrap** the native SDKs rather than reimplement card fields, 3DS and UPI in Dart or JavaScript. That keeps card data in native views (out of the Dart heap and the JS heap), reuses certified 3DS integrations and keeps behaviour identical across frameworks. The wrapper's job is an idiomatic API (Dart `Future`s and `Stream`s; TypeScript promises and hooks), type-safe mapping of results and errors, and event streams for progress.

---

## 5. SDK Representation

### What the SDK Persists

| Data | Where | Why |
| ---- | ----- | --- |
| Checkout snapshot (order ID, attempt ID, stage, idempotency key) | Saved state / small file | Resume after process death |
| Last good remote config | Private storage | Work offline and at startup |
| Telemetry batch | Private storage, bounded | Upload later |
| Device binding key handle | Keystore / Keychain | Risk signals ([Fraud Detection §4](../fraud-detection/README.md#4-internal-working)) |
| **Never** | — | PAN, CVV, UPI PIN, secret keys |

### Every Request Carries

| Header | Example | Use |
| ------ | ------- | --- |
| `PayFlow-SDK` | `android/5.2.1` | Version-specific behaviour, kill switches, metrics |
| `Authorization` | publishable key | Narrow-permission key |
| `PayFlow-Client-Token` | per order | Binds the call to one order |
| `Idempotency-Key` | per intent | Safe retries ([Idempotency](../idempotency/README.md)) |

### Public API Shape

The public API is a handful of types: a configuration object, a launcher (Activity Result contract on Android, an async function on iOS, a `Future` in Flutter, a promise in React Native), a sealed result type and theme tokens. Volume 9's [SDK Design §10](../../09-interview/sdk-design/README.md#10-kotlin-example) shows these in detail.

### Runtime Caveats

* **JVM / Android:** an SDK must not hold `Activity` references in singletons (leaks); use the `Application` context for long-lived objects. R8 may rename internals — public API and reflective code need keep rules.
* **Swift / iOS:** distribute as an XCFramework or Swift package; mark public API deliberately; avoid retain cycles between SDK view controllers and merchant delegates by holding delegates `weak`.
* **Dart VM:** plugin code runs on the platform's main thread on the native side; heavy work must move to background threads there, not just in Dart.
* **React Native:** with the New Architecture, TurboModules are loaded lazily through JSI; keep payloads small and typed via codegen specs.

---

## 6. Step-by-Step Execution

A student pays with UPI through PayFlow's drop-in sheet, and the OS kills EduVerse's app mid-payment.

**Step 1 — initialize.** At app start, EduVerse calls `PayFlow.initialize(publishableKey)`. The SDK stores the key and loads its cached config; no network calls yet.

**Step 2 — present.** On the checkout screen, EduVerse's backend creates the order and returns `ord_7781` plus a client token. The app launches the SDK sheet. The SDK fetches fresh config in the background (UPI intent enabled for this version) and shows methods in the server-recommended order.

**Step 3 — confirm.** The student picks UPI. The SDK's reducer moves **idle → confirming** and emits `CallConfirm`. The SDK sends the confirm request with its idempotency key; the server returns next action `UpiIntent` for attempt `att_8812`. State: **awaiting action**.

**Step 4 — save before switching.** Before opening the UPI app, the SDK saves `{order: ord_7781, attempt: att_8812, stage: awaiting_action, key: K9}` into saved state. It then launches the UPI app.

**Step 5 — process death.** While the student enters their PIN, Android kills EduVerse's app to free memory.

**Step 6 — return.** The student returns. Android recreates EduVerse's activity and the SDK's checkout activity. The SDK's `ViewModel` reads the saved snapshot: stage `awaiting_action`. It emits a `ReturnedFromAction` event: state **polling**.

**Step 7 — poll.** The SDK polls status for `ord_7781` with backoff ([Retry §4](../retry/README.md#4-internal-working)). The first poll says pending; the second says paid. State **done (paid)**. The SDK delivers `Completed(ord_7781)` to EduVerse's result callback on the main thread.

**Step 8 — merchant confirms.** EduVerse's app shows "Confirming…" until its backend — which received PayFlow's `order.paid` webhook — reports the course unlocked.

**Step 9 — telemetry.** The SDK records redacted events: `upi_intent_launched`, `process_restored`, `poll_count=2`, `result=completed`, with SDK and OS versions. PayFlow's dashboard shows that process restoration happens in a noticeable share of UPI checkouts on low-memory devices — evidence that this code path matters.

---

## 7. Performance Budgets and Complexity

### Budgets

| Budget | Illustrative target | Why |
| ------ | ------------------: | --- |
| Core binary size | a few hundred KB | Merchants on low-end markets watch app size closely |
| Each optional module | similarly small, measured per release | Merchants pay only for what they use |
| Startup work | effectively zero | Initialization must not slow app launch |
| Sheet first render | well under a second | Checkout drop-off rises with delay |
| Memory while open | modest, released on close | Low-end devices kill memory-hungry apps |

Targets are illustrative; what matters is that each is **measured on every release** and regressions block the release.

### Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Reducer step | O(1) | Pattern match on state and event |
| Save / restore snapshot | O(1) | A few small fields |
| Config rule evaluation | O(R) | Check *R* rules for the SDK version |
| Telemetry redaction | O(L) | Scan *L* characters of an event once |
| Telemetry batching | O(1) amortized | Append, flush every *B* events |

None of these dominate; network round trips and human actions do. The budgets above exist because an SDK's costs are multiplied across every merchant app and every device.

---

## 8. Versions in the Wild

### Adoption Decay

If, each month, a fraction *r* of the remaining old-version devices move to a newer SDK (through merchant releases and user updates), the share still on the old version after *n* months is about (1 − *r*)ⁿ:

| *r* per month | After 6 months | After 12 months |
| ------------: | -------------: | --------------: |
| 10% | 53.1% | 28.2% |
| 20% | 26.2% | 6.9% |
| 30% | 11.8% | 1.4% |

> **Simplified model:** Real adoption isn't a constant rate — some merchants update every sprint, others once a year, and some apps are abandoned but still installed. The point stands: a bug in an SDK release lives on devices for many months, so **server-side kill switches and backward-compatible APIs are not optional**.

### Support Policy

PayFlow publishes which SDK versions are supported (for example the last two major versions), gives deprecation notices well in advance, and keeps old API endpoints working through the deprecation window. Security fixes may be backported to older supported majors.

### Cost

Each supported version adds test matrix rows (SDK version × OS version × device class × framework). Automated tests on device farms, plus a sample app per platform, keep this manageable.

---

## 9. Advantages and Risks

**Advantages of a well-built payment SDK:**

* Merchants integrate in days, with card data kept out of their code.
* Consistent, tested flows for 3DS, UPI, wallets and status handling.
* Correct idempotency, retries and process-death recovery by default.
* Stage-level telemetry lets PayFlow find client-side failures.
* Server-driven config fixes many problems without app releases.

**Risks:**

* **Crashing the host app** — an SDK crash is the merchant's crash, in their store ratings.
* **Bloat and conflicts** — heavy dependencies and large binaries push merchants away.
* **In-memory state** — lost payments after process death.
* **Large public API** — every public type is a long-term commitment.
* **Unsafe remote config** — a bad config push can break every installed version at once.
* **Over-collecting telemetry** — privacy violations and store-review problems.
* **Reimplementing per framework** — inconsistent behaviour and card data in the JS or Dart heap.
* **Trusting the SDK result for fulfilment** — merchants must still confirm on the server.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

The SDK's checkout reducer: state + event → new state + effects:

```kotlin
sealed interface State {
    data object Idle : State
    data class Confirming(val orderId: String) : State
    data class AwaitingAction(val orderId: String, val attemptId: String) : State
    data class Polling(val orderId: String, val attemptId: String, val polls: Int) : State
    data class Done(val orderId: String, val paid: Boolean) : State
    data class Pending(val orderId: String) : State
    data class Error(val orderId: String, val retryable: Boolean) : State
}

sealed interface Event {
    data class Pay(val orderId: String) : Event
    data class ActionRequired(val attemptId: String, val action: String) : Event
    data class Submitted(val attemptId: String) : Event
    data object ReturnedFromAction : Event
    data class Status(val value: String) : Event // "pending" | "paid" | "failed"
    data class Failed(val retryable: Boolean) : Event
}

sealed interface Effect {
    data class CallConfirm(val orderId: String) : Effect
    data class OpenAction(val action: String) : Effect
    data class PollStatus(val orderId: String, val delayMs: Long) : Effect
    data class Deliver(val result: String) : Effect
}

const val MAX_POLLS = 5

/** Pure transition function. Events that don't apply to the current state are ignored. */
fun reduce(s: State, e: Event): Pair<State, List<Effect>> = when {
    s is State.Idle && e is Event.Pay ->
        State.Confirming(e.orderId) to listOf(Effect.CallConfirm(e.orderId))
    s is State.Confirming && e is Event.ActionRequired ->
        State.AwaitingAction(s.orderId, e.attemptId) to listOf(Effect.OpenAction(e.action))
    s is State.Confirming && e is Event.Submitted ->
        State.Polling(s.orderId, e.attemptId, 0) to listOf(Effect.PollStatus(s.orderId, 0))
    s is State.Confirming && e is Event.Failed ->
        State.Error(s.orderId, e.retryable) to emptyList()
    s is State.Error && s.retryable && e is Event.Pay ->
        State.Confirming(s.orderId) to listOf(Effect.CallConfirm(s.orderId)) // same order, same key
    s is State.AwaitingAction && e is Event.ReturnedFromAction ->
        State.Polling(s.orderId, s.attemptId, 0) to listOf(Effect.PollStatus(s.orderId, 0))
    s is State.Polling && e is Event.Status -> when (e.value) {
        "paid", "failed" -> State.Done(s.orderId, e.value == "paid") to listOf(Effect.Deliver(e.value))
        else -> if (s.polls + 1 >= MAX_POLLS) {
            State.Pending(s.orderId) to listOf(Effect.Deliver("pending"))
        } else {
            s.copy(polls = s.polls + 1) to listOf(Effect.PollStatus(s.orderId, 1_000L shl s.polls))
        }
    }
    else -> s to emptyList()
}

fun main() {
    val events = listOf(
        Event.Pay("ord_7781"),
        Event.ActionRequired("att_8812", "upi_intent"),
        Event.ReturnedFromAction,
        Event.Status("pending"),
        Event.Status("paid"),
        Event.Status("failed"), // late, duplicate: ignored
    )
    var state: State = State.Idle
    for (e in events) {
        val (next, effects) = reduce(state, e)
        println("${next::class.simpleName} ${effects.map { it::class.simpleName }}")
        state = next
    }
    // Confirming [CallConfirm]
    // AwaitingAction [OpenAction]
    // Polling [PollStatus]
    // Polling [PollStatus]
    // Done [Deliver]
    // Done []
    println(state)   // Done(orderId=ord_7781, paid=true)
}
```

What happens internally:

* `reduce` is a pure function: no I/O, no clocks. A separate effect runner performs `CallConfirm`, `OpenAction`, `PollStatus` and `Deliver`, and turns their outcomes back into events.
* Conditions like `s is State.Polling && e is Event.Status` smart-cast both values inside the branch, so `s.polls` and `e.value` are available without casts.
* The late `Status("failed")` after `Done` matches no branch and returns the same state with no effects — a duplicate or out-of-order event can't change a finished checkout.
* Because every state is a data class of strings and integers, the current state can be written into `SavedStateHandle` or a file and restored after process death (§12).
* `1_000L shl s.polls` gives a 1, 2, 4, 8-second poll schedule; production adds jitter ([Retry §4](../retry/README.md#4-internal-working)).

---

## 11. Dart Example

Evaluating remote kill switches by SDK version:

```dart
class Version implements Comparable<Version> {
  Version(this.major, this.minor, this.patch);
  factory Version.parse(String s) {
    final p = s.split('.').map(int.parse).toList();
    return Version(p[0], p[1], p[2]);
  }
  final int major, minor, patch;

  @override
  int compareTo(Version o) => major != o.major
      ? major - o.major
      : minor != o.minor
          ? minor - o.minor
          : patch - o.patch;

  bool operator <(Version o) => compareTo(o) < 0;
  bool operator >=(Version o) => compareTo(o) >= 0;
}

/// A config rule: within [min, max) SDK versions, set [feature] to [enabled].
class Rule {
  Rule(this.feature, this.enabled, {this.min, this.max});
  final String feature;
  final bool enabled;
  final Version? min, max;

  bool matches(Version v) => (min == null || v >= min!) && (max == null || v < max!);
}

/// The last matching rule wins; otherwise the SDK's built-in default.
bool isEnabled(String feature, Version sdk, List<Rule> rules, {required bool builtInDefault}) {
  var result = builtInDefault;
  for (final r in rules) {
    if (r.feature == feature && r.matches(sdk)) result = r.enabled;
  }
  return result;
}

void main() {
  final rules = [
    Rule('upi_intent', false, max: Version.parse('5.1.0')), // bug fixed in 5.1.0
    Rule('native_3ds_v2', true, min: Version.parse('5.2.0')),
  ];
  for (final v in ['5.0.3', '5.1.0', '5.2.1']) {
    final sdk = Version.parse(v);
    print('$v upi_intent=${isEnabled('upi_intent', sdk, rules, builtInDefault: true)} '
        'native_3ds_v2=${isEnabled('native_3ds_v2', sdk, rules, builtInDefault: false)}');
  }
  // 5.0.3 upi_intent=false native_3ds_v2=false
  // 5.1.0 upi_intent=true native_3ds_v2=false
  // 5.2.1 upi_intent=true native_3ds_v2=true
}
```

What happens internally:

* `Version` compares major, then minor, then patch numerically, so `5.10.0` correctly sorts after `5.9.0` (string comparison would get that wrong).
* Ranges are half-open `[min, max)`, the usual convention: "disable UPI intent below 5.1.0" is `max: 5.1.0`.
* If no rule matches — or config couldn't be fetched — the built-in default applies, so an SDK never depends on the network to work.
* In the real SDK, rules arrive in the fetched config, are cached, and are evaluated when a checkout starts, never in the middle of one.

---

## 12. Android Example

The SDK's checkout `ViewModel`, restoring an in-flight payment after process death:

```kotlin
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.io.IOException
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch

/** Internal to the SDK: never exposed to merchants. */
internal interface StatusApi {
    suspend fun status(orderId: String): String // "pending" | "paid" | "failed"
}

internal class SdkCheckoutViewModel(
    private val saved: SavedStateHandle,
    private val api: StatusApi,
) : ViewModel() {

    /** Survives process death: written into the Activity's saved instance state. */
    val stage: StateFlow<String> = saved.getStateFlow(KEY_STAGE, "idle")

    init {
        // Recreated after the OS killed the process while the user was in the UPI app.
        if (stage.value == "awaiting_action" || stage.value == "polling") resumePolling()
    }

    /** Call just before launching the UPI app, 3DS challenge or bank page. */
    fun beforeAppSwitch(orderId: String, attemptId: String) {
        saved[KEY_ORDER] = orderId
        saved[KEY_ATTEMPT] = attemptId
        saved[KEY_STAGE] = "awaiting_action"
    }

    fun onReturnedFromAction() = resumePolling()

    private fun resumePolling() {
        val orderId: String = saved[KEY_ORDER] ?: return
        saved[KEY_STAGE] = "polling"
        viewModelScope.launch {
            var delayMs = 1_000L
            repeat(5) {
                val s = try { api.status(orderId) } catch (e: IOException) { "pending" }
                if (s != "pending") {
                    saved[KEY_STAGE] = s // "paid" or "failed": delivered to the merchant
                    return@launch
                }
                delay(delayMs)
                delayMs = (delayMs * 2).coerceAtMost(16_000L)
            }
            saved[KEY_STAGE] = "pending"
        }
    }

    private companion object {
        const val KEY_ORDER = "payflow.order_id"
        const val KEY_ATTEMPT = "payflow.attempt_id"
        const val KEY_STAGE = "payflow.stage"
    }
}
```

What happens internally:

* `SavedStateHandle` values are written into the Activity's saved instance state `Bundle`. When Android kills the process and later recreates the Activity, the SDK's `ViewModel` is created with the restored handle, so `stage` comes back as `awaiting_action`.
* `getStateFlow` exposes a saved value as a `StateFlow`; the SDK's UI observes it, and writes through `saved[KEY] = …` update both the flow and the saved state.
* The `init` block resumes polling for the **same order** — it never confirms a new attempt — so a restored checkout can't double-charge.
* Keys are prefixed with `payflow.` so they can't collide with anything the merchant stores, and the class is `internal`, keeping it out of the public API.
* The SDK creates this `ViewModel` with a factory using `CreationExtras` (which supply the `SavedStateHandle`), so merchants never construct it.

---

## 13. Flutter Example

The Dart side of the Flutter plugin, streaming SDK stage events from native code:

```dart
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Native SDKs push stage changes on this channel: {'stage': 'polling', 'orderId': 'ord_7781'}.
const _stageEvents = EventChannel('payflow/checkout_stage');

class CheckoutProgress extends StatefulWidget {
  const CheckoutProgress({super.key});

  @override
  State<CheckoutProgress> createState() => _CheckoutProgressState();
}

class _CheckoutProgressState extends State<CheckoutProgress> {
  StreamSubscription<dynamic>? _sub;
  String _stage = 'idle';

  @override
  void initState() {
    super.initState();
    _sub = _stageEvents.receiveBroadcastStream().listen(
      (event) {
        if (event is Map && event['stage'] is String) {
          setState(() => _stage = event['stage'] as String);
        }
      },
      onError: (Object _) {}, // native side reports errors through the result, not here
    );
  }

  @override
  void dispose() {
    _sub?.cancel(); // tells the native side to stop sending events
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Text(switch (_stage) {
        'confirming' => 'Starting payment…',
        'awaiting_action' => 'Complete the payment in your UPI or bank app.',
        'polling' => 'Confirming your payment…',
        'paid' => 'Payment received.',
        'failed' => 'Payment failed.',
        _ => '',
      });
}
```

What happens internally:

* `EventChannel.receiveBroadcastStream()` asks the native side (a `StreamHandler` in Kotlin and Swift) to start sending events; each event is encoded with the standard message codec and arrives on the Dart side as a `Map`.
* Cancelling the subscription in `dispose` calls the native handler's `onCancel`, so the native SDK stops emitting and releases its reference to the sink.
* The handler checks the event's shape before using it, because channel data is untyped at runtime.
* Card entry, 3DS and UPI launching all stay in native code; Dart only sees stage names and IDs, never card data.

---

## 14. iOS Example

Redacting and batching SDK telemetry with an actor:

```swift
import Foundation

struct TelemetryEvent: Codable, Sendable {
    let name: String
    let sdkVersion: String
    let durationMs: Int
    let detail: String
}

enum Redactor {
    /// Replaces any run of 12–19 digits (optionally separated by spaces or dashes) with a placeholder.
    static func redact(_ text: String) -> String {
        text.replacingOccurrences(of: #"\b(?:\d[ -]?){11,18}\d\b"#,
                                  with: "[redacted]", options: .regularExpression)
    }
}

/// Collects redacted events and uploads them in batches.
actor TelemetryBatcher {
    private var buffer: [TelemetryEvent] = []
    private let maxBatch: Int
    private let upload: @Sendable ([TelemetryEvent]) async -> Void

    init(maxBatch: Int = 20, upload: @escaping @Sendable ([TelemetryEvent]) async -> Void) {
        self.maxBatch = maxBatch
        self.upload = upload
    }

    func record(_ e: TelemetryEvent) async {
        buffer.append(TelemetryEvent(name: e.name, sdkVersion: e.sdkVersion,
                                     durationMs: e.durationMs, detail: Redactor.redact(e.detail)))
        if buffer.count >= maxBatch { await flush() }
    }

    func flush() async {
        guard !buffer.isEmpty else { return }
        let batch = buffer
        buffer.removeAll()
        await upload(batch)
    }
}

actor Uploads {
    private(set) var sizes: [Int] = []
    func add(_ n: Int) { sizes.append(n) }
}

print(Redactor.redact("confirm failed for card 4111 1111 1111 1111 at step 3"))
// confirm failed for card [redacted] at step 3

let uploads = Uploads()
let batcher = TelemetryBatcher(maxBatch: 20) { batch in await uploads.add(batch.count) }
for i in 0..<45 {
    await batcher.record(TelemetryEvent(name: "poll", sdkVersion: "5.2.1", durationMs: i, detail: "ok"))
}
await batcher.flush()
print(await uploads.sizes)   // [20, 20, 5]
```

What happens internally:

* `Redactor` runs a regular expression over each event's free-text detail, replacing anything that looks like a card number. It's a safety net: the SDK's events are designed not to contain such data in the first place.
* `TelemetryBatcher` is an actor, so `record` and `flush` never run concurrently and the buffer needs no locks. Every 20 events trigger an upload; the final `flush` sends the remaining 5.
* `TelemetryEvent` is a `Codable` value type, so a batch can be encoded to JSON for upload and safely passed between tasks (`Sendable`).
* A production SDK also persists unsent batches with a size cap, uploads only on suitable networks, samples high-volume events and respects the merchant's opt-out setting.

---

## 15. React Native Example

Subscribing to native SDK stage events in a hook, with cleanup:

```tsx
import { useEffect, useState } from 'react';
import { NativeEventEmitter, NativeModules } from 'react-native';

type Stage = 'idle' | 'confirming' | 'awaiting_action' | 'polling' | 'paid' | 'failed' | 'pending';

/** Mirrors the native SDK's checkout stage for progress UI. */
export function useCheckoutStage(): Stage {
  const [stage, setStage] = useState<Stage>('idle');

  useEffect(() => {
    const nativeModule = NativeModules.PayFlowCheckout;
    if (!nativeModule) return; // SDK not linked (e.g. in a test environment)
    const emitter = new NativeEventEmitter(nativeModule);
    const sub = emitter.addListener('PayFlowCheckoutStage', (event: { stage: Stage }) => {
      setStage(event.stage);
    });
    return () => sub.remove();
  }, []);

  return stage;
}
```

What happens internally:

* The native SDK emits `PayFlowCheckoutStage` events; `NativeEventEmitter` delivers them to JavaScript listeners on the JS thread.
* `sub.remove()` in the cleanup unregisters the listener when the component unmounts, so events from a later checkout don't update a dead component.
* Only small strings cross into the **JS heap**; card fields, 3DS and UPI remain in native code and native memory.
* With the New Architecture, a TurboModule spec can declare typed event emitters through codegen, replacing the stringly typed event name; Volume 9's [SDK Design §15](../../09-interview/sdk-design/README.md#15-react-native-example) shows the TurboModule spec.

---

## 16. FinTech Example

### PayFlow's SDK Release Engineering

| Practice | Detail |
| -------- | ------ |
| Versioning | Semantic versioning; public API checked by API-compatibility tools in CI (for example binary-compatibility validators on Android) |
| Distribution | Maven Central (Android), Swift Package Manager and CocoaPods (iOS), pub.dev (Flutter), npm (React Native) |
| Size gates | Per-module size measured on each build; regressions fail the release |
| Test matrix | Device farm across OS versions, low-memory devices, process-death tests, UPI apps installed and missing |
| Sandbox | Test keys, test cards and simulated UPI outcomes so merchants can test every result |
| Sample apps | One per platform, kept compiling against every release |
| Rollout | Release notes, migration guides, deprecation timelines; remote kill switches for new flows |
| Support policy | Last two majors supported; security fixes backported |

### Telemetry PayFlow Watches

| Signal | Use |
| ------ | --- |
| Checkout funnel by stage, SDK version and platform | Find regressions |
| UPI app detected / returned no result | Platform launch bugs |
| 3DS challenge shown / completed | Issuer and UX problems |
| Process restorations and their outcomes | Validate recovery paths |
| SDK crash-free sessions (from merchants' crash reports and the SDK's own guards) | Stability |

---

## 17. EdTech Example

| EduVerse need | SDK design |
| ------------- | ---------- |
| Small app for low-end phones | Core + UPI + cards modules only; no wallet module |
| EduVerse brand look | Elements with theme tokens; drop-in sheet for quick launch |
| UPI-heavy users | Process-death recovery; installed-app picker; QR fallback via remote config |
| Flutter app | Flutter plugin wrapping native SDKs; stage events for progress UI |
| Slow app updates | Kill switches cover bugs until EduVerse ships the fixed SDK |
| Multilingual students | SDK copy localized; server-driven error messages |

---

## 18. AI Example

* **Agent-triggered checkout.** If EduVerse's AI tutor suggests buying a course, it can open PayFlow's checkout sheet pre-filled with the order — but the human confirms inside SDK-owned UI, where the agent can't tap buttons or read card data.
* **Telemetry analysis.** Anomaly detection across SDK telemetry finds regressions by device model, OS version or UPI app faster than manual dashboards — for example a spike in "UPI app returned no result" on one vendor's update.
* **Integration assistants.** A coding assistant can generate merchant integration code from PayFlow's documentation; SDK APIs that are small, typed and hard to misuse produce better generated code, and sample apps give the assistant correct patterns.
* **On-device models.** Card OCR or smart method ordering can run inside the SDK, as long as model size fits the size budget and no images or card data leave the device.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing mobile SDKs for many developers, you would offer drop-in, element-level and lower-level APIs while keeping card collection inside SDK views. |
| **Razorpay** | If designing a checkout SDK for Indian merchants, you would invest in UPI app detection, intent handling and recovery after process death. |
| **Juspay** | If designing an SDK that sits across multiple gateways, you would drive method order and kill switches from server configuration. |
| **Cashfree** | If designing SDKs for Flutter and React Native merchants, you would wrap native SDKs rather than reimplementing payment UI per framework. |
| **Adyen** | If designing SDKs for global merchants, you would split payment methods into optional modules so apps include only what they use. |
| **PhonePe** | If designing an SDK other apps embed to pay via your app, you would keep its footprint minimal and its app-switch contract well documented. |

---

## 20. Architecture Insight

A Staff Engineer treats an SDK as **a distributed system whose nodes are other companies' apps**, upgraded on their schedule.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| UI ownership | Drop-in — consistent, less flexible | Headless — flexible, more merchant bugs |
| Packaging | One artifact — simple | Modules — smaller, more to version |
| Behaviour control | Hard-coded — predictable | Remote config — fixable, riskier pushes |
| Dependencies | Libraries — faster development | Platform APIs — fewer conflicts |
| Cross-platform | Reimplement per framework | Wrap native — consistent, card data stays native |

How experienced teams apply this:

* **Small, typed public API**; everything else internal.
* **Explicit state machine** with serializable state and restore paths.
* **Server-driven config with safe defaults** and version-targeted kill switches.
* **Budgets as release gates**: size, startup, memory, crash-free rate.
* **Redacted, documented telemetry.**
* **Native cores, thin wrappers.**

Experienced engineers ask:

> "If we shipped a bug in this release, how many devices would still run it a year from now — and what could we change from the server to protect them?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow is planning SDK 6.0. One proposal is a single artifact containing cards, 3DS, UPI, Google Pay, Apple Pay, the drop-in UI and all their dependencies — "one line to integrate". The other is a small core with optional modules per payment method and for the drop-in UI.

**Should the team:**

* **Option A** — Ship one all-in-one artifact?
* **Option B** — Ship a core plus optional modules?

<!-- diagram: diagrams/13-modular-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow SDK for<br/>thousands of merchant apps"] --> A
    Start --> B
    subgraph A["Option A — one artifact<br/>with every method"]
        A1["one dependency line"] --> A2["large binary · every<br/>dependency forced on all"]
    end
    subgraph B["Option B — core +<br/>optional modules"]
        B1["merchants add what they use"] --> B2["smaller apps · fewer<br/>conflicts · more to version"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is simplest to explain, but every merchant pays for every feature: a UPI-only EdTech app ships a 3DS SDK, wallet libraries and their transitive dependencies, growing its download size on the low-end phones where size matters most. Each bundled dependency is another chance to conflict with the merchant's own versions, and a bug in any part forces an update of the whole.

Option B lets merchants include exactly what they accept, keeps each module's dependencies isolated, and lets PayFlow update modules independently. The costs — more artifacts to version, a compatibility matrix between core and modules, slightly more integration steps — are manageable with a bill-of-materials artifact that pins compatible module versions together and a drop-in module that pulls in a sensible default set for merchants who want "one line".

Production SDKs at scale choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [SDK Design](../../09-interview/sdk-design/README.md) | Public API design for PayFlow's checkout SDK |
| Semantic Versioning specification | Version numbering rules |
| Android `SavedStateHandle` and Activity Result API docs | Process-death recovery |

---

## Chapter Summary

* A payment SDK takes card collection, 3DS, UPI, wallets, idempotency and status handling off merchants — but runs in their app, process and release cycle.
* Layer it as a small public API over UI components, a core and platform modules; ship optional modules so merchants include only what they use.
* Model checkout as a pure state machine with effects; ignore events that don't apply, and keep state serializable.
* Save a snapshot before every app switch and resume polling the same attempt after process death.
* Control quickly changing behaviour with server-driven config and version-targeted kill switches, always with safe built-in defaults.
* Keep dependencies few, size and startup within measured budgets, and callbacks on the main thread.
* Collect only redacted, documented telemetry; wrap native SDKs for Flutter and React Native; plan for a long tail of versions.

**Next chapters:** [Merchant Integration](../merchant-integration/README.md) · [Payment Gateway](../payment-gateway/README.md) · [SDK Design](../../09-interview/sdk-design/README.md)

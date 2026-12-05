# Payment SDK — Interview Questions

## Beginner

1. Why do payment providers ship mobile SDKs instead of only HTTP APIs?
2. What is the difference between a drop-in, an elements and a headless integration?
3. Why must a merchant still verify payments on its server after the SDK reports success?
4. Why should an SDK have a small public API?
5. Why is it hard to fix a bug in a payment SDK quickly?

## Intermediate

1. How would you structure a payment SDK into layers and modules?
2. Why model the SDK's checkout as a state machine with a reducer?
3. How does an SDK survive process death during a UPI payment?
4. What should be server-driven in an SDK, and what rules apply to remote config?
5. Why should Flutter and React Native SDKs wrap native SDKs?

## Senior

1. How do you keep an SDK from bloating or breaking merchants' builds?
2. Design privacy-safe telemetry for a payment SDK.
3. A UPI bug ships in SDK 5.0. Merchants update slowly. What do you do?
4. How do you test a payment SDK across devices, OS versions and failure modes?
5. What threading and lifecycle rules should a payment SDK follow?

## Staff Engineer

1. Design PayFlow's mobile SDK platform for Android, iOS, Flutter and React Native.
2. Define SLOs and release gates for an SDK you don't deploy yourself.
3. How would you plan a breaking 6.0 release without stranding merchants?

---

# Model Interview Answers

## Beginner

### Q1. Why do payment providers ship mobile SDKs instead of only HTTP APIs?

**Answer**

An SDK takes the hard, risky client work off merchants: collecting card numbers in its own views so merchant code never sees them, running 3-D Secure challenges, launching UPI apps correctly on each platform, integrating wallets, and handling idempotency, retries and status polling. With only an API, every merchant would rebuild this and some would get it wrong, costing money or expanding their PCI scope.

---

### Q2. What is the difference between a drop-in, an elements and a headless integration?

**Answer**

A drop-in integration shows a complete checkout sheet that the SDK owns — fastest to build, least customizable. Elements are SDK components, like a card field or UPI app picker, placed inside the merchant's own layout with theming. Headless means the merchant builds all the UI and calls the SDK's core for state, networking and app launching; card entry still uses SDK components so card data stays out of merchant code.

---

### Q3. Why must a merchant still verify payments on its server after the SDK reports success?

**Answer**

The SDK runs on the user's device, which the merchant doesn't control: results can be lost, delayed or tampered with on a modified device. The trustworthy signal is the server-side one — the provider's signed webhook or a server-to-server status check. The SDK's result is for showing progress to the user; fulfilment happens only after the server confirms.

---

### Q4. Why should an SDK have a small public API?

**Answer**

Every public type and function becomes a promise to merchants that must keep working for years, because merchants update slowly and depend on it. Internal code can be changed freely. A small public API lets the SDK team fix and improve internals without breaking anyone, and it's easier for merchants to learn and harder to misuse.

---

### Q5. Why is it hard to fix a bug in a payment SDK quickly?

**Answer**

The SDK is compiled into each merchant's app. A fix reaches users only after the merchant adopts the new SDK version, releases a new app version, and users install the update — which can take months. That's why SDKs rely on server-side kill switches and configuration to work around bugs in versions already in the field.

---

## Intermediate

### Q1. How would you structure a payment SDK into layers and modules?

**Answer**

A small public API (configuration, launcher, result type, theme) sits over UI components (drop-in sheet, card fields, method picker), a core (checkout state machine, networking, idempotency keys, retries, polling) and platform modules (3DS, UPI app detection and launch, Google Pay, Apple Pay), with telemetry and remote config alongside. Ship a required core and optional modules as separate artifacts, with modules registering themselves with the core, so merchants include only what they use and avoid unnecessary dependencies and binary size.

---

### Q2. Why model the SDK's checkout as a state machine with a reducer?

**Answer**

A reducer — (state, event) → (new state, effects) — makes every path explicit: confirming, awaiting an app switch, polling, done, pending, retryable error. Events that don't fit the current state, such as a late status after completion, are ignored in one place. State is plain data, so it can be saved and restored after process death, and the reducer is a pure O(1) function that can be unit-tested without devices. Effects (network calls, launching apps) run separately and feed outcomes back as events.

---

### Q3. How does an SDK survive process death during a UPI payment?

**Answer**

Before switching to the UPI app, the SDK saves a small snapshot — order ID, attempt ID, stage, idempotency key. On Android it uses `SavedStateHandle` in its `ViewModel` and the Activity Result API; on iOS a small file or defaults entry in its own namespace. If the OS kills the app while the user is in the UPI app, the recreated SDK reads the snapshot and resumes polling the same attempt instead of starting a new payment. Test it with Android's "Don't keep activities" and low-memory devices.

---

### Q4. What should be server-driven in an SDK, and what rules apply to remote config?

**Answer**

Things that may need to change faster than merchants release: kill switches for buggy flows, payment method availability and order, timeouts and polling schedules, error copy. Rules: ship safe built-in defaults; never block checkout waiting for config; cache the last good config; fetch it from the provider's endpoint over TLS and optionally verify a signature; target rules by SDK version, platform and merchant; apply changes at checkout start, not mid-flow; and keep the controllable surface small and tested, because a bad config push can break every version at once.

---

### Q5. Why should Flutter and React Native SDKs wrap native SDKs?

**Answer**

Wrapping keeps card data in native views and memory, out of the Dart and JavaScript heaps, and reuses certified native 3DS integrations and platform-specific UPI launching. Behaviour stays identical across frameworks and fixes land once. The wrapper provides idiomatic APIs — `Future`s and `Stream`s in Dart via platform channels, promises and hooks in TypeScript via TurboModules — with typed result and error mapping and event streams for progress.

---

## Senior

### Q1. How do you keep an SDK from bloating or breaking merchants' builds?

**Answer**

Minimize dependencies, prefer platform APIs, and use broad version ranges for unavoidable libraries; avoid heavy frameworks for small conveniences. Split into optional modules. Publish consumer R8/ProGuard rules and test with minification on. Measure binary size and method count per module on every build, failing releases on regressions. Do no work at app startup. Check public API compatibility in CI. Build sample apps with old and new versions of common dependencies (Kotlin, AGP, OkHttp, Xcode toolchains) to catch conflicts before merchants do.

---

### Q2. Design privacy-safe telemetry for a payment SDK.

**Answer**

Define an event schema of stages, outcomes, durations, error codes and versions — no PANs, CVVs, PINs, tokens or unnecessary personal data. Redact free text at the source as a safety net, sample high-volume events, batch in a bounded on-disk buffer and upload opportunistically with small payloads. Give merchants an opt-out and document exactly what's collected so they can complete Google Play data safety and Apple privacy declarations. On the backend, aggregate by SDK version, platform, device class and merchant, with short retention for raw events and access controls. Review the schema like an API.

---

### Q3. A UPI bug ships in SDK 5.0. Merchants update slowly. What do you do?

**Answer**

Immediately use the remote kill switch to disable the affected flow for SDK versions below the fix, falling back to a safe alternative such as QR or collect where allowed, and monitor the funnel to confirm the impact stops. Release 5.0.1 with the fix, notify affected merchants with clear upgrade guidance, and track adoption by version. Add server-side compensation if possible (for example, adjusting responses for old versions). Afterwards, write a post-mortem, add the failure mode to the device-farm test matrix, and review whether the flow should have shipped behind a remote flag from the start.

---

### Q4. How do you test a payment SDK across devices, OS versions and failure modes?

**Answer**

Unit-test the reducer, config evaluation and redaction as pure functions. Run instrumented tests on a device farm covering OS versions, low-memory devices and popular vendors. Script failure modes: process death during app switches ("Don't keep activities"), no UPI apps installed, UPI apps returning nothing, network loss mid-confirm, slow 3DS, rotation, dark mode, large fonts. Use a sandbox with test cards and simulated outcomes. Build sample apps with different dependency versions and minification. Profile size, startup and memory (Android Studio Profiler, Instruments) and check for leaks with LeakCanary.

---

### Q5. What threading and lifecycle rules should a payment SDK follow?

**Answer**

Public calls are safe on the main thread and never block it; I/O and crypto run on background threads; results and callbacks are delivered on the main thread. The SDK never holds `Activity` or view-controller references in long-lived objects — it uses the `Application` context and weak delegates — so it doesn't leak screens. It survives configuration changes and process death via saved state and the Activity Result API. It cancels work when its screens close (`viewModelScope`, task cancellation), does nothing at app startup beyond storing configuration, and never crashes the host app on unexpected input — it returns typed errors instead.

---

## Staff Engineer

### Q1. Design PayFlow's mobile SDK platform for Android, iOS, Flutter and React Native.

**Answer**

**Native cores** in Kotlin and Swift: a small public API, UI components with theme tokens, a core with the checkout reducer, networking with idempotency and retries, process-death recovery, platform modules (cards + 3DS, UPI, wallets) shipped as optional artifacts.

**Wrappers:** a Flutter plugin over platform channels and a React Native TurboModule, both thin, typed and event-capable.

**Server side:** versioned APIs that accept old SDK versions, a config service with version-targeted kill switches, and a telemetry pipeline with dashboards per version.

**Release engineering:** semantic versioning, API-compatibility checks, size and startup gates, a device-farm matrix, a sandbox and sample apps, distribution on each ecosystem's registry.

**Policy:** supported versions, deprecation timelines, security backports.

**Metrics:** checkout conversion by stage and version, crash-free sessions, adoption curves.

---

### Q2. Define SLOs and release gates for an SDK you don't deploy yourself.

**Answer**

SLOs measured from telemetry and server data, per SDK version: checkout success rate from confirm to final result, p95 time from tap to result excluding human time, process-restoration success rate, crash-free sessions attributable to the SDK, and a binary size budget per module.

Release gates: API-compatibility checks pass; size, startup and memory within budget; device-farm suites (including process death and app-switch scenarios) green; sample apps build with supported toolchains; new flows behind remote flags default-off.

Post-release: staged availability (early-access merchants first), funnel comparison against the previous version, and kill-switch readiness. Because rollout is slow and irreversible on devices, gates before release matter more than rollback after it.

---

### Q3. How would you plan a breaking 6.0 release without stranding merchants?

**Answer**

Justify each break by a concrete benefit, and group them into one major release. Ship deprecations in 5.x first with IDE warnings pointing to replacements, and make the new APIs available alongside the old ones where possible so merchants can migrate incrementally. Publish a migration guide, codemods or automated fixes where practical, and updated sample apps. Announce a support timeline: 5.x continues to receive fixes and security patches for a defined period, and server APIs keep supporting 5.x clients. Offer early-access builds to large merchants and incorporate feedback. Track adoption by merchant and version, reach out to laggards before the end of support, and keep kill switches working for 5.x throughout.

# SDK Design Interviews — Interview Questions

## Beginner

1. What is an SDK, and how is designing one different from designing an app?
2. Why should an SDK's public API be as small as possible?
3. Why shouldn't an Android SDK keep a reference to an `Activity`?
4. What is semantic versioning?
5. Why should an SDK document which thread its callbacks arrive on?

## Intermediate

1. Should an SDK report a declined payment as an exception or a result? Why?
2. What is the difference between source compatibility and binary compatibility?
3. Why is a public Kotlin `data class` risky in an SDK's API?
4. How do you keep an SDK from slowing down the host app's startup?
5. How would you wrap a native SDK for Flutter and React Native?

## Senior

1. Design an analytics SDK. Cover the API, batching, offline behaviour, battery and privacy.
2. How do you handle dependencies in an SDK so they don't conflict with the host app's?
3. How would you deprecate and remove a widely used public API?
4. Design the threading and lifecycle contract for a payments SDK's checkout.
5. How do you know your SDK is healthy when it runs in thousands of apps you can't see?

## Staff Engineer

1. Your company has separate Android, iOS, Flutter and React Native SDKs that have drifted apart. What's your strategy?
2. Should a payments SDK pin TLS certificates? Make the case and decide.
3. How would you run SDK releases so a bad version can't take down merchants' apps?

---

# Model Interview Answers

## Beginner

### Q1. What is an SDK, and how is designing one different from designing an app?

**Answer**

An SDK (software development kit) is a library other developers embed in their own apps. Designing one is different because your users are developers, and your code runs inside their app's process — on their main thread, in their memory and adding to their app size. You can't control how they call your API, and once a public method ships, changing it breaks their code. So SDK design focuses on a small, clear API, explicit behaviour and careful evolution.

---

### Q2. Why should an SDK's public API be as small as possible?

**Answer**

Every public class and method is a promise: integrators will depend on it, and removing or changing it later breaks their apps. A small API is easier to learn, harder to misuse and leaves the SDK team free to rewrite internals. Kotlin's `internal`, Swift's default `internal` access and Dart's `lib/src/` convention help keep implementation details hidden. Add public API only when there's a clear need.

---

### Q3. Why shouldn't an Android SDK keep a reference to an `Activity`?

**Answer**

An `Activity` is destroyed and recreated on rotation and when the user leaves the screen. If an SDK singleton keeps a reference to it, the garbage collector can't free the old activity and its whole view hierarchy — a memory leak in the host app. SDKs should use the application context for long-lived work and lifecycle-safe mechanisms like the Activity Result API to return results to screens.

---

### Q4. What is semantic versioning?

**Answer**

Semantic versioning numbers releases as MAJOR.MINOR.PATCH. A PATCH release fixes bugs without changing the API; a MINOR release adds features in a backward-compatible way; a MAJOR release contains breaking changes. It tells integrators how risky an upgrade is and lets dependency managers choose safe version ranges. It only works if the team is disciplined about what counts as breaking.

---

### Q5. Why should an SDK document which thread its callbacks arrive on?

**Answer**

Integrators usually update UI in a callback, and UI can only be touched from the main thread. If the SDK sometimes calls back on a background thread, the host app crashes or behaves unpredictably. Stating "results are delivered on the main thread" — and guaranteeing it — removes a whole class of bugs. Equally, the docs should say which methods are safe to call from any thread.

---

## Intermediate

### Q1. Should an SDK report a declined payment as an exception or a result? Why?

**Answer**

As a result. A declined card is a normal, expected outcome the integrator must handle, not an exceptional condition. Typed results (a sealed class or enum with Success, Pending, Cancelled and Failed) make every outcome visible in the type system, and the compiler can check that each is handled. Exceptions are better reserved for programming errors, like calling the SDK before initializing it, where failing fast helps the developer fix their integration.

---

### Q2. What is the difference between source compatibility and binary compatibility?

**Answer**

Source compatibility means integrators' code still compiles against the new SDK version. Binary compatibility means code already compiled against the old version — including other libraries in the host app — still works with the new version without recompiling. A change can keep one and break the other: adding a default parameter to a Kotlin function keeps source compiling but changes the compiled method signature, breaking binary compatibility. Tools like Kotlin's binary-compatibility-validator, Metalava and Swift's API breakage diagnostics catch these in CI.

---

### Q3. Why is a public Kotlin `data class` risky in an SDK's API?

**Answer**

A `data class` generates a constructor, `copy` and `componentN` functions from its properties. Adding a property later changes those generated signatures, which breaks binary compatibility for anyone compiled against the old version, and can break destructuring in source. For public configuration, use a class with a builder or a stable constructor; for results, use regular classes with `val` properties. Data classes are fine for internal code.

---

### Q4. How do you keep an SDK from slowing down the host app's startup?

**Answer**

Do no work at app launch beyond storing configuration: no disk reads, network calls or heavy object creation in `initialize`. Avoid automatic initialization through a `ContentProvider` (or let the host control it through Jetpack App Startup). Initialize lazily on first use, and move any necessary setup off the main thread. Measure the SDK's startup cost in a sample app with Macrobenchmark or Instruments in CI, and publish the budget so integrators can trust it.

---

### Q5. How would you wrap a native SDK for Flutter and React Native?

**Answer**

For Flutter, write a plugin: a Dart API backed by a platform channel (or Pigeon-generated typed bindings) that calls the Android and iOS SDKs and maps their results to Dart sealed classes. For React Native, write a TurboModule: a TypeScript spec that codegen turns into native interfaces, implemented by calling the native SDKs, with a JS wrapper exposing an idiomatic API such as a discriminated union of results. In both, keep the wrapper thin, version the bridge protocol, and test the wrapper against the native SDK's result cases.

---

## Senior

### Q1. Design an analytics SDK. Cover the API, batching, offline behaviour, battery and privacy.

**Answer**

API: `initialize(config)`, `track(event, properties)`, `identify(userId)`, `setConsent(...)` and `flush()` — `track` is non-blocking and safe from any thread. Internally, events go into a bounded on-disk queue (SQLite or a file) on a background thread, so nothing is lost if the app is killed. A scheduler sends batches when the queue reaches a size or age threshold, preferring Wi-Fi and charging for large backlogs, and uses WorkManager or background tasks for retries with backoff. Respect consent: no events before consent where required, easy opt-out and data deletion. Never collect personal data by default, and document collection for app store privacy disclosures. Budget size, memory and battery, and monitor delivery rates by SDK version.

---

### Q2. How do you handle dependencies in an SDK so they don't conflict with the host app's?

**Answer**

Minimize them: every dependency adds size and can clash with the version the host already uses. Prefer platform APIs (for example `HttpURLConnection` or `URLSession`) for simple needs. When a dependency is necessary, declare a wide compatible version range rather than forcing the latest, and test against the range. For libraries likely to conflict, consider shading (relocating the package) on Android, at the cost of size. Never expose dependency types in your public API, or a dependency upgrade becomes your breaking change. Track the dependency tree in CI.

---

### Q3. How would you deprecate and remove a widely used public API?

**Answer**

First provide the replacement and make migration easy. Mark the old API deprecated with a message pointing to the replacement (`@Deprecated` with `ReplaceWith` in Kotlin, `@available(*, deprecated, renamed:)` in Swift) so IDEs guide integrators. Announce a timeline in the changelog and docs, and keep the old API working for at least one major version. Use telemetry to measure how many apps still call it, and contact large integrators directly. Remove it only in a major release, with a migration guide.

---

### Q4. Design the threading and lifecycle contract for a payments SDK's checkout.

**Answer**

Public methods are callable from any thread; all results are delivered on the main thread. `initialize` stores configuration only, with no I/O. Checkout runs in an SDK-owned activity or view controller; on Android, the result returns through the Activity Result API so it survives rotation and process death, and on iOS via `async`/`await` or a completion handler on the main actor. The SDK never stores the host's activity or view controller. If the process dies mid-payment, the SDK reports `Pending` with the payment ID on recovery, and the merchant checks status on its server. All of this is written in the docs and enforced in the types.

---

### Q5. How do you know your SDK is healthy when it runs in thousands of apps you can't see?

**Answer**

Build observability into the SDK: sampled, anonymous telemetry with the SDK version, platform and OS, integration errors (misconfiguration, missing initialization), API latencies and error rates, and crash signatures attributed to SDK code. Keep it small, batched and privacy-safe, and let hosts disable it where required. On the server side, segment API traffic and errors by SDK version. Maintain a sample app tested on every release across devices and OS versions. Alert on version-segmented regressions, and watch support tickets and integration time as product metrics.

---

## Staff Engineer

### Q1. Your company has separate Android, iOS, Flutter and React Native SDKs that have drifted apart. What's your strategy?

**Answer**

Start by defining one canonical API contract — concepts, names, result types, errors and behaviour — and documenting where platform idioms legitimately differ. Decide the architecture: native Android and iOS SDKs as the source of truth, with Flutter and React Native as thin wrappers generated or tested against the contract. Consider sharing complex logic (for example the payment state machine) through a shared core such as Kotlin Multiplatform or a C++ library, if the team can support it. Add contract tests that run the same scenarios against all four. Converge in stages with deprecations, measure feature parity and support load, and assign clear ownership for the contract.

---

### Q2. Should a payments SDK pin TLS certificates? Make the case and decide.

**Answer**

For: pinning protects against attackers who can get a certificate trusted by the device, such as through a compromised or user-installed certificate authority. Against: in an SDK, a pin that no longer matches — after a certificate rotation or provider change — breaks payments in every app that hasn't updated the SDK, and SDK adoption is slow, so the outage can last months; it also complicates debugging for merchants. A reasonable decision: if you pin, pin to public keys you control, include backup keys, coordinate rotation years ahead, and have a remote kill switch for pinning; otherwise rely on standard TLS, Certificate Transparency and server-side fraud checks. Document the choice and the rotation plan.

---

### Q3. How would you run SDK releases so a bad version can't take down merchants' apps?

**Answer**

Prevent: compatibility checks, size and startup budgets, and a full test matrix across devices, OS versions and sample apps in CI. Stage: release candidates to beta partners, then general availability; encourage merchants to use staged rollouts of their own app updates. Protect: wrap SDK entry points so SDK exceptions are caught and reported rather than crashing the host where possible, and add server-controlled kill switches for risky features. Observe: version-segmented telemetry and crash attribution with alerts. Respond: fast patch releases, clear advisories to integrators, and server-side mitigations, since you can't force merchants to update.

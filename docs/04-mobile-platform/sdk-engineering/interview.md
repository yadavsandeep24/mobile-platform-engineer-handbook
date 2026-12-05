# SDK Engineering — Interview Questions

## Beginner

1. What is an SDK, and how is building one different from building an app?
2. What is semantic versioning?
3. Why should an SDK initialize lazily?
4. Why should an SDK return errors as values instead of throwing?
5. Why keep an SDK's public API small?

## Intermediate

1. What is the difference between source and binary compatibility?
2. Why does adding a default parameter in Kotlin break binary compatibility, and how do you avoid it?
3. How do transitive dependency conflicts happen, and how do you minimize them?
4. What is library evolution in Swift, and why does it matter for binary SDKs?
5. How do you distribute an SDK on Android and iOS?

## Senior

1. How would you detect breaking API changes automatically?
2. Design the threading and lifecycle contract for a payments SDK.
3. How do you keep an SDK's size and startup cost low?
4. How do you deprecate and remove an API in a widely used SDK?
5. What privacy and store requirements affect mobile SDKs?

## Staff Engineer

1. Design PayFlow's SDK program across Android, iOS, Flutter and React Native.
2. A security bug is found in an SDK version that thousands of apps embed and update slowly. What do you do?
3. Define the rules for accepting third-party SDKs into EduVerse's apps.

---

# Model Interview Answers

## Beginner

### Q1. What is an SDK, and how is building one different from building an app?

**Answer**

An SDK (software development kit) is a library that other developers embed in their apps to add a capability, such as payments, analytics or maps. Unlike an app team, an SDK team doesn't control the app its code runs in: it shares the host's process, main thread, memory, startup time, dependencies and download size, and it can't decide when the host updates. So an SDK must be small, fast, stable and compatible across many host configurations, because one mistake affects every app that embeds it.

---

### Q2. What is semantic versioning?

**Answer**

Semantic versioning numbers releases as MAJOR.MINOR.PATCH and makes each part a promise. A patch release (2.4.2) contains only compatible bug fixes; a minor release (2.5.0) adds new features compatibly; a major release (3.0.0) may break existing code. Developers declare ranges like `^2.4.0`, trusting that any 2.x release from 2.4.0 up is safe to adopt. Breaking that promise causes builds and apps to fail after routine updates.

---

### Q3. Why should an SDK initialize lazily?

**Answer**

Anything an SDK does at app launch adds to the host app's cold start, which users feel and app stores measure. Network calls, disk reads or heavy object creation during initialization can also cause jank or ANRs on the main thread. So `initialize` should just store configuration, and the real work should happen the first time the feature is used — or shortly before, in the background. Auto-initializing mechanisms like content providers should be optional so the host stays in control.

---

### Q4. Why should an SDK return errors as values instead of throwing?

**Answer**

If an SDK throws an exception into the host's code — especially from a callback or a background thread — and the host doesn't catch it, the whole app crashes, and the host takes the blame. Returning a result type such as `Failed(code, message)` makes every outcome explicit, lets the compiler remind callers to handle failures, and gives merchants stable error codes to act on. Exceptions are reserved for programming errors in very narrow cases, and never escape asynchronously.

---

### Q5. Why keep an SDK's public API small?

**Answer**

Everything public is a promise: once developers use it, changing or removing it breaks their apps, so it must be supported for years. A small API — a few entry points, configuration objects and result types — is easier to document, learn, test and keep compatible. Internals stay `internal` or private so they can be refactored freely. Tools like Kotlin's explicit API mode prevent things from becoming public by accident.

---

## Intermediate

### Q1. What is the difference between source and binary compatibility?

**Answer**

**Source compatibility** means code that compiled against the old version still compiles against the new one. **Binary compatibility** means code already compiled against the old version still links and runs with the new one without recompiling. They differ because compilers resolve calls to exact signatures: changing a method's parameters can keep source compatibility (thanks to defaults) but remove the old signature from the binary. Binary compatibility matters for SDKs because host apps contain other precompiled libraries that call your API and won't be recompiled when your SDK updates.

---

### Q2. Why does adding a default parameter in Kotlin break binary compatibility, and how do you avoid it?

**Answer**

Kotlin compiles a function with default parameters into one JVM method with all parameters, plus a synthetic `$default` helper. Changing `charge(amount: Long)` to `charge(amount: Long, currency: String = "INR")` removes the JVM method `charge(long)` and adds `charge(long, String)`. Kotlin callers recompiled against the new version are fine, but code compiled against the old version still references `charge(long)` and fails at runtime with `NoSuchMethodError`. Annotating the function with `@JvmOverloads` generates the shorter overloads, keeping `charge(long)`; alternatively, add a separate overload explicitly, or use configuration objects so new options never change signatures. API dump checks in CI catch the problem.

---

### Q3. How do transitive dependency conflicts happen, and how do you minimize them?

**Answer**

An app's build resolves one version of each library for the whole app. If the SDK depends on OkHttp 5 while the app or another SDK depends on OkHttp 4, Gradle picks the highest version by default, and code compiled against the other version may fail at runtime; Swift Package Manager refuses to resolve incompatible requirements, breaking the build. To minimize conflicts: depend on as few libraries as possible, prefer platform APIs for simple needs, support wide compatible version ranges and test the extremes, never expose dependency types in the public API, upgrade shared libraries' major versions only in your own major releases, and shade only small libraries when isolation is essential.

---

### Q4. What is library evolution in Swift, and why does it matter for binary SDKs?

**Answer**

Library evolution (`BUILD_LIBRARY_FOR_DISTRIBUTION` in Xcode, `-enable-library-evolution` for `swiftc`) makes a Swift module resilient: it emits a textual `.swiftinterface`, so the binary framework works with apps built by newer compiler versions, and it lets public types change layout in compatible ways. Non-frozen structs can gain stored properties and non-frozen enums can gain cases in later versions; clients must handle unknown cases with `@unknown default`. Types marked `@frozen` give up this flexibility for performance. Without library evolution, a binary SDK would have to be rebuilt for every Swift compiler version its customers use.

---

### Q5. How do you distribute an SDK on Android and iOS?

**Answer**

On **Android**, publish an AAR with a POM to Maven Central (signed, with sources), including consumer R8/ProGuard rules so the host's shrinker keeps what the SDK needs, dependency metadata, and ideally a Baseline Profile.

On **iOS**, publish an XCFramework (built with library evolution, covering device and simulator architectures) as a Swift Package Manager binary target, or as source, plus a code signature and a privacy manifest; CocoaPods remains in use for existing projects, though its central Specs repository is being made read-only.

Cross-platform wrappers ship as a federated Flutter plugin on pub.dev and an npm package with a Codegen spec for React Native.

Every release includes a changelog, a compatibility matrix and dSYMs or mapping files for crash symbolication.

---

## Senior

### Q1. How would you detect breaking API changes automatically?

**Answer**

**Android:** generate a dump of the public ABI with JetBrains' binary-compatibility validator (or the Kotlin Gradle plugin's ABI validation) or Metalava, commit it, and fail CI when the dump changes without an explicit update; reviewers then judge whether the diff is additive (minor) or breaking (major).

**Swift:** compare `.swiftinterface` files between releases or use `swift package diagnose-api-breaking-changes` against the last tag.

**Behavioural checks:** run old compiled clients — sample apps built against the previous release — against the new SDK in CI, catching binary breaks the dump might miss, such as changed behaviour of a default.

**Process:** label pull requests that change public API, require approval from an API owner, and generate changelog entries from the diffs.

---

### Q2. Design the threading and lifecycle contract for a payments SDK.

**Answer**

**Threading:**

* Every public method is safe to call from the main thread and returns quickly.
* Long work runs on SDK-owned background executors (or the caller's coroutine scope, for suspend APIs).
* Callbacks are delivered on the main thread, exactly once per call.
* Suspend and async variants respect cancellation.

**Lifecycle:**

* `initialize` stores configuration and holds only the application context.
* No work starts until first use; there are no background services or periodic work unless the merchant opts in.
* The checkout UI is the SDK's own Activity or view controller, so the SDK manages configuration changes and process death itself — saving the payment ID before external hand-offs and reconciling with the server on return.
* Results for a finished host screen are dropped safely.

All of this is documented in the API reference and verified by tests that call the API from different threads and recreate Activities ([Android](../android/README.md)).

---

### Q3. How do you keep an SDK's size and startup cost low?

**Answer**

**Measure:** use a reference host app — download size with and without the SDK, after R8 or Swift optimizations, per ABI; cold-start benchmarks with and without the SDK — on every release in CI.

**Reduce size:**

* Split into modular artifacts (core plus optional features).
* Avoid bundled fonts and large images.
* Ship tight consumer keep rules so R8 can remove unused code.
* Avoid native libraries or ship them per ABI.
* Drop unnecessary dependencies.

**Reduce startup:** no auto-initialization by default, an `initialize` that only stores configuration, lazy creation of networking and storage, and pre-warming (such as a TLS connection) only when the feature is about to be used. Ship a Baseline Profile covering the SDK's hot paths.

**Publish** the numbers in each release so merchants can see the cost.

---

### Q4. How do you deprecate and remove an API in a widely used SDK?

**Answer**

1. Ship the replacement first, in a minor release.
2. Mark the old API deprecated with a compiler-visible annotation that names the replacement — `@Deprecated(replaceWith = ReplaceWith(...))` in Kotlin, `@available(*, deprecated, renamed:)` in Swift — so IDEs offer a fix-it.
3. Document it in the changelog and a migration guide, and keep it working for a published period, for example at least two minor releases or six months.
4. Use opt-in SDK telemetry to measure how many apps still call it, and contact large merchants directly.
5. Remove it only in the next major version, batched with other breaking changes so merchants migrate once.

Security-critical removals may need a faster path, with direct outreach and server-side enforcement.

---

### Q5. What privacy and store requirements affect mobile SDKs?

**Answer**

**On Apple platforms:**

* Apps must include privacy manifests (`PrivacyInfo.xcprivacy`) declaring collected data types, tracking domains and "required reason" API usage (such as `UserDefaults` or file timestamps).
* Commonly used third-party SDKs must ship their own manifests and be code-signed.
* Missing declarations can block App Store submission.

**On Google Play:** apps fill in a data-safety form covering what their SDKs collect, and the Google Play SDK Index can flag SDK versions with policy or security issues.

**SDK obligations:**

* Document data collection precisely, collect the minimum, and make telemetry opt-in or configurable.
* Avoid device identifiers unless essential.
* Support consent requirements for regulated users, such as minors in education apps.
* Keep declarations updated with every release.

---

## Staff Engineer

### Q1. Design PayFlow's SDK program across Android, iOS, Flutter and React Native.

**Answer**

**Architecture:** one native payment core per OS (Kotlin for Android, Swift for iOS), sharing validation and models via Kotlin Multiplatform where useful ([Kotlin Multiplatform](../kotlin-multiplatform/README.md)). Thin bindings sit on top: a federated Flutter plugin (Pigeon) and a React Native TurboModule package (Codegen). Card entry, 3-D Secure and UPI hand-offs are native screens owned by the SDK.

**API:** small and consistent across platforms — `initialize(config)`, `startCheckout(orderToken, idempotencyKey)` returning a typed result, plus an analytics event stream. Errors are values with shared error codes.

**Compatibility:** semantic versioning across all packages, API dumps and old-client tests in CI, a published support policy (OS versions, framework versions, support windows for majors) and deprecation rules.

**Quality gates:** size and startup budgets measured in reference host apps for every platform, integration tests on a device farm, and beta channels with design partners.

**Operations:** opt-in telemetry by SDK and host version, per-payment-method kill switches, minimum-version enforcement for security fixes, and incident runbooks.

**Organization:** a platform team owns the core and release process, with API review boards including Android, iOS and cross-platform engineers.

---

### Q2. A security bug is found in an SDK version that thousands of apps embed and update slowly. What do you do?

**Answer**

**Assess:** determine severity, affected versions and whether exploitation is possible without the client — whether server-side mitigation is possible.

**Mitigate server-side first:** that works for every version immediately — block the vulnerable request pattern, require additional verification, or disable the affected feature with a remote kill switch.

**Fix:** ship patch releases for every supported major line (backports) under a coordinated disclosure timeline, with clear upgrade instructions and an advisory.

**Notify:** contact affected merchants directly, prioritized by user count using SDK-version telemetry, and use app-store channels where available (such as SDK Index notices).

**Enforce:** if necessary and announced in advance, reject requests from vulnerable versions after a deadline, with an in-app message path.

**Afterwards:** run a blameless review covering how the bug shipped, why detection was slow, and how to reduce update latency next time (shorter support windows, better update tooling for merchants).

---

### Q3. Define the rules for accepting third-party SDKs into EduVerse's apps.

**Answer**

**Intake review:** every new SDK or major upgrade needs one, with an owner and a written justification. Criteria:

* Measured download-size and cold-start impact within budgets.
* No main-thread work at launch, and auto-initialization can be disabled.
* Dependency compatibility, with no conflicting majors.
* Stability in a test build.
* Documented data collection consistent with policies for minors and privacy-manifest compliance.
* An active maintenance record supporting EduVerse's minimum OS versions.
* An acceptable licence.

**Integration:** each SDK is wrapped behind an EduVerse interface, initialized lazily, guarded by a remote kill switch, and stubbed in tests and benchmarks.

**Ongoing:** automated alerts for SDK Index or advisory notices, a quarterly review of each SDK's value against its cost, and removal of unused SDKs.

**Enforcement:** CI fails if a new dependency appears without an intake record, and size and startup gates catch regressions from SDK upgrades. This keeps the app's budgets intact as the team and vendor list grow.

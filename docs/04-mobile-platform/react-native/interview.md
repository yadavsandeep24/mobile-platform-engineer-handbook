# React Native — Interview Questions

## Beginner

1. What is React Native, and how is it different from a web view app?
2. What runs on the JS thread and what runs on the UI thread?
3. What is Hermes?
4. Why do lists need a `key` or `keyExtractor`?
5. Why must you clean up subscriptions in `useEffect`?

## Intermediate

1. What was the bridge, and what were its limitations?
2. What is JSI?
3. What are TurboModules and Codegen?
4. Explain Fabric's render, commit and mount phases.
5. How does memory split between the JS heap and the native heap?

## Senior

1. A React Native screen feels slow on mid-range Android phones. How do you diagnose and fix it?
2. When should a native method be synchronous, and when asynchronous?
3. How would you migrate a large app and its native modules to the New Architecture?
4. What are the risks of over-the-air updates, and how do you manage them?
5. How do you keep secrets and sensitive operations safe in a React Native app?

## Staff Engineer

1. Design PayFlow's React Native SDK so merchants on different React Native versions can integrate it safely.
2. Should EduVerse move its native apps to React Native? How would you decide and roll it out?
3. Define the performance and reliability signals for a large React Native app, and how you'd enforce them.

---

# Model Interview Answers

## Beginner

### Q1. What is React Native, and how is it different from a web view app?

**Answer**

React Native is a framework for building mobile apps with React and JavaScript or TypeScript. A web view app renders HTML inside an embedded browser, so it looks and scrolls like a web page. React Native instead turns components like `<View>` and `<Text>` into real native platform views, so the app uses native scrolling, text rendering and accessibility. Your logic runs in a JavaScript engine inside the app and talks to native code through React Native's runtime.

---

### Q2. What runs on the JS thread and what runs on the UI thread?

**Answer**

The JS thread runs your JavaScript: React rendering, effects, event handlers, state updates and business logic. The UI thread is the platform's main thread: it owns the native views, receives touches, and applies the view changes React Native computes. If the JS thread is busy, taps and JS-driven updates are delayed, but native scrolling can keep going; if the UI thread is busy, everything freezes. That's why heavy work is kept off both.

---

### Q3. What is Hermes?

**Answer**

Hermes is a JavaScript engine built by Meta specifically for React Native, and it's the default engine. It compiles JavaScript to bytecode when the app is built, so the phone doesn't have to parse and compile source code at startup, which makes launch faster and uses less memory. It has a garbage collector designed for mobile, and it supports debugging and heap snapshots through React Native DevTools.

---

### Q4. Why do lists need a `key` or `keyExtractor`?

**Answer**

React compares the new list of children with the old one to decide what changed. A stable key, such as a transaction ID, tells React which item is which, so when items are inserted, removed or reordered it can update the right rows and keep each row's state. Without stable keys, React matches by position, which causes extra work and bugs like a selected row's highlight jumping to another item. Using array indexes as keys has the same problem when the list changes.

---

### Q5. Why must you clean up subscriptions in `useEffect`?

**Answer**

Effects often start things that keep running: event listeners, timers, WebSocket connections or native event subscriptions. If the component unmounts without stopping them, they keep firing, keep the component's closure and data alive in memory, and may call into native code or update state that no longer exists. Returning a cleanup function from `useEffect` that removes the listener or clears the timer stops this. It also runs before the effect re-runs when its dependencies change.

---

## Intermediate

### Q1. What was the bridge, and what were its limitations?

**Answer**

In the original architecture, JavaScript and native code communicated only through the **bridge**: every call was serialized to JSON, queued, sent asynchronously in batches, and parsed on the other side. Limitations: serialization cost grew with message size and was paid twice; nothing could be synchronous, so JavaScript couldn't even measure a view immediately; all native modules were initialized at startup; and contracts were untyped strings, so mismatches failed at runtime. Under load, queued messages delayed UI updates by frames.

---

### Q2. What is JSI?

**Answer**

JSI, the JavaScript Interface, is a C++ API to the JavaScript engine. It lets native code expose host objects and functions that JavaScript calls directly, with values converted between JS and C++ instead of serialized to JSON. Calls can be synchronous, returning in the same call stack, and JavaScript can hold references to C++ objects. JSI is engine-agnostic and is the foundation for TurboModules and Fabric. A JSI call costs roughly a function call plus argument conversion, but a synchronous call still blocks the JS thread for its duration.

---

### Q3. What are TurboModules and Codegen?

**Answer**

TurboModules are native modules in the New Architecture: native APIs exposed to JavaScript through JSI, loaded lazily on first use rather than at startup. Codegen reads a typed TypeScript (or Flow) spec — an interface named `Spec` in a file starting with `Native` — at build time and generates the native interfaces (an abstract Java class on Android, an Objective-C protocol and C++ JSI class on iOS). Developers implement those interfaces, so if the JS contract and native implementation disagree, the build fails instead of the app crashing at runtime.

---

### Q4. Explain Fabric's render, commit and mount phases.

**Answer**

In **render**, React runs your components on the JS thread and reconciles the output; for each host component, Fabric creates or clones an immutable C++ shadow node through JSI, sharing unchanged subtrees. In **commit**, Yoga computes layout (Flexbox) for the changed nodes and the new shadow tree becomes the next tree to show. In **mount**, Fabric diffs the previous and next trees into a minimal list of mutations — create, update, delete, insert, remove — and applies them to native views on the UI thread. Work is proportional to what changed: re-rendered components, dirty layout nodes and resulting mutations.

---

### Q5. How does memory split between the JS heap and the native heap?

**Answer**

The Hermes heap holds JavaScript objects: state, props, React's fiber tree, closures and parsed data, managed by Hermes's garbage collector. The native heap holds Fabric's C++ shadow nodes, JSI host objects, native views, bitmaps and module data, managed by reference counting, ARC on iOS, and ART's GC on Android. A lean JS heap can coexist with a large native footprint from images or too many mounted views. References across the boundary keep native memory alive until the JS side releases them, so leaked JS listeners or closures can hold native resources too. You profile both: Hermes heap snapshots and native tools such as Android Studio Profiler or Instruments.

---

## Senior

### Q1. A React Native screen feels slow on mid-range Android phones. How do you diagnose and fix it?

**Answer**

I'd profile a **release** build on a representative device. React Native DevTools' profiler and React's Profiler show which components re-render and why; a Hermes CPU profile shows JS-thread hot spots; Android Studio's system trace or Perfetto shows UI-thread work and dropped frames. JS-thread fixes include moving state closer to where it's used, `memo` with stable `useCallback` props, virtualized lists with `keyExtractor` and `getItemLayout` (or FlashList), and moving heavy computation to native modules. UI-thread fixes include reducing view nesting, image sizing and running animations natively (Reanimated). I'd verify with frame-time percentiles before and after, and add a performance test so regressions are caught in CI.

---

### Q2. When should a native method be synchronous, and when asynchronous?

**Answer**

A synchronous TurboModule method blocks the JS thread until it returns, so it should only be used for cheap, guaranteed-fast, in-memory operations: reading a cached flag, the current locale, a constant computed at startup. Anything involving disk, network, IPC, secure hardware, user prompts or large data conversion must be asynchronous and return a `Promise`, doing the work on a native background thread. Synchronous calls also interact with rendering: blocking during a render delays the frame. When in doubt, async — an extra loading state is cheaper than a frozen app.

---

### Q3. How would you migrate a large app and its native modules to the New Architecture?

**Answer**

**Inventory:** list every native dependency and check New Architecture support; upgrade, replace or fork the ones that lack it. Upgrade React Native in steps, following the upgrade helper, rather than jumping many versions.

**Enable and test:** the interop layers let many legacy modules and components work unchanged, so I'd enable the New Architecture in a branch and run the full test suite and manual journeys.

**Convert in-house modules:** write typed specs and implement the generated interfaces, prioritizing frequently called modules and ones that benefit from synchronous access or lazy loading.

**Measure:** startup time, frame times, memory and crash rate versus the old build on reference devices.

**Roll out:** staged rollout with crash and ANR gates and a quick path back to the previous binary. I'd also watch for behaviour changes such as layout timing differences and stricter threading assumptions.

---

### Q4. What are the risks of over-the-air updates, and how do you manage them?

**Answer**

**Risks:**

* A bundle can call native APIs the installed binary doesn't have, causing crashes.
* A bad bundle reaches users quickly, bypassing store review.
* Updates can partially download or conflict with app state migrations.
* Store policies forbid changing the app's purpose through downloaded code.

**Management:**

* Target bundles at an exact runtime version or native fingerprint.
* Sign bundles and verify integrity.
* Roll out in stages (1% → 10% → 100%) with automatic rollback when the JS error rate or crash rate rises.
* Apply updates on next launch rather than mid-session for most changes.
* Keep an embedded fallback bundle.
* Treat OTA releases with the same review, testing and monitoring as store releases.

---

### Q5. How do you keep secrets and sensitive operations safe in a React Native app?

**Answer**

Assume anything in the JavaScript bundle or JS memory is readable: the bundle can be extracted and decompiled, and a debugger or rooted device can inspect memory. So no API secrets in the bundle (use server-issued, short-lived tokens), private keys in the Android Keystore or iOS Secure Enclave via a native module, and card entry in native SDK screens so card data never touches JavaScript. Tokens are stored with Keychain or Keystore-backed storage, not plain AsyncStorage. Sensitive screens are protected from screenshots and app-switcher snapshots (`FLAG_SECURE` on Android, a privacy overlay on iOS). Network calls use TLS with optional pinning, and the server validates everything — a client check can always be bypassed.

---

## Staff Engineer

### Q1. Design PayFlow's React Native SDK so merchants on different React Native versions can integrate it safely.

**Answer**

**Core:** the payment logic stays in PayFlow's native Android and iOS SDKs. The React Native package is a thin TurboModule with a Codegen spec: `initialize`, `startCheckout(orderToken, idempotencyKey)` returning a discriminated result, and an event subscription for analytics. Card data and keys never enter JavaScript.

**Compatibility:** support the New Architecture as the primary path, document the minimum React Native version, and test a matrix of supported versions in CI with example apps. Autolinking and a config plugin support Expo users. Native SDK versions are pinned per package version.

**Versioning:** semantic versioning; spec changes are additive within a major version; deprecations last two minor releases with runtime warnings.

**Reliability:** the SDK never throws into the host app; every failure maps to a typed error code. Retries reuse idempotency keys.

**Observability:** SDK version and React Native version in telemetry; funnel and error-code dashboards; size budget per release.

**Rollout:** beta channel to design partners, then GA, with a remote kill switch for new payment methods. See [SDK Engineering](../sdk-engineering/README.md).

---

### Q2. Should EduVerse move its native apps to React Native? How would you decide and roll it out?

**Answer**

**Goals and constraints first:** the goals are faster cross-platform delivery and a shared web/mobile skill set; the constraints are performance on low-end devices, deep native features (background downloads, DRM video, widgets) and the existing team's skills.

**Evaluate with a brownfield pilot:** embed a React Native screen (for example, the course catalogue) in the native apps and measure screen-open time, frame times on low-end devices, memory, crash rate, bundle size and developer velocity against native equivalents.

**Decide by surface:** content and form-heavy screens are good candidates; downloads, playback and system integrations stay native behind TurboModules.

**Roll out:** migrate incrementally, screen by screen, behind feature flags, with a shared design system and a typed native boundary. Define exit criteria in advance — if p90 frame time or crash-free users regress beyond a threshold, pause.

Compare honestly with [Flutter](../flutter/README.md) and [Kotlin Multiplatform](../kotlin-multiplatform/README.md), which make different trade-offs (own rendering, or shared logic with native UI).

---

### Q3. Define the performance and reliability signals for a large React Native app, and how you'd enforce them.

**Answer**

**Signals:**

* Cold start to interactive (p50/p90 per device tier).
* JS-thread long tasks and dropped frames per screen.
* Screen render time (navigation start to content drawn).
* JS error rate and unhandled promise rejections.
* Native crash rate, ANRs and hangs.
* Memory exits.
* Bundle size and OTA adoption.

**CI enforcement:** automated performance tests on reference Android and iOS devices measure startup and scripted scrolls, failing on regressions; bundle-size checks run on every merge; lint rules catch inline handlers in hot lists.

**Production:** telemetry tags every signal with app version, OTA bundle ID and React Native version, so a bad OTA bundle shows up immediately and can be rolled back automatically.

**Rollout:** both store releases and OTA bundles use staged rollouts with crash, ANR and JS-error gates.

**Ownership:** each screen has an owner and a dashboard; quarterly reviews fund the worst offenders. See [Observability](../../08-system-design/observability/README.md) and [Performance](../performance/README.md).

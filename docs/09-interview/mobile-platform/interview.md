# Mobile Platform Interviews — Interview Questions

## Beginner

1. What is the main thread, and why must it not be blocked?
2. What is the difference between a configuration change and process death on Android?
3. What is a memory leak in a garbage-collected or reference-counted language?
4. What is the difference between a cold start and a warm start?
5. Why should a mobile app never store an auth token in plain text?

## Intermediate

1. What causes an ANR on Android, and how would you find the cause?
2. Explain retain cycles in Swift and how to break them.
3. Why doesn't `async` / `await` stop heavy JSON parsing from freezing a Flutter UI?
4. How do you make a file upload complete even if the user closes the app?
5. What is the React Native New Architecture, and what problem does it solve?

## Senior

1. Users report the app restarts a flow after returning from the camera. Walk through diagnosis and fix across Android and iOS.
2. How would you reduce cold start time by 30% in a large app?
3. Crash-free users dropped from 99.8% to 99.2% after a release. What do you do in the first hour?
4. How do you find and fix memory problems in a React Native app, given the JS and native heaps?
5. How do you keep scrolling smooth in a feed of images on low-end devices?

## Staff Engineer

1. How would you set and enforce performance budgets across 15 feature teams in one app?
2. Your company is deciding whether to move its apps to a cross-platform framework. How do you evaluate it?
3. How would you run an on-device AI feature safely across a device fleet that ranges from 2 GB to 12 GB of RAM?

---

# Model Interview Answers

## Beginner

### Q1. What is the main thread, and why must it not be blocked?

**Answer**

The main thread (or UI thread) is the one thread that handles user input and draws the screen. At 60 Hz it must finish each frame's work in about 16.7 milliseconds. If you run slow work on it — network calls, disk access, heavy parsing — frames are dropped and the app stutters; on Android, an input event that isn't handled for about 5 seconds triggers an "App isn't responding" dialog. Slow work belongs on background threads, coroutines, isolates or tasks.

---

### Q2. What is the difference between a configuration change and process death on Android?

**Answer**

A configuration change, such as rotation or a language change, destroys and recreates the activity while the process keeps running, so the `ViewModel` survives. Process death happens when the system kills the app's whole process in the background to reclaim memory; when the user returns, a new process starts and only saved instance state (for example `SavedStateHandle`) and persistent storage survive. Code that keeps important state only in a `ViewModel` loses it after process death.

---

### Q3. What is a memory leak in a garbage-collected or reference-counted language?

**Answer**

A leak is an object that's no longer needed but can't be freed because something still references it. In a garbage-collected runtime like the JVM or Dart, that means it's still reachable from a root, such as a static field or a registered listener. In Swift's reference counting, it usually means a retain cycle — two objects holding strong references to each other. Leaks make memory grow over time, causing out-of-memory crashes and more frequent background kills.

---

### Q4. What is the difference between a cold start and a warm start?

**Answer**

A cold start launches the app when no process exists: the system creates the process, initializes the app object and builds the first screen, so it's the slowest. A warm start happens when the process is still alive but the activity or scene must be recreated. A hot start just brings an already-running screen to the front. Teams measure and optimize cold start because it's the worst case users experience.

---

### Q5. Why should a mobile app never store an auth token in plain text?

**Answer**

Files in app storage can be read on rooted or jailbroken devices, may be included in backups, and can leak through bugs or logs. A stolen token lets an attacker act as the user. Tokens should be protected with platform security: the Android Keystore (encrypting data with a hardware-backed key where available) or the iOS Keychain. Tokens should also be short-lived so a leak does limited damage.

---

## Intermediate

### Q1. What causes an ANR on Android, and how would you find the cause?

**Answer**

An ANR happens when the main thread is blocked for too long — for example, an input event not handled within about 5 seconds. Common causes are disk or network I/O on the main thread, lock contention with a background thread, heavy work in `onCreate` or in a `BroadcastReceiver`, and deadlocks. In development, StrictMode flags disk and network access on the main thread. In production, Android vitals and crash reporting tools collect ANR traces showing the main thread's stack at the time; you look for what it was waiting on. The fix is moving the work off the main thread or removing the contention.

---

### Q2. Explain retain cycles in Swift and how to break them.

**Answer**

Swift uses ARC: an object is freed when its strong reference count reaches zero. A retain cycle happens when objects hold strong references to each other — commonly an object that stores a closure which captures `self` strongly — so neither count reaches zero and both leak. You break it with `weak` (an optional reference that becomes `nil` when the object is freed) or `unowned` (non-optional, for cases where the referenced object always outlives the reference). In closures, use `[weak self]` and `guard let self`. Xcode's memory graph and Instruments' Leaks tool find cycles.

---

### Q3. Why doesn't `async` / `await` stop heavy JSON parsing from freezing a Flutter UI?

**Answer**

`async` / `await` lets an isolate wait for I/O without blocking, but it doesn't move CPU work elsewhere. `jsonDecode` is synchronous, so inside an `async` function it still runs on the UI isolate, which is single-threaded, and frames can't be produced until it finishes. To keep the UI responsive, run the parsing on another isolate with `Isolate.run` or `compute`, which have their own heap and thread. For small payloads, the cost of spawning an isolate may outweigh the benefit.

---

### Q4. How do you make a file upload complete even if the user closes the app?

**Answer**

On Android, enqueue it with WorkManager: the request is persisted, survives process death and reboot, waits for a network constraint, and retries with backoff. On iOS, use a background `URLSession` configuration, which hands the transfer to a system process that continues even if the app is suspended or terminated, then relaunches the app in the background to deliver the result. In both cases, make the upload idempotent on the server — keyed by a client-generated ID — so retries can't create duplicates.

---

### Q5. What is the React Native New Architecture, and what problem does it solve?

**Answer**

The legacy architecture sent JS-to-native calls as serialized, asynchronous messages over a bridge, which added latency, copying and made synchronous calls impossible. The New Architecture uses JSI, a C++ interface that lets JavaScript hold references to native host objects and call them directly. TurboModules are lazily loaded native modules built on JSI, and Fabric is the new renderer with a C++ shadow tree that supports synchronous layout when needed. Hermes, the default engine, compiles JavaScript to bytecode ahead of time for faster startup.

---

## Senior

### Q1. Users report the app restarts a flow after returning from the camera. Walk through diagnosis and fix across Android and iOS.

**Answer**

The pattern — low-end devices, after a memory-heavy app — points to the system killing the backgrounded process. On Android, reproduce with `adb shell am kill <package>` while the app is in the background, or "Don't keep activities". Confirm the state lived only in memory. Fix by putting small UI state in `SavedStateHandle` and durable data in Room, and restore on recreation. On iOS, the system can terminate suspended apps; use scene state restoration (`NSUserActivity` or `@SceneStorage`) plus persistent storage. In Flutter, use `RestorationMixin`; in React Native, persist and rehydrate. Add a metric for "flow restored vs restarted" to confirm the fix in production, and add a process-death test to the flow's UI tests.

---

### Q2. How would you reduce cold start time by 30% in a large app?

**Answer**

Measure first: a Macrobenchmark (Android) or the App Launch template in Instruments (iOS) on a mid-range device, plus production startup metrics by device class, to get a baseline and a trace. In the trace, find work on the critical path before the first frame — SDK initializations, dependency graph construction, disk reads, network calls. Defer everything not needed for the first screen, initialize SDKs lazily or after first frame, move I/O off the main thread, and slim the first screen. On Android, add Baseline Profiles so hot code is precompiled. Lock in the gain with a startup benchmark in CI that fails on regression, and track P50 and P90 startup in production.

---

### Q3. Crash-free users dropped from 99.8% to 99.2% after a release. What do you do in the first hour?

**Answer**

First limit the damage: halt the staged rollout in Play Console or pause the phased release in App Store Connect, and disable any new feature behind a remote flag if it's implicated. Then triage in crash reporting: sort by new issues in this version, check whether one signature dominates, and look at device, OS version and app version breakdowns. Read the stack traces and correlate with the release diff. Decide quickly between a server-side or flag fix, a hotfix release, or waiting for more data. Communicate status to stakeholders, and afterwards hold a blameless postmortem and add a release gate, such as a crash-rate threshold during staged rollout.

---

### Q4. How do you find and fix memory problems in a React Native app, given the JS and native heaps?

**Answer**

Treat them as two separate heaps. For the JS heap, take Hermes heap snapshots before and after repeating a navigation, and compare retained objects; common leaks are listeners and timers without effect cleanup, closures captured by long-lived singletons, and caches that never evict. For the native heap, use Android Studio's Memory Profiler and Instruments — images and native views are often the largest consumers, so check image sizes and caching in the image library. Fix with `useEffect` cleanup, bounded caches, image resizing to display size, and `FlatList` windowing settings. Track memory and out-of-memory crashes in production.

---

### Q5. How do you keep scrolling smooth in a feed of images on low-end devices?

**Answer**

Start from the frame budget and measure on a low-end device with a trace. Make sure images are decoded off the main thread and at display size, not full resolution — a full-screen ARGB_8888 bitmap is around 10 MB. Use a mature image loader (Coil or Glide, Kingfisher or SDWebImage, `cached_network_image`, or a native-backed RN library) with memory and disk caches. Keep row layouts flat, avoid work in bind or build, use stable IDs and diffing off the main thread, and prefetch the next rows. Watch for garbage collection pauses from allocations in scroll callbacks. Verify with the trace and track slow and frozen frames in production.

---

## Staff Engineer

### Q1. How would you set and enforce performance budgets across 15 feature teams in one app?

**Answer**

Define a small set of user-centred metrics with budgets — cold start P90, slow and frozen frame rates per key screen, memory at peak, app download size, ANR and crash rates — based on production data and competitive benchmarks. Give each team ownership of its screens' numbers, with dashboards segmented by device class. Enforce in CI with benchmarks and size checks that fail or warn on regressions, and in release with staged rollouts gated on vitals. Make it cheap to comply: shared image loading, lazy SDK initialization helpers and lint rules. Review budgets quarterly and treat breaches like reliability incidents, with an owner and a fix date.

---

### Q2. Your company is deciding whether to move its apps to a cross-platform framework. How do you evaluate it?

**Answer**

Start from the business goal — faster delivery, fewer engineers per feature, consistency — and the constraints: performance-critical screens, deep platform integrations, existing native code and team skills. Build a time-boxed proof of concept of one demanding real screen in the candidate framework, and measure startup, frame rates, memory, app size and developer productivity against the native version. Assess the ecosystem, hiring market, upgrade cadence and the cost of native modules. Recommend an incremental path — for example, new features in the framework, embedded in the existing native apps — with explicit exit criteria, rather than a full rewrite. Document the decision and the metrics you'll use to review it.

---

### Q3. How would you run an on-device AI feature safely across a device fleet that ranges from 2 GB to 12 GB of RAM?

**Answer**

Segment the fleet by capability — RAM, OS version, accelerator — and define a tier policy: a quantized on-device model for capable devices, a smaller model or cloud fallback for others. Download models on demand with checksum verification, rather than bundling them. Set budgets for peak memory, time to first token, tokens per second and battery impact, and enforce them with on-device benchmarks per tier. Monitor in production: out-of-memory kills, thermal throttling, crash rates and quality metrics by tier. Roll out behind remote flags by tier, starting with the most capable devices, with an automatic kill switch if vitals regress.

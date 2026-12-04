# iOS — Interview Questions

## Beginner

1. What are the iOS app states?
2. What is ARC?
3. What is a retain cycle, and how do you break one?
4. Why must UI work happen on the main thread?
5. Where should an iOS app store a password or token?

## Intermediate

1. What happens when an iOS app is suspended, and how is that different from being terminated?
2. Explain `weak` versus `unowned`.
3. What is jetsam, and what is an app's memory footprint?
4. How does a background `URLSession` keep working after the app is terminated?
5. What does `@MainActor` do?

## Senior

1. How would you find and fix memory leaks in a large iOS app?
2. How do you diagnose main-thread hangs in production?
3. How would you reduce cold launch time on iOS?
4. Design background sync for an iOS app, given that `BGTaskScheduler` gives no timing guarantees.
5. How do you protect sensitive financial data on iOS?

## Staff Engineer

1. Design EduVerse's offline lessons on iOS end to end: download, storage, playback and cleanup.
2. Your app's background memory terminations doubled after a release. How do you investigate and prevent it from happening again?
3. Plan a migration of a large UIKit app with GCD-based concurrency to SwiftUI and Swift 6 strict concurrency.

---

# Model Interview Answers

## Beginner

### Q1. What are the iOS app states?

**Answer**

An iOS app is **not running**, **inactive** (on screen but not receiving events, for example while Control Center is open), **active** (in front and receiving events), **background** (off screen but briefly allowed to run code) or **suspended** (in memory but frozen, running no code). Apps usually move from background to suspended within seconds. A suspended app can be terminated by the system at any time without any callback, so apps save their state when they enter the background.

---

### Q2. What is ARC?

**Answer**

ARC (Automatic Reference Counting) is how Swift and Objective-C manage memory for class instances. Every object keeps a count of strong references to it; the compiler inserts code that increases the count when a reference is stored and decreases it when one goes away. When the count reaches zero, the object's `deinit` runs and its memory is freed immediately. Unlike a garbage collector, ARC has no pauses, but it can't free objects that reference each other in a cycle.

---

### Q3. What is a retain cycle, and how do you break one?

**Answer**

A retain cycle happens when two or more objects hold strong references to each other, so none of their counts can reach zero and they're never freed. The most common example is an object storing a closure that captures `self` strongly, such as a timer or a progress callback. You break it by making one reference weak, for example by writing `[weak self]` in the closure's capture list or declaring a delegate property as `weak var`. Xcode's Memory Graph Debugger shows such cycles.

---

### Q4. Why must UI work happen on the main thread?

**Answer**

UIKit and SwiftUI aren't thread-safe; they assume all view changes happen on one thread, the main thread, which also handles touches and drawing in its run loop. Updating views from a background thread can corrupt state or crash. But because the main thread does all UI work, anything slow on it — a network call, a large file read or heavy parsing — freezes the app. So slow work runs elsewhere and only the final UI update runs on the main thread.

---

### Q5. Where should an iOS app store a password or token?

**Answer**

In the **Keychain**, the system's encrypted store for secrets. `UserDefaults` and plain files aren't encrypted with a separate key and may be included in backups, so they aren't suitable. Keychain items have an accessibility setting, such as "only when the device is unlocked, on this device only", that controls when the secret can be read and whether it can leave the device in a backup.

---

## Intermediate

### Q1. What happens when an iOS app is suspended, and how is that different from being terminated?

**Answer**

When suspended, the app's process stays in memory but its threads are frozen: no code runs, timers don't fire, and network connections may be closed by the system. When the user returns, the app resumes instantly where it was, with all memory intact. When terminated — usually by jetsam to free memory — the process is gone, no callback runs, and returning means a cold launch. That's why apps must save on entering the background and restore from disk or state restoration, because they can't tell in advance which of the two will happen.

---

### Q2. Explain `weak` versus `unowned`.

**Answer**

Neither increases the reference count, so both break retain cycles. A `weak` reference must be optional and is automatically set to `nil` when the object is freed, so it's always safe to check. An `unowned` reference is non-optional and assumes the object outlives it; accessing it after the object is freed is a crash. Use `weak` for delegates and most closure captures, and `unowned` only when the lifetime relationship is guaranteed, such as a child object that can never outlive its parent.

---

### Q3. What is jetsam, and what is an app's memory footprint?

**Answer**

Jetsam is the iOS kernel mechanism that terminates processes when free memory runs low, because iOS has no swap file for app memory. Processes are ranked by priority band — suspended and background apps are terminated before the foreground app — and each has a memory limit. The **footprint** is roughly the app's dirty memory plus compressed memory: heap objects, decoded images and modified buffers. Clean pages, like code and memory-mapped read-only files, don't count because they can be reloaded from disk. A smaller footprint makes background termination less likely; exceeding the foreground limit gets the app terminated in front of the user.

---

### Q4. How does a background `URLSession` keep working after the app is terminated?

**Answer**

A session created with `URLSessionConfiguration.background(withIdentifier:)` hands its transfers to `nsurlsessiond`, a system daemon. The transfers live in that daemon, not in the app process, so they continue while the app is suspended or terminated. When they finish, iOS relaunches the app in the background and calls `application(_:handleEventsForBackgroundURLSession:completionHandler:)`. The app recreates the session with the same identifier, receives delegate callbacks (moving downloaded files out of their temporary location), and calls the completion handler. Because closures can't survive termination, background sessions use delegates only, and per-task context is stored in fields like `taskDescription`.

---

### Q5. What does `@MainActor` do?

**Answer**

`@MainActor` is a global actor in Swift Concurrency that represents the main thread. Marking a type, method or property with it means that code always runs on the main thread, and the compiler enforces it: calling it from another context requires `await`, which hops to the main thread. It replaces manual `DispatchQueue.main.async` calls with compile-time checking. View models that publish UI state are typically `@MainActor`, while heavy work is done in non-isolated `async` functions or other actors and the results are assigned back on the main actor.

---

## Senior

### Q1. How would you find and fix memory leaks in a large iOS app?

**Answer**

I'd combine tools and process. Locally, Xcode's **Memory Graph Debugger** shows live objects and highlights cycles; Instruments' **Leaks** and **Allocations** templates show growth across repeated actions (open and close a screen 20 times; the count of its view models should return to baseline). In tests, I'd add `deinit` assertions or a helper that checks an object becomes `nil` after its screen is dismissed in UI tests. Typical fixes are `[weak self]` in stored closures, `weak` delegates, cancelling long-running `Task`s and Combine subscriptions on dismissal, and invalidating timers. In production, MetricKit memory metrics and foreground memory terminations per release show whether leaks reach users.

---

### Q2. How do you diagnose main-thread hangs in production?

**Answer**

Xcode Organizer's Hangs report and MetricKit's `MXHangDiagnostic` give aggregated main-thread backtraces for hangs of 250 ms or more, grouped by signature and release. I'd sort by user impact, then reproduce locally with Instruments' Time Profiler and the Hangs instrument, or with the on-device hang detection in Developer settings. Typical causes are synchronous file or database I/O, `DispatchQueue.main.sync` from a thread already waiting on main, large layout passes, image decoding, and lock contention. Fixes move work to background tasks or actors, decode images off the main thread, and paginate large layouts. I'd add a hang-rate SLO per release, checked during phased release.

---

### Q3. How would you reduce cold launch time on iOS?

**Answer**

First measure: `XCTApplicationLaunchMetric` in performance tests, the App Launch template in Instruments, and MetricKit launch histograms from users. Then reduce pre-`main` work by linking fewer dynamic frameworks (merging them or using static linking) and removing static initializers. After `main`, keep `didFinishLaunching` minimal: defer SDK initialization until it's needed, move work off the main thread, avoid synchronous disk and Keychain reads on the launch path, and show a lightweight first screen with cached data rather than waiting for the network. I'd set a budget (for example, p90 time to first frame per device class) and fail CI on regressions measured on reference devices.

---

### Q4. Design background sync for an iOS app, given that `BGTaskScheduler` gives no timing guarantees.

**Answer**

I'd treat background execution as opportunistic and make sync correct without it. The source of truth is a local database with an outbox ([Offline Sync](../../08-system-design/offline-sync/README.md)). Sync runs on app foreground and after each local write while online; a short `beginBackgroundTask` covers the push when the user leaves mid-sync. Large uploads use background URLSession upload tasks from files, which survive termination. `BGAppRefreshTask` pulls fresh data occasionally, and silent push notifications nudge sync when the server has important changes, accepting that they're throttled. Every step is idempotent and resumable from a saved cursor, so an expired task simply continues next time. I'd measure outbox age at app open and data staleness rather than how often background tasks run.

---

### Q5. How do you protect sensitive financial data on iOS?

**Answer**

Secrets go in the Keychain with a strict accessibility class such as `kSecAttrAccessibleWhenUnlockedThisDeviceOnly`, and high-value actions can require biometrics via access control flags (`.biometryCurrentSet`) with LocalAuthentication. Files with personal data use Data Protection classes (complete protection where possible), and nothing sensitive goes in `UserDefaults`, logs or analytics. Sensitive screens are masked when the scene becomes inactive so app-switcher snapshots are clean, and text fields for card data disable autocorrect and are marked secure where appropriate. Network traffic uses App Transport Security, optionally with certificate pinning that has a rotation plan. External hand-offs (bank apps, Apple Pay) never trust client-side results; the server confirms the payment status.

---

## Staff Engineer

### Q1. Design EduVerse's offline lessons on iOS end to end: download, storage, playback and cleanup.

**Answer**

**Download:** student-initiated downloads use a non-discretionary background URLSession (or `AVAssetDownloadURLSession` for HLS) so they survive suspension and termination. Scheduled pre-fetches use discretionary sessions limited to Wi-Fi. A local database records each lesson's state (queued, downloading, ready, failed) keyed by `taskDescription`, so the UI is correct after relaunch.

**Storage:** files go in Application Support (not Caches, which the system may purge), marked excluded from iCloud backup, with a Data Protection class that still allows background completion. A quota and an LRU policy, with user-visible controls, keep storage in check; `volumeAvailableCapacityForImportantUsage` is checked before large downloads.

**Playback:** the player streams from the local file, with the `audio` background mode for audio lessons. The current position is saved to the database regularly and synced as "max position wins".

**Cleanup:** a `BGProcessingTask` removes expired content while charging, and the foreground path does the same if it never runs.

**Observability:** download success rate, time to ready, bytes over cellular, storage used, and background terminations from MetricKit. Rollout behind a remote flag, with a server-side kill switch for pre-fetch.

---

### Q2. Your app's background memory terminations doubled after a release. How do you investigate and prevent it from happening again?

**Answer**

**Confirm and scope:** compare MetricKit `MXAppExitMetric` background memory-pressure exits per session across versions, segmented by device model and OS, to rule out an OS release. Then diff the release for memory-relevant changes: new SDKs, image pipelines, caches, models. Locally, measure the footprint with Instruments' VM Tracker and Allocations at the point the app enters the background, before and after the change. Common culprits are caches that are never trimmed, full-resolution images, and model weights kept loaded.

**Fix:** trim on entering the background and on memory warnings, downsample images, and lazy-load models.

**Prevent:** add an automated test that measures the footprint after a standard journey and fails if it grows beyond a threshold, include background exits in the phased-release gate, and require memory-budget reviews for new SDKs. I'd frame the impact for leadership in user terms: every background termination is a cold launch and possibly lost context.

---

### Q3. Plan a migration of a large UIKit app with GCD-based concurrency to SwiftUI and Swift 6 strict concurrency.

**Answer**

Migrate **incrementally**, never as a rewrite.

**Concurrency first:** it reduces risk for everything else. Enable complete concurrency checking as warnings, module by module, starting with leaf modules (models, networking). Annotate view models and UI services with `@MainActor`, convert callback APIs to `async` with continuations, make shared models `Sendable` value types, and wrap shared mutable state in actors. Flip each module to Swift 6 mode once it's warning-free.

**UI second:** new screens are built in SwiftUI and hosted in `UIHostingController`. Existing UIKit screens are replaced when they need significant work anyway, using `UIViewRepresentable` for components without SwiftUI equivalents. Navigation stays in a UIKit coordinator until enough screens are migrated, then moves to `NavigationStack` with a route enum ([Navigation](../navigation/README.md)).

**Guardrails:** snapshot tests per screen, performance baselines (launch, scroll hitches), and crash and hang dashboards per release. Each step ships behind feature flags with phased release, and progress is tracked as the percentage of modules in Swift 6 mode and screens in SwiftUI.

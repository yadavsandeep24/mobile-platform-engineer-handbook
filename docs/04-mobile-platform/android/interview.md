# Android — Interview Questions

## Beginner

1. What are the four Android app components?
2. What happens to an Activity when the user rotates the phone?
3. What is the main thread, and why must you not block it?
4. What is an ANR?
5. What is an Intent?

## Intermediate

1. What survives a configuration change, and what survives process death?
2. How does the main-thread Looper work?
3. What is Zygote, and why does Android fork app processes from it?
4. What is Binder, and why does saved state have a size limit?
5. How do you choose between a coroutine, WorkManager and a foreground service?

## Senior

1. How would you test that an app survives process death?
2. How does the low-memory killer decide which process to kill, and how can an app reduce its risk?
3. How would you diagnose and reduce an elevated ANR rate in production?
4. A payment flow sends the user to another app. How do you make it correct if your process is killed meanwhile?
5. How do you find and fix memory leaks in an Android app?

## Staff Engineer

1. Design the Android architecture for EduVerse's quiz and lesson features so no student work is ever lost.
2. Background work on some manufacturers' phones is unreliable. How would you design EduVerse's sync and reminders to be robust across the Android ecosystem?
3. Define the Android quality bar and the signals you'd use to enforce it across 20 feature teams.

---

# Model Interview Answers

## Beginner

### Q1. What are the four Android app components?

**Answer**

They are **Activity** (a screen the user interacts with), **Service** (work without a screen, such as playing music), **BroadcastReceiver** (code that reacts to system or app events, such as the device finishing booting) and **ContentProvider** (a way to share structured data with other apps). Each is declared in the manifest, and the system can start any of them on demand, even in a fresh process. This is why an Android app has no single `main()` entry point.

---

### Q2. What happens to an Activity when the user rotates the phone?

**Answer**

Rotation is a configuration change, so by default Android destroys the Activity (`onPause`, `onStop`, `onDestroy`) and creates a new instance with the new configuration. Any data stored in the old Activity's fields is lost. A `ViewModel` is kept across the change, so screens usually keep their state there, and small UI values can also be saved in the saved-state Bundle.

---

### Q3. What is the main thread, and why must you not block it?

**Answer**

The main thread is the single thread that handles input, lifecycle callbacks and drawing for your app's UI. It processes one message at a time from a queue. If you run slow work on it, such as a network call, a database query or a large JSON parse, every frame and tap behind that work waits, so the app stutters or freezes. Slow work belongs on background threads, for example with coroutines on `Dispatchers.IO` or `Dispatchers.Default`.

---

### Q4. What is an ANR?

**Answer**

ANR stands for "Application Not Responding". Android shows the ANR dialog when the main thread is blocked for too long — for example, when an input event can't be dispatched for about 5 seconds. The user can wait or close the app. ANRs are usually caused by disk, network or lock waits on the main thread, and Google Play tracks the ANR rate as a core quality metric.

---

### Q5. What is an Intent?

**Answer**

An Intent is a message that asks the system to do something: start an Activity, start a Service or deliver a broadcast. An **explicit** Intent names an exact component, such as your own settings screen. An **implicit** Intent names an action and data, such as "view this URL", and the system finds an app that can handle it. This is how apps cooperate, for example when PayFlow opens whichever UPI app the user has installed.

---

## Intermediate

### Q1. What survives a configuration change, and what survives process death?

**Answer**

| Store | Configuration change | Process death | Swipe-away / reboot |
| ----- | :------------------: | :-----------: | :-----------------: |
| Activity fields | No | No | No |
| ViewModel | Yes | No | No |
| `SavedStateHandle` / `onSaveInstanceState` | Yes | Yes | No |
| Room, DataStore, files | Yes | Yes | Yes |

The ViewModel survives rotation because its `ViewModelStore` is retained and handed to the new Activity. Saved state survives process death because the Bundle is sent to `system_server` over Binder before the app goes to the background, and handed back to the new process. Saved state must stay small — tens of KB — so user data belongs in a database.

---

### Q2. How does the main-thread Looper work?

**Answer**

The main thread runs `Looper.loop()`, which repeatedly takes the next due `Message` from a `MessageQueue` and runs it. The queue is ordered by due time, so it behaves like a priority queue; `Handler.post` and `postDelayed` insert messages, input events and Choreographer frame callbacks arrive the same way, and `Dispatchers.Main` posts coroutine continuations. Messages run one at a time to completion, so a message costing 120 ms makes every later message about 120 ms late — at 60 Hz, that's six or seven missed frames. When the queue is empty, the thread sleeps in the kernel until a message arrives or a delayed one becomes due.

---

### Q3. What is Zygote, and why does Android fork app processes from it?

**Answer**

Zygote is a process started at boot that loads the ART runtime and thousands of framework classes and resources, then waits. To start an app, the system asks Zygote to `fork()`, and the child becomes the app process. This saves startup time, because the runtime is already initialized, and memory, because `fork()` is copy-on-write: preloaded pages stay shared between all apps until one writes to them. As a result, cold-start time is dominated by the app's own initialization.

---

### Q4. What is Binder, and why does saved state have a size limit?

**Answer**

Binder is Android's kernel-level IPC mechanism. A proxy in the caller writes arguments into a Parcel, the Binder driver copies it into the target process, and a stub on one of the target's Binder threads executes the call. Almost every framework API — starting Activities, saving instance state, sending Intents — goes through Binder to `system_server`. Each process has a transaction buffer of about 1 MB shared by all in-flight transactions, so a large saved-state Bundle or Intent extras fail with `TransactionTooLargeException`. That's why you pass IDs, not data, across processes.

---

### Q5. How do you choose between a coroutine, WorkManager and a foreground service?

**Answer**

Use a **coroutine** in `viewModelScope` or `lifecycleScope` for work that's only useful while a screen is open; it's cancelled automatically when the screen goes away. Use **WorkManager** for work that must eventually happen even if the app is closed or the phone reboots, such as syncing answers; it respects Doze and constraints like "unmetered network". Use a **foreground service** (or a WorkManager long-running worker with `setForeground`) for user-visible work that must continue now, such as a download or playback, which requires a notification and, on Android 14+, a declared service type.

---

## Senior

### Q1. How would you test that an app survives process death?

**Answer**

Manually, enable **Don't keep activities** in Developer Options, or put the app in the background and run `adb shell am kill <package>`, then return from Recents; `am kill` only kills background processes, which matches real low-memory kills. In automated tests, use `ActivityScenario.recreate()` for configuration changes, and test ViewModels by constructing them with a pre-filled `SavedStateHandle` to simulate restoration. For full process-death tests, instrumentation can background the app and kill it via `UiAutomation` shell commands. I'd also make it a review-checklist item for every new screen and track `ApplicationExitInfo` reasons in production to know how often it really happens.

---

### Q2. How does the low-memory killer decide which process to kill, and how can an app reduce its risk?

**Answer**

`lmkd` monitors memory pressure (using kernel pressure-stall information on modern devices) and kills processes in order of their `oom_adj` score, which ActivityManager sets from process importance: foreground, visible, perceptible or service, then cached processes, oldest first. An app can't avoid being killed in the background, but it can reduce how often and how much it hurts. It should release large re-creatable memory in `onTrimMemory(TRIM_MEMORY_UI_HIDDEN)`, avoid leaks that inflate its footprint, and use a foreground service only for genuinely user-visible work. Most importantly, it should make death harmless with saved state and disk. Android Studio's Memory Profiler and `dumpsys meminfo` show where the footprint comes from.

---

### Q3. How would you diagnose and reduce an elevated ANR rate in production?

**Answer**

First segment the ANR rate in Play Console's Android vitals by app version, device, Android version and ANR type (input dispatch, broadcast, service). Then read the main-thread stack traces in the ANR clusters; common culprits are `SharedPreferences.commit` or `apply` waits during `onStop`, Room or file I/O on the main thread, lock contention with background threads, Binder calls to slow system services, and heavy work in `BroadcastReceiver.onReceive`. Locally, enable StrictMode and record Perfetto or system traces to find long main-thread slices. Fixes move work off the main thread, replace `SharedPreferences` with DataStore, and shorten receivers by handing work to WorkManager. I'd add a regression gate: the ANR rate per release in staged rollout must stay under the target before rollout continues.

---

### Q4. A payment flow sends the user to another app. How do you make it correct if your process is killed meanwhile?

**Answer**

Before leaving, create the payment on the server and save its ID in `SavedStateHandle` (and ideally in a durable local record), so the ID survives process death. Register the Activity Result launcher unconditionally during Activity creation, so a result can be delivered to the recreated Activity. When the user returns — with a result, without one, or by tapping the app icon — treat the returned data only as a hint and ask your server for the authoritative status, polling with backoff while it's pending. Webhooks or server-side status checks against the payment network decide the outcome, and the UI shows "processing" rather than "failed" for unknown states. This prevents both false failures and double payments from retries.

---

### Q5. How do you find and fix memory leaks in an Android app?

**Answer**

The classic leak is a long-lived object — a singleton, static field, registered listener or never-ending coroutine — holding a reference to an Activity, Fragment or View after it's destroyed, keeping the whole view tree in memory. **LeakCanary** in debug builds detects destroyed objects that aren't garbage-collected and prints the reference chain to the GC root. The Android Studio Memory Profiler shows heap dumps and allocation tracking for deeper analysis. Fixes include scoping work to `viewModelScope` or `lifecycleScope`, unregistering listeners in the matching lifecycle callback, holding the application `Context` instead of an Activity, and clearing view references in `onDestroyView` for Fragments. I'd run LeakCanary in UI tests in CI so new leaks fail the build.

---

## Staff Engineer

### Q1. Design the Android architecture for EduVerse's quiz and lesson features so no student work is ever lost.

**Answer**

**Principle:** disk is the source of truth for anything the student creates; memory and saved state are caches. A single-Activity Compose app uses a ViewModel per screen, observing Room through `Flow`, and keeps only small UI keys (quiz ID, question index, scroll position) in `SavedStateHandle`.

**Writes:** every answer is a Room transaction that writes the answer row and an outbox row together, as in [Offline Sync](../../08-system-design/offline-sync/README.md). A unique WorkManager job with a network constraint pushes the outbox idempotently, so answers sync after reboots and kills. Timers are derived from a stored start time, never from an in-memory countdown.

**Downloads:** lesson downloads run as long-running WorkManager workers with a foreground notification, using HTTP range requests to resume after a kill.

**Budgets:** the ANR rate stays under Play's bad-behaviour threshold with margin, and memory is released on `TRIM_MEMORY_UI_HIDDEN`.

**Verification:** process-death tests on every screen, a chaos suite that kills the app at random points of a quiz, and production telemetry on outbox age, `ApplicationExitInfo` reasons and "answers lost" support tickets. Rollout happens behind a flag with staged percentages.

---

### Q2. Background work on some manufacturers' phones is unreliable. How would you design EduVerse's sync and reminders to be robust across the Android ecosystem?

**Answer**

I'd assume background execution is **best-effort** and design so that no feature depends on it alone. Sync runs at every reliable opportunity: on app foreground, after each local write while online, from WorkManager with constraints, and when a push message arrives — the server can send a high-priority FCM message for urgent changes. Reminders that must fire at a time are sent as server push notifications, with a local `AlarmManager` alarm as a supplement where the user granted exact-alarm permission. Telemetry measures the gap between scheduled and actual run time by manufacturer and OS version, and outbox age at app open. For devices with aggressive battery managers, an in-app help page guides users to exempt the app, shown only when telemetry shows missed work. The SLO is defined on what users experience: "95% of answers reach the server within 10 minutes of connectivity", not "the worker ran".

---

### Q3. Define the Android quality bar and the signals you'd use to enforce it across 20 feature teams.

**Answer**

I'd publish a short, measurable bar and automate it so teams don't need to remember it.

**Signals** (from Play Console Android vitals, crash reporting and our own telemetry):

* User-perceived crash rate and ANR rate, each with an internal target well below Play's bad-behaviour thresholds.
* Cold-start p90 per device tier.
* Slow and frozen frame rates on key screens.
* `ApplicationExitInfo` low-memory exits.

**Per-screen requirements:** survives process death, nothing blocking on the main thread (StrictMode clean in debug), no leaks (LeakCanary in UI tests), background work only through approved WorkManager wrappers.

**Enforcement:** CI runs Macrobenchmark startup and scroll tests on reference devices and fails on regression beyond a threshold. Lint rules ban direct `Thread` and `Service` use in feature modules. Each feature module has an owner and a dashboard. Releases go through staged rollout (for example 1% → 10% → 50% → 100%), gated on crash and ANR rates, with a kill switch for every new feature.

Quarterly reviews pick the worst-offending screens and fund fixes. That keeps the bar a shared budget rather than a list of rules.

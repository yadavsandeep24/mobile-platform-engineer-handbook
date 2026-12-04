# iOS

> **Volume 4 – Mobile Platform**
>
> *"On iOS, the background is a place where your code stops running."*

---

## 1. Introduction

Priya uses EduVerse on her iPhone. Before a train journey, she taps **Download** on a 400 MB biology lesson. Then she:

* Opens the Camera to photograph a timetable.
* Plays a game for half an hour.
* Locks the phone.

On the train, with no signal, she opens EduVerse and expects the lesson to be there.

Here is what iOS did meanwhile:

* A few seconds after she left, iOS **suspended** EduVerse. Its threads stopped. No Swift code ran at all.
* While she played the game, iOS needed memory. **Jetsam**, the kernel's memory reaper, **terminated** the suspended EduVerse process.
* Yet the download finished, because EduVerse had handed it to a system process that keeps working when apps are frozen or gone.

On the same phone, PayFlow shows her account balance. When she opens the app switcher, iOS takes a **snapshot** of every app's screen — and PayFlow must make sure that snapshot never shows her balance.

That's iOS engineering in a sentence: **your app runs only when the system lets it, and everything important must be designed around that**. iOS is stricter than Android about the background. Apps don't get arbitrary background services; they get specific, system-managed mechanisms for specific jobs.

This chapter explains how iOS runs your app — launch, app states, the main run loop, ARC memory management, jetsam, background execution and the sandbox — and how production apps work with them.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    D["Priya taps Download<br/>on a 400 MB lesson"] --> C["switches to Camera"]
    C --> S["EduVerse suspended<br/>no code runs"]
    S --> J["jetsam terminates it<br/>to free memory"]
    J --> Q["is the lesson there<br/>when she returns?"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe the iOS platform stack and what happens when an app launches.
* Explain the five app states and what code may run in each.
* Explain the main run loop, `@MainActor` and why main-thread hangs matter.
* Explain ARC, strong and weak references, and how retain cycles leak memory.
* Explain jetsam, memory footprint and memory warnings.
* Choose between background URLSession, `beginBackgroundTask`, `BGTaskScheduler` and background modes.
* Protect sensitive data with the Keychain and app-switcher snapshot hygiene.

---

## 2. Why Was iOS Designed This Way?

### The First iPhone Ran One App at a Time

The original iPhone (2007) ran only Apple's apps. When third-party apps arrived with the App Store in 2008, they ran only while on screen: pressing Home quit them.

This kept the phone fast and the battery healthy, but users lost their place constantly.

### iOS 4: Multitasking Without Background Freedom

In 2010, iOS 4 introduced multitasking — but not the desktop kind. Apple chose:

* **Suspension, not background running.** An app that leaves the screen is frozen in memory, ready to resume instantly, but uses no CPU.
* **A short grace period** to finish what the user just started, such as saving a document.
* **Specific background modes** for specific jobs: audio playback, navigation, VoIP calls.

Desktop-style background services were deliberately left out. Apple reasoned that an unlimited background is where battery life goes to die.

### Later Additions Kept the Same Philosophy

* **Background transfers** (iOS 7): the system downloads and uploads for you, even after your app is terminated.
* **`BGTaskScheduler`** (iOS 13): the system runs your maintenance work at times it chooses — when the phone is charging, on Wi-Fi, or when the user usually opens the app.
* **Scenes** (iOS 13): one app can have several windows, each with its own lifecycle, mostly visible on iPad.

### Memory: No Garbage Collector, No Swap

iOS has no swap file for app memory. Instead, it compresses inactive memory and, when that isn't enough, terminates apps.

For managing objects, Apple chose **reference counting** over garbage collection. Objective-C used manual `retain`/`release` until **Automatic Reference Counting (ARC)** arrived in 2011. Swift (2014) uses ARC too. ARC frees objects the instant they're no longer referenced, with no GC pauses — but it can't free objects that reference each other in a cycle.

> **Clarification:** Swift is the main language today, and SwiftUI (2019) is Apple's declarative UI framework. UIKit, the older imperative framework, is still underneath much of SwiftUI and in most large apps.

---

## 3. Problem Statement

> **How can an app finish downloads, protect data and preserve the user's place when iOS freezes it seconds after it leaves the screen and may terminate it without warning?**

### EduVerse

Lesson downloads must complete while the app is suspended or terminated. The lesson player must not leak memory each time it opens. The AI tutor's model must not get the app terminated.

### PayFlow

Refresh tokens must be stored securely. Balances must never appear in app-switcher snapshots. An Apple Pay or bank-app hand-off must resolve correctly even if PayFlow is terminated meanwhile.

### Engineering Challenge

| Application     | iOS constraint that hurts | Platform answer |
| --------------- | ------------------------- | --------------- |
| Messaging App | Suspended; can't poll for messages | Push notifications |
| Video Streaming | Downloads stop when suspended | Background URLSession, `AVAssetDownloadURLSession` |
| FinTech App | Snapshot of the screen in the app switcher | Privacy overlay when inactive |
| EdTech App | Terminated in the background | Background transfers, state restoration |
| AI Assistant | Large model memory | Release on memory warnings; watch footprint |

Engineers must decide:

* What must happen after the user leaves, and which system mechanism can do it?
* What state must survive termination, and where is it stored?
* How do objects get freed, and where could a reference cycle form?
* How much memory can the app use before jetsam steps in?

---

## 4. Internal Working

### The Platform Stack

<!-- diagram: diagrams/02-platform-stack.mmd -->
```mermaid
flowchart TB
    A["your app · Swift / Objective-C"] --> UI["SwiftUI · UIKit"]
    UI --> F["Foundation · Combine<br/>Swift Concurrency"]
    F --> CF["core frameworks<br/>Core Animation · Metal · Core ML"]
    CF --> K["Darwin · XNU kernel<br/>Mach · BSD · sandbox"]
```

| Layer | What it does | Examples |
| ----- | ------------ | -------- |
| App | Your Swift code, resources and extensions, signed and sandboxed | EduVerse, PayFlow |
| UI frameworks | Views, input, navigation, accessibility | SwiftUI, UIKit |
| Foundation and concurrency | Strings, dates, networking, run loops, `async`/`await` | `URLSession`, `RunLoop` |
| Core frameworks | Graphics, animation, media, ML, security | Core Animation, Metal, Core ML, Security |
| Darwin / XNU kernel | Processes, memory, Mach messaging, sandbox | Jetsam, `launchd` |

Unlike Android, iOS apps compile to **native machine code** ahead of time. There's no virtual machine and no garbage collector.

### App Launch

<!-- diagram: diagrams/03-launch.mmd -->
```mermaid
flowchart TB
    T["user taps icon"] --> L["kernel creates process<br/>dyld loads binary + frameworks"]
    L --> M["main · UIApplicationMain"]
    M --> AD["App delegate<br/>didFinishLaunching"]
    AD --> SC["scene connects<br/>first view built"]
    SC --> FR["first frame committed<br/>run loop waits for events"]
```

**Step 1 — Process creation:** The kernel creates a process. **`dyld`**, the dynamic linker, loads the app binary and the frameworks it links, fixes up pointers and runs static initializers.

**Step 2 — `main`:** In SwiftUI apps, `@main` generates a `main` that starts `UIApplicationMain`. It creates the `UIApplication` object and your app delegate.

**Step 3 — Delegate callbacks:** `application(_:didFinishLaunchingWithOptions:)` runs. This is where apps register background tasks and configure SDKs — and where slow code delays launch.

**Step 4 — Scene connection:** iOS connects a **scene** (a window's lifecycle) and your first view hierarchy is built.

**Step 5 — First frame:** Core Animation commits the first frame. The main thread enters its run loop and waits for events.

> **Real hardware caveat:** If launch takes too long — roughly 20 seconds — the system **watchdog** terminates the app. Users give up long before that; Apple recommends showing the first frame in under about 400 ms. Fewer dynamic frameworks and less work in `didFinishLaunching` both help. See [Performance](../performance/README.md).

### App States

<!-- diagram: diagrams/04-app-states.mmd -->
```mermaid
flowchart TB
    NR["not running"] -->|"launch"| IN["inactive"]
    IN --> AC["active · receiving events"]
    AC -->|"Control Center · call"| IN
    IN -->|"Home · app switch"| BG["background<br/>a few seconds of code"]
    BG --> SU["suspended<br/>in memory, frozen"]
    SU -->|"user returns"| IN
    SU -->|"memory needed"| NR
```

| State | Code runs? | Typical cause |
| ----- | :--------: | ------------- |
| Not running | No | Never launched, or terminated |
| Inactive | Yes | Launching, Control Center pulled down, incoming call, app switcher open |
| Active | Yes | In front, receiving events |
| Background | Yes, briefly | Just left the screen, or relaunched for a background event |
| Suspended | **No** | In memory but frozen; resumes instantly |

The key difference from Android: **in the suspended state, no code runs at all.** Timers don't fire, sockets are closed by the system after a while, and your `Task`s are frozen mid-await. There's no callback when a suspended app is terminated.

In SwiftUI you observe these states through `scenePhase` (`.active`, `.inactive`, `.background`). In UIKit you use scene-delegate methods such as `sceneDidEnterBackground(_:)`.

### The Main Run Loop and the Main Actor

The main thread runs a **run loop**: it sleeps until something arrives — a touch, a timer, a block dispatched to the main queue, a `@MainActor` job — handles it, lets Core Animation commit any UI changes, and sleeps again.

<!-- diagram: diagrams/05-run-loop.mmd -->
```mermaid
flowchart TB
    W["sleep in mach_msg<br/>until something arrives"] --> E["touch · timer · main-queue<br/>block · MainActor job"]
    E --> H["run handlers<br/>on the main thread"]
    H --> CA["Core Animation commit<br/>before sleeping again"]
    CA --> W
    H -->|"over 250 ms"| HG["hang · reported in<br/>Xcode Organizer"]
```

* All UIKit and SwiftUI view work must happen on the main thread.
* **`@MainActor`** is Swift Concurrency's way of saying "this runs on the main thread". The compiler checks it: calling a main-actor method from elsewhere requires `await`.
* While a handler runs, nothing else on the main thread can. At 60 Hz the frame budget is about 16.7 ms; ProMotion displays run up to 120 Hz, about 8.3 ms.
* Apple's tools report a **hang** when the main thread is unresponsive for 250 ms or more. Xcode Organizer collects hang reports from users' devices.

> **Note:** The run loop is the same pattern as Android's Looper — one thread, one queue of work, each item run to completion. [Android](../android/README.md) and [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) explain why UI toolkits are single-threaded.

### ARC: Automatic Reference Counting

Every instance of a Swift **class** carries a **reference count**. ARC inserts `retain` (count + 1) and `release` (count − 1) operations at compile time. When the count reaches zero, `deinit` runs and the memory is freed immediately.

| Reference kind | Increases count? | Becomes `nil` when the object dies? | Use for |
| -------------- | :--------------: | :---------------------------------: | ------- |
| `strong` (default) | Yes | — | Ownership |
| `weak` | No | Yes (must be optional) | Delegates, back-references, closure captures |
| `unowned` | No | No — crashes if used after death | Back-references that can't outlive the owner |

### Retain Cycles

If two objects hold strong references to each other, neither count can reach zero. Both leak — forever, for the life of the process.

<!-- diagram: diagrams/06-retain-cycle.mmd -->
```mermaid
flowchart TB
    N["navigation stack"] -->|"strong"| S["LessonScreen"]
    S -->|"strong · player"| P["LessonPlayer"]
    P -->|"strong · closure<br/>captures self"| S
    N -.->|"screen closed:<br/>reference removed"| X["counts stay at 1<br/>both leak"]
```

The most common cycle in real apps is a **closure that captures `self`** and is stored by an object that `self` owns: a player's progress callback, a timer, a Combine subscription. The fix is to capture `self` weakly:

<!-- diagram: diagrams/07-weak-capture.mmd -->
```mermaid
flowchart TB
    S["LessonScreen<br/>count 1 → 0"] -->|"strong"| P["LessonPlayer"]
    P -.->|"weak self<br/>no count"| S
    S --> F["screen freed<br/>then player freed"]
```

[References](../../01-computer-science-foundations/06-references/README.md) covers strong and weak references across languages.

### Jetsam and Memory Pressure

Because there's no swap, iOS protects free memory aggressively. The kernel's **memorystatus** subsystem, usually called **jetsam**, assigns every process a priority band and a memory limit.

<!-- diagram: diagrams/08-jetsam.mmd -->
```mermaid
flowchart TB
    P["free memory falls"] --> W["memory warning<br/>to running apps"]
    W --> J["jetsam terminates<br/>suspended apps"]
    J --> B["then background apps"]
    B --> F["foreground app over<br/>its limit · terminated"]
```

* When memory runs low, running apps receive a **memory warning** (`didReceiveMemoryWarning`, `UIApplication.didReceiveMemoryWarningNotification`). Free caches immediately.
* Jetsam then terminates the least important processes: suspended apps first, then background apps.
* Among apps in the same band, larger **memory footprints** are better candidates for termination. A small suspended app survives longer.
* An app in the foreground that exceeds its own per-device limit is terminated too — it looks like a crash with no crash log, unless you check MetricKit or Xcode Organizer's terminations report.

### Background Execution

| Mechanism | What it's for | How long |
| --------- | ------------- | -------- |
| Grace period on entering background | Save state, finish a quick write | A few seconds |
| `beginBackgroundTask` | Finish a task the user just started (an upload in progress) | System-decided; typically up to about 30 s — check `backgroundTimeRemaining` |
| Background `URLSession` | Uploads and downloads of any size | Until done; runs in the `nsurlsessiond` daemon even if the app is terminated |
| `BGAppRefreshTask` | Fetch fresh content occasionally | About 30 s, when the system chooses |
| `BGProcessingTask` | Maintenance: database cleanup, ML indexing | Minutes, usually while charging and idle |
| Background modes | Audio, location, VoIP, Bluetooth accessories | While the declared activity continues |
| Push notifications | Wake for new content; show alerts | Silent pushes get brief time and are throttled |

<!-- diagram: diagrams/09-background-options.mmd -->
```mermaid
flowchart TB
    W["work after the user<br/>leaves the app"] --> Q1{"a network<br/>transfer?"}
    Q1 -->|"yes"| U["background URLSession"]
    Q1 -->|"no"| Q2{"finishing something<br/>just started?"}
    Q2 -->|"yes"| BT["beginBackgroundTask<br/>seconds, not minutes"]
    Q2 -->|"no"| BGT["BGTaskScheduler<br/>refresh or processing"]
```

> **Simplified model:** iOS doesn't promise when `BGTaskScheduler` work runs, or that it runs at all. The system learns usage patterns and battery state. Treat it as an optimization; sync on every app foreground too.

### The Sandbox and the Keychain

Every app runs in a **sandbox**: its own container directory, with no access to other apps' files. Capabilities like iCloud, push and app groups need **entitlements** signed into the app.

Secrets — tokens, passwords, keys — belong in the **Keychain**, an encrypted database managed by the system, not in `UserDefaults` or files. Each Keychain item has an **accessibility class** that says when it can be read, such as `kSecAttrAccessibleWhenUnlockedThisDeviceOnly`.

---

## 5. Memory and State Representation

### What "Memory Footprint" Means

| Kind of page | Example | Counts toward footprint? |
| ------------ | ------- | :----------------------: |
| Clean | Code, read-only data, memory-mapped files that can be re-read from disk | No — the system can drop and reload them |
| Dirty | Heap objects, decoded images, model weights you modified | Yes |
| Compressed | Dirty pages the system compressed while idle | Yes (at their original size) |

Your **footprint** is roughly dirty plus compressed memory. That's the number jetsam limits, Xcode's memory gauge shows, and `os_proc_available_memory()` measures what's left of. Limits differ per device and aren't published as fixed numbers.

> **Note:** Memory-mapped, read-only model files are "clean", so they're cheaper than reading the same bytes into a `Data` buffer. [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) explains pages.

### Value Types and Reference Types

| | `struct`, `enum` (value types) | `class`, `actor` (reference types) |
| --- | --- | --- |
| Copying | Copies the value (`Array`, `String` use copy-on-write) | Copies the reference |
| ARC | No reference count for the value itself | Reference counted |
| Cycles | Impossible between values | Possible |
| Typical use | Models, view state, SwiftUI views | Shared mutable state, view models, services |

SwiftUI views are structs, so they're cheap to create and can't form cycles. Cycles appear in the classes behind them: view models, players, services.

### ARC in Action

```swift
final class LessonPlayer {
    let title: String
    var onProgress: ((Double) -> Void)?
    init(title: String) { self.title = title; print("init \(title)") }
    deinit { print("deinit \(title)") }
}

final class LessonScreen {
    let player: LessonPlayer
    var progressText = ""
    init(player: LessonPlayer) { self.player = player }
    deinit { print("deinit LessonScreen") }

    func bindLeaky() {
        player.onProgress = { p in self.progressText = "\(Int(p * 100))%" }   // strong capture of self
    }
    func bindSafe() {
        player.onProgress = { [weak self] p in self?.progressText = "\(Int(p * 100))%" }
    }
}

do {
    let screen = LessonScreen(player: LessonPlayer(title: "Cells"))
    screen.bindLeaky()
}
print("— leaky screen closed")

do {
    let screen = LessonScreen(player: LessonPlayer(title: "Atoms"))
    screen.bindSafe()
}
print("— safe screen closed")
```

Output:

```
init Cells
— leaky screen closed
init Atoms
deinit LessonScreen
deinit Atoms
— safe screen closed
```

* In the leaky version, the screen owns the player and the player's closure owns the screen. When the `do` block ends, both counts are still 1, so no `deinit` runs.
* With `[weak self]`, the closure doesn't count. The screen's count drops to zero, its `deinit` runs, and it releases the player, which is freed next.
* Open the leaky screen 50 times and you have 50 players — each holding video buffers. Xcode's **Memory Graph Debugger** and Instruments' **Leaks** template show these cycles.

### Where State Can Live

| Store | Survives suspension | Survives jetsam termination | Survives force quit / reboot | For |
| ----- | :-----------------: | :-------------------------: | :--------------------------: | --- |
| Properties, `@State` | Yes | No | No | Live UI state |
| `@SceneStorage`, state restoration | Yes | Yes | No | Selected tab, scroll position, current question |
| `UserDefaults` | Yes | Yes | Yes | Small preferences |
| Files, SwiftData, Core Data, SQLite | Yes | Yes | Yes | User data |
| Keychain | Yes | Yes | Yes (by accessibility class) | Secrets |

<!-- diagram: diagrams/11-what-survives.mmd -->
```mermaid
flowchart TB
    E1["background · suspended"] --> M["memory intact"]
    E2["jetsam termination"] --> SS["SceneStorage · restoration<br/>small UI state"]
    E3["force quit · reboot"] --> D["only files · SwiftData<br/>Keychain survive"]
    M ~~~ SS
    SS ~~~ D
```

---

## 6. Step-by-Step Execution

Priya taps **Download** on lesson `bio-07`, 400 MB. EduVerse uses a background `URLSession` (see the [iOS example](#14-ios-example)).

<!-- diagram: diagrams/10-download-timeline.mmd -->
```mermaid
flowchart TB
    A["download task resumed<br/>with taskDescription"] --> B["app suspended<br/>nsurlsessiond keeps going"]
    B --> C["jetsam terminates app"]
    C --> D["transfer completes"]
    D --> E["iOS relaunches app<br/>in background"]
    E --> F["session recreated · file moved<br/>completion handler called"]
```

**Step 1 — Start:** EduVerse creates a download task on a background session with identifier `com.eduverse.lesson-downloads`, sets `taskDescription = "bio-07"`, and calls `resume()`. The task is handed to **`nsurlsessiond`**, a system daemon outside EduVerse's process.

**Step 2 — Leaving:** Priya opens the Camera. EduVerse becomes inactive, then enters the background. It saves small UI state and, a few seconds later, is **suspended**. The download continues in `nsurlsessiond`.

**Step 3 — Termination:** Thirty minutes into her game, memory runs low. Jetsam terminates suspended apps, including EduVerse. No callback runs. The download is unaffected — it never lived in EduVerse's process.

**Step 4 — Completion:** The transfer finishes. Because the session set `sessionSendsLaunchEvents = true`, iOS **relaunches EduVerse in the background** — no UI appears.

**Step 5 — Reconnect:** iOS calls `application(_:handleEventsForBackgroundURLSession:completionHandler:)`. EduVerse stores the completion handler and recreates the session with the **same identifier**, which reconnects it to the daemon's tasks.

**Step 6 — Deliver:** The session delegate's `didFinishDownloadingTo` runs. The file is in a temporary location that will be deleted when the method returns, so EduVerse moves it to its Documents directory as `bio-07.mp4`. The lesson id came from `taskDescription`, because no in-memory state survived the termination.

**Step 7 — Finish:** `urlSessionDidFinishEvents(forBackgroundURLSession:)` runs. EduVerse calls the stored completion handler on the main thread. This tells iOS it can take a fresh snapshot and suspend the app again.

**Step 8 — On the train:** Priya opens EduVerse — a cold launch, since it was terminated. The lesson is on disk. Nothing was lost.

---

## 7. Time Budgets: Frames, Hangs and Background Time

### Frames and Hangs

| Budget | Value (approximate) | What happens if exceeded |
| ------ | ------------------: | ------------------------ |
| Frame at 60 Hz | 16.7 ms | Dropped frame (hitch) |
| Frame at 120 Hz (ProMotion) | 8.3 ms | Dropped frame |
| Hang threshold in Apple's tools | 250 ms | Reported as a hang |
| Launch watchdog | about 20 s | App terminated |

Main-thread work grows with what the handler does: decoding a large image, parsing JSON, a synchronous file read, or a big layout pass. Each costs time proportional to its input size, and all of it blocks the run loop.

### Background Time

When an app enters the background, it has a few seconds before suspension. `beginBackgroundTask(withName:expirationHandler:)` asks for more, and the system decides how much. If the app doesn't call `endBackgroundTask` before time runs out, the expiration handler runs; if the app still doesn't finish, iOS terminates it.

> **Clarification:** Background time is for **finishing**, not for doing. A 400 MB download takes minutes on a good connection; it can't fit in background task time. That's why background URLSession exists.

---

## 8. Memory Budgets

| Signal | What it tells you | Where to see it |
| ------ | ----------------- | --------------- |
| Footprint | Dirty + compressed memory now | Xcode memory gauge, Instruments (Allocations, VM Tracker) |
| `os_proc_available_memory()` | How much more the app may use before its limit | At runtime, iOS 13+ |
| Memory warnings | The system is under pressure now | `didReceiveMemoryWarning`, notification |
| Background memory terminations | How often jetsam killed you in the background | MetricKit `MXAppExitMetric`, Xcode Organizer |
| Foreground memory terminations | You hit your own limit in front of the user | MetricKit, Organizer |

Rules of thumb:

* **Decode images at display size**, not full resolution. A 4000 × 3000 photo decodes to about 48 MB at 4 bytes per pixel.
* **Release caches on memory warnings** and when entering the background. A smaller suspended app is terminated less often.
* **Load big models lazily and release them** when the feature closes.

---

## 9. Advantages and Risks

**Advantages of the iOS model:**

* Excellent battery life: suspended apps use no CPU.
* Predictable performance: no GC pauses; objects are freed immediately.
* Strong privacy and security: sandbox, entitlements, Keychain, snapshot control.
* System-managed background work (transfers, scheduling) that survives app termination.

**Risks:**

* **Retain cycles** — memory leaks that ARC can't fix, usually through closures.
* **Assuming code runs in the background** — timers, polling and long `Task`s stop at suspension.
* **Lost state** — anything only in memory disappears on termination, with no callback.
* **Main-thread hangs** — synchronous I/O, heavy layout, or `DispatchQueue.main.sync` deadlocks.
* **Silent jetsam terminations** — they look like crashes to users but leave no crash report.
* **Leaky snapshots** — sensitive screens captured by the app switcher.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Kotlin on the JVM uses garbage collection, which handles cycles. This toy model shows why reference counting — what ARC does on iOS, and what Kotlin/Native interop must respect — can't.

```kotlin
/** A toy model of ARC: every object counts its strong references and is freed at zero. */
class RcObject(val name: String) {
    var strongCount = 0
        private set
    private val strongRefs = mutableListOf<RcObject>()

    fun retain() { strongCount++ }

    /** Drops one strong reference; at zero the object is freed and releases what it holds. */
    fun release() {
        strongCount--
        if (strongCount == 0) {
            println("free $name")
            strongRefs.forEach { it.release() }
            strongRefs.clear()
        }
    }

    /** `this` holds a strong reference to [other] (a stored property or captured closure). */
    fun holdStrong(other: RcObject) { other.retain(); strongRefs += other }
}

fun main() {
    // Leaky: the screen holds the player, and the player's closure holds the screen.
    val screen = RcObject("LessonScreen").apply { retain() }     // the navigation stack's reference
    val player = RcObject("LessonPlayer")
    screen.holdStrong(player)
    player.holdStrong(screen)                                   // closure captured self strongly
    screen.release()                                            // user closes the screen
    println("after close: screen=${screen.strongCount} player=${player.strongCount}")

    // Safe: the closure captures the screen weakly, which does not change the count.
    val screen2 = RcObject("LessonScreen2").apply { retain() }
    val player2 = RcObject("LessonPlayer2")
    screen2.holdStrong(player2)
    screen2.release()
    println("after close: screen2=${screen2.strongCount} player2=${player2.strongCount}")
}
```

Output:

```
after close: screen=1 player=1
free LessonScreen2
free LessonPlayer2
after close: screen2=0 player2=0
```

What happens internally:

* Releasing the screen drops its count from 2 to 1 — the player still holds it — so nothing is freed. The pair is unreachable but alive.
* Without the back-reference, the count hits zero, the screen is freed, and freeing it releases the player in turn.
* A tracing GC (ART, the JVM, the Dart VM, Hermes) starts from roots and never reaches the pair, so it frees cycles. ARC trades that for deterministic, pause-free freeing. When Kotlin code is shared with iOS, as in [Kotlin Multiplatform](../kotlin-multiplatform/README.md), Kotlin/Native's GC and Swift's ARC meet at the boundary.

---

## 11. Dart Example

A Flutter app on iOS sees the iOS states through `AppLifecycleState`. This runnable mapping shows what Dart code observes — and when it observes nothing.

```dart
/// iOS app states and what a Flutter app observes for each.
enum IosAppState { notRunning, inactive, active, background, suspended }

/// The Flutter AppLifecycleState name you see for each iOS state ('none' = no callback runs).
String flutterStateFor(IosAppState s) => switch (s) {
      IosAppState.active => 'resumed',
      IosAppState.inactive => 'inactive',
      IosAppState.background => 'hidden, then paused',
      IosAppState.suspended => 'none: Dart code is frozen',
      IosAppState.notRunning => 'none: process is gone',
    };

void main() {
  const journey = [
    IosAppState.active,      // reading a lesson
    IosAppState.inactive,    // Control Center pulled down
    IosAppState.background,  // switched to Camera
    IosAppState.suspended,   // a few seconds later
    IosAppState.notRunning,  // jetsam needed the memory
  ];
  for (final s in journey) {
    print('${s.name.padRight(10)} -> ${flutterStateFor(s)}');
  }
}
```

Output:

```
active     -> resumed
inactive   -> inactive
background -> hidden, then paused
suspended  -> none: Dart code is frozen
notRunning -> none: process is gone
```

* The last moment Dart code can save anything is `paused`. After that, the Dart isolate is frozen along with the rest of the process.
* A `Timer.periodic` "sync every minute" stops working on iOS seconds after the user leaves. Background work must use iOS mechanisms through plugins.
* The exhaustive `switch` expression forces every state to be handled; adding a state is a compile error until it's mapped.

---

## 12. Android Example

Android's closest match to a background `URLSession` is the system **DownloadManager**, which runs transfers in its own process.

```kotlin
import android.app.DownloadManager
import android.content.Context
import android.net.Uri
import android.os.Environment

/**
 * Android's closest match to a background URLSession: the system DownloadManager
 * performs the transfer in its own process and survives the app being killed.
 */
fun enqueueLessonDownload(context: Context, lessonId: String, url: String): Long {
    val request = DownloadManager.Request(Uri.parse(url))
        .setTitle("Lesson $lessonId")
        .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
        .setAllowedOverMetered(false)                       // Wi-Fi only, to protect the student's data plan
        .setDestinationInExternalFilesDir(context, Environment.DIRECTORY_MOVIES, "$lessonId.mp4")
    val dm = context.getSystemService(DownloadManager::class.java)
    return dm.enqueue(request)                              // store this id to match ACTION_DOWNLOAD_COMPLETE
}
```

| Need | Android | iOS |
| ---- | ------- | --- |
| Big transfer that outlives the app | `DownloadManager`, WorkManager long-running worker | Background `URLSession` |
| Deferrable maintenance | Periodic WorkManager | `BGProcessingTask` |
| Occasional refresh | WorkManager | `BGAppRefreshTask` |
| Finish what the user started | Expedited work | `beginBackgroundTask` |
| Ongoing user-visible activity | Foreground service | Background mode (audio, location) |

* The returned id is the equivalent of `taskDescription`: persist it, because the app may be dead when the download completes.
* Android allows more background freedom than iOS, but the [Android chapter](../android/README.md) shows the same direction: system-managed work over app-managed services.

---

## 13. Flutter Example

On iOS, a memory warning reaches Flutter as `didHaveMemoryPressure`. The image cache is usually the biggest thing a Flutter app can drop.

```dart
import 'package:flutter/widgets.dart';

/// Frees decoded images when iOS (or Android) reports memory pressure.
class MemoryPressureGuard with WidgetsBindingObserver {
  MemoryPressureGuard() {
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didHaveMemoryPressure() {
    // iOS memory warning → engine → here. Thumbnails can be decoded again later.
    PaintingBinding.instance.imageCache.clear();
    PaintingBinding.instance.imageCache.clearLiveImages();
  }

  void dispose() => WidgetsBinding.instance.removeObserver(this);
}
```

* The Flutter engine listens for `UIApplicationDidReceiveMemoryWarningNotification` and forwards it to every `WidgetsBindingObserver`.
* `clear()` drops cached images; `clearLiveImages()` also stops tracking images still on screen, so they're freed as soon as their widgets go away.
* Decoded images live in native memory, not the Dart heap — they count toward the footprint jetsam watches, even though Dart DevTools' heap view doesn't show them. See [Flutter](../flutter/README.md).

---

## 14. iOS Example

A lesson downloader built on a background `URLSession`, wired to the app delegate so it works after termination.

```swift
import UIKit

/// Downloads lessons with a background URLSession: the system's nsurlsessiond process
/// does the transfer, so it continues while EduVerse is suspended or even terminated.
final class LessonDownloader: NSObject, URLSessionDownloadDelegate {
    static let shared = LessonDownloader()
    static let sessionId = "com.eduverse.lesson-downloads"

    /// Set by the app delegate when iOS relaunches the app to report finished transfers.
    var backgroundCompletion: (() -> Void)?

    private lazy var session: URLSession = {
        let config = URLSessionConfiguration.background(withIdentifier: Self.sessionId)
        config.isDiscretionary = false            // the student asked for it: start now
        config.sessionSendsLaunchEvents = true    // relaunch the app when transfers finish
        return URLSession(configuration: config, delegate: self, delegateQueue: nil)
    }()

    func download(lessonId: String, from url: URL) {
        let task = session.downloadTask(with: url)
        task.taskDescription = lessonId           // survives relaunch; plain closures would not
        task.resume()
    }

    func urlSession(_ session: URLSession, downloadTask: URLSessionDownloadTask, didFinishDownloadingTo location: URL) {
        // The temporary file is deleted when this method returns: move it now.
        guard let lessonId = downloadTask.taskDescription,
              let docs = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first else { return }
        let dest = docs.appendingPathComponent("\(lessonId).mp4")
        try? FileManager.default.removeItem(at: dest)
        try? FileManager.default.moveItem(at: location, to: dest)
    }

    func urlSessionDidFinishEvents(forBackgroundURLSession session: URLSession) {
        DispatchQueue.main.async {                // all events delivered: let iOS snapshot and suspend us
            self.backgroundCompletion?()
            self.backgroundCompletion = nil
        }
    }
}

final class AppDelegate: NSObject, UIApplicationDelegate {
    func application(_ application: UIApplication,
                     handleEventsForBackgroundURLSession identifier: String,
                     completionHandler: @escaping () -> Void) {
        guard identifier == LessonDownloader.sessionId else { return completionHandler() }
        LessonDownloader.shared.backgroundCompletion = completionHandler   // recreating the session reconnects it
        _ = LessonDownloader.shared
    }
}
```

What happens internally:

* `URLSessionConfiguration.background(withIdentifier:)` makes `nsurlsessiond` own the transfer. Your process can be suspended or terminated without affecting it.
* Background sessions don't support completion-handler APIs (`session.downloadTask(with:completionHandler:)`), because closures can't survive termination. Everything flows through the delegate, and per-task context goes in `taskDescription`.
* Creating a session with the same identifier after relaunch reattaches to the daemon's existing tasks, which then deliver their pending delegate events.
* In a SwiftUI app, attach the delegate with `@UIApplicationDelegateAdaptor(AppDelegate.self)`.

> **Note:** For HLS video, `AVAssetDownloadURLSession` is the specialized equivalent; see [Video Streaming](../../08-system-design/video-streaming/README.md).

---

## 15. React Native Example

React Native exposes iOS memory warnings and the inactive state through `AppState`.

```tsx
import { useEffect } from 'react';
import { AppState } from 'react-native';

/** Drops the in-memory thumbnail cache when the OS warns about memory (iOS memory warning). */
export function useMemoryWarning(clearCaches: () => void) {
  useEffect(() => {
    const sub = AppState.addEventListener('memoryWarning', clearCaches);
    return () => sub.remove();
  }, [clearCaches]);
}

/** Hides the balance while iOS shows the app switcher ('inactive') or the app is backgrounded. */
export function useShouldMaskBalance(onChange: (masked: boolean) => void) {
  useEffect(() => {
    const sub = AppState.addEventListener('change', (state) => onChange(state !== 'active'));
    return () => sub.remove();
  }, [onChange]);
}
```

* On iOS, `AppState` reports `'inactive'` when the app switcher opens — the moment before the snapshot — so masking on anything other than `'active'` covers it.
* Both effects remove their listeners in cleanup; a leaked `memoryWarning` listener would keep a closed screen's caches reachable.
* JavaScript objects live in the Hermes heap, which is garbage-collected (cycles are fine there). Native views and images live in native memory under ARC. Releasing JS references lets the native side release its objects too. See [React Native](../react-native/README.md).

---

## 16. FinTech Example

### Secrets in the Keychain, Balances Out of Snapshots

```swift
import Security
import SwiftUI

enum KeychainError: Error { case status(OSStatus) }

/// Stores PayFlow's refresh token in the Keychain, readable only while the device is unlocked,
/// and never copied to backups or other devices.
func saveRefreshToken(_ token: String, account: String = "payflow.refresh") throws {
    let base: [String: Any] = [
        kSecClass as String: kSecClassGenericPassword,
        kSecAttrAccount as String: account,
    ]
    SecItemDelete(base as CFDictionary)                     // replace any old value
    var item = base
    item[kSecValueData as String] = Data(token.utf8)
    item[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
    let status = SecItemAdd(item as CFDictionary, nil)
    guard status == errSecSuccess else { throw KeychainError.status(status) }
}

/// Hides the balance whenever the scene is not active, so the app-switcher snapshot shows no money.
struct BalanceView: View {
    @Environment(\.scenePhase) private var phase
    let balance: String

    var body: some View {
        ZStack {
            Text(balance).font(.largeTitle)
            if phase != .active {
                Rectangle().fill(.background)
                Image(systemName: "lock.fill").font(.largeTitle)
            }
        }
    }
}
```

<!-- diagram: diagrams/12-snapshot-privacy.mmd -->
```mermaid
flowchart TB
    A["balance on screen"] --> I["scene becomes inactive<br/>user opens app switcher"]
    I --> O["PayFlow draws lock overlay"]
    O --> S["iOS takes snapshot<br/>shows the overlay"]
    S --> R["active again · overlay removed"]
```

* `kSecAttrAccessibleWhenUnlockedThisDeviceOnly` encrypts the item with a key available only while the device is unlocked, and excludes it from backups and device migration. A stolen backup can't reveal the token.
* The scene becomes `.inactive` before iOS snapshots it for the app switcher, so the overlay is what's captured. The same snapshot is shown briefly when the app relaunches, so it also protects against shoulder-surfing.
* Hand-offs to bank apps or Apple Pay follow the same rule as Android: keep the payment id durably and ask the server for the final status on return. See [Payment System](../../08-system-design/payment-system/README.md).

---

## 17. EdTech Example

| EduVerse feature | iOS mechanism | Why |
| ---------------- | ------------- | --- |
| Download a lesson the student tapped | Background `URLSession` (not discretionary) | Outlives suspension and termination |
| Pre-fetch tomorrow's lessons overnight | Background `URLSession` with `isDiscretionary = true` | System picks Wi-Fi and charging |
| Upload the last answers when leaving the quiz | `beginBackgroundTask` around the upload | Short finishing work |
| Refresh the timetable | `BGAppRefreshTask` + sync on foreground | Occasional, system-scheduled |
| Rebuild the on-device search index | `BGProcessingTask` requiring power | Heavy, deferrable |
| Class starts in 10 minutes | Local or push notification | Code doesn't need to run |
| Audio lesson with screen locked | `audio` background mode | Continuous playback is a declared activity |

> **Note:** Every one of these also needs a "catch-up on foreground" path. iOS may never run a refresh task for an app the student rarely opens.

---

## 18. AI Example

### Loading Models Without Getting Terminated

```swift
import CoreML
import UIKit

/// Loads the tutor model lazily and drops it on memory warnings; it can be reloaded from disk.
@MainActor
final class TutorModelStore {
    private var model: MLModel?
    private let url: URL
    private var observer: NSObjectProtocol?

    init(compiledModelURL: URL) {
        url = compiledModelURL
        observer = NotificationCenter.default.addObserver(
            forName: UIApplication.didReceiveMemoryWarningNotification, object: nil, queue: .main
        ) { [weak self] _ in
            MainActor.assumeIsolated { self?.model = nil }   // release weights; jetsam is next if we don't
        }
    }

    func load() throws -> MLModel {
        if let model { return model }
        let config = MLModelConfiguration()
        config.computeUnits = .all                         // let Core ML pick Neural Engine, GPU or CPU
        let loaded = try MLModel(contentsOf: url, configuration: config)
        model = loaded
        return loaded
    }
}
```

* The observer captures `self` weakly. A strong capture would be a retain cycle: the store holds the observer token, and the notification center holds the closure.
* `queue: .main` delivers the notification on the main thread, and `MainActor.assumeIsolated` tells the compiler so. The class compiles under Swift 6's strict concurrency checking.
* `computeUnits = .all` lets Core ML use the Neural Engine where available, which is faster and more power-efficient than the CPU for most models.
* Large models are a major cause of foreground memory terminations. Measure the footprint in Instruments with the model loaded, quantize weights, and track memory exits per model version through MetricKit.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a cross-platform app's iOS client, you would replace Android-style background polling with push notifications and background transfers. |
| **Stripe** | If designing an iOS payments SDK, you would store secrets only in the Keychain and let the host app decide when sensitive views are masked. |
| **PhonePe** | If designing an iOS payments app, you would mask balances when the scene becomes inactive and reconcile every external hand-off with the server. |
| **Juspay** | If designing a payment flow that opens bank apps on iOS, you would persist the transaction id before switching apps, since the app may be terminated before it returns. |
| **Physics Wallah** | If designing lecture downloads on iOS, you would use background URL sessions so downloads finish after the app is suspended or terminated. |
| **Teachmint** | If designing a classroom app for older iPhones, you would track background memory terminations in MetricKit and keep the suspended footprint small. |

---

## 20. Architecture Insight

A Staff Engineer designs iOS features around **what the system will do for you**, not around keeping your code running.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Background work | Keep code alive (background task, audio hacks) — fragile, rejected in review | System mechanisms (URLSession, BGTask, push) — robust |
| Memory management | Strong references everywhere — simple, leaks | Deliberate ownership, weak back-references — no leaks |
| State | In memory — lost on termination | Disk and scene storage — survives |
| UI framework | SwiftUI — less code, newer APIs | UIKit — fine control, mature |
| Concurrency | GCD queues — flexible, unchecked | Swift Concurrency with `@MainActor` — compiler-checked |

How experienced teams apply this:

* **Assume suspension at any moment** and termination without notice; save on `.background`.
* **Use the Memory Graph Debugger in every feature review**, and add leak checks to UI tests.
* **Enable Swift 6 strict concurrency** module by module, so threading bugs become compile errors.
* **Collect MetricKit payloads** — hangs, launch time, memory and background exits — and dashboard them per release. See [Observability](../../08-system-design/observability/README.md).
* **Use phased release** in App Store Connect to roll out gradually and pause if hangs or terminations spike.

Experienced engineers ask:

> "Which part of this feature needs code to run when the app isn't on screen — and which system service can do it instead?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's iOS downloads often fail: students start a 400 MB lesson download, switch apps, and find it incomplete later. Today the app uses a default `URLSession` and calls `beginBackgroundTask` when it enters the background.

**Should the team:**

* **Option A** — Keep the default session, but request background time repeatedly and resume with HTTP range requests whenever the app returns?
* **Option B** — Move downloads to a background `URLSession` handled by `nsurlsessiond`, with the app delegate reconnecting after relaunch?

<!-- diagram: diagrams/13-download-decision.mmd -->
```mermaid
flowchart TB
    Start["400 MB lesson must finish<br/>after the app is left"] --> A
    Start --> B
    subgraph A["Option A — default session"]
        A1["beginBackgroundTask<br/>when backgrounded"] --> A2["time runs out ·<br/>download cancelled"]
    end
    subgraph B["Option B — background session"]
        B1["system daemon<br/>does the transfer"] --> B2["survives suspension<br/>and termination"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A treats the symptom. Background task time is short and decided by the system; requesting it again and again isn't allowed to extend it indefinitely, and a suspended app can't resume anything. Range-request resumption helps the student only when they reopen the app — exactly when they wanted the lesson to be ready.

Option B hands the transfer to the system, which continues while EduVerse is suspended or terminated, picks good network conditions, and relaunches the app in the background to deliver the file. It costs some design work: delegate-based code, per-task context in `taskDescription`, and the relaunch handshake. Those are one-time costs, and the student gets a lesson that's simply there.

Production apps choose **Option B**.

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

* iOS suspends apps seconds after they leave the screen; suspended apps run no code and can be terminated without a callback.
* Launch goes kernel → `dyld` → `UIApplicationMain` → app delegate → scene → first frame; the main thread then runs its run loop.
* UI work happens on the main thread (`@MainActor`); 250 ms or more unresponsive is a hang.
* ARC frees objects when their strong count reaches zero; cycles — usually closures capturing `self` — leak, and `weak` breaks them.
* Jetsam terminates apps by priority band and footprint; memory warnings are the signal to release caches.
* Background work uses system mechanisms: background URLSession, `beginBackgroundTask`, `BGTaskScheduler`, declared modes and push.
* Secrets go in the Keychain; sensitive screens are masked before the app-switcher snapshot.

**Next chapters:** [Flutter](../flutter/README.md) · [Rendering](../rendering/README.md) · [Offline-First](../offline-first/README.md)

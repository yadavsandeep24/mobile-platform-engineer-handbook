# Android

> **Volume 4 – Mobile Platform**
>
> *"On Android, your process is a guest. The system can evict it at any moment, and a good app never notices."*

---

## 1. Introduction

Priya is on question 7 of a timed EduVerse quiz. In the next five minutes she will:

* Rotate her phone to landscape to read a long diagram.
* Switch to WhatsApp to answer a friend, and stay there for twenty minutes.
* Come back and pay her exam fee through a UPI app, which opens on top of EduVerse.

Each of these looks harmless to her. To the app, each one is a different event:

* **Rotation** destroys the quiz screen and builds a new one.
* **Twenty minutes in the background** may get the whole EduVerse process killed to free memory for WhatsApp's camera.
* **The UPI hand-off** sends her to a different app, in a different process, which reports back later — possibly to a brand-new EduVerse process.

When she returns, she expects question 7, her answers, and her paid fee — exactly as she left them.

That's the central skill of Android engineering: **writing an app that the operating system can stop, kill and rebuild at any time, without the user losing anything**. Android is designed this way on purpose. It runs on phones with limited memory and battery, so it treats app processes as disposable and asks apps to save just enough state to be rebuilt.

This chapter explains how Android actually runs your code — the Linux process, the Zygote, the ART runtime, the main-thread Looper, Binder IPC, the component lifecycles and the low-memory killer — and shows how production apps design around them.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    Q["Priya answers question 7<br/>of an EduVerse quiz"] --> R["rotates the phone"]
    Q --> B["switches to WhatsApp"]
    Q --> P["pays the exam fee<br/>in a UPI app"]
    R --> S["same question, same answer?"]
    B --> S
    P --> S
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe the Android platform stack, from the Linux kernel to your Kotlin code.
* Explain how Zygote, ART and DEX turn your app into a running process.
* Name the four app components and when the system starts each one.
* Trace the Activity lifecycle, and say what survives rotation, process death and a swipe-away.
* Explain the main-thread Looper, the 16 ms frame budget and ANRs.
* Choose between coroutines, WorkManager and foreground services for background work.
* Design payment and quiz flows that survive process death.

---

## 2. Why Was Android Designed This Way?

### The Problem: Desktop Assumptions Don't Fit Phones

Desktop operating systems assume that an app runs until the user quits it. Memory is large, a swap file absorbs pressure, and power comes from the wall.

Early phones had none of that. In 2008, the first Android phone had 192 MB of RAM, no swap, and a small battery. Users opened many apps and almost never "quit" any of them.

If every opened app stayed alive, the phone would run out of memory in minutes.

### Android's Answer: Processes Are Disposable

Android made three decisions that still shape every app today:

* **The system, not the user, decides when a process dies.** Apps in the background are cached while memory allows and killed when it doesn't.
* **Apps are built from components, not one `main()` function.** The system can start a single screen, service or receiver on demand, in a fresh process.
* **Apps must save their own state.** Before a screen goes into the background, the system asks it for a small state bundle. If the process is killed, a new process is handed that bundle and rebuilds the screen.

### Why Linux, Java and a Virtual Machine?

* **Linux** gave Android process isolation, a mature kernel and drivers. Each app runs as its own Linux user, so apps can't read each other's files.
* **Java-language code on a virtual machine** let one APK run on many CPU types (ARM, x86) and let Google ship a large, safe framework. The original VM, **Dalvik**, interpreted and later JIT-compiled bytecode.
* **ART** (Android Runtime) replaced Dalvik in Android 5.0 (2014), adding ahead-of-time (AOT) compilation and a better garbage collector. Today ART combines interpretation, JIT and profile-guided AOT.

> **Clarification:** Kotlin became Google's preferred Android language in 2019. It compiles to the same JVM bytecode, which is then converted to Android's DEX format. ART runs DEX, not Kotlin.

---

## 3. Problem Statement

> **How can an app give users a continuous, instant experience when the operating system may destroy its screens, pause its threads and kill its process at any time?**

### EduVerse

A quiz must keep the current question, the answers and the timer through rotation, backgrounding and process death. Lesson downloads must continue when the app isn't on screen. The AI tutor's large model must not cause the app to be killed.

### PayFlow

A checkout hands the user to a UPI app or a 3-D Secure bank page in another process. PayFlow's process may be killed while the user is away. When the user returns, PayFlow must show the true payment result — never charge twice and never show "failed" for a successful payment.

### Engineering Challenge

| Application     | Android event that hurts | What must survive |
| --------------- | ------------------------ | ----------------- |
| Messaging App | Process killed while composing | Draft text, attachments |
| Video Streaming | Rotation mid-playback | Playback position, player instance |
| FinTech App | Process death during UPI hand-off | Pending payment id |
| EdTech App | Background kill during a quiz | Question index, answers, timer |
| AI Assistant | Memory pressure while a model is loaded | The app itself — release memory first |

Engineers must decide:

* Which state lives in memory, which in saved state, and which on disk?
* Which work may run on the main thread, and which must not?
* Which background mechanism keeps work alive without draining the battery?
* How do flows that leave the app reconcile when they return?

---

## 4. Internal Working

### The Platform Stack

Android is a layered system. Your app sits on top; every layer below it is provided by the device.

<!-- diagram: diagrams/02-platform-stack.mmd -->
```mermaid
flowchart TB
    A["your app · Kotlin / Java / C++"] --> F["Android framework<br/>Activity · View · WorkManager"]
    F --> RT["ART runtime<br/>DEX · JIT · AOT · GC"]
    F --> N["native libraries<br/>Skia · SQLite · media"]
    RT --> H["HAL · hardware drivers"]
    N --> H
    H --> K["Linux kernel<br/>processes · memory · Binder"]
```

| Layer | What it does | Examples |
| ----- | ------------ | -------- |
| App | Your code and resources, packaged as an APK or App Bundle | EduVerse, PayFlow |
| Framework | Java/Kotlin APIs for UI, lifecycle, storage and system services | `Activity`, `View`, `WorkManager` (Jetpack) |
| ART | Runs DEX bytecode, compiles it, collects garbage | JIT, AOT, concurrent copying GC |
| Native libraries | C/C++ code used by the framework | Skia (2D graphics), SQLite, media codecs |
| HAL | Hardware abstraction layer: one interface per device type | Camera HAL, audio HAL |
| Linux kernel | Processes, memory, scheduling, drivers, Binder | `lmkd` support, SELinux |

### From APK to Running Process

**Step 1 — Build:** Kotlin compiles to JVM bytecode. The **D8** tool converts it to **DEX** (Dalvik Executable), a compact bytecode format designed for Android. **R8** shrinks and optimizes it for release builds.

**Step 2 — Install:** The package manager verifies the APK's signature and extracts it. ART may compile hot code ahead of time, guided by profiles (Baseline Profiles shipped with the app, or cloud profiles from other users).

**Step 3 — Launch:** The system doesn't start a brand-new runtime. It asks **Zygote** — a process started at boot that has already loaded ART and thousands of framework classes — to `fork()` itself. The child process becomes your app.

<!-- diagram: diagrams/03-zygote-fork.mmd -->
```mermaid
flowchart TB
    Z["Zygote process<br/>ART + preloaded classes<br/>and resources"] -->|"fork"| P1["EduVerse process"]
    Z -->|"fork"| P2["PayFlow process"]
    Z -->|"fork"| P3["UPI app process"]
    P1 --> C["shared pages stay shared<br/>until a process writes them"]
    P2 --> C
```

Because `fork()` uses **copy-on-write**, the child shares Zygote's memory pages until it writes to them. Every app gets the preloaded framework "for free", both in startup time and in physical memory.

**Step 4 — Run:** The new process creates your `Application`, then the component the system asked for (usually an `Activity`), and starts the **main thread's Looper**.

> **Note:** This is why "cold start" time is mostly *your* code: `Application.onCreate`, dependency injection, the first `Activity`, the first frame. The runtime is already warm inside Zygote. See [Performance](../performance/README.md).

### App Components

An Android app has no single entry point. It declares **components** in `AndroidManifest.xml`, and the system starts whichever one is needed.

<!-- diagram: diagrams/04-components.mmd -->
```mermaid
flowchart TB
    S["system · ActivityManager"] --> A["Activity<br/>a screen the user sees"]
    S --> SV["Service<br/>work without a screen"]
    A ~~~ BR["BroadcastReceiver<br/>reacts to system events"]
    SV ~~~ CP["ContentProvider<br/>shares data across apps"]
    S --> BR
    S --> CP
```

| Component | Started when | EduVerse example |
| --------- | ------------ | ---------------- |
| `Activity` | The user opens a screen, or another app sends an Intent | Quiz screen, lesson player |
| `Service` | The app needs work without a screen | Foreground service for a lesson download |
| `BroadcastReceiver` | A system or app event fires | Device rebooted → reschedule reminders |
| `ContentProvider` | Another app (or the system) queries shared data | Sharing a lesson file with a PDF viewer |

Components communicate with **Intents**: messages that name an action ("view this URL", "pick a photo") or an exact component. That's how PayFlow opens a UPI app it knows nothing about.

### Binder: How Apps Talk to the System

Your process can't touch the system's memory. When you call `startActivity()` or read the clipboard, the call crosses into `system_server` — a separate process that hosts the ActivityManager, WindowManager, PackageManager and many other services.

That crossing uses **Binder**, Android's inter-process communication (IPC) mechanism, built into the kernel.

<!-- diagram: diagrams/05-binder-ipc.mmd -->
```mermaid
sequenceDiagram
    participant App as EduVerse
    participant K as Binder driver
    participant SS as system_server
    App->>K: transact(Parcel)
    K->>SS: copy into its buffer
    SS->>SS: run on a Binder thread
    SS-->>K: reply Parcel
    K-->>App: return result
```

* A **proxy** object in your process writes the arguments into a **Parcel** (a flat byte buffer).
* The Binder driver copies the Parcel into the target process — one copy, straight into memory the target has mapped.
* A **stub** on one of the target's Binder threads reads the Parcel and runs the call.
* The reply travels back the same way.

> **Real hardware caveat:** Each process has a Binder transaction buffer of about 1 MB, shared by all its in-flight calls. Sending a large Bundle — for example, a list of 5,000 quiz answers in saved state — fails with `TransactionTooLargeException`. Keep Parcels small: IDs, not data.

### The Activity Lifecycle

An Activity moves through states as it's created, shown, covered and destroyed. The system calls a method on each transition.

<!-- diagram: diagrams/06-activity-lifecycle.mmd -->
```mermaid
flowchart TB
    C["onCreate"] --> S["onStart · visible"]
    S --> R["onResume · in front"]
    R -->|"another screen on top"| P["onPause"]
    P -->|"fully hidden"| ST["onStop"]
    P -->|"back in front"| R
    ST -->|"user returns"| S
    ST -->|"finished or rotated"| D["onDestroy"]
    ST -->|"low memory"| K["process killed<br/>no callback"]
```

| Callback | Meaning | Typical work |
| -------- | ------- | ------------ |
| `onCreate` | The object exists | Inflate UI, get the ViewModel |
| `onStart` | Visible | Start observing data (lifecycle-aware collectors do this for you) |
| `onResume` | In front, receiving input | Resume camera, animations |
| `onPause` | Losing focus | Pause video; keep it fast |
| `onStop` | No longer visible | Stop UI updates; the state Bundle is saved around here |
| `onDestroy` | Being destroyed | Release screen-scoped resources |

Two facts trip up most beginners:

* **Rotation destroys the Activity.** A configuration change (rotation, dark mode, language, window resize) runs `onDestroy` and creates a new Activity instance. Fields on the old instance are gone.
* **Process death runs no callback at all.** In the background, the process is simply killed. Anything not already saved is lost.

### The Main Thread and the Looper

Every app process has one **main thread** (also called the UI thread). It runs a **Looper**: an endless loop that takes the next **Message** from a **MessageQueue** and runs it.

<!-- diagram: diagrams/07-looper.mmd -->
```mermaid
flowchart TB
    H["Handler.post · input events<br/>Choreographer frames"] --> Q["MessageQueue<br/>sorted by due time"]
    Q --> L["Looper.loop<br/>take next due message"]
    L --> RUN["run it on the main thread"]
    RUN -->|"done"| L
    RUN -->|"blocks over 5 s on input"| ANR["ANR dialog"]
```

Everything the user perceives runs as messages on this queue:

* Input events (taps, scrolls).
* Lifecycle callbacks (`onCreate`, `onResume` …).
* Frame callbacks from the **Choreographer**, which ask the UI to measure, lay out and draw.
* Your own `Handler.post` calls and coroutines on `Dispatchers.Main`.

Messages run **one at a time, to completion**. If one message takes 120 ms, every frame and every tap behind it waits 120 ms. If an input event can't be dispatched for about 5 seconds, the system shows an **ANR** ("Application Not Responding") dialog.

> **Clarification:** The Looper is a [queue](../../02-data-structures/07-queue/README.md) sorted by due time — closer to a [priority queue](../../02-data-structures/14-priority-queue/README.md). [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) explains why UI toolkits use one thread instead of locks.

### Process Priority and the Low-Memory Killer

Android keeps processes alive as long as it can, then kills them in order of importance. The **low-memory killer daemon (`lmkd`)** watches memory pressure and kills the least important process first, using each process's `oom_adj` score.

<!-- diagram: diagrams/08-process-priority.mmd -->
```mermaid
flowchart TB
    F["foreground<br/>visible Activity in front"] --> V["visible<br/>partly covered"]
    V --> SVC["foreground service<br/>e.g. a download"]
    SVC --> CA["cached<br/>in background, no work"]
    CA --> K["lmkd kills from<br/>this end first"]
```

| Priority | Process state | Killed when |
| -------- | ------------- | ----------- |
| Foreground | Activity in front, or a receiver running | Almost never |
| Visible | Activity visible but covered (e.g. by a dialog) | Extreme pressure |
| Service | Foreground service running (shows a notification) | Severe pressure |
| Cached | In the background, doing nothing visible | First, oldest first |

Priya's twenty minutes in WhatsApp put EduVerse in the **cached** group. If WhatsApp opens the camera, EduVerse is one of the first processes to go.

---

## 5. Process and State Representation

### What an App Process Holds

| Region | Contents | Lifetime |
| ------ | -------- | -------- |
| Shared Zygote pages | Preloaded framework classes and resources | Shared until written |
| Managed (ART) heap | Your Kotlin objects: ViewModels, lists, bitmaps' metadata | The process |
| Native heap | C/C++ allocations, bitmap pixels (Android 8+), ML model buffers | The process |
| Thread stacks | Main thread, Binder threads, your dispatchers | The thread |
| Graphics memory | GPU buffers for windows and textures | The window or texture |

The managed heap has a per-app limit, typically a few hundred MB on modern phones and device-dependent. `ActivityManager.getMemoryClass()` reports it. Exceeding it throws `OutOfMemoryError` even if the phone has free RAM.

> **Simplified model:** "Memory" on Android is several budgets: the ART heap limit, the native heap, graphics memory, and the whole device's free RAM that `lmkd` protects. [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) and [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md) cover the general picture.

### Where State Can Live

| Store | Survives rotation | Survives process death | Survives swipe-away or reboot | Size |
| ----- | :---------------: | :--------------------: | :---------------------------: | ---- |
| Activity field | No | No | No | Any |
| `ViewModel` | Yes | No | No | Any |
| `SavedStateHandle` / `onSaveInstanceState` | Yes | Yes | No | Small — keep it to tens of KB |
| Room / DataStore / files | Yes | Yes | Yes | Large |

<!-- diagram: diagrams/09-what-survives.mmd -->
```mermaid
flowchart TB
    E1["rotation"] --> VM["ViewModel survives"]
    E2["process death"] --> SS["SavedStateHandle survives<br/>small keys only"]
    E3["user swipes app away"] --> DB["only disk survives<br/>Room · DataStore"]
    VM ~~~ SS
    SS ~~~ DB
```

> **Note:** When the user swipes the app away from Recents (or presses "Force stop"), Android treats it as an intentional exit and discards saved state too. Only disk survives.

### Runtime Caveats

* **ART vs JVM:** ART runs DEX, not `.class` files, and uses its own garbage collectors. Most JVM knowledge applies, but tools differ (Android Studio Profiler, not VisualVM).
* **Dart VM (Flutter):** a Flutter app is one Android Activity hosting the Flutter engine. All Android rules above still apply to that Activity and its process.
* **Swift on iOS:** iOS has the same "disposable process" idea but different mechanisms — see [iOS](../ios/README.md).

---

## 6. Step-by-Step Execution

Priya is on question 7 (index 6) of quiz `bio-12`. The questions are in Room; the index is in `SavedStateHandle`.

<!-- diagram: diagrams/10-process-death-timeline.mmd -->
```mermaid
flowchart TB
    A["question 7 shown<br/>index 6 in SavedStateHandle"] --> B["Home pressed · onStop<br/>state Bundle sent to system"]
    B --> C["lmkd kills cached process"]
    C --> D["Priya taps EduVerse<br/>in Recents"]
    D --> E["new process · new Activity<br/>Bundle handed back"]
    E --> F["ViewModel reads index 6<br/>Room reloads questions"]
```

**Step 1 — Normal use:** The `QuizViewModel` holds the questions list in memory and writes `index = 6` into its `SavedStateHandle` each time she moves on. Each answer is written to Room as she taps it.

**Step 2 — Rotation:** The Activity is destroyed and recreated. The **ViewModel is kept** in the `ViewModelStore`, which the system retains across configuration changes. The new Activity asks for the ViewModel and gets the same instance — no reload, no flicker.

**Step 3 — Home button:** She opens WhatsApp. EduVerse gets `onPause`, then `onStop`. Around `onStop`, the framework collects the saved-state Bundle — including `SavedStateHandle`'s `{quizId: "bio-12", index: 6}` — and sends it to `system_server` over Binder. The system now holds a copy outside EduVerse's process.

**Step 4 — Process death:** WhatsApp opens the camera; memory runs low. `lmkd` kills cached processes, oldest first. EduVerse's process disappears. No callback runs. The ViewModel, the questions list and the timer object are gone.

**Step 5 — Return:** Priya taps EduVerse in Recents. It still appears there, because the system kept the task record and the Bundle.

**Step 6 — Rebuild:** Zygote forks a new process. `Application.onCreate` runs. The system recreates `QuizActivity` and passes it the saved Bundle. A **new** `QuizViewModel` is created, and its `SavedStateHandle` already contains `index = 6`.

**Step 7 — Reload:** The ViewModel reads the questions from Room on `Dispatchers.IO`. The screen shows question 7 with her saved answers. The remaining time is computed from the quiz's start time stored in Room, not from an in-memory countdown.

**Step 8 — The test:** To Priya, nothing happened. That's the goal.

> **Note:** Test this on every screen: in Developer Options, enable **"Don't keep activities"**, or run `adb shell am kill <package>` while the app is in the background, then return to it.

---

## 7. Time Budgets: Frames, ANRs and Startup

### The Frame Budget

At 60 Hz the display refreshes every 1000 / 60 ≈ **16.7 ms**. At 120 Hz the budget is ≈ **8.3 ms**. Everything the main thread does for one frame — handling input, running your callbacks, measuring, laying out and recording draw commands — must fit inside that window, or the frame is late and the user sees a stutter (**jank**). [Rendering](../rendering/README.md) covers the full pipeline.

### Why One Slow Message Hurts Everything

The Looper runs messages in order, so the cost of a slow message is paid by everything queued after it. In the [Kotlin example](#10-kotlin-example), a 120 ms JSON parse on the main thread makes the next two frames and a tap each about 100 ms late — six to seven missed frames at 60 Hz.

| Main-thread operation | Typical cost (approximate) | Safe on main thread? |
| --------------------- | -------------------------: | :------------------: |
| Update a `StateFlow`, recompose a small UI | well under 1 ms | Yes |
| Parse a large JSON response | tens to hundreds of ms | No |
| Room query | ms to hundreds of ms | No (Room refuses by default) |
| Network call | 50 ms to many seconds | No (`NetworkOnMainThreadException`) |
| Decode a large bitmap | tens of ms | No |

### ANR Thresholds

| Situation | Approximate threshold |
| --------- | --------------------: |
| Input event not dispatched | 5 s |
| `BroadcastReceiver.onReceive` (foreground) | 10 s |
| Service not started in time | about 20 s foreground |

These are much longer than a frame. An app can be badly janky without ever showing an ANR.

### Startup

| Start type | What exists already | Work done |
| ---------- | ------------------- | --------- |
| Cold | Nothing | Fork from Zygote, `Application.onCreate`, Activity, first frame |
| Warm | The process | Recreate the Activity (e.g. after back-out) |
| Hot | Process and Activity | Bring it to the front |

Cold start time grows with what you do before the first frame: dependency graphs, SDK initialization, disk reads. See [Performance](../performance/README.md).

---

## 8. Memory Budgets

Memory problems on Android show up in three ways:

| Symptom | Cause | Signal |
| ------- | ----- | ------ |
| `OutOfMemoryError` crash | ART heap limit exceeded (leaks, huge bitmaps) | Crash reports, LeakCanary |
| Background kills | Device RAM low; your cached process is large | Users "lose their place"; `ApplicationExitInfo` shows `REASON_LOW_MEMORY` |
| Foreground kills | Your app alone uses too much native or graphics memory | Very rare; usually big ML models or video |

**Being small in the background makes you less likely to be killed.** When your UI is hidden, the system calls `onTrimMemory(TRIM_MEMORY_UI_HIDDEN)`. That's the moment to release caches, decoded images and large models you can rebuild.

> **Clarification:** `lmkd` decides mostly by priority, not size, but among processes of similar priority, freeing memory helps the whole device — and memory you release can't be the reason the next kill is needed.

---

## 9. Advantages and Risks

**Advantages of Android's model:**

* Many apps can be "open" on a phone with modest RAM.
* Components let other apps start exactly the screen they need (deep links, share sheets, payments).
* Process isolation and per-app Linux users give strong security boundaries.
* Saved state and Jetpack lifecycles make survival automatic once you use them correctly.

**Risks:**

* **Lost state** — data kept only in Activity fields or ViewModels disappears on process death.
* **Main-thread blocking** — jank and ANRs from disk, network or heavy parsing on the UI thread.
* **Leaks** — Activities held by long-lived objects (singletons, static fields, uncancelled callbacks).
* **`TransactionTooLargeException`** — large saved state or Intent extras.
* **Background restrictions** — work started from the background silently not running (Doze, App Standby buckets, foreground-service rules).
* **Fragmentation** — behaviour differs across Android versions and manufacturers, especially for background work.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

A tiny model of the main-thread Looper, runnable on any JVM. It shows why one slow message makes every later message late.

```kotlin
import java.util.PriorityQueue

/** One unit of work for the main thread, due at [whenMs] on the simulated clock. */
data class Message(val whenMs: Long, val seq: Long, val label: String, val action: () -> Unit)

/**
 * A tiny model of Android's main-thread Looper: one thread, one queue,
 * messages run one at a time in order of due time (ties keep posting order).
 */
class MiniLooper {
    private val queue = PriorityQueue<Message>(compareBy<Message>({ it.whenMs }, { it.seq }))
    private var nowMs = 0L
    private var nextSeq = 0L

    /** Like Handler.postDelayed: schedule [action] to run [delayMs] from now. */
    fun postDelayed(label: String, delayMs: Long = 0, action: () -> Unit = {}) {
        queue += Message(nowMs + delayMs, nextSeq++, label, action)
    }

    /** Runs until the queue is empty; [costMs] says how long each message blocks the thread. */
    fun loop(costMs: (String) -> Long) {
        while (true) {
            val msg = queue.poll() ?: return
            if (msg.whenMs > nowMs) nowMs = msg.whenMs          // idle until it is due
            val start = nowMs
            msg.action()
            nowMs += costMs(msg.label)
            val late = start - msg.whenMs
            println("t=${start}ms run ${msg.label} (due ${msg.whenMs}ms, late ${late}ms)")
        }
    }
}

fun main() {
    val looper = MiniLooper()
    looper.postDelayed("frame#1", 0)
    looper.postDelayed("parseQuizJson", 0)                     // heavy work on the main thread
    looper.postDelayed("frame#2", 16)
    looper.postDelayed("frame#3", 33)
    looper.postDelayed("tapAnswer", 20)
    looper.loop { label -> if (label == "parseQuizJson") 120 else 4 }
}
```

Output:

```
t=0ms run frame#1 (due 0ms, late 0ms)
t=4ms run parseQuizJson (due 0ms, late 4ms)
t=124ms run frame#2 (due 16ms, late 108ms)
t=128ms run tapAnswer (due 20ms, late 108ms)
t=132ms run frame#3 (due 33ms, late 99ms)
```

What happens internally:

* The `PriorityQueue` orders messages by due time, then by posting order — the same rule as Android's `MessageQueue`.
* `parseQuizJson` blocks the only thread for 120 ms. Nothing can preempt it, so `frame#2`, the tap and `frame#3` all wait.
* Moving the parse to `Dispatchers.Default` takes it off this queue entirely: the frames run on time, and the result is posted back as one cheap message.

---

## 11. Dart Example

Flutter on Android runs your Dart code on the Flutter **UI thread**, which has its own event loop. It follows the same "one thread, one queue" rule, with one extra queue: **microtasks**, which run before the next event.

```dart
import 'dart:async';

void main() {
  print('1 sync: build quiz screen');
  Timer(Duration.zero, () => print('5 event: timer (like a posted Message)'));
  Future(() => print('6 event: Future() body'));
  scheduleMicrotask(() => print('3 microtask: scheduled first'));
  Future.value('quiz').then((v) => print('4 microtask: then($v)'));
  print('2 sync: end of main');
}
```

Output:

```
1 sync: build quiz screen
2 sync: end of main
3 microtask: scheduled first
4 microtask: then(quiz)
5 event: timer (like a posted Message)
6 event: Future() body
```

* Synchronous code runs to completion first — like a Looper message.
* The microtask queue drains completely before the next event; `then` callbacks on completed futures are microtasks.
* `Timer` and `Future(...)` both add events, which run in order. A long synchronous loop in any of them blocks frames exactly like a slow Android message; heavy work goes to another isolate with `Isolate.run`. See [Flutter](../flutter/README.md).

---

## 12. Android Example

A quiz screen that survives rotation (ViewModel) and process death (`SavedStateHandle`), with loading off the main thread.

```kotlin
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.viewModels
import androidx.compose.foundation.layout.Column
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.createSavedStateHandle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

data class Question(val id: String, val text: String, val options: List<String>)

/** Loads quiz questions; in a real app this reads Room first, then the network. */
fun interface QuizRepository {
    suspend fun questions(quizId: String): List<Question>
}

data class QuizUiState(
    val questions: List<Question> = emptyList(),
    val index: Int = 0,
    val loading: Boolean = true,
)

/**
 * Survives rotation (ViewModel) and process death (SavedStateHandle).
 * Only small, re-creatable keys go into saved state: the quiz id and the current index.
 */
class QuizViewModel(
    private val savedState: SavedStateHandle,
    private val repo: QuizRepository,
) : ViewModel() {
    private val quizId: String = savedState["quizId"] ?: "demo-quiz"
    private val _state = MutableStateFlow(QuizUiState(index = savedState["index"] ?: 0))
    val state: StateFlow<QuizUiState> = _state.asStateFlow()

    init {
        viewModelScope.launch {
            val qs = withContext(Dispatchers.IO) { repo.questions(quizId) }   // never on the main thread
            _state.value = _state.value.copy(questions = qs, loading = false)
        }
    }

    /** Moves to the next question and records the index for process-death recovery. */
    fun next() {
        val s = _state.value
        val nextIndex = (s.index + 1).coerceAtMost((s.questions.size - 1).coerceAtLeast(0))
        savedState["index"] = nextIndex
        _state.value = s.copy(index = nextIndex)
    }
}

@Composable
fun QuizScreen(vm: QuizViewModel) {
    val state by vm.state.collectAsStateWithLifecycle()
    Column {
        if (state.loading) {
            Text("Loading…")
        } else {
            val q = state.questions.getOrNull(state.index)
            Text(q?.text ?: "No questions")
            Button(onClick = vm::next) { Text("Next") }
        }
    }
}

class QuizActivity : ComponentActivity() {
    private val vm: QuizViewModel by viewModels {
        viewModelFactory {
            initializer {
                QuizViewModel(createSavedStateHandle()) { id ->
                    listOf(Question("q1", "What is 7 × 8? ($id)", listOf("54", "56")))
                }
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { QuizScreen(vm) }
    }
}
```

What happens internally:

* `by viewModels` looks up the ViewModel in the Activity's `ViewModelStore`. After rotation the store is handed to the new Activity, so `init` (and the load) doesn't run again.
* `createSavedStateHandle()` connects the ViewModel to the saved-state registry. Writing `savedState["index"]` updates the Bundle the system will keep if the process dies.
* `collectAsStateWithLifecycle()` collects only while the screen is at least `STARTED`, so a hidden screen does no UI work.
* `withContext(Dispatchers.IO)` moves the repository call off the Looper; the result returns to the main thread as one small message.

> **Note:** Real apps inject the repository with Hilt or another DI framework. The inline factory here keeps the example self-contained.

---

## 13. Flutter Example

A Flutter app is one Android Activity, so Android can still kill it in the background. Flutter's **restoration** framework writes into the same saved-state Bundle, and `AppLifecycleListener` reports `onStart`/`onStop`-style changes.

```dart
import 'package:flutter/material.dart';

/// Quiz page that survives Android process death (restoration)
/// and pauses its timer when the app is hidden (lifecycle).
class QuizPage extends StatefulWidget {
  const QuizPage({super.key});

  @override
  State<QuizPage> createState() => _QuizPageState();
}

class _QuizPageState extends State<QuizPage> with RestorationMixin {
  final RestorableInt _index = RestorableInt(0);     // saved into Android's saved-state Bundle
  late final AppLifecycleListener _lifecycle;
  bool _timerRunning = true;

  @override
  String get restorationId => 'quiz_page';

  @override
  void restoreState(RestorationBucket? oldBucket, bool initialRestore) {
    registerForRestoration(_index, 'question_index');
  }

  @override
  void initState() {
    super.initState();
    _lifecycle = AppLifecycleListener(
      onHide: () => setState(() => _timerRunning = false),   // Activity stopped
      onShow: () => setState(() => _timerRunning = true),
    );
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    _index.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        body: Center(
          child: Text('Question ${_index.value + 1} · timer ${_timerRunning ? 'on' : 'paused'}'),
        ),
        floatingActionButton: FloatingActionButton(
          onPressed: () => setState(() => _index.value++),
          child: const Icon(Icons.navigate_next),
        ),
      );
}

void main() => runApp(const MaterialApp(restorationScopeId: 'app', home: QuizPage()));
```

* `restorationScopeId` on `MaterialApp` turns restoration on. Without it, `RestorableInt` works in memory but nothing reaches the Bundle.
* On Android, the engine serializes restoration data into the host Activity's saved state; after process death the new engine reads it back before the first frame.
* `AppLifecycleListener` must be disposed, or it keeps the `State` alive after the page closes.

---

## 14. iOS Example

iOS has the same idea — the system may discard your app in the background — with different names. `scenePhase` plays the role of `onStart`/`onStop`, and `@SceneStorage` plays the role of saved state.

```swift
import SwiftUI

/// The iOS counterpart of the Android quiz screen:
/// scenePhase plays the role of onStart/onStop, SceneStorage the role of saved state.
struct QuizView: View {
    @Environment(\.scenePhase) private var scenePhase
    @SceneStorage("quiz.index") private var index = 0      // restored if iOS discards the scene
    @State private var timerRunning = true

    var body: some View {
        VStack(spacing: 12) {
            Text("Question \(index + 1) · timer \(timerRunning ? "on" : "paused")")
            Button("Next") { index += 1 }
        }
        .onChange(of: scenePhase) { _, phase in
            timerRunning = (phase == .active)               // .inactive / .background pause the timer
        }
    }
}
```

| Android | iOS |
| ------- | --- |
| `onStart` / `onStop` | `scenePhase` `.active` / `.background` |
| `SavedStateHandle` | `@SceneStorage`, state restoration |
| Low-memory killer | Jetsam |
| `onTrimMemory` | Memory warnings (`didReceiveMemoryWarning`) |

* Like a saved-state Bundle, `@SceneStorage` is for small UI state; quiz answers belong in a database.
* The [iOS chapter](../ios/README.md) covers suspension, jetsam and background tasks in depth.

---

## 15. React Native Example

A React Native app is also one Android Activity. JavaScript sees lifecycle changes through `AppState`, and Android's back button through `BackHandler`.

```tsx
import { useEffect, useState } from 'react';
import { AppState, type AppStateStatus, BackHandler, Text } from 'react-native';

/** Pauses the quiz timer in the background and asks before leaving on Android's back press. */
export function QuizTimer({ onExitRequest }: { onExitRequest: () => void }) {
  const [appState, setAppState] = useState<AppStateStatus>(AppState.currentState);

  useEffect(() => {
    const sub = AppState.addEventListener('change', setAppState);   // 'active' | 'background' | 'inactive'
    return () => sub.remove();                                       // cleanup on unmount
  }, []);

  useEffect(() => {
    const sub = BackHandler.addEventListener('hardwareBackPress', () => {
      onExitRequest();       // show "leave the quiz?" instead of popping immediately
      return true;           // true = we handled it; the default back behaviour is skipped
    });
    return () => sub.remove();
  }, [onExitRequest]);

  return <Text>{appState === 'active' ? 'Timer running' : 'Timer paused'}</Text>;
}
```

* Both subscriptions return a handle whose `remove()` runs in the `useEffect` cleanup; forgetting it leaks listeners that keep firing after the screen closes.
* JavaScript state lives in the Hermes heap inside the app process, so **process death erases it**, just like a ViewModel. Persist answers to storage (SQLite, MMKV) as they happen.
* Native views (`Text` becomes an Android `TextView`-backed view) live in the native heap; the [React Native chapter](../react-native/README.md) explains the split.

---

## 16. FinTech Example

### Surviving the UPI Hand-Off

When PayFlow opens a UPI app, the user leaves PayFlow's process. On a low-memory phone, PayFlow may be killed while the user enters their UPI PIN.

<!-- diagram: diagrams/12-upi-handoff.mmd -->
```mermaid
flowchart TB
    S["save pendingPaymentId<br/>in SavedStateHandle"] --> L["launch UPI app<br/>via Intent"]
    L --> K["PayFlow process may<br/>be killed meanwhile"]
    K --> R["user returns · result<br/>delivered to new Activity"]
    R --> A["ask server for status<br/>never trust the result Intent"]
```

```kotlin
import android.content.Intent
import android.net.Uri
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.activity.viewModels
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.createSavedStateHandle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.launch

sealed interface PaymentStatus {
    data object Idle : PaymentStatus
    data class Pending(val paymentId: String) : PaymentStatus
    data class Done(val paymentId: String, val success: Boolean) : PaymentStatus
}

/** Asks the PayFlow backend for the authoritative payment status. */
fun interface PaymentApi { suspend fun status(paymentId: String): Boolean? }   // null = still pending

class CheckoutViewModel(private val saved: SavedStateHandle, private val api: PaymentApi) : ViewModel() {
    val status = MutableStateFlow<PaymentStatus>(
        saved.get<String>("pendingPaymentId")?.let { PaymentStatus.Pending(it) } ?: PaymentStatus.Idle
    )

    init { reconcile() }      // restored after process death with a payment in flight? check it now

    /** Called before leaving the app: the id must survive if our process is killed meanwhile. */
    fun willLaunchUpi(paymentId: String) {
        saved["pendingPaymentId"] = paymentId
        status.value = PaymentStatus.Pending(paymentId)
    }

    /** Called when we come back, whatever the UPI app returned. The server decides. */
    fun reconcile() {
        val pending = status.value as? PaymentStatus.Pending ?: return
        viewModelScope.launch {
            val result = api.status(pending.paymentId) ?: return@launch     // still pending: poll again later
            saved.remove<String>("pendingPaymentId")
            status.value = PaymentStatus.Done(pending.paymentId, result)
        }
    }
}

class PayFlowApp : android.app.Application() {
    val paymentApi = PaymentApi { _ -> null }          // real app: an HTTP client for GET /payments/{id}
}

class CheckoutActivity : ComponentActivity() {
    private val vm: CheckoutViewModel by viewModels {
        viewModelFactory {
            initializer {
                val app = this[ViewModelProvider.AndroidViewModelFactory.APPLICATION_KEY] as PayFlowApp
                CheckoutViewModel(createSavedStateHandle(), app.paymentApi)
            }
        }
    }

    // Registered unconditionally during creation, so the result is delivered even after process death.
    private val upiLauncher = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        vm.reconcile()      // ignore the payload's "success" claim; ask the server
    }

    fun payWithUpi(paymentId: String, upiUri: String) {
        vm.willLaunchUpi(paymentId)
        upiLauncher.launch(Intent(Intent.ACTION_VIEW, Uri.parse(upiUri)))
    }
}
```

What happens internally:

* The payment id is written to saved state **before** the Intent fires. If PayFlow dies, the id is in the system's copy of the Bundle.
* `registerForActivityResult` is called during construction, every time. After process death, the new Activity re-registers the same launcher key, and the system delivers the pending result to it.
* The result Intent from a UPI app is only a hint. It can be missing, spoofed or wrong. PayFlow always asks its own server, which hears from the payment network directly — the rule from [Payment System](../../08-system-design/payment-system/README.md).
* `init { reconcile() }` covers the case where the user returns by tapping the app icon instead, so no result is delivered at all.

---

## 17. EdTech Example

EduVerse has several kinds of background work. Each one maps to a different Android mechanism.

<!-- diagram: diagrams/11-background-work.mmd -->
```mermaid
flowchart TB
    W["work to do"] --> Q1{"only while the<br/>screen is open?"}
    Q1 -->|"yes"| CO["coroutine in viewModelScope"]
    Q1 -->|"no"| Q2{"must start now and<br/>user is watching?"}
    Q2 -->|"yes"| FG["foreground service<br/>or expedited work"]
    Q2 -->|"no"| WM["WorkManager<br/>with constraints"]
```

| EduVerse task | Mechanism | Why |
| ------------- | --------- | --- |
| Load quiz questions for the open screen | Coroutine in `viewModelScope` | Cancel automatically when the screen closes |
| Sync quiz answers | WorkManager, network constraint | Must happen eventually; survives reboot |
| Download a 300 MB lesson the user tapped | WorkManager long-running worker with `setForeground` (or a `dataSync` foreground service) | User-visible, needs a notification |
| Nightly refresh of the timetable | Periodic WorkManager, unmetered + charging | Deferrable; the system batches it |
| Class reminder at 9:00 | `AlarmManager` exact alarm (needs user permission on Android 14+) or a push notification | Must fire at a time |

> **Note:** Since Android 8, apps in the background can't start ordinary services, and since Android 12 they generally can't start foreground services from the background either. Doze and App Standby buckets delay deferrable work. WorkManager handles these rules for you. Android 14 also requires every foreground service to declare a type, such as `dataSync` or `mediaPlayback`.

---

## 18. AI Example

### Keeping a Large Model From Getting You Killed

EduVerse's on-device tutor loads a model of tens to hundreds of MB, usually in native memory. That makes EduVerse one of the largest processes on the phone — and large cached processes are the first to go.

```kotlin
import android.app.Application
import android.content.ComponentCallbacks2

/** Holds a large on-device model; can rebuild it later from disk. */
class TutorModelHolder {
    @Volatile private var model: ByteArray? = null
    fun get(): ByteArray = model ?: ByteArray(64 * 1024 * 1024).also { model = it }  // stand-in for loading weights
    fun release() { model = null }
}

class EduVerseApp : Application() {
    val tutorModel = TutorModelHolder()

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        // UI hidden: a good moment to drop large, re-creatable memory before the system has to kill us.
        if (level >= ComponentCallbacks2.TRIM_MEMORY_UI_HIDDEN) tutorModel.release()
    }
}
```

* `TRIM_MEMORY_UI_HIDDEN` arrives when all of the app's UI is hidden. Releasing the model then means EduVerse sits in the background at a fraction of its size.
* Reloading weights takes time, so keep a small "warm" state on disk (memory-mapped files load quickly) and load lazily the next time the tutor opens.
* Run inference off the main thread. Hardware acceleration (GPU, NPU) is exposed through runtimes such as LiteRT (formerly TensorFlow Lite); availability varies by device, so always keep a CPU fallback.
* Check `ApplicationExitInfo` in the next session: a spike of `REASON_LOW_MEMORY` exits after a model launch is a signal to shrink or quantize the model.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a platform guideline for app quality, you would require every screen to survive "Don't keep activities" and measure ANR and crash rates per device. |
| **PhonePe** | If designing UPI payments on low-memory Android phones, you would store the pending transaction id before every app switch and reconcile with the server on return. |
| **Razorpay** | If designing a checkout SDK used inside other apps, you would make it survive the host app's process death and never rely on in-memory callbacks alone. |
| **Paytm** | If designing a super-app with many features, you would keep background work in WorkManager so features don't compete with separate long-running services. |
| **Physics Wallah** | If designing offline lecture downloads, you would use long-running workers with a visible notification and resume partial downloads after a kill. |
| **Teachmint** | If designing a classroom app for entry-level phones, you would keep memory small in the background and test on devices with 2–3 GB of RAM. |

---

## 20. Architecture Insight

A Staff Engineer treats Android's lifecycle as a **design constraint**, not a bug to work around.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| State location | In memory — simple, lost on process death | On disk — durable, needs a schema |
| Configuration changes | Let the Activity recreate — correct, needs ViewModels | Handle them manually — faster, easy to get wrong |
| Background work | Long-running service — direct, battery-hungry, restricted | WorkManager — deferred, survives reboots |
| Main-thread work | "It's only 50 ms" — simple | Off-thread by default — consistent frames |
| Architecture | One Activity, many composables — fewer lifecycles | Many Activities — clearer entry points, more lifecycles |

How experienced teams apply this:

* **Make disk the source of truth** for anything the user created; keep saved state for small UI keys.
* **Single Activity** with Compose or Fragments, so navigation doesn't multiply lifecycles. See [Navigation](../navigation/README.md).
* **Turn on StrictMode** in debug builds to catch disk and network access on the main thread.
* **Test process death in CI** with instrumentation tests that recreate the Activity, and manually with "Don't keep activities".
* **Watch production signals:** ANR rate and user-perceived crash rate in Play Console (Android vitals), plus `ApplicationExitInfo` reasons. See [Observability](../../08-system-design/observability/README.md).

Experienced engineers ask:

> "If the process dies right now, what does the user see when they come back?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's timed quizzes have 40 questions. Some students on low-memory phones report that their answers vanished after they switched to another app mid-quiz. Today, answers live in the `QuizViewModel` only.

**Should the team:**

* **Option A** — Put the whole answers list into `SavedStateHandle`, so it survives process death?
* **Option B** — Write each answer to Room the moment it's chosen, and keep only the quiz id and current index in `SavedStateHandle`?

<!-- diagram: diagrams/13-state-decision.mmd -->
```mermaid
flowchart TB
    Start["quiz answers must<br/>survive process death"] --> A
    Start --> B
    subgraph A["Option A — saved-state Bundle"]
        A1["put answers list<br/>in SavedStateHandle"] --> A2["size limits · lost if<br/>user swipes app away"]
    end
    subgraph B["Option B — Room + small saved state"]
        B1["each answer written to Room<br/>index in saved state"] --> B2["survives every kill<br/>and syncs later"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A fixes the common case with one line of code, but it misuses saved state. The Bundle crosses Binder, so a large answers list (especially with free-text answers) risks `TransactionTooLargeException`. Saved state is also discarded when the student swipes the app away or the phone restarts — and a quiz is exactly the data a student would be upset to lose.

Option B makes the database the source of truth. Each answer is a tiny write; Room handles it off the main thread. The answers survive every kind of termination, the sync worker can upload them, and the saved state stays a few bytes. The remaining timer is computed from the start time stored in Room, so it's correct even after a reboot.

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

* Android treats app processes as disposable: the system starts, caches and kills them to manage memory.
* Apps are made of components (Activity, Service, BroadcastReceiver, ContentProvider) started by Intents; Binder carries every call to the system.
* Every process is forked from Zygote and runs DEX bytecode on ART.
* The main thread runs a Looper; one slow message delays every frame behind it, and blocked input for about 5 s causes an ANR.
* Rotation recreates Activities (ViewModels survive); process death runs no callback (saved state and disk survive); swipe-away leaves only disk.
* Pick background mechanisms by visibility and deferrability: coroutines, WorkManager, or foreground services.
* Flows that leave the app, like UPI payments, save an id first and reconcile with the server on return.

**Next chapters:** [iOS](../ios/README.md) · [Rendering](../rendering/README.md) · [Performance](../performance/README.md)

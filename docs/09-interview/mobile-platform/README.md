# Mobile Platform Interviews

> **Volume 9 – Interview**
>
> *"Anyone can name the tool. The platform round asks whether you know what the tool is fixing."*

---

## 1. Introduction

EduVerse is interviewing for a senior Android engineer. The interviewer asks one question:

> *"Students say the lesson list stutters when they scroll. How would you approach it?"*

**Candidate A** answers immediately: "I'd use DiffUtil, move things to coroutines, and maybe migrate to Compose." Every word is a real tool. None of it explains what's actually wrong, and there's no way to tell whether any of it would help.

**Candidate B** answers in layers. "At 60 Hz each frame has about 16.7 milliseconds. Stutter means some frames miss that budget, so something on the main thread is too slow. First I'd reproduce it on a low-end device and record a trace with Android Studio's profiler or Perfetto, to see which work runs inside the slow frames. Common culprits in a list are decoding images on the main thread, inflating complex rows, or binding that does disk or JSON work. If it's image decoding, I'd make sure the image loader decodes off the main thread at the displayed size. Then I'd verify with the same trace, and track slow and frozen frames in production so it doesn't come back."

<!-- diagram: diagrams/01-two-answers.mmd -->
```mermaid
flowchart TB
    Q["Why does the lesson list<br/>stutter when scrolling?"]
    Q --> A["Answer A<br/>use DiffUtil, coroutines,<br/>maybe Compose?"]
    Q --> B["Answer B<br/>frame budget → measure →<br/>find main-thread work → fix"]
    A --> AR["Buzzwords · no mechanism ·<br/>no way to verify"]
    B --> BR["Shows how the platform works<br/>and how to prove the fix"]
```

Candidate B didn't know more tools. They knew **how the platform works** — and so could reason from symptom to cause to proof.

A **mobile platform interview** (also called a domain or platform-depth round) tests that knowledge: lifecycle, memory, threading, rendering, networking, storage, security, release and observability on Android, iOS, Flutter or React Native. This chapter shows how the round works and gives a structure for answering any question in it.

The theory behind many answers comes from Volume 1: [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md), [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md), [References](../../01-computer-science-foundations/06-references/README.md) and [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md).

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what a platform round measures and why companies run it separately from coding.
* Recognize the eight topic areas the questions come from.
* Answer any platform question with a five-layer structure: what, how, failure, detection, fix.
* Explain process death, the frame budget, app start types and main-thread rules on each platform.
* Name the right profiling tool for each class of problem.
* Answer questions about a platform you know less well, honestly and usefully.
* Show the extra depth expected at senior and staff level.

---

## 2. Why Do Companies Run Platform Rounds?

### Mobile Is a Different Environment

A backend engineer and a mobile engineer can both write excellent Kotlin. The environments they ship into are very different:

| Concern | Typical server | Phone |
| ------- | -------------- | ----- |
| Memory | Many gigabytes, configurable | Shared with every other app; the OS kills apps to reclaim it |
| Process lifetime | Runs until you stop it | Can be killed whenever the app is in the background |
| CPU and battery | Plugged in | Battery-powered, thermally throttled |
| Network | Fast, reliable data centre links | Slow, flaky, metered, sometimes absent |
| UI thread | None | One main thread that must finish each frame in milliseconds |
| Releases | Deploy and roll back in minutes | App store review, gradual adoption, old versions live for years |

An engineer who is strong at algorithms but doesn't know these rules will ship code that works on the emulator and fails in users' pockets. The coding round ([Coding Interviews](../coding/README.md)) can't catch this, so companies add a round that asks about it directly.

### Depth, Not Trivia

Good platform rounds don't ask for API signatures you'd look up in seconds. They ask **why**: why a leak happens, why a frame drops, why state disappears. Those answers come from understanding the runtime, which doesn't go out of date when the API does.

> **Clarification:** Some interviewers do ask trivia ("what are the activity lifecycle callbacks?"). Answer it briefly, then add one layer of depth — when each callback runs and what goes wrong if you put work in the wrong one. That turns a trivia question into a signal.

---

## 3. Problem Statement

> **How can an engineer show, in under an hour, that they understand how mobile platforms behave in production — not just which APIs exist?**

### EduVerse

EduVerse's users are students on a wide range of phones, many of them low-end, often on patchy networks. The team needs engineers who think about process death during a quiz, offline video downloads, memory on 2–3 GB devices and smooth scrolling through long lesson lists.

### PayFlow

PayFlow's SDK runs inside merchants' apps, on their main thread, inside their memory budget. A leak, an ANR or a crash in the SDK is the merchant's one-star review. The team needs engineers who understand threading, secure storage, lifecycle and how SDK code behaves in a host app it doesn't control.

### Engineering Challenge

| Topic area | Typical question |
| ---------- | ---------------- |
| Lifecycle | "The user rotates the phone during checkout. What happens to your state?" |
| Memory | "How do you find and fix a memory leak?" |
| Threading | "What causes an ANR, and how do you find it in production?" |
| Rendering | "Why does this list stutter?" |
| Networking | "How do you make an upload survive the app being killed?" |
| Storage and security | "Where do you store an auth token?" |
| Build and release | "Your APK grew 20% in one release. How do you investigate?" |
| Observability | "What metrics tell you a release is healthy?" |

Candidates must decide:

* How deep to go before checking whether the interviewer wants more?
* When to describe the mechanism and when to jump to the fix?
* How to handle a question about the platform they know less well?

---

## 4. How the Round Works

### Topic Map

<!-- diagram: diagrams/02-topic-map.mmd -->
```mermaid
flowchart TB
    R["Mobile platform round"]
    R --> In["Inside the device"]
    R --> Out["Around the device"]
    In --> L["Lifecycle<br/>process death"]
    In --> M["Memory<br/>leaks, images"]
    L ~~~ T
    M ~~~ U
    In --> T["Threading<br/>main thread, ANR"]
    In --> U["Rendering<br/>frames, jank"]
    Out --> N["Networking<br/>offline, retries"]
    Out --> S["Storage, security<br/>DB, Keychain"]
    N ~~~ B
    S ~~~ O
    Out --> B["Build, release<br/>size, rollout"]
    Out --> O["Observability<br/>crashes, vitals"]
```

Most platform rounds pick three to six of these areas and go deep on each, with follow-ups that get harder until you reach the edge of your knowledge. **Reaching that edge is expected** — the interviewer is finding where it is.

### Round Formats

<!-- diagram: diagrams/03-round-formats.mmd -->
```mermaid
flowchart TB
    R["Platform-depth round"]
    R --> D["Deep-dive Q&A<br/>what happens when…?"]
    R --> G["Debugging scenario<br/>users report ANRs…"]
    D ~~~ C
    G ~~~ F
    R --> C["Code review<br/>find the bugs in this file"]
    R --> F["Feature walkthrough<br/>how would you build…?"]
```

| Format | What it looks like | What it measures |
| ------ | ------------------ | ---------------- |
| Deep-dive Q&A | "What happens when the user taps your app icon?" | Breadth and depth of platform knowledge |
| Debugging scenario | "Crash-free users dropped after release 4.2. Walk me through it." | Structured diagnosis, tools, prioritization |
| Code review | "Here's a ViewModel. What's wrong with it?" | Spotting leaks, races, lifecycle bugs |
| Feature walkthrough | "How would you build offline downloads?" | Applying platform knowledge to a design |

> **Note:** At many companies, the feature walkthrough overlaps with the mobile system design round. The difference is depth: the platform round zooms into one device; system design ([System Design Interviews](../system-design/README.md)) zooms out to client, server and network together.

---

## 5. The Framework: Five-Layer Answers

Every platform question can be answered in the same five layers. Going through them in order keeps you from both rambling and stopping too soon.

<!-- diagram: diagrams/04-five-layers.mmd -->
```mermaid
flowchart TB
    L1["1 · What it is<br/>one-sentence definition"]
    L2["2 · How it works inside<br/>OS, runtime, framework"]
    L3["3 · How it fails<br/>the bug users see"]
    L4["4 · How you detect it<br/>tools and metrics"]
    L5["5 · How you fix and prevent it<br/>code, tests, guardrails"]
    L1 --> L2 --> L3 --> L4 --> L5
```

| Layer | Question it answers | Example: memory leak |
| ----- | ------------------- | -------------------- |
| **1. What it is** | Define it in one sentence | "An object that's no longer needed but can't be freed, because something still references it." |
| **2. How it works inside** | The runtime mechanism | "The garbage collector frees only objects unreachable from GC roots. A static field or a long-lived callback that references an Activity keeps it reachable." |
| **3. How it fails** | What the user sees | "Memory grows each time the screen opens; eventually OutOfMemoryError, or the OS kills the app in the background more often." |
| **4. How you detect it** | Tools and signals | "LeakCanary in debug builds; the Memory Profiler's heap dump; Instruments' Leaks and memory graph on iOS; OOM rate in crash reporting." |
| **5. How you fix and prevent it** | Code, tests, guardrails | "Scope callbacks to the lifecycle, use `viewModelScope`, `[weak self]` in Swift closures; add leak checks to UI tests." |

Talk through layers 1–3 quickly, then **pause and check**: "Do you want me to go deeper into how the GC finds roots, or move to how I'd detect it?" Interviewers have limited time and specific signals to collect; letting them steer gets you to the questions that score.

### The Tool Map

Layer 4 needs the right tool. Naming a tool is good; saying **what you'd look for in it** is better.

| Problem | Android | iOS | Flutter | React Native |
| ------- | ------- | --- | ------- | ------------ |
| Slow frames | Profiler CPU trace, Perfetto, JankStats | Instruments: Time Profiler, Animation Hitches | DevTools Performance view | React Native DevTools profiler, Perf Monitor |
| Memory leaks | LeakCanary, Memory Profiler heap dump | Instruments: Leaks, Allocations; Xcode memory graph | DevTools Memory view | Hermes heap snapshots |
| Main thread blocking | StrictMode, ANR traces | Main Thread Checker, hang reports | DevTools timeline | Profiler, JS thread FPS |
| Startup | Macrobenchmark, `reportFullyDrawn` | Instruments: App Launch | `--trace-startup` | Startup tracing in native tooling |
| Production | Android vitals, crash reporting | Xcode Organizer, MetricKit | Crash reporting, custom traces | Crash reporting, custom traces |

---

## 6. Worked Example

**Question:** *"Students on low-end phones say that when they leave a quiz to scan a QR code with the camera, then come back, the quiz restarts from question 1. What's happening, and how do you fix it?"*

**Layer 1 — What it is.** This is almost certainly **process death**: the OS killed EduVerse's process while it was in the background, then recreated it when the student returned.

**Layer 2 — How it works inside.** Opening the camera puts EduVerse in the background. The camera is memory-hungry, so on a low-end phone Android's low-memory killer may kill a cached background process to reclaim RAM. When the student returns, Android starts a **new process** and recreates the activity, passing back any **saved instance state** — a small `Bundle` the app wrote before it was stopped. Everything held only in memory — including the `ViewModel` — is gone.

<!-- diagram: diagrams/05-process-death.mmd -->
```mermaid
sequenceDiagram
    participant U as Student
    participant App as EduVerse
    participant OS as Android
    U->>App: answers Q1–Q4
    U->>OS: opens camera
    OS->>App: onStop · background
    OS-->>App: low memory · kill
    U->>OS: returns to app
    OS->>App: new process +<br/>saved state Bundle
    App-->>U: resumes at Q5<br/>if state was saved
```

**Layer 3 — How it fails.** The quiz's current question lives only in the `ViewModel`, which survives rotation but not process death. So the new process starts from question 1. It never happens on the developer's flagship phone, because there's enough memory that the process is never killed.

<!-- diagram: diagrams/06-state-survival.mmd -->
```mermaid
flowchart TB
    E1["Rotation /<br/>config change"] --> V["ViewModel ✓<br/>saved state ✓<br/>database ✓"]
    E2["Process death<br/>in background"] --> S["ViewModel ✗<br/>saved state ✓<br/>database ✓"]
    E3["User swipes app away<br/>or force-stops it"] --> D["ViewModel ✗<br/>saved state ✗<br/>database ✓"]
    E1 ~~~ E2 ~~~ E3
```

**Layer 4 — How you detect it.** Reproduce it deliberately: put the app in the background and run `adb shell am kill <package>` (which kills a backgrounded app's process the way the system might), or enable the "Don't keep activities" developer option, then return to the app. Add an analytics event for "quiz resumed from saved state vs restarted" to measure how often it happens in the field.

**Layer 5 — How you fix and prevent it.** Store the small UI state (current question index) in `SavedStateHandle`, and the durable data (answers) in a database:

```kotlin
class QuizViewModel(
    private val savedState: SavedStateHandle,
    private val repo: QuizRepository,
) : ViewModel() {

    /** Survives rotation (ViewModel) and process death (saved instance state). */
    val currentQuestion: StateFlow<Int> = savedState.getStateFlow(KEY_QUESTION, 0)

    fun onAnswered(questionIndex: Int, answer: String) {
        savedState[KEY_QUESTION] = questionIndex + 1
        viewModelScope.launch { repo.saveAnswer(questionIndex, answer) } // durable copy in Room
    }

    private companion object {
        const val KEY_QUESTION = "question_index"
    }
}
```

What happens internally: `SavedStateHandle` writes its values into the activity's saved instance state when the app is stopped. After process death, the new `ViewModel` receives a `SavedStateHandle` restored from that `Bundle`, so `currentQuestion` starts at the saved index. Saved state passes through a system process via Binder, whose transaction buffer is about 1 MB and shared, so keep it to small values like IDs and indexes — never the quiz content.

**The cross-platform layer** (what earns senior credit):

| Platform | Equivalent mechanism |
| -------- | -------------------- |
| iOS | The system can terminate a suspended app to reclaim memory; restore with scene state restoration (`NSUserActivity`, or `@SceneStorage` in SwiftUI) plus persistent storage |
| Flutter | The Android/iOS process is killed the same way; use `RestorationMixin` and `RestorableProperty`, plus a local database |
| React Native | The JS state is lost with the process; persist what matters to storage (for example MMKV or SQLite) and rehydrate on launch |

---

## 7. Depth Expected: Numbers and Mechanisms

Platform answers get much stronger with a few well-known numbers. Use them as approximate orders of magnitude, and say so.

<!-- diagram: diagrams/07-frame-budget.mmd -->
```mermaid
flowchart TB
    V["Display refresh<br/>60 Hz → 16.7 ms · 120 Hz → 8.3 ms"]
    V --> W["Main thread work for one frame<br/>input · measure · layout · draw"]
    W --> OK{"Fits in<br/>the budget?"}
    OK -->|"yes"| S["Smooth frame"]
    OK -->|"no"| J["Dropped frame · jank<br/>user sees a stutter"]
```

| Fact | Approximate value | Why it matters |
| ---- | ----------------- | -------------- |
| Frame budget at 60 Hz / 90 Hz / 120 Hz | 16.7 / 11.1 / 8.3 ms | All per-frame main-thread work must fit |
| Android ANR for input | No response to an input event within about 5 seconds | The user sees "App isn't responding" |
| Saved instance state | Keep it small; Binder's transaction buffer is about 1 MB, shared | Large state causes `TransactionTooLargeException` |
| A full-screen bitmap at 1080 × 2400, ARGB_8888 | ~10 MB (4 bytes per pixel) | Why images dominate memory |
| Typical mid-range RAM | A few GB, shared with the OS and other apps | Why the OS kills background apps |

> **Real hardware caveat:** Exact limits vary by OS version, manufacturer and device. In an interview, say "about" and explain the reasoning — for example, 1080 × 2400 × 4 bytes ≈ 10.4 MB — rather than quoting a number you can't justify.

### App Start

<!-- diagram: diagrams/08-start-types.mmd -->
```mermaid
flowchart TB
    C["Cold start<br/>no process · create process,<br/>Application, first screen"]
    W["Warm start<br/>process alive · activity<br/>or scene recreated"]
    H["Hot start<br/>process and screen alive ·<br/>brought to front"]
    C -->|"slowest"| W -->|"faster"| H
    C -.- M["Optimize and measure cold start:<br/>it is the worst case users feel"]
```

A common question is "how would you make startup faster?" A layered answer: measure cold start first (Macrobenchmark on Android, the App Launch template in Instruments on iOS); find work in `Application.onCreate` / `application(_:didFinishLaunchingWithOptions:)` that isn't needed for the first screen; defer it, make it lazy, or move it off the main thread; use Baseline Profiles on Android to precompile hot code paths; then track startup time in production by device class.

### The Main Thread Rule

Every platform has one UI thread that must stay free. Slow work — disk, network, JSON parsing, image decoding — runs elsewhere, and only the result comes back.

<!-- diagram: diagrams/09-main-thread-offload.mmd -->
```mermaid
sequenceDiagram
    participant UI as Main thread
    participant BG as Background
    UI->>BG: parse 5 MB quiz bank
    Note over UI: keeps drawing frames<br/>and handling taps
    BG-->>UI: parsed questions
    UI->>UI: update state · redraw
```

| Platform | Main thread | Where slow work goes |
| -------- | ----------- | -------------------- |
| Android | Main (UI) thread | Coroutines on `Dispatchers.IO` / `Default`, WorkManager |
| iOS | Main thread / `@MainActor` | Swift concurrency tasks off the main actor, GCD queues |
| Flutter | Main (UI) isolate | `Isolate.run` / `compute` for CPU work; I/O is already asynchronous |
| React Native | JS thread + native UI thread | Native modules, worklets, or chunked work so the JS thread isn't blocked |

See [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) for why the main thread exists.

---

## 8. Common Mistakes

| Mistake | Why it hurts | What to do instead |
| ------- | ------------ | ------------------ |
| Listing tools without a mechanism | Shows you've heard of things, not that you understand them | Explain what's happening inside first (layer 2) |
| Jumping to a fix without measuring | Real teams waste weeks on wrong fixes | "First I'd reproduce and trace it on a low-end device" |
| Treating rotation and process death as the same | `ViewModel` survives one and not the other | Know what survives which event ([§6](#6-worked-example)) |
| Quoting exact numbers you can't justify | One wrong number undermines the rest | Use orders of magnitude and show the arithmetic |
| Answering only for your flagship test phone | Real users have 2–3 GB devices and bad networks | Mention low-end devices, slow networks, old OS versions |
| Bluffing about the other platform | Interviewers often know both | Map the concept and flag what you'd verify ([§21](#21-design-decision-lab)) |
| Ignoring production | Stops at "it works on my device" | End with the metric you'd watch after release |

---

## 9. Scoring Rubric

The same question can be answered at very different depths. Interviewers often grade by how many layers you reach unprompted.

<!-- diagram: diagrams/10-rubric-levels.mmd -->
```mermaid
flowchart TB
    Q["How do you prevent memory leaks?"]
    Q --> J["Junior<br/>use weak references,<br/>avoid static Context"]
    J --> M["Mid<br/>explains GC roots and ARC,<br/>uses LeakCanary, Instruments"]
    M --> S["Senior<br/>lifecycle-aware design,<br/>leak checks in CI"]
    S --> St["Staff<br/>memory budgets per screen,<br/>OOM rate SLO, org guardrails"]
```

| Dimension | Strong signal | Weak signal |
| --------- | ------------- | ----------- |
| **Platform knowledge** | Explains mechanisms: GC roots, ARC, lifecycle, the render pipeline | Names APIs without knowing why they exist |
| **Diagnosis** | Reproduces, measures, narrows, verifies | Guesses fixes |
| **Production thinking** | Low-end devices, old OS versions, metrics, rollout | Only the happy path on a new phone |
| **Breadth** | Connects to the other platform and cross-platform frameworks | Can't relate concepts outside one framework |
| **Communication** | Structured, checks the interviewer's interest, honest about limits | Rambles, or bluffs |

| Level | What "strong" looks like |
| ----- | ------------------------ |
| Junior | Correct definitions and the standard fix |
| Mid-level | Mechanisms and tools; can debug common issues independently |
| Senior | Trade-offs, edge cases, production metrics, prevention across a team |
| Staff | Budgets and guardrails across many teams and apps; platform choices; SLOs for vitals |

---

## Part II — Platform Examples

Each section shows a question you're likely to hear, and the code that anchors a strong answer.

---

## 10. Kotlin Example

**Question:** *"What's wrong with this code?"*

```kotlin
class ReceiptUploader(private val api: ReceiptApi) {
    fun upload(receipt: Receipt) {
        GlobalScope.launch { api.upload(receipt) }   // ❌
    }
}
```

**Layered answer:** `GlobalScope` creates a coroutine with no parent, so it breaks **structured concurrency** — the rule that every coroutine belongs to a scope that waits for it, cancels it and receives its errors. Here nothing cancels it when the screen closes, nothing observes its failure, and tests can't wait for it. Worse, it doesn't survive process death, so the upload can silently never happen.

The fix depends on how long the work must live:

```kotlin
// Screen-lifetime work: tie it to the ViewModel; cancelled when the screen is finished.
class ReceiptViewModel(private val api: ReceiptApi) : ViewModel() {
    fun preview(receipt: Receipt) {
        viewModelScope.launch { api.preview(receipt) }
    }
}

// App-lifetime work: inject a scope you own (and can replace in tests).
class SyncCoordinator(private val appScope: CoroutineScope, private val api: ReceiptApi) {
    fun refresh() {
        appScope.launch { api.refreshAll() }
    }
}
```

Work that **must** finish even if the process dies — like uploading a receipt — belongs in WorkManager ([§12](#12-android-example)).

What happens internally: `viewModelScope` uses a `SupervisorJob` and `Dispatchers.Main.immediate`, and is cancelled in `ViewModel.onCleared()`. An injected `appScope` is usually created once (for example `CoroutineScope(SupervisorJob() + Dispatchers.Default)`) in your dependency graph, so it lives as long as the process and can be swapped for a test scope.

---

## 11. Dart Example

**Question:** *"Parsing our 5 MB quiz bank JSON makes the Flutter UI freeze for a moment. Why, and what do you do?"*

```dart
import 'dart:convert';
import 'dart:isolate';

class Question {
  Question(this.id, this.text);
  final String id;
  final String text;

  factory Question.fromJson(Map<String, dynamic> json) =>
      Question(json['id'] as String, json['text'] as String);
}

/// Parses the quiz bank on a separate isolate so the UI isolate keeps rendering.
Future<List<Question>> parseQuizBank(String rawJson) {
  return Isolate.run(() {
    final list = jsonDecode(rawJson) as List<dynamic>;
    return [for (final item in list) Question.fromJson(item as Map<String, dynamic>)];
  });
}
```

What happens internally:

* Dart code runs in **isolates**: each has its own memory heap and a single thread of execution, and isolates don't share mutable memory.
* `async` / `await` doesn't help here. `jsonDecode` is synchronous CPU work; inside an `async` function it still runs on the UI isolate and blocks frames.
* `Isolate.run` starts a new isolate, runs the closure there and sends the result back. The parsed objects are passed back to the main isolate (Dart can transfer the result without a deep copy when the isolate exits), so the UI isolate never does the heavy work.
* Trade-off worth mentioning: spawning an isolate has a cost, so it's worth it for large payloads, not for a 2 KB response.

---

## 12. Android Example

**Question:** *"A student submits a homework photo on a train with no signal, then closes the app. How do you make sure it uploads?"*

```kotlin
@HiltWorker
class UploadHomeworkWorker @AssistedInject constructor(
    @Assisted context: Context,
    @Assisted params: WorkerParameters,
    private val api: HomeworkApi,
) : CoroutineWorker(context, params) {

    override suspend fun doWork(): Result {
        val submissionId = inputData.getString(KEY_SUBMISSION_ID) ?: return Result.failure()
        return try {
            api.upload(submissionId)          // idempotent on the server, keyed by submissionId
            Result.success()
        } catch (e: IOException) {
            if (runAttemptCount < MAX_ATTEMPTS) Result.retry() else Result.failure()
        }
    }

    companion object {
        const val KEY_SUBMISSION_ID = "submission_id"
        private const val MAX_ATTEMPTS = 5

        /** Enqueues one upload per submission; re-enqueuing the same ID is a no-op. */
        fun enqueue(context: Context, submissionId: String) {
            val request = OneTimeWorkRequestBuilder<UploadHomeworkWorker>()
                .setInputData(workDataOf(KEY_SUBMISSION_ID to submissionId))
                .setConstraints(
                    Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()
                )
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS)
                .build()
            WorkManager.getInstance(context)
                .enqueueUniqueWork("homework-$submissionId", ExistingWorkPolicy.KEEP, request)
        }
    }
}
```

What happens internally:

* WorkManager **persists** the request in its own database, so it survives process death and device reboot.
* The `CONNECTED` constraint means the work waits until there's a network; the system schedules it, batching with other work to save battery.
* `Result.retry()` with exponential backoff spaces out retries instead of hammering a failing server.
* `enqueueUniqueWork` with `KEEP` stops a double tap from creating two uploads, and the server treats `submissionId` as an **idempotency key** so even a retried request after a lost response doesn't create a duplicate.

---

## 13. Flutter Example

**Question:** *"Typing in the search box rebuilds the whole lesson screen. How do you narrow it?"*

<!-- diagram: diagrams/12-flutter-rebuild.mmd -->
```mermaid
flowchart TB
    subgraph Wide["setState at the top"]
        direction TB
        P1["Screen rebuilds"] --> H1["Header rebuilds"]
        P1 --> L1["Lesson list rebuilds"]
        P1 --> C1["Counter rebuilds"]
    end
    Wide ~~~ Narrow
    subgraph Narrow["ValueListenableBuilder at the leaf"]
        direction TB
        P2["Screen · built once"] --> H2["Header · const"]
        P2 --> L2["Lesson list · unchanged"]
        P2 --> C2["Counter rebuilds"]
    end
```

```dart
import 'package:flutter/material.dart';

class LessonScreen extends StatefulWidget {
  const LessonScreen({super.key});

  @override
  State<LessonScreen> createState() => _LessonScreenState();
}

class _LessonScreenState extends State<LessonScreen> {
  final _matches = ValueNotifier<int>(0);

  @override
  void dispose() {
    _matches.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const _Header(), // const: never rebuilt by a parent rebuild
        TextField(onChanged: (q) => _matches.value = q.length), // stand-in for real matching
        ValueListenableBuilder<int>(
          valueListenable: _matches,
          builder: (context, count, _) => Text('$count matches'), // only this rebuilds
        ),
      ],
    );
  }
}

class _Header extends StatelessWidget {
  const _Header();

  @override
  Widget build(BuildContext context) => const Text('Lessons');
}
```

What happens internally:

* Calling `setState` marks the whole `State`'s subtree dirty; on the next frame, `build` runs again for the screen and everything it creates that isn't `const` or otherwise reused.
* A `const` widget is a single canonical instance, so Flutter can see it's identical and skip rebuilding it.
* `ValueListenableBuilder` subscribes only its own small subtree to `_matches`, so a keystroke rebuilds one `Text`. The same idea applies to `context.select` in Provider and `ref.watch` on a narrow provider in Riverpod.
* `dispose` releases the notifier's listeners. Mentioning it unprompted shows lifecycle awareness.

---

## 14. iOS Example

**Question:** *"The quiz screen's memory never drops after it's closed. Here's the timer class. Why?"*

<!-- diagram: diagrams/13-timer-cycle.mmd -->
```mermaid
flowchart TB
    RL["Run loop"] --> T["Timer · repeats"]
    T --> C["Closure"]
    C -->|"strong self ✗"| Q["QuizTimer"]
    Q --> T
    C -.->|"weak self ✓"| Q
    Q -.- N["With strong capture the cycle<br/>never breaks, even after the<br/>quiz screen closes"]
```

```swift
import Foundation

final class QuizTimer {
    private var timer: Timer?
    private(set) var remaining = 60
    var onTick: ((Int) -> Void)?

    func start() {
        timer?.invalidate()
        // [weak self]: the run loop keeps the timer, and the timer keeps this closure.
        // A strong capture would keep QuizTimer alive as long as the timer repeats.
        timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in
            guard let self else { return }
            self.remaining -= 1
            self.onTick?(self.remaining)
            if self.remaining == 0 { self.stop() }
        }
    }

    func stop() {
        timer?.invalidate()
        timer = nil
    }

    deinit {
        timer?.invalidate()
    }
}
```

What happens internally:

* Swift uses **ARC**: an object is freed when its strong reference count reaches zero.
* The run loop strongly holds a scheduled `Timer`, and the timer strongly holds its closure. If the closure captured `self` strongly, `QuizTimer` could never reach zero while the timer repeats — a leak, even though no Swift code still uses it.
* With `[weak self]`, the closure doesn't count as an owner. When the screen releases `QuizTimer`, `deinit` runs and invalidates the timer, which releases the closure.
* Detection: the Xcode memory graph shows the cycle; Instruments' Leaks and Allocations confirm the instance count grows each time the screen opens. See [References](../../01-computer-science-foundations/06-references/README.md).

---

## 15. React Native Example

**Question:** *"Explain the React Native New Architecture, and show how you'd listen for the app going to the background."*

<!-- diagram: diagrams/11-rn-architecture.mmd -->
```mermaid
flowchart TB
    JS["JavaScript on Hermes<br/>JS heap · garbage collected"]
    JS --> JSI["JSI · C++ interface<br/>direct, synchronous calls"]
    JSI --> TM["TurboModules<br/>native APIs, loaded lazily"]
    JSI --> FB["Fabric<br/>renderer, C++ shadow tree"]
    TM --> N["Native heap<br/>Kotlin / Swift objects, views"]
    FB --> N
```

The **legacy architecture** sent every JS-to-native call as a serialized message over an asynchronous **bridge**. The **New Architecture** replaces it with **JSI** (JavaScript Interface), a C++ API that lets JavaScript hold references to C++ host objects and call them directly. **TurboModules** are native modules built on JSI and loaded lazily; **Fabric** is the renderer, which keeps its shadow tree in C++ and can render synchronously when needed. **Hermes** is the JavaScript engine, optimized for mobile startup with ahead-of-time bytecode compilation.

```ts
import { useEffect, useRef } from 'react';
import { AppState, type AppStateStatus } from 'react-native';

/** Calls onBackground when the app leaves the foreground, e.g. to pause a lesson video. */
export function useOnBackground(onBackground: () => void): void {
  const callback = useRef(onBackground);
  callback.current = onBackground; // always call the latest function without resubscribing

  useEffect(() => {
    const subscription = AppState.addEventListener('change', (state: AppStateStatus) => {
      if (state === 'background') callback.current();
    });
    return () => subscription.remove(); // cleanup: no listener outlives the component
  }, []);
}
```

What happens internally:

* `AppState.addEventListener` registers a JS listener that native code calls when the app's state changes. Without `subscription.remove()`, each mount adds another listener, and every one keeps its closure — and everything the closure captured — alive on the **JS heap**.
* The `useRef` holds the latest callback, so the effect subscribes once instead of on every render.
* The **JS heap** (managed by Hermes's garbage collector) and the **native heap** (Kotlin/Swift objects, views, bitmaps) are separate. A Hermes heap snapshot shows JS leaks; native leaks need Android Studio's profiler or Instruments. A strong answer mentions both.

---

## 16. FinTech Example

**Question:** *"Where would you store PayFlow's auth token on the device, and what else protects sensitive screens?"*

| Concern | Android | iOS |
| ------- | ------- | --- |
| Encryption keys | **Android Keystore**: keys can be hardware-backed and non-exportable | **Keychain** (and Secure Enclave keys on supported devices) |
| Token storage | Encrypt with a Keystore key; store the ciphertext in app-private storage | Keychain item with a suitable accessibility class |
| Biometric gating | `BiometricPrompt` with a key that requires user authentication | `LocalAuthentication` / Keychain access control flags |
| Screenshots and recents thumbnail | `FLAG_SECURE` on the window | Hide content when the app resigns active |
| Network | TLS; consider certificate pinning with a backup pin and a rotation plan | Same; App Transport Security enforces TLS by default |

```kotlin
class CardEntryActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Blocks screenshots, screen recording and the recents-screen preview for this window.
        window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
    }
}
```

```swift
import Foundation
import Security

/// Stores a token in the Keychain, readable only while the device is unlocked, never synced or backed up to other devices.
func saveToken(_ token: String, account: String) -> Bool {
    let base: [String: Any] = [
        kSecClass as String: kSecClassGenericPassword,
        kSecAttrAccount as String: account,
    ]
    SecItemDelete(base as CFDictionary) // replace any existing item
    var item = base
    item[kSecValueData as String] = Data(token.utf8)
    item[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
    return SecItemAdd(item as CFDictionary, nil) == errSecSuccess
}
```

What happens internally: the Keychain is managed by a system service and encrypted with keys tied to the device and passcode; the `ThisDeviceOnly` class keeps the item out of backups restored to other devices. On Android, the Keystore performs cryptographic operations inside a protected environment (a TEE or secure element where available), so the raw key never enters the app's memory.

A senior answer adds threat modelling: on a rooted or jailbroken device no client storage is fully safe, so tokens should be short-lived, refresh tokens revocable, and high-risk actions confirmed on the server.

---

## 17. EdTech Example

**Question:** *"Design offline video downloads for EduVerse lessons."* (Platform depth version — the system design version is in [System Design Interviews](../system-design/README.md).)

| Concern | Android | iOS |
| ------- | ------- | --- |
| Long download that survives the app | WorkManager with a foreground service for user-visible long-running work, or `DownloadManager` | Background `URLSession` configuration: the system continues the transfer even if the app is suspended or terminated |
| Resume after failure | HTTP range requests; persist bytes downloaded | Resume data from the cancelled task |
| Storage | App-specific storage; check free space first | Application Support or Caches; mark large re-downloadable files appropriately |
| Low storage | Handle `IOException`; let users manage downloads | The system may purge Caches; don't keep irreplaceable data there |
| DRM / protected content | Media3 ExoPlayer with DRM support | AVFoundation with FairPlay Streaming |

Layer 3 (how it fails) is where candidates stand out: half-downloaded files that look complete, downloads restarting from zero on a flaky train connection, a phone full of lessons the student has finished, and videos that won't play after the licence expires offline.

---

## 18. AI Example

**Question:** *"Should EduVerse's AI tutor run its model on the device or in the cloud?"*

<!-- diagram: diagrams/14-on-device-ai.mmd -->
```mermaid
flowchart TB
    F["AI tutor feature"] --> P{"Data must stay<br/>on the device?"}
    P -->|"yes"| D["On-device model<br/>small, quantized"]
    P -->|"no"| Cap{"Device has enough<br/>RAM and a fast NPU?"}
    Cap -->|"yes"| D
    Cap -->|"no"| C["Cloud model<br/>streamed over network"]
    D --> DR["Watch memory, heat, battery,<br/>download size"]
    C --> CR["Watch latency, cost,<br/>offline fallback"]
```

Platform-depth points to cover:

* **Memory.** Model weights must fit in RAM alongside the app. Weight size is roughly parameters × bytes per parameter: a 1-billion-parameter model quantized to 4 bits (half a byte) needs about 0.5 GB for weights alone, before activations and the KV cache. On a 3 GB phone, that competes with everything else, and the OS may kill the app in the background.
* **Heat and battery.** Sustained inference heats the device; the OS **thermally throttles** the CPU/GPU/NPU, so tokens per second drop during long sessions.
* **Runtimes.** On-device runtimes such as LiteRT (formerly TensorFlow Lite) on Android and Core ML on iOS can use the GPU or neural accelerator where available.
* **Delivery.** Shipping hundreds of megabytes in the app bundle hurts install conversion; download the model on demand (for example via Play Asset Delivery or Background Assets on iOS) and verify its checksum.
* **Fallback.** Detect device capability at runtime (RAM, OS version, accelerator) and fall back to a cloud model, or a smaller model, on weaker devices.
* **Main thread.** Inference is long-running CPU/GPU work; run it off the main thread and stream tokens to the UI.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual interview process or internal implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a platform round for an Android framework team, you would ask how a candidate would detect and fix jank across thousands of device models, and expect Perfetto traces and field metrics in the answer. |
| **PhonePe** | If designing a platform round for a payments app used on many low-end devices, you would probe process death during a payment flow and how the app recovers the transaction state. |
| **Paytm** | If designing a round for a super-app team, you would ask how many features can share one process without exhausting memory, and how to measure each feature's memory cost. |
| **Juspay** | If designing a round for an SDK embedded in merchants' apps, you would test whether a candidate keeps SDK work off the host's main thread and avoids leaking the host's Activity. |
| **Physics Wallah** | If designing a round for a video-learning app, you would ask how offline downloads survive app termination and resume on flaky networks. |
| **Teachmint** | If designing a round for a classroom app on shared school devices, you would probe secure storage and how to clear one student's data before the next student logs in. |

---

## 20. Architecture Insight

Platform knowledge is **T-shaped**: deep in one platform, broad across the rest. Interviewers look for both.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Depth vs breadth | Expert in one platform's internals | Working knowledge of Android, iOS, Flutter and RN |
| Mechanism vs API | Understands why the API exists; survives API churn | Knows the current API well; productive today |
| Native vs cross-platform | Full access to platform features, best performance | One codebase, faster feature delivery |
| Measure vs reason | Data-driven, slower | Fast intuition, sometimes wrong |

How strong candidates prepare:

* **Learn mechanisms, not lists.** For each topic area, be able to explain what the OS or runtime is doing.
* **Map every concept across platforms.** Process death ↔ app termination; `ViewModel` ↔ observable object; LeakCanary ↔ Instruments; coroutine scope ↔ `Task` cancellation ↔ `dispose` ↔ effect cleanup.
* **Collect production stories.** "We cut cold start by 40% by deferring SDK initialization" is worth more than any definition — if it's true and you can explain how you measured it.
* **Practise with a profiler open.** Record a trace of your own app, find one problem and fix it. Then you can talk about it from experience.

Experienced interviewers ask themselves:

> "If this person's code ships to ten million phones tomorrow, will they know what to look at when something goes wrong?"

---

## 21. Design Decision Lab

**Scenario:** You're an Android engineer interviewing for a cross-platform mobile role. The interviewer asks: *"How does iOS handle memory pressure, and what should an app do about it?"* You know Android's model well and iOS only partly.

**Should you:**

* **Option A** — Say "I'm an Android engineer, I don't really know iOS"?
* **Option B** — Explain the concept from what you know, map it to iOS where you can, and say clearly which iOS details you'd verify?

<!-- diagram: diagrams/15-other-platform.mmd -->
```mermaid
flowchart TB
    Q["Android engineer asked:<br/>how does iOS handle memory warnings?"]
    Q --> K{"Do you know the<br/>iOS specifics?"}
    K -->|"no"| A["Option A<br/>I don't know iOS"]
    K -->|"partly"| B["Option B<br/>explain the concept from Android,<br/>map it, flag what you would verify"]
    A --> AR["Ends the discussion ·<br/>no signal"]
    B --> BR["Shows transferable understanding<br/>and honesty"]
```

**Discussion:** Option A is honest but ends the discussion with no signal. The interviewer learns nothing about how you think.

Option B might sound like: "On Android, the low-memory killer kills background processes by priority, and apps can respond to `onTrimMemory` by releasing caches. I understand iOS is similar in spirit: the system sends memory warnings — `didReceiveMemoryWarning` on view controllers and a notification apps can observe — and can terminate suspended apps under pressure; the mechanism is often called jetsam. I'd verify the exact thresholds and how MetricKit reports those terminations. Either way, the app should release caches on a warning and save state so it can restore after termination."

That answer shows transferable understanding, uses correct vocabulary where you have it, and is honest about the edges. Interviewers generally score that well above both bluffing and giving up.

The real lesson: **the concept transfers; the API names are what you'd look up.** Answer from the concept, and be precise about which parts you know.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) | How RAM and addresses work |
| [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) | Threads, the main thread and race conditions |

---

## Chapter Summary

* A platform round tests how well you understand the mobile environment: memory limits, process death, one main thread, flaky networks and slow releases.
* Questions come from eight areas: lifecycle, memory, threading, rendering, networking, storage and security, build and release, observability.
* Answer in five layers — what it is, how it works inside, how it fails, how you detect it, how you fix and prevent it — and check in with the interviewer after the first three.
* Know what survives rotation, process death and force-stop, and how each platform restores state.
* Use approximate numbers with reasoning: 16.7 ms frame budget at 60 Hz, ~5 s input ANR, ~4 bytes per pixel for bitmaps.
* Name the right tool for each problem — and say what you'd look for in it.
* Map concepts across platforms, and answer questions about the platform you know less well from the concept, flagging what you'd verify.

**Next chapters:** [System Design Interviews](../system-design/README.md) · [SDK Design Interviews](../sdk-design/README.md) · [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md)

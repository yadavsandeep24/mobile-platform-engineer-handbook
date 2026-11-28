# Chapter 7 – Concurrency Basics

> **Volume 1 – Computer Science Foundations**
>
> *"Concurrency bugs don't fail every time. That's what makes them dangerous."*

---

## 1. Introduction

PayFlow's support team escalates two strange reports in the same week.

**Report 1:** The SDK's success counter, used to drive its retry logic, sometimes reads lower than the number of payments that actually succeeded. It never happens in debug builds, only under load.

```kotlin
var successCount = 0

suspend fun onPaymentSucceeded() = withContext(Dispatchers.Default) {
    successCount++          // called from several coroutines at once
}
```

**Report 2:** A customer was charged twice for one order. They tapped **Pay** twice, quickly, on a slow network.

```kotlin
var paymentInProgress = false

fun onPayTapped() = scope.launch(Dispatchers.Default) {
    if (!paymentInProgress) {     // both taps can pass this check…
        paymentInProgress = true  // …before either sets the flag
        pay(order)
    }
}
```

Both bugs have the same root cause: **two pieces of code running at overlapping times, touching the same data, without coordination**. In the first, two increments interleave and one is lost. In the second, two taps both check the flag before either sets it.

Neither bug shows up every time. They depend on timing — which thread runs when, on which core — so they pass tests, appear in production, and vanish when you add logging.

This chapter explains how concurrent code runs, why these bugs happen, and the tools each platform gives you to prevent them.

<!-- diagram: diagrams/01-two-bugs.mmd -->
```mermaid
flowchart TB
    Shared["Shared state<br/>successCount · paymentInProgress"]
    T1["Coroutine A"] --> Shared
    T2["Coroutine B"] --> Shared
    Shared --> L["Lost update<br/>two increments, count goes up by one"]
    Shared --> D["Check-then-act race<br/>both see 'not in progress' → two payments"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Distinguish concurrency from parallelism, and processes, threads, and coroutines.
* Explain why the main thread must never block, and what happens when it does.
* Identify race conditions, data races, lost updates, and check-then-act bugs.
* Explain atomicity, visibility, and ordering — the three properties synchronization provides.
* Choose between immutability, confinement, message passing, atomics, and locks.
* Recognize deadlocks, and estimate speedups with Amdahl's law.
* Apply structured concurrency with Kotlin coroutines, Dart isolates, Swift actors, and JavaScript async code.

---

## 2. Why Was Concurrency Invented?

### Keeping the CPU Busy

Early computers ran one program at a time. When the program waited for a tape drive or printer, the expensive CPU sat idle.

In the early 1960s, **multiprogramming** and **time-sharing** systems (such as MIT's CTSS, 1961) let several programs share one CPU: when one waited for input or output, another ran. The programs didn't run at the same instant — they took turns quickly enough to all make progress. That's **concurrency**.

### Coordinating Shared Resources

As soon as programs shared memory and devices, they needed rules. In 1965 Edsger Dijkstra introduced the **semaphore** for coordinating concurrent processes, and Tony Hoare and Per Brinch Hansen developed **monitors** (the idea behind Java's `synchronized`) in the early 1970s.

### Multicore: Concurrency Becomes Mandatory

For decades, programs got faster automatically as CPU clock speeds rose. Around 2005, clock speeds stopped climbing because of heat and power limits. Chip makers added **more cores** instead. To use them, software has to do several things at once — **parallelism**.

Phones followed: a modern phone has around eight CPU cores, typically a mix of performance and efficiency cores.

### Mobile Adds a Hard Rule

Mobile apps have one thread that matters more than any other: the **main (UI) thread**, which handles touch input and draws the screen. If it's busy for more than a frame (16.7 ms at 60 Hz), the UI stutters. If it's blocked for seconds, Android shows an **"App Not Responding"** dialog, and iOS may terminate the app. So every network call, disk read, and heavy computation must run concurrently with the UI.

> **Clarification:** **Concurrency** is about *structure* — multiple tasks in progress at overlapping times. **Parallelism** is about *execution* — multiple tasks running at the same instant on different cores. You can have concurrency on one core; parallelism needs several.

<!-- diagram: diagrams/02-concurrency-vs-parallelism.mmd -->
```mermaid
flowchart TB
    subgraph Conc["Concurrency · one core"]
        direction LR
        C1["A"] --> C2["B"] --> C3["A"] --> C4["B"]
    end
    Conc --> CR["Tasks take turns<br/>progress overlaps in time"]

    CR ~~~ Par

    subgraph Par["Parallelism · two cores"]
        direction TB
        P1["Core 1: A A A A"]
        P2["Core 2: B B B B"]
    end
    Par --> PR["Tasks run at the same instant"]
```

---

## 3. Problem Statement

> **How can an app do many things at once — without freezing the UI, and without corrupting shared data?**

### EduVerse

EduVerse syncs offline attendance and quiz answers in the background while the teacher keeps editing. Downloads run in parallel. A quiz timer ticks while answers are saved. If sync and UI edits write the same records without coordination, data is lost or duplicated.

### PayFlow

The SDK processes payment callbacks, retries, and token refreshes on several coroutines at once. Every shared counter, flag, and token is a potential race — and in payments, a race can mean a double charge or a lost confirmation.

### Engineering Challenge

| Application     | Concurrency need | Typical bug |
| --------------- | ---------------- | ----------- |
| Messaging App   | Receive messages while the user types | Messages shown out of order |
| Video Streaming | Download, decode, and render in parallel | Player state changed from two threads |
| FinTech App     | Callbacks, retries, token refresh at once | Double charge; token refresh stampede |
| EdTech App      | Background sync during editing | Sync overwrites the user's edits |
| AI Assistant    | Inference off the main thread; streaming tokens | Two inferences sharing one runtime |

Engineers must decide:

* What runs on the main thread, and what runs in the background?
* Which data is shared between concurrent tasks — and can that sharing be avoided?
* Where sharing is necessary, which synchronization tool fits?
* What happens to running work when the user leaves the screen?

---

## 4. Internal Working

### Processes, Threads, and Coroutines

| Unit | What it has | Cost | Shares memory with |
| ---- | ----------- | ---- | ------------------ |
| **Process** | Its own virtual address space | Heavy | Nothing, by default — other apps are isolated ([Ch. 01](../01-memory-fundamentals/README.md#virtual-memory)) |
| **Thread** | Its own stack and registers | Medium — a stack of ~0.5–1 MB, OS scheduling | All threads in the process share the heap |
| **Coroutine / async task** | A small object with its suspended state | Light — a heap allocation | Everything its thread can reach |

<!-- diagram: diagrams/03-process-thread-coroutine.mmd -->
```mermaid
flowchart TB
    P["Process · own address space<br/>isolated from other apps"]
    P --> T1["Thread · own stack<br/>shares the process heap"]
    P --> T2["Thread · own stack"]
    T1 --> C1["Coroutines · suspended state on the heap<br/>many per thread"]
    T2 --> C2["Coroutines"]
```

The OS **scheduler** decides which thread runs on which core, and can **preempt** (pause) any thread at almost any instruction to run another. Switching threads is a **context switch**: saving one thread's registers and restoring another's, which costs microseconds.

Coroutines are scheduled by the language runtime, not the OS. They switch only at **suspension points** (`suspend` calls in Kotlin, `await` in Dart, Swift, and JavaScript), which makes them far cheaper than threads ([Ch. 03](../03-stack-vs-heap/README.md#8-space-complexity)).

### The Main Thread

Every Android and iOS app has a **main thread** running an event loop: it takes the next event (a touch, a frame callback, a posted message), handles it, and repeats. UI toolkits are **single-threaded**: views may only be touched from the main thread.

| Rule | Why |
| ---- | --- |
| Don't block the main thread | Every millisecond it's busy is a millisecond it can't draw or respond |
| Don't touch the UI from other threads | UI toolkits aren't thread-safe; Android throws `CalledFromWrongThreadException` |
| Do slow work elsewhere, then post the result back | Keeps the UI responsive |

<!-- diagram: diagrams/04-main-thread-rule.mmd -->
```mermaid
flowchart TB
    Tap["User taps 'Load report'"] --> Main["Main thread<br/>input · layout · drawing"]
    Main -->|"launch"| BG["Background thread<br/>network · disk · heavy compute"]
    BG -->|"result"| Main
    Main --> UI["Update UI"]
    Main -.- Bad["Blocking the main thread → frozen UI<br/>Android ANR after ~5 s · iOS watchdog"]
```

### Race Conditions and Data Races

A **race condition** is a bug where the result depends on the timing of concurrent operations. A **data race** is a specific kind: two threads access the same memory at the same time, at least one of them writes, and nothing orders the accesses.

The two introduction bugs are the two most common shapes:

| Shape | Example | Why it breaks |
| ----- | ------- | ------------- |
| **Read-modify-write** (lost update) | `count++` | It's three steps: read, add, write. Two threads can both read the old value. |
| **Check-then-act** | `if (!inProgress) { inProgress = true; … }` | The condition can change between the check and the action. |

### The Three Properties Synchronization Provides

| Property | Question | Without it |
| -------- | -------- | ---------- |
| **Atomicity** | Does a multi-step operation happen as one indivisible step? | Lost updates; half-finished updates seen by others |
| **Visibility** | Will another thread see my write? | A thread keeps reading a stale value from its core's cache or a register |
| **Ordering** | Do others see my writes in the order I made them? | The compiler and CPU may reorder independent instructions |

Visibility and ordering problems exist because of the hardware from [Chapter 2](../02-cpu-cache/README.md): each core has its own caches, and both compilers and CPUs reorder instructions to go faster. A language's **memory model** defines which operations create a **happens-before** relationship — locks, `@Volatile` / `volatile` fields, atomics, and starting or joining threads. Without one, there's no guarantee another thread ever sees your write.

> **Simplified model:** `@Volatile` gives visibility and ordering for a single variable, but **not** atomicity. `@Volatile var count` still loses updates with `count++`.

### Tools for Safe Concurrency

The safest shared mutable state is the kind you don't have:

| Approach | Idea | Examples |
| -------- | ---- | -------- |
| **Immutability** | Share values that never change | `data class` with `val`, Swift structs ([Ch. 06](../06-references/README.md)) |
| **Confinement** | Only one thread (or actor) ever touches the state | Main-thread-only UI state; a single-threaded dispatcher; Swift actors |
| **Message passing** | Send data between tasks instead of sharing it | Kotlin `Channel` and `Flow`, Dart isolate messages |
| **Atomics** | Hardware-supported single-variable updates | `AtomicInteger`, `AtomicReference`, `MutableStateFlow.update` |
| **Locks / mutexes** | Only one task at a time in a critical section | `synchronized`, `ReentrantLock`, coroutine `Mutex` |

<!-- diagram: diagrams/07-sync-tools.mmd -->
```mermaid
flowchart TB
    Q{"Shared mutable state?"}

    subgraph Avoid["First choice · avoid sharing it"]
        direction TB
        A1["Immutability — share values that never change"]
        A2["Confinement — one thread or actor owns it"]
        A3["Message passing — channels, flows, actors"]
        A1 ~~~ A2 ~~~ A3
    end

    subgraph Share["If you must share it"]
        direction TB
        B1["Atomics — single-variable updates"]
        B2["Locks / Mutex — multi-step critical sections"]
        B1 ~~~ B2
    end

    Q --> Avoid
    Avoid --> Share
```

### What Goes Wrong with Locks

| Problem | What happens |
| ------- | ------------ |
| **Deadlock** | Two tasks each hold a lock the other needs; both wait forever |
| **Livelock** | Tasks keep reacting to each other and make no progress |
| **Starvation** | A task never gets the lock because others keep taking it |
| **Contention** | Many tasks queue for the same lock, so the work becomes effectively serial |

A deadlock needs four conditions at once (Coffman et al., 1971): mutual exclusion, hold-and-wait, no preemption, and a circular wait. Breaking any one prevents it. The most practical rule is to **always acquire locks in the same order** — or never hold more than one.

<!-- diagram: diagrams/08-deadlock.mmd -->
```mermaid
flowchart TB
    A["Task A holds walletLock"] -->|"waits for"| LB["ledgerLock"]
    B["Task B holds ledgerLock"] -->|"waits for"| LA["walletLock"]
    LB -.->|"held by"| B
    LA -.->|"held by"| A
    A -.- Fix["Fix: always take locks in the same order,<br/>or hold only one lock at a time"]
```

---

## 5. Concurrency Representation

### Why `count++` Isn't One Step

`count++` compiles to roughly three machine-level operations:

```
1. load  r1 ← count      // read from memory into a register
2. add   r1 ← r1 + 1     // increment in the register
3. store count ← r1      // write back
```

The scheduler can switch threads between any two of these. Two threads interleaving them can produce this:

| Time | Thread A | Thread B | `count` |
| ---: | -------- | -------- | ------: |
| 1 | load → 41 | | 41 |
| 2 | | load → 41 | 41 |
| 3 | add → 42 | | 41 |
| 4 | | add → 42 | 41 |
| 5 | store 42 | | 42 |
| 6 | | store 42 | **42** (expected 43) |

<!-- diagram: diagrams/05-lost-update.mmd -->
```mermaid
sequenceDiagram
    participant A as Thread A
    participant M as count (memory)
    participant B as Thread B

    Note over M: count = 41
    A->>M: read → 41
    B->>M: read → 41
    A->>A: 41 + 1 = 42
    B->>B: 41 + 1 = 42
    A->>M: write 42
    B->>M: write 42
    Note over M: count = 42, expected 43
```

### How Atomics Work: Compare-and-Set

CPUs provide an instruction that updates a memory location **only if it still holds an expected value**, as one indivisible step. Atomic classes build on it:

```kotlin
val count = AtomicInteger(0)

fun increment() {
    while (true) {
        val current = count.get()
        if (count.compareAndSet(current, current + 1)) return   // retry if another thread won
    }
}
// AtomicInteger.incrementAndGet() does exactly this for you.
```

If another thread changed the value between the read and the write, `compareAndSet` fails and the loop retries with the new value. No update is ever lost, and no thread ever blocks.

<!-- diagram: diagrams/09-cas-loop.mmd -->
```mermaid
flowchart TB
    R["Read current value · 41"] --> C["Compute new value · 42"]
    C --> CAS{"compareAndSet(41, 42)<br/>is it still 41?"}
    CAS -->|"yes"| Done["Written atomically"]
    CAS -->|"no · another thread changed it"| R
```

### Happens-Before in Practice

| Action in thread A | …happens before… | Action in thread B |
| ------------------ | ---------------- | ------------------ |
| Releasing a lock | | Later acquiring the same lock |
| Writing a `@Volatile` field | | Later reading that field |
| Setting an atomic value | | Later reading that atomic |
| Starting a thread or coroutine | | Code in the new thread or coroutine |
| Code in a thread or coroutine | | Code after `join()` / `await()` on it |

If no row connects a write to a read, the read may not see the write.

---

## 6. Step-by-Step Execution

Let's trace and fix the double-payment bug.

**Step 1:** The user taps Pay. Coroutine 1 launches on `Dispatchers.Default` (a pool of threads, one per core).

**Step 2:** 80 ms later they tap again. Coroutine 2 launches on another thread in the pool.

**Step 3:** Coroutine 1 reads `paymentInProgress` → `false`.

**Step 4:** Before coroutine 1 writes `true`, coroutine 2 — running in parallel on another core — also reads `false`. (Even without exact simultaneity, a plain field gives no visibility guarantee between threads.)

**Step 5:** Both set the flag to `true` and both call `pay(order)`. The customer is charged twice.

<!-- diagram: diagrams/06-check-then-act.mmd -->
```mermaid
sequenceDiagram
    participant T1 as Tap 1
    participant F as inProgress
    participant T2 as Tap 2

    T1->>F: check → false
    T2->>F: check → false
    T1->>F: set true · start payment
    T2->>F: set true · start payment
    Note over T1,T2: Two payments for one order
```

### Fix 1: Make Check-and-Set Atomic

```kotlin
private val paymentInProgress = AtomicBoolean(false)

fun onPayTapped() = scope.launch(Dispatchers.Default) {
    if (paymentInProgress.compareAndSet(false, true)) {   // only one caller can flip false → true
        try {
            pay(order)
        } finally {
            paymentInProgress.set(false)
        }
    }
}
```

**Step 6:** Coroutine 1's `compareAndSet(false, true)` succeeds. Coroutine 2's fails, because the value is no longer `false`, so it skips the payment.

### Fix 2: Confine the State to One Thread

```kotlin
// UI events arrive on the main thread; keep the flag there and only move the network call off it.
private var paymentInProgress = false        // touched only on Dispatchers.Main

fun onPayTapped() {
    if (paymentInProgress) return
    paymentInProgress = true
    viewModelScope.launch {                  // viewModelScope runs on Dispatchers.Main
        try {
            withContext(Dispatchers.IO) { api.pay(order) }
        } finally {
            paymentInProgress = false        // back on Main
        }
    }
}
```

Both fixes prevent the race on the device. A payment system still needs a **server-side idempotency key** (the same key on every retry of one order), because a second payment can also come from a retry after a timeout, or from another device.

### Fix the Lost Update

```kotlin
private val successCount = AtomicInteger(0)
fun onPaymentSucceeded() { successCount.incrementAndGet() }
```

---

## 7. Time Complexity

### What Synchronization Costs

| Operation | Approximate cost |
| --------- | ---------------: |
| Plain field read or write | ~1 ns |
| Uncontended atomic or lock | ~10–50 ns |
| Contended lock (another thread holds it) | Microseconds — the waiting thread may be parked and woken by the OS |
| Thread context switch | ~1–10 µs |
| Creating a thread | Tens of microseconds or more |
| Launching a coroutine | Comparable to allocating a small object |

> **Real hardware caveat:** These are rough orders of magnitude. Contention is the real cost: an uncontended lock is cheap, but a lock many threads want turns parallel code into serial code — and cache lines bouncing between cores add more ([Ch. 02 – false sharing](../02-cpu-cache/README.md#16-fintech-example)).

### Amdahl's Law: The Limit of Parallelism

If a fraction **p** of a task can run in parallel and the rest is serial, the best speedup on **n** cores is:

```
speedup = 1 / ((1 − p) + p / n)
```

For a task that is 90% parallelizable:

| Cores | Speedup |
| ----: | ------: |
| 2 | 1.8× |
| 4 | 3.1× |
| 8 | 4.7× |
| Unlimited | 10× maximum |

The serial 10% — including time spent waiting for locks — caps the gain. That's why reducing shared, locked state matters more than adding threads.

<!-- diagram: diagrams/10-amdahl.mmd -->
```mermaid
flowchart TB
    T["Task: 90% parallelizable · 10% serial"]
    T --> C2["2 cores → 1.8×"]
    T --> C4["4 cores → 3.1×"]
    T --> C8["8 cores → 4.7×"]
    T --> Inf["Unlimited cores → at most 10×"]
```

### Concurrency Doesn't Change Big O

Running work on several cores divides the wall-clock time by at most the number of cores — a constant factor. An O(n²) algorithm on eight cores is still O(n²) ([Ch. 04](../04-big-o/README.md)). Fix the algorithm first, then parallelize.

---

## 8. Space Complexity

| Unit | Memory cost |
| ---- | ----------- |
| Thread | Its own stack (~0.5–1 MB reserved), plus kernel bookkeeping |
| Suspended coroutine | A continuation object holding its live locals — usually bytes to a few KB |
| Queued work | Every pending task, message, or event in a queue |

### Sizing Thread Pools

| Work type | Good pool size | Kotlin default |
| --------- | -------------- | -------------- |
| CPU-bound (parsing, image processing, sorting) | About the number of cores — more threads just compete | `Dispatchers.Default`: one thread per core (minimum 2) |
| I/O-bound (network, disk) | More than the cores, because threads mostly wait | `Dispatchers.IO`: up to 64 threads (or more on many-core devices) |

### Unbounded Queues Are Unbounded Memory

If tasks are produced faster than they're processed, a queue grows without limit — an O(n) memory leak driven by load. Bound concurrency (`Semaphore`, `limitedParallelism`) and bound queues (`Channel(capacity)`), and decide what happens when they're full: wait, drop the oldest, or reject. This is called **backpressure**.

---

## 9. Advantages and Risks

**Benefits:**

* A responsive UI while slow work happens in the background.
* Faster results by using several cores for CPU-heavy work.
* Efficient waiting: thousands of network calls in flight with a few threads.
* Better battery use when work finishes sooner and cores return to idle.

**Risks:**

* **Race conditions** — lost updates, check-then-act bugs, stale reads.
* **Deadlocks** — locks acquired in inconsistent order.
* **Main-thread blocking** — jank, ANRs, watchdog terminations.
* **Leaked work** — background tasks that outlive their screen and touch destroyed UI.
* **Heisenbugs** — timing-dependent failures that disappear under a debugger or with extra logging.
* **Over-parallelizing** — more threads than cores for CPU-bound work, which adds switching and contention.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
class DashboardRepository(private val api: EduApi) {

    /** Runs three requests in parallel; if one fails, the others are cancelled. */
    suspend fun load(studentId: String): Dashboard = coroutineScope {
        val profile = async { api.profile(studentId) }
        val attendance = async { api.attendance(studentId) }
        val assignments = async { api.assignments(studentId) }
        Dashboard(profile.await(), attendance.await(), assignments.await())
    }
}

class SyncStats {
    private val mutex = Mutex()
    private val failedIds = mutableListOf<String>()      // guarded by mutex

    /** Mutex suspends instead of blocking a thread, so it's safe inside coroutines. */
    suspend fun recordFailure(id: String) = mutex.withLock { failedIds += id }

    suspend fun snapshot(): List<String> = mutex.withLock { failedIds.toList() }
}
```

What happens internally:

* `coroutineScope` creates a scope that waits for all its children. Each `async` starts a child coroutine. If any child throws, the scope cancels the other children and rethrows — this is **structured concurrency**.
* `Mutex.withLock` makes the list updates atomic. Unlike `synchronized`, waiting for a `Mutex` **suspends** the coroutine, so the thread can run other coroutines meanwhile.
* `snapshot()` returns a copy, so callers never see the list while it's being modified ([Ch. 06](../06-references/README.md#5-reference-representation)).

<!-- diagram: diagrams/11-structured-concurrency.mmd -->
```mermaid
flowchart TB
    Scope["viewModelScope<br/>cancelled when the screen goes away"]
    Scope --> Load["loadDashboard()"]
    Load --> A["async: profile"]
    Load --> B["async: attendance"]
    Load --> C["async: assignments"]
    A -.- E["If one child fails, siblings are cancelled<br/>and the error reaches the parent"]
```

| Need | Kotlin tool |
| ---- | ----------- |
| Single counter or flag | `AtomicInteger`, `AtomicBoolean` |
| Replace immutable state atomically | `MutableStateFlow.update { it.copy(...) }` |
| Multi-step critical section in coroutines | `Mutex` |
| Limit parallel work | `Semaphore(n)`, `Dispatchers.IO.limitedParallelism(n)` |
| Pass data between coroutines | `Channel`, `Flow` |

---

## 11. Dart Example

Dart runs each **isolate** on a single thread with an **event loop**. There are no data races between threads inside an isolate — but there are still **race conditions**, because other code runs at every `await`.

```dart
class CheckoutController {
  bool _submitting = false;

  /// Guarded: the flag is set before the first await, so a second tap sees it.
  Future<void> submit(Order order) async {
    if (_submitting) return;
    _submitting = true;
    try {
      await api.pay(order);     // other events (like a second tap) run while this waits
    } finally {
      _submitting = false;
    }
  }
}
```

* Code between two `await`s runs without interruption. Code that **spans** an `await` doesn't — the state you checked before the `await` may have changed after it.
* Setting `_submitting = true` **before** the first `await` makes check-and-set effectively atomic within the isolate.
* `Future.wait([a(), b()])` runs async operations concurrently (useful for I/O), but on one thread. CPU-heavy work needs another isolate: `await Isolate.run(() => parseLargeJson(text))`.

<!-- diagram: diagrams/12-dart-await-interleaving.mmd -->
```mermaid
sequenceDiagram
    participant A as submit() call 1
    participant L as Event loop
    participant B as submit() call 2

    A->>A: check: not submitting
    A->>L: await api.pay()
    L->>B: run next event
    B->>B: check: still not submitting
    B->>L: await api.pay()
    Note over A,B: Single-threaded, yet two payments
```

---

## 12. Android Example

```kotlin
class ReportViewModel(private val repo: ReportRepository) : ViewModel() {

    private val _state = MutableStateFlow<ReportState>(ReportState.Loading)
    val state: StateFlow<ReportState> = _state.asStateFlow()

    fun load(classId: String) {
        viewModelScope.launch {                                   // runs on Dispatchers.Main
            val report = withContext(Dispatchers.IO) {            // network + disk off the main thread
                repo.fetchAndCache(classId)
            }
            val summary = withContext(Dispatchers.Default) {      // CPU work on the computation pool
                report.summarize()
            }
            _state.value = ReportState.Ready(summary)             // back on Main
        }
    }
}
```

* `viewModelScope` cancels all its coroutines when the ViewModel is cleared, so results never arrive at a destroyed screen.
* An **ANR** ("Application Not Responding") is reported when the main thread doesn't respond to an input event within about 5 seconds. **StrictMode** flags disk and network access on the main thread during development.
* Work that must finish even if the user leaves the app — uploading attendance, syncing payments — belongs in **WorkManager**, not a screen's coroutine scope.
* Room runs queries off the main thread when used with `suspend` functions or `Flow`, and `withTransaction` makes multi-step database updates atomic.

---

## 13. Flutter Example

```dart
class _ReportScreenState extends State<ReportScreen> {
  ReportSummary? _summary;

  Future<void> _load() async {
    final json = await api.fetchReport(widget.classId);            // I/O: async on the main isolate
    final summary = await Isolate.run(() => summarize(json));      // CPU: separate isolate
    if (!mounted) return;                                          // the screen may be gone by now
    setState(() => _summary = summary);
  }

  @override
  Widget build(BuildContext context) =>
      _summary == null ? const CircularProgressIndicator() : SummaryView(_summary!);
}
```

* The UI runs on the main isolate. Heavy synchronous work there blocks frame rendering — use `Isolate.run` (or `compute`) for CPU-bound tasks.
* After any `await`, the widget may have been disposed. Checking `mounted` before `setState` avoids errors and wasted work.
* `Future.wait` runs independent requests concurrently and fails fast if one throws.

---

## 14. iOS Example

Swift's concurrency model is built to prevent data races at compile time.

```swift
actor PaymentLedger {
    private var processed: Set<String> = []

    /// Returns false if this payment ID was already recorded. Calls run one at a time.
    func record(_ paymentID: String) -> Bool {
        processed.insert(paymentID).inserted
    }
}

@MainActor
final class CheckoutModel: ObservableObject {
    @Published private(set) var status = "Idle"
    private let ledger = PaymentLedger()

    func pay(id: String) async {
        guard await ledger.record(id) else { return }        // duplicate tap → ignored
        status = "Processing"                                 // on the main actor
        let ok = await PaymentAPI.shared.charge(id: id)       // suspends; the UI stays responsive
        status = ok ? "Paid" : "Failed"
    }
}
```

<!-- diagram: diagrams/13-swift-actor.mmd -->
```mermaid
flowchart TB
    T1["Task 1: await ledger.record(p1)"] --> Box
    T2["Task 2: await ledger.record(p2)"] --> Box
    subgraph Box["actor PaymentLedger"]
        direction TB
        Q["Calls run one at a time"] --> S["Private state<br/>no data races"]
    end
    Box -.- Note["Re-entrancy: state can change across an await inside the actor"]
```

* An **actor** protects its state by running only one call at a time. Code outside must `await` to call it.
* `@MainActor` confines a type to the main thread, so UI state is only ever touched there.
* `Sendable` marks types that are safe to pass between concurrent tasks. The compiler checks it, and Swift 6's strict concurrency checking turns data races into compile errors.
* **Actor re-entrancy:** when an actor method `await`s, other calls can run before it resumes. State checked before an `await` inside an actor may have changed after it — the same lesson as in Dart.
* For older code, Grand Central Dispatch (`DispatchQueue`) provides serial queues for confinement. The **Thread Sanitizer** in Xcode detects data races at runtime.

---

## 15. React Native Example

Your JavaScript runs on a single **JS thread** with an event loop, separate from the native UI thread. As in Dart, there are no data races in your JS — but async operations can complete **in any order**.

```tsx
function StudentSearch() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Student[]>([]);

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`${API}/students?q=${encodeURIComponent(query)}`, {
          signal: controller.signal,
        });
        setResults(await res.json());
      } catch {
        // aborted because a newer query started, or a network error
      }
    }, 250);                                       // debounce typing

    return () => {                                 // a new query cancels the previous request
      clearTimeout(timer);
      controller.abort();
    };
  }, [query]);

  return <SearchList query={query} onChange={setQuery} results={results} />;
}
```

* Without cancellation, a slow response for "ra" can arrive after the fast response for "rahul" and overwrite it.
* Aborting the previous request — or tagging each request with an ID and ignoring stale responses — makes the latest query win.
* Heavy computation on the JS thread blocks every JS-driven interaction. Move it to native code, or use animation libraries that run on the UI thread.

<!-- diagram: diagrams/14-stale-response.mmd -->
```mermaid
sequenceDiagram
    participant UI as Search box
    participant API as Server

    UI->>API: search "ra"
    UI->>API: search "rahul"
    API-->>UI: results for "rahul" (fast)
    API-->>UI: results for "ra" (slow)
    Note over UI: Screen shows "ra" results for the query "rahul"
```

---

## 16. FinTech Example

### Preventing Double Charges

Double charges need defense at every layer:

| Layer | Defense |
| ----- | ------- |
| UI | Disable the Pay button while a payment is in flight |
| Client logic | Atomic check-and-set or main-thread confinement for the "in progress" flag |
| Network | The same **idempotency key** on every retry of one order |
| Server | Reject a second payment with a key it has already processed |

### Token Refresh Stampede

When an access token expires, several requests can get `401 Unauthorized` at the same moment. If each one refreshes the token independently, the server sees a burst of refresh calls — and with rotating refresh tokens, each refresh can invalidate the token another request just used, logging the user out.

```kotlin
class TokenManager(private val auth: AuthApi, private val store: TokenStore) {
    private val mutex = Mutex()

    /** Refreshes at most once for a given expired token; concurrent callers reuse the result. */
    suspend fun refreshIfNeeded(expiredToken: String): String = mutex.withLock {
        val current = store.accessToken
        if (current != expiredToken) return@withLock current   // another caller already refreshed
        val fresh = auth.refresh(store.refreshToken)
        store.save(fresh)
        fresh.accessToken
    }
}
```

The first caller refreshes. Callers waiting on the mutex see that the token has already changed and reuse it. This "check inside the lock" pattern is how single-flight operations are built.

### Atomic State Transitions

Payment state changes — pending → success, pending → cancelled — must be atomic and must never overwrite a final state. `MutableStateFlow.update` with an immutable data class does both ([Ch. 06](../06-references/README.md#16-fintech-example)).

---

## 17. EdTech Example

| EduVerse situation | Concurrency design |
| ------------------ | ------------------ |
| Background sync while the teacher edits | One writer per record; sync merges by version or timestamp inside a Room transaction |
| Downloading 30 lesson videos | Coroutines limited to 3–4 in parallel with a `Semaphore`, so the network and disk aren't overwhelmed |
| Quiz timer | Tick on the main thread (cheap); save answers on `Dispatchers.IO` |
| Attendance upload after class | WorkManager with network constraints, so it completes even if the app is closed |
| Leaving a screen mid-load | `viewModelScope` / `lifecycleScope` cancels the work automatically |

```kotlin
suspend fun downloadAll(lessons: List<Lesson>, maxParallel: Int = 3) = coroutineScope {
    val permits = Semaphore(maxParallel)
    lessons.map { lesson ->
        async(Dispatchers.IO) { permits.withPermit { downloader.download(lesson) } }
    }.awaitAll()
}
```

---

## 18. AI Example

* **Never run inference on the main thread.** Generating even one token can take tens of milliseconds — several frames.
* **Inference runtimes are usually not thread-safe.** A TensorFlow Lite `Interpreter`, for example, must not be used from several threads at once. Confine each session to one worker (a single-threaded dispatcher or an actor), or guard it with a mutex.
* **Stream tokens to the UI** through a `Flow` or channel as they're generated, instead of waiting for the full answer.
* **Cancel when the user leaves.** A cancelled coroutine should stop generating; otherwise the device keeps burning battery for an answer nobody will read.
* **Don't oversubscribe cores.** Runtimes use their own worker threads for matrix math. Running two inferences in parallel, each wanting every core, makes both slower.

```kotlin
/** Assumes: suspend fun generate(prompt: String, onToken: suspend (String) -> Unit) */
class TutorSession(private val model: OnDeviceModel) {
    private val inferenceThread = Dispatchers.Default.limitedParallelism(1)   // confinement

    fun answer(prompt: String): Flow<String> = flow {
        model.generate(prompt) { token -> emit(token) }    // suspends between tokens; honors cancellation
    }.flowOn(inferenceThread)
}
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a photo app that generates thumbnails for thousands of images, you would cap parallel decoding at the number of cores and cancel work for photos scrolled off screen. |
| **Stripe** | If designing a mobile payments SDK, you would make payment state transitions atomic and require an idempotency key for every payment attempt. |
| **Adyen** | If designing a terminal app that receives card-reader, network, and UI events at once, you would confine payment state to a single actor or thread. |
| **Razorpay** | If designing token handling for an SDK used by many concurrent requests, you would refresh tokens with a single-flight mutex. |
| **PhonePe** | If designing a payments home screen that loads balances, offers, and history, you would load them in parallel under one structured scope that's cancelled on exit. |
| **Physics Wallah** | If designing offline lecture downloads, you would limit parallel downloads and run them in WorkManager so they survive the app closing. |
| **Teachmint** | If designing live-class attendance that syncs while the teacher edits, you would make sync and edits go through one writer with versioned records. |

---

## 20. Architecture Insight

A Staff Engineer's first goal is **not** to choose the right lock. It's to design so that few things need locking at all.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Simplicity vs throughput | Confine state to one thread or actor | Fine-grained locks for parallel access |
| Sharing vs messaging | Shared mutable objects with locks | Immutable messages through channels or flows |
| Freedom vs control | Fire-and-forget threads | Structured concurrency with scopes and cancellation |
| Speed vs safety | Lock-free algorithms | Plain locks that are easy to reason about |

How experienced teams apply this:

* **Immutable data and single writers by default.** Shared mutable state is the exception, encapsulated behind one owner.
* **Structured concurrency everywhere.** Every coroutine or task belongs to a scope with a clear lifetime and cancellation.
* **Main thread for UI only.** Enforce it with StrictMode, Main Thread Checker, and lint.
* **Bounded concurrency.** Limit parallelism and queue sizes, and define what happens under overload.
* **Test for races.** Thread Sanitizer on iOS, stress tests that run operations from many coroutines, `kotlinx-coroutines-test` for deterministic scheduling, and tools such as Lincheck for concurrent data structures.

Experienced engineers ask:

> "Which threads can touch this state — and if the answer is more than one, why?"

---

## 21. Design Decision Lab

**Scenario:** The PayFlow SDK's access token expires every 15 minutes. When the app returns from the background, five API calls fire at once, and all five get `401 Unauthorized`. The current code refreshes the token inside each failing request. Users report being logged out after unlocking their phones.

**Should the team:**

* **Option A** — Keep refreshing per request, but add retries if a refresh fails?
* **Option B** — Route all refreshes through a single-flight `TokenManager`: a `Mutex`, a check for "already refreshed?" inside the lock, and every waiting request reusing the one new token?

<!-- diagram: diagrams/15-token-refresh-decision.mmd -->
```mermaid
flowchart TB
    S["5 requests get 401 at the same time"] --> D{"Who refreshes?"}
    D -->|"Option A"| A["Every request refreshes"]
    D -->|"Option B"| B["One refresh behind a Mutex<br/>others wait, then reuse the new token"]
    A --> AR["5 refresh calls · tokens overwrite each other<br/>refresh tokens may be invalidated → logout"]
    B --> BR["1 refresh call · all 5 retry with one token"]
```

**Discussion:** Option A sends five refresh calls at once. With rotating refresh tokens, the first refresh invalidates the refresh token the other four are using; they fail, and retrying with an invalid token doesn't help — the user is logged out. Even without rotation, five tokens overwrite each other in storage, and the race decides which one sticks.

Option B makes the refresh a critical section. The first request refreshes; the other four wait on the mutex, see that the token has already changed, and retry with it. One network call, one consistent token, no logout.

Production SDKs choose **Option B**. The general pattern — **single-flight with a re-check inside the lock** — applies to any expensive operation that many concurrent callers might trigger: token refresh, config fetch, or loading a model.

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

* Concurrency is overlapping tasks; parallelism is tasks running at the same instant on different cores.
* Processes isolate memory; threads share a heap; coroutines are lightweight tasks that switch only at suspension points.
* The main thread handles input and drawing; blocking it causes jank, ANRs, and watchdog terminations.
* Race conditions come from read-modify-write and check-then-act on shared state.
* Synchronization provides atomicity, visibility, and ordering; `@Volatile` gives visibility but not atomicity.
* Prefer immutability, confinement, and message passing; use atomics and locks where sharing is unavoidable.
* Lock problems include deadlock, contention, and starvation; Amdahl's law limits parallel speedup.
* Single-threaded event loops (Dart, JavaScript) still have race conditions across `await`; Swift actors prevent data races but are re-entrant at `await`.

**Next chapters:** [References](../06-references/README.md) · [Arrays](../../02-data-structures/01-arrays/README.md) · [Memory Fundamentals](../01-memory-fundamentals/README.md)

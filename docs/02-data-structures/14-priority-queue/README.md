# Chapter 21 – Priority Queue

> **Volume 2 – Data Structures**
>
> *"Fair isn't always first come, first served."*

---

## 1. Introduction

A student on a slow connection opens EduVerse's offline section and queues downloads: tomorrow's chemistry lesson, then the next physics lesson, then — after tapping play — the lesson they want to watch **right now**.

A [queue](../07-queue/README.md) serves requests in arrival order, so the lesson the student is waiting for downloads last. What the student needs is for the **most urgent** request to go first, whenever it arrived.

That's a **priority queue**: every item has a priority, and removing an item always returns the most urgent one. Items with equal priority are typically served in arrival order. It's an **abstract data type** — defined by what it does — and it's almost always implemented with the binary [heap](../13-heap/README.md) from Chapter 20.

Priority queues schedule work everywhere: OS threads, download managers, image loaders, retry timers, Flutter's task scheduler, iOS operation queues, Dijkstra's shortest-path algorithm, and the request schedulers in front of AI models. This chapter is about using them well — tie-breaking, changing priorities, cancellation, starvation, and timer queues.

<!-- diagram: diagrams/01-download-priority.mmd -->
```mermaid
flowchart TB
    R["requests in order:<br/>L5 later · L2 next · L3 watching now"] --> F
    R --> P
    subgraph F["FIFO queue"]
        F1["L5 → L2 → L3"] --> F2["student waits<br/>for L3"]
    end
    subgraph P["Priority queue"]
        P1["L3 → L2 → L5"] --> P2["current lesson<br/>starts first"]
    end
    F ~~~ P
```

### Learning Objectives

After completing this chapter, you will be able to:

* Define the priority queue ADT and compare its possible implementations.
* Make equal priorities come out in arrival order with sequence numbers.
* Cancel items and change priorities with lazy deletion or an indexed heap.
* Prevent starvation with aging.
* Implement timer queues for retries and reminders.
* Use the priority mechanisms of Android, Flutter, iOS, and React Native, and avoid their pitfalls.

---

## 2. Why Was the Priority Queue Invented?

### The Problem: Not All Work Is Equal

Early time-sharing operating systems had to decide which of many waiting programs should run next. Interactive users typing at terminals needed fast responses; long batch jobs could wait. A plain FIFO queue made everyone wait equally.

### The Idea: Serve by Urgency

A priority queue attaches a priority to each item and always serves the most urgent. Operating system schedulers, discrete-event simulations (process the earliest event next), and graph algorithms all needed one. Edsger Dijkstra's 1959 shortest-path algorithm repeatedly takes the closest unvisited node — a priority queue operation — and the binary heap (1964) made it efficient.

### Abstract Type vs Data Structure

| Concept | What it is |
| ------- | ---------- |
| Priority queue | **Abstract data type**: insert, peek, poll the most urgent |
| Binary heap | **Data structure** that implements it efficiently |

Kotlin's `PriorityQueue` is named after the abstract type and implemented as a heap.

> **Clarification:** "Priority" can mean smaller-is-more-urgent (priority 0 first, earliest deadline first) or larger-is-more-urgent (highest risk score first). Pick one convention per system and document it.

---

## 3. Problem Statement

> **How can a system always process its most urgent pending work next, fairly among equals, while work keeps arriving, changing priority, and being cancelled?**

### EduVerse

The download manager (watching now > next lesson > later); AI tutor requests (a student waiting > background summaries); notifications (class starting > weekly digest).

### PayFlow

Retries scheduled by next attempt time; fraud reviews ordered by risk score; payout processing with urgent payouts first.

### Engineering Challenge

| Application     | Priority queue of | Most urgent = |
| --------------- | ----------------- | ------------- |
| Messaging App | Outgoing media uploads | Message the user is viewing |
| Video Streaming | Segment downloads | Segment about to play |
| FinTech App | Payment retries | Earliest due time |
| EdTech App | Lesson downloads | Lesson being watched |
| AI Assistant | Inference requests | Interactive, user-visible requests |

Engineers must decide:

* What defines priority, and which direction is "urgent"?
* How are ties broken?
* Can priorities change or items be cancelled while queued?
* How is low-priority work protected from waiting forever?

---

## 4. Internal Working

### The Operations

| Operation | Meaning | Heap cost |
| --------- | ------- | --------: |
| `insert(item, priority)` | Add an item | O(log n) |
| `peek()` | Return the most urgent item | O(1) |
| `poll()` | Remove and return the most urgent item | O(log n) |
| `size` / `isEmpty` | Check contents | O(1) |
| `remove(item)` | Remove a specific item | O(n) (search) |
| `changePriority(item, p)` | Update priority | O(n), or O(log n) indexed |

<!-- diagram: diagrams/02-adt.mmd -->
```mermaid
flowchart TB
    I["insert(item, priority)"] --> PQ["Priority queue"]
    PQ --> Pk["peek → most urgent"]
    PQ --> Po["poll → remove most urgent"]
    PQ --> Impl["usually a binary heap<br/>O(log n) insert and poll"]
```

### Choosing an Implementation

<!-- diagram: diagrams/03-implementations.mmd -->
```mermaid
flowchart TB
    PQ["Priority queue"] --> U["unsorted array<br/>insert O(1) · poll O(n)"]
    PQ --> S["sorted array<br/>insert O(n) · poll O(1)"]
    U ~~~ H["binary heap<br/>insert O(log n)<br/>poll O(log n)"]
    S ~~~ T["balanced tree<br/>all O(log n)<br/>removal by key"]
    PQ --> H
    PQ --> T
```

A heap balances insert and poll at O(log n) each. A sorted array is fine when the queue is tiny or built once; a balanced tree ([TreeSet](../12-treeset/README.md)) helps when items are frequently removed by key.

### Ties: Heaps Aren't Stable

A binary heap doesn't preserve the order in which equal-priority items arrived. Two downloads at the same priority may come out in either order. Fix it by attaching an increasing **sequence number** at insertion and comparing `(priority, sequence)`.

<!-- diagram: diagrams/04-fifo-tiebreak.mmd -->
```mermaid
flowchart TB
    A["L2 · priority 1 · seq 2"] --> C["compare priority,<br/>then seq"]
    B["L4 · priority 1 · seq 5"] --> C
    C --> O["L2 before L4<br/>stable order"]
    N["heap alone doesn't<br/>preserve arrival order"] ~~~ C
```

### Cancelling and Changing Priority

Finding an arbitrary item in a heap means scanning the array: O(n). Two standard techniques avoid it:

* **Lazy deletion:** mark the item cancelled (in a set or a flag) and leave it in the heap; when `poll()` returns a cancelled item, discard it and poll again. To change a priority, insert a new entry and mark the old one stale (often with a version number).
* **Indexed priority queue:** keep a map from item to its current array index, updated on every swap. Removal and priority changes find the item in O(1) and sift it in O(log n).

<!-- diagram: diagrams/08-lazy-deletion.mmd -->
```mermaid
flowchart TB
    C["cancel L9"] --> M["mark L9 cancelled<br/>O(1)"]
    M --> H["entry stays in heap"]
    H --> P["poll returns L9"]
    P --> S{"cancelled?"}
    S -->|"yes"| D["discard · poll again"]
    S -->|"no"| R["run it"]
```

<!-- diagram: diagrams/09-decrease-key.mmd -->
```mermaid
flowchart TB
    Map["map: item → heap index"] --> F["find L5 at index 4 · O(1)"]
    F --> U["set priority 2 → 0"]
    U --> S["sift up from index 4<br/>update indexes on each swap"]
    S --> C["O(log n)"]
```

### Starvation and Aging

With strict priorities, a steady stream of urgent items can keep low-priority items waiting indefinitely — **starvation**. **Aging** increases an item's effective priority the longer it waits, so everything is eventually served.

<!-- diagram: diagrams/06-starvation.mmd -->
```mermaid
flowchart TB
    H["high-priority jobs<br/>keep arriving"] --> Q["priority queue"]
    L["low-priority job<br/>queued at 9:00"] --> Q
    Q --> W["always serves high first"]
    W --> S["low job still waiting<br/>at 17:00"]
```

<!-- diagram: diagrams/07-aging.mmd -->
```mermaid
flowchart TB
    J["job enqueued at t₀<br/>base priority 2"] --> E["effective = base − waited / 60 s"]
    E --> T1["after 1 min · 1"]
    T1 --> T2["after 2 min · 0 → competes<br/>with urgent work"]
    T2 --> Served["served"]
```

> **Note:** If effective priority changes over time, stored heap positions become wrong. Practical schemes use a few priority levels with periodic promotion, or compare `base priority + arrival time × rate` — a quantity fixed at insertion — so the heap order never changes while items wait.

---

## 5. Priority Queue Representation

A typical entry:

| Field | Meaning |
| ----- | ------- |
| `priority` | Urgency (smaller = sooner, by convention here) |
| `sequence` | Monotonic counter assigned at insertion — tie-breaker |
| `item` | The work to do (download, retry, request) |
| `version` / `cancelled` | For lazy deletion |

The queue itself is a binary heap of entries, compared by `(priority, sequence)`.

### Platform Support

| Platform | Priority queue | Scheduling priorities |
| -------- | -------------- | --------------------- |
| Kotlin / Android | `PriorityQueue`, `PriorityBlockingQueue` | Thread priorities, WorkManager expedited work |
| Dart / Flutter | `HeapPriorityQueue` (`package:collection`) | `SchedulerBinding.scheduleTask` with `Priority` |
| Swift / iOS | `Heap` (Swift Collections) | `OperationQueue.queuePriority`, QoS classes, `Task(priority:)` |
| JS / React Native | Custom heap | `InteractionManager`, request scheduling in libraries |

---

## 6. Step-by-Step Execution

EduVerse's download scheduler uses priority 0 = watching now, 1 = next lesson, 2 = later, with a sequence number for ties.

```kotlin
import java.util.PriorityQueue

data class Download(val lesson: String, val priority: Int, val seq: Long)

class DownloadScheduler {
    private var nextSeq = 0L
    private val queue = PriorityQueue(compareBy<Download>({ it.priority }, { it.seq }))

    fun enqueue(lesson: String, priority: Int) {
        queue.add(Download(lesson, priority, ++nextSeq))
    }

    fun next(): Download? = queue.poll()
}
```

<!-- diagram: diagrams/05-scheduler-trace.mmd -->
```mermaid
flowchart TB
    In["enqueue L5 p2 · L2 p1 · L9 p2 · L3 p0 · L4 p1"] --> P1["poll → L3 · p0"]
    P1 --> P2["poll → L2 · p1 seq 2"]
    P2 --> P3["poll → L4 · p1 seq 5"]
    P3 --> P4["poll → L5 · p2 seq 1"]
    P4 --> P5["poll → L9 · p2 seq 3"]
```

**Step 1:** `enqueue("L5", 2)` → seq 1. `enqueue("L2", 1)` → seq 2. `enqueue("L9", 2)` → seq 3.

**Step 2:** The student taps play on L3: `enqueue("L3", 0)` → seq 4. It sifts up to the root because priority 0 beats everything.

**Step 3:** `enqueue("L4", 1)` → seq 5.

**Step 4:** `next()` → **L3** (priority 0). The lesson being watched starts downloading first, although it was requested fourth.

**Step 5:** `next()` → **L2** (priority 1, seq 2) — it beats L4 (priority 1, seq 5) on the tie-breaker.

**Step 6:** `next()` → **L4**.

**Step 7:** `next()` → **L5** (priority 2, seq 1), then **L9** (priority 2, seq 3). Among equals, arrival order is preserved.

Each `enqueue` and `next` costs O(log n).

---

## 7. Time Complexity

| Operation | Binary heap | Indexed heap | Sorted array | Balanced tree |
| --------- | ----------: | -----------: | -----------: | ------------: |
| insert | O(log n) | O(log n) | O(n) | O(log n) |
| peek | O(1) | O(1) | O(1) | O(log n) |
| poll | O(log n) | O(log n) | O(1)* | O(log n) |
| remove(item) | O(n) | O(log n) | O(n) | O(log n) |
| change priority | O(n) | O(log n) | O(n) | O(log n) |
| cancel (lazy) | O(1) + cleanup at poll | — | — | — |

\* removing from the urgent end

### Lazy Deletion's Hidden Cost

Cancelled entries stay in the heap until they reach the top, so the heap can hold more entries than live items. If cancellations are frequent, rebuild the heap (O(n) heapify) when stale entries exceed, say, half of it.

### Timer Queues

When priority is a **due time**, a min-heap ordered by due time is a timer queue: peek gives the next deadline, so the system needs one timer for the head rather than one per item, and each fired timer polls everything already due.

<!-- diagram: diagrams/10-timer-queue.mmd -->
```mermaid
flowchart TB
    Q["min-heap by nextAttemptAt"] --> H["peek → due 10:00:04"]
    H --> T["one timer for 10:00:04"]
    T --> Fire["timer fires"]
    Fire --> P["poll all due entries · retry"]
    P --> Re["failures re-inserted<br/>with backoff"]
    Re --> Q
```

### Graph Algorithms

Dijkstra's algorithm with a binary heap runs in O((V + E) log V); the [Graph](../16-graph/README.md) chapter shows it. A* search, Prim's minimum spanning tree, and Huffman coding also center on a priority queue.

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| n entries | O(n) array slots (heap) |
| Indexed heap | O(n) extra for the item → index map |
| Lazy deletion | O(n + stale entries) until cleanup |
| Sequence numbers | One `Long` per entry |

Bound queues that accept work from users or the network, as with any queue: decide whether to reject, drop the lowest priority, or apply backpressure when full ([Queue §8](../07-queue/README.md#8-space-complexity)).

---

## 9. Advantages and Risks

**Advantages:**

* The most urgent work is always next.
* O(log n) insert and poll; O(1) peek.
* One structure for schedulers, timers, and graph search.

**Risks:**

* **Unstable ties** — equal priorities in unpredictable order without sequence numbers.
* **Starvation** — strict priorities can block low-priority work forever.
* **Mutating priorities in place** — corrupts the heap.
* **O(n) removal** — cancellation-heavy workloads need lazy deletion or an indexed heap.
* **Priority inversion** — urgent work waiting on a lock held by low-priority work.
* **Executor pitfalls** — `PriorityBlockingQueue` with `submit()` throws `ClassCastException`.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
import java.util.PriorityQueue

/** Retry queue ordered by due time, with cancellation by lazy deletion. */
class RetryQueue {
    private data class Entry(val dueAt: Long, val seq: Long, val paymentId: String)

    private val heap = PriorityQueue(compareBy<Entry>({ it.dueAt }, { it.seq }))
    private val cancelled = HashSet<String>()
    private var seq = 0L

    fun schedule(paymentId: String, dueAt: Long) {
        cancelled.remove(paymentId)
        heap.add(Entry(dueAt, seq++, paymentId))
    }

    fun cancel(paymentId: String) { cancelled.add(paymentId) }       // O(1)

    /** Returns payment IDs due at or before [now], skipping cancelled ones. */
    fun pollDue(now: Long): List<String> {
        val due = mutableListOf<String>()
        while (heap.isNotEmpty() && heap.peek().dueAt <= now) {
            val e = heap.poll()
            if (!cancelled.remove(e.paymentId)) due += e.paymentId
        }
        return due
    }

    fun nextDueAt(): Long? = heap.peek()?.dueAt                     // set one timer for this
}
```

What happens internally:

* `peek()` exposes the earliest due time, so the caller schedules a single timer.
* `cancel` doesn't search the heap; the stale entry is dropped when it reaches the top.
* Simplification: a payment that is cancelled and then rescheduled before its old entry surfaces would need a version number per entry to tell old from new; production code adds one.

---

## 11. Dart Example

```dart
import 'package:collection/collection.dart';

class TutorRequest {
  TutorRequest(this.text, {required this.interactive, required this.seq});
  final String text;
  final bool interactive;
  final int seq;
}

void main() {
  var seq = 0;
  final queue = HeapPriorityQueue<TutorRequest>((a, b) {
    if (a.interactive != b.interactive) return a.interactive ? -1 : 1;   // interactive first
    return a.seq.compareTo(b.seq);                                        // then arrival order
  });

  queue.add(TutorRequest('Summarize chapter 4', interactive: false, seq: seq++));
  queue.add(TutorRequest('What is a mole?', interactive: true, seq: seq++));
  queue.add(TutorRequest('Index new notes', interactive: false, seq: seq++));

  while (queue.isNotEmpty) {
    print(queue.removeFirst().text);
  }
  // What is a mole?, Summarize chapter 4, Index new notes
}
```

* `HeapPriorityQueue` from `package:collection` is a binary heap ordered by the comparator.
* The on-device model runs one request at a time; a student's question jumps ahead of background work but doesn't interrupt a request already running.

---

## 12. Android Example

```kotlin
import java.util.concurrent.PriorityBlockingQueue
import java.util.concurrent.ThreadPoolExecutor
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicLong

private val seqGen = AtomicLong()

class PriorityTask(val priority: Int, private val block: () -> Unit) :
    Runnable, Comparable<PriorityTask> {
    private val seq = seqGen.getAndIncrement()
    override fun run() = block()
    override fun compareTo(other: PriorityTask): Int =
        compareValuesBy(this, other, { it.priority }, { it.seq })
}

val imageExecutor = ThreadPoolExecutor(
    2, 2, 30, TimeUnit.SECONDS,
    PriorityBlockingQueue<Runnable>(),
)

// Use execute(), not submit(): submit() wraps the task in a FutureTask,
// which isn't Comparable, and the queue throws ClassCastException.
fun loadThumbnail(onScreen: Boolean, load: () -> Unit) =
    imageExecutor.execute(PriorityTask(if (onScreen) 0 else 1, load))
```

* Worker threads take the most urgent task from the `PriorityBlockingQueue`, so on-screen thumbnails load before prefetches.
* With an unbounded queue, the core pool size is the real thread count — tasks queue rather than spawning extra threads.
* Coroutines have no built-in priority dispatcher; a common pattern is a single consumer coroutine draining a `PriorityQueue` guarded by a `Mutex`. Image libraries such as Glide expose a `Priority` setting for the same purpose.

<!-- diagram: diagrams/11-executor.mmd -->
```mermaid
flowchart TB
    T["PriorityTask · Comparable"] -->|"execute()"| Q["PriorityBlockingQueue"]
    Q --> W["worker threads take<br/>most urgent first"]
    T -->|"submit()"| X["wrapped in FutureTask<br/>not Comparable"]
    X --> E["ClassCastException"]
```

---

## 13. Flutter Example

```dart
import 'package:flutter/scheduler.dart';

void warmCaches(List<String> lessonIds) {
  for (final id in lessonIds) {
    // Runs only when no higher-priority work (animations, touches) is pending.
    SchedulerBinding.instance.scheduleTask(
      () => precomputeLayout(id),
      Priority.idle,
      debugLabel: 'warm $id',
    );
  }
}

void precomputeLayout(String id) {
  // Small, bounded piece of work — each task runs on the UI isolate.
}
```

* `SchedulerBinding` keeps a priority queue of tasks and runs them between frames, highest priority first: `Priority.touch` > `Priority.animation` > `Priority.idle`.
* Tasks run on the UI isolate, so each must be short. Heavy work belongs in a background isolate (`Isolate.run`).

---

## 14. iOS Example

```swift
import Foundation

let downloads = OperationQueue()
downloads.maxConcurrentOperationCount = 2

func enqueueDownload(_ lesson: String, watchingNow: Bool) {
    let op = BlockOperation { print("downloading \(lesson)") }
    op.queuePriority = watchingNow ? .veryHigh : .low       // order among ready operations
    op.qualityOfService = watchingNow ? .userInitiated : .utility   // CPU, I/O, energy scheduling
    downloads.addOperation(op)
}
```

* `queuePriority` orders operations that are **ready** to run in the same queue; dependencies still come first.
* `qualityOfService` tells the system how to schedule CPU, I/O, and energy for the work. In Swift concurrency, `Task(priority: .userInitiated)` plays the same role.
* GCD and Swift concurrency mitigate **priority inversion** by temporarily boosting low-priority work that holds something high-priority work is waiting for — one reason to prefer them over hand-rolled locks.

<!-- diagram: diagrams/12-priority-inversion.mmd -->
```mermaid
flowchart TB
    L["low · holds lock"] --> M["medium tasks preempt low"]
    H["high · needs lock"] --> W["waits for low"]
    M --> D["high delayed by medium"]
    W --> D
    D --> Fix["fix: priority inheritance<br/>or avoid shared locks"]
```

---

## 15. React Native Example

```ts
import { Heap } from './Heap';          // the binary heap from Chapter 20

type Job = { priority: number; seq: number; run: () => Promise<void> };

/** Runs at most `limit` jobs at once, most urgent first. */
export class PriorityRunner {
  private heap = new Heap<Job>((a, b) => a.priority < b.priority ||
    (a.priority === b.priority && a.seq < b.seq));
  private active = 0;
  private seq = 0;

  constructor(private limit = 2) {}

  add(priority: number, run: () => Promise<void>): void {
    this.heap.push({ priority, seq: this.seq++, run });
    this.pump();
  }

  private pump(): void {
    while (this.active < this.limit && this.heap.size > 0) {
      const job = this.heap.pop()!;
      this.active++;
      job.run().finally(() => { this.active--; this.pump(); });
    }
  }
}
```

* Jobs wait in a heap; whenever a slot frees up, the most urgent job starts.
* `finally` releases the slot even when a job fails, so the runner never stalls.
* `InteractionManager.runAfterInteractions` is React Native's built-in way to defer low-priority work until animations finish.

---

## 16. FinTech Example

### Retry Scheduling

PayFlow retries failed status checks with exponential backoff and jitter. All pending retries sit in a min-heap by next attempt time; one timer targets the head. Each due entry is retried, and failures are re-inserted with a later due time (Kotlin example).

### Fraud Review

Flagged payments wait for analysts in a priority queue by risk score. Without aging, a medium-risk payment could wait past its review deadline while high-risk cases keep arriving; ordering by deadline (risk sets how short the deadline is) — earliest deadline first — keeps every case within its SLA.

---

## 17. EdTech Example

| EduVerse feature | Priority rule |
| ---------------- | ------------- |
| Lesson downloads | Watching now > next > later, with aging |
| AI tutor requests | Interactive questions > background summaries |
| Notifications | Class starting soon > assignment due > digest |
| Upload retries | Earliest due time (timer queue) |
| Thumbnails | On-screen > prefetch |

---

## 18. AI Example

* **On-device model scheduling.** One model, many requests: the student's question beats background note indexing. Long background jobs are split into chunks so an interactive request waits at most one chunk.
* **Server-side LLM serving.** Request schedulers order work by tier, deadline, and expected length — shortest-job-first reduces average waiting time — while aging prevents long requests from starving.
* **Search.** A* search and best-first decoding expand the most promising state first using a priority queue keyed by estimated cost.
* **Agents.** An agent's pending sub-tasks can be prioritized by value and deadline instead of handled in discovery order.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a map app, you would download the tiles in view before surrounding tiles with a priority queue. |
| **Stripe** | If designing webhook retries, you would keep a timer queue by next attempt and arm a single timer for the head. |
| **Juspay** | If designing payment status polling, you would order checks by due time with jittered backoff. |
| **Razorpay** | If designing a risk-review console, you would order cases by deadline so every case meets its SLA. |
| **PhonePe** | If designing image loading, you would prioritize on-screen merchant logos over prefetches. |
| **Physics Wallah** | If designing offline downloads, you would put the lecture being watched first and age the rest. |
| **Teachmint** | If designing notifications, you would send class-start alerts before digests. |

---

## 20. Architecture Insight

A Staff Engineer treats priority as a **policy**, not a number: it needs a definition, a tie-break, a fairness guarantee, and observability.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Strict priority | Urgent work never waits | Starvation risk |
| Aging / deadlines | Bounded waiting for all | Urgent work occasionally waits |
| Cancellation | Lazy deletion — simple | Indexed heap — exact size, O(log n) updates |
| Preemption | Interrupt running work — responsive | Run to completion — simpler, chunk long jobs |
| Levels | Few levels — understandable | Continuous scores — expressive, harder to reason about |

How experienced teams apply this:

* **Always break ties with a sequence number.**
* **Guarantee progress** with aging or deadlines, and test with a flood of urgent work.
* **Never mutate priority in place**; remove and re-insert, or use lazy deletion.
* **Monitor waiting time per priority level** — the clearest sign of starvation.

Experienced engineers ask:

> "What's the longest any item can wait in this queue — and who decided that?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's download manager prioritizes the lesson being watched (0), the next lesson (1), and everything else (2). Students who binge-watch keep generating priority 0 and 1 downloads, and some report that a course they queued for offline study "never finishes".

**Should the team:**

* **Option A** — Keep strict priority: always download the most urgent item first?
* **Option B** — Add aging: an item's effective priority improves by one level for every few minutes it waits?

<!-- diagram: diagrams/13-aging-decision.mmd -->
```mermaid
flowchart TB
    Start["Download manager<br/>constant stream of urgent items"] --> A
    Start --> B
    subgraph A["Option A — strict priority"]
        A1["urgent always first"] --> A2["background items<br/>may never finish"]
    end
    subgraph B["Option B — priority + aging"]
        B1["urgent usually first"] --> B2["every item finishes<br/>bounded wait"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is simple and keeps the current lesson fast, but it's exactly what causes the bug: while urgent downloads keep arriving, priority 2 items never reach the head. Nothing fails; they just wait forever.

Option B guarantees that every item eventually competes with urgent work, bounding the wait. Implement it without mutating heap entries: compute an ordering key at insertion — for example `basePriority × agingInterval + enqueueTime` — so an item queued long ago can outrank a newer, nominally more urgent one, and the key never changes while it waits. The current lesson still almost always goes first because it arrives with the best base priority.

Production systems choose **Option B** — and verify it by measuring the maximum wait per priority level.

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

* A priority queue always returns the most urgent item; a binary heap implements it with O(log n) insert and poll.
* Heaps aren't stable — break ties with a sequence number.
* Cancel with lazy deletion; change priorities by re-inserting or with an indexed heap.
* Strict priorities can starve low-priority work; aging or deadlines bound waiting.
* A min-heap by due time is a timer queue: one timer for the head.
* Android `PriorityBlockingQueue` needs `execute()`, not `submit()`; Flutter and iOS expose task priorities.
* Monitor waiting time per priority level.

**Next chapters:** [Heap](../13-heap/README.md) · [Trie](../15-trie/README.md) · [Graph](../16-graph/README.md)

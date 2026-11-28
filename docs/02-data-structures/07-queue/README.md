# Chapter 14 – Queue

> **Volume 2 – Data Structures**
>
> *"A queue is a promise: whoever waited longest goes next."*

---

## 1. Introduction

A PayFlow user is on a train with no signal. They pay a tea seller ₹120, a newspaper vendor ₹45, and a taxi driver ₹300. The app can't reach the server, so it stores each payment and shows "will send when online".

When the signal returns, the app must send them **in the order they were made** — the ₹120 first, the ₹300 last. Sending them out of order could confuse balances, receipts, and fraud checks.

The structure that guarantees this is the **queue**: items join at the **back** and leave from the **front**. The first item in is the first item out — **FIFO (first in, first out)**. It's the mirror image of the [stack](../06-stack/README.md), which serves the most recent item first.

Queues are everywhere in mobile systems: offline outboxes, upload and download managers, the main thread's message queue, breadth-first search, rate-limited API calls, and inference requests waiting for an on-device AI model.

<!-- diagram: diagrams/01-offline-outbox.mmd -->
```mermaid
flowchart TB
    subgraph Phone["PayFlow app — offline"]
        P1["Pay ₹120<br/>10:01"] --> Q
        P2["Pay ₹45<br/>10:03"] --> Q
        P3["Pay ₹300<br/>10:07"] --> Q
        Q["Outbox queue<br/>front: ₹120 · back: ₹300"]
    end
    Q -->|"network returns<br/>send front first"| S["Payment server"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Define a queue and its FIFO rule, and implement enqueue, dequeue, and peek.
* Explain why a plain array makes dequeue O(n), and how a ring buffer makes it O(1).
* Implement queues with a ring buffer, a linked list, and two stacks.
* Use bounded queues and backpressure to connect fast producers to slow consumers.
* Use a queue for breadth-first search.
* Recognize the queues inside Android's Looper, Dart's event loop, and Grand Central Dispatch, and design durable offline outboxes.

---

## 2. Why Was the Queue Invented?

### The Problem: Work Arrives Faster Than It Can Be Served

Telephone exchanges, bank tellers, printers, and CPUs share a problem: requests arrive unpredictably, and the server can handle only one (or a few) at a time. Something must hold the waiting requests — and decide who goes next.

### The Idea: Serve in Arrival Order

Serving requests in arrival order is **fair** (nobody waits forever while newer requests jump ahead) and **predictable** (a request's wait depends only on what arrived before it). Agner Krarup Erlang founded queueing theory in 1909 studying the Copenhagen telephone exchange, and early operating systems used FIFO queues to schedule batch jobs and buffer input and output.

### Why a Buffer Helps

A queue also **decouples** the producer of work from its consumer:

* A camera produces frames at 30 per second; an AI model processes 20. A short queue absorbs bursts.
* A user taps "upload" ten times in a second; the network sends one file at a time.
* A server is unreachable; payments wait in an outbox until it returns.

> **Clarification:** "Queue" names both the data structure and many systems built on it — message queues (Kafka, SQS), dispatch queues (GCD), job queues (WorkManager). They all share the FIFO idea, usually with extra guarantees such as persistence or priorities.

---

## 3. Problem Statement

> **How can a program hold pending work and serve it fairly, in the order it arrived, without slowing down as the backlog grows?**

### EduVerse

An assignment upload queue (photos of handwritten answers), a lesson download queue for offline learning, and a queue of AI tutor questions waiting for the on-device model.

### PayFlow

An offline payment outbox, a retry queue for failed webhook deliveries, and a queue of analytics events batched every 30 seconds.

### Engineering Challenge

| Application     | Queue | Must guarantee |
| --------------- | ----- | -------------- |
| Messaging App | Outgoing messages | Order per chat; delivery after restart |
| Video Streaming | Download manager | One or two at a time; resumable |
| FinTech App | Payment outbox | Order, no loss, no duplicates |
| EdTech App | Upload queue | Survives app kill; retries |
| AI Assistant | Inference requests | One model call at a time; cancellable |

Engineers must decide:

* Is the queue in memory or persisted?
* Bounded or unbounded — and what happens when it's full?
* One consumer or several?
* How are failed items retried without blocking the rest?

---

## 4. Internal Working

### The Operations

| Operation | Meaning | Cost (ring buffer) |
| --------- | ------- | -----------------: |
| `enqueue(x)` / `offer` / `add` | Add x at the back | O(1) amortized |
| `dequeue()` / `poll` / `remove` | Remove and return the front | O(1) |
| `peek()` | Return the front without removing it | O(1) |
| `isEmpty()` / `size` | Check contents | O(1) |

<!-- diagram: diagrams/02-fifo.mmd -->
```mermaid
flowchart TB
    In["enqueue D"] --> Back
    subgraph Queue["Queue"]
        direction LR
        Front["A<br/>front"] ~~~ B["B"] ~~~ C["C"] ~~~ Back["back"]
    end
    Front --> Out["dequeue → A"]
```

### The Naive Array Queue Is O(n)

Appending to the end of a dynamic array is cheap, but removing from index 0 shifts every remaining element left by one. With n items queued, each dequeue costs n − 1 moves.

<!-- diagram: diagrams/03-naive-array.mmd -->
```mermaid
flowchart TB
    S1["[A, B, C, D, E]"] -->|"dequeue A"| S2["[_, B, C, D, E]"]
    S2 -->|"shift B, C, D, E<br/>left by one"| S3["[B, C, D, E]"]
    S3 --> N["n − 1 moves<br/>per dequeue → O(n)"]
```

> **Note:** In JavaScript, `array.shift()` on a large array is generally O(n) for the same reason. It's fine for a handful of items, and a trap for a queue of thousands.

### The Ring Buffer: O(1) at Both Ends

A **ring buffer** (circular array) doesn't move elements. It keeps a `head` index (the front) and a `size`. The back slot is `(head + size) % capacity`. Dequeue just advances `head`; enqueue writes to the back slot. Indexes wrap around, reusing slots freed at the front — the circular idea from [Chapter 12](../05-circular-linked-list/README.md#16-fintech-example).

<!-- diagram: diagrams/04-ring-buffer.mmd -->
```mermaid
flowchart TB
    subgraph Ring["capacity 8 · head = 6 · size = 4"]
        direction LR
        s0["0: G"] ~~~ s1["1: H"] ~~~ s2["2: ·"] ~~~ s3["3: ·"]
        s4["4: ·"] ~~~ s5["5: ·"] ~~~ s6["6: E<br/>head"] ~~~ s7["7: F"]
    end
    Ring --> F1["front = items[head] = E"]
    Ring --> F2["back slot = (head + size) % 8 = 2"]
```

When the ring is full, a growable queue allocates an array twice as large and copies the items **in queue order** (front first), resetting `head` to 0. That copy is O(n), but it happens rarely enough that enqueue is O(1) amortized — the same doubling argument as [dynamic arrays](../02-dynamic-arrays/README.md#7-time-complexity).

### The Linked Queue

A singly linked list with both `head` and `tail` references also gives O(1) at both ends: enqueue links a new node after `tail`, dequeue moves `head` forward. It never resizes, but it allocates a node per item.

<!-- diagram: diagrams/06-linked-queue.mmd -->
```mermaid
flowchart TB
    H["head"] --> A["A"] --> B["B"] --> C["C"] --> N["null"]
    T["tail"] --> C
    C -.->|"enqueue D:<br/>tail.next = D; tail = D"| D["D"]
    H -.->|"dequeue:<br/>head = head.next"| B
```

### A Queue from Two Stacks

Push enqueued items onto an **inbox** stack. To dequeue, pop from an **outbox** stack; when the outbox is empty, move every item from the inbox to the outbox, which reverses them into FIFO order. Each item is pushed and popped at most twice, so operations are O(1) amortized. This trick matters in functional languages with immutable lists, and it's a classic interview question.

<!-- diagram: diagrams/07-two-stacks.mmd -->
```mermaid
flowchart TB
    E["enqueue x"] --> In["inbox stack<br/>push"]
    In -->|"only when outbox is empty:<br/>pop all, push to outbox"| Out["outbox stack<br/>reversed order"]
    Out --> D["dequeue = outbox.pop"]
    D --> A["each item moves at most twice<br/>→ amortized O(1)"]
```

---

## 5. Queue Representation

A ring buffer is three fields:

| Field | Meaning |
| ----- | ------- |
| `items` | Fixed-size backing array (capacity C) |
| `head` | Index of the front item |
| `size` | Number of items |

Derived positions:

```
front index = head
back slot   = (head + size) % C        // where the next enqueue writes
i-th item   = items[(head + i) % C]
empty       = size == 0
full        = size == C
```

Storing `size` (rather than separate head and tail indexes) avoids the classic ambiguity where `head == tail` could mean either empty or full.

> **Note:** Kotlin's `ArrayDeque`, Java's `java.util.ArrayDeque`, and Dart's `ListQueue` are all ring buffers internally. Some implementations require a power-of-two capacity so `% C` can be computed with a cheap bit mask, `& (C − 1)`.

---

## 6. Step-by-Step Execution

Let's trace a ring buffer with capacity 4.

<!-- diagram: diagrams/05-ring-trace.mmd -->
```mermaid
flowchart TB
    T1["enqueue A, B, C<br/>[A, B, C, ·] head 0 size 3"] --> T2
    T2["dequeue → A<br/>[·, B, C, ·] head 1 size 2"] --> T3
    T3["enqueue D<br/>[·, B, C, D] head 1 size 3"] --> T4
    T4["enqueue E → slot (1+3)%4 = 0<br/>[E, B, C, D] head 1 size 4"] --> T5
    T5["enqueue F: full<br/>grow to 8, copy in order<br/>[B, C, D, E, F, ·, ·, ·] head 0"]
```

**Step 1:** Start empty: `items = [·, ·, ·, ·]`, `head = 0`, `size = 0`.

**Step 2:** Enqueue A, B, C. Each writes to `(head + size) % 4`: slots 0, 1, 2. Now `[A, B, C, ·]`, `size = 3`.

**Step 3:** Dequeue. Return `items[0]` = A, clear slot 0, set `head = 1`, `size = 2`. Nothing moves.

**Step 4:** Enqueue D at `(1 + 2) % 4 = 3`. Now `[·, B, C, D]`, `size = 3`.

**Step 5:** Enqueue E at `(1 + 3) % 4 = 0` — the index **wraps** to the slot A vacated. Now `[E, B, C, D]`, `head = 1`, `size = 4`. The queue order is B, C, D, E.

**Step 6:** Enqueue F: the ring is full. Allocate capacity 8 and copy in queue order: `[B, C, D, E, ·, ·, ·, ·]`, `head = 0`. Then write F at slot 4.

**Step 7:** Dequeue returns B — the oldest remaining item — confirming FIFO order survived the wrap and the resize.

---

## 7. Time Complexity

| Operation | Naive array | Ring buffer | Linked | Two stacks |
| --------- | ----------: | ----------: | -----: | ---------: |
| enqueue | O(1) amortized | O(1) amortized | O(1) | O(1) |
| dequeue | O(n) | O(1) | O(1) | O(1) amortized |
| peek | O(1) | O(1) | O(1) | O(1) amortized |
| access i-th | O(1) | O(1) | O(n) | O(n) |

### Why the Ring Buffer Wins

The naive array's dequeue moves every remaining item because the front is pinned to index 0. The ring buffer lets the front **move** instead, so a dequeue touches one slot. Its items are also contiguous (in at most two runs), so iteration is cache-friendly ([Chapter 2](../../01-computer-science-foundations/02-cpu-cache/README.md)).

### Breadth-First Search

A queue makes graph and tree traversal go **level by level**: the oldest discovered node is expanded first. BFS visits every node and edge once — O(V + E) — and finds shortest paths in unweighted graphs. Swapping the queue for a stack turns the same loop into depth-first search ([Chapter 13](../06-stack/README.md#12-android-example)). The [Graph](../16-graph/README.md) chapter covers BFS in depth.

<!-- diagram: diagrams/09-bfs.mmd -->
```mermaid
flowchart TB
    subgraph Tree["Course tree"]
        R["Course"] --> M1["Module 1"]
        R --> M2["Module 2"]
        M1 --> L1["Lesson 1.1"]
        M1 --> L2["Lesson 1.2"]
        M2 --> L3["Lesson 2.1"]
    end
    Tree --> O["BFS order: Course, Module 1, Module 2,<br/>Lesson 1.1, Lesson 1.2, Lesson 2.1"]
```

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| Ring buffer, n items | O(n) — up to 2n slots right after growth |
| Linked queue | O(n) nodes, each with object overhead |
| Each operation | O(1) extra |
| BFS | O(width) of the frontier — can be O(V) |

### Unbounded Queues Are Memory Leaks Waiting to Happen

If producers outpace consumers indefinitely, an unbounded queue grows until the app runs out of memory. Production queues are usually **bounded**, with a policy for when they're full:

<!-- diagram: diagrams/08-producer-consumer.mmd -->
```mermaid
flowchart TB
    P["Producer<br/>camera frames · 30/s"] -->|"offer"| Q["Bounded queue<br/>capacity 8"]
    Q -->|"poll"| C["Consumer<br/>ML model · 20/s"]
    Q --> Full{"queue full?"}
    Full -->|"block"| B1["producer waits"]
    Full -->|"drop oldest"| B2["keep latest frames"]
    Full -->|"reject"| B3["return error"]
```

| Policy | Behavior | Good for |
| ------ | -------- | -------- |
| Block / suspend | Producer waits for space | Work that must not be lost |
| Drop oldest | Overwrite the front | Live data (camera frames, sensor readings) |
| Drop newest / reject | Refuse the new item | Rate limiting, load shedding |

Slowing producers down when consumers fall behind is called **backpressure**.

---

## 9. Advantages and Risks

**Advantages:**

* Fair: FIFO order, no starvation.
* O(1) enqueue and dequeue with a ring buffer or linked list.
* Decouples producers from consumers and absorbs bursts.
* Natural basis for BFS, schedulers, and event loops.

**Risks:**

* **O(n) dequeue** with a plain array (`removeAt(0)`, JavaScript `shift()`).
* **Unbounded growth** when consumers fall behind.
* **Head-of-line blocking** — one failing item at the front stalls everything behind it.
* **Lost work** — an in-memory queue disappears when the process is killed.
* **Concurrency bugs** — sharing a non-thread-safe queue between threads.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
import kotlinx.coroutines.channels.BufferOverflow
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking

/** A bounded upload queue: producers suspend when 16 uploads are already waiting. */
fun main() = runBlocking {
    val uploads = Channel<String>(capacity = 16, onBufferOverflow = BufferOverflow.SUSPEND)

    coroutineScope {
        launch {                                     // consumer: one upload at a time, FIFO
            for (file in uploads) println("uploading $file")
        }
        launch {                                     // producer
            listOf("page1.jpg", "page2.jpg", "page3.jpg").forEach { uploads.send(it) }
            uploads.close()                          // lets the consumer's loop finish
        }
    }
}
```

What happens internally:

* A `Channel` is a coroutine-safe queue. `send` suspends (without blocking a thread) when the buffer is full — built-in backpressure.
* `BufferOverflow.DROP_OLDEST` would turn it into a "latest values" buffer, suitable for camera frames.
* For a single-threaded in-memory queue, `ArrayDeque` (`addLast` / `removeFirstOrNull`) is the ring buffer of choice. Avoid `MutableList.removeAt(0)`, which shifts every element.

---

## 11. Dart Example

```dart
import 'dart:collection';

/// A fixed-capacity buffer that keeps only the most recent [capacity] readings.
class RecentReadings<T> {
  RecentReadings(this.capacity);
  final int capacity;
  final _queue = ListQueue<T>();               // ring buffer

  void add(T reading) {
    if (_queue.length == capacity) _queue.removeFirst();   // drop oldest — O(1)
    _queue.addLast(reading);
  }

  List<T> get snapshot => List.unmodifiable(_queue);
}

void main() {
  final r = RecentReadings<int>(3);
  for (final v in [10, 20, 30, 40]) r.add(v);
  print(r.snapshot);                            // [20, 30, 40]
}
```

* `ListQueue` from `dart:collection` is a growable ring buffer with O(1) `addLast` and `removeFirst`.
* `List.removeAt(0)` would shift every element — O(n).
* Dart also has `Queue` (an interface, implemented by `ListQueue`) and `DoubleLinkedQueue`.

---

## 12. Android Example

**The main thread is a queue.** Every Android app's main thread runs a `Looper` that takes `Message`s and `Runnable`s from a `MessageQueue` one at a time: input events, lifecycle callbacks, and `Handler.post` calls. A long task at the front of the queue delays everything behind it — that's what causes jank and, after about five seconds of unresponsiveness to input, an ANR.

<!-- diagram: diagrams/10-event-loops.mmd -->
```mermaid
flowchart TB
    subgraph Android["Android"]
        AQ["MessageQueue"] --> AL["Looper<br/>main thread"]
    end
    subgraph Flutter["Dart isolate"]
        MQ["microtask queue<br/>runs first"] --> DL["event loop"]
        EQ["event queue"] --> DL
    end
    subgraph iOS["iOS"]
        IQ["DispatchQueue.main<br/>serial FIFO"] --> RL["main run loop"]
    end
    Android ~~~ Flutter ~~~ iOS
```

**Durable queues.** For work that must survive process death, `WorkManager` persists work requests in its own database and runs them when constraints are met:

```kotlin
val upload = OneTimeWorkRequestBuilder<UploadWorker>()
    .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
    .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 10, TimeUnit.SECONDS)
    .build()

WorkManager.getInstance(context)
    .enqueueUniqueWork("assignment-uploads", ExistingWorkPolicy.APPEND_OR_REPLACE, upload)
```

* `enqueueUniqueWork` with `APPEND_OR_REPLACE` chains uploads one after another — a persisted FIFO queue of jobs.
* Backoff criteria retry a failed job after growing delays instead of hammering the network.

---

## 13. Flutter Example

Each Dart isolate runs an **event loop** with two queues. The **microtask queue** (`scheduleMicrotask`, completed futures' callbacks) is emptied completely before the next item from the **event queue** (timers, I/O, gestures) runs.

```dart
import 'dart:async';

void main() {
  print('1 sync');
  Timer.run(() => print('4 event queue'));
  scheduleMicrotask(() => print('3 microtask'));
  Future(() => print('5 event queue (Future)'));
  print('2 sync');
}
// 1 sync, 2 sync, 3 microtask, 4 event queue, 5 event queue (Future)
```

* Both queues are FIFO; the microtask queue simply has priority.
* A flood of microtasks starves the event queue — frames and taps wait. Heavy work belongs in another isolate (`Isolate.run`), not in a long chain of microtasks.

---

## 14. iOS Example

```swift
import Foundation

final class UploadQueue {
    private let queue = DispatchQueue(label: "com.eduverse.uploads")   // serial: FIFO, one at a time
    private var pending: [String] = []
    private var head = 0                                                 // index of the front item

    func enqueue(_ file: String) {
        queue.async { self.pending.append(file) }
    }

    func dequeue() -> String? {
        queue.sync {
            guard head < pending.count else { return nil }
            defer {
                head += 1
                if head > 32 && head * 2 > pending.count {               // compact occasionally
                    pending.removeFirst(head); head = 0
                }
            }
            return pending[head]
        }
    }
}
```

* A serial `DispatchQueue` runs submitted blocks one at a time in FIFO order, so it both orders the work and protects `pending` from data races.
* `Array.removeFirst()` is O(n); advancing a `head` index and compacting occasionally keeps dequeue amortized O(1). Swift Collections' `Deque` is a ready-made ring buffer.
* `OperationQueue` adds dependencies, priorities, cancellation, and `maxConcurrentOperationCount`.

---

## 15. React Native Example

```ts
/** Growable ring-buffer queue: O(1) enqueue and dequeue, unlike Array.shift(). */
export class Queue<T> {
  private items: (T | undefined)[] = new Array(8);
  private head = 0;
  private count = 0;

  enqueue(x: T): void {
    if (this.count === this.items.length) this.grow();
    this.items[(this.head + this.count) % this.items.length] = x;
    this.count++;
  }

  dequeue(): T | undefined {
    if (this.count === 0) return undefined;
    const x = this.items[this.head];
    this.items[this.head] = undefined;            // let the item be garbage-collected
    this.head = (this.head + 1) % this.items.length;
    this.count--;
    return x;
  }

  get size(): number { return this.count; }

  private grow(): void {
    const bigger = new Array<T | undefined>(this.items.length * 2);
    for (let i = 0; i < this.count; i++) bigger[i] = this.items[(this.head + i) % this.items.length];
    this.items = bigger;
    this.head = 0;
  }
}
```

* JavaScript itself runs on an event loop: macrotasks (timers, I/O, native events) and a microtask queue (promise callbacks) — the same two-queue model as Dart.
* Use this class for large queues (offline actions, BFS over big graphs); `shift()` is fine for short ones.

---

## 16. FinTech Example

### The Payment Outbox

PayFlow writes each offline payment to an **outbox** table before showing "will send when online". Each row has an **idempotency key** generated on the device. A worker sends rows in creation order; the server uses the key to ignore duplicates, so a retry after a timeout can never charge twice.

### Retries Without Head-of-Line Blocking

If the front payment keeps failing, everything behind it stalls. PayFlow retries transient errors with exponential backoff, and moves items that fail permanently (a 4xx error, or five failed attempts) to a **dead-letter queue** for the user or support to resolve.

<!-- diagram: diagrams/11-retry-dlq.mmd -->
```mermaid
flowchart TB
    Q["Outbox queue"] --> S{"send front"}
    S -->|"200 OK"| Done["remove"]
    S -->|"network error"| R["retry later<br/>backoff 1s, 2s, 4s…"]
    R --> Q
    S -->|"failed 5 times<br/>or 4xx"| DLQ["dead-letter queue<br/>needs attention"]
```

> **Note:** Strict ordering usually matters **per account**, not globally. Keeping one queue per account (or partitioning by account ID) lets unrelated payments proceed when one account's payment is stuck.

---

## 17. EdTech Example

| EduVerse feature | Queue design |
| ---------------- | ------------ |
| Assignment photo uploads | Persisted WorkManager / `BGTaskScheduler` queue, one at a time, resumable |
| Offline lesson downloads | Queue with 2 concurrent downloads, pausable |
| Live class chat | In-order message queue per class, with local echo |
| Quiz answer sync | Outbox with idempotency keys, sent in order |
| Analytics events | In-memory batch queue flushed every 30 s or 50 events |

---

## 18. AI Example

* **Inference request queue.** An on-device model can usually run one request at a time. EduVerse puts tutor questions in a FIFO queue with a single consumer, and lets the user cancel a waiting question (removing it from the queue) before it reaches the model.
* **Streaming buffers.** Tokens arrive from the model faster than the UI renders text smoothly; a small queue between them smooths the output.
* **Camera pipelines.** A live-translation feature uses a bounded queue with "drop oldest", so the model always sees a recent frame instead of falling seconds behind.
* **Server-side batching.** Inference servers queue incoming requests and batch several together for the GPU — trading a few milliseconds of queueing for much higher throughput.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a photo backup app, you would use a persisted upload queue that survives reboots and runs only on unmetered networks. |
| **Stripe** | If designing a mobile SDK's offline payments, you would keep a persisted outbox with idempotency keys and send in order per account. |
| **Razorpay** | If designing webhook delivery, you would queue events, retry with backoff, and move repeated failures to a dead-letter queue. |
| **Juspay** | If designing payment status polling, you would queue status checks with jittered backoff to avoid synchronized bursts. |
| **PhonePe** | If designing transaction history sync, you would queue pending sync jobs per account so one stuck account doesn't block others. |
| **Physics Wallah** | If designing offline lecture downloads, you would use a pausable queue with a small concurrency limit. |
| **Teachmint** | If designing classroom chat, you would queue outgoing messages in order and resend them after reconnecting. |

---

## 20. Architecture Insight

A Staff Engineer treats every queue as a contract: **ordering, durability, bounds, and failure handling** must all be explicit.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Durability | In-memory — fast, lost on kill | Persisted — survives restarts |
| Bound | Unbounded — never rejects | Bounded — backpressure, predictable memory |
| Ordering scope | Global FIFO — simple | Per-key FIFO — no cross-key blocking |
| Delivery | At-most-once — no duplicates | At-least-once + idempotency — no loss |
| Concurrency | One consumer — ordered | Many consumers — throughput |

How experienced teams apply this:

* **Persist anything financial or user-generated** before acknowledging it to the user.
* **Make retries idempotent** — at-least-once delivery plus idempotency keys behaves like exactly-once.
* **Bound in-memory queues** and choose a full-queue policy deliberately.
* **Watch queue depth and age** — a growing oldest-item age is the earliest sign of trouble.

Experienced engineers ask:

> "What happens to the items in this queue if the app dies right now?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow must support offline payments. A user may make several payments without signal, then close the app. Payments must reach the server once each, in order, whenever connectivity returns.

**Should the team:**

* **Option A** — Keep pending payments in an in-memory `ArrayDeque` and send them when the network returns?
* **Option B** — Write each payment to a persisted outbox table (Room / SQLite) with an idempotency key, and drain it with a WorkManager job?

<!-- diagram: diagrams/12-outbox-decision.mmd -->
```mermaid
flowchart TB
    Start["Offline payments<br/>must not be lost or doubled"] --> A
    Start --> B
    subgraph A["Option A — in-memory queue"]
        A1["fast, simple"] --> A2["lost when the<br/>process is killed"]
    end
    subgraph B["Option B — persisted outbox"]
        B1["Room table +<br/>idempotency key"] --> B2["survives restarts<br/>safe to retry"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is simpler and faster, but Android and iOS routinely kill background processes. Every queued payment would vanish, and the user would believe they had paid.

Option B writes each payment to disk before confirming it to the user, so it survives process death and reboots. The idempotency key makes retries safe: if the app sends a payment, times out, and sends it again, the server recognizes the key and doesn't charge twice. WorkManager runs the drain when the network is available, with backoff.

Production apps choose **Option B**. The ring buffer is still the right in-memory structure — but when losing an item costs money, the queue's durability matters more than its speed.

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

* A queue is first in, first out: enqueue at the back, dequeue at the front.
* Removing from the front of a plain array is O(n); a ring buffer makes both ends O(1).
* Ring buffers wrap indexes with `(head + i) % capacity` and grow by copying in queue order.
* Linked queues and two-stack queues are O(1) (the latter amortized) alternatives.
* Bounded queues with backpressure keep fast producers from exhausting memory.
* Main threads, event loops, and dispatch queues are all FIFO queues.
* Durable outboxes with idempotency keys make offline payments safe.

**Next chapters:** [Stack](../06-stack/README.md) · [Deque](../08-deque/README.md) · [Priority Queue](../14-priority-queue/README.md)

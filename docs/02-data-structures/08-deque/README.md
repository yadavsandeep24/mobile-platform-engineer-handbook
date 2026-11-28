# Chapter 15 – Deque

> **Volume 2 – Data Structures**
>
> *"When you need both ends, stop choosing between a stack and a queue."*

---

## 1. Introduction

In [Chapter 13](../06-stack/README.md), EduVerse's notes editor kept an undo stack capped at 100 actions. Undo removes the **newest** action. But when the 101st edit arrives, the editor must also drop the **oldest** one.

A stack can only reach its newest end. A queue can only remove from its oldest end. The undo history needs both.

That's a **deque** — a **double-ended queue**, pronounced "deck". It supports adding and removing at **both** the front and the back, all in O(1). It generalizes the [stack](../06-stack/README.md) (use one end) and the [queue](../07-queue/README.md) (add at one end, remove at the other).

Deques power bounded histories, sliding-window calculations such as "largest payment in the last 1,000", fraud velocity checks, work-stealing thread pools, and the conversation window an AI assistant keeps under its token budget.

<!-- diagram: diagrams/01-bounded-history.mmd -->
```mermaid
flowchart TB
    New["new edit"] -->|"addLast"| D
    subgraph D["Undo history · cap 100"]
        direction LR
        O["oldest"] ~~~ M["…"] ~~~ L["newest"]
    end
    D -->|"removeLast<br/>undo"| U["undo"]
    D -->|"removeFirst<br/>when over cap"| Drop["drop oldest"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Define a deque and its six core operations.
* Implement a deque with a ring buffer and with a doubly linked list.
* Use a deque as a stack, a queue, or a bounded history.
* Solve sliding-window maximum and minimum problems in O(n) with a monotonic deque.
* Explain how work-stealing schedulers use deques.
* Pick the right deque type on each platform.

---

## 2. Why Was the Deque Invented?

### The Problem: Stacks and Queues Are Too Restrictive

Many real problems add at one end and remove from **either** end: a capped history, a sliding window that expires old values while discarding dominated new ones, a task list where the owner works on the newest task while helpers take the oldest.

### The Idea: Open Both Ends

Donald Knuth described the double-ended queue — and popularized the name "deque" — in *The Art of Computer Programming* (1968), alongside stacks and queues as the fundamental linear structures. Once a structure allows O(1) operations at both ends, stack and queue become special cases of it.

### Why It Became the Default

Modern libraries often use one deque class for everything. Java's documentation recommends `ArrayDeque` over both `Stack` and `LinkedList` for stack and queue use; Kotlin's `ArrayDeque` plays the same role. One well-tuned ring buffer serves all three patterns.

> **Clarification:** "Deque" (double-ended queue) is not "dequeue" (the queue operation that removes the front item).

---

## 3. Problem Statement

> **How can a program add and remove items at both ends of a sequence in constant time?**

### EduVerse

A capped undo history; "recently viewed lessons" limited to 20; a moving average of the last 10 quiz scores; a chat screen that appends new messages at the bottom and loads older pages at the top.

### PayFlow

"More than five payments in 60 seconds" velocity checks; the largest payment in a sliding window for anomaly detection; a capped list of recent payees.

### Engineering Challenge

| Application     | Deque use | Ends used |
| --------------- | --------- | --------- |
| Messaging App | Chat history paging | Prepend older, append newer |
| Video Streaming | Recent-frame buffer | Append new, drop oldest |
| FinTech App | Velocity and window checks | Append new, expire oldest, pop dominated |
| EdTech App | Bounded undo, recent lessons | Append, undo newest, drop oldest |
| AI Assistant | Conversation window | Append turns, trim oldest |

Engineers must decide:

* Ring buffer or linked list?
* Is the deque bounded, and which end gives way when full?
* Is random access by index needed?
* Is it shared across threads?

---

## 4. Internal Working

### The Operations

| Operation | Meaning | Cost |
| --------- | ------- | ---: |
| `addFirst(x)` | Insert at the front | O(1) amortized |
| `addLast(x)` | Insert at the back | O(1) amortized |
| `removeFirst()` | Remove and return the front | O(1) |
| `removeLast()` | Remove and return the back | O(1) |
| `first()` / `last()` | Peek at either end | O(1) |
| `get(i)` (ring buffer) | Read the i-th item | O(1) |

<!-- diagram: diagrams/02-operations.mmd -->
```mermaid
flowchart TB
    AF["addFirst"] --> F
    subgraph Deque["Deque"]
        direction LR
        F["front"] ~~~ X["B"] ~~~ Y["C"] ~~~ B["back"]
    end
    AL["addLast"] --> B
    F --> RF["removeFirst"]
    B --> RL["removeLast"]
```

<!-- diagram: diagrams/03-stack-queue-deque.mmd -->
```mermaid
flowchart TB
    D["Deque<br/>both ends"] --> S["Stack<br/>addLast + removeLast"]
    D --> Q["Queue<br/>addLast + removeFirst"]
    D --> W["Sliding window<br/>addLast + removeFirst + removeLast"]
```

### Ring Buffer Deque

The ring buffer from [Chapter 14](../07-queue/README.md#4-internal-working) already supports both ends. `addLast` writes to `(head + size) % C`. `addFirst` moves `head` one step **backwards**, wrapping from 0 to C − 1, and writes there. `removeLast` just decrements `size`. Nothing ever shifts.

<!-- diagram: diagrams/04-ring-addfirst.mmd -->
```mermaid
flowchart TB
    S1["[A, B, ·, ·]<br/>head 0 · size 2"] -->|"addFirst Z<br/>head = (0 − 1 + 4) % 4 = 3"| S2["[A, B, ·, Z]<br/>head 3 · size 3"]
    S2 --> O["order from head:<br/>Z, A, B"]
```

### Doubly Linked Deque

A [doubly linked list](../04-doubly-linked-list/README.md) with `head` and `tail` references also gives O(1) at both ends: each node knows its predecessor, so `removeLast` can step back from the tail. It never resizes, but each item costs a node with two pointers.

<!-- diagram: diagrams/05-linked-deque.mmd -->
```mermaid
flowchart TB
    H["head"] --> A["A"]
    A <--> B["B"]
    B <--> C["C"]
    T["tail"] --> C
    A -.-> R1["removeFirst:<br/>head = A.next"]
    C -.-> R2["removeLast:<br/>tail = C.prev"]
```

| | Ring buffer | Doubly linked |
| --- | --- | --- |
| Both ends | O(1) amortized | O(1) |
| Index access | O(1) | O(n) |
| Memory per item | One reference (plus spare capacity) | Node with two pointers |
| Remove from the middle | O(n) | O(1) given the node |
| Cache behavior | Excellent | Pointer chasing |

Ring buffers are the default. Linked deques win only when you hold node references and remove from the middle — the [LRU cache](../09-hashmap/README.md) case.

### Work Stealing

Thread pools such as Java's `ForkJoinPool` give each worker thread its own deque. A worker pushes and pops new tasks at one end, like a stack, which keeps recently created — cache-warm — work local. An idle worker **steals** from the other end of a busy worker's deque, taking the oldest task, which is often the largest chunk of remaining work. Because owner and thief work at opposite ends, they rarely contend for the same item.

<!-- diagram: diagrams/08-work-stealing.mmd -->
```mermaid
flowchart TB
    subgraph W1["Worker 1 deque"]
        direction LR
        Old["oldest task"] ~~~ Mid["…"] ~~~ Top["newest task"]
    end
    Top -->|"push / pop<br/>own end"| Owner["Worker 1"]
    Old -->|"steal<br/>other end"| Thief["idle Worker 2"]
```

---

## 5. Deque Representation

A ring buffer deque has the same three fields as a ring buffer queue:

| Field | Meaning |
| ----- | ------- |
| `items` | Backing array, capacity C |
| `head` | Index of the front item |
| `size` | Number of items |

```
front index       = head
back index        = (head + size − 1) % C
addFirst          → head = (head − 1 + C) % C; items[head] = x; size++
addLast           → items[(head + size) % C] = x; size++
removeFirst       → x = items[head]; items[head] = null; head = (head + 1) % C; size--
removeLast        → i = (head + size − 1) % C; x = items[i]; items[i] = null; size--
```

The `+ C` in `addFirst` keeps the index non-negative: in Kotlin, Java, Dart, Swift, and JavaScript, `-1 % C` is −1, not C − 1. `Math.floorMod(head − 1, C)` does the same job.

---

## 6. Step-by-Step Execution

**Sliding window maximum:** for each window of k consecutive values, report the largest. PayFlow uses it to track the largest payment in the most recent k payments.

Rescanning each window costs O(k), so O(n × k) overall. A **monotonic deque** does it in O(n). It stores **indexes** whose values decrease from front to back. A value smaller than a newer value can never be a maximum again, so it's discarded.

```kotlin
fun windowMax(values: IntArray, k: Int): IntArray {
    val result = IntArray(maxOf(0, values.size - k + 1))
    val dq = ArrayDeque<Int>()                                // indexes; values decreasing
    for (i in values.indices) {
        while (dq.isNotEmpty() && values[dq.last()] <= values[i]) dq.removeLast()   // dominated
        dq.addLast(i)
        if (dq.first() <= i - k) dq.removeFirst()             // left the window
        if (i >= k - 1) result[i - k + 1] = values[dq.first()]
    }
    return result
}
// windowMax([1, 3, -1, -3, 5, 3, 6, 7], 3) → [3, 3, 5, 5, 6, 7]
```

<!-- diagram: diagrams/06-sliding-window-max.mmd -->
```mermaid
flowchart TB
    In["new value at index i"] --> P1["pop back while<br/>back value ≤ new value"]
    P1 --> P2["push i at back"]
    P2 --> P3["pop front if it left<br/>the window: front ≤ i − k"]
    P3 --> Out["window max =<br/>value at front"]
```

Input `[1, 3, −1, −3, 5, 3, 6, 7]`, k = 3 (the deque is shown as values for readability):

**Step 1:** i = 0, value 1. Deque `[1]`. Window not full yet.

**Step 2:** i = 1, value 3. 1 ≤ 3, so pop it. Deque `[3]`.

**Step 3:** i = 2, value −1. Deque `[3, −1]`. First window `[1, 3, −1]` → max **3**.

**Step 4:** i = 3, value −3. Deque `[3, −1, −3]`. The front (index 1) is still inside the window → max **3**.

**Step 5:** i = 4, value 5. Pop −3, −1, and 3 from the back. Deque `[5]` → max **5**.

**Step 6:** i = 5, value 3. Deque `[5, 3]` → max **5**.

**Step 7:** i = 6, value 6. Pop 3 and 5. Deque `[6]` → max **6**.

**Step 8:** i = 7, value 7. Pop 6. Deque `[7]` → max **7**.

Result: `[3, 3, 5, 5, 6, 7]`.

<!-- diagram: diagrams/07-window-trace.mmd -->
```mermaid
flowchart TB
    T0["i=0 · 1 → deque [1]"] --> T1["i=1 · 3 → pop 1 → [3]"]
    T1 --> T2["i=2 · −1 → [3, −1] · max 3"]
    T2 --> T3["i=3 · −3 → [3, −1, −3] · max 3"]
    T3 --> T4["i=4 · 5 → pop −3, −1, 3 → [5] · max 5"]
    T4 --> T5["i=5 · 3 → [5, 3] · max 5"]
    T5 --> T6["i=6 · 6 → pop 3, 5 → [6] · max 6"]
    T6 --> T7["i=7 · 7 → pop 6 → [7] · max 7"]
```

---

## 7. Time Complexity

| Operation | Ring buffer | Doubly linked |
| --------- | ----------: | ------------: |
| addFirst / addLast | O(1) amortized | O(1) |
| removeFirst / removeLast | O(1) | O(1) |
| peek either end | O(1) | O(1) |
| get(i) | O(1) | O(n) |
| insert / remove in the middle | O(n) | O(1) with node, O(n) to find it |

### Why the Monotonic Deque Is O(n)

Each index is added to the back exactly once and removed — from the back as dominated, or from the front as expired — at most once. Across the whole input, that's at most 2n deque operations, so the total is O(n) and each window's maximum costs O(1) amortized. The window minimum works the same way with the comparison reversed.

### Sliding Windows on Time

Many mobile windows are defined by **time**, not count: "payments in the last 60 seconds". Store timestamps; before each check, remove from the front while the oldest timestamp is out of range. Each timestamp is added once and removed once — O(1) amortized per event.

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| Ring buffer, n items | O(n), up to 2n slots after growth |
| Doubly linked, n items | O(n) nodes with two pointers each |
| Monotonic deque, window k | O(k) worst case (strictly decreasing input) |
| Time-based window | O(events inside the window) |

### Bounded Deques

A history capped at N items uses fixed memory: when `size == N`, `removeFirst()` before `addLast()`. That's how undo history, recent-items lists, and log buffers stay bounded however long the app runs.

---

## 9. Advantages and Risks

**Advantages:**

* O(1) at both ends — one structure serves as stack, queue, or window.
* Ring buffer implementations also give O(1) index access.
* Enables O(n) sliding-window algorithms.
* Natural fit for bounded histories.

**Risks:**

* **Wrong end** — mixing up `removeFirst` and `removeLast` silently reverses behavior.
* **Negative modulo** — a hand-written `addFirst` that forgets `+ C`.
* **Middle operations** — inserting or removing in the middle is O(n) in a ring buffer.
* **Thread safety** — `ArrayDeque` isn't thread-safe.
* **Unbounded growth** — like any queue, without a cap.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Recently viewed lessons: newest first, no duplicates, at most [capacity]. */
class RecentItems<T>(private val capacity: Int = 20) {
    private val items = ArrayDeque<T>()

    fun viewed(item: T) {
        items.remove(item)                          // O(n) — fine for a 20-item list
        items.addFirst(item)                        // newest at the front
        if (items.size > capacity) items.removeLast()
    }

    fun snapshot(): List<T> = items.toList()
}

fun main() {
    val recent = RecentItems<String>(capacity = 3)
    listOf("Algebra", "Physics", "Algebra", "Chemistry", "Biology").forEach(recent::viewed)
    println(recent.snapshot())                      // [Biology, Chemistry, Algebra]
}
```

What happens internally:

* `kotlin.collections.ArrayDeque` is a growable ring buffer. `addFirst` moves its head index backwards; nothing shifts.
* `removeLast` keeps memory bounded at the capacity.
* For large lists, the O(n) `remove(item)` would be replaced by a map plus a linked deque — exactly an [LRU cache](../09-hashmap/README.md).

---

## 11. Dart Example

```dart
import 'dart:collection';

/// Moving average of the last [window] quiz scores.
class MovingAverage {
  MovingAverage(this.window);
  final int window;
  final _scores = ListQueue<double>();
  double _sum = 0;

  double add(double score) {
    _scores.addLast(score);
    _sum += score;
    if (_scores.length > window) _sum -= _scores.removeFirst();
    return _sum / _scores.length;
  }
}

void main() {
  final avg = MovingAverage(3);
  for (final s in [60.0, 80.0, 70.0, 90.0]) {
    print(avg.add(s).toStringAsFixed(1));   // 60.0, 70.0, 70.0, 80.0
  }
}
```

* `ListQueue` supports `addFirst`, `addLast`, `removeFirst`, and `removeLast`, all O(1) (amortized for additions).
* Keeping a running sum makes each update O(1) instead of re-adding the whole window.

---

## 12. Android Example

```kotlin
import android.view.Choreographer

/** Average frame time over the last 120 frames, for an in-app performance overlay. */
class FrameMonitor : Choreographer.FrameCallback {
    private val durations = ArrayDeque<Long>()
    private var sumNanos = 0L
    private var lastFrameNanos = 0L

    fun start() = Choreographer.getInstance().postFrameCallback(this)

    override fun doFrame(frameTimeNanos: Long) {
        if (lastFrameNanos != 0L) {
            val d = frameTimeNanos - lastFrameNanos
            durations.addLast(d); sumNanos += d
            if (durations.size > 120) sumNanos -= durations.removeFirst()
        }
        lastFrameNanos = frameTimeNanos
        Choreographer.getInstance().postFrameCallback(this)        // next frame
    }

    val averageMillis: Double
        get() = if (durations.isEmpty()) 0.0 else sumNanos / durations.size / 1_000_000.0
}
```

* `Choreographer` calls `doFrame` once per display frame; the deque keeps the last 120 frame intervals.
* `removeFirst` expires the oldest interval, so memory is fixed and each update is O(1).
* Production apps would use `JankStats` or Macrobenchmark for real measurement; this shows the deque pattern behind such tools.

<!-- diagram: diagrams/10-frame-monitor.mmd -->
```mermaid
flowchart TB
    F["frame took d ms"] --> Add["addLast d · sum += d"]
    Add --> Cap{"size > 120?"}
    Cap -->|"yes"| Rem["sum −= removeFirst"]
    Cap -->|"no"| Avg
    Rem --> Avg["average = sum / size"]
```

---

## 13. Flutter Example

```dart
import 'dart:collection';
import 'package:flutter/foundation.dart';

class ChatHistory extends ChangeNotifier {
  final _messages = ListQueue<String>();            // older at the front, newer at the back

  void receive(String message) {                    // live messages arrive at the bottom
    _messages.addLast(message);
    notifyListeners();
  }

  void loadOlder(List<String> page) {               // paging upwards adds at the top
    for (final m in page.reversed) {
      _messages.addFirst(m);
    }
    notifyListeners();
  }

  int get length => _messages.length;
  String operator [](int i) => _messages.elementAt(i);   // used by ListView.builder
}
```

* New messages go to the back and older pages to the front — both O(1), where inserting at index 0 of a `List` would shift every message.
* `ListView.builder(itemCount: history.length, itemBuilder: (_, i) => Text(history[i]))` renders only visible rows.
* `ListQueue.elementAt(i)` computes the slot from the head index, so it doesn't walk the queue.

---

## 14. iOS Example

```swift
import Collections   // Swift Collections package

var window = Deque<Int>()          // ring buffer with O(1) at both ends

func record(_ amount: Int, keep limit: Int = 5) {
    window.append(amount)
    if window.count > limit { window.removeFirst() }   // O(1) on Deque, unlike Array
}

for amount in [120, 45, 300, 80, 60, 999] { record(amount) }
print(Array(window))               // [45, 300, 80, 60, 999]
```

* `Deque` from Apple's open-source Swift Collections package provides `append`, `prepend`, `popFirst`, `popLast`, and O(1) index access.
* `Array.removeFirst()` is O(n), so a large window built on `Array` slows down as it grows.
* `Deque` is a value type with copy-on-write, like `Array`.

---

## 15. React Native Example

```ts
/** Count payments in the last `windowMs`; returns true when the limit is exceeded. */
export function createVelocityCheck(limit: number, windowMs: number) {
  const times: number[] = [];
  let head = 0;                                   // index of the oldest timestamp still in the window

  return function record(now: number): boolean {
    while (head < times.length && times[head] <= now - windowMs) head++;   // expire from the front
    times.push(now);
    if (head > 1024 && head * 2 > times.length) { times.splice(0, head); head = 0; }  // compact
    return times.length - head > limit;
  };
}
```

* JavaScript has no built-in deque. A moving `head` index avoids O(n) `shift()` calls, and occasional compaction frees memory — amortized O(1) per event.
* The same check runs in the payment screen's JS thread before sending a request to the server, which makes the final decision.

<!-- diagram: diagrams/09-velocity.mmd -->
```mermaid
flowchart TB
    Tx["new payment at t"] --> E["removeFirst while<br/>front ≤ t − 60 s"]
    E --> A["addLast t"]
    A --> C{"size > 5?"}
    C -->|"yes"| Flag["step-up check"]
    C -->|"no"| OK["allow"]
```

---

## 16. FinTech Example

### Velocity Checks

"No more than five payments in 60 seconds" is a time-based sliding window: a deque of timestamps, expired from the front and appended at the back. PayFlow runs it on the device to give instant feedback, and on the server — the only place it can be enforced.

### Rolling Maximum

The largest payment among the last 1,000 is a monotonic-deque problem. A payment far above the rolling maximum triggers a step-up check (OTP or biometric). Because the deque updates in O(1) amortized, the check adds no measurable latency to checkout ([Design Decision Lab](#21-design-decision-lab)).

---

## 17. EdTech Example

| EduVerse feature | Deque pattern |
| ---------------- | ------------- |
| Notes undo | Bounded deque: undo from the back, drop oldest from the front |
| Recently viewed lessons | Add at the front, trim the back, cap 20 |
| Chat paging | Append live messages, prepend older pages |
| Score trend | Moving average over the last 10 quizzes |
| Lesson navigation history | Back and forward lists, capped |

---

## 18. AI Example

* **Conversation window.** A chat model accepts a limited number of tokens. EduVerse's tutor keeps the system prompt pinned and recent turns in a deque: append each new turn at the back, and remove from the front while the total exceeds the budget. Dropped turns can be summarized into a single message so older context isn't lost entirely.
* **Streaming detectors.** Stop-sequence detection keeps the last few generated characters in a bounded window.
* **Sensor and audio windows.** Wake-word and gesture models consume sliding windows of recent samples.

<!-- diagram: diagrams/11-context-window.mmd -->
```mermaid
flowchart TB
    Sys["system prompt<br/>pinned"] ~~~ D
    subgraph D["Message deque"]
        direction LR
        M1["oldest turn"] ~~~ M2["…"] ~~~ M3["newest turn"]
    end
    New["new message"] -->|"addLast"| M3
    M1 -->|"removeFirst while<br/>tokens > budget"| Trim["dropped or<br/>summarized"]
```

> **Note:** Token counts depend on the model's tokenizer. Count with the provider's tokenizer or API rather than estimating from characters.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a browser's tab history, you would keep back and forward entries in capped deques. |
| **Stripe** | If designing client-side fraud signals, you would compute velocity over a time-window deque of recent attempts. |
| **Adyen** | If designing terminal analytics, you would keep a rolling window of transaction amounts for anomaly alerts. |
| **Paytm** | If designing recent payees, you would move a repeated payee to the front and trim the list to a fixed size. |
| **Cashfree** | If designing a dashboard of payout rates, you would keep per-minute counts in a deque covering the last hour. |
| **Physics Wallah** | If designing an AI doubt-solver, you would trim conversation turns from the front to stay within the token budget. |
| **Teachmint** | If designing a whiteboard, you would cap undo history with a deque. |

---

## 20. Architecture Insight

A Staff Engineer reaches for a deque whenever a sequence has **two active ends** — usually "new things arrive" and "old things expire".

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Implementation | Ring buffer — fast, indexable | Linked — O(1) middle removal with handles |
| Window definition | Count-based — fixed memory | Time-based — memory follows traffic |
| Window answers | Recompute — simple | Incremental (sum, monotonic deque) — O(1) |
| Context trimming | Drop oldest — cheap | Summarize oldest — keeps meaning |

How experienced teams apply this:

* **Use one library deque** (`ArrayDeque`, `ListQueue`, `Deque`) for stacks, queues, and windows.
* **Make every window incremental** — running sums, monotonic deques — so cost doesn't grow with window size.
* **Bound everything** that grows with time.
* **Enforce limits on the server**; client-side windows are for fast feedback.

Experienced engineers ask:

> "Which end do new items join, and which end do old items leave?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow wants to flag any payment larger than twice the maximum of the user's last 1,000 payments. The check runs on every payment, and a busy merchant account handles thousands per hour.

**Should the team:**

* **Option A** — Keep the last 1,000 amounts and scan them for the maximum on every payment?
* **Option B** — Maintain a monotonic deque of candidate maxima alongside the window?

<!-- diagram: diagrams/12-window-decision.mmd -->
```mermaid
flowchart TB
    Start["Max amount in the<br/>last 1,000 payments"] --> A
    Start --> B
    subgraph A["Option A — rescan"]
        A1["scan 1,000 values<br/>per payment"] --> A2["O(k) per update"]
    end
    subgraph B["Option B — monotonic deque"]
        B1["pop smaller values,<br/>expire front"] --> B2["O(1) amortized"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is easy to write and correct, but each check scans 1,000 values — O(k) per payment. For one user on a phone that's negligible; for a merchant service evaluating many accounts, it multiplies into real CPU cost.

Option B updates in O(1) amortized: pop dominated amounts from the back, expire old ones from the front, and read the maximum from the front. Memory stays O(k) in the worst case and is usually much smaller. A max-heap would also work, but it costs O(log k) per update and needs lazy deletion to expire old values ([Heap](../13-heap/README.md)).

Production systems choose **Option B** wherever the window is large or the check runs at scale. For tiny windows on a single device, Option A's simplicity is perfectly acceptable — measure before optimizing.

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

* A deque supports O(1) insertion and removal at both ends.
* It generalizes stacks and queues; library deques are the default for both.
* Ring buffers implement deques with wrapping indexes and O(1) index access; `addFirst` moves the head backwards.
* Doubly linked deques allow O(1) removal of a known node in the middle.
* Monotonic deques solve sliding-window maximum and minimum in O(n).
* Time-based windows expire from the front and append at the back.
* Bounded deques keep histories, windows, and AI context within fixed budgets.

**Next chapters:** [Queue](../07-queue/README.md) · [HashMap](../09-hashmap/README.md) · [Heap](../13-heap/README.md)

# Chapter 27 – Sliding Window

> **Volume 3 – Algorithms**
>
> *"Don't recount the crowd every time one person walks in. Count who arrives and who leaves."*

---

## 1. Introduction

PayFlow's fraud team adds a **velocity rule**: block a card if it attempts more than 5 payments in any 60 seconds. EduVerse's analytics team wants every student's **7-day rolling average** of study minutes, for every day of the year.

Both questions are about a **window**: a stretch of consecutive items (the last 7 days, the last 60 seconds, the last 120 frames) whose summary must be recomputed as time moves on.

The obvious way is to recompute each window from scratch. For a year of daily study minutes, that means adding up 7 values for each of the 359 complete windows: 2,513 additions per student. With a window of 1,000 samples over 100,000 readings, it's 100 million additions.

But consecutive windows overlap almost completely. The window for days 2–8 is the window for days 1–7, minus day 1, plus day 8. So instead of re-adding seven numbers, you **subtract the value that left and add the value that arrived**. The year of averages now costs about 723 operations, and the 100,000-reading example drops from about 91 ms to about 0.2 ms in a Node test.

That's the **sliding window** technique: keep a summary of the current window, and update it incrementally as the window's edges move.

<!-- diagram: diagrams/01-naive-vs-sliding.mmd -->
```mermaid
flowchart TB
    Q["7-day average for each day of a year"]
    Q --> N["Recompute each window<br/>add 7 values, 359 times"]
    Q --> S["Slide the window<br/>add the new day, subtract the old one"]
    N --> NR["2,513 additions · O(n·k)"]
    S --> SR["723 operations · O(n)"]
```

Sliding windows are everywhere in mobile systems: rate limiters, fraud velocity checks, jank monitors, network throughput estimates, rolling averages on dashboards, streaming audio for wake-word detection, and the context window that decides what an AI chatbot still remembers.

### Learning Objectives

After completing this chapter, you will be able to:

* Recognize problems about consecutive items or recent time where a sliding window applies.
* Implement **fixed-size** windows (rolling sums, averages, counts) in O(n).
* Implement **variable-size** windows that expand and shrink, and explain why they're still O(n).
* Build **time-based** windows for rate limiting, and compare fixed windows, sliding logs and sliding counters.
* Use a **monotonic deque** for the sliding window maximum.
* Avoid the traps: negative values, floating-point drift, and helpers like Kotlin's `windowed` that re-read every window.

---

## 2. Why Was the Sliding Window Invented?

### The Problem: Overlapping Work

Many questions about sequences are about **every** contiguous stretch of a certain kind: every 7-day period, every minute, every run of payments. A sequence of n items has about n windows of size k, and recomputing each one costs k steps, so the total is O(n·k). For "find the best stretch of any length", there are about n²/2 contiguous stretches, and checking each from scratch is O(n²) or worse.

Most of that work is repeated. Two neighbouring windows share all but one item at each end.

### The Idea: Incremental Updates

The fix is old and appears in many fields under different names:

* **Moving averages** in statistics and finance smooth noisy series by averaging the most recent values.
* **Sliding window protocols** in networking (TCP is the best-known example) track which packets are "in flight": the window's edges advance as acknowledgements arrive.
* **Signal processing** analyses audio in short overlapping frames that slide through the signal.

In algorithm design, the technique became a standard pattern: keep two indexes, `left` and `right`, plus a summary of what's between them that can be updated in O(1) when an item enters or leaves.

### Why Earlier Approaches Failed

Brute force answers each window independently, so its cost grows with the window size. Precomputing all answers in a table costs memory for every possible window. The sliding window keeps **only the current window's summary**, so it needs one pass and little memory. That's exactly what a phone, a payment SDK or a streaming audio pipeline wants.

> **Clarification:** This chapter's "window" means a contiguous range of items or a span of recent time. It has nothing to do with app windows or the Android `Window` class.

---

## 3. Problem Statement

> **How do we answer a question about every contiguous stretch of a sequence, or about "the recent past", without recomputing each stretch from scratch?**

### EduVerse

* A 7-day rolling average of study minutes for each student, for every day.
* The longest stretch of a lesson the student watched without switching apps.
* A jank monitor: what share of the last 120 frames missed their deadline?
* Keep the AI tutor's conversation within the model's context limit.

### PayFlow

* Velocity rules: no more than 5 payment attempts per card in any 60 seconds.
* Limit how often a user can tap **Resend OTP**.
* Find the shortest run of consecutive payments totalling at least a threshold (a "structuring" fraud signal).
* Track a rolling average of payment latency per bank for routing decisions.

### Engineering Challenge

| Application     | Window | Question |
| --------------- | ------ | -------- |
| Messaging App   | Last N seconds of messages | Is this user spamming? |
| Video Streaming | Last 10 seconds of downloads | What bitrate can we sustain? |
| FinTech App     | Last 60 seconds of attempts | Has this card exceeded its velocity limit? |
| EdTech App      | Last 7 days of study | What's the rolling average? |
| AI Assistant    | Last N tokens of conversation | What fits in the context window? |

Engineers must decide:

* Is the window a fixed **count** of items, a fixed **time span**, or a variable stretch defined by a condition?
* What summary is needed (sum, count, maximum, distinct items), and can it be updated in O(1)?
* Can values be negative or zero? (That breaks some variable-window logic.)
* Must the answer be exact, or is an approximation acceptable for less memory?

---

## 4. Internal Working

### The Window and Its Summary

| Component | Role |
| --------- | ---- |
| `left` | Index of the first item in the window |
| `right` | Index of the last item in the window |
| Summary | What we know about the items between them: a sum, a count, a frequency map, a deque |
| `add(x)` | Update the summary when an item enters at the right |
| `remove(x)` | Update the summary when an item leaves at the left |
| Validity test | For variable windows: does the window currently satisfy the condition? |

<!-- diagram: diagrams/04-window-state.mmd -->
```mermaid
flowchart TB
    W["Window state"]
    subgraph Parts["Parts"]
        direction TB
        L["left · first index inside"]
        R["right · last index inside"]
        A["Summary · sum, counts,<br/>deque or set"]
        L ~~~ R ~~~ A
    end
    W --> Parts
    Parts --> U["add(x) and remove(x)<br/>must both be cheap"]
```

The whole technique depends on `add` and `remove` being cheap. A sum supports both in O(1). A count of each value (a hash map) supports both in O(1) on average. A **maximum** doesn't support `remove` cheaply on its own: if the maximum leaves, what's the next largest? That needs a smarter structure, the monotonic deque, covered below.

### Pattern 1: Fixed-Size Window

The window always holds exactly k items. Each step adds `a[right]` and removes `a[right − k]`:

```
sum = 0
for right in 0 until n:
    sum += a[right]                     // item enters
    if right >= k: sum -= a[right - k]  // item leaves
    if right >= k - 1: record(sum / k)  // a full window
```

<!-- diagram: diagrams/02-fixed-slide.mmd -->
```mermaid
flowchart TB
    subgraph W1["Window at day 1–7"]
        direction LR
        A1["d1"] --- A2["d2 … d7"]
    end
    W1 --> Op["+ d8 · − d1"]
    Op --> W2
    subgraph W2["Window at day 2–8"]
        direction LR
        B1["d2 … d7"] --- B2["d8"]
    end
```

### Pattern 2: Variable-Size Window

The window grows and shrinks to satisfy a condition. The general shape:

```
left = 0
for right in 0 until n:
    add(a[right])
    while window is valid:          // for "shortest valid window"
        record(right - left + 1)
        remove(a[left]); left++
```

<!-- diagram: diagrams/03-variable-window.mmd -->
```mermaid
flowchart TB
    S["right moves forward<br/>add a[right]"] --> Q{"Window valid?"}
    Q -->|"no"| S
    Q -->|"yes"| R["Record the answer"]
    R --> Sh["left moves forward<br/>remove a[left]"]
    Sh --> Q
```

There are two mirror-image forms:

| Goal | Loop shape |
| ---- | ---------- |
| **Shortest** window that satisfies a condition (sum ≥ target) | Grow until valid, then shrink **while still valid**, recording each valid length |
| **Longest** window that satisfies a condition (no repeated items) | Grow; when it becomes invalid, shrink **until valid again**; then record |

Both rely on a property called **monotonicity**: shrinking a valid "longest" window keeps it valid, and growing a valid "shortest" window keeps it valid. A sum of **positive** numbers has this property: adding an item always increases the sum. With **negative numbers** it breaks, because adding an item can decrease the sum, and the window logic can skip the right answer. Problems with negative values need a different tool, usually prefix sums ([Chapter 29](../05-prefix-sum/README.md)).

<!-- diagram: diagrams/05-sequence.mmd -->
```mermaid
sequenceDiagram
    participant R as Right edge
    participant W as Window summary
    participant L as Left edge
    R->>W: add 900, sum 1,700
    Note over W: valid, length 4
    L->>W: remove 200, sum 1,500
    Note over W: still valid, length 3
    L->>W: remove 500, sum 1,000
    Note over W: invalid, grow again
    R->>W: add 300, sum 1,300
```

### Pattern 3: Time-Based Window

When items have timestamps, the window is "everything in the last T seconds". Store timestamps in a queue; on each new event, drop timestamps older than `now − T` from the front:

```
onEvent(now):
    while queue not empty and queue.first <= now - T:
        queue.removeFirst()
    if queue.size < limit:
        queue.addLast(now); allow
    else:
        block
```

<!-- diagram: diagrams/06-time-window.mmd -->
```mermaid
flowchart TB
    E["New payment attempt at t = 61 s"]
    E --> D["Drop timestamps ≤ 61 − 60 = 1 s<br/>from the front of the queue"]
    D --> C{"Attempts left in window #lt; 5?"}
    C -->|"yes"| A["Allow · push 61"]
    C -->|"no"| B["Block · retry later"]
```

This is the **sliding log** rate limiter. It's exact: there are never more than `limit` events in any window of length T. It stores one timestamp per allowed event in the window, so memory is O(limit). The queue is an `ArrayDeque` ([Deque](../../02-data-structures/08-deque/README.md)).

### Pattern 4: Sliding Window Maximum (Monotonic Deque)

"What's the peak latency in the last 60 samples?" needs the maximum of each window. Recomputing it is O(k) per step. A **monotonic deque** does it in O(1) amortized:

* Store **indexes** in a deque, with their values in **decreasing** order from front to back.
* When a new value arrives, pop indexes from the back whose values are `<=` the new value. They can never be the maximum again, because the new value is at least as large and will stay in the window longer.
* Push the new index at the back.
* If the front index has slid out of the window, drop it.
* The front is the current maximum.

<!-- diagram: diagrams/09-monotonic-deque.mmd -->
```mermaid
flowchart TB
    N["New value arrives"] --> P["Pop smaller values from the back<br/>they can never be the maximum again"]
    P --> Push["Push the new index at the back"]
    Push --> F["Drop the front index if it left the window"]
    F --> M["Front = current maximum<br/>O(1) amortized per step"]
```

For latencies `[120, 80, 300, 90, 60, 250, 70, 40]` with a window of 3, the window maxima are `[300, 300, 300, 250, 250, 250]`.

---

## 5. Window Representation

A sliding window isn't a data structure of its own. It's two indexes plus a summary, and the summary's representation decides the cost.

| Summary | Representation | add / remove | Extra space |
| ------- | -------------- | -----------: | ----------: |
| Sum, count, average | One number | O(1) / O(1) | O(1) |
| Distinct items, frequencies | Hash map of counts | O(1) average | O(distinct items) |
| Last N items (fixed count) | Ring buffer | O(1) / O(1) | O(N) |
| Events in the last T seconds | Queue of timestamps | O(1) amortized | O(events in window) |
| Maximum or minimum | Monotonic deque of indexes | O(1) amortized | O(k) |

### Ring Buffers for Fixed-Count Windows

When the window is "the last N samples" and samples arrive as a stream (not an array you can index back into), store them in a **ring buffer**: a fixed-size array with a moving head ([Circular Linked List](../../02-data-structures/05-circular-linked-list/README.md) covers the same circular idea with nodes). The newest sample overwrites the oldest, so there's no shifting and no allocation after setup.

<!-- diagram: diagrams/13-ring-buffer.mmd -->
```mermaid
flowchart TB
    subgraph Ring["capacity 4 · head = 2"]
        direction LR
        S0["s4"] --- S1["s5"] --- S2["s2"] --- S3["s3"]
    end
    Ring --> W["write s6 at head · head = 3<br/>overwrites the oldest sample s2"]
    W --> O["O(1) per sample · no allocation"]
```

### Floating-Point Drift

A running sum of `Double`s accumulates rounding error, because each `+` and `−` rounds to the nearest representable value.

* Usually the error is tiny. In a test that slid a 1,000-item window over a million amounts with two decimal places, the running sum was never more than about 3 × 10⁻⁸ away from a fresh recomputation. That's still enough to make `sum >= limit` give the wrong answer at an exact boundary.
* Occasionally it's catastrophic. With a window of four values of 1.5, a single spike of 10¹⁷ entering the window absorbs the small values (10¹⁷ + 1.5 rounds to 10¹⁷). When the spike leaves, the running sum is **0**, while the true sum is 6, and the error never recovers.

<!-- diagram: diagrams/10-float-drift.mmd -->
```mermaid
flowchart TB
    A["Window of 1.5s · sum 6"] --> S["Spike enters: 1e17<br/>sum ≈ 1e17 · small values lost"]
    S --> L["Spike leaves<br/>sum = 1e17 − 1e17 = 0"]
    L --> W["Running sum 0 · true sum 6<br/>error never recovers"]
    W --> F["Fix: integer units, or<br/>recompute the sum periodically"]
```

Fixes, in order of preference:

* Use **integer units**: paise, milliseconds, bytes. Integer sums are exact (until overflow, so use `Long`).
* If you must use floating point, **recompute** the sum from the window's contents periodically, or after a value much larger than the rest leaves.

### Runtime Caveats

| Runtime | Note |
| ------- | ---- |
| JVM / Android | `ArrayDeque<Long>` boxes each timestamp; for high-rate windows, a `LongArray` ring buffer avoids allocation |
| Dart VM | `ListQueue<int>` from `dart:collection` is a circular buffer; native `int` is 64-bit |
| Swift | No `Deque` in the standard library (`swift-collections` has one); a fixed array with a head index works for fixed-count windows |
| JavaScript / Hermes | `Array.shift()` is O(n) in principle; for large windows keep a head index instead of shifting |

---

## 6. Step-by-Step Execution

PayFlow's fraud team wants the **shortest run of consecutive payments** totalling at least **₹1,500** (many small payments that add up quickly can signal structuring). The payments, in order:

| Index | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| ----- | - | - | - | - | - | - | - |
| Amount (₹) | 200 | 500 | 100 | 900 | 300 | 400 | 100 |

All amounts are positive, so a variable window works.

**Step 1:** `right = 0, 1, 2`. Add 200, 500, 100. Sum = 800. Below 1,500: keep growing. Window = indexes 0..2.

**Step 2:** `right = 3`. Add 900. Sum = 1,700 ≥ 1,500: valid, length 4. Best so far: **4**.

**Step 3:** Shrink. Remove `a[0] = 200`. Sum = 1,500, still valid, length 3 (indexes 1..3). Best so far: **3**.

**Step 4:** Shrink. Remove `a[1] = 500`. Sum = 1,000: invalid. Stop shrinking. Window = indexes 2..3.

**Step 5:** `right = 4, 5`. Add 300 (sum 1,300), then 400 (sum 1,700): valid, length 4 (indexes 2..5). Not better than 3.

**Step 6:** Shrink. Remove 100: sum 1,600, valid, length 3 (indexes 3..5), equal to the best. Remove 900: sum 700, invalid. Window = indexes 4..5.

**Step 7:** `right = 6`. Add 100: sum 800, invalid. The input ends.

**Result:** the shortest qualifying run has length **3** (indexes 1..3: ₹500 + ₹100 + ₹900 = ₹1,500). A brute-force check of every contiguous run gives the same answer.

<!-- diagram: diagrams/07-trace.mmd -->
```mermaid
flowchart TB
    S1["Add 200, 500, 100 · sum 800"] --> S2["Add 900 · sum 1,700 · valid, length 4"]
    S2 --> S3["Remove 200 · sum 1,500 · valid, length 3"]
    S3 --> S4["Remove 500 · sum 1,000 · invalid"]
    S4 --> S5["Add 300, 400 · sum 1,700 · valid, length 4"]
    S5 --> S6["Remove 100 · 1,600 valid, length 3<br/>remove 900 · 700 invalid"]
    S6 --> S7["Add 100 · end · best length 3"]
```

Count the work: `right` moved 7 times, `left` moved 4 times. Eleven window updates for 7 items, against 28 contiguous runs a brute-force search could examine.

---

## 7. Time Complexity

| Pattern | Time | Why |
| ------- | ---: | --- |
| Fixed window (sum, count, average) | O(n) | One add and at most one remove per item |
| Variable window | O(n) amortized | `right` moves n times, `left` moves at most n times |
| Variable window with a hash map | O(n) average | Same, with O(1) average map updates |
| Time-based window (sliding log) | O(1) amortized per event | Each timestamp is pushed once and popped once |
| Sliding window maximum (monotonic deque) | O(n) | Each index is pushed once and popped at most once |
| Brute force, fixed window | O(n·k) | Each of about n windows re-reads k items |
| Brute force, best stretch of any length | O(n²) | About n²/2 contiguous stretches |

### Why a Loop Inside a Loop Can Still Be O(n)

The variable window has a `while` loop inside a `for` loop, which looks like O(n²). But `left` only ever moves forward, and it can't pass `right`. Over the whole run, the inner loop executes at most n times **in total**, not n times per outer iteration. This is **amortized analysis** ([Big O](../../01-computer-science-foundations/04-big-o/README.md#7-time-complexity)): count the total work over the whole run, not the worst single step.

<!-- diagram: diagrams/08-amortized.mmd -->
```mermaid
flowchart TB
    I["n elements"] --> E["right pointer: n moves<br/>each element added once"]
    I --> X["left pointer: at most n moves<br/>each element removed once"]
    E --> T["At most 2n window updates<br/>O(n) even with a nested while loop"]
    X --> T
```

### Measured

Rolling averages with a window of 1,000 over 100,000 doubles, in Node 24 on a laptop (best of five runs):

| Approach | Time |
| -------- | ---: |
| Recompute each window | ~91 ms |
| Sliding window | ~0.18 ms |

That's about 500× faster, close to the ratio predicted by k = 1,000 (each window re-reads 1,000 values instead of touching 2). On a phone's main thread, 91 ms is five dropped frames; 0.18 ms is invisible.

---

## 8. Space Complexity

| Pattern | Extra space | Why |
| ------- | ----------: | --- |
| Fixed window over an array | O(1) | Just the running summary; old values are read back from the array |
| Fixed window over a stream | O(k) | A ring buffer must remember the last k items to subtract them later |
| Variable window with distinct-item counts | O(d) | d = distinct items currently in the window |
| Sliding log rate limiter | O(limit) | At most `limit` timestamps are kept |
| Sliding window maximum | O(k) | The deque holds at most k indexes |

The difference between the array and stream cases matters on mobile. If the data is already in an array, the window can read `a[right − k]` back. If it arrives as a stream (frame timings, sensor samples, network chunks), the window must store what it will later need to remove.

---

## 9. Advantages and Risks

**Advantages:**

* Turns O(n·k) or O(n²) into O(n) for questions about contiguous stretches.
* One pass, so it works on streams that can't be revisited.
* Small, predictable memory: O(1) to O(k).
* The same pattern covers rolling statistics, rate limiting, fraud checks, monitoring and AI context management.

**Risks:**

* **Negative or zero values** break variable windows that rely on sums only growing.
* **Floating-point drift** in running sums; prefer integer units.
* **Summaries that can't be removed from** (max, min, median) need extra structures such as a monotonic deque or two heaps.
* **Off-by-one window boundaries**: is an event exactly T seconds old inside or outside the window? Decide and test it.
* **Library helpers that aren't incremental**: Kotlin's `windowed` re-reads every window.
* **Clock problems** in time-based windows: wall-clock time can jump; use a monotonic clock.
* **Fixed-window counters** allow bursts of up to twice the limit across a boundary.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Average of every window of [k] consecutive values. O(n) time; values in integer units. */
fun rollingAverages(values: LongArray, k: Int): DoubleArray {
    require(k in 1..values.size) { "window must fit the data" }
    val out = DoubleArray(values.size - k + 1)
    var sum = 0L
    for (i in values.indices) {
        sum += values[i]
        if (i >= k) sum -= values[i - k]
        if (i >= k - 1) out[i - k + 1] = sum.toDouble() / k
    }
    return out
}

/**
 * Length of the shortest run of consecutive [amounts] totalling at least [target], or 0 if none.
 * Every amount must be positive, so growing a window always increases its sum.
 */
fun shortestRunAtLeast(amounts: LongArray, target: Long): Int {
    require(amounts.all { it > 0 }) { "amounts must be positive" }
    var best = Int.MAX_VALUE
    var sum = 0L
    var left = 0
    for (right in amounts.indices) {
        sum += amounts[right]
        while (sum >= target) {
            best = minOf(best, right - left + 1)
            sum -= amounts[left++]
        }
    }
    return if (best == Int.MAX_VALUE) 0 else best
}

/** Length of the longest run of consecutive items with no repeats. O(n) average. */
fun <T> longestDistinctRun(items: List<T>): Int {
    val lastSeen = HashMap<T, Int>()
    var left = 0
    var best = 0
    for ((right, item) in items.withIndex()) {
        val prev = lastSeen[item]
        if (prev != null && prev >= left) left = prev + 1   // jump past the earlier copy
        lastSeen[item] = right
        best = maxOf(best, right - left + 1)
    }
    return best
}
```

What happens internally:

* `rollingAverages` keeps one `Long` sum. Integer arithmetic is exact, so there's no drift, and only the division produces a `Double`.
* `shortestRunAtLeast` checks that amounts are positive, because the algorithm is wrong otherwise. The `while` loop runs at most `amounts.size` times in total across the whole function.
* `longestDistinctRun` stores the **last index** of each item, so when a repeat appears, `left` jumps straight past the earlier copy instead of stepping one item at a time. For merchants `A, B, A, C, D, B, C`, the longest run without a repeated merchant is `B, A, C, D`: length 4.

> **Note:** Kotlin's `windowed(7) { it.average() }` looks like a sliding window but re-reads all 7 values at every position, which is O(n·k). Without a transform lambda, it also allocates a new list per window. It's fine for small inputs; use a running sum for large ones.

<!-- diagram: diagrams/11-windowed-pitfall.mmd -->
```mermaid
flowchart TB
    C["minutes.windowed(7) { it.average() }"]
    C --> P["Re-reads all 7 values<br/>at every position"]
    P --> Cost["O(n·k) work<br/>plus a list per window without a transform"]
    C --> Alt["Running sum loop<br/>O(n) · no per-window work"]
```

---

## 11. Dart Example

```dart
import 'dart:collection';

/// Keeps the last [capacity] values and their sum. add() is O(1).
class RollingWindow {
  RollingWindow(this.capacity) : assert(capacity > 0);

  final int capacity;
  final ListQueue<int> _values = ListQueue<int>();
  int _sum = 0;

  void add(int value) {
    _values.addLast(value);
    _sum += value;
    if (_values.length > capacity) {
      _sum -= _values.removeFirst(); // the oldest value leaves
    }
  }

  bool get isFull => _values.length == capacity;
  double get average => _values.isEmpty ? 0 : _sum / _values.length;
}

void main() {
  // EduVerse: daily study minutes for a student.
  const minutes = [30, 45, 0, 60, 20, 15, 50, 40, 35];
  final week = RollingWindow(7);
  for (var day = 0; day < minutes.length; day++) {
    week.add(minutes[day]);
    if (week.isFull) {
      print('Day ${day + 1}: 7-day average ${week.average.toStringAsFixed(1)} min');
    }
  }
}
```

* `ListQueue` is a circular buffer, so `addLast` and `removeFirst` are O(1) amortized.
* The window must **store** the values, because the minutes arrive one day at a time; when day 8 arrives, it needs day 1's value to subtract.
* The sum is an `int` (minutes), so it's exact. Dart's native `int` is 64-bit.
* Output for days 7, 8 and 9: averages of 31.4, 32.9 and 31.4 minutes.

---

## 12. Android Example

### Client-Side Rate Limiting in OkHttp

PayFlow's SDK protects its backend from runaway retry loops in host apps by limiting how often a single device can call the "create payment" endpoint. A sliding log limiter inside an OkHttp `Interceptor` does it:

```kotlin
/** Allows at most [limit] events in any [windowMs]. Thread-safe. */
class SlidingLogLimiter(
    private val limit: Int,
    private val windowMs: Long,
    private val nowMs: () -> Long = { SystemClock.elapsedRealtime() },
) {
    private val times = ArrayDeque<Long>()

    @Synchronized
    fun tryAcquire(): Boolean {
        val now = nowMs()
        while (times.isNotEmpty() && times.first() <= now - windowMs) times.removeFirst()
        if (times.size >= limit) return false
        times.addLast(now)
        return true
    }
}

class CreatePaymentRateLimit(private val limiter: SlidingLogLimiter) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val request = chain.request()
        if (request.url.encodedPath.endsWith("/payments") && !limiter.tryAcquire()) {
            return Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(429)
                .message("Client-side rate limit")
                .body("".toResponseBody(null))
                .build()
        }
        return chain.proceed(request)
    }
}
```

* `SystemClock.elapsedRealtime()` is a **monotonic** clock: it never jumps when the user changes the time or the network updates it, unlike `System.currentTimeMillis()`. A time window computed from wall-clock time can suddenly contain everything or nothing.
* `@Synchronized` matters because OkHttp runs interceptors on whichever threads execute calls. Without it, two calls could both see "4 in the window" and both proceed.
* Returning a synthetic **429** response keeps the host app's error handling uniform. The server must still enforce its own limits; a client-side limiter is a courtesy, not security.
* The clock is injected (`nowMs`) so tests can control time.

---

## 13. Flutter Example

A **jank monitor** reports the share of recent frames that missed their deadline. Flutter delivers frame timings in batches through `SchedulerBinding.addTimingsCallback`; a fixed-count window over the last 120 frames (about 2 seconds at 60 fps) keeps a running count:

<!-- diagram: diagrams/12-jank-monitor.mmd -->
```mermaid
flowchart TB
    F["FrameTiming batch arrives"] --> Add["Add each frame to a 120-frame window"]
    Add --> Ev["Evict the oldest frame when full"]
    Ev --> C["Keep a running count of frames<br/>over the 16.7 ms budget"]
    C --> R["Janky share = count / window size<br/>O(1) per frame"]
```

```dart
import 'dart:collection';

import 'package:flutter/foundation.dart';
import 'package:flutter/scheduler.dart';

class JankMonitor extends ChangeNotifier {
  JankMonitor({this.windowSize = 120, this.budget = const Duration(microseconds: 16667)});

  final int windowSize;
  final Duration budget;
  final ListQueue<bool> _slow = ListQueue<bool>();
  int _slowCount = 0;

  double get jankyShare => _slow.isEmpty ? 0 : _slowCount / _slow.length;

  void start() => SchedulerBinding.instance.addTimingsCallback(_onTimings);

  void _onTimings(List<FrameTiming> timings) {
    for (final t in timings) {
      final isSlow = t.totalSpan > budget;
      _slow.addLast(isSlow);
      if (isSlow) _slowCount++;
      if (_slow.length > windowSize && _slow.removeFirst()) _slowCount--;
    }
    notifyListeners();
  }

  @override
  void dispose() {
    SchedulerBinding.instance.removeTimingsCallback(_onTimings);
    super.dispose();
  }
}
```

* Each frame enters the window once and leaves once, and `_slowCount` is adjusted by at most one on each, so processing a batch is O(batch size), however large the window.
* `removeTimingsCallback` in `dispose` matters: the scheduler holds a reference to the callback, and through it to the monitor. Forgetting it leaks the monitor and keeps it running.
* `notifyListeners()` runs once per batch, not per frame, so a debug overlay listening to the monitor rebuilds rarely.
* The 16.7 ms budget assumes 60 Hz. On 120 Hz displays the budget is about 8.3 ms; a production monitor should read the display's refresh rate.

---

## 14. iOS Example

EduVerse estimates download throughput to choose a video quality for offline downloads. It keeps the last N chunk measurements in a fixed-size **ring buffer**:

```swift
/// The last `capacity` samples and their running sum. All operations are O(1).
struct RingWindow {
    private var samples: [Int]
    private var head = 0          // where the next sample goes
    private(set) var count = 0
    private(set) var sum = 0

    init(capacity: Int) {
        precondition(capacity > 0)
        samples = Array(repeating: 0, count: capacity)
    }

    mutating func add(_ value: Int) {
        if count == samples.count {
            sum -= samples[head]      // overwrite the oldest sample
        } else {
            count += 1
        }
        samples[head] = value
        sum += value
        head = (head + 1) % samples.count
    }

    var average: Double { count == 0 ? 0 : Double(sum) / Double(count) }
}

final class ThroughputEstimator {
    private var bytesPerSecond = RingWindow(capacity: 10)

    func record(bytes: Int, seconds: Double) {
        guard seconds > 0 else { return }
        bytesPerSecond.add(Int(Double(bytes) / seconds))
    }

    var estimate: Double { bytesPerSecond.average }
}

let estimator = ThroughputEstimator()
for (bytes, seconds) in [(500_000, 1.0), (750_000, 1.5), (200_000, 1.0)] {
    estimator.record(bytes: bytes, seconds: seconds)
}
print(estimator.estimate)   // (500,000 + 500,000 + 200,000) / 3 = 400,000.0
```

* `RingWindow` is a **struct** (a value type). Its `samples` array is allocated once in `init` and reused forever, so adding a sample never allocates. `mutating` marks the methods that change it.
* Because the estimator owns its `RingWindow` as a stored property, there's a single owner, so Swift's copy-on-write never needs to copy the array.
* Bytes are `Int`, so the sum is exact; only `average` converts to `Double`.
* A time-based variant would store `(timestamp, bytes)` pairs and evict by age, using a monotonic clock such as `ContinuousClock` or `DispatchTime.now()`, never `Date()`.

---

## 15. React Native Example

```ts
import { useCallback, useEffect, useRef, useState } from 'react';

/** Allows at most `limit` actions in any `windowMs`. Returns whether the action may run now. */
export function useSlidingLimit(limit: number, windowMs: number) {
  const times = useRef<number[]>([]);
  const [blockedUntil, setBlockedUntil] = useState<number | null>(null);

  const tryAcquire = useCallback((): boolean => {
    const now = performance.now(); // monotonic, unlike Date.now()
    const q = times.current;
    while (q.length > 0 && q[0] <= now - windowMs) q.shift(); // at most `limit` items: cheap
    if (q.length >= limit) {
      setBlockedUntil(q[0] + windowMs); // when the oldest attempt leaves the window
      return false;
    }
    q.push(now);
    return true;
  }, [limit, windowMs]);

  // Re-enable the button once the window has moved on.
  useEffect(() => {
    if (blockedUntil === null) return;
    const id = setTimeout(() => setBlockedUntil(null), Math.max(0, blockedUntil - performance.now()));
    return () => clearTimeout(id); // cleanup on unmount or when blockedUntil changes
  }, [blockedUntil]);

  return { tryAcquire, blocked: blockedUntil !== null };
}
```

Used for PayFlow's **Resend OTP** button: `const { tryAcquire, blocked } = useSlidingLimit(3, 60_000)`, then call `tryAcquire()` before requesting a new code and disable the button while `blocked`.

* The timestamps live in a `useRef`, so recording a tap doesn't re-render; only crossing into the blocked state does.
* `q.shift()` is O(n) in principle, but the queue never holds more than `limit` (3) timestamps. For a large window, keep a head index instead.
* `performance.now()` is monotonic, so changing the device clock can't reset the limit.
* The `useEffect` cleanup clears the timer if the component unmounts or the block changes, so no timer fires on an unmounted component. The array lives in the JS heap; nothing crosses to native code.

---

## 16. FinTech Example

### Velocity Rules: Three Ways to Count

"No more than 5 attempts per card per minute" can be implemented three ways:

| Approach | How it counts | Memory per card | Accuracy |
| -------- | ------------- | --------------: | -------- |
| **Fixed window counter** | Count per calendar minute; reset at :00 | 2 numbers | Allows up to 2× the limit across a boundary |
| **Sliding log** | Store each attempt's timestamp; count those in the last 60 s | Up to `limit` timestamps | Exact |
| **Sliding window counter** | Current minute's count + previous minute's count × the fraction of it still in the window | 3 numbers | Approximate, smooths the boundary |

<!-- diagram: diagrams/14-fixed-vs-sliding.mmd -->
```mermaid
flowchart TB
    L["Limit: 5 attempts per minute"]
    L --> FW["Fixed windows<br/>5 at 0:59 · 5 at 1:00"]
    L --> SW["Sliding window<br/>looks back 60 s from now"]
    FW --> FR["10 attempts in 2 seconds allowed"]
    SW --> SR["6th attempt within 60 s blocked"]
```

The fixed-window flaw: 5 attempts at 0:59 and 5 at 1:00 fall in different calendar minutes, so all 10 are allowed within 2 seconds. A fraudster testing stolen card numbers can exploit exactly that.

The sliding window counter estimates the count as `current + previous × (1 − elapsed / 60)`. At 1:15, with 4 attempts in the previous minute and 2 so far in this one, the estimate is 2 + 4 × 0.75 = 5, so the next attempt is blocked. It assumes the previous minute's attempts were spread evenly, which is why it's approximate.

For a fraud rule on one card, the sliding log is cheap (at most 5 timestamps) and exact, so it's the natural choice. For millions of keys on a server, where memory per key matters, the sliding window counter is a common compromise.

### Integer Money in Running Totals

"Total spend in the last 24 hours exceeds ₹50,000" is a time-based sliding sum. Keep amounts in `Long` paise. With `Double` rupees, drift can make a total of exactly ₹50,000.00 read as 49,999.999999… or 50,000.000001…, and the rule fires, or doesn't, on the wrong payment.

---

## 17. EdTech Example

| EduVerse situation | Window |
| ------------------ | ------ |
| 7-day rolling study average | Fixed count of 7 days; running integer sum |
| Longest focused stretch without app switches | Variable window over a lesson's event log |
| Weekly streak: was every day in the last 7 active? | Fixed window with a count of active days; streak holds when count = 7 |
| Quiz anti-cheat: answers submitted too quickly in a row | Time-based window over answer timestamps |
| Live class chat slow mode: 1 message per 10 seconds per student | Sliding log of size 1 |

The streak example shows how flexible the summary can be: it's a **count of active days** in the window, updated by +1 when an active day enters and −1 when one leaves. The streak holds when the count equals 7. No need to scan seven days each time.

---

## 18. AI Example

### The Conversation Context Window

An LLM can only read a limited number of tokens at once: its **context window**. EduVerse's AI tutor keeps a conversation going by sliding a window over the history: the system prompt is always kept, then as many of the most recent turns as fit in the token budget; older turns are dropped or replaced with a short summary.

<!-- diagram: diagrams/15-context-window.mmd -->
```mermaid
flowchart TB
    H["System prompt · always kept"]
    H --> W["Recent turns that fit the budget"]
    W --> N["New student question"]
    O["Oldest turns"] --> Sum["Dropped or summarized"]
    N --> M["Send to the model"]
```

```kotlin
data class Turn(val role: String, val text: String, val tokens: Int)

/** Most recent turns that fit in [budget] tokens after the system prompt, in chronological order. */
fun fitContext(history: List<Turn>, systemTokens: Int, budget: Int): List<Turn> {
    var used = systemTokens
    var start = history.size
    while (start > 0 && used + history[start - 1].tokens <= budget) {
        used += history[start - 1].tokens
        start--
    }
    return history.subList(start, history.size)
}
```

* The window grows **backwards** from the newest turn until the next turn wouldn't fit. Token counts are integers, computed once per turn when it's added, so building the window is O(turns kept).
* Some model architectures apply the same idea inside the model: Mistral 7B, for example, uses **sliding window attention**, where each token attends only to a fixed number of recent tokens.

### Streaming Audio

On-device speech recognition and wake-word detection read the microphone in short, overlapping frames, commonly 25 ms windows advanced every 10 ms, kept in a ring buffer. Each new frame is processed as it arrives, and audio older than the model needs is overwritten, so memory stays constant however long the microphone is open.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a frame-rendering health metric for an app, you would track the share of slow frames over a rolling window of recent frames instead of a lifetime average that hides regressions. |
| **Stripe** | If designing an SDK that protects an API from runaway retry loops, you would use a sliding log limiter on a monotonic clock and still rely on the server's limits for enforcement. |
| **Razorpay** | If designing card velocity rules, you would avoid fixed calendar-minute counters because they allow twice the limit across a boundary. |
| **PhonePe** | If designing "Resend OTP" throttling, you would keep a small sliding log per device and show the user exactly when the next attempt becomes available. |
| **Juspay** | If designing routing that prefers healthier banks, you would compare banks' success rates over a sliding window of recent attempts rather than all-time totals. |
| **Physics Wallah** | If designing slow mode for live-class chat, you would keep one timestamp per student and allow a new message only once the window has passed. |
| **Teachmint** | If designing a rolling attendance percentage for parents, you would maintain an integer count of present days over the last 30 school days instead of recounting. |

---

## 20. Architecture Insight

A sliding window is the default answer to "what's happening **recently**?". The design questions are about what "recently" means and how exact the answer must be.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Exact vs approximate | Sliding log: exact, memory grows with the limit | Sliding counter or fixed window: tiny memory, approximate |
| Count window vs time window | Last N items: simple, but its time span varies | Last T seconds: meaningful to people, needs timestamps |
| Window vs exponential average | Window average: forgets old data abruptly | EMA: O(1) memory, old data fades gradually |
| Client vs server enforcement | Client limiter: fast feedback, saves requests | Server limiter: authoritative, can't be bypassed |

<!-- diagram: diagrams/16-ema-vs-window.mmd -->
```mermaid
flowchart TB
    Q["Smooth a noisy signal"] --> W["Sliding window average<br/>O(k) memory · exact last k"]
    Q --> E["Exponential moving average<br/>avg = α·x + (1 − α)·avg"]
    W --> WR["Old samples drop out all at once"]
    E --> ER["O(1) memory · old samples fade"]
```

How experienced teams apply this:

* **Use a monotonic clock** for every time window (`SystemClock.elapsedRealtime`, `ContinuousClock`, `performance.now()`).
* **Use integer units** in running sums, and recompute floating-point sums periodically if you can't.
* **Define boundaries explicitly**: is an event exactly T old inside the window? Write the test.
* **Pick the window to match the decision**: a 2-second jank window for a debug overlay, a 5-minute window for alerts, a 7-day window for a learning report.
* **Enforce on the server, smooth on the client**: client-side windows improve UX and reduce load; server-side windows protect the system.

Experienced engineers ask:

> "Recent according to which clock, over what span — and does it need to be exact?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's checkout SDK runs inside thousands of merchant apps. A bug in one merchant's app retries the **Pay** call in a tight loop, hammering PayFlow's servers. The SDK team wants a client-side limit: at most **5 Pay attempts per checkout session in any 60 seconds**.

**Should the team:**

* **Option A** — Use a fixed-window counter: count attempts per calendar minute and reset the count each minute?
* **Option B** — Use a sliding log: keep the timestamps of recent attempts and count those in the last 60 seconds?

<!-- diagram: diagrams/17-limiter-decision.mmd -->
```mermaid
flowchart TB
    S["Limit Pay retries:<br/>5 per 60 s per checkout"] --> D{"Which limiter?"}
    D -->|"Option A"| A["Fixed-window counter"]
    D -->|"Option B"| B["Sliding log of timestamps"]
    A --> AR["2 integers · up to 10 attempts<br/>in 2 s across a boundary"]
    B --> BR["At most 5 timestamps<br/>exact: never more than 5 in any 60 s"]
```

**Discussion:** Option A is the smallest possible implementation: a minute number and a counter. But its accuracy problem is exactly the case it's meant to stop. A retry loop that starts at 0:59 gets 5 attempts before the minute ends and 5 more right after, so 10 requests leave the device within about 2 seconds. A limit that doubles at every minute boundary doesn't protect the server.

Option B stores at most 5 timestamps per session and is exact: there are never more than 5 attempts in any 60-second span. Each check drops expired timestamps from the front of a deque, which is O(1) amortized. Using a monotonic clock means a device clock change can't reset it, and the SDK can tell the merchant app precisely when the next attempt will be allowed (when the oldest timestamp turns 60 seconds old).

Production teams choose **Option B**. With a limit this small, exactness costs almost nothing. The approximate options earn their place on servers tracking millions of keys, where 3 numbers per key instead of up to `limit` timestamps adds up. Either way, the server keeps its own limits, because a client-side limiter only protects against honest bugs, not against attackers.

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

* A sliding window keeps a summary of a contiguous range and updates it as items enter on the right and leave on the left, instead of recomputing each window.
* Fixed windows (rolling sums and averages) are O(n); variable windows that expand and shrink are O(n) amortized, because each item enters and leaves once.
* Variable windows over sums need positive values; negative values break the logic.
* Time-based windows use a queue of timestamps: the sliding log rate limiter is exact with O(limit) memory, while fixed-window counters allow 2× bursts across boundaries.
* A monotonic deque gives the sliding window maximum in O(n).
* Use integer units and monotonic clocks; floating-point running sums drift, and in a bad case lose small values permanently.
* Measured: rolling averages over 100,000 values with a 1,000-wide window took ~91 ms recomputed and ~0.18 ms sliding.

**Next chapters:** [Two Pointers](../04-two-pointers/README.md) · [Prefix Sum](../05-prefix-sum/README.md) · [Deque](../../02-data-structures/08-deque/README.md)

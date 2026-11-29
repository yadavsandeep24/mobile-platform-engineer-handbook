# Chapter 35 – Greedy

> **Volume 3 – Algorithms**
>
> *"Take the best option in front of you and never look back — but only when you can prove that's safe."*

---

## 1. Introduction

EduVerse has one professional recording studio for live classes. On Monday, eight teachers request it:

| Class | Time |
| ----- | ---- |
| Physics | 9:00–10:30 |
| Maths | 9:30–10:00 |
| Chemistry | 10:00–11:00 |
| Biology | 10:15–12:00 |
| English | 11:00–12:00 |
| History | 11:30–13:00 |
| Art | 12:00–13:00 |
| Music | 12:30–13:30 |

Classes can't overlap. How do you schedule **as many classes as possible**?

You could try every combination ([Backtracking](../10-backtracking/README.md)), but that's 2⁸ = 256 subsets here and grows exponentially. There's a much simpler rule: **repeatedly accept the class that finishes earliest**, skipping any that clash with what's already accepted. That picks Maths (ends 10:00), then Chemistry (10:00–11:00), English (11:00–12:00) and Art (12:00–13:00): **four classes**, and no schedule can do better.

<!-- diagram: diagrams/01-studio.mmd -->
```mermaid
flowchart TB
    R["8 class requests, 9:00–13:30"] --> Q{"Which to accept?"}
    Q --> G["Repeatedly take the class<br/>that finishes earliest"]
    G --> A["Maths · Chemistry · English · Art<br/>4 classes, the maximum"]
```

That's a **greedy algorithm**: at each step, make the choice that looks best right now, commit to it, and never reconsider. Greedy algorithms are usually the simplest and fastest possible solutions, typically a sort followed by one pass.

The catch is that "looks best right now" is often wrong. Picking the class that **starts** earliest, or the **shortest** class, sounds just as reasonable, and both give fewer classes on some inputs. Greedy algorithms are only correct for problems with a special structure, and part of the skill is proving (or testing) that the structure is there.

This chapter teaches when greedy works, how to prove it, the classic problems where it's optimal (interval scheduling, making change, Huffman coding, minimum spanning trees, Dijkstra's algorithm), and the famous cases where it fails.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what makes an algorithm greedy, and the two properties that make it correct.
* Solve interval scheduling and interval partitioning, and prove the greedy choice with an exchange argument.
* Recognize where greedy fails (non-canonical coins, 0/1 knapsack) and switch to DP or search.
* Use greedy algorithms for change-making, deadline scheduling, batching and line breaking.
* Test a greedy rule against an exact solver when you can't prove it.
* Recognize greedy choices in AI systems (greedy decoding, BPE tokenization) and their trade-offs.

---

## 2. Why Was the Greedy Approach Invented?

### The Problem: Optimization at Scale

Many problems ask for the **best** solution: the most classes, the fewest coins, the cheapest network, the shortest code. Exhaustive search finds the best answer but takes exponential time. People needed methods that were fast enough to use on real problems, ideally with proof that they were still optimal.

### Origins

Several of the most important algorithms of the 1950s are greedy:

* **Kruskal's algorithm** (Joseph Kruskal, 1956) and **Prim's algorithm** (Robert Prim, 1957) build a minimum spanning tree (the cheapest way to connect every node of a network) by repeatedly adding the cheapest safe edge.
* **Dijkstra's shortest-path algorithm** (Edsger Dijkstra, published 1959) repeatedly settles the closest unsettled node ([BFS](../08-bfs/README.md#4-internal-working)).
* **Huffman coding** (David Huffman, 1952) builds optimal prefix codes for compression by repeatedly merging the two least frequent symbols.
* **Jackson's rule** (James R. Jackson, 1955) shows that ordering jobs by earliest deadline minimizes the maximum lateness.

The theory of **matroids**, developed from the 1930s and connected to greedy algorithms by Jack Edmonds and others in the 1970s, explained precisely which problems greedy algorithms solve optimally.

### Why Not Always Search?

Exhaustive search is exact but exponential. Dynamic programming ([Chapter 36](../12-dynamic-programming/README.md)) is exact and often polynomial, but needs tables of subproblem answers. When the greedy properties hold, greedy is exact **and** the cheapest of the three: usually O(n log n) for a sort plus a single pass, with O(1) extra memory.

> **Clarification:** "Greedy" isn't a single algorithm; it's a design strategy, like divide and conquer. Each greedy algorithm has its own rule for "best right now", and its own proof (or lack of one).

---

## 3. Problem Statement

> **When can we build an optimal solution by repeatedly making the locally best choice, and what do we do when we can't?**

### EduVerse

* Schedule the most live classes into one studio.
* Find the minimum number of rooms for all requested classes.
* Fit the most lessons into the free storage before a student's flight.
* Order upload jobs so the worst-delayed one is delayed as little as possible.

### PayFlow

* Give change or refunds in the fewest notes and coins at a kiosk.
* Route each payment to the gateway most likely to succeed right now.
* Pack payout instructions into batches under a bank's file-size limit.
* Order settlement jobs by deadline.

### Engineering Challenge

| Application     | Greedy rule | Optimal? |
| --------------- | ----------- | -------- |
| Messaging App   | Send queued messages in order of deadline | Yes, for minimizing maximum lateness |
| Video Streaming | Highest bitrate that fits current bandwidth | A heuristic: can cause rebuffering later |
| FinTech App     | Largest note first when giving change | Yes for rupee denominations; not for every coin system |
| EdTech App      | Earliest-finishing class first | Yes, for the maximum number of classes |
| AI Assistant    | Most likely next token (greedy decoding) | No: fast, but can miss better completions |

Engineers must decide:

* What exactly is being optimized (count, total value, worst case)?
* Is there a proof that the greedy choice is safe, or only intuition?
* If greedy isn't optimal, is it close enough, and how would we know?
* Is the greedy choice myopic in a system that changes in response to it?

---

## 4. Internal Working

### The Greedy Template

```
greedy(candidates):
    sort candidates by the greedy rule
    solution = empty
    for c in candidates:
        if c is compatible with solution:
            solution.add(c)          // commit; never undone
    return solution
```

<!-- diagram: diagrams/02-greedy-loop.mmd -->
```mermaid
flowchart TB
    S["Sort candidates by the greedy rule"] --> T["Take the next candidate"]
    T --> Q{"Compatible with choices so far?"}
    Q -->|"yes"| C["Commit to it"]
    Q -->|"no"| X["Discard it forever"]
    C --> T
    X --> T
```

| Component | Role |
| --------- | ---- |
| Greedy rule | The order in which candidates are considered (earliest finish, largest coin, cheapest edge) |
| Compatibility check | Can this candidate join the solution without breaking a constraint? |
| Commitment | Choices are never revisited: no backtracking |

### When Greedy Is Correct

Two properties together guarantee optimality:

<!-- diagram: diagrams/03-two-properties.mmd -->
```mermaid
flowchart TB
    G["Greedy is optimal when"]
    subgraph P["both hold"]
        direction TB
        A["Greedy-choice property<br/>some optimal solution starts<br/>with the greedy choice"]
        B["Optimal substructure<br/>the rest is an optimal solution<br/>of the smaller problem"]
        A ~~~ B
    end
    G --> P
```

* **Greedy-choice property:** there's an optimal solution that includes the greedy choice. So committing to it can't rule out the best answer.
* **Optimal substructure:** after making the greedy choice, what remains is a smaller instance of the same problem, and an optimal solution to it, combined with the greedy choice, is optimal overall.

### Proving It: The Exchange Argument

For interval scheduling with "earliest finish first":

* Take **any** optimal schedule, and let X be its first class.
* Let E be the class that finishes earliest overall. E finishes no later than X.
* Replace X with E. Every other class in the schedule started after X ended, so it also starts after E ends: no new clashes, and the schedule has the same size.
* So some optimal schedule starts with E, and the greedy choice is safe. Repeating the argument on the classes that start after E ends proves the whole algorithm.

<!-- diagram: diagrams/04-exchange.mmd -->
```mermaid
flowchart TB
    O["Any optimal schedule<br/>first class X"] --> S["Replace X with E,<br/>the earliest-finishing class"]
    S --> W["E ends no later than X<br/>so nothing after it clashes"]
    W --> R["Still valid, same size<br/>so taking E first is safe"]
```

### Plausible Rules That Fail

The proof depends on the specific rule. In a test on 2,000 random small instances, compared against the exact optimum from exhaustive search:

<!-- diagram: diagrams/06-wrong-rules.mmd -->
```mermaid
flowchart TB
    T["2,000 random small instances"] --> F["Earliest finish<br/>0 failures"]
    T --> S["Earliest start<br/>375 failures"]
    T --> D["Shortest class<br/>48 failures"]
```

| Greedy rule | Instances where it scheduled fewer classes than possible |
| ----------- | --------------------------------------------------------: |
| Earliest finish | 0 of 2,000 |
| Shortest class | 48 of 2,000 |
| Earliest start | 375 of 2,000 |

"Earliest start" fails when one long early class blocks several short ones; "shortest first" fails when a short class straddles two others that would both fit.

### Classic Greedy Algorithms

| Problem | Greedy rule | Optimal? |
| ------- | ----------- | -------- |
| Interval scheduling (max classes) | Earliest finish | Yes |
| Interval partitioning (min rooms) | By start time, reuse the room that frees up earliest | Yes |
| Minimizing maximum lateness | Earliest deadline first | Yes |
| Change-making | Largest denomination first | Only for canonical coin systems |
| Fractional knapsack | Highest value per unit weight | Yes |
| 0/1 knapsack | Highest value per unit weight | **No** |
| Minimum spanning tree | Cheapest safe edge (Kruskal, Prim) | Yes |
| Shortest paths, non-negative weights | Closest unsettled node (Dijkstra) | Yes |
| Huffman coding | Merge the two least frequent symbols | Yes |

### How Greedy Choices Are Made

<!-- diagram: diagrams/05-sequence.mmd -->
```mermaid
sequenceDiagram
    participant G as Greedy
    participant S as Schedule
    G->>S: Maths ends 10:00 · accept
    G->>S: Physics starts 9:00 · reject
    G->>S: Chemistry 10:00–11:00 · accept
    G->>S: Biology starts 10:15 · reject
    G->>S: English 11:00–12:00 · accept
    G->>S: History starts 11:30 · reject
    G->>S: Art 12:00–13:00 · accept
    G->>S: Music starts 12:30 · reject
```

---

## 5. Greedy Representation

Most greedy algorithms are "sort, then scan", so their representation is a sorted array plus whatever tracks the solution so far.

| Problem | Sort by | State during the scan |
| ------- | ------- | --------------------- |
| Interval scheduling | End time | End time of the last accepted interval |
| Interval partitioning | Start time | Min-heap of room end times ([Heap](../../02-data-structures/13-heap/README.md)) |
| Earliest deadline first | Deadline | Current time |
| Change-making | Denomination, descending | Remaining amount |
| Kruskal's MST | Edge weight | Union-Find of connected components ([Union-Find](../../02-data-structures/17-union-find/README.md)) |
| Huffman coding | Frequency (repeatedly) | Min-heap of subtrees |

### Exact Comparisons

Greedy decisions compare values, so exactness matters:

* Use integer minutes or milliseconds for times, so "ends at 10:00" and "starts at 10:00" compare equal. With floating-point hours, 10.0 can come out as 9.999999, and two touching classes look like a clash.
* Decide whether touching intervals (one ends exactly when the next starts) are compatible; for rooms and studios they usually are.
* Use integer paise for money.

### Stability and Ties

When two candidates tie under the greedy rule (two classes ending at 13:00), the algorithm still produces an optimal **count**, but which classes are chosen depends on the tie-break. If the choice is visible to users, make the tie-break explicit (earlier request first, or a priority) so results are reproducible ([Sorting](../02-sorting/README.md#20-architecture-insight)).

### Runtime Caveats

| Runtime | Note |
| ------- | ---- |
| JVM / Android | `sortedBy` is stable; `PriorityQueue` gives the min-heap for room assignment |
| Dart | `List.sort` isn't stable: add tie-breakers; `PriorityQueue` is in `package:collection` |
| Swift | `sorted(by:)` with a strict `<`; no standard heap (a sorted array or `swift-collections` `Heap`) |
| JavaScript | `sort` needs a numeric comparator; no built-in heap |

---

## 6. Step-by-Step Execution

Schedule the eight studio requests from the introduction with **earliest finish first**.

**Step 1: Sort by end time.** Maths (10:00), Physics (10:30), Chemistry (11:00), Biology (12:00), English (12:00), History (13:00), Art (13:00), Music (13:30). (Ties keep request order.)

**Step 2:** **Maths** 9:30–10:00. Nothing accepted yet: **accept**. Studio free from 10:00.

**Step 3:** **Physics** 9:00–10:30 starts before 10:00: **reject**.

**Step 4:** **Chemistry** 10:00–11:00 starts at 10:00, when the studio becomes free: **accept**. Free from 11:00.

**Step 5:** **Biology** 10:15–12:00: starts before 11:00, **reject**.

**Step 6:** **English** 11:00–12:00: **accept**. Free from 12:00.

**Step 7:** **History** 11:30–13:00: **reject**.

**Step 8:** **Art** 12:00–13:00: **accept**. Free from 13:00.

**Step 9:** **Music** 12:30–13:30: **reject**.

**Result:** Maths, Chemistry, English, Art: **4 classes**. Checking all 256 subsets confirms that no schedule fits more than 4.

| Step | Class | Time | Studio free from | Decision |
| ---: | ----- | ---- | ---------------- | -------- |
| 2 | Maths | 9:30–10:00 | — | accept |
| 3 | Physics | 9:00–10:30 | 10:00 | reject |
| 4 | Chemistry | 10:00–11:00 | 10:00 | accept |
| 5 | Biology | 10:15–12:00 | 11:00 | reject |
| 6 | English | 11:00–12:00 | 11:00 | accept |
| 7 | History | 11:30–13:00 | 12:00 | reject |
| 8 | Art | 12:00–13:00 | 12:00 | accept |
| 9 | Music | 12:30–13:30 | 13:00 | reject |

**How many studios would fit every class?** Sweeping all start and end times and counting how many classes are running at once gives a maximum of **3** (for example at 10:15, when Physics, Chemistry and Biology overlap). So 3 studios are necessary, and the interval partitioning algorithm shows 3 are enough.

<!-- diagram: diagrams/10-rooms.mmd -->
```mermaid
flowchart TB
    E["Sort all start and end times"] --> S["Sweep: +1 at a start, −1 at an end"]
    S --> M["Peak count = 3"]
    M --> R["3 rooms, and a min-heap of room<br/>end times assigns each class"]
```

---

## 7. Time Complexity

| Algorithm | Time | Why |
| --------- | ---: | --- |
| Interval scheduling | O(n log n) | Sort by end time, then one O(n) pass |
| Interval partitioning | O(n log n) | Sort, plus O(log n) heap operations per interval |
| Earliest deadline first | O(n log n) | Sort by deadline |
| Change-making (k denominations) | O(k) | One division per denomination |
| Kruskal's MST | O(E log E) | Sort edges; near-constant Union-Find operations |
| Dijkstra (binary heap) | O((V + E) log V) | Heap operations per edge |
| Huffman coding | O(n log n) | n − 1 merges, each with heap operations |

### Why Greedy Is Fast

Every candidate is considered once and either committed or discarded. There's no backtracking and no table of subproblems. The sort usually dominates the cost.

### Measured: Greedy vs Exact

Greedy by value per unit is exact when items can be split (fractional knapsack), but only a heuristic when each item is all or nothing (0/1 knapsack):

<!-- diagram: diagrams/09-knapsack.mmd -->
```mermaid
flowchart TB
    K["Fill 1,000 MB with the most valuable lessons"] --> F["Could take part of a lesson<br/>greedy by value per MB is optimal"]
    K --> Z["Whole lessons only<br/>greedy got 86, the best is 90"]
    Z --> D["Use dynamic programming"]
```

For filling 2,000 MB with the most valuable of 200 random lessons (a 0/1 knapsack, where greedy isn't guaranteed optimal), in Node 24 on a laptop:

| Approach | Time | Total value |
| -------- | ---: | ----------: |
| Greedy by value per MB | ~0.04 ms | 1,770 |
| Dynamic programming (exact) | ~0.5 ms | 1,786 |

Greedy was 0.9% short of optimal on this random instance, about 10× faster, and both are far below anything a user would notice. On small, unlucky inputs the gap can be much bigger: the [Design Decision Lab](#21-design-decision-lab) shows greedy reaching 86 where 90 was possible.

---

## 8. Space Complexity

| Algorithm | Extra space |
| --------- | ----------: |
| Interval scheduling | O(1) beyond the sort |
| Interval partitioning | O(rooms) for the heap |
| Change-making | O(1) |
| Kruskal | O(V) for Union-Find |
| Huffman | O(n) for the heap and tree |

The sort itself may need O(n) (TimSort) or O(log n) (in-place quicksort for primitives).

---

## 9. Advantages and Risks

**Advantages:**

* Simple, fast (often O(n log n)) and memory-light.
* Provably optimal for an important family of problems.
* Easy to explain to users and stakeholders ("we always pick the class that ends first").
* A strong baseline heuristic even when it isn't optimal.

**Risks:**

* **Silently suboptimal** when the greedy-choice property doesn't hold; nothing in the output warns you.
* **Plausible but wrong rules**: earliest start, shortest first, best value per unit for 0/1 choices.
* **Coin systems that aren't canonical** make largest-first change wrong.
* **Myopia in dynamic systems**: always choosing the best option now can change the system so it's worse later (routing everything to one gateway).
* **Floating-point comparisons** turn touching intervals into clashes.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
data class Booking(val name: String, val startMin: Int, val endMin: Int)   // minutes since midnight

/** Maximum set of non-overlapping bookings (touching is allowed). O(n log n). */
fun maxNonOverlapping(bookings: List<Booking>): List<Booking> {
    val chosen = mutableListOf<Booking>()
    var freeFrom = Int.MIN_VALUE
    for (b in bookings.sortedBy { it.endMin }) {        // stable: ties keep request order
        if (b.startMin >= freeFrom) {
            chosen += b
            freeFrom = b.endMin
        }
    }
    return chosen
}

/** Assigns every booking a room, using the minimum number of rooms. O(n log n). */
fun assignRooms(bookings: List<Booking>): Map<Booking, Int> {
    val rooms = HashMap<Booking, Int>()
    val busyUntil = java.util.PriorityQueue<Pair<Int, Int>>(compareBy({ it.first }, { it.second }))  // (endMin, room)
    var roomCount = 0
    for (b in bookings.sortedBy { it.startMin }) {
        val earliest = busyUntil.peek()
        val room = if (earliest != null && earliest.first <= b.startMin) {
            busyUntil.poll().second                       // reuse the room that frees up first
        } else {
            roomCount += 1
            roomCount - 1                                 // open a new room
        }
        rooms[b] = room
        busyUntil.add(b.endMin to room)
    }
    return rooms
}

fun main() {
    fun t(h: Int, m: Int = 0) = h * 60 + m
    val requests = listOf(
        Booking("Physics", t(9), t(10, 30)), Booking("Maths", t(9, 30), t(10)),
        Booking("Chemistry", t(10), t(11)), Booking("Biology", t(10, 15), t(12)),
        Booking("English", t(11), t(12)), Booking("History", t(11, 30), t(13)),
        Booking("Art", t(12), t(13)), Booking("Music", t(12, 30), t(13, 30)),
    )
    println(maxNonOverlapping(requests).map { it.name })        // [Maths, Chemistry, English, Art]
    println(assignRooms(requests).values.max() + 1)              // 3 rooms
}
```

What happens internally:

* `maxNonOverlapping` is the template: sort by end time, keep the time the studio becomes free, accept anything starting at or after it. Times are integer minutes, so 10:00 = 10:00 exactly.
* `assignRooms` processes bookings by start time and keeps a min-heap of `(endTime, room)`. If the room that frees up earliest is free by this booking's start, reuse it; otherwise open a new room. The number of rooms opened equals the maximum overlap, which is the minimum possible.
* `PriorityQueue` is a binary heap: `peek` is O(1), `poll` and `add` are O(log n). The comparator includes the room number so ties are deterministic.

---

## 11. Dart Example

PayFlow's kiosks give cash refunds. With Indian denominations, taking the largest note or coin first always uses the fewest pieces:

<!-- diagram: diagrams/07-coins-ok.mmd -->
```mermaid
flowchart TB
    A["Refund ₹1,388"] --> N["500 · 500 · 200 · 100 · 50<br/>20 · 10 · 5 · 2 · 1"]
    N --> C["10 notes and coins<br/>checked optimal for every amount to ₹5,000"]
```

```dart
/// Notes and coins in rupees, largest first.
const rupeeDenominations = [500, 200, 100, 50, 20, 10, 5, 2, 1];

/// Greedy change: how many of each denomination to give for [amount] rupees.
Map<int, int> makeChange(int amount, [List<int> denominations = rupeeDenominations]) {
  assert(amount >= 0);
  final result = <int, int>{};
  var remaining = amount;
  for (final d in denominations) {
    final count = remaining ~/ d;
    if (count > 0) {
      result[d] = count;
      remaining -= count * d;
    }
  }
  assert(remaining == 0, 'denominations must include 1');
  return result;
}

/// Exact minimum number of pieces by dynamic programming, to verify the greedy rule.
List<int> minPieces(int maxAmount, List<int> denominations) {
  final best = List<int>.filled(maxAmount + 1, 1 << 30)..[0] = 0;
  for (var v = 1; v <= maxAmount; v++) {
    for (final d in denominations) {
      if (d <= v && best[v - d] + 1 < best[v]) best[v] = best[v - d] + 1;
    }
  }
  return best;
}

void main() {
  print(makeChange(1388)); // {500: 2, 200: 1, 100: 1, 50: 1, 20: 1, 10: 1, 5: 1, 2: 1, 1: 1}

  final exact = minPieces(5000, rupeeDenominations);
  final greedyIsOptimal = [
    for (var v = 0; v <= 5000; v++) makeChange(v).values.fold(0, (a, b) => a + b) == exact[v],
  ].every((ok) => ok);
  print('Greedy optimal for every amount up to ₹5,000: $greedyIsOptimal'); // true

  final odd = [4, 3, 1];
  print(makeChange(6, odd)); // {4: 1, 1: 2}: 3 coins, but 3 + 3 uses only 2
}
```

* ₹1,388 needs 10 pieces: two ₹500 notes and one of each smaller denomination.
* `minPieces` is the exact answer by dynamic programming. Comparing it with greedy for every amount up to ₹5,000 is the "test against an exact solver" technique from [Section 20](#20-architecture-insight); for the rupee system they agree everywhere.
* A coin system where greedy is always optimal is called **canonical**. The system {1, 3, 4} isn't: for 6, greedy gives 4 + 1 + 1, while 3 + 3 is better. Any app that supports custom denominations (vouchers, loyalty points) must not assume greedy works.

<!-- diagram: diagrams/08-coins-fail.mmd -->
```mermaid
flowchart TB
    A["Pay 6 with coins 1, 3, 4"] --> G["Greedy: 4 + 1 + 1<br/>3 coins"]
    A --> O["Optimal: 3 + 3<br/>2 coins"]
    G --> L["Greedy is only safe for<br/>canonical coin systems"]
```

---

## 12. Android Example

### Fitting the Most Lessons into Free Storage

Before a flight, a student wants **as many lessons as possible** downloaded. If the goal is the **count** of lessons, taking the smallest lessons first is optimal (exchange argument: swapping any chosen lesson for a smaller unchosen one never uses more space):

```kotlin
data class LessonFile(val id: Long, val bytes: Long)

/** The most lessons that fit in [freeBytes]: smallest first. O(n log n). */
fun maxLessonsThatFit(lessons: List<LessonFile>, freeBytes: Long): List<LessonFile> {
    var used = 0L
    return lessons.sortedBy { it.bytes }.takeWhile { lesson ->
        (used + lesson.bytes <= freeBytes).also { fits -> if (fits) used += lesson.bytes }
    }
}

fun enqueueDownloads(context: Context, lessons: List<LessonFile>) {
    val stat = StatFs(context.filesDir.path)
    val keepFree = 200L * 1024 * 1024                              // leave headroom for the OS and app
    val budget = (stat.availableBytes - keepFree).coerceAtLeast(0)
    val requests = maxLessonsThatFit(lessons, budget).map { lesson ->
        OneTimeWorkRequestBuilder<DownloadLessonWorker>()
            .setInputData(workDataOf("lessonId" to lesson.id))
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.UNMETERED).build())
            .build()
    }
    WorkManager.getInstance(context).enqueue(requests)
}
```

* `takeWhile` stops at the first lesson that doesn't fit: once sorted by size, every later lesson is at least as large, so none of them can fit either.
* `StatFs.availableBytes` reports space available to the app; keeping headroom avoids filling the device completely.
* If the goal changes to "the most **valuable** lessons" (by priority), smallest-first is no longer correct, and neither is "best value per MB first"; that's a 0/1 knapsack, covered in the [Design Decision Lab](#21-design-decision-lab).

### Earliest Deadline First for Uploads

Assignment uploads have deadlines. When the network returns after being offline, uploading in order of **earliest deadline** minimizes the worst lateness (Jackson's rule). With WorkManager, that's enqueueing a chain in deadline order, or prioritizing by deadline in your own queue.

<!-- diagram: diagrams/11-edf.mmd -->
```mermaid
flowchart TB
    J["Uploads with deadlines"] --> S["Sort by deadline"]
    S --> R["Run in that order"]
    R --> L["Maximum lateness is as small<br/>as any order can make it"]
```

---

## 13. Flutter Example

PayFlow's merchant app uploads receipt images in batches, and the API accepts at most 10 MB per request. **First-fit decreasing** (sort files from largest to smallest, put each into the first batch where it fits) is a greedy heuristic for this **bin packing** problem:

<!-- diagram: diagrams/12-first-fit.mmd -->
```mermaid
flowchart TB
    F["Files: 6 · 5 · 4 · 3 · 2 MB<br/>batch limit 10 MB"] --> FF["First fit, largest first"]
    FF --> B["Batch 1: 6 + 4 · Batch 2: 5 + 3 + 2"]
    B --> N["Good in practice; bin packing<br/>in general is NP-hard"]
```

```dart
import 'package:flutter/foundation.dart';

class PendingFile {
  const PendingFile(this.name, this.bytes);
  final String name;
  final int bytes;
}

/// Groups files into batches of at most [limit] bytes using first-fit decreasing.
/// Not always optimal (bin packing is NP-hard), but fast and close in practice.
List<List<PendingFile>> batchFiles(List<PendingFile> files, int limit) {
  final sorted = [...files]..sort((a, b) {
      final c = b.bytes.compareTo(a.bytes);
      return c != 0 ? c : a.name.compareTo(b.name); // deterministic ties
    });
  final batches = <List<PendingFile>>[];
  final used = <int>[];
  for (final f in sorted) {
    if (f.bytes > limit) throw ArgumentError('${f.name} exceeds the per-request limit');
    final i = used.indexWhere((u) => u + f.bytes <= limit);
    if (i == -1) {
      batches.add([f]);
      used.add(f.bytes);
    } else {
      batches[i].add(f);
      used[i] += f.bytes;
    }
  }
  return batches;
}

class UploadQueue extends ChangeNotifier {
  List<List<PendingFile>> batches = const [];

  void plan(List<PendingFile> files) {
    batches = batchFiles(files, 10 * 1024 * 1024);
    notifyListeners();
  }
}
```

* For files of 6, 5, 4, 3 and 2 MB, it makes two batches, 6 + 4 and 5 + 3 + 2, which is optimal here (the total is 20 MB, so at least two 10 MB batches are needed).
* Bin packing is NP-hard, so no fast algorithm is always optimal. First-fit decreasing is known to stay within a small constant factor of the optimum (roughly 11/9 of the optimal number of bins, plus a small constant), which is why it's a standard choice.
* The check for a single oversized file matters: greedy can't fix an impossible input, so it should say so clearly.

---

## 14. iOS Example

Text views break paragraphs into lines. The common approach is greedy: put as many words on the current line as fit, then start a new line. TeX, by contrast, uses the **Knuth–Plass** algorithm, a dynamic programming approach that minimizes the total raggedness of the whole paragraph.

<!-- diagram: diagrams/13-line-breaking.mmd -->
```mermaid
flowchart TB
    T["Paragraph"] --> G["Greedy: fill each line, then break"]
    T --> O["Optimal: minimize total raggedness<br/>dynamic programming, as in TeX"]
    G --> GR["Fast, used by most UI text views"]
    O --> OR["More even lines, more work"]
```

```swift
/// Greedy line breaking: fill each line with as many words as fit in `width` characters.
func greedyLines(_ text: String, width: Int) -> [String] {
    var lines: [String] = []
    var current = ""
    for word in text.split(separator: " ") {
        if current.isEmpty {
            current = String(word)
        } else if current.count + 1 + word.count <= width {
            current += " " + word
        } else {
            lines.append(current)
            current = String(word)
        }
    }
    if !current.isEmpty { lines.append(current) }
    return lines
}

/// Total badness: sum of squared trailing spaces on every line except the last.
func raggedness(_ lines: [String], width: Int) -> Int {
    lines.dropLast().reduce(0) { $0 + (width - $1.count) * (width - $1.count) }
}

let text = "aaa bb cc ddddd"
let greedy = greedyLines(text, width: 6)
print(greedy, raggedness(greedy, width: 6))            // ["aaa bb", "cc", "ddddd"] 16
let balanced = ["aaa", "bb cc", "ddddd"]
print(raggedness(balanced, width: 6))                  // 10
```

* With a width of 6, greedy fills the first line completely ("aaa bb"), which strands "cc" alone on the second line. The balanced layout ("aaa" / "bb cc" / "ddddd") has less total raggedness (10 versus 16), but finding it requires looking ahead, which is exactly what dynamic programming does.
* Greedy is O(n) and good enough for most UI text, where speed and predictability matter more than typographic perfection. `word.count` counts Swift `Character`s (grapheme clusters), so emoji and accented letters count as one, though real layout measures rendered widths, not characters.

---

## 15. React Native Example

When the app opens, PayFlow prefetches merchant logos and receipt thumbnails within a data budget. Each item has an estimated value (how likely the user is to view it) and a size. Greedy by value per byte is a quick, reasonable heuristic for this 0/1 choice:

```ts
import { useEffect } from 'react';

export type Prefetch = { url: string; bytes: number; value: number };

/** Picks items by value per byte until the budget is used. A heuristic for a 0/1 knapsack. */
export function choosePrefetch(items: readonly Prefetch[], budgetBytes: number): Prefetch[] {
  const sorted = [...items].sort((a, b) => b.value / b.bytes - a.value / a.bytes || a.url.localeCompare(b.url));
  const out: Prefetch[] = [];
  let used = 0;
  for (const item of sorted) {
    if (used + item.bytes <= budgetBytes) {
      out.push(item);
      used += item.bytes;
    }
  }
  return out;
}

export function usePrefetch(items: readonly Prefetch[], budgetBytes: number, fetchImage: (url: string, signal: AbortSignal) => Promise<void>) {
  useEffect(() => {
    const controller = new AbortController();
    for (const item of choosePrefetch(items, budgetBytes)) {
      fetchImage(item.url, controller.signal).catch(() => {}); // best effort
    }
    return () => controller.abort(); // stop prefetching when the screen goes away
  }, [items, budgetBytes, fetchImage]);
}
```

* Unlike `takeWhile`, the loop keeps scanning after an item doesn't fit, because a later, smaller item might still fit in the remaining budget.
* For prefetching, a slightly suboptimal choice costs almost nothing, so a fast greedy heuristic is the right trade. For money or anything a user is promised, use an exact method.
* The `AbortController` cleanup cancels in-flight fetches on unmount. The image bytes are downloaded and cached by native code; only the plan lives in the JS heap.

---

## 16. FinTech Example

### Where Greedy Is Exactly Right

* **Change and refunds in rupees:** largest denomination first is optimal for the Indian system, verified above for every amount up to ₹5,000.
* **Deadlines:** ordering settlement or payout jobs by earliest deadline minimizes the worst lateness.
* **Minimum spanning tree:** connecting branch offices or ATMs with the cheapest set of links is Kruskal's or Prim's algorithm.

### Where Greedy Is a Heuristic

**Payment routing.** "Send each payment to the gateway with the highest recent success rate" is greedy and myopic. If every payment goes to the best gateway, its load rises and its success rate can fall; meanwhile the system stops learning how the alternatives are doing.

<!-- diagram: diagrams/15-myopic.mmd -->
```mermaid
flowchart TB
    G["Route every payment to the<br/>gateway with the best success rate now"] --> O["Its load spikes"]
    O --> D["Success rate drops"]
    D --> F["Fix: weight by recent data,<br/>keep some traffic exploring alternatives"]
```

Production routers temper greedy choices: weight recent data more heavily, cap the share of traffic any gateway receives, and keep a small fraction of traffic exploring alternatives so their success rates stay current. This is the exploration/exploitation trade-off from multi-armed bandit problems.

**Batching payouts.** Packing payout instructions into bank files with a size limit is bin packing: first-fit decreasing is a good heuristic, as in the Flutter example.

---

## 17. EdTech Example

| EduVerse situation | Greedy rule | Optimal? |
| ------------------ | ----------- | -------- |
| Most live classes in one studio | Earliest finish first | Yes |
| Fewest rooms for all classes | Sort by start; reuse the earliest-free room | Yes |
| Most lessons in free storage | Smallest first | Yes, for the count |
| Most valuable lessons in free storage | Value per MB first | No: use DP |
| Uploads after coming back online | Earliest deadline first | Yes, for maximum lateness |
| Revision: weakest topic first | Lowest mastery score first | A heuristic: no single "optimal" here |

The last row is a reminder that many product decisions have no precise optimum. Greedy rules are still valuable there because they're simple to explain to students and teachers.

---

## 18. AI Example

### Greedy Decoding

When a language model generates text, **greedy decoding** picks the single most likely token at every step. It's fast and deterministic (the same prompt gives the same output), which is useful for tests and for short, factual completions.

<!-- diagram: diagrams/14-greedy-decoding.mmd -->
```mermaid
flowchart TB
    P["Prompt"] --> T1["Most likely token"]
    T1 --> T2["Most likely next token"]
    T2 --> R["Fast and deterministic<br/>can repeat itself or miss a better overall answer"]
    R --> A["Alternatives: sampling, beam search"]
```

But it's greedy in the algorithmic sense: the most likely next token doesn't always lead to the most likely or best **overall** answer, and greedy decoding is known to fall into repetitive loops. Alternatives trade speed for quality: **sampling** with temperature, top-k or top-p adds controlled randomness ([Sorting](../02-sorting/README.md#18-ai-example)), and **beam search** keeps several candidate sequences instead of one. EduVerse's tutor uses greedy decoding for short, structured outputs (extracting a date from a question) and sampling for explanations.

### Greedy Tokenizer Training

**Byte-pair encoding (BPE)**, used to build many language models' tokenizers, is trained greedily: start from individual characters or bytes, and repeatedly merge the most frequent adjacent pair into a new token. Each merge is the locally best choice, and the result isn't guaranteed to be the best possible vocabulary, but the method is simple, fast and works well in practice.

### Huffman Coding

Compressing model weights or cached data sometimes uses entropy coding. **Huffman coding** builds an optimal prefix code greedily, by repeatedly merging the two least frequent symbols: a rare case where a simple greedy rule is provably optimal.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a meeting-room booking assistant, you would compute the minimum number of rooms with the interval-partitioning greedy algorithm and a min-heap of end times. |
| **Adyen** | If designing payment routing, you would avoid sending all traffic to the currently best acquirer, keeping caps and exploration so success-rate estimates stay accurate. |
| **Razorpay** | If designing payout file generation with size limits, you would pack instructions with first-fit decreasing and validate oversized items separately. |
| **PhonePe** | If designing cash-back or voucher denominations, you would check whether the denominations are canonical before using largest-first change. |
| **Paytm** | If designing kiosk refunds in cash, you would use largest-denomination-first, verified against an exact solver for every supported amount. |
| **Physics Wallah** | If designing studio scheduling for live classes, you would accept requests by earliest finish time to fit the most classes. |
| **Teachmint** | If designing an offline download planner, you would choose smallest-first when maximizing lesson count and switch to dynamic programming when maximizing priority. |

---

## 20. Architecture Insight

Greedy algorithms are the cheapest solutions in this volume, and the easiest to get subtly wrong. The discipline is to know **which kind of greedy** you've got: a proven optimum or a heuristic.

<!-- diagram: diagrams/16-prove-or-test.mmd -->
```mermaid
flowchart TB
    G["Candidate greedy rule"] --> P{"Proof by exchange argument?"}
    P -->|"yes"| U["Use it"]
    P -->|"no"| T["Compare with brute force<br/>on thousands of small inputs"]
    T --> D{"Any mismatch?"}
    D -->|"no"| U2["Use it, documented as tested"]
    D -->|"yes"| X["Use DP, search, or accept as a heuristic"]
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Speed vs optimality | Greedy: O(n log n), maybe suboptimal | DP or search: exact, more time or memory |
| Proven vs tested | Exchange-argument proof | Brute-force comparison on many small inputs |
| Static vs dynamic system | Greedy choice on fixed data | Choices that change the data (routing, pricing) need feedback and exploration |
| Simple vs perfect | Greedy line breaks, batching | DP line breaks, optimal packing |

How experienced teams apply this:

* **Write down the objective** precisely (count, total value, worst lateness) before choosing a rule; the correct greedy rule depends on it.
* **Prove or test.** If there's no exchange argument, compare the greedy rule with an exact solver on thousands of small random inputs, as this chapter did for interval rules and coin systems.
* **Label heuristics as heuristics** in code and documentation, so nobody later relies on them being optimal.
* **Watch for feedback loops**: greedy choices that change the system (routing, recommendations) need caps and exploration.

Experienced engineers ask:

> "Can I prove that the locally best choice is always part of a best solution — and if not, how far off can it be?"

---

## 21. Design Decision Lab

**Scenario:** Before a flight, a student has 1,000 MB free and eight lessons to choose from, each with a size and a priority score from the study planner:

| Lesson | Size (MB) | Priority |
| ------ | --------: | -------: |
| Unit test prep | 600 | 60 |
| Algebra I | 500 | 45 |
| Algebra II | 500 | 45 |
| Geometry | 300 | 20 |
| Trigonometry | 250 | 18 |
| Statistics | 200 | 12 |
| Revision quiz | 50 | 5 |
| Formula sheet | 20 | 3 |

The product spec says: "Download the best set of lessons that fits."

**Should the team:**

* **Option A** — Use a greedy rule (smallest first, or highest priority per MB first)?
* **Option B** — Solve it exactly with dynamic programming (0/1 knapsack over megabytes)?

<!-- diagram: diagrams/17-download-decision.mmd -->
```mermaid
flowchart TB
    S["Fill 1,000 MB before a flight"] --> Q{"What should be maximized?"}
    Q -->|"number of lessons"| A["Greedy smallest first<br/>provably optimal: 5 lessons"]
    Q -->|"total priority"| B["0/1 knapsack DP<br/>90 vs greedy's 86 · ~0.5 ms for 200 lessons"]
```

**Discussion:** The first job is to pin down "best", because the right algorithm depends on it.

If "best" means **the most lessons**, smallest-first is provably optimal: Formula sheet, Revision quiz, Statistics, Trigonometry and Geometry, **5 lessons** in 820 MB, and no set of 6 fits. Greedy is the right answer, and there's nothing to gain from anything more complex.

If "best" means **the most total priority**, greedy fails. Priority per MB first picks Formula sheet, Unit test prep, Revision quiz and Trigonometry: **86 points**. Dynamic programming finds Algebra I + Algebra II: **90 points**, using all 1,000 MB. The greedy rule committed to the large Unit test prep early, and the leftover 400 MB couldn't hold either Algebra lesson. Exact DP over 1,000 MB is tiny: for 200 lessons and 2,000 MB it took about 0.5 ms in a test.

Production teams choose by objective: **Option A (smallest first)** for "most lessons", and **Option B (DP)** for "most priority", because exactness costs half a millisecond. Greedy-by-ratio would usually be close (0.9% off on a random 200-lesson test), but "usually close" isn't worth it when the exact answer is this cheap. The lesson: a greedy algorithm is only as correct as the match between its rule and the objective.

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

* A greedy algorithm repeatedly makes the locally best choice and never reconsiders; it's usually a sort plus one pass, O(n log n).
* It's optimal when the greedy-choice property and optimal substructure hold, which an exchange argument proves.
* Earliest finish first maximizes non-overlapping intervals (0 failures in 2,000 tests); earliest start and shortest first fail on some inputs (375 and 48).
* Interval partitioning needs as many rooms as the maximum overlap; earliest deadline first minimizes maximum lateness.
* Largest-first change is optimal for rupee denominations (checked to ₹5,000) but not for systems like {1, 3, 4}; value-per-unit greedy is optimal for fractional knapsack but not 0/1.
* Greedy decoding, BPE training and routing are greedy heuristics; know their failure modes.
* Prove the rule or test it against an exact solver, and label heuristics as heuristics.

**Next chapters:** [Dynamic Programming](../12-dynamic-programming/README.md) · [Backtracking](../10-backtracking/README.md) · [Heap](../../02-data-structures/13-heap/README.md)

# Chapter 19 – TreeSet

> **Volume 2 – Data Structures**
>
> *"Keep things sorted, and the neighbors tell you everything."*

---

## 1. Introduction

EduVerse lets students book one-to-one sessions with a tutor. The tutor already has sessions at 9:00–10:00, 11:00–12:00, and 14:00–15:00. A student asks for 10:30–11:30.

Does it overlap an existing session? The obvious approach compares the new request with every booking: O(n). A tutor with a full term of bookings has hundreds.

But existing bookings never overlap each other. Sorted by start time, the only bookings that could clash with the new one are its two **neighbors**: the last booking starting at or before 10:30 (9:00–10:00, which ends in time) and the first booking starting at or after 10:30 (11:00–12:00, which starts before 11:30 — a conflict).

A **sorted set** — `TreeSet` in Kotlin and Java — keeps unique elements in order and finds those neighbors in O(log n). It's the set counterpart of the [TreeMap](../11-treemap/README.md) from Chapter 18, just as a [HashSet](../10-hashset/README.md) is the counterpart of a HashMap.

<!-- diagram: diagrams/01-booking-conflict.mmd -->
```mermaid
flowchart TB
    N["new booking<br/>10:30–11:30"] --> F["floor · booking starting<br/>at or before 10:30<br/>9:00–10:00"]
    N --> C["ceiling · booking starting<br/>at or after 10:30<br/>11:00–12:00"]
    F --> OK["ends 10:00 ≤ 10:30 ✓"]
    C --> X["starts 11:00 < 11:30 ✗<br/>conflict"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how a sorted set is built on a balanced binary search tree.
* Use first, last, floor, ceiling, higher, lower, pollFirst, and range views.
* Detect interval conflicts in O(log n) by checking only neighbors.
* Maintain the top k elements and the earliest pending item.
* Choose between `TreeSet`, `HashSet`, a heap, and a sorted array.
* Recognize the limits of sorted sets, such as rank queries and duplicates.

---

## 2. Why Was the TreeSet Invented?

### The Problem: Sets Without Order

A hash set answers "is x present?" in O(1), but it can't answer "what's the smallest element?", "what's the next element after x?", or "which elements fall between a and b?" — its elements are scattered across buckets.

### The Idea: A Sorted Map Without Values

Once balanced binary search trees existed (Chapter 18), a sorted set was the natural next step: store each element as a key in a balanced tree and ignore the value. Java's `TreeSet` does exactly that — it wraps a `TreeMap`. Every element is unique (according to the comparator), and every operation is O(log n).

### Why It Matters on Mobile

Mobile apps are full of time-ordered, unique data: reminder times, booked slots, days with homework, sync checkpoints. A sorted set handles "what's next?" and "does this overlap?" without scanning — and without resorting after every change.

> **Clarification:** A sorted set keeps **one** copy of each element. If you need duplicates in sorted order (a multiset), store counts in a `TreeMap<E, Int>` or add a unique tiebreaker to each element.

---

## 3. Problem Statement

> **How can a program keep unique elements in sorted order and quickly find the smallest, largest, and nearest elements, and elements in a range?**

### EduVerse

Tutor booking conflicts; days that have homework due ("next deadline"); unique, sorted topic tags for a filter bar; the earliest upcoming reminder.

### PayFlow

Detecting a repeat payment to the same payee for the same amount within two minutes; scheduled payment dates; the top 10 merchants by spend.

### Engineering Challenge

| Application     | Sorted set of | Query |
| --------------- | ------------- | ----- |
| Messaging App | Unread message timestamps | Oldest unread (first) |
| Video Streaming | Downloaded segment indexes | Next missing segment |
| FinTech App | Payment timestamps per payee + amount | Any within ±2 min? (floor/ceiling) |
| EdTech App | Booked intervals | Does a new booking overlap? |
| AI Assistant | Candidate scores | Keep the best k |

Engineers must decide:

* Is order needed, or just membership (hash set)?
* What's the comparator, and does it treat distinct elements as equal?
* Are duplicates possible?
* Is only the minimum needed (a [heap](../13-heap/README.md) may be simpler and faster)?

---

## 4. Internal Working

### A Sorted Set Is a Sorted Map with Only Keys

| Set operation | Underlying tree operation |
| ------------- | ------------------------- |
| `add(x)` | `put(x, PRESENT)`; return whether x was new |
| `contains(x)` | Search the tree |
| `remove(x)` | Delete from the tree |
| iterate | In-order traversal |

<!-- diagram: diagrams/02-backed-by-treemap.mmd -->
```mermaid
flowchart TB
    S["TreeSet.add(x)"] --> M["treeMap.put(x, PRESENT)"]
    M --> T["red-black tree<br/>ordered by comparator"]
    T --> O["iteration in sorted order"]
```

The balanced tree from Chapter 18 does all the work: searching follows one root-to-leaf path, and red-black rebalancing keeps the height O(log n) ([TreeMap §4](../11-treemap/README.md#4-internal-working)).

<!-- diagram: diagrams/03-sorted-unique.mmd -->
```mermaid
flowchart TB
    In["add 70, 40, 85, 40, 55"] --> S["sorted set"]
    S --> Out["40 · 55 · 70 · 85"]
    S --> D["second 40 ignored"]
```

### Navigation Operations

| Operation | Returns |
| --------- | ------- |
| `first()` / `last()` | Smallest / largest element |
| `floor(x)` / `ceiling(x)` | Largest ≤ x / smallest ≥ x |
| `lower(x)` / `higher(x)` | Largest < x / smallest > x |
| `pollFirst()` / `pollLast()` | Remove and return the smallest / largest |
| `headSet(x)` / `tailSet(x)` / `subSet(a, b)` | Live views of ranges |
| `descendingSet()` | Reverse-order view |

<!-- diagram: diagrams/04-navigation.mmd -->
```mermaid
flowchart TB
    S["set: 10 · 20 · 30 · 40 · 50"] --> A["first 10 · last 50"]
    S --> B["floor 35 → 30<br/>ceiling 35 → 40"]
    S --> C["headSet 30 → 10, 20<br/>tailSet 30 → 30, 40, 50"]
    S --> D["pollFirst → removes 10"]
```

### Range Views Are Live

`subSet`, `headSet`, and `tailSet` don't copy elements. They return views backed by the same tree: changes to the set appear in the view, and iterating the view walks the tree from the range's start. Creating a view is O(1); iterating it is O(log n + k).

<!-- diagram: diagrams/07-range-views.mmd -->
```mermaid
flowchart TB
    S["exam dates set"] --> V["subSet(1 Mar, 31 Mar)"]
    V --> W["live view<br/>no copy"]
    W --> U["adding 15 Mar to the set<br/>appears in the view"]
```

### Interval Conflicts: Why Only Neighbors Matter

If the existing intervals don't overlap one another and are sorted by start time, a new interval can only overlap the interval just before it (which might extend past the new start) or the one just after it (which might begin before the new end). Every interval further away is separated from the new one by one of these neighbors.

<!-- diagram: diagrams/06-why-neighbors.mmd -->
```mermaid
flowchart TB
    A["bookings don't overlap<br/>each other"] --> B["anything before the floor<br/>ends before the floor starts"]
    B --> C["anything after the ceiling<br/>starts after the ceiling"]
    C --> D["check 2 bookings, not n<br/>O(log n)"]
```

---

## 5. TreeSet Representation

| Platform | Sorted set | Notes |
| -------- | ---------- | ----- |
| Kotlin / Java | `TreeSet`, `sortedSetOf()`, `toSortedSet()` | Red-black tree; `NavigableSet` API |
| Dart | `SplayTreeSet` | Splay tree; no neighbor queries — use `SplayTreeMap.firstKeyAfter` / `lastKeyBefore` |
| Swift | No standard sorted set | Sorted array with binary-search insertion |
| JavaScript | No built-in sorted set | Sorted array, or `Set` + sort for small data |
| SQLite | Unique index | `UNIQUE` constraint + `ORDER BY` |

On the JVM, each element costs a `TreeMap.Entry` node (key, value, left, right, parent, color) — more than a `HashSet` entry and far more than an array slot.

### The Comparator Defines Uniqueness

A `TreeSet` decides equality with its comparator, not `equals`. If `compare(a, b) == 0`, the second element is treated as a duplicate and silently **not added**. Two bookings with the same start time but different tutors would collide in a set ordered only by start. Always add a tiebreaker on a unique field.

---

## 6. Step-by-Step Execution

Bookings as minutes since midnight, in a set ordered by start time: [540, 600) = 9:00–10:00, [660, 720) = 11:00–12:00, [840, 900) = 14:00–15:00. Intervals are half-open: a booking ending at 10:00 doesn't clash with one starting at 10:00.

```kotlin
import java.util.TreeSet

data class Booking(val start: Int, val end: Int, val id: String)

class TutorCalendar {
    private val bookings = TreeSet(compareBy<Booking>({ it.start }, { it.id }))

    /** Books [start, end) if it doesn't overlap an existing booking. O(log n). */
    fun tryBook(start: Int, end: Int, id: String): Boolean {
        val probe = Booking(start, end, id)
        val before = bookings.floor(probe)                    // starts at or before `start`
        val after = bookings.ceiling(probe)                   // starts at or after `start`
        if (before != null && before.end > start) return false
        if (after != null && after.start < end) return false
        return bookings.add(probe)
    }
}
```

<!-- diagram: diagrams/05-conflict-trace.mmd -->
```mermaid
flowchart TB
    E["existing: 9:00–10:00 · 11:00–12:00 · 14:00–15:00"] --> N1
    N1["try 10:30–11:30"] --> N1F["floor 9:00–10:00 ends 10:00 ✓"]
    N1F --> N1C["ceiling 11:00–12:00 starts before 11:30 ✗"]
    N1C --> R1["reject"]
    E --> N2["try 10:00–11:00"]
    N2 --> N2C["floor ends 10:00 ✓ · ceiling starts 11:00 ✓"]
    N2C --> R2["book"]
```

**Step 1:** Request [630, 690) — 10:30–11:30.

**Step 2:** `floor(probe)` walks the tree to the largest booking ≤ the probe: [540, 600).

**Step 3:** It ends at 600, which is ≤ 630, so there's no overlap on the left.

**Step 4:** `ceiling(probe)` finds the smallest booking ≥ the probe: [660, 720).

**Step 5:** It starts at 660, which is < 690 — the new booking would still be running. **Conflict → reject.**

**Step 6:** Request [600, 660) — 10:00–11:00. The floor [540, 600) ends at 600 ≤ 600 ✓. The ceiling [660, 720) starts at 660 ≥ 660 ✓.

**Step 7:** No conflict → `add` inserts it in O(log n), and the set is now [540, 600), [600, 660), [660, 720), [840, 900).

Two tree lookups and one insertion per request: O(log n), however many bookings the tutor has.

---

## 7. Time Complexity

| Operation | TreeSet | HashSet | Sorted array | Binary heap |
| --------- | ------: | ------: | -----------: | ----------: |
| add | O(log n) | O(1) avg | O(n) | O(log n) |
| remove(x) | O(log n) | O(1) avg | O(n) | O(n) |
| contains | O(log n) | O(1) avg | O(log n) | O(n) |
| first / min | O(log n) | O(n) | O(1) | O(1) |
| pollFirst | O(log n) | O(n) | O(n) (or O(1) from the end) | O(log n) |
| floor / ceiling | O(log n) | O(n) | O(log n) | O(n) |
| range of k | O(log n + k) | O(n) | O(log n + k) | O(n) |

### Why O(log n)

Every operation follows one path through a balanced tree of height O(log n). `first()` walks left from the root; `pollFirst()` walks left and then deletes, rebalancing with O(1) rotations.

### TreeSet or Heap?

If you only ever need the **minimum** (or maximum), a [heap](../13-heap/README.md) is simpler, more compact (an array), and has O(1) peek. A sorted set wins when you also need to remove arbitrary elements, look up neighbors, iterate in order, or reject duplicates.

### Rank Queries Aren't O(log n)

"What's my position on the leaderboard?" requires counting elements smaller than x. `headSet(x).size` walks the elements, O(k). An **order-statistic tree** stores subtree sizes in each node and answers rank queries in O(log n), but the standard libraries don't provide one — servers often use Redis sorted sets, which do.

<!-- diagram: diagrams/11-rank.mmd -->
```mermaid
flowchart TB
    Q["rank of score 870?"] --> TS["TreeSet<br/>headSet(870).size"]
    TS --> Slow["O(k) count"]
    Q --> OS["order-statistic tree<br/>subtree sizes in nodes"]
    OS --> Fast["O(log n)"]
```

---

## 8. Space Complexity

| Structure | Memory |
| --------- | ------ |
| `TreeSet` | O(n): one tree node per element |
| `HashSet` | O(n): one hash node per element + bucket array |
| Sorted array | O(n): one slot per element |
| `TreeMap<E, Int>` multiset | O(distinct elements) |

Sorted sets that grow with time — payment timestamps, seen reminders — need pruning: `headSet(cutoff).clear()` removes everything older than a cutoff — one O(log n) tree deletion per removed element, so O(k log n) for k elements.

---

## 9. Advantages and Risks

**Advantages:**

* Unique elements, always sorted.
* O(log n) neighbor, extreme, and range queries.
* Live range views without copying.
* O(log n) worst case regardless of input.

**Risks:**

* **Comparator collisions** — distinct elements with `compare == 0` are silently dropped.
* **Mutable elements** — changing a field the comparator reads corrupts the order.
* **Slower than a hash set** for plain membership.
* **No duplicates** — wrong for multisets without a tiebreaker or counts.
* **No fast rank** — `headSet(x).size` is O(k).
* **Not thread-safe** — use `ConcurrentSkipListSet` for concurrent access.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
import java.util.TreeSet

data class Candidate(val text: String, val score: Double)

/** Keeps the [k] highest-scoring candidates. */
class TopK(private val k: Int) {
    private val set = TreeSet(compareBy<Candidate>({ it.score }, { it.text }))

    fun offer(c: Candidate) {
        set.add(c)
        if (set.size > k) set.pollFirst()       // drop the lowest score
    }

    fun best(): List<Candidate> = set.descendingSet().toList()
}

fun main() {
    val top = TopK(2)
    listOf(Candidate("a", 0.4), Candidate("b", 0.9), Candidate("c", 0.7), Candidate("d", 0.9))
        .forEach(top::offer)
    println(top.best().map { it.text })         // [d, b] — two candidates tied at 0.9, ordered by text
}
```

What happens internally:

* The comparator orders by score, then by text, so two candidates with the same score are both kept.
* `pollFirst()` removes the minimum in O(log n), keeping the set at k elements.
* `descendingSet()` is a reverse-order view, not a copy.

<!-- diagram: diagrams/10-top-k.mmd -->
```mermaid
flowchart TB
    C["new candidate · score 0.82"] --> A["add to sorted set"]
    A --> S{"size > k?"}
    S -->|"yes"| D["pollFirst · drop lowest"]
    S -->|"no"| K["keep"]
    D --> K
    K --> T["best = last()"]
```

---

## 11. Dart Example

```dart
import 'dart:collection';

void main() {
  // Days (as yyyymmdd ints) that have homework due — unique and sorted.
  final dueDays = SplayTreeSet<int>()
    ..addAll([20260312, 20260305, 20260320, 20260305]);
  print(dueDays.toList());                          // [20260305, 20260312, 20260320]

  // SplayTreeSet has no neighbor queries; a SplayTreeMap keyed by day does.
  final homework = SplayTreeMap<int, String>()
    ..[20260305] = 'Algebra worksheet'
    ..[20260312] = 'Physics lab report'
    ..[20260320] = 'Chemistry quiz';

  const today = 20260310;
  print(homework.firstKeyAfter(today));             // 20260312 — next deadline
  print(homework.lastKeyBefore(today));             // 20260305 — most recent past deadline
}
```

* `SplayTreeSet` is Dart's sorted set: duplicates (the second 20260305) are ignored and iteration is in order.
* It has no `floor`/`ceiling`-style methods, so neighbor queries use a `SplayTreeMap` and its strict `firstKeyAfter` / `lastKeyBefore`.
* Neither type has range views; for a range, start from `firstKeyAfter(start - 1)` and walk forward with repeated `firstKeyAfter` calls.

---

## 12. Android Example

```kotlin
import android.app.AlarmManager
import android.app.PendingIntent
import java.util.TreeSet

/** Keeps reminders sorted and asks the OS to wake the app only for the earliest one. */
class ReminderScheduler(
    private val alarmManager: AlarmManager,
    private val pendingIntent: PendingIntent,
) {
    private val pending = TreeSet<Long>()          // epoch millis

    fun add(atMillis: Long) {
        pending.add(atMillis)
        reschedule()
    }

    fun onAlarmFired(nowMillis: Long) {
        pending.headSet(nowMillis, true).clear()   // drop everything due by now
        reschedule()
    }

    private fun reschedule() {
        val next = pending.firstOrNull() ?: return alarmManager.cancel(pendingIntent)
        // Inexact window: no exact-alarm permission needed; the OS may batch it.
        alarmManager.setWindow(AlarmManager.RTC_WAKEUP, next, 60_000, pendingIntent)
    }
}
```

* Only one OS alarm exists at a time — for `first()` — instead of one per reminder.
* `headSet(now, true).clear()` removes all due reminders — O(log n) per removed reminder.
* In a real app, persist the reminders (Room) and re-register on boot. WorkManager suits work that doesn't need a precise time.

<!-- diagram: diagrams/08-earliest-first.mmd -->
```mermaid
flowchart TB
    S["sorted reminder times"] --> F["first() → earliest"]
    F --> A["schedule one OS alarm"]
    A --> Fire["alarm fires"]
    Fire --> P["pollFirst()"]
    P --> F
```

---

## 13. Flutter Example

```dart
import 'dart:collection';
import 'package:flutter/material.dart';

class TagFilter extends StatelessWidget {
  const TagFilter({super.key, required this.lessons, required this.onTap});
  final List<({String title, List<String> tags})> lessons;
  final ValueChanged<String> onTap;

  @override
  Widget build(BuildContext context) {
    // Unique tags, case-insensitive, in alphabetical order.
    final tags = SplayTreeSet<String>((a, b) => a.toLowerCase().compareTo(b.toLowerCase()))
      ..addAll(lessons.expand((l) => l.tags));
    return Wrap(
      spacing: 8,
      children: [for (final t in tags) ActionChip(label: Text(t), onPressed: () => onTap(t))],
    );
  }
}
```

* The comparator ignores case, so "Algebra" and "algebra" count as the same tag — the first one added is kept.
* Building the set is O(t log t) for t tags; compute it in a view model when the lesson list changes, not on every build.

---

## 14. iOS Example

```swift
/// A sorted array of unique values with binary-search insertion.
struct SortedSet<Element: Comparable> {
    private(set) var items: [Element] = []

    private func index(of x: Element) -> Int {          // first index with items[i] >= x
        var lo = 0, hi = items.count
        while lo < hi {
            let mid = lo + (hi - lo) / 2
            if items[mid] < x { lo = mid + 1 } else { hi = mid }
        }
        return lo
    }

    @discardableResult
    mutating func insert(_ x: Element) -> Bool {
        let i = index(of: x)
        if i < items.count && items[i] == x { return false }   // already present
        items.insert(x, at: i)                                  // O(n) shift
        return true
    }

    func ceiling(_ x: Element) -> Element? {
        let i = index(of: x)
        return i < items.count ? items[i] : nil
    }
}

var downloaded = SortedSet<Int>()
[4, 1, 7, 4, 2].forEach { downloaded.insert($0) }
print(downloaded.items, downloaded.ceiling(5) ?? -1)    // [1, 2, 4, 7] 7
```

* Swift has no standard sorted set; a sorted array gives O(log n) queries and O(n) insertions — fine for hundreds or a few thousand elements.
* For "next missing segment", search for the first gap rather than the ceiling.

---

## 15. React Native Example

```ts
/** Nearest marker to a touch position on a chart; markers are sorted and unique. */
export function nearest(markers: number[], x: number): number | undefined {
  if (markers.length === 0) return undefined;
  let lo = 0, hi = markers.length;
  while (lo < hi) {                                  // first index with markers[i] >= x
    const mid = (lo + hi) >>> 1;
    if (markers[mid] < x) lo = mid + 1; else hi = mid;
  }
  const ceil = markers[lo];                          // may be undefined past the end
  const floor = markers[lo - 1];                     // may be undefined before the start
  if (ceil === undefined) return floor;
  if (floor === undefined) return ceil;
  return x - floor <= ceil - x ? floor : ceil;
}

const unique = (values: number[]) => [...new Set(values)].sort((a, b) => a - b);
console.log(nearest(unique([30, 10, 20, 20, 50]), 26));   // 30
```

* `new Set` removes duplicates and `sort((a, b) => a - b)` orders numbers — the default `sort()` compares as strings.
* The floor and ceiling around the touch position are the only candidates for "nearest".

---

## 16. FinTech Example

### Near-Duplicate Payments

PayFlow warns "You paid Ravi ₹500 a minute ago — pay again?" It keeps a sorted set of timestamps per (payee, amount) key. For a new payment at time t, `floor(t)` and `ceiling(t)` give the closest earlier and later payments; if either is within 120 seconds, the app asks for confirmation. Checking both sides matters because offline payments sync **out of order** ([Design Decision Lab](#21-design-decision-lab)).

<!-- diagram: diagrams/09-near-duplicate.mmd -->
```mermaid
flowchart TB
    P["₹500 to Ravi at 10:03:20"] --> K["set for key Ravi · ₹500"]
    K --> F["floor(t) = 10:02:05<br/>75 s earlier"]
    K --> C["ceiling(t) = none"]
    F --> W{"within 120 s?"}
    W -->|"yes"| Ask["ask: pay again?"]
```

### Scheduled Payments

Upcoming scheduled payments sit in a sorted set by due time; the app schedules a notification for `first()` and refreshes after each one fires — the reminder pattern from the Android example.

---

## 17. EdTech Example

| EduVerse feature | Sorted-set query |
| ---------------- | ---------------- |
| Tutor booking | floor/ceiling conflict check |
| Next homework deadline | `firstKeyAfter(today)` |
| Filter chips | Unique sorted tags |
| Earliest reminder | `first()`, then `pollFirst()` when due |
| Downloaded lesson parts | Find the next missing part |

---

## 18. AI Example

* **Top-k candidates.** Beam search and re-ranking keep the best k candidates; a sorted set with `pollFirst()` drops the weakest as better ones arrive. A min-heap of size k is the more common, more compact choice when only the threshold matters.
* **Deduplicated, ordered retrieval results.** Merging results from several retrievers into a sorted set keyed by (score, document ID) removes duplicates and keeps the best first.
* **Scheduling model work.** On-device AI tasks (indexing, summarizing) can be held in a sorted set by deadline, running the earliest first and cancelling arbitrary ones in O(log n).

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a calendar, you would detect overlapping events by checking neighbors in a sorted set of intervals. |
| **Stripe** | If designing duplicate-charge warnings, you would check the nearest earlier and later charge to the same card and amount. |
| **Juspay** | If designing retry scheduling for payment status checks, you would run the earliest due check first from a sorted set. |
| **Cashfree** | If designing scheduled payouts, you would keep payout times sorted and trigger the earliest. |
| **PhonePe** | If designing bill reminders, you would register a single OS alarm for the earliest pending reminder. |
| **Physics Wallah** | If designing doubt-session booking, you would check slot conflicts in O(log n) per request. |
| **Teachmint** | If designing a homework planner, you would show the next deadline with a ceiling query. |

---

## 20. Architecture Insight

A Staff Engineer uses a sorted set when the **neighbors** of an element carry the answer — and checks that the comparator really defines uniqueness.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Membership only | `HashSet` — O(1) | — |
| Only the minimum | Heap — compact, O(1) peek | — |
| Neighbors, ranges, arbitrary removal | `TreeSet` — O(log n) | — |
| Static data | Sorted array | — |
| Ranks / leaderboards | Order-statistic tree, Redis sorted set | `headSet().size` (O(k)) |
| Concurrent access | `ConcurrentSkipListSet` | Confine to one thread |

How experienced teams apply this:

* **Turn O(n) overlap checks into O(log n) neighbor checks.**
* **Always add a unique tiebreaker** to comparators.
* **Prune time-ordered sets** with `headSet(cutoff).clear()`.
* **Register one OS alarm** for the earliest item rather than one per item.

Experienced engineers ask:

> "Which two elements are next to this one — and is that all I need to look at?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow wants to warn when a user pays the same payee the same amount within two minutes. Payments made offline sync later, so they can arrive out of time order. A heavy user has thousands of recent payments.

**Should the team:**

* **Option A** — Keep a list of recent payments and scan it for a match on every new payment?
* **Option B** — Keep a map from (payee, amount) to a sorted set of timestamps, and check `floor(t)` and `ceiling(t)`?

<!-- diagram: diagrams/12-dedupe-decision.mmd -->
```mermaid
flowchart TB
    Start["Detect same payee + amount<br/>within 2 min · offline sync<br/>arrives out of order"] --> A
    Start --> B
    subgraph A["Option A — scan recent list"]
        A1["check every recent payment"] --> A2["O(n) per payment"]
    end
    subgraph B["Option B — sorted set per key"]
        B1["floor and ceiling<br/>on timestamps"] --> B2["O(log n)<br/>order-independent"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is O(n) per payment and simple to write. Its hidden problem is order: a scan that stops at the first payment older than two minutes, assuming time order, misses out-of-order synced payments, and one that doesn't stop always scans everything.

Option B finds the matching key in O(1) and the nearest payments on both sides in O(log n), whatever order they arrived in. Pruning old timestamps with `headSet(t − 2 minutes).clear()` keeps the sets small. A [deque](../08-deque/README.md) would be simpler if timestamps always arrived in order — but here they don't.

Production systems choose **Option B**. The server repeats the check authoritatively; the client check exists to catch accidental double taps before money moves.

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

* A sorted set keeps unique elements in order on a balanced tree — `TreeSet` wraps a `TreeMap`.
* add, remove, contains, first, last, floor, ceiling, and pollFirst are O(log n); ranges are O(log n + k).
* Non-overlapping intervals need only two neighbor checks to detect a conflict.
* The comparator defines uniqueness — always break ties on a unique field.
* Use a heap if you only need the minimum, a hash set for plain membership, and a sorted array for static data.
* Rank queries need an order-statistic tree; `headSet(x).size` is O(k).
* Dart has `SplayTreeSet`; Swift and JavaScript use sorted arrays with binary search.

**Next chapters:** [TreeMap](../11-treemap/README.md) · [Heap](../13-heap/README.md) · [Priority Queue](../14-priority-queue/README.md)

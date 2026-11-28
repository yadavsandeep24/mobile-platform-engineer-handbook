# Chapter 20 – Heap

> **Volume 2 – Data Structures**
>
> *"You don't need everything in order. You need the best one, fast."*

---

## 1. Introduction

PayFlow's merchant dashboard shows "Today's 10 largest payments". A busy merchant receives a million payments a day, streaming in all day long.

The obvious approach sorts all payments by amount and takes the first ten. Sorting a million items costs about n log₂ n ≈ 20 million comparisons — and it must be repeated whenever new payments arrive. Almost all of that work orders payments nobody will ever look at.

The dashboard needs only one thing at any moment: is the new payment bigger than the **smallest** of the current top ten? A structure that always knows its minimum, and can replace it cheaply, answers that in a handful of steps.

That structure is the **heap**: a binary tree, stored in a plain array, in which every parent is smaller than its children (a **min-heap**) or larger than them (a **max-heap**). Its root is always the minimum (or maximum). Reading it is O(1); inserting or removing is O(log n). Heaps power priority queues ([Chapter 21](../14-priority-queue/README.md)), top-k queries, running medians, merging sorted streams, heapsort, Dijkstra's shortest paths, and top-k sampling in AI models.

<!-- diagram: diagrams/01-top-payments.mmd -->
```mermaid
flowchart TB
    S["1,000,000 payments today"] --> A
    S --> B
    subgraph A["Sort everything"]
        A1["O(n log n)<br/>~20M comparisons"] --> A2["take first 10"]
    end
    subgraph B["Min-heap of size 10"]
        B1["compare each payment<br/>with the smallest kept"] --> B2["O(n log 10)"]
    end
    A ~~~ B
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain the heap property and why it's weaker — and cheaper — than full sorting.
* Store a complete binary tree in an array and compute parent and child indexes.
* Implement insert (sift up) and extract (sift down) in O(log n), and build a heap in O(n).
* Solve top-k, running median, and merge-k-sorted problems with heaps.
* Use the heap types on Kotlin, Dart, Swift, and JavaScript.
* Choose between a heap, a sorted set, and sorting.

---

## 2. Why Was the Heap Invented?

### The Problem: Repeatedly Finding the Minimum

Schedulers, simulations, and sorting algorithms all repeat one step: take the smallest remaining item. An unsorted array finds it in O(n); a sorted array finds it in O(1) but inserts in O(n). Neither is good when items keep arriving and leaving.

### The Idea: Partial Order in an Array

In 1964, J. W. J. Williams published **heapsort** and, with it, the binary heap: a tree where each parent is ordered relative to its children, but siblings aren't ordered at all. That partial order is just enough to keep the minimum at the root, and cheap enough to restore in O(log n) after each change. The same year, Robert Floyd showed how to turn an arbitrary array into a heap in O(n).

### Why an Array?

A heap is always a **complete** binary tree: every level is full except possibly the last, which fills from the left. That shape fits an array exactly, level by level, with no pointers — parent and child positions are simple arithmetic. Heaps are compact and cache-friendly ([Chapter 2](../../01-computer-science-foundations/02-cpu-cache/README.md)).

> **Clarification:** This "heap" has nothing to do with **heap memory** from [Chapter 3](../../01-computer-science-foundations/03-stack-vs-heap/README.md). The two meanings just share a word.

---

## 3. Problem Statement

> **How can a program always know the smallest (or largest) of a changing collection, and insert or remove items in O(log n)?**

### EduVerse

The top 10 scores on a quiz leaderboard; the median time students take per question; the three assignments due soonest across all courses.

### PayFlow

The largest payments of the day; merging transaction histories from several accounts into one timeline; a running median payment amount for anomaly detection.

### Engineering Challenge

| Application     | Heap use | Heap type |
| --------------- | -------- | --------- |
| Messaging App | Merge message streams from several devices by time | Min-heap |
| Video Streaming | Choose the next segment to prefetch by priority | Min-heap |
| FinTech App | Top 10 payments of the day | Min-heap of size 10 |
| EdTech App | Median answer time | Max-heap + min-heap |
| AI Assistant | Top-k tokens or nearest neighbors | Min-heap of size k |

Engineers must decide:

* Min-heap or max-heap?
* Is a bounded heap (size k) enough?
* Do items need removal or priority changes after insertion?
* Is a full order needed (sort or sorted set) or only the extreme?

---

## 4. Internal Working

### The Heap Property

In a **min-heap**, every parent is less than or equal to each of its children. By induction, the root is the minimum of the whole heap. Nothing is said about siblings or cousins: the second-smallest value is one of the root's children, but which one isn't known.

<!-- diagram: diagrams/02-heap-property.mmd -->
```mermaid
flowchart TB
    R["1"] --> A["3"]
    R --> B["2"]
    A --> C["5"]
    A --> D["9"]
    B --> E["8"]
    N["parent ≤ children<br/>siblings unordered"] ~~~ R
```

### Array Layout

For the node at index i (0-based):

```
left child  = 2i + 1
right child = 2i + 2
parent      = (i − 1) / 2   (integer division)
```

<!-- diagram: diagrams/03-array-layout.mmd -->
```mermaid
flowchart TB
    subgraph Arr["array"]
        direction LR
        i0["0: 1"] ~~~ i1["1: 3"] ~~~ i2["2: 2"] ~~~ i3["3: 5"] ~~~ i4["4: 9"] ~~~ i5["5: 8"]
    end
    Arr --> F1["children of i: 2i + 1, 2i + 2"]
    Arr --> F2["parent of i: (i − 1) / 2"]
```

### Insert: Sift Up

Append the new value at the end of the array — the next free spot in the bottom level — then, while it's smaller than its parent, swap it upward. The tree's height is ⌊log₂ n⌋, so at most that many swaps.

<!-- diagram: diagrams/04-sift-up.mmd -->
```mermaid
flowchart TB
    S1["append 1 at index 3<br/>[3, 5, 8, 1]"] --> S2["parent index 1 holds 5 · swap<br/>[3, 1, 8, 5]"]
    S2 --> S3["parent index 0 holds 3 · swap<br/>[1, 3, 8, 5]"]
    S3 --> S4["at root · stop<br/>≤ log₂ n swaps"]
```

### Extract-Min: Sift Down

Remove the root (the minimum). Move the **last** element into the root's place, then, while it's larger than its smaller child, swap it with that child. Again at most ⌊log₂ n⌋ swaps.

<!-- diagram: diagrams/05-sift-down.mmd -->
```mermaid
flowchart TB
    S1["remove root 1<br/>move last 8 to root<br/>[8, 3, 2, 5, 9]"] --> S2["children 3 and 2 · smaller is 2 · swap<br/>[2, 3, 8, 5, 9]"]
    S2 --> S3["8 at index 2 has no children · stop"]
```

> **Note:** Always swap with the **smaller** child in a min-heap. Swapping with the larger one would put a larger value above a smaller sibling and break the heap property.

### Build a Heap in O(n)

Inserting n items one at a time costs O(n log n). Floyd's **heapify** does better: treat the array as a tree and sift down every non-leaf node, from the last non-leaf (index n/2 − 1) back to the root.

<!-- diagram: diagrams/07-heapify.mmd -->
```mermaid
flowchart TB
    A["[9, 4, 7, 1, 8, 2, 6]"] --> B["sift index 2 · 7 ↔ 2<br/>[9, 4, 2, 1, 8, 7, 6]"]
    B --> C["sift index 1 · 4 ↔ 1<br/>[9, 1, 2, 4, 8, 7, 6]"]
    C --> D["sift index 0 · 9 ↔ 1, 9 ↔ 4<br/>[1, 4, 2, 9, 8, 7, 6]"]
    D --> E["total work O(n)"]
```

---

## 5. Heap Representation

| Field | Meaning |
| ----- | ------- |
| `items` | Dynamic array holding the tree level by level |
| `size` | Number of elements; the last element is at `size − 1` |
| `comparator` | Defines min-heap or max-heap order |

### Platform Heaps

| Platform | Heap type | Default order |
| -------- | --------- | ------------- |
| Kotlin / Java | `java.util.PriorityQueue` | Min-heap (natural order or comparator) |
| Dart | `HeapPriorityQueue` (package `collection`) | By comparator |
| Swift | `Heap` (Swift Collections) | Min-max heap: `min`, `max`, `popMin`, `popMax` |
| JavaScript | None built in | Write one or use a library |
| Python (for comparison) | `heapq` on lists | Min-heap |

Java's `PriorityQueue` is a binary min-heap on a growable `Object[]`. For a max-heap, pass `compareByDescending { … }` or `Comparator.reverseOrder()`.

> **Note:** Iterating a `PriorityQueue` (or printing it) shows the **array** order, not sorted order. Only repeated `poll()` calls return elements in sorted order.

---

## 6. Step-by-Step Execution

Let's build a min-heap by inserting 5, 3, 8, 1, 9, 2, then extract the minimum.

<!-- diagram: diagrams/06-insert-trace.mmd -->
```mermaid
flowchart TB
    T1["5 → [5]"] --> T2["3 → swap with 5 → [3, 5]"]
    T2 --> T3["8 → [3, 5, 8]"]
    T3 --> T4["1 → swap 5, swap 3 → [1, 3, 8, 5]"]
    T4 --> T5["9 → [1, 3, 8, 5, 9]"]
    T5 --> T6["2 → swap 8 → [1, 3, 2, 5, 9, 8]"]
```

**Step 1:** Insert 5 → `[5]`.

**Step 2:** Insert 3 at index 1. Its parent (index 0) is 5 > 3 → swap → `[3, 5]`.

**Step 3:** Insert 8 at index 2. Parent 3 < 8 → stays → `[3, 5, 8]`.

**Step 4:** Insert 1 at index 3. Parent (index 1) is 5 → swap → index 1; parent (index 0) is 3 → swap → `[1, 3, 8, 5]`. Two swaps.

**Step 5:** Insert 9 at index 4. Parent (index 1) is 3 < 9 → stays → `[1, 3, 8, 5, 9]`.

**Step 6:** Insert 2 at index 5. Parent (index 2) is 8 → swap → index 2; parent (index 0) is 1 < 2 → stop → `[1, 3, 2, 5, 9, 8]`.

**Step 7:** Extract-min. Save the root, 1. Move the last element, 8, to the root: `[8, 3, 2, 5, 9]`.

**Step 8:** Sift 8 down. Its children are 3 and 2; the smaller is 2 → swap → `[2, 3, 8, 5, 9]`. At index 2, 8 has no children → stop. Return **1**. The new minimum, 2, is at the root.

The array is never fully sorted — `[2, 3, 8, 5, 9]` has 8 before 5 — yet the root is always the minimum.

---

## 7. Time Complexity

| Operation | Binary heap | Sorted array | Unsorted array | Sorted set (TreeSet) |
| --------- | ----------: | -----------: | -------------: | -------------------: |
| peek min | O(1) | O(1) | O(n) | O(log n) |
| insert | O(log n) | O(n) | O(1) | O(log n) |
| extract min | O(log n) | O(1)* | O(n) | O(log n) |
| build from n items | O(n) | O(n log n) | O(1) | O(n log n) |
| search / remove arbitrary | O(n) | O(log n) / O(n) | O(n) | O(log n) |

\* If the array is sorted in descending order, the minimum is at the end and removing it is O(1).

### Why Insert and Extract Are O(log n)

Each operation moves one element along a single root-to-leaf path, doing one comparison and swap per level. A complete binary tree with n nodes has ⌊log₂ n⌋ + 1 levels: 20 for a million elements.

### Why Heapify Is O(n)

Half the nodes are leaves and never move. A quarter sit one level up and move at most one step, an eighth at most two, and so on. The total is n × (1/4 + 2/8 + 3/16 + …) ≤ n — linear.

<!-- diagram: diagrams/08-heapify-cost.mmd -->
```mermaid
flowchart TB
    L0["n/2 leaves · 0 swaps"] --> L1["n/4 nodes · ≤ 1 swap"]
    L1 --> L2["n/8 nodes · ≤ 2 swaps"]
    L2 --> L3["… 1 root · ≤ log n swaps"]
    L3 --> S["sum ≤ n · Σ h/2^h ≤ 2n<br/>O(n)"]
```

### Heapsort

Heapify the array (O(n)), then repeatedly swap the root to the end and sift down the shrinking heap (O(n log n)). Heapsort sorts in place with O(1) extra memory and has an O(n log n) worst case, but it isn't stable and its jumps around the array are cache-unfriendly, so library sorts usually prefer other algorithms ([Volume 3](../../03-algorithms/README.md)).

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| n elements | O(n) — one array slot each, no pointers |
| insert / extract | O(1) extra (iterative sift) |
| Bounded top-k heap | O(k), independent of stream length |
| Running median (two heaps) | O(n) |

A heap of n references uses about the same memory as an `ArrayList` of n references — far less than a `TreeSet`, which allocates a node per element.

---

## 9. Advantages and Risks

**Advantages:**

* O(1) access to the minimum (or maximum).
* O(log n) insert and extract; O(n) build.
* Compact array storage; cache-friendly.
* Bounded heaps answer top-k over unbounded streams in O(k) memory.

**Risks:**

* **No fast search** — finding or removing an arbitrary element is O(n).
* **Not sorted** — iteration order isn't priority order.
* **Mutable priorities** — changing an element's key in place breaks the heap.
* **Wrong orientation** — a min-heap where a max-heap was needed returns the wrong extreme.
* **Comparator bugs** — subtraction-based comparators can overflow.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
import java.util.PriorityQueue

data class Payment(val id: String, val amountPaise: Long)

/** Keeps the [k] largest payments seen so far. */
class TopPayments(private val k: Int) {
    private val heap = PriorityQueue(compareBy<Payment> { it.amountPaise })   // min-heap

    fun offer(p: Payment) {
        if (heap.size < k) heap.add(p)
        else if (p.amountPaise > heap.peek().amountPaise) {
            heap.poll()                        // evict the smallest of the top k
            heap.add(p)
        }
    }

    fun largestFirst(): List<Payment> = heap.sortedByDescending { it.amountPaise }
}

fun main() {
    val top = TopPayments(3)
    listOf(500L, 12_000L, 300L, 9_900L, 45_000L, 800L)
        .forEachIndexed { i, amt -> top.offer(Payment("p$i", amt)) }
    println(top.largestFirst().map { it.amountPaise })    // [45000, 12000, 9900]
}
```

What happens internally:

* `PriorityQueue` is a binary min-heap; `peek()` reads index 0 in O(1).
* Each payment costs at most O(log k), so a million payments with k = 10 cost a few million operations instead of a 20-million-comparison sort.
* `sortedByDescending` sorts only the k survivors, when the dashboard renders.

<!-- diagram: diagrams/09-top-k.mmd -->
```mermaid
flowchart TB
    X["next value x"] --> C{"size < k?"}
    C -->|"yes"| Add["push x"]
    C -->|"no"| D{"x > root?"}
    D -->|"yes"| R["replace root with x<br/>sift down"]
    D -->|"no"| Skip["discard x"]
```

---

## 11. Dart Example

```dart
/// A minimal binary min-heap of ints.
class MinHeap {
  final _a = <int>[];

  int get length => _a.length;
  int get min => _a.first;

  void add(int x) {
    _a.add(x);
    var i = _a.length - 1;
    while (i > 0) {                                  // sift up
      final p = (i - 1) ~/ 2;
      if (_a[p] <= _a[i]) break;
      final t = _a[p]; _a[p] = _a[i]; _a[i] = t;
      i = p;
    }
  }

  int removeMin() {
    final top = _a.first;
    final last = _a.removeLast();
    if (_a.isNotEmpty) {
      _a[0] = last;
      var i = 0;
      while (true) {                                 // sift down
        final l = 2 * i + 1, r = l + 1;
        var s = i;
        if (l < _a.length && _a[l] < _a[s]) s = l;
        if (r < _a.length && _a[r] < _a[s]) s = r;
        if (s == i) break;
        final t = _a[s]; _a[s] = _a[i]; _a[i] = t;
        i = s;
      }
    }
    return top;
  }
}

void main() {
  final h = MinHeap();
  for (final x in [5, 3, 8, 1, 9, 2]) h.add(x);
  print([for (var i = 0; i < 6; i++) h.removeMin()]);   // [1, 2, 3, 5, 8, 9]
}
```

* The implementation mirrors Section 6 exactly: sift up after `add`, sift down after `removeMin`.
* In apps, prefer `HeapPriorityQueue` from `package:collection` (a dependency of Flutter itself), which takes a comparator.

---

## 12. Android Example

```kotlin
import java.util.PriorityQueue

data class Txn(val account: String, val time: Long, val amountPaise: Long)

/** Merges per-account histories (each sorted by time) into one timeline. O(N log k). */
fun mergeTimelines(accounts: List<List<Txn>>): List<Txn> {
    data class Cursor(val list: List<Txn>, var index: Int)
    val heap = PriorityQueue(compareBy<Cursor> { it.list[it.index].time })
    accounts.filter { it.isNotEmpty() }.forEach { heap.add(Cursor(it, 0)) }

    val merged = ArrayList<Txn>()
    while (heap.isNotEmpty()) {
        val c = heap.poll()
        merged += c.list[c.index]
        if (++c.index < c.list.size) heap.add(c)     // re-insert with its next head
    }
    return merged
}
```

* The heap holds one cursor per account — k entries — so each of the N transactions costs O(log k).
* The cursor is polled **before** its index changes, and re-added afterwards. Mutating an element's key while it's inside the heap would corrupt the order.
* In production the per-account lists would come from Room queries already sorted by an indexed timestamp.

<!-- diagram: diagrams/11-merge-k.mmd -->
```mermaid
flowchart TB
    A["account A · sorted by time"] --> H["min-heap of<br/>current heads"]
    B["account B · sorted by time"] --> H
    C["account C · sorted by time"] --> H
    H --> O["pop smallest → output<br/>push next from that list"]
    O --> Cost["O(N log k)"]
```

---

## 13. Flutter Example

```dart
import 'package:collection/collection.dart';

/// Running median of answer times (seconds) for a live class.
class RunningMedian {
  final _low = HeapPriorityQueue<double>((a, b) => b.compareTo(a));   // max-heap
  final _high = HeapPriorityQueue<double>();                          // min-heap

  void add(double x) {
    if (_low.isEmpty || x <= _low.first) {
      _low.add(x);
    } else {
      _high.add(x);
    }
    if (_low.length > _high.length + 1) _high.add(_low.removeFirst());   // rebalance
    if (_high.length > _low.length) _low.add(_high.removeFirst());
  }

  double get median => _low.length > _high.length
      ? _low.first
      : (_low.first + _high.first) / 2;
}

void main() {
  final m = RunningMedian();
  for (final t in [12.0, 30.0, 8.0, 21.0, 15.0]) {
    m.add(t);
    print(m.median);        // 12.0, 21.0, 12.0, 16.5, 15.0
  }
}
```

* The lower half lives in a max-heap and the upper half in a min-heap; their tops straddle the median.
* Each `add` is O(log n) and reading the median is O(1) — no sorting on every update.
* `HeapPriorityQueue` comes from `package:collection`; `first` peeks and `removeFirst` extracts.

<!-- diagram: diagrams/10-two-heaps.mmd -->
```mermaid
flowchart TB
    subgraph Low["max-heap · lower half"]
        l["… 40 · 55 · top 60"]
    end
    subgraph High["min-heap · upper half"]
        h["top 70 · 85 · …"]
    end
    Low --> M["median = 60<br/>or average of 60 and 70"]
    High --> M
    R["keep sizes within 1"] ~~~ M
```

---

## 14. iOS Example

```swift
import HeapModule          // part of the Swift Collections package

var dueTimes = Heap<Int>()           // min-max heap
for minutes in [240, 30, 1_440, 90, 600] { dueTimes.insert(minutes) }

print(dueTimes.min!)                 // 30   — due soonest
print(dueTimes.max!)                 // 1440 — due last
let soonest = (0..<3).compactMap { _ in dueTimes.popMin() }
print(soonest)                       // [30, 90, 240]
```

* Swift Collections' `Heap` is a **min-max heap**: both the smallest and the largest element are available in O(1), and `popMin` / `popMax` are O(log n).
* It's a value type with copy-on-write, like `Array`.
* Without the package, an array plus the sift functions from Section 4 works the same way.

---

## 15. React Native Example

```ts
/** Generic binary heap ordered by `less`. */
export class Heap<T> {
  private a: T[] = [];
  constructor(private less: (x: T, y: T) => boolean) {}

  get size() { return this.a.length; }
  peek(): T | undefined { return this.a[0]; }

  push(x: T): void {
    const a = this.a; a.push(x);
    let i = a.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (!this.less(a[i], a[p])) break;
      [a[i], a[p]] = [a[p], a[i]]; i = p;
    }
  }

  pop(): T | undefined {
    const a = this.a; if (a.length === 0) return undefined;
    const top = a[0]; const last = a.pop()!;
    if (a.length > 0) {
      a[0] = last; let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1; let s = i;
        if (l < a.length && this.less(a[l], a[s])) s = l;
        if (r < a.length && this.less(a[r], a[s])) s = r;
        if (s === i) break;
        [a[i], a[s]] = [a[s], a[i]]; i = s;
      }
    }
    return top;
  }
}

// The 3 closest tutors by distance (max-heap of size 3 keeps the nearest).
const nearest = new Heap<{ name: string; km: number }>((x, y) => x.km > y.km);
for (const t of [{ name: 'A', km: 4.2 }, { name: 'B', km: 1.1 }, { name: 'C', km: 7.5 },
                 { name: 'D', km: 0.8 }, { name: 'E', km: 2.9 }]) {
  nearest.push(t);
  if (nearest.size > 3) nearest.pop();              // drop the farthest
}
```

* JavaScript has no built-in heap; this generic class is about 30 lines and used for top-k, merging, and scheduling.
* For the k **smallest** values, keep a **max**-heap of size k and pop the largest when it overflows — the mirror image of the top-k payments example.

---

## 16. FinTech Example

### Largest Payments and Anomalies

* The dashboard's top 10 is a size-10 min-heap updated per payment (Design Decision Lab).
* A running median of payment amounts (two heaps) gives a robust baseline: a payment ten times the median triggers review. The median resists outliers better than the mean.

### Merging Histories

A user with savings, current, and wallet accounts sees one combined timeline. Each account's history is already sorted; a heap of k cursors merges them in O(N log k) — the same algorithm databases use to merge sorted runs.

---

## 17. EdTech Example

| EduVerse feature | Heap pattern |
| ---------------- | ------------ |
| Quiz leaderboard top 10 | Min-heap of size 10 |
| Median answer time | Two heaps |
| Three nearest deadlines across courses | Min-heap by due time |
| Merging lesson feeds from several courses | Heap of cursors |
| Nearest available tutors | Max-heap of size k by distance |

---

## 18. AI Example

* **Top-k sampling.** At each generation step, a model produces a score (logit) for every token in a vocabulary of tens of thousands. Top-k sampling keeps the k highest — a size-k heap does that in O(V log k) instead of sorting all V scores.
* **Nearest-neighbor search.** Vector search for retrieval keeps the k most similar embeddings found so far in a bounded heap, whatever the index type.
* **Beam search.** Keeps the best b partial sequences at each step, a bounded top-k selection.
* **Scheduling inference.** Servers order pending requests by deadline or priority with a heap — the [priority queue](../14-priority-queue/README.md) pattern.

<!-- diagram: diagrams/12-top-k-tokens.mmd -->
```mermaid
flowchart TB
    V["~100,000 logits"] --> H["min-heap of size k = 40"]
    H --> T["40 most likely tokens"]
    T --> S["softmax over 40<br/>sample one"]
    V --> C["full sort would be<br/>O(V log V)"]
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing nearby search, you would keep the k closest results in a bounded max-heap while scanning candidates. |
| **Stripe** | If designing a merchant dashboard, you would maintain the day's largest payments with a size-k min-heap. |
| **Adyen** | If designing combined settlement reports, you would merge sorted per-terminal streams with a heap of cursors. |
| **Razorpay** | If designing anomaly alerts, you would compare each payment against a running median kept with two heaps. |
| **Paytm** | If designing a unified passbook, you would merge wallet and bank timelines with a k-way merge. |
| **Physics Wallah** | If designing live quiz results, you would track the top scorers with a bounded heap. |
| **Teachmint** | If designing a homework view, you would show the nearest deadlines across courses with a min-heap. |

---

## 20. Architecture Insight

A Staff Engineer uses a heap when the question is **"what's the best one?"**, not **"what's the full order?"** — and bounds it whenever only k results matter.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Full sort | Simple, all results ordered | O(n log n), all items in memory |
| Bounded heap | O(n log k), O(k) memory | Only the top k |
| Heap vs sorted set | Heap — compact, O(1) peek | Sorted set — arbitrary removal, neighbors |
| Exact vs approximate | Exact heap | Sketches for huge streams (approximate quantiles) |

How experienced teams apply this:

* **Bound every top-k structure** — memory stays constant however long the stream runs.
* **Never mutate a key inside a heap**; remove and re-insert instead.
* **Use the platform heap** (`PriorityQueue`, `HeapPriorityQueue`, `Heap`) where one exists.
* **Remember heap iteration isn't sorted** — poll, or sort the small result.

Experienced engineers ask:

> "Do we need everything in order, or only the best few?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's merchant dashboard shows the day's 10 largest payments, updating live. A large merchant receives about a million payments per day.

**Should the team:**

* **Option A** — Store all payments in a list and sort it by amount whenever the dashboard refreshes?
* **Option B** — Maintain a min-heap of size 10, updated as each payment arrives?

<!-- diagram: diagrams/13-topk-decision.mmd -->
```mermaid
flowchart TB
    Start["Top 10 of 1M payments<br/>updated as payments stream in"] --> A
    Start --> B
    subgraph A["Option A — sort all"]
        A1["O(n log n) per refresh"] --> A2["holds all n in memory"]
    end
    subgraph B["Option B — min-heap of 10"]
        B1["O(log 10) per payment"] --> B2["O(10) memory"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A sorts up to a million items per refresh — around 20 million comparisons — and keeps every payment in memory just to rank them. Refreshing every few seconds multiplies the cost.

Option B compares each payment with the heap's root, the smallest of the current top 10. Most payments are smaller and are discarded after one comparison; the rest cost O(log 10) — about three or four swaps. Memory is ten entries. The dashboard sorts just those ten when it renders.

Production systems choose **Option B**. The full payment history still lives in the database for reports; the heap answers the live question cheaply. (If the top 10 must survive restarts or span servers, the same bounded idea applies with a database query using an index on amount, or a sorted set in Redis.)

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

* A heap is a complete binary tree with each parent ordered before its children; the root is the min (or max).
* It's stored in an array: children at 2i + 1 and 2i + 2, parent at (i − 1) / 2.
* Insert sifts up and extract sifts down: O(log n); peek is O(1); heapify is O(n).
* A size-k heap finds the top k of any stream in O(n log k) time and O(k) memory.
* Two heaps maintain a running median; a heap of cursors merges k sorted lists in O(N log k).
* Heaps can't search or remove arbitrary elements quickly, and their iteration order isn't sorted.
* Kotlin `PriorityQueue`, Dart `HeapPriorityQueue`, Swift `Heap`; write one in JavaScript.

**Next chapters:** [TreeSet](../12-treeset/README.md) · [Priority Queue](../14-priority-queue/README.md) · [Trie](../15-trie/README.md)

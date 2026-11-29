# Chapter 28 – Two Pointers

> **Volume 3 – Algorithms**
>
> *"Two fingers on a sorted list can do the work of a nested loop."*

---

## 1. Introduction

A PayFlow customer calls support: "I was charged ₹1,000 in two parts this morning, and I only made one purchase." The support tool loads the customer's payments for the day, sorted by amount:

```
₹150 · ₹200 · ₹350 · ₹400 · ₹600 · ₹750 · ₹900
```

Which two add up to ₹1,000?

The obvious approach checks every pair: 150 + 200, 150 + 350, and so on. Seven payments make 21 pairs; a thousand payments make almost half a million. The work grows with n², because of a loop inside a loop.

But the list is sorted. Put one finger on the smallest amount and one on the largest: 150 + 900 = 1,050, too big. Since 150 is the smallest partner 900 could have, 900 is too big with **every** partner. Move the right finger inwards. 150 + 750 = 900, too small; 750 is the largest partner 150 could have, so 150 is too small with every partner. Move the left finger inwards. Each step discards one payment for good, and after **six checks** the fingers land on ₹400 and ₹600.

That's the **two pointers** technique: walk two indexes through the data in a coordinated way, so that each step rules out many possibilities at once and the whole job takes a single pass.

<!-- diagram: diagrams/01-pairs-vs-pointers.mmd -->
```mermaid
flowchart TB
    Q["Two payments that add up to ₹1,000<br/>7 sorted amounts"]
    Q --> B["Check every pair<br/>21 pairs"]
    Q --> T["Pointers at both ends<br/>move one per step"]
    B --> BR["O(n²)"]
    T --> TR["6 steps · O(n)"]
```

Two pointers show up constantly in mobile engineering, often hidden inside library calls: merging chat messages from the device and the server, diffing local and server data during offline sync, removing items from a list in place, deduplicating sorted logs, grouping payments by status, and finding the exact characters a user or an AI assistant changed in a text field.

### Learning Objectives

After completing this chapter, you will be able to:

* Recognize the three shapes of two pointers: converging, reader/writer, and one pointer per sequence.
* Prove why moving a pointer is safe, so you can trust the algorithm instead of memorizing it.
* Find pairs with a target sum in sorted data in O(n) time and O(1) space.
* Filter, deduplicate and partition arrays **in place**, and explain why `removeAt` in a loop is O(n²).
* Merge, intersect and diff sorted sequences in O(n + m), the basis of efficient sync.
* Choose between two pointers, a hash set and sorting first.

---

## 2. Why Was the Two Pointers Technique Invented?

### The Problem: Nested Loops Over the Same Data

Many questions involve **pairs** of elements, or **two sequences** at once: "which two values sum to x?", "which IDs are in both lists?", "merge these two ordered lists". The direct solution compares every element with every other, which is O(n²) or O(n·m). For a few dozen items that's fine; for tens of thousands, it's seconds of CPU on a phone.

### The Insight: Order Lets You Discard

If the data is **sorted**, a single comparison tells you more than "match or no match". It tells you which **direction** to move. When a pair's sum is too big, the larger element can't be part of any valid pair with the current or larger partners, so you can drop it permanently. This is the same insight that powers binary search ([Chapter 25](../01-binary-search/README.md)): order turns one comparison into a decision that eliminates many candidates.

### Where It Came From

The technique is old and appears in many classic algorithms rather than in one famous paper:

* **Merging** two sorted sequences is the heart of merge sort ([Chapter 26](../02-sorting/README.md)) and of the tape-based file processing of early business computing, where master files and transaction files were both kept sorted so they could be matched in one pass.
* **Partitioning**, as in quicksort, uses two indexes moving towards each other. Edsger Dijkstra's **Dutch national flag problem** extends this to three groups in one pass.
* **In-place filtering** with a read index and a write index is how standard libraries implement operations such as Kotlin's `removeAll { }` on array lists.

### Why Earlier Approaches Failed

Nested loops repeat work: they re-examine pairs that an earlier comparison already ruled out. Copying into new collections (filter, then replace) avoids the quadratic cost but doubles memory. Two pointers keep the single-pass speed **and** the O(1) memory, which matters when the data is large or the device is small.

> **Clarification:** "Pointer" here just means an **index** (or an iterator) into an array or list. It has nothing to do with memory pointers in C, though the idea is similar: a marker for a position.

---

## 3. Problem Statement

> **How can we answer questions about pairs of elements, or about two sequences, in one pass instead of a nested loop, and modify arrays in place without quadratic shifting?**

### EduVerse

* Merge downloaded lessons with the server catalog, both sorted by lesson ID, to find what to download and what to delete.
* Intersect today's present students with the enrolled list, both sorted by roll number.
* Remove expired downloads from a list of thousands without freezing the UI.
* Show exactly which words the AI tutor changed in a student's answer.

### PayFlow

* Find two payments that together equal a disputed amount.
* Merge locally queued payments with confirmed payments from the server into one timeline.
* Group a batch of payments into failed, pending and succeeded in a single pass.
* Deduplicate a sorted webhook log where retries delivered the same event twice.

### Engineering Challenge

| Application     | Two-pointer task | Naive cost |
| --------------- | ---------------- | ---------- |
| Messaging App   | Merge local pending messages with server messages | Re-sort everything on each update |
| Video Streaming | Diff downloaded episodes with the catalog | Nested lookup per episode |
| FinTech App     | Match a split payment | O(n²) pair search |
| EdTech App      | Intersect attendance with enrolment | O(n·m) comparisons |
| AI Assistant    | Find the changed span between two texts | Re-render the whole text |

Engineers must decide:

* Is the data sorted, or can it be sorted (or fetched sorted) cheaply?
* Do we need the answer in place, or can we afford a copy?
* Would a hash set be simpler, and is its memory acceptable?
* Do both sequences use exactly the same ordering rule?

---

## 4. Internal Working

### The Three Shapes

<!-- diagram: diagrams/02-three-shapes.mmd -->
```mermaid
flowchart TB
    P["Two pointers"]
    subgraph Shapes["Shapes"]
        direction TB
        C["Opposite ends, moving inwards<br/>pair sums, reversing, palindromes"]
        S["Same direction, reader and writer<br/>in-place filtering, deduplication"]
        M["One pointer per sequence<br/>merge, intersect, diff"]
        C ~~~ S ~~~ M
    end
    P --> Shapes
```

| Shape | Pointers | Typical problems |
| ----- | -------- | ---------------- |
| **Converging** | `left` starts at 0, `right` at n − 1; they move towards each other | Pair with a target sum, reverse in place, palindrome check, partition |
| **Reader / writer** | `read` visits every element; `write` marks where the next kept element goes | Remove matching items, deduplicate, compact |
| **One per sequence** | `i` walks list A, `j` walks list B | Merge, intersection, difference, sync diff |

A fourth shape, where both pointers move through the **same** sequence at **different speeds**, gets its own chapter: [Fast & Slow Pointer](../06-fast-slow-pointer/README.md). And when the two pointers bound a range whose contents matter, it's a [Sliding Window](../03-sliding-window/README.md).

### Shape 1: Converging Pointers

For a pair with sum `target` in an ascending array:

```
left = 0
right = n - 1
while left < right:
    sum = a[left] + a[right]
    if sum == target: return (left, right)
    if sum < target: left++      // a[left] is too small for every remaining partner
    else:            right--     // a[right] is too big for every remaining partner
return none
```

<!-- diagram: diagrams/03-converging.mmd -->
```mermaid
flowchart TB
    S["sum = a[left] + a[right]"] --> Q{"Compare with target"}
    Q -->|"sum #lt; target"| L["left++<br/>a[left] can't pair with anything"]
    Q -->|"sum #gt; target"| R["right--<br/>a[right] can't pair with anything"]
    Q -->|"equal"| F["Found the pair"]
    L --> S
    R --> S
```

### Why Moving a Pointer Is Safe

The algorithm never looks at most pairs. Why can't it miss the answer?

Suppose the sum is **too big**: `a[left] + a[right] > target`. Every other remaining partner of `a[right]` is some `a[k]` with `k ≥ left`, so `a[k] ≥ a[left]` (the array is sorted). Then `a[k] + a[right] ≥ a[left] + a[right] > target`. So **no** remaining pair that includes `a[right]` can work, and discarding it loses nothing. The "too small" case is the mirror image.

<!-- diagram: diagrams/04-why-safe.mmd -->
```mermaid
flowchart TB
    A["150 + 900 = 1,050 #gt; 1,000"]
    A --> B["900 with the smallest partner is too big"]
    B --> C["So 900 is too big with every partner"]
    C --> D["Discard 900: right--<br/>one step rules out a whole row of pairs"]
```

This argument is the real content of the technique. Each step eliminates an entire row (or column) of the n × n grid of pairs, which is why n − 1 steps are enough.

### Shape 2: Reader and Writer

To remove elements in place, keep a `write` index for where the next **kept** element goes:

```
write = 0
for read in 0 until n:
    if keep(a[read]):
        a[write] = a[read]
        write++
// the first `write` elements are the result; truncate the rest
```

<!-- diagram: diagrams/05-reader-writer.mmd -->
```mermaid
flowchart TB
    subgraph Arr["After processing 3, 3, 5, 7, 7"]
        direction LR
        K["kept: 3 · 5 · 7"] --- G["stale: 7 · 7"]
    end
    R["reader: next index to inspect"] --> Arr
    W["writer: next slot for a kept value"] --> Arr
    Arr --> E["End: keep the first writer elements<br/>O(n) time · O(1) space"]
```

Each element is read once and written at most once: O(n) time, O(1) extra space. Kept elements stay in their original order, so the operation is stable. For **deduplicating a sorted array**, the keep test is "different from the last kept element", `a[read] != a[write − 1]`.

Compare this with calling `removeAt(i)` for each unwanted element. Every `removeAt` shifts all later elements left by one ([Dynamic Arrays](../../02-data-structures/02-dynamic-arrays/README.md#7-time-complexity)), so removing many elements is O(n²).

### Shape 3: One Pointer per Sequence

To merge two ascending lists:

```
i = 0, j = 0
while i < a.size and j < b.size:
    if b[j] < a[i]: out.add(b[j++])
    else:           out.add(a[i++])     // tie → take from a: stable
append the rest of a, then the rest of b
```

<!-- diagram: diagrams/06-merge.mmd -->
```mermaid
flowchart TB
    A["Local: 10:01 · 10:04 · 10:09"] --> C{"Compare fronts"}
    B["Server: 10:02 · 10:04 · 10:07"] --> C
    C --> T["Take the earlier one<br/>advance that pointer"]
    T --> O["10:01 · 10:02 · 10:04 · 10:04 · 10:07 · 10:09<br/>O(n + m)"]
```

The same walk, with a different action at each step, gives several operations:

| Operation | When `a[i] == b[j]` | When `a[i] < b[j]` | When `a[i] > b[j]` |
| --------- | ------------------- | ------------------ | ------------------ |
| Merge | Output `a[i]`, advance i | Output `a[i]`, advance i | Output `b[j]`, advance j |
| Intersection | Output, advance both | Advance i | Advance j |
| A − B (only in A) | Advance both | Output `a[i]`, advance i | Advance j |
| Sync diff | "in both" | "only local" | "only server" |

<!-- diagram: diagrams/07-sync-diff.mmd -->
```mermaid
flowchart TB
    L["Local IDs: 2 · 4 · 5 · 9"] --> W["Walk both lists"]
    S["Server IDs: 1 · 2 · 5 · 7 · 9"] --> W
    W --> B["In both: 2 · 5 · 9"]
    W --> LO["Local only: 4"]
    W --> SO["Server only: 1 · 7"]
```

Every step advances at least one pointer, and neither moves backwards, so the walk takes at most n + m steps.

### How the Search Proceeds

<!-- diagram: diagrams/08-sequence.mmd -->
```mermaid
sequenceDiagram
    participant L as Left
    participant C as Check
    participant R as Right
    L->>C: 150
    R->>C: 900
    Note over C: 1,050 too big
    C->>R: move inwards
    R->>C: 750
    Note over C: 900 too small
    C->>L: move inwards
    L->>C: 200
    Note over C: 950 too small
```

---

## 5. Pointer Representation

Two pointers need no data structure of their own; they're two integers (or two iterators) over existing storage. What matters is the storage they move over.

### Arrays vs Linked Lists

| Storage | Converging | Reader / writer | One per sequence |
| ------- | ---------- | --------------- | ---------------- |
| Array / `ArrayList` | Yes: O(1) access at both ends | Yes, in place | Yes |
| Singly linked list | No: you can't step backwards from the end | Yes, by relinking nodes | Yes, with iterators |
| Doubly linked list | Yes, with head and tail pointers | Yes | Yes |
| A stream (network, file) | No | Writes to a new output | Yes: needs only the current element of each |

The last row is important. Merging and diffing need just **one current element per sequence**, so they work on streams that are far larger than memory. That's how external merge sort and large-file reconciliation work ([Chapter 26](../02-sorting/README.md#16-fintech-example)).

### Requirements

* **Converging pairs** and **sequence walks** need sorted input, sorted by the same rule on both sides. If the server sorts IDs as strings ("10" < "9") and the client sorts them as numbers, the walk misclassifies items without any error.
* **Reader / writer** doesn't need sorted input for filtering; deduplication by "same as the previous kept element" does, because it only catches **adjacent** duplicates.

### Runtime Caveats

| Runtime | In-place filtering | Note |
| ------- | ------------------ | ---- |
| JVM / Android | `MutableList.removeAll { }`, `ArrayList.removeIf { }` | Both avoid per-element shifting on array lists |
| Dart | `List.removeWhere` | O(n); `removeAt` in a loop is O(n²) |
| Swift | `removeAll(where:)`, `partition(by:)` | `removeAll(where:)` is documented as O(n) |
| JavaScript | No in-place filter; `filter` returns a new array | `splice` in a loop is O(n²); manual write index for in place |

> **Note:** On the JVM, `ArrayList<Int>` holds boxed `Integer` objects, so "in place" moves references, not numbers. For large numeric data, `IntArray` with a manual write index moves the numbers themselves.

---

## 6. Step-by-Step Execution

Find two of PayFlow's payments that sum to **₹1,000**. The amounts, sorted:

| Index | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| ----- | - | - | - | - | - | - | - |
| Amount (₹) | 150 | 200 | 350 | 400 | 600 | 750 | 900 |

**Step 1:** `left = 0` (150), `right = 6` (900). Sum = 1,050 > 1,000. 900 is too big even with the smallest partner, so discard it: `right = 5`.

**Step 2:** `left = 0` (150), `right = 5` (750). Sum = 900 < 1,000. 150 is too small even with the largest remaining partner: `left = 1`.

**Step 3:** `left = 1` (200), `right = 5` (750). Sum = 950 < 1,000: `left = 2`.

**Step 4:** `left = 2` (350), `right = 5` (750). Sum = 1,100 > 1,000: `right = 4`.

**Step 5:** `left = 2` (350), `right = 4` (600). Sum = 950 < 1,000: `left = 3`.

**Step 6:** `left = 3` (400), `right = 4` (600). Sum = **1,000**. Found: indexes 3 and 4.

<!-- diagram: diagrams/09-trace.mmd -->
```mermaid
flowchart TB
    S1["150 + 900 = 1,050 · too big → right--"] --> S2["150 + 750 = 900 · too small → left++"]
    S2 --> S3["200 + 750 = 950 · too small → left++"]
    S3 --> S4["350 + 750 = 1,100 · too big → right--"]
    S4 --> S5["350 + 600 = 950 · too small → left++"]
    S5 --> S6["400 + 600 = 1,000 · found"]
```

Six checks instead of up to 21 pairs. If no pair existed, the pointers would meet after at most n − 1 = 6 checks, and the algorithm would report "none".

---

## 7. Time Complexity

| Problem | Two pointers | Brute force | Why two pointers is linear |
| ------- | -----------: | ----------: | -------------------------- |
| Pair with target sum (sorted) | O(n) | O(n²) | Each step discards one element; at most n − 1 steps |
| Pair with target sum (unsorted) | O(n log n) | O(n²) | Sort first, then O(n) |
| Reverse / palindrome | O(n) | — | Pointers meet after n/2 steps |
| Remove matching items in place | O(n) | O(n²) with `removeAt` | Each element read once, written at most once |
| Deduplicate sorted array | O(n) | O(n²) | Same as filtering |
| Merge / intersect / diff two sorted lists | O(n + m) | O(n·m) | Each step advances at least one pointer |
| Three-way partition | O(n) | — | Each step shrinks the unseen region by one |

### Two Pointers vs a Hash Set

For "is there a pair with sum x?" on **unsorted** data, a hash set is the other classic answer: for each value v, check whether x − v has been seen. It's O(n) average time but O(n) extra memory, and it doesn't need sorting.

| Approach | Time | Extra space | Needs sorted input |
| -------- | ---: | ----------: | ------------------ |
| Nested loops | O(n²) | O(1) | No |
| Hash set | O(n) average | O(n) | No |
| Sort + two pointers | O(n log n) | O(1) to O(n) for the sort | No (sorts first) |
| Two pointers on sorted data | O(n) | O(1) | Yes |

### Measured

Worst case (no pair exists) on sorted arrays of integers, in Node 24 on a laptop:

| n | Nested loops | Two pointers | Hash set |
| ------: | ------: | ------: | ------: |
| 1,000 | ~1.9 ms | ~2.5 µs | ~53 µs |
| 10,000 | ~55 ms | ~12.5 µs | ~520 µs |
| 100,000 | (too slow) | ~125 µs | ~5.8 ms |

Both linear approaches scale linearly, but two pointers ran about 40× faster than the hash set here: it reads the array sequentially and allocates nothing, while the set allocates and hashes every value. The nested loop shows the quadratic curve: 10× more data, about 29× more time.

And on the JVM (HotSpot on a laptop, after warm-up), removing every second element from an `ArrayList` of 100,000 boxed integers:

| Approach | Time |
| -------- | ---: |
| `remove(i)` in a loop (from the end) | ~110 ms |
| `removeIf { }` | ~0.3 ms |
| Manual reader/writer compaction | ~0.3 ms |

> **Note:** Approximate single-machine figures. Android's runtime (ART) differs in detail, but the O(n²) versus O(n) gap is the same algorithmic fact.

---

## 8. Space Complexity

| Problem | Extra space | Why |
| ------- | ----------: | --- |
| Converging pair search | O(1) | Two indexes |
| In-place filter, dedupe, partition | O(1) | Writes over the input |
| Merge into a new list | O(n + m) | The output |
| Intersection / diff counts | O(1) | Counts only; O(k) if results are collected |
| Hash-set alternative | O(n) | The set |

In-place algorithms change the input. That's a problem when other code still holds the list, for example React state, a Flutter `ValueNotifier` value, or a Swift array shared through copy-on-write. In those cases you either copy first (losing the O(1) space) or use the in-place version only on data you own ([References](../../01-computer-science-foundations/06-references/README.md)).

---

## 9. Advantages and Risks

**Advantages:**

* Turns O(n²) pair problems into O(n) on sorted data.
* O(1) extra memory for in-place filtering, deduplication, reversal and partitioning.
* Merges, intersections and diffs in O(n + m), even on streams larger than memory.
* Sequential memory access, which is cache-friendly ([CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md)).

**Risks:**

* **Requires sorted input** for pairs and sequence walks, and both sequences must use the same ordering.
* **Duplicates** need care: a pair search finds one pair, not all; intersections must decide how to count repeated values.
* **Overflow** in `a[left] + a[right]` on 32-bit integers.
* **In-place mutation** of data other code still references.
* **Off-by-one errors**: `left < right` versus `left <= right`, forgetting to append the leftovers after a merge.
* **Hidden quadratic code**: `removeAt`, `splice` or `remove(element)` inside a loop.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Indexes of two elements of the ascending [sorted] array that sum to [target], or null. O(n) time, O(1) space. */
fun pairWithSum(sorted: LongArray, target: Long): Pair<Int, Int>? {
    var left = 0
    var right = sorted.lastIndex
    while (left < right) {
        val sum = sorted[left] + sorted[right]   // Long: no overflow for realistic amounts
        when {
            sum == target -> return left to right
            sum < target -> left++
            else -> right--
        }
    }
    return null
}

/** Merges two lists sorted by [comparator]. Stable: on ties, elements of [a] come first. O(n + m). */
fun <T> mergeSorted(a: List<T>, b: List<T>, comparator: Comparator<in T>): List<T> {
    val out = ArrayList<T>(a.size + b.size)
    var i = 0
    var j = 0
    while (i < a.size && j < b.size) {
        if (comparator.compare(b[j], a[i]) < 0) out.add(b[j++]) else out.add(a[i++])
    }
    while (i < a.size) out.add(a[i++])
    while (j < b.size) out.add(b[j++])
    return out
}

/** Removes duplicates from the ascending [sorted] array in place. Returns the new logical size. */
fun dedupeSorted(sorted: IntArray): Int {
    if (sorted.isEmpty()) return 0
    var write = 1
    for (read in 1 until sorted.size) {
        if (sorted[read] != sorted[write - 1]) sorted[write++] = sorted[read]
    }
    return write
}

fun main() {
    val amounts = longArrayOf(150, 200, 350, 400, 600, 750, 900)
    println(pairWithSum(amounts, 1_000))                 // (3, 4)

    val ids = intArrayOf(3, 3, 5, 7, 7, 7, 9)
    val n = dedupeSorted(ids)
    println(ids.copyOf(n).joinToString())                // 3, 5, 7, 9
}
```

What happens internally:

* `pairWithSum` uses `Long` so that adding two large amounts can't overflow. Each loop iteration discards one index, so it runs at most n − 1 times.
* `mergeSorted` preallocates the output with the exact final size, so the `ArrayList` never resizes ([Dynamic Arrays](../../02-data-structures/02-dynamic-arrays/README.md)). Taking from `b` only when it's strictly smaller keeps the merge stable.
* `dedupeSorted` compares each element with the **last kept** one (`sorted[write − 1]`), not with its neighbour in the original array, which matters once elements have been overwritten. It returns the new length; elements after it are stale and ignored.

---

## 11. Dart Example

EduVerse's offline sync compares the lesson IDs on the device with the server catalog. Both lists come back sorted (the local database query uses `ORDER BY id`, and the API returns IDs in ascending order), so one walk classifies everything:

```dart
class SyncPlan {
  SyncPlan(this.download, this.delete, this.unchanged);
  final List<int> download; // on the server, not on the device
  final List<int> delete; // on the device, no longer on the server
  final int unchanged;
}

/// Both lists must be ascending with no duplicates. O(n + m) time.
SyncPlan diffSorted(List<int> local, List<int> server) {
  final download = <int>[];
  final delete = <int>[];
  var unchanged = 0;
  var i = 0;
  var j = 0;
  while (i < local.length && j < server.length) {
    final a = local[i];
    final b = server[j];
    if (a == b) {
      unchanged++;
      i++;
      j++;
    } else if (a < b) {
      delete.add(a); // local-only
      i++;
    } else {
      download.add(b); // server-only
      j++;
    }
  }
  delete.addAll(local.sublist(i));
  download.addAll(server.sublist(j));
  return SyncPlan(download, delete, unchanged);
}

void main() {
  final plan = diffSorted([2, 4, 5, 9], [1, 2, 5, 7, 9]);
  print('download ${plan.download}, delete ${plan.delete}, unchanged ${plan.unchanged}');
  // download [1, 7], delete [4], unchanged 3
}
```

* The `while` loop ends when either list runs out; the two `addAll` calls handle the leftovers. Forgetting them is the classic merge bug.
* Memory is O(1) beyond the result lists. A hash-set version would hold both ID sets in memory at once.
* The function documents its precondition (ascending, no duplicates). If the server ever returned IDs unsorted, the plan would be wrong without any error, so a production version would check ordering in debug builds with an `assert`.

---

## 12. Android Example

### In-Place Filtering: `removeAll { }` vs `removeAt` in a Loop

EduVerse cleans up expired downloads from a list of thousands of entries:

```kotlin
// ❌ O(n²): every removeAt shifts all later elements one slot left.
for (i in downloads.indices.reversed()) {
    if (downloads[i].expiresAt < now) downloads.removeAt(i)
}

// ✅ O(n): a single reader/writer pass.
downloads.removeAll { it.expiresAt < now }
```

<!-- diagram: diagrams/11-compaction-vs-remove.mmd -->
```mermaid
flowchart TB
    Q["Remove 50,000 of 100,000 items"]
    Q --> R["remove(i) in a loop<br/>each removal shifts the tail"]
    Q --> C["Reader and writer compaction<br/>removeIf · removeAll · removeWhere"]
    R --> RR["O(n²) · ~110 ms measured"]
    C --> CR["O(n) · ~0.3 ms measured"]
```

* For array-backed lists, Kotlin's `MutableList.removeAll(predicate)` compacts the list with a read index and a write index, then truncates the tail once. Java's `ArrayList.removeIf` likewise avoids per-element shifting.
* Iterating **backwards** in the first version avoids skipping elements, so it's correct; it's just slow. Removing half of 100,000 items took about 110 ms on a laptop JVM, against about 0.3 ms for `removeIf`. On a phone's main thread, 110 ms is a visible freeze.

### Sync Against Room with Sorted IDs

```kotlin
@Dao
interface LessonDao {
    @Query("SELECT id FROM lesson ORDER BY id")
    suspend fun localIds(): List<Long>

    @Query("DELETE FROM lesson WHERE id IN (:ids)")
    suspend fun deleteAll(ids: List<Long>)
}
```

* `ORDER BY id` on the primary key returns rows in key order without a separate sort step, because the table is stored as a B-tree keyed on its integer primary key.
* The two-pointer diff then runs in memory over the two sorted ID lists, as in the Dart example.
* SQLite limits the number of parameters in one statement (historically 999 by default, higher in newer versions), so a very large `IN (:ids)` list should be split into chunks.

---

## 13. Flutter Example

A chat screen shows two sources at once: **pending** messages the user just sent (not yet confirmed) and **confirmed** messages from the server. Both are kept sorted by time, so the screen merges them with two pointers instead of concatenating and re-sorting on every update.

<!-- diagram: diagrams/12-optimistic-merge.mmd -->
```mermaid
flowchart TB
    P["Pending sends<br/>sorted by local time"] --> M["Two-pointer merge"]
    C["Confirmed from server<br/>sorted by server time"] --> M
    M --> D["Skip duplicates by client ID"]
    D --> UI["One ordered list for the UI"]
```

```dart
import 'package:flutter/foundation.dart';

class Message {
  const Message(this.clientId, this.sentAtMs, this.text);
  final String clientId;
  final int sentAtMs;
  final String text;
}

class ThreadModel extends ChangeNotifier {
  List<Message> _confirmed = const []; // ascending sentAtMs
  List<Message> _pending = const []; // ascending sentAtMs
  List<Message> _visible = const [];

  List<Message> get visible => _visible;

  void update({List<Message>? confirmed, List<Message>? pending}) {
    _confirmed = confirmed ?? _confirmed;
    _pending = pending ?? _pending;
    _visible = _merge(_confirmed, _pending);
    notifyListeners();
  }

  static List<Message> _merge(List<Message> confirmed, List<Message> pending) {
    final confirmedIds = {for (final m in confirmed) m.clientId};
    final out = <Message>[];
    var i = 0;
    var j = 0;
    while (i < confirmed.length || j < pending.length) {
      if (j < pending.length && confirmedIds.contains(pending[j].clientId)) {
        j++; // already confirmed: show the server copy only
        continue;
      }
      final takePending = i >= confirmed.length ||
          (j < pending.length && pending[j].sentAtMs < confirmed[i].sentAtMs);
      out.add(takePending ? pending[j++] : confirmed[i++]);
    }
    return out;
  }
}
```

* The merge is O(n + m) plus O(n) to build the set of confirmed client IDs, which removes a pending message as soon as its confirmed copy arrives.
* The model builds a new `_visible` list instead of mutating the old one, so widgets holding the old list never see it change underneath them.
* Both lists must be ordered by a comparable time. Device clocks and server clocks can disagree, so production apps often order pending messages after all confirmed ones, or stamp them with an estimated server time.

---

## 14. iOS Example

A palindrome check is the simplest converging-pointer algorithm: compare the two ends and move inwards.

<!-- diagram: diagrams/13-palindrome.mmd -->
```mermaid
flowchart TB
    S["Code: R A C E C A R"] --> C1["R = R"]
    C1 --> C2["A = A"]
    C2 --> C3["C = C"]
    C3 --> M["Pointers meet at E<br/>palindrome · n/2 comparisons"]
```

```swift
/// Case-insensitive palindrome check on letters and digits, using String.Index
/// so that every Character (including emoji and accented letters) is handled correctly.
func isPalindrome(_ s: String) -> Bool {
    let chars = s.lowercased().filter { $0.isLetter || $0.isNumber }
    guard !chars.isEmpty else { return true }
    var left = chars.startIndex
    var right = chars.index(before: chars.endIndex)
    while left < right {
        if chars[left] != chars[right] { return false }
        chars.formIndex(after: &left)
        chars.formIndex(before: &right)
    }
    return true
}

struct Upload {
    let lessonId: Int
    let failed: Bool
}

var queue = [Upload(lessonId: 1, failed: false), Upload(lessonId: 2, failed: true),
             Upload(lessonId: 3, failed: false), Upload(lessonId: 4, failed: true)]

// Move failed uploads to the end in one pass; returns the index of the first failed one.
let firstFailed = queue.partition(by: { $0.failed })
print(queue[..<firstFailed].map(\.lessonId), queue[firstFailed...].map(\.lessonId))

// In-place removal: O(n), a reader/writer pass inside the standard library.
queue.removeAll(where: { $0.failed })
print(isPalindrome("Race car"), isPalindrome("PayFlow"), queue.count)   // true false 2
```

* Swift `String`s can't be indexed by `Int`, because a `Character` can span several bytes. Two pointers walk `String.Index` values with `formIndex(after:)` and `formIndex(before:)`, so "é" or an emoji counts as one character.
* The `guard` handles the empty string, which has no last character, so `index(before:)` would be invalid.
* `partition(by:)` is converging two pointers in the standard library: it moves elements matching the predicate to the end and returns the boundary. Like quicksort's partition, it **doesn't keep order**.
* `removeAll(where:)` is documented as O(n). `Upload` is a struct, so the array's buffer holds the values themselves, and compaction moves them within that buffer.

---

## 15. React Native Example

```ts
import { useMemo } from 'react';

export type FeedItem = { id: string; at: number };

/** Merges two lists sorted by `at` (ascending). Stable: on ties, `a` comes first. O(n + m). */
export function mergeByTime<T extends FeedItem>(a: readonly T[], b: readonly T[]): T[] {
  const out: T[] = new Array(a.length + b.length);
  let i = 0;
  let j = 0;
  let k = 0;
  while (i < a.length && j < b.length) out[k++] = b[j].at < a[i].at ? b[j++] : a[i++];
  while (i < a.length) out[k++] = a[i++];
  while (j < b.length) out[k++] = b[j++];
  return out;
}

/** Combines on-device pending payments with confirmed ones for one timeline. */
export function useTimeline<T extends FeedItem>(confirmed: readonly T[], pending: readonly T[]): T[] {
  return useMemo(() => mergeByTime(confirmed, pending), [confirmed, pending]);
}
```

* `new Array(a.length + b.length)` allocates once, then fills every slot, so the array ends up with no holes.
* The inputs are `readonly`: the merge never mutates React state, it returns a new array.
* `useMemo` recomputes the merge only when one of the input arrays changes identity. It's O(n + m), much cheaper than `[...confirmed, ...pending].sort(…)`, which is O((n + m) log(n + m)) on every change.
* The merged array lives in the JS heap; `FlatList` only hands visible items to native views.
* JavaScript has no built-in in-place filter: `arr.filter()` allocates a new array, and calling `splice` in a loop is O(n²). For in-place compaction, use a write index and then set `arr.length = write`.

---

## 16. FinTech Example

### Matching a Split Payment

Disputes like the one in the introduction need the pair search, plus business rules: same customer, same card, within a time window.

<!-- diagram: diagrams/14-split-payment.mmd -->
```mermaid
flowchart TB
    D["Dispute: charged ₹1,000 in two parts"] --> S["Sort the day's payments by amount"]
    S --> P["Converging pointers"]
    P --> F["Pair found: ₹400 + ₹600"]
    F --> V["Verify the same card and time window"]
```

```kotlin
data class Payment(val id: String, val cardId: String, val amountPaise: Long, val atMs: Long)

/** Pairs of the same card's payments that sum to [disputedPaise] within [windowMs] of each other. */
fun splitCandidates(payments: List<Payment>, disputedPaise: Long, windowMs: Long): List<Pair<Payment, Payment>> {
    val out = mutableListOf<Pair<Payment, Payment>>()
    for ((_, cardPayments) in payments.groupBy { it.cardId }) {
        val sorted = cardPayments.sortedBy { it.amountPaise }
        var left = 0
        var right = sorted.lastIndex
        while (left < right) {
            val sum = sorted[left].amountPaise + sorted[right].amountPaise
            when {
                sum < disputedPaise -> left++
                sum > disputedPaise -> right--
                else -> {
                    if (kotlin.math.abs(sorted[left].atMs - sorted[right].atMs) <= windowMs) {
                        out += sorted[left] to sorted[right]
                    }
                    left++
                    right--
                }
            }
        }
    }
    return out
}
```

* Grouping by card keeps unrelated payments out of the search. Within each group the search is O(k log k) for the sort plus O(k) for the walk.
* On a match it moves **both** pointers inwards to look for further candidate pairs. That finds several distinct matches, but with duplicate amounts (three ₹500 payments) it won't list every combination; a support tool that needs all of them should handle runs of equal amounts explicitly.
* The time-window check happens after the amount match. Searching on amount first and filtering by time second keeps the algorithm simple.

### Merging Statements

A customer's combined statement merges several accounts' transaction lists, each sorted by time. Two lists merge with two pointers; **k** lists merge with a min-heap holding the current head of each list, O(N log k) for N transactions in total ([Heap](../../02-data-structures/13-heap/README.md)). Reconciling a ledger against a bank file is the sorted diff from the [sorting chapter](../02-sorting/README.md#16-fintech-example).

---

## 17. EdTech Example

| EduVerse situation | Two-pointer shape |
| ------------------ | ----------------- |
| Present students ∩ enrolled students, both sorted by roll number | One pointer per list: intersection |
| Downloaded lessons vs catalog | One pointer per list: sync diff |
| Remove expired downloads | Reader/writer: `removeAll { }` |
| Duplicate attendance scans (same student scanned twice in a row) | Reader/writer dedupe on a sorted log |
| Order quiz answers: correct, partially correct, wrong | Three-way partition |

The three-way partition (Dijkstra's Dutch national flag problem) keeps three regions with three indexes: `low` (end of the first group), `mid` (next unseen) and `high` (start of the last group). Each step looks at `a[mid]` and either swaps it to the low region, leaves it in the middle, or swaps it to the high region, shrinking the unseen region by one.

<!-- diagram: diagrams/10-dutch-flag.mmd -->
```mermaid
flowchart TB
    subgraph Arr["Array regions"]
        direction LR
        F["Failed<br/>0 until low"] --- P["Pending<br/>low until mid"] --- U["Unseen<br/>mid..high"] --- S["Succeeded<br/>after high"]
    end
    Arr --> R["Look at a[mid]: failed → swap to low<br/>pending → mid++ · succeeded → swap to high"]
```

For payment statuses `S F P S F S P F` (succeeded, failed, pending), one pass with 6 swaps produces `F F F P P S S S`. Like other swap-based partitions, it doesn't preserve the original order within each group.

---

## 18. AI Example

### Showing What the AI Changed

EduVerse's AI tutor suggests corrections to a student's written answer. Instead of replacing the whole text field (which moves the cursor and loses the student's place), the app finds the **changed span**: the longest common prefix, scanned from the left, and the longest common suffix, scanned from the right.

<!-- diagram: diagrams/15-text-diff.mmd -->
```mermaid
flowchart TB
    A["Old: … mitochondria is …"] --> P["Scan matching prefix from the left"]
    B["New: … mitochondrion is …"] --> P
    P --> S["Scan matching suffix from the right"]
    S --> R["Changed: 'a' → 'on'<br/>update only that span"]
```

```kotlin
data class Edit(val start: Int, val removed: String, val inserted: String)

/** The single span where [old] and [new] differ. O(n) time, O(1) extra space. */
fun changedSpan(old: String, new: String): Edit {
    var prefix = 0
    val maxPrefix = minOf(old.length, new.length)
    while (prefix < maxPrefix && old[prefix] == new[prefix]) prefix++
    var suffix = 0
    while (suffix < old.length - prefix && suffix < new.length - prefix &&
        old[old.length - 1 - suffix] == new[new.length - 1 - suffix]
    ) suffix++
    return Edit(prefix, old.substring(prefix, old.length - suffix), new.substring(prefix, new.length - suffix))
}
```

For "The mitochondria is the powerhouse of the cell." → "The mitochondrion is …", the prefix match covers 15 characters and the suffix 31, so the edit is `"a"` → `"on"` at position 15. The UI highlights just that span.

* The suffix loop is bounded by `length − prefix` on both strings, so the two scans never overlap.
* This finds **one** contiguous changed region. For several separate edits, you need a full diff algorithm (a dynamic programming problem, [Chapter 36](../12-dynamic-programming/README.md)); the prefix/suffix trim is still the standard first step, because it shrinks the input the expensive algorithm has to process.
* Kotlin `String` indexes are UTF-16 code units, so an emoji can be split in the middle. Production code should adjust the boundaries so they don't fall inside a surrogate pair.

### Merging Ranked Results

A tutor that searches course notes may combine a keyword search and a vector search, each returning results sorted by score. If the scores are on a comparable scale, a two-pointer merge produces one ranked list, skipping documents that appear in both. (When scores aren't comparable, rank-based fusion methods are used instead.)

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing offline sync for a notes app, you would have the server stream item IDs in sorted order so the client can diff against its sorted local index in one pass. |
| **Stripe** | If designing a dispute tool, you would group a customer's charges by card, sort by amount and use converging pointers to surface split-charge candidates. |
| **Adyen** | If designing a combined statement across accounts, you would merge each account's time-sorted transactions with a k-way merge rather than concatenating and re-sorting. |
| **Cashfree** | If designing webhook processing, you would deduplicate a sorted delivery log in place, keeping the first copy of each event ID. |
| **Paytm** | If designing a payments list that shows pending and confirmed items together, you would merge the two sorted sources instead of re-sorting the whole list on every update. |
| **Physics Wallah** | If designing download management, you would remove expired lessons with a single in-place compaction pass rather than removing items one by one. |
| **Teachmint** | If designing attendance, you would intersect the sorted present list with the sorted roster in one walk to find absentees and unexpected scans. |

---

## 20. Architecture Insight

Two pointers turn a property of the data (it's sorted) into a property of the system (it's linear and streamable). The architectural decision is often **making the data sorted on purpose**.

<!-- diagram: diagrams/16-sorted-protocols.mmd -->
```mermaid
flowchart TB
    S["Server streams IDs in sorted order"] --> W["Client walks its sorted<br/>local index alongside"]
    W --> O["Diff, merge or intersect<br/>without loading either side"]
    O --> Rq["Requires: same ordering rule<br/>on both sides"]
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Sorted walk vs hash set | Sorted walk: O(1) memory, streams, needs order | Hash set: any order, O(n) memory |
| In place vs copy | In place: O(1) memory, mutates shared data | Copy: safe for shared state, O(n) memory |
| Sort first vs index | Sort once per operation | Keep data indexed by key (database primary key) so it's always sorted |
| Merge vs re-sort | Merge: O(n + m) | Re-sort: simpler, O((n + m) log(n + m)) |

How experienced teams apply this:

* **Design sync APIs to return keys in sorted order**, documented with the exact ordering rule (numeric or byte-wise), so clients can diff by walking.
* **Store data indexed by its key** so local queries come back sorted for free.
* **Reach for library compaction** (`removeAll { }`, `removeWhere`, `removeAll(where:)`) and treat `removeAt` inside a loop as a code smell.
* **Merge instead of re-sorting** when combining already-ordered sources (pending and confirmed items, several accounts).
* **Respect ownership**: in-place algorithms only on data the code owns; return new collections to UI state.

Experienced engineers ask:

> "Is this data already sorted somewhere upstream — and can I keep it that way?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's offline sync runs when the app opens. The device holds about 20,000 downloaded lesson IDs in Room; the server catalog for the student's courses has a similar number. About 10% differ on each side. The diff decides what to download and what to delete, and it runs on a mid-range phone during startup.

**Should the team:**

* **Option A** — Load both ID lists into hash sets and check each ID against the other set?
* **Option B** — Fetch both lists sorted by ID (local `ORDER BY id`, server returns IDs ascending) and walk them with two pointers?

<!-- diagram: diagrams/17-sync-decision.mmd -->
```mermaid
flowchart TB
    S["Diff 20,000 local lesson IDs<br/>against the server catalog"] --> D{"Approach?"}
    D -->|"Option A"| A["Load both into hash sets"]
    D -->|"Option B"| B["Walk both sorted lists"]
    A --> AR["Any order · O(n + m) average<br/>~2.2 ms measured · two sets in memory"]
    B --> BR["Needs sorted input · O(n + m)<br/>~43 µs measured · O(1) extra memory"]
```

**Discussion:** Both options are O(n + m). Option A works with input in any order, which is its real strength: if the server can't promise an order, it's the safe choice. But it builds two sets of about 20,000 entries each, and in a Node test the hash-set diff of 19,800 IDs per side took about **2.2 ms**.

Option B uses no extra memory beyond the results and reads both lists sequentially. The same test took about **43 µs**, roughly 50× faster. Room returns primary keys in order essentially for free, and sorting on the server is a one-line change to the API. Because the walk only needs the current element of each list, it can later stream pages of IDs without ever loading the whole catalog.

Production teams choose **Option B**, with two safeguards: the API contract states the ordering rule exactly (numeric ascending, so "10" never sorts before "9"), and debug builds assert that both lists are ascending before the walk. At 20,000 IDs both options are fast enough for startup, so the deciding factors are memory and streaming. Option B is ready to scale to catalogs far larger than memory; Option A isn't.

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

* Two pointers walk two indexes through data in a coordinated way, replacing nested loops with a single pass.
* Converging pointers find pairs in sorted data in O(n): when a sum is too big, the larger element can't pair with anything remaining, so it's discarded.
* Reader/writer pointers filter, deduplicate and compact arrays in place in O(n) time and O(1) space; `removeAt` in a loop is O(n²) (~110 ms versus ~0.3 ms for 100,000 items on a laptop JVM).
* One pointer per sorted sequence merges, intersects and diffs in O(n + m), and works on streams larger than memory.
* Sorted inputs must use the same ordering rule on both sides; duplicates and overflow need explicit handling.
* Hash sets solve similar problems without sorting but use O(n) memory; on already-sorted data, two pointers were 40–50× faster in measurements.
* Designing data to arrive sorted (indexed keys, sorted sync APIs) is what makes these linear algorithms possible.

**Next chapters:** [Prefix Sum](../05-prefix-sum/README.md) · [Fast & Slow Pointer](../06-fast-slow-pointer/README.md) · [Sliding Window](../03-sliding-window/README.md)

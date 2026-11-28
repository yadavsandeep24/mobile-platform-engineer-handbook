# Chapter 26 – Sorting

> **Volume 3 – Algorithms**
>
> *"Sorting is the work you do once so that everything afterwards gets cheaper."*

---

## 1. Introduction

PayFlow's transaction history shows the newest payments first. A merchant taps **Sort by amount**, scrolls, then taps it again to go back. Two things must be true:

* Payments of the same amount should still appear newest first, not shuffled.
* The list of 5,000 payments should re-order instantly, without freezing the screen.

The first requirement is about **stability**: whether a sort keeps equal items in their original order. The second is about **complexity**: a simple sort that compares every pair needs millions of comparisons for a few thousand items, while a good one needs tens of thousands.

To make the difference concrete: sorting 2,000 random values with **insertion sort** took about **987,000 comparisons** in a test run. **Merge sort** took about **19,400**, roughly 50 times fewer. At 100,000 items, the gap is thousands of times.

**Sorting** means arranging items in order by a **key** (amount, date, name, score) using a **comparison rule**. It's one of the most-studied problems in computer science, because sorted data makes so much else cheap: binary search ([Chapter 25](../01-binary-search/README.md)), merging two lists, finding duplicates, and showing users a predictable order.

<!-- diagram: diagrams/01-why-sort.mmd -->
```mermaid
flowchart TB
    U["Unsorted list"] --> S["Sort once · O(n log n)"]
    subgraph After["Then, cheaply"]
        direction TB
        B["Binary search · O(log n)"]
        M["Merge two lists · O(n)"]
        D["Remove duplicates · O(n)"]
        R["Display in a predictable order"]
        B ~~~ M ~~~ D ~~~ R
    end
    S --> After
```

You'll rarely write a sorting algorithm in production; every platform ships an excellent one. But you'll constantly make decisions that depend on how they work: whether ties stay in order, why a comparator crashes, when to sort on a background thread, when to let the database sort, and when you don't need a full sort at all.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how insertion sort, merge sort and quicksort work, and their best and worst cases.
* Explain **stability**, why it matters for multi-key sorting, and which platform sorts guarantee it.
* Explain why comparison sorts can't beat O(n log n), and how counting sort sidesteps the limit.
* Write correct comparators, and recognize the bugs that make sorts throw or misorder.
* Choose between sorting in memory, in the database or on the server, and between full sorts, partial sorts and keeping data sorted incrementally.
* Use the sorting APIs on Kotlin, Dart, Swift and JavaScript safely.

---

## 2. Why Was Sorting Invented?

### The Problem: Making Records Usable

Businesses and governments sorted records long before computers. In the 1890s, the US census was tabulated with Herman Hollerith's punched-card machines, and **card sorters** that distributed cards into bins by one column at a time became standard office equipment. Sorting the deck one digit at a time, starting from the last digit, is the idea behind **radix sort**.

When electronic computers arrived, sorting was one of the first things they were asked to do. Payroll, inventory and billing all meant matching transaction records against master files, and matching is far easier when both are sorted by the same key.

### The Classic Algorithms

* **Merge sort** is usually credited to John von Neumann, around 1945. It sorts by splitting the data in half, sorting each half, and merging.
* **Quicksort** was invented by Tony Hoare around 1959–1961. It partitions data around a "pivot" value, in place.
* **Heap sort** (J. W. J. Williams, 1964) uses a heap to sort in place with a guaranteed O(n log n) ([Heap](../../02-data-structures/13-heap/README.md)).
* **TimSort**, designed by Tim Peters for Python in 2002, combines merge sort and insertion sort and exploits runs of already-ordered data. Java adopted it for sorting objects in Java 7, so it's what sorts lists on Android today.

### Why Simple Sorts Weren't Enough

The simple approaches (bubble sort, selection sort, insertion sort) compare items roughly pairwise, so their work grows with n². That's fine for 20 items and hopeless for 1,000,000. The better algorithms bring the cost down to about n log₂ n comparisons, which turns a trillion comparisons into about 20 million.

> **Clarification:** You'll see "sorting" used for two separate decisions: the **algorithm** (merge sort, quicksort…) and the **order** (the key and comparison rule). Most production bugs come from the second, not the first.

---

## 3. Problem Statement

> **How do we put n items in order by a key, quickly, without losing the order of equal items, and without blocking the user?**

### EduVerse

* Rank students on a leaderboard by score, with a fair rule for ties.
* Sort student names correctly for Indian languages, not by raw character codes.
* Order an offline download queue by priority, then by lesson order.
* Summarize quiz scores (0–100) for a million students across a district.

### PayFlow

* Sort transaction history by date, amount or merchant, keeping ties in a sensible order.
* Reconcile PayFlow's ledger against a bank's settlement file.
* Build a canonical, sorted parameter string before signing an API request.
* Insert live transactions into an already-sorted list.

### Engineering Challenge

| Application     | Sort | Risk |
| --------------- | ---- | ---- |
| Messaging App   | Messages by server timestamp | Clock skew, unstable ties reorder messages |
| Video Streaming | Recommendations by score | Sorting thousands when only the top 20 are shown |
| FinTech App     | Transactions by amount, then date | Unstable sort shuffles equal amounts |
| EdTech App      | Leaderboard and names | Byte-order sorting of non-English names |
| AI Assistant    | Token or document scores | Full sort of a whole vocabulary per token |

Engineers must decide:

* What's the key, and what's the tie-breaker?
* Must equal items keep their existing order (stability)?
* How large is the data, and is it already nearly sorted?
* Where should sorting happen: server, database, background thread or UI thread?
* Is a full sort needed, or only the top k, or an incremental insert?

---

## 4. Internal Working

All the classic algorithms are **comparison sorts**: they learn about the order only by asking "is `a` before `b`?". This section explains the three you must know, then the tools that real libraries use.

| Component | Role |
| --------- | ---- |
| Key | The value items are ordered by (amount, timestamp, name) |
| Comparator | A function returning negative, zero or positive for "before", "equal", "after" |
| Stability | Whether equal items keep their input order |
| In place | Whether the sort needs only O(1) or O(log n) extra memory |
| Adaptivity | Whether the sort runs faster on nearly sorted input |

### Stability

A sort is **stable** if items that compare as equal stay in the same relative order as in the input.

<!-- diagram: diagrams/02-stability.mmd -->
```mermaid
flowchart TB
    I["By date: ₹500 A · ₹200 B · ₹500 C · ₹200 D"]
    I --> St["Stable sort by amount"]
    I --> Un["Unstable sort by amount"]
    St --> SR["₹200 B · ₹200 D · ₹500 A · ₹500 C<br/>ties still in date order"]
    Un --> UR["₹200 D · ₹200 B · ₹500 A · ₹500 C<br/>ties may swap"]
```

Stability is what makes **multi-key sorting** work by successive sorts. If the list is already sorted by date and you stably sort it by amount, equal amounts stay in date order, so you get "by amount, then by date" for free. With an unstable sort, the date order among equal amounts is lost.

### Insertion Sort

Build a sorted prefix one item at a time. Take the next item and slide it left past every larger item:

```
insertionSort(a):
    for i in 1 until n:
        x = a[i]
        j = i - 1
        while j >= 0 and a[j] > x:
            a[j + 1] = a[j]       // shift right
            j = j - 1
        a[j + 1] = x
```

<!-- diagram: diagrams/03-insertion-sort.mmd -->
```mermaid
flowchart TB
    P["Sorted prefix: 3 · 8 · 12 · 17<br/>next element: 9"]
    P --> S1["17 #gt; 9 → shift right"]
    S1 --> S2["12 #gt; 9 → shift right"]
    S2 --> S3["8 #lt;= 9 → stop"]
    S3 --> R["3 · 8 · 9 · 12 · 17<br/>3 comparisons, 2 shifts"]
```

* **Stable** (it only shifts strictly larger items), **in place**, and **adaptive**: on already-sorted input the inner loop never runs, so it's O(n).
* On random input, each item slides past about half the sorted prefix: about n²/4 comparisons, O(n²).
* It's the fastest choice for **small** arrays, which is why TimSort, Dart's sort and others switch to it below a size threshold (about 32 elements in Dart's case).

### Merge Sort

Split the array in half, sort each half recursively, then **merge** the two sorted halves:

```
mergeSort(a):
    if a.size < 2: return a
    left  = mergeSort(first half)
    right = mergeSort(second half)
    return merge(left, right)

merge(left, right):
    while both have items:
        take the smaller front item  (on a tie, take from left)
    append whatever remains
```

<!-- diagram: diagrams/04-merge-sort-tree.mmd -->
```mermaid
flowchart TB
    A["8 items"] --> B1["4 items"]
    A --> B2["4 items"]
    B1 --> C1["2 · 2"]
    B2 --> C2["2 · 2"]
    C1 --> D["Single items are already sorted"]
    C2 --> D
    D --> M["Merge back up: 3 levels<br/>each level touches all 8 items"]
```

* Splitting in half gives about log₂ n **levels**. At each level, the merges together touch every item once: O(n) per level. Total: **O(n log n) in every case**.
* Taking from the **left** on ties makes it **stable**.
* Merging needs a temporary buffer: **O(n) extra space**.

<!-- diagram: diagrams/05-merge-step.mmd -->
```mermaid
flowchart TB
    L["Left: 100D · 200B · 500A · 500C"]
    R["Right: 100G · 200E · 300F · 400H"]
    L --> C{"Compare fronts"}
    R --> C
    C --> T["Take the smaller<br/>tie → take from the left"]
    T --> O["100D · 100G · 200B · 200E · 300F · 400H · 500A · 500C<br/>6 comparisons"]
```

### Quicksort

Pick a **pivot**, **partition** the array so smaller items are on its left and larger items on its right, then sort each side recursively:

```
quickSort(a, lo, hi):
    if hi - lo < 2: return
    p = partition(a, lo, hi)      // pivot ends at its final index p
    quickSort(a, lo, p)
    quickSort(a, p + 1, hi)
```

<!-- diagram: diagrams/06-quicksort-partition.mmd -->
```mermaid
flowchart TB
    A["7 · 2 · 9 · 4 · 1 · 8 · 5<br/>pivot = 5"]
    A --> P["Partition around 5"]
    P --> L["2 · 4 · 1"]
    P --> M["5 · in final position"]
    P --> R["9 · 8 · 7"]
    L --> Rec["Recurse on both sides"]
    R --> Rec
```

* Partitioning is done **in place** by swapping, so quicksort needs only the recursion stack: O(log n) extra space on average.
* With good pivots, each partition halves the problem: **O(n log n) average**.
* With bad pivots (always the smallest or largest), each partition removes just one item: **O(n²)**. The classic trigger is choosing the last element as the pivot on already-sorted input.
* Swapping across long distances makes it **unstable**.

<!-- diagram: diagrams/07-quicksort-worst.mmd -->
```mermaid
flowchart TB
    S["Already sorted input<br/>pivot = last element"]
    S --> P1["Split n → n−1 and 0"]
    P1 --> P2["Split n−1 → n−2 and 0"]
    P2 --> P3["… n levels deep …"]
    P3 --> W["n + (n−1) + … + 1 ≈ n²/2<br/>comparisons"]
    W --> F["Fix: random or median-of-three pivot<br/>introsort falls back to heap sort"]
```

Production quicksorts defend against the worst case with random or median-of-several pivots, and **introsort** switches to heap sort if recursion gets too deep. Java's sort for primitive arrays (`int[]`, `long[]`) is a **dual-pivot quicksort**; stability doesn't matter for primitives, because equal numbers are indistinguishable.

### Why O(n log n) Is the Floor for Comparison Sorts

Any comparison sort can be drawn as a **decision tree**: each comparison is a yes/no branch, and each leaf is one possible ordering of the input. With n items there are n! (n factorial) possible orderings, so the tree needs at least n! leaves. A binary tree with n! leaves has height at least log₂(n!), which is roughly n log₂ n − 1.44n.

<!-- diagram: diagrams/08-decision-tree.mmd -->
```mermaid
flowchart TB
    Q["Sort 3 items: a, b, c"] --> C1{"a #lt; b?"}
    C1 -->|"yes"| C2{"b #lt; c?"}
    C1 -->|"no"| C3{"a #lt; c?"}
    C2 --> L["Each leaf is one of 3! = 6 orderings"]
    C3 --> L
    L --> B["Tree height ≥ log2 n!<br/>≈ n log2 n comparisons"]
```

| n | log₂(n!) (minimum worst-case comparisons) | n log₂ n |
| --------: | ---------: | ---------: |
| 8 | 15 | 24 |
| 1,000 | 8,529 | 9,966 |
| 1,000,000 | ~18.5 million | ~19.9 million |

So merge sort is within a small constant of the best possible comparison sort.

### TimSort: What Your Platform Actually Uses

Real data is rarely random. A transaction list is often already sorted by date, or sorted with a few new items appended. **TimSort** exploits this:

1. Scan the input for **runs**: stretches that are already ascending (or strictly descending, which it reverses).
2. Extend short runs to a minimum length with binary insertion sort.
3. Merge runs pairwise, keeping the merges balanced, with a "galloping" mode that skips ahead when one run keeps winning.

<!-- diagram: diagrams/09-timsort-runs.mmd -->
```mermaid
flowchart TB
    I["Input: 1 2 3 4 9 · 8 7 6 · 10 11 12"]
    I --> R1["Run 1: ascending 1–9"]
    I --> R2["Run 2: descending → reversed"]
    I --> R3["Run 3: ascending 10–12"]
    R1 --> M["Merge runs like merge sort"]
    R2 --> M
    R3 --> M
    M --> O["Sorted input: about n comparisons"]
```

> **Simplified model:** The diagram shows runs in an 11-item array. In reality TimSort would simply insertion-sort an array that small; runs matter for larger inputs.

On already sorted input, TimSort makes just n − 1 comparisons (measured: 99,999 for 100,000 items, both in Node's V8 and on the JVM). It's stable, O(n log n) in the worst case, and needs up to n/2 extra slots for merging.

### Non-Comparison Sorts

If keys are small integers, you don't need to compare at all. **Counting sort** counts how many times each key appears, turns the counts into output positions, and places each item: O(n + k) for keys in a range of size k.

<!-- diagram: diagrams/10-counting-sort.mmd -->
```mermaid
flowchart TB
    I["Quiz scores 0–10<br/>7 · 3 · 7 · 10 · 3 · 0"]
    I --> C["Count each score<br/>0:1 · 3:2 · 7:2 · 10:1"]
    C --> P["Running totals give<br/>each score's output position"]
    P --> O["0 · 3 · 3 · 7 · 7 · 10<br/>O(n + k) · no comparisons"]
```

**Radix sort** applies a stable counting sort one digit (or byte) at a time. These beat O(n log n) because they use the key's structure instead of comparisons, so the decision-tree limit doesn't apply. They only fit keys like scores, ages or fixed-width IDs.

---

## 5. Sort Keys, Comparators and Memory

### The Comparator Contract

A comparator `compare(a, b)` returns a negative number if `a` comes first, zero if they're equal in this order, and a positive number if `b` comes first. Every sort assumes it behaves consistently:

<!-- diagram: diagrams/11-comparator-contract.mmd -->
```mermaid
flowchart TB
    C["compare(a, b)"]
    subgraph Rules["Rules"]
        direction TB
        R1["Antisymmetric<br/>sign of compare(a,b) = −sign of compare(b,a)"]
        R2["Transitive<br/>a #lt; b and b #lt; c → a #lt; c"]
        R3["Returns 0 for equal items"]
        R1 ~~~ R2 ~~~ R3
    end
    C --> Rules
    Rules --> B["Broken → wrong order, or JVM TimSort throws<br/>Comparison method violates its general contract"]
```

Two common ways to break it:

| Bug | Example | What happens |
| --- | ------- | ------------ |
| Subtraction overflow | `(a, b) -> a - b` on large `Int`s | `MIN_VALUE - 5` wraps positive; order is wrong |
| Never returning 0 | `if (a < b) -1 else 1` | `compare(a, a) = 1`; inconsistent |
| Mutable keys | Sorting by a field another thread changes | Order is inconsistent mid-sort |
| Inconsistent mixed rules | Different rules depending on argument order | Not antisymmetric |

On the JVM, TimSort detects some inconsistencies and throws `IllegalArgumentException: Comparison method violates its general contract!`. Detection depends on the data: in a test sorting 2,000 numbers with a comparator that never returns 0, it threw in only 18 of 50 shuffles. That's why this bug often appears as a rare production crash rather than a test failure. A subtraction comparator, by contrast, never throws; it silently returned `[0, 2147483647, -3, 5, -2147483648]` for five integers in the same test.

Use the library helpers: `compareBy`, `compareValues` and `Long.compare` in Kotlin, `Comparable.compareTo` in Dart, and `<` on `Comparable` types in Swift. They handle the edge cases.

### What Moves in Memory

* Sorting a `List<Txn>` on the JVM moves **references**, not the `Txn` objects. Each swap or copy is one pointer ([References](../../01-computer-science-foundations/06-references/README.md)).
* Sorting an `IntArray` or `LongArray` moves the numbers themselves, with no boxing, and uses dual-pivot quicksort.
* Sorting a Swift `Array` of structs moves the struct values themselves. For large structs, sorting an array of indexes or keys can move less data.
* In JavaScript, arrays of objects hold references; typed arrays (`Float64Array`) sort numbers in place, numerically by default.

### The Cost of Computing Keys

`sortedBy { it.name.lowercase() }` calls the key selector inside the comparator, so it runs for both items on every comparison: about 2 n log₂ n times. For an expensive key (lowercasing, parsing a date string, locale collation), compute keys once first:

```kotlin
val sorted = students
    .map { it to it.name.lowercase() }          // n key computations
    .sortedBy { it.second }
    .map { it.first }
```

This "decorate, sort, undecorate" pattern trades O(n) extra memory for far fewer key computations.

### Runtime Caveats

| Runtime | Default object sort | Stable? | Extra memory |
| ------- | ------------------- | ------- | ------------ |
| JVM / Android (Kotlin `sortedWith`, `sortBy`) | TimSort | Yes (documented) | Up to n/2 references |
| JVM primitives (`IntArray.sort()`) | Dual-pivot quicksort | N/A | O(log n) |
| Dart `List.sort` | Insertion sort for short lists (about 32 elements), dual-pivot quicksort above | **No** (documented) | O(log n) |
| Swift `sort` | Merge-based (TimSort-like) since Swift 5 | Yes in practice | O(n) |
| JavaScript (V8, ES2019+) | TimSort | Yes (required by the spec since ES2019) | O(n) |

> **Note:** Dart's documentation explicitly says `List.sort` is not guaranteed to be stable, and it really isn't: sorting 100 records with many equal keys reordered ties in a test. Use `mergeSort` from `package:collection`, or add an explicit tie-breaker.

---

## 6. Step-by-Step Execution

Merge-sort eight PayFlow transactions by amount. The letter is the transaction ID; the input is in date order (A is oldest):

```
₹500 A · ₹200 B · ₹500 C · ₹100 D · ₹200 E · ₹300 F · ₹100 G · ₹400 H
```

**Step 1: Split.** Halve repeatedly until every piece has one item: `[500A] [200B] [500C] [100D] [200E] [300F] [100G] [400H]`. A one-item list is already sorted. Comparisons: **0**.

**Step 2: Merge pairs.**
* `[500A]` + `[200B]` → `200B 500A` (1 comparison)
* `[500C]` + `[100D]` → `100D 500C` (1)
* `[200E]` + `[300F]` → `200E 300F` (1)
* `[100G]` + `[400H]` → `100G 400H` (1)

Comparisons so far: **4**.

**Step 3: Merge into fours.**
* `200B 500A` + `100D 500C` → `100D 200B 500A 500C` (3 comparisons). When `500A` meets `500C`, it's a tie, and the merge takes from the **left**, so A stays before C.
* `200E 300F` + `100G 400H` → `100G 200E 300F 400H` (3).

Comparisons so far: **10**.

**Step 4: Final merge.** `100D 200B 500A 500C` + `100G 200E 300F 400H`:

| Compare | Take | Output so far |
| ------- | ---- | ------------- |
| 100D vs 100G | tie → left: 100D | 100D |
| 200B vs 100G | 100G | 100D 100G |
| 200B vs 200E | tie → left: 200B | … 200B |
| 500A vs 200E | 200E | … 200E |
| 500A vs 300F | 300F | … 300F |
| 500A vs 400H | 400H | … 400H |
| right is empty | append 500A 500C | … 500A 500C |

6 comparisons. Total: **16 comparisons**.

**Result:** `100D 100G 200B 200E 300F 400H 500A 500C`. Every group of equal amounts (D, G), (B, E), (A, C) is still in date order, because each merge took from the left on ties. That's stability in action.

For comparison, insertion sort on this input would make 20 comparisons, and the theoretical minimum for 8 items in the worst case is 16 (⌈log₂ 8!⌉ = ⌈15.3⌉). For tiny inputs the algorithms are close; the gap opens as n grows.

---

## 7. Time Complexity

| Algorithm | Best | Average | Worst | Why |
| --------- | ---: | ------: | ----: | --- |
| Insertion sort | O(n) | O(n²) | O(n²) | Each item may shift past all earlier items; none shift if already sorted |
| Selection / bubble sort | O(n²) / O(n) | O(n²) | O(n²) | Pairwise passes over the data |
| Merge sort | O(n log n) | O(n log n) | O(n log n) | log₂ n levels × O(n) merging per level |
| Quicksort | O(n log n) | O(n log n) | O(n²) | Depth is log n with good pivots, n with bad ones |
| Heap sort | O(n log n) | O(n log n) | O(n log n) | n removals from a heap, each O(log n) |
| TimSort | O(n) | O(n log n) | O(n log n) | Detects existing runs; merges like merge sort |
| Counting sort | O(n + k) | O(n + k) | O(n + k) | One pass to count, one to place; k = key range |

### Why the Gap Matters

| n | Insertion sort ≈ n²/4 comparisons | Merge sort ≈ n log₂ n |
| ----------: | --------------: | ------------: |
| 100 | ~2,500 | ~660 |
| 2,000 | ~1,000,000 (measured ~987,000) | ~22,000 (measured ~19,400) |
| 100,000 | ~2.5 billion | ~1.7 million |

### Measured

The same random arrays of integers were sorted by a hand-written insertion sort, a hand-written merge sort and the built-in `Array.prototype.sort` with a numeric comparator, in Node 24 on a laptop (best of several runs):

| n | Insertion sort | Merge sort | Built-in sort |
| ------: | ------: | ------: | ------: |
| 16 | ~95 ns | ~360 ns | ~450 ns |
| 64 | ~0.9 µs | ~1.9 µs | ~2.7 µs |
| 256 | ~12 µs | ~10 µs | ~17 µs |
| 1,000 | ~187 µs | ~59 µs | ~99 µs |
| 10,000 | ~18.5 ms | ~0.97 ms | ~1.4 ms |
| 100,000 | (too slow) | ~12 ms | ~17 ms |
| 10,000, nearly sorted | ~17 µs | ~530 µs | ~100 µs |

What this shows, honestly:

* **Insertion sort wins for small arrays**: here the crossover was somewhere between 64 and 256 items. That's why real sorts use it for small pieces.
* By 10,000 items, insertion sort is about 19× slower than merge sort, and the gap keeps growing quadratically.
* The **built-in sort was a little slower** than the hand-written merge sort here. Both are O(n log n); the built-in pays for calling a JavaScript comparator from the engine's sort code on every comparison. Use it anyway: it's stable, tested, and handles any data.
* On **nearly sorted** data, insertion sort and TimSort shine, and plain merge sort doesn't benefit at all.

> **Note:** These are approximate single-machine figures. The pattern, not the exact numbers, is the lesson.

---

## 8. Space Complexity

| Algorithm | Extra space | Why |
| --------- | ----------: | --- |
| Insertion sort | O(1) | Shifts within the array |
| Merge sort | O(n) | Temporary buffer for merging |
| Quicksort | O(log n) average, O(n) worst | Recursion stack (recursing into the smaller side first bounds it to O(log n)) |
| Heap sort | O(1) | Heap built inside the array |
| TimSort | O(n) worst case | Merge buffer up to n/2 |
| Counting sort | O(n + k) | Count array plus output |

`sorted()` / `sortedWith()` in Kotlin and `sorted()` in Swift return a **new** list, so they also allocate O(n) for the result. `sort()` / `sortWith()` sort in place. For a very large list, sorting in place avoids holding two full copies at once ([Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md)).

---

## 9. Advantages and Risks

**Advantages:**

* Sorted data enables binary search, linear-time merging and deduplication, and range queries.
* O(n log n) sorts handle millions of items in milliseconds to seconds.
* Platform sorts are heavily tested, adaptive (TimSort) and usually stable.
* A predictable order is a better user experience: lists don't jump around.

**Risks:**

* **Instability surprises:** Dart's `List.sort` and quicksort-based sorts can reorder ties.
* **Broken comparators:** subtraction overflow, never returning 0, or inconsistent rules: wrong order, or intermittent crashes on the JVM.
* **Wrong order for humans:** default string sorts compare character codes, so "Item 10" sorts before "Item 2", lowercase after uppercase, and Indian-language names in code-point order.
* **JavaScript's default sort compares strings:** `[10, 9, 1, 100].sort()` gives `[1, 10, 100, 9]`.
* **Blocking the UI:** sorting tens of thousands of items with an expensive comparator on the main thread drops frames.
* **Sorting too much:** a full O(n log n) sort when you only need the top 10, or re-sorting a whole list to add one item.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
data class Txn(val id: String, val amountPaise: Long, val createdAt: Long, val merchant: String)

/** Highest amount first; equal amounts newest first; then by ID so the order is total. */
val byAmountDesc: Comparator<Txn> =
    compareByDescending<Txn> { it.amountPaise }
        .thenByDescending { it.createdAt }
        .thenBy { it.id }

/**
 * Returns a new list sorted by [comparator] using a stable merge sort.
 * Equal elements keep their input order. O(n log n) time, O(n) extra space.
 */
fun <T> List<T>.mergeSorted(comparator: Comparator<in T>): List<T> {
    val a = ArrayList(this)
    if (a.size < 2) return a
    val tmp = ArrayList(this)
    mergeSortRange(a, tmp, 0, a.size, comparator)
    return a
}

private fun <T> mergeSortRange(
    a: MutableList<T>, tmp: MutableList<T>, lo: Int, hi: Int, c: Comparator<in T>,
) {
    if (hi - lo < 2) return
    val mid = (lo + hi) ushr 1
    mergeSortRange(a, tmp, lo, mid, c)
    mergeSortRange(a, tmp, mid, hi, c)
    var i = lo
    var j = mid
    var k = lo
    while (i < mid && j < hi) {
        // Take from the right only if strictly smaller: ties come from the left (stable).
        tmp[k++] = if (c.compare(a[j], a[i]) < 0) a[j++] else a[i++]
    }
    while (i < mid) tmp[k++] = a[i++]
    while (j < hi) tmp[k++] = a[j++]
    for (x in lo until hi) a[x] = tmp[x]
}

fun main() {
    val txns = listOf(
        Txn("A", 500_00, 1, "Cafe"), Txn("B", 200_00, 2, "Books"),
        Txn("C", 500_00, 3, "Cafe"), Txn("D", 100_00, 4, "Metro"),
    )
    println(txns.sortedWith(byAmountDesc).map { it.id })   // [C, A, B, D]
    println(txns.mergeSorted(compareBy { it.amountPaise }).map { it.id })   // [D, B, A, C]
}
```

What happens internally:

* `compareByDescending { … }.thenByDescending { … }.thenBy { … }` builds a comparator chain. Each comparison checks the first key and falls through to the next only on a tie. `compareBy` uses `compareValues`, so there's no subtraction and no overflow.
* The final `thenBy { it.id }` makes the order **total**: no two different transactions compare as equal, so the result doesn't depend on stability or on the input order.
* `sortedWith` copies the list and sorts the copy with the JVM's TimSort, which the Kotlin documentation guarantees is stable.
* `mergeSorted` is the algorithm from [Section 4](#4-internal-working). Taking from the right only when it's **strictly** smaller is the single line that makes it stable.

---

## 11. Dart Example

```dart
/// Returns a stably sorted copy of [items], even though List.sort is not stable.
List<T> stableSorted<T>(List<T> items, int Function(T a, T b) compare) {
  final indexed = [for (var i = 0; i < items.length; i++) (i, items[i])];
  indexed.sort((x, y) {
    final c = compare(x.$2, y.$2);
    return c != 0 ? c : x.$1.compareTo(y.$1); // tie → original position decides
  });
  return [for (final e in indexed) e.$2];
}

class Student {
  const Student(this.name, this.score);
  final String name;
  final int score;
  @override
  String toString() => '$name:$score';
}

void main() {
  final roster = [
    for (var i = 0; i < 100; i++) Student('S${i.toString().padLeft(3, '0')}', i % 3),
  ];

  final unstable = List.of(roster)..sort((a, b) => b.score.compareTo(a.score));
  final stable = stableSorted(roster, (a, b) => b.score.compareTo(a.score));

  print(unstable.take(4)); // ties may appear in any order
  print(stable.take(4));   // (S002:2, S005:2, S008:2, S011:2)
}
```

* Dart's `List.sort` uses insertion sort for short lists (up to about 32 elements) and dual-pivot quicksort above that. Its documentation says it isn't guaranteed to be stable, and with 100 students it did reorder ties in testing.
* `stableSorted` attaches each item's original index using a Dart 3 **record** `(i, item)` and uses it as the final tie-breaker. The comparison is now total, so any sort algorithm gives the stable result. The cost is one extra record per item.
* `package:collection` provides `mergeSort(list, compare: …)`, a stable in-place merge sort, if you'd rather not decorate.

---

## 12. Android Example

### Let the Database Sort

If the transactions are in Room, ask SQLite for them in order rather than loading and sorting:

```kotlin
@Dao
interface TxnDao {
    @Query("SELECT * FROM txn ORDER BY createdAt DESC, id DESC LIMIT :limit OFFSET :offset")
    fun page(limit: Int, offset: Int): List<TxnEntity>
}
```

* With an index on `createdAt`, SQLite reads rows already in order from the index's B-tree, with no sort step at all. Without one, it sorts the matching rows each time.
* The `id` tie-breaker makes paging deterministic: rows with the same timestamp can't swap between pages.

### Keep a List Sorted: `SortedList`

For a `RecyclerView` that receives items one at a time (live payments, chat messages), AndroidX provides `SortedList`. It keeps items in order using your comparator, finds each insert position by **binary search**, and reports exactly which positions changed, so the adapter animates one row instead of re-binding everything.

<!-- diagram: diagrams/12-sortedlist.mmd -->
```mermaid
flowchart TB
    N["New transaction arrives"] --> S["SortedList.add(item)"]
    S --> B["Binary search for its position"]
    B --> I["Insert, shift later items"]
    I --> CB["Callback: onInserted(position, 1)"]
    CB --> A["Adapter animates one row<br/>no full re-sort, no full diff"]
```

```kotlin
class TxnAdapter : RecyclerView.Adapter<TxnViewHolder>() {
    val items = SortedList(Txn::class.java, object : SortedListAdapterCallback<Txn>(this) {
        override fun compare(a: Txn, b: Txn) = byAmountDesc.compare(a, b)
        override fun areContentsTheSame(old: Txn, new: Txn) = old == new
        override fun areItemsTheSame(a: Txn, b: Txn) = a.id == b.id
    })

    override fun getItemCount() = items.size()
    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int) = TxnViewHolder.create(parent)
    override fun onBindViewHolder(holder: TxnViewHolder, position: Int) = holder.bind(items[position])
}

// A live payment arrives:
adapter.items.add(newTxn)    // O(log n) search + O(n) shift, one onInserted() callback
```

* `SortedListAdapterCallback` forwards `onInserted`, `onRemoved` and `onMoved` to the adapter.
* The comparator must be **consistent**: if two items compare equal while `areItemsTheSame` says they're different, `SortedList` can't place them reliably. A total order with an ID tie-breaker avoids that.
* For whole-list updates (changing the sort key), `ListAdapter` with `DiffUtil` is the more common choice ([Big O](../../01-computer-science-foundations/04-big-o/README.md#12-android-example)).

---

## 13. Flutter Example

Sorting 5,000 items is fast. Sorting 200,000 rows with a locale-aware comparator may not be, and on Flutter's UI isolate that shows up as dropped frames. `Isolate.run` moves the work to a background isolate:

<!-- diagram: diagrams/13-isolate-sort.mmd -->
```mermaid
flowchart TB
    UI["UI isolate<br/>user taps Sort by amount"] --> R["Isolate.run(sort)"]
    R --> W["Worker isolate<br/>copies list in · sorts"]
    W --> B["Result copied back"]
    B --> UI2["UI isolate<br/>notifyListeners · rebuild"]
```

```dart
import 'dart:isolate';
import 'package:flutter/foundation.dart';

enum SortKey { newest, amount }

class Txn {
  const Txn(this.id, this.amountPaise, this.createdAt);
  final String id;
  final int amountPaise;
  final int createdAt;
}

int _compare(SortKey key, Txn a, Txn b) {
  final c = switch (key) {
    SortKey.newest => b.createdAt.compareTo(a.createdAt),
    SortKey.amount => b.amountPaise.compareTo(a.amountPaise),
  };
  return c != 0 ? c : a.id.compareTo(b.id); // total order: stability no longer matters
}

class TxnListModel extends ChangeNotifier {
  List<Txn> _items = const [];
  int _generation = 0;

  List<Txn> get items => _items;

  void setItems(List<Txn> items) {
    _items = List.unmodifiable(items);
    _generation++;
    notifyListeners();
  }

  Future<void> sortBy(SortKey key) async {
    final generation = ++_generation;
    final snapshot = _items;
    final sorted = await Isolate.run(
      () => List.of(snapshot)..sort((a, b) => _compare(key, a, b)),
    );
    if (generation != _generation) return; // newer data or a newer sort won
    _items = List.unmodifiable(sorted);
    notifyListeners();
  }
}
```

* `Isolate.run` copies `snapshot` into a new isolate, sorts it there, and copies the result back. That copying is O(n), so for a few thousand items it's slower than sorting in place. Use it only when profiling in Flutter DevTools shows the sort costing frames.
* The **generation counter** prevents a race: if new data arrives or the user picks another sort while the isolate is working, the stale result is dropped instead of overwriting newer state.
* Because `_compare` ends with an ID tie-breaker, the order is total, so the unstable `List.sort` gives a deterministic result.

---

## 14. iOS Example

```swift
import Foundation

struct Student {
    let name: String
    let score: Int
}

/// Highest score first; ties by name, using Finder-style ordering ("Item 2" before "Item 10").
func ranked(_ students: [Student]) -> [Student] {
    students.sorted { a, b in
        if a.score != b.score { return a.score > b.score }
        return a.name.localizedStandardCompare(b.name) == .orderedAscending
    }
}

let students = [
    Student(name: "Item 10", score: 90),
    Student(name: "Item 2", score: 90),
    Student(name: "asha", score: 95),
]
print(ranked(students).map(\.name))              // ["asha", "Item 2", "Item 10"]
print(["Item 10", "Item 2"].sorted())            // ["Item 10", "Item 2"]: code-point order

// Foundation's comparator API, available from iOS 15 / macOS 12:
let byScore = students.sorted(using: [
    KeyPathComparator(\Student.score, order: .reverse),
    KeyPathComparator(\Student.name),
])
print(byScore.map(\.name))
```

* `sorted(by:)` takes an `areInIncreasingOrder` predicate, which must be a **strict weak ordering**: use `<` or `>`, never `<=` or `>=`. A predicate that returns `true` for equal items breaks the sort's assumptions, and the result is unspecified.
* `localizedStandardCompare` sorts the way Finder does: case-insensitive, locale-aware, with numbers compared by value. Plain `<` on `String` compares Unicode scalars, which is right for IDs and wrong for names shown to people.
* `Student` is a struct, so the sort moves the values themselves within the array's buffer. There's no ARC traffic for the `Int`, but each `String` holds a reference to its storage, which is retained and released as values move.
* Swift's `sort` has used a stable, merge-based algorithm since Swift 5. If your code relies on tie order, add an explicit tie-breaker anyway, so the intent survives refactoring.

---

## 15. React Native Example

```ts
import { useMemo } from 'react';

export type Student = { id: string; name: string; score: number };
export type SortKey = 'score' | 'name';

// Create once and reuse: constructing collation rules is expensive.
const collator = new Intl.Collator('en-IN', { numeric: true, sensitivity: 'base' });

function compareFor(key: SortKey): (a: Student, b: Student) => number {
  if (key === 'name') {
    return (a, b) => collator.compare(a.name, b.name) || a.id.localeCompare(b.id);
  }
  return (a, b) => b.score - a.score || collator.compare(a.name, b.name);
}

export function useSortedStudents(students: readonly Student[], key: SortKey): Student[] {
  // Copy before sorting: Array.prototype.sort mutates, and props/state must not be mutated.
  return useMemo(() => [...students].sort(compareFor(key)), [students, key]);
}
```

* `Array.prototype.sort` **mutates** the array in place. Sorting a prop or state array directly breaks React's change detection; copying first with `[...students]` keeps it pure. (ES2023's `toSorted()` does the same, if your engine supports it.)
* With no comparator, `sort()` converts items to strings: `[10, 9, 1, 100].sort()` returns `[1, 10, 100, 9]`. Always pass a comparator for numbers.
* **Reuse an `Intl.Collator`.** Sorting 20,000 names in Node took about 45 ms with one shared collator and about 1.4 seconds with `localeCompare(…, options)` per comparison, which builds collation state over and over. Modern React Native versions ship `Intl.Collator` in Hermes.
* `useMemo` recomputes only when `students` or `key` changes, so re-renders for other reasons don't re-sort. The sorted copy lives in the JS heap; the native `FlatList` cells only receive the items they render.
* `b.score - a.score` is safe here: JavaScript numbers don't overflow at these sizes, unlike a 32-bit `Int` subtraction on the JVM.

---

## 16. FinTech Example

### Sort-Merge Reconciliation

Every night PayFlow compares its ledger with the bank's settlement file. A nested loop that searches the bank file for every ledger row is O(n²): for 100,000 rows each, that's up to 10 billion comparisons. Sorting both by transaction ID and walking them together takes O(n log n):

<!-- diagram: diagrams/14-reconciliation.mmd -->
```mermaid
flowchart TB
    P["PayFlow ledger · n rows"] --> S1["Sort by txn ID"]
    B["Bank file · n rows"] --> S2["Sort by txn ID"]
    S1 --> M["Walk both lists together<br/>matched · missing · extra"]
    S2 --> M
    M --> C["O(n log n) instead of<br/>O(n²) nested loops"]
```

```kotlin
data class LedgerRow(val txnId: String, val amountPaise: Long)
data class BankRow(val txnId: String, val amountPaise: Long)

data class Recon(
    val matched: Int,
    val amountMismatch: List<String>,
    val missingAtBank: List<String>,
    val unknownAtBank: List<String>,
)

fun reconcile(ledger: List<LedgerRow>, bank: List<BankRow>): Recon {
    val l = ledger.sortedBy { it.txnId }
    val b = bank.sortedBy { it.txnId }
    var i = 0
    var j = 0
    var matched = 0
    val mismatch = mutableListOf<String>()
    val missing = mutableListOf<String>()
    val unknown = mutableListOf<String>()
    while (i < l.size && j < b.size) {
        val c = l[i].txnId.compareTo(b[j].txnId)
        when {
            c == 0 -> {
                if (l[i].amountPaise == b[j].amountPaise) matched++ else mismatch += l[i].txnId
                i++; j++
            }
            c < 0 -> missing += l[i++].txnId      // in our ledger, not at the bank
            else -> unknown += b[j++].txnId       // at the bank, not in our ledger
        }
    }
    while (i < l.size) missing += l[i++].txnId
    while (j < b.size) unknown += b[j++].txnId
    return Recon(matched, mismatch, missing, unknown)
}
```

* Sorting costs about 2 × n log₂ n ≈ 3.3 million comparisons for 100,000 rows each, and the walk is at most 200,000 steps. The walk is the **two pointers** pattern ([Chapter 28](../04-two-pointers/README.md)).
* A `HashMap` keyed by ID would also make this O(n). Sort-merge wins when files are too big for memory (an **external merge sort** sorts chunks on disk, then merges them) and when the output report should be in ID order anyway.
* IDs are compared with `String.compareTo`, a plain code-unit comparison. Both sides must use exactly the same ordering, or the walk will report false mismatches. Never use a locale-aware comparison for machine identifiers.

### Canonical Ordering for Signatures

Many API signing schemes require the request's parameters to be **sorted by key** before computing an HMAC, so the client and server produce byte-identical strings:

```kotlin
fun canonicalQuery(params: Map<String, String>): String =
    params.entries
        .sortedBy { it.key }                     // code-unit order, never locale order
        .joinToString("&") { "${encode(it.key)}=${encode(it.value)}" }
```

A locale-aware sort here could order keys differently on a phone set to another language, and every signature would fail.

---

## 17. EdTech Example

| EduVerse situation | Sorting decision |
| ------------------ | ---------------- |
| Leaderboard of a 40-student class | In-memory sort by score descending, then name; any algorithm is instant |
| "Top 10 in the district" from 200,000 scores | Don't sort everything: a heap of size 10 ([Heap](../../02-data-structures/13-heap/README.md)) |
| District score summary, scores 0–100 | Counting sort or a histogram: O(n + 101) |
| Student names in Hindi, Tamil, English | Locale-aware collation (`Intl.Collator`, `localizedStandardCompare`), not code points |
| Offline download queue by priority, then lesson order | Comparator chain with a lesson-number tie-breaker |
| Ties on the leaderboard | Decide the rule: "1, 2, 2, 4" (competition ranking) or "1, 2, 2, 3" (dense ranking) |

Ranking ties is a product decision, not an algorithm detail. After sorting by score, assign ranks in one pass:

```kotlin
/** Competition ranking: equal scores share a rank, and the next rank skips ("1, 2, 2, 4"). */
fun competitionRanks(sortedScoresDesc: List<Int>): List<Int> =
    sortedScoresDesc.mapIndexed { i, s ->
        if (i > 0 && s == sortedScoresDesc[i - 1]) -1 else i + 1
    }.let { raw ->
        val out = raw.toMutableList()
        for (i in out.indices) if (out[i] == -1) out[i] = out[i - 1]
        out
    }
```

For scores `[98, 95, 95, 90]`, this returns `[1, 2, 2, 4]`.

---

## 18. AI Example

### Top-k and Top-p Sampling

At each generation step, a language model scores every token in its vocabulary. **Top-k sampling** keeps only the k highest-scoring tokens; **top-p (nucleus) sampling** keeps the smallest set of top tokens whose probabilities add up to p. Both need the best tokens in order, but neither needs the whole vocabulary sorted.

<!-- diagram: diagrams/15-top-k.mmd -->
```mermaid
flowchart TB
    V["Scores for 32,000 tokens"] --> F["Full sort<br/>O(V log V)"]
    V --> H["Heap of size k<br/>O(V log k)"]
    F --> T["Take the first k"]
    H --> T2["Sort only the k winners"]
```

In a Node test with 32,000 random scores, sorting all token indexes took about **9 ms**, while keeping a min-heap of the best 40 and sorting just those took about **0.12 ms**, with identical results. At one token per step, that difference is paid on every token generated.

* Full sort: O(V log V) for a vocabulary of V tokens.
* Heap selection: O(V log k), and k is small (40), so it's close to a single O(V) pass.

### Re-ranking Retrieved Documents

An AI tutor that answers from course notes (**retrieval-augmented generation**) first retrieves, say, 50 candidate passages by vector similarity, then re-ranks them with a more expensive scorer and keeps the top 5. Sorting 50 items is trivial; the design point is to sort a **small candidate set** with the expensive comparator, never the whole corpus.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a contacts app that sorts names in many languages, you would use locale-aware collation and cache collation keys, because comparing raw code points misorders most scripts. |
| **Stripe** | If designing request signing for an SDK, you would sort parameters by a byte-wise rule both sides share, so signatures never depend on the device's locale. |
| **Adyen** | If designing end-of-day reconciliation for terminals, you would sort both the terminal log and the acquirer report by transaction ID and merge them in one pass. |
| **Razorpay** | If designing a transaction history screen, you would sort in the database with an indexed `ORDER BY` and an ID tie-breaker so pages never overlap or skip rows. |
| **Cashfree** | If designing a payouts dashboard that receives live updates, you would insert each new payout at its binary-searched position instead of re-sorting the list. |
| **Physics Wallah** | If designing a live-class leaderboard for thousands of students, you would maintain only the top-N with a heap and compute a student's own rank separately. |
| **Teachmint** | If designing district analytics on 0–100 marks, you would build a histogram (a counting sort) instead of sorting a million scores. |

---

## 20. Architecture Insight

Sorting decisions are rarely "which algorithm?". They're "**where**, **how much** and **in what order exactly**?".

<!-- diagram: diagrams/16-sort-where-data-lives.mmd -->
```mermaid
flowchart TB
    Q["Need a sorted list"] --> D{"Where is the data?"}
    D -->|"Server, paged"| S["Server sorts<br/>client never sees all rows"]
    D -->|"Local database"| DB["ORDER BY on an indexed column"]
    D -->|"Already in memory"| M["Sort in memory<br/>off the main thread if large"]
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Where to sort | Server or database: less data moved, consistent order | Client: instant re-sorts without a network round trip |
| Full vs partial | Full sort: simple, any order available | Top-k or incremental insert: much less work |
| Stability vs total order | Rely on a stable sort | Add a unique tie-breaker so any sort is deterministic |
| Human vs machine order | Locale collation for display | Byte or code-unit order for IDs, signatures and merges |

How experienced teams apply this:

* **Make every order total.** End comparator chains with a unique ID. Pages, diffs, tests and snapshots become deterministic, and stability stops being a hidden dependency.
* **Separate display order from machine order.** Names shown to people use collation; anything compared across systems uses a byte-wise rule.
* **Sort once, then maintain.** For live data, insert at a binary-searched position (`SortedList`) rather than re-sorting.
* **Use library comparators** (`compareBy`, `KeyPathComparator`) instead of hand-written subtraction.
* **Profile large sorts** with Android Studio Profiler, Instruments or Flutter DevTools, and move them off the main thread only when they show up.

Experienced engineers ask:

> "If two items compare equal, which one should come first — and does every system agree?"

---

## 21. Design Decision Lab

**Scenario:** A PayFlow merchant's live dashboard shows 5,000 of today's transactions sorted by amount. New payments arrive over a WebSocket, sometimes several per second during a sale. Each must appear in the right position immediately.

**Should the team:**

* **Option A** — Append each new payment to the list and re-sort the whole list?
* **Option B** — Binary-search the new payment's position and insert it there?

<!-- diagram: diagrams/17-live-insert-decision.mmd -->
```mermaid
flowchart TB
    S["5,000 sorted transactions<br/>new ones arrive live"] --> D{"How to keep order?"}
    D -->|"Option A"| A["Append, then sort the list"]
    D -->|"Option B"| B["Binary search the position<br/>insert there"]
    A --> AR["~60 µs per arrival measured<br/>re-sort also reorders the adapter"]
    B --> BR["~1 µs per arrival measured<br/>one precise insert event"]
```

**Discussion:** Option A is simple and, thanks to TimSort, cheaper than it looks: the list is already sorted except for one item at the end, so the sort finds one long run and merges in the newcomer. In a Node test with 5,000 objects, append-then-sort cost about **60 µs** per arrival. Making a fresh copy before each sort (as immutable state updates often do) cost about 65–75 µs.

Option B finds the position in about 13 comparisons and inserts with one array shift. The same test measured about **1 µs** per arrival, around 60× faster, with identical results. At 50,000 items the gap was about 600 µs versus 4 µs.

Both fit easily in a 16 ms frame at 5,000 items, so raw speed isn't the deciding factor. What decides it is everything around the sort. Option B produces a single, precise "inserted at position p" event, which `SortedList` or a list diff can animate as one row sliding in. Option A rebuilds the order wholesale, so the UI must diff the entire list to discover what changed, and bursts of arrivals multiply that cost.

Production teams choose **Option B**, with a comparator that ends in the transaction ID so every arrival has exactly one correct position. Option A remains a fine fallback for occasional bulk refreshes, such as reloading the day's data after reconnecting.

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

* Sorting arranges items by a key and a comparison rule; sorted data enables binary search, linear merges and deduplication.
* Insertion sort is O(n²) but fastest for small or nearly sorted arrays; merge sort is O(n log n) always, stable, with O(n) extra space; quicksort is O(n log n) on average, in place, unstable, and O(n²) with bad pivots.
* Comparison sorts can't beat about log₂(n!) ≈ n log₂ n comparisons; counting and radix sort avoid comparisons for small integer keys.
* Platforms use hybrids: TimSort on the JVM and in V8 (stable, n − 1 comparisons on sorted input), dual-pivot quicksort for JVM primitives and for Dart's `List.sort`, which is **not** stable.
* Comparators must be consistent; subtraction overflow and never returning 0 cause wrong orders or intermittent JVM crashes.
* End comparator chains with a unique tie-breaker, use locale collation for names and byte order for IDs and signatures.
* Sort where the data lives, select the top k instead of sorting everything, and insert into sorted lists rather than re-sorting.

**Next chapters:** [Sliding Window](../03-sliding-window/README.md) · [Two Pointers](../04-two-pointers/README.md) · [Binary Search](../01-binary-search/README.md) · [Heap](../../02-data-structures/13-heap/README.md)

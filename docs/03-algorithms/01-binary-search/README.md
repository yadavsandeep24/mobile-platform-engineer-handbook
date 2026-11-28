# Chapter 25 – Binary Search

> **Volume 3 – Algorithms**
>
> *"If the data is sorted, every question you ask should throw away half the answers."*

---

## 1. Introduction

EduVerse plays an hour-long recorded lecture with subtitles. The subtitle file holds **3,600 cues**, each with a start time, an end time and a line of text, sorted by start time.

The player ticks several times a second, and on every tick it must answer one question:

> Which cue is on screen at 41:07?

The obvious answer is to walk the list from the start until you find a cue that covers 41:07. That's a **linear scan**, and near the end of the lecture it checks thousands of cues on every tick.

But the cues are **sorted**. So the player can look at the cue in the *middle* of the list. If that cue starts after 41:07, the answer must be in the first half, and the whole second half can be ignored. One comparison throws away 1,800 cues. Repeat on the half that's left, and after **at most 12 checks** only one candidate remains.

That technique is **binary search**: find something in sorted data by repeatedly checking the middle and keeping only the half that can still contain the answer.

<!-- diagram: diagrams/01-linear-vs-binary.mmd -->
```mermaid
flowchart TB
    Q["Find the subtitle cue at 41:07<br/>3,600 cues sorted by start time"]
    Q --> L["Linear scan<br/>check cue 1, 2, 3 …"]
    Q --> B["Binary search<br/>check the middle, keep one half"]
    L --> LR["Up to 3,600 checks"]
    B --> BR["At most 12 checks"]
```

Binary search is the first algorithm in this volume because it shows the main idea behind most fast algorithms: use what you know about the data (here, that it's sorted) to avoid looking at most of it.

It appears far beyond "find a number in an array": in database indexes, in Android's `SparseArray`, in video seeking, in fee tables, in sampling tokens from a language model, and in `git bisect`, which finds the commit that broke a build.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain why sorted data allows each comparison to discard half of the candidates.
* Write binary search correctly using a **loop invariant**, without off-by-one errors.
* Use the four common forms: exact match, lower bound, upper bound and predicate search.
* Explain why it takes O(log n) time, and when a linear scan is actually faster.
* Avoid the classic bugs: integer overflow in `mid`, infinite loops, and searching data sorted by a different key.
* Apply "binary search on the answer" to problems that don't look like searching at all.
* Use the binary search APIs on the JVM, Dart, Swift and JavaScript, and know their return conventions.

---

## 2. Why Was Binary Search Invented?

### The Problem: Finding Things in Large Ordered Tables

Long before computers, people searched ordered lists: dictionaries, phone books, tables of logarithms. Nobody reads a phone book from page one. You open it near the middle, see whether the name you want comes before or after, and repeat on the correct half.

Early computers stored data on punched cards and magnetic tape, where reading the next record was cheap but jumping around was slow, so a linear scan was often the natural choice. Once data lived in **random-access memory**, where reading any position costs about the same ([Chapter 1](../../01-computer-science-foundations/01-memory-fundamentals/README.md)), jumping straight to the middle became cheap, and the phone-book method could be written as a program.

### Why Linear Search Wasn't Enough

A linear scan checks items one by one. On average it looks at half the list, and when the item is missing it looks at all of it. Doubling the data doubles the work.

Binary search uses the ordering. Each comparison doesn't just answer "is this the one?" but also "is the answer to the left or to the right?", and that second answer rules out half of what's left. Doubling the data adds **one** extra comparison.

### Simple to State, Hard to Get Right

Binary search is famous for being easy to describe and easy to get wrong:

* In *The Art of Computer Programming*, Donald Knuth traces the first published description to John Mauchly in 1946, and notes that a version working correctly for every list length took until about 1960 to appear.
* In *Programming Pearls*, Jon Bentley reports that when he asked professional programmers to write binary search, only about 10% produced a correct version.
* In 2006, Joshua Bloch wrote that the binary search in Java's standard library had computed the midpoint as `(low + high) / 2`, which overflows for very large arrays. The bug had shipped in the JDK for years before it was fixed.

These stories are why this chapter teaches binary search through an **invariant** (a fact that stays true on every loop iteration) rather than as a recipe to memorize.

> **Clarification:** "Binary" here means "two-way": each step splits the remaining range in two. It has nothing to do with binary numbers.

---

## 3. Problem Statement

> **Given sorted data, how do we find an element, or the position where it would go, without looking at most of the data?**

### EduVerse

* Find the subtitle cue active at the current playback position.
* Convert a quiz score into a grade using sorted grade cut-offs.
* Find which section header to pin while the student scrolls a long lesson.
* Work out how many lessons fit in the free storage before an offline download.

### PayFlow

* Find the fee slab for a payment amount in a tiered pricing table.
* Jump to the first transaction on a given date in a long, time-ordered history.
* Find the first day a merchant's ledger stopped matching the bank's settlement file.
* Find the build that introduced a crash in the checkout flow.

### Engineering Challenge

| Application     | Sorted data | Question |
| --------------- | ----------- | -------- |
| Messaging App   | Messages by timestamp | Where does "jump to 3 March" land? |
| Video Streaming | Keyframe and cue timestamps | Which frame or subtitle is at the seek position? |
| FinTech App     | Fee slab boundaries | Which slab does ₹2,000 fall in? |
| EdTech App      | Grade cut-offs | Which grade is 72 marks? |
| AI Assistant    | Cumulative token probabilities | Which token does this random draw select? |

Engineers must decide:

* Is the data **already sorted**, and by the key we're searching on?
* Do we want an exact match, or the position where the value would go?
* With duplicates, do we need the first match, the last match, or any match?
* Is the data big enough for binary search to beat a simple scan?
* Will it be searched many times (worth sorting or indexing once) or only once?

---

## 4. Internal Working

### The Core Idea

Binary search keeps a **window** of positions where the answer could still be. Each step looks at the middle of the window and shrinks the window to one half.

| Component | Role |
| --------- | ---- |
| Sorted array `a` | The data, ordered by the key being searched |
| `lo` | Lowest index still in the window |
| `hi` | End of the window (exclusive or inclusive, depending on the template) |
| `mid` | The probe position, roughly halfway between `lo` and `hi` |
| Comparison | Decides which half to keep |
| Invariant | The fact that stays true every iteration, which guarantees correctness |

### Version 1: Exact Match (Closed Window)

The classic textbook version searches the **closed** window `lo..hi`, where both ends are candidates:

```
search(a, target):
    lo = 0
    hi = a.size - 1
    while lo <= hi:
        mid = lo + (hi - lo) / 2
        if a[mid] == target: return mid
        if a[mid] <  target: lo = mid + 1     // answer is right of mid
        else:                hi = mid - 1     // answer is left of mid
    return NOT_FOUND
```

* The loop runs while the window is non-empty (`lo <= hi`).
* `mid` itself has been checked, so both updates move **past** it (`mid + 1`, `mid - 1`). That guarantees the window shrinks every iteration, so the loop ends.

<!-- diagram: diagrams/02-halving.mmd -->
```mermaid
flowchart TB
    N0["1,000,000 candidates"] --> N1["500,000"]
    N1 --> N2["250,000"]
    N2 --> N3["… halving every probe …"]
    N3 --> N4["2"]
    N4 --> N5["1 · at most 20 probes"]
```

### Version 2: Lower Bound (Half-Open Window)

Many real questions aren't "is it here?" but "**where does it go?**". The **lower bound** of `x` is the first index whose element is `>= x`. If `x` is present, that's its first occurrence; if not, it's where `x` would be inserted to keep the array sorted.

```
lowerBound(a, x):
    lo = 0
    hi = a.size                    // half-open: the window is lo until hi
    while lo < hi:
        mid = lo + (hi - lo) / 2
        if a[mid] < x: lo = mid + 1   // mid is too small: answer is right of it
        else:          hi = mid       // mid might be the answer: keep it
    return lo                       // lo == hi
```

The invariant makes this version easy to trust:

> Every index **before `lo`** holds a value `< x`. Every index **from `hi` onwards** holds a value `>= x`.

* At the start, nothing is before `lo = 0` and nothing is at or after `hi = n`, so the invariant is trivially true.
* If `a[mid] < x`, then everything up to and including `mid` is `< x` (the array is sorted), so `lo = mid + 1` keeps the invariant.
* Otherwise `a[mid] >= x`, so everything from `mid` onwards is `>= x`, and `hi = mid` keeps it.
* The window `lo until hi` shrinks every iteration. When `lo == hi`, the "unknown" region is empty, and `lo` is exactly the first index holding a value `>= x`.

<!-- diagram: diagrams/03-invariant.mmd -->
```mermaid
flowchart TB
    subgraph Arr["sorted array · half-open window lo until hi"]
        direction LR
        A["#lt; target<br/>indexes 0 until lo"] --- W["unknown<br/>lo until hi"] --- C["#gt;= target<br/>hi until n"]
    end
    Arr --> R["Each probe moves lo up or hi down<br/>the window shrinks, the invariant holds"]
    R --> E["lo == hi → answer is lo"]
```

> **Note:** `hi = mid` (not `mid - 1`) is correct here because `mid` might be the answer. It still terminates: with `lo < hi`, `mid` is always strictly less than `hi`, so `hi` decreases.

### The Four Common Forms

| Form | Question | Test that moves `lo` right |
| ---- | -------- | -------------------------- |
| Exact match | Is `x` present? Where? | `a[mid] < x` (then check `a[lo] == x`) |
| Lower bound | First index with `a[i] >= x` | `a[mid] < x` |
| Upper bound | First index with `a[i] > x` | `a[mid] <= x` |
| Predicate search | First index where `test(i)` is true | `!test(mid)` |

Lower bound and upper bound differ only in `<` versus `<=`. With duplicates, the range `lowerBound(x) until upperBound(x)` contains exactly the copies of `x`, so `upperBound(x) − lowerBound(x)` counts them.

<!-- diagram: diagrams/05-variants.mmd -->
```mermaid
flowchart TB
    BS["Binary search"]
    subgraph V["What are you asking?"]
        direction TB
        E["Exact match<br/>is 37 present, and where?"]
        LB["Lower bound<br/>first element #gt;= x"]
        UB["Upper bound<br/>first element #gt; x"]
        P["Predicate<br/>first index where test is true"]
        E ~~~ LB ~~~ UB ~~~ P
    end
    BS --> V
    V --> U["All are predicate search<br/>with a different test"]
```

### The General Pattern: Predicate Search

All four forms are one algorithm. Binary search works whenever there's a **monotonic** test: one that is `false` for a prefix of the positions and `true` for the rest:

```
false false false false true true true
                         ^ first true: binary search finds this
```

"Is `a[i] >= x`?" is monotonic on a sorted array. So is "Does a batch of size `k` fit in memory?", "Is the app crashing at commit `c`?" and "Does a context length of `L` tokens meet the latency budget?". When the positions are candidate *answers* rather than array indexes, this is called **binary search on the answer**, and it's one of the most useful patterns in this volume.

### How a Search Proceeds

<!-- diagram: diagrams/04-probe-sequence.mmd -->
```mermaid
sequenceDiagram
    participant C as Caller
    participant S as Search
    participant A as Sorted array
    C->>S: find 37
    S->>A: read a[7]
    A-->>S: 34 is less
    Note over S: lo = 8
    S->>A: read a[11]
    A-->>S: 52 is greater
    Note over S: hi = 10
    S->>A: read a[9]
    A-->>S: 41 is greater
    Note over S: hi = 8
    S->>A: read a[8]
    A-->>S: 37 matches
    S-->>C: index 8
```

---

## 5. Sorted Data and Index Arithmetic

Binary search has no data structure of its own. It relies on two properties of the data it searches.

### Requirement 1: Sorted by the Search Key

The array must be sorted by **the same key and the same comparison** used in the search. A list of students sorted by name can't be binary-searched by roll number. A list sorted case-insensitively can't be searched with a case-sensitive comparison. Neither mistake throws an error; the search just returns the wrong answer.

| Mistake | Result |
| ------- | ------ |
| Unsorted data | Wrong answer, no error |
| Sorted by a different key | Wrong answer, no error |
| Sorted ascending, searched as descending | Wrong answer, no error |
| Sorted with a different comparator (case, locale) | Wrong answer for some inputs |

### Requirement 2: O(1) Access by Index

Each probe jumps to `a[mid]`. On an array or `ArrayList` that's O(1) ([Chapter 8](../../02-data-structures/01-arrays/README.md#4-internal-working)). On a **linked list** reaching the middle means walking there node by node, which is O(n), so binary search over a linked list is no faster than a linear scan ([Chapter 10](../../02-data-structures/03-linked-list/README.md)).

> **Clarification:** The JVM's `Collections.binarySearch` still works on a `LinkedList`, but it falls back to iterator-based access for large non-random-access lists. It's correct but not O(log n) in time.

### Computing `mid` Without Overflow

The midpoint `(lo + hi) / 2` is mathematically fine but can overflow a fixed-size integer. Array indexes on the JVM are 32-bit `Int`s, whose maximum is 2,147,483,647. If both `lo` and `hi` are above about 1.07 billion, `lo + hi` exceeds that maximum and **wraps around** to a negative number:

<!-- diagram: diagrams/06-mid-overflow.mmd -->
```mermaid
flowchart TB
    In["lo = 1,500,000,000<br/>hi = 2,000,000,000"]
    In --> Bad["(lo + hi) / 2"]
    In --> Good["lo + (hi - lo) / 2"]
    Bad --> BR["lo + hi = 3.5 billion #gt; Int.MAX<br/>wraps to −794,967,296<br/>mid is negative → crash"]
    Good --> GR["hi − lo = 500,000,000<br/>mid = 1,750,000,000 ✓"]
```

Two safe forms:

| Form | Why it's safe |
| ---- | ------------- |
| `lo + (hi - lo) / 2` | `hi - lo` never exceeds the original range |
| `(lo + hi) ushr 1` (Kotlin), `>>> 1` (Java, JS) | Treats the wrapped sum as an unsigned 32-bit value, then halves it |

No phone holds a billion-element array, so for indexes this is mostly theoretical on mobile. It becomes real in **binary search on the answer**, where `lo` and `hi` are values such as amounts in paise or timestamps in milliseconds, which easily exceed a 32-bit range.

### Runtime Caveats

| Runtime | Integer behaviour | What it means for `mid` |
| ------- | ----------------- | ----------------------- |
| JVM / Android (Kotlin) | `Int` is 32-bit and wraps silently on overflow | Use `lo + (hi - lo) / 2`, or `Long` for value ranges |
| Dart VM (native) | `int` is 64-bit | Overflow needs values near 2⁶³; not a practical risk |
| Dart on the web | `int` is a JavaScript number | Exact only up to 2⁵³ |
| Swift | `Int` is 64-bit; overflow **traps** (crashes) instead of wrapping | Not practical for indexes; a trap is loud rather than silent |
| JavaScript / Hermes | Numbers are 64-bit floating point; exact integers up to 2⁵³ | `>>> 1` converts to 32-bit, so it's only correct below 2³²; use `Math.floor((lo + hi) / 2)` for large value ranges |

### Memory Access Pattern

A linear scan reads memory in order, which the CPU cache and prefetcher handle very well ([Chapter 2](../../01-computer-science-foundations/02-cpu-cache/README.md)). Binary search's first probes jump far apart (the middle, then a quarter, then an eighth…), so on a large array most of them read memory that isn't in cache. Its last few probes are close together and share cache lines.

That's why, for **small** arrays, a linear scan is as fast as binary search or faster, even though it does more comparisons (measured in [Section 7](#7-time-complexity)).

> **Real hardware caveat:** Performance-critical libraries sometimes reorder a sorted array into a cache-friendlier layout (for example the "Eytzinger" or breadth-first layout) or search a B-tree instead. On mobile you'll rarely need this; if you do, it's usually because the data belongs in a database index.

---

## 6. Step-by-Step Execution

Search for **37** in these 16 sorted values (think of them as PayFlow transaction amounts, or cue start times in seconds):

| Index | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
| ----- | - | - | - | - | - | - | - | - | - | - | -- | -- | -- | -- | -- | -- |
| Value | 3 | 8 | 12 | 17 | 21 | 25 | 30 | 34 | 37 | 41 | 46 | 52 | 58 | 63 | 70 | 77 |

Using the exact-match version (closed window `lo..hi`):

**Step 1:** `lo = 0`, `hi = 15`. `mid = 0 + (15 − 0) / 2 = 7`. `a[7] = 34`, which is less than 37, so the answer must be right of index 7. Set `lo = 8`. Candidates left: 8.

**Step 2:** `lo = 8`, `hi = 15`. `mid = 8 + 7 / 2 = 11`. `a[11] = 52`, greater than 37. Set `hi = 10`. Candidates left: 3.

**Step 3:** `lo = 8`, `hi = 10`. `mid = 9`. `a[9] = 41`, greater than 37. Set `hi = 8`. Candidates left: 1.

**Step 4:** `lo = 8`, `hi = 8`. `mid = 8`. `a[8] = 37`. Found at **index 8**.

Four probes, against nine for a linear scan.

<!-- diagram: diagrams/07-trace.mmd -->
```mermaid
flowchart TB
    S1["Step 1 · lo 0, hi 15<br/>mid 7 → 34 #lt; 37 → lo = 8"]
    S1 --> S2["Step 2 · lo 8, hi 15<br/>mid 11 → 52 #gt; 37 → hi = 10"]
    S2 --> S3["Step 3 · lo 8, hi 10<br/>mid 9 → 41 #gt; 37 → hi = 8"]
    S3 --> S4["Step 4 · lo 8, hi 8<br/>mid 8 → 37 found"]
```

### What If the Value Is Missing?

Search for **40** the same way. The probes are identical (34, 52, 41, 37), because 40 sits between 37 and 41. After step 4, `37 < 40` sets `lo = 9`, and now `lo > hi`, so the loop ends. `lo = 9` is where 40 would be inserted, which is why many libraries return the insertion point instead of a bare "not found".

### The Same Array with Lower Bound

`lowerBound(40)` with the half-open template probes indexes 8, 12, 10 and 9 (values 37, 58, 46, 41) and returns **9**: the first element `>= 40` is 41, at index 9.

### The Worst Case

Searching for 77 (the last element) takes five probes: indexes 7, 11, 13, 14, 15. For n = 16 the worst case is ⌊log₂ 16⌋ + 1 = 5 probes.

---

## 7. Time Complexity

| Case | Probes | Complexity | Why |
| ---- | -----: | ---------: | --- |
| Best | 1 | O(1) | The first `mid` is the target |
| Worst (or not found) | ⌊log₂ n⌋ + 1 | O(log n) | The window halves until it's empty |
| Average (found) | about log₂ n − 1 | O(log n) | Most elements sit in the deepest levels of the halving |

### Why O(log n)?

Each probe cuts the window to at most half its size. Starting from n candidates, after k probes at most n / 2ᵏ remain. The search must stop once fewer than one candidate remains, so the number of probes k satisfies 2ᵏ > n, which means k ≈ log₂ n.

The work that grows with n is the **number of halvings**, not the number of elements. Each probe does a constant amount of work: one index calculation, one or two comparisons.

| n | Worst-case probes | Linear scan, worst case |
| -----------: | ---: | ------------: |
| 16 | 5 | 16 |
| 1,000 | 10 | 1,000 |
| 3,600 (cues) | 12 | 3,600 |
| 1,000,000 | 20 | 1,000,000 |
| 1,000,000,000 | 30 | 1,000,000,000 |

<!-- diagram: diagrams/08-log-growth.mmd -->
```mermaid
flowchart TB
    A["n = 1,000 → 10 probes"]
    A -->|"× 1,000"| B["n = 1,000,000 → 20 probes"]
    B -->|"× 1,000"| C["n = 1,000,000,000 → 30 probes"]
    C --> R["Linear scan grows 1,000× per step<br/>binary search grows by about 10"]
```

(These probe counts were checked by running the search for every possible target on arrays of each size.)

### Measured: When Does Binary Search Win?

Big O says nothing about constants, so here's a measurement. A lower-bound search and a linear scan (stop at the first element `>= x`) were run on sorted JavaScript arrays of different sizes, with random targets, in Node 24 on a laptop:

| n | Linear scan, per lookup | Binary search, per lookup |
| ---------: | ---------: | -------: |
| 8 | ~15 ns | ~16 ns |
| 32 | ~22 ns | ~24 ns |
| 64 | ~51 ns | ~32 ns |
| 1,000 | ~490 ns | ~44 ns |
| 100,000 | ~34 µs | ~88 ns |
| 1,000,000 | ~630 µs | ~120 ns |

What this shows:

* Below about **32 elements**, the two are effectively tied. The linear scan does more comparisons, but they're simple and sequential.
* From about 64 elements, binary search pulls ahead, and at a million elements it's around **5,000× faster**.
* From 1,000 to 1,000,000 elements the probe count only doubles (10 → 20), but the time grows about 2.7×. That's consistent with later probes missing the CPU cache on the larger array.

> **Note:** These are approximate figures from one machine and include loop overhead. The shape (a tie for tiny arrays, a huge gap for large ones) is what matters, not the exact nanoseconds.

### Don't Forget the Cost of Sorting

Binary search needs sorted data. Sorting costs O(n log n) ([next chapter](../02-sorting/README.md)). For a **single** search on unsorted data, a linear scan (O(n)) is cheaper than sorting first. Sorting pays off when you search the same data many times: k searches cost O(n log n + k log n) instead of O(k · n).

---

## 8. Space Complexity

| Version | Extra space | Why |
| ------- | ----------: | --- |
| Iterative | O(1) | Three integers: `lo`, `hi`, `mid` |
| Recursive | O(log n) | One stack frame per halving |
| Building a sorted copy to search | O(n) | The copy, if the original order must be kept |

<!-- diagram: diagrams/09-recursion-stack.mmd -->
```mermaid
flowchart TB
    R["Recursive search"] --> RS["One frame per probe<br/>about log2 n frames · O(log n)"]
    I["Iterative search"] --> IS["lo, hi, mid only<br/>O(1)"]
    RS --> N["Both are small, but the loop<br/>never risks the stack"]
    IS --> N
```

The recursive version is tail-recursive, but neither the JVM nor the Dart VM guarantees tail-call elimination, so each probe costs a stack frame ([Chapter 3](../../01-computer-science-foundations/03-stack-vs-heap/README.md)). With about 30 frames for a billion elements, that's never a stack overflow risk, but the loop is just as clear and needs nothing extra.

The real space cost is usually **keeping data sorted**: a sorted copy, a parallel array of keys (such as cue start times), or a database index on disk.

---

## 9. Advantages and Risks

**Advantages:**

* O(log n): a million items in 20 probes, a billion in 30.
* O(1) extra space for the iterative version.
* Works on any monotonic test, not just arrays, which makes "binary search on the answer" possible.
* Answers "where would it go?" as well as "is it here?", which suits range queries and insertion.
* Available in most standard libraries.

**Risks:**

* **Requires sorted data**, sorted by the same key and comparator. Violations fail silently.
* **Off-by-one errors and infinite loops** from mixing interval styles.
* **Integer overflow** in `(lo + hi) / 2` on 32-bit integers or large value ranges.
* **Duplicates**: an exact-match search may return any of several equal elements.
* **Needs O(1) indexing**: it's slow on linked lists and on data that must be read from slow storage one record at a time.
* **Keeping data sorted costs something**: inserting into a sorted array is O(n) because elements shift.
* **Not always faster**: for small arrays a linear scan ties or wins.

<!-- diagram: diagrams/10-off-by-one.mmd -->
```mermaid
flowchart TB
    B["Common bugs"]
    subgraph L["What goes wrong"]
        direction TB
        B1["hi = mid with while lo #lt;= hi<br/>→ infinite loop"]
        B2["lo = mid instead of mid + 1<br/>→ stuck when hi = lo + 1"]
        B3["(lo + hi) / 2 on 32-bit Int<br/>→ overflow"]
        B4["Array not sorted by the same key<br/>→ silently wrong answer"]
        B1 ~~~ B2 ~~~ B3 ~~~ B4
    end
    B --> L
    L --> F["Fix: pick one template and keep it<br/>half-open lo until hi, lo = mid + 1, hi = mid"]
```

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
data class Cue(val startMs: Long, val endMs: Long, val text: String)

/**
 * Returns the first index in [fromIndex, toIndex) whose element is not less than [key],
 * or [toIndex] if every element is less. The list must be sorted by [comparator].
 */
fun <T> List<T>.lowerBound(
    key: T,
    comparator: Comparator<in T>,
    fromIndex: Int = 0,
    toIndex: Int = size,
): Int {
    var lo = fromIndex
    var hi = toIndex
    while (lo < hi) {
        val mid = (lo + hi) ushr 1           // safe even if lo + hi overflows
        if (comparator.compare(this[mid], key) < 0) lo = mid + 1 else hi = mid
    }
    return lo
}

/**
 * Returns the smallest value in [lo]..[hi] for which [test] is true, or hi + 1 if none is.
 * [test] must be monotonic: false for every value below the answer, true from it onwards.
 */
inline fun firstTrue(lo: Long, hi: Long, test: (Long) -> Boolean): Long {
    var low = lo
    var high = hi + 1                        // half-open window low until high
    while (low < high) {
        val mid = low + (high - low) / 2     // no overflow for large value ranges
        if (test(mid)) high = mid else low = mid + 1
    }
    return low
}

/** Returns the cue on screen at [positionMs], using the standard library's search. */
fun activeCue(cues: List<Cue>, positionMs: Long): Cue? {
    val r = cues.binarySearchBy(positionMs) { it.startMs }
    val i = if (r >= 0) r else -r - 2        // last cue starting at or before the position
    val cue = cues.getOrNull(i) ?: return null
    return cue.takeIf { positionMs < it.endMs }
}
```

What happens internally:

* `lowerBound` is the half-open template from [Section 4](#4-internal-working). `ushr` is an unsigned right shift: even if `lo + hi` wraps to a negative `Int`, shifting the bit pattern right by one gives the correct midpoint.
* `firstTrue` searches over **values**, not indexes. It uses `Long` and `low + (high - low) / 2` because value ranges, such as amounts in paise, can be far larger than any array. Being `inline`, the `test` lambda is copied into the call site, so there's no lambda object allocation per call.
* `binarySearchBy` is in the Kotlin standard library. It returns the index if the key is found, and otherwise the **inverted insertion point**, `−(insertionPoint) − 1`. The expression `-r - 2` converts that to "insertion point minus one": the last cue that started before the position.
* The final `takeIf` handles gaps: if the last cue that started has already ended, nothing is on screen.

<!-- diagram: diagrams/11-insertion-point.mmd -->
```mermaid
flowchart TB
    Q["binarySearch(40) on<br/>… 34, 37, 41, 46 …"]
    Q --> M["40 is missing<br/>it belongs at index 9"]
    M --> R["returns −(9) − 1 = −10"]
    R --> D["Decode: insertion point = −result − 1<br/>negative always means not found"]
```

> **Note:** Kotlin's and Java's `binarySearch` make no promise about *which* index they return when several elements are equal. If you need the first or last of a run of duplicates, use a lower-bound or upper-bound search.

---

## 11. Dart Example

```dart
/// Returns the first index where [isRight] is true.
///
/// [sorted] must be partitioned: every element where [isRight] is false
/// comes before every element where it is true.
int partitionPoint<T>(List<T> sorted, bool Function(T) isRight) {
  var lo = 0;
  var hi = sorted.length;
  while (lo < hi) {
    final mid = lo + ((hi - lo) >> 1);
    if (isRight(sorted[mid])) {
      hi = mid;
    } else {
      lo = mid + 1;
    }
  }
  return lo;
}

const cutoffs = [40, 50, 60, 70, 80, 90];
const grades = ['F', 'E', 'D', 'C', 'B', 'A', 'A+'];

/// Maps a score to a grade: the number of cut-offs at or below the score.
String gradeFor(int score) => grades[partitionPoint(cutoffs, (c) => c > score)];

void main() {
  for (final s in [39, 40, 72, 90, 100]) {
    print('$s → ${gradeFor(s)}');   // 39 → F, 40 → E, 72 → B, 90 → A+, 100 → A+
  }
}
```

* `partitionPoint` is predicate search: it finds the first cut-off **greater than** the score (an upper bound). Its index is the number of cut-offs the score has reached, which maps straight to a grade.
* A score exactly on a boundary (40, 90) gets the higher grade, because `c > score` is false for that cut-off.
* `>> 1` on a non-negative Dart `int` halves it. Dart's native `int` is 64-bit, so overflow isn't a practical concern here.
* `package:collection` provides `binarySearch` (returns the index or −1) and `lowerBound` (returns the insertion point) if you'd rather not write your own.

---

## 12. Android Example

### SparseArray

Android's `SparseArray<E>` maps `Int` keys to objects without boxing the keys. It stores keys in a **sorted `IntArray`** and values in a parallel array, and `get(key)` finds the key with binary search.

<!-- diagram: diagrams/12-sparsearray.mmd -->
```mermaid
flowchart TB
    SA["SparseArray#lt;Lesson#gt;"]
    SA --> K["mKeys: sorted IntArray<br/>3, 17, 42, 108, 900"]
    SA --> V["mValues: Object array<br/>same order as keys"]
    K --> G["get(42) → binary search keys<br/>→ index 2 → mValues[2]"]
    G --> T["O(log n) lookup · no boxing<br/>insert shifts · best for small maps"]
```

```kotlin
val lessonsById = SparseArray<Lesson>()
lessonsById.put(108, lesson108)
lessonsById.put(42, lesson42)      // inserted in sorted position: keys stay ordered
val l = lessonsById.get(42)        // binary search over the keys: O(log n)
```

* Lookups are O(log n), and inserts are O(n) in the worst case because later keys shift. Like `ArrayMap` ([Chapter 9](../../02-data-structures/02-dynamic-arrays/README.md#12-android-example)), it trades speed on large maps for much less memory on small ones.

### Database Indexes

When the data lives in Room or SQLite rather than memory, you don't write the binary search yourself. An index on a column is a **B-tree**, a sorted, wide tree that generalizes binary search to disk pages:

```kotlin
@Entity(indices = [Index("createdAt")])
data class TxnEntity(@PrimaryKey val id: String, val createdAt: Long, val amountPaise: Long)

@Dao
interface TxnDao {
    @Query("SELECT * FROM TxnEntity WHERE createdAt >= :from ORDER BY createdAt LIMIT :n")
    suspend fun pageFrom(from: Long, n: Int): List<TxnEntity>
}
```

* With the index, SQLite finds the first row with `createdAt >= from` in about log(n) page reads (a lower bound), then reads forward. Without it, the query scans the whole table.
* The rule of thumb: binary search in memory for data you've already loaded; an index for data that lives in the database.

---

## 13. Flutter Example

A long EduVerse lesson has sections of different heights. As the student scrolls, a sticky header should show the current section. The start offset of each section is a **sorted** list, so the current section is the last one whose start is at or before the scroll offset.

<!-- diagram: diagrams/13-sticky-header.mmd -->
```mermaid
flowchart TB
    O["Section start offsets in pixels<br/>0, 480, 1,320, 2,100, 3,060"]
    O --> Q["Scroll offset = 1,500"]
    Q --> S["Upper bound: first start #gt; 1,500<br/>→ index 3"]
    S --> H["Current section = 3 − 1 = 2<br/>sticky header shows section 2"]
```

```dart
import 'package:flutter/foundation.dart';

class SectionTracker extends ChangeNotifier {
  SectionTracker(this._sectionStarts) : assert(_sectionStarts.isNotEmpty);

  /// Start offset of each section in pixels, ascending, starting at 0.
  final List<double> _sectionStarts;
  int _current = 0;

  int get current => _current;

  /// Called from a ScrollController listener.
  void onScroll(double offset) {
    // Upper bound: first section starting after the offset.
    var lo = 0;
    var hi = _sectionStarts.length;
    while (lo < hi) {
      final mid = lo + ((hi - lo) >> 1);
      if (_sectionStarts[mid] > offset) {
        hi = mid;
      } else {
        lo = mid + 1;
      }
    }
    final section = lo == 0 ? 0 : lo - 1;
    if (section != _current) {
      _current = section;
      notifyListeners(); // rebuild the header only when the section changes
    }
  }
}
```

* Scroll listeners fire on every frame of a fling, so the lookup runs often. With 200 sections it takes at most 8 probes.
* `notifyListeners()` is called only when the section actually changes, so widgets listening to the tracker rebuild a handful of times rather than on every frame.
* The offsets must be recomputed if section heights change (for example, after an image loads or the text scale changes), or the binary search will answer correctly for stale data.

---

## 14. iOS Example

Swift's standard library has no binary search on arrays. (Apple's open-source `swift-algorithms` package provides `partitioningIndex(where:)`.) A small, generic extension covers most needs:

```swift
import AVFoundation

extension RandomAccessCollection {
    /// Returns the first index where `isRight` is true.
    /// The collection must be partitioned: all `false` elements, then all `true` ones.
    func partitionPoint(where isRight: (Element) throws -> Bool) rethrows -> Index {
        var lo = startIndex
        var count = self.count
        while count > 0 {
            let half = count / 2
            let mid = index(lo, offsetBy: half)
            if try isRight(self[mid]) {
                count = half
            } else {
                lo = index(after: mid)
                count -= half + 1
            }
        }
        return lo
    }
}

struct Cue {
    let start: Double
    let end: Double
    let text: String
}

final class CueTracker {
    private let cues: [Cue]          // sorted by start
    private var observer: Any?
    private(set) var current: Cue?

    init(cues: [Cue]) { self.cues = cues }

    func attach(to player: AVPlayer) {
        let interval = CMTime(seconds: 0.25, preferredTimescale: 600)
        observer = player.addPeriodicTimeObserver(forInterval: interval, queue: .main) { [weak self] time in
            self?.update(position: time.seconds)
        }
    }

    func detach(from player: AVPlayer) {
        if let observer { player.removeTimeObserver(observer) }
        observer = nil
    }

    func update(position: Double) {
        let i = cues.partitionPoint { $0.start > position }   // first cue starting later
        if i > cues.startIndex, position < cues[i - 1].end {
            current = cues[i - 1]
        } else {
            current = nil
        }
    }
}
```

* `partitionPoint` tracks a **start index and a count** instead of `lo` and `hi`, so it never adds two indexes together. That avoids overflow entirely and works for any `RandomAccessCollection`, including `ArraySlice`, whose indexes don't start at zero.
* `cues` is an `Array` of structs (value types), so the cue data is stored inline in one buffer: good locality for the probes.
* The periodic observer closure captures `self` **weakly**. AVFoundation keeps the closure alive, and a strong capture would create a retain cycle: the tracker holds the observer token and the player holds the closure that holds the tracker. `detach` removes the observer explicitly.
* Swift traps on integer overflow, so even an incorrect midpoint calculation would crash loudly rather than silently return a wrong index.

---

## 15. React Native Example

```ts
import { useEffect, useMemo, useState } from 'react';

export type Cue = { startMs: number; endMs: number; text: string };

export interface PlayerLike {
  onProgress(listener: (positionMs: number) => void): { remove(): void };
}

/** First index whose value is greater than x. `sorted` must be ascending. */
export function upperBound(sorted: readonly number[], x: number): number {
  let lo = 0;
  let hi = sorted.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1; // fine for array indexes (always below 2^32)
    if (sorted[mid] <= x) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

export function useActiveCue(cues: readonly Cue[], player: PlayerLike): Cue | null {
  // Build the sorted key array once per cue list, not on every tick.
  const starts = useMemo(() => cues.map((c) => c.startMs), [cues]);
  const [active, setActive] = useState<Cue | null>(null);

  useEffect(() => {
    const sub = player.onProgress((positionMs) => {
      const i = upperBound(starts, positionMs) - 1;
      const cue = i >= 0 && positionMs < cues[i].endMs ? cues[i] : null;
      setActive((prev) => (prev === cue ? prev : cue)); // same object: no re-render
    });
    return () => sub.remove(); // cleanup: stop listening when unmounted or inputs change
  }, [cues, starts, player]);

  return active;
}
```

* JavaScript arrays have no built-in binary search; `indexOf`, `find` and `findIndex` are all linear.
* `starts` is a plain array of numbers. In Hermes, it lives in the **JS heap**, and the search runs on the JS thread with no bridge or JSI call. The video itself is decoded by native code in the **native heap**; only the position number crosses into JavaScript.
* The `useEffect` cleanup removes the progress subscription. Without it, every re-mount would add another listener, each holding the old `cues` array alive.
* `>>> 1` truncates to 32 bits, which is safe for array indexes. For binary search over large **values** (timestamps in milliseconds are about 1.7 × 10¹²), use `Math.floor((lo + hi) / 2)`, which is exact up to 2⁵³.

---

## 16. FinTech Example

### Fee Slabs

PayFlow charges merchants by amount slab. The slab boundaries are sorted, so finding the slab is an upper-bound search:

<!-- diagram: diagrams/14-fee-slabs.mmd -->
```mermaid
flowchart TB
    B["Slab lower bounds in ₹<br/>0 · 2,000 · 10,000 · 50,000"]
    B --> A1["₹1,999 → slab 0"]
    B --> A2["₹2,000 → slab 1"]
    B --> A3["₹75,000 → slab 3"]
    A2 --> R["slab = upperBound(amount) − 1<br/>boundaries belong to the higher slab"]
```

```kotlin
/** Slab i covers amounts from lowerBoundsPaise[i] up to (but not including) lowerBoundsPaise[i + 1]. */
class FeeSchedule(private val lowerBoundsPaise: LongArray, private val rateBps: IntArray) {
    init {
        require(lowerBoundsPaise.size == rateBps.size) { "one rate per slab" }
        require(lowerBoundsPaise.firstOrNull() == 0L) { "first slab must start at 0" }
        require((1 until lowerBoundsPaise.size).all { lowerBoundsPaise[it - 1] < lowerBoundsPaise[it] }) {
            "slab boundaries must be strictly ascending"
        }
    }

    /** Index of the slab containing [amountPaise]: the last boundary at or below it. */
    fun slabFor(amountPaise: Long): Int {
        require(amountPaise >= 0)
        val r = lowerBoundsPaise.binarySearch(amountPaise)
        return if (r >= 0) r else -r - 2
    }

    fun feePaise(amountPaise: Long): Long = amountPaise * rateBps[slabFor(amountPaise)] / 10_000
}
```

* Amounts are `Long` paise, never floating point, so ₹2,000.00 is exactly `200_000`.
* The `init` block **validates sortedness** when the schedule is loaded from remote config. A misordered config would otherwise produce wrong fees with no error, which is the worst kind of bug in payments.
* An exact boundary match (`r >= 0`) belongs to the slab that starts there.

### Finding the First Bad Day

A merchant's running ledger balance matched the bank's settlement totals until some day, and has been off ever since. If a mismatch, once it appears, carries forward (because balances are cumulative), then "is the cumulative balance wrong on day d?" is monotonic, and the first bad day is a predicate search:

```kotlin
val firstBadDay = firstTrue(0, days.lastIndex.toLong()) { d ->
    ledger.closingBalance(days[d.toInt()]) != bank.closingBalance(days[d.toInt()])
}
```

For a year of data, that's at most 9 comparisons of two daily totals instead of 365.

> **Clarification:** This only works if the mismatch really is persistent. If a later error cancels an earlier one, the test is no longer monotonic, and binary search can land on a day that looks clean. Check monotonicity before you bisect.

---

## 17. EdTech Example

| EduVerse situation | Binary search form |
| ------------------ | ------------------ |
| Active subtitle cue at the playback position | Upper bound on start times, minus one |
| Score → grade from cut-offs | Upper bound on cut-offs |
| Sticky section header while scrolling | Upper bound on section offsets, minus one |
| How many lessons fit in free storage | Upper bound on the running total of lesson sizes |
| Jump to "lessons from week 6" in a sorted timetable | Lower bound on the week number |

The storage question uses a **prefix sum**: a running total of lesson sizes, which is sorted because sizes are positive ([Chapter 29](../05-prefix-sum/README.md)). The number of lessons that fit is the number of running totals at or below the free space.

```kotlin
/** Number of lessons, in order, that fit in [freeBytes]. [cumulativeBytes] is a running total. */
fun lessonsThatFit(cumulativeBytes: LongArray, freeBytes: Long): Int {
    val r = cumulativeBytes.binarySearch(freeBytes)
    return if (r >= 0) r + 1 else -r - 1
}
```

If the running totals are `[120 MB, 300 MB, 410 MB, 700 MB]` and 450 MB is free, the insertion point of 450 MB is 3, so three lessons fit.

> **Note:** With duplicate running totals (a 0-byte lesson), `binarySearch` may return any of the equal positions, so `r + 1` could undercount. If zero-size entries are possible, use an upper-bound search instead.

---

## 18. AI Example

### Sampling a Token

When an on-device language model generates text, it produces a probability for every token in its vocabulary (often tens of thousands of tokens), then **samples** one. A common way to sample is to build the running total of the probabilities, which is sorted, draw a random number `u` between 0 and 1, and find the first running total greater than `u`:

<!-- diagram: diagrams/15-sampling-cdf.mmd -->
```mermaid
flowchart TB
    P["Token probabilities<br/>0.50 · 0.30 · 0.15 · 0.05"]
    P --> C["Prefix sums<br/>0.50 · 0.80 · 0.95 · 1.00"]
    C --> R["Random draw u = 0.87"]
    R --> S["First prefix sum #gt; u<br/>→ index 2 → third token"]
    S --> O["O(log V) per draw<br/>instead of O(V)"]
```

* Building the running totals is O(V) for a vocabulary of V tokens, but each draw is then O(log V).
* With top-k or top-p sampling, only the few most likely tokens are kept, so V is small and a linear scan is just as good. Measure before optimizing.

### Binary Search on the Answer: Choosing a Context Length

EduVerse's AI tutor runs a small model on the phone. The team wants the **largest context length** (in tokens) whose first-token latency stays under 800 ms on a target device. Latency grows with context length, so "is length L too slow?" is monotonic:

```kotlin
// Each probe runs a real benchmark: expensive, so the number of probes matters.
val firstTooSlow = firstTrue(lo = 256, hi = 8_192) { len -> benchmarkFirstTokenMs(len) > 800 }
val maxContext = firstTooSlow - 1
```

Searching 256..8,192 takes at most 13 benchmark runs instead of up to 7,937. When each probe costs seconds, the logarithm is the difference between a quick calibration and an overnight job.

> **Clarification:** Real latency measurements are noisy, so a probe near the threshold might flip between runs. Average several runs per probe, or keep a safety margin, so the test behaves monotonically.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a video player's seek bar, you would keep keyframe and caption timestamps in sorted arrays and binary-search them on every seek instead of scanning. |
| **Stripe** | If designing a pricing engine for tiered fees, you would validate that slab boundaries are strictly ascending at load time, because an unsorted table makes binary search silently wrong. |
| **Razorpay** | If designing a transaction history screen with "jump to date", you would index the timestamp column so the database does a lower-bound search instead of a table scan. |
| **PhonePe** | If designing crash triage for a large app, you would bisect builds or feature flags to find the first bad change in about log₂ n steps. |
| **Juspay** | If designing payment routing rules keyed by amount ranges, you would store the ranges sorted and find the matching rule with an upper-bound search. |
| **Physics Wallah** | If designing subtitle rendering for long recorded lectures, you would binary-search cue start times on every player tick rather than precompute a per-millisecond map. |
| **Teachmint** | If designing gradebook conversion, you would keep grade cut-offs in a sorted list and use an upper-bound search so boundary scores consistently get the higher grade. |

---

## 20. Architecture Insight

Binary search is more than an array algorithm. It's a way of thinking: **if a question has a yes/no answer that flips exactly once, you can find the flip point in logarithmic time.**

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Sorted array vs hash map | Sorted array: range queries, nearest match, ordered iteration | Hash map: O(1) exact lookups, no ordering ([HashMap](../../02-data-structures/09-hashmap/README.md)) |
| Sorted array vs balanced tree | Sorted array: compact, cache-friendly, slow inserts | Tree map: O(log n) inserts and lookups ([TreeMap](../../02-data-structures/11-treemap/README.md)) |
| In memory vs database index | Binary search over loaded data | B-tree index for data that lives on disk |
| Binary search vs linear scan | Large or frequently searched data | Tiny arrays, or a single search on unsorted data |

<!-- diagram: diagrams/16-bisect.mmd -->
```mermaid
flowchart TB
    G["Build 4.2.0 good<br/>build 4.3.0 bad · 512 commits apart"]
    G --> T["Test the middle commit"]
    T --> D{"Crash reproduces?"}
    D -->|"yes"| L["Bad half: earlier commits"]
    D -->|"no"| R["Bad half: later commits"]
    L --> E["About 9 builds to find<br/>the first bad commit"]
    R --> E
```

How experienced teams apply this:

* **Bisect regressions.** `git bisect` performs a binary search over commits. The same idea works across builds, feature flags or configuration values: 512 suspect commits need about 9 test builds.
* **Validate sortedness at the boundary.** When sorted data comes from a server or remote config, check the ordering once on load; binary search won't tell you it's wrong.
* **Prefer library functions** for plain lookups, and one well-tested `lowerBound` / `firstTrue` helper for everything else, instead of hand-writing the loop each time.
* **Use binary search on the answer for calibration**: the largest batch size that fits a memory budget, the highest bitrate that streams without stalling, the longest context that meets a latency target.

Experienced engineers ask:

> "Is there a yes/no question here whose answer flips exactly once?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's player must show the active subtitle cue. A one-hour lecture has 3,600 cues sorted by start time, and the player checks the position four times a second. Teachers can edit cue timings in the app, and the lesson list keeps many lectures' subtitles in memory for offline playback.

**Should the team:**

* **Option A** — Precompute a map from every 100 ms "bucket" of playback time to the active cue, for O(1) lookups?
* **Option B** — Keep the cues sorted and binary-search the start times on every tick?

<!-- diagram: diagrams/17-cue-index-decision.mmd -->
```mermaid
flowchart TB
    S["Find the active cue<br/>on every player tick"] --> D{"Which index?"}
    D -->|"Option A"| A["Bucket map<br/>every 100 ms → cue"]
    D -->|"Option B"| B["Sorted start times<br/>+ binary search"]
    A --> AR["1 lookup · 36,000 entries per hour<br/>rebuild on every edit"]
    B --> BR["≤ 12 probes for 3,600 cues<br/>no extra memory · exact boundaries"]
```

**Discussion:** Option A gives a single lookup per tick, but it costs 36,000 map entries for every hour of video, multiplied by every lecture held in memory for offline playback. It's also only as precise as its bucket size: a cue that starts at 12.34 s shows up to 100 ms early or late, unless the bucket logic handles boundaries specially. And every teacher edit means rebuilding the map.

Option B needs no extra memory beyond the cue list itself, gives exact boundaries, and stays correct after edits as long as the list is kept sorted. Its cost is at most 12 probes per tick, which at four ticks a second is about 50 comparisons a second, far too little to measure on any phone.

Production teams choose **Option B**. Precomputing an index trades memory and complexity for speed, and that trade only pays off when the lookup is actually a bottleneck. Here, binary search is already so cheap that the "faster" option is just more memory and more code. The general lesson: O(log n) on data that fits in memory is close enough to O(1) that you should need a measurement before you build anything fancier.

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

* Binary search finds a value, or its insertion point, in sorted data by probing the middle and discarding half the candidates each step.
* It takes at most ⌊log₂ n⌋ + 1 probes: 20 for a million items, 30 for a billion. Space is O(1) iteratively.
* Write it from an invariant: everything before `lo` fails the test, everything from `hi` passes it. The half-open template (`lo < hi`, `lo = mid + 1`, `hi = mid`) avoids most off-by-one bugs.
* Exact match, lower bound, upper bound and predicate search are all one algorithm with different tests.
* "Binary search on the answer" applies to any monotonic yes/no question: bisecting regressions, calibrating limits, finding the first bad day.
* Compute `mid` as `lo + (hi - lo) / 2` (or an unsigned shift) to avoid overflow, especially over large value ranges.
* The data must be sorted by the same key and comparator, and support O(1) indexing. Violations fail silently.
* For tiny arrays a linear scan ties or wins; for large ones binary search wins by orders of magnitude (measured ~5,000× at a million elements).

**Next chapters:** [Sorting](../02-sorting/README.md) · [Prefix Sum](../05-prefix-sum/README.md) · [Big O](../../01-computer-science-foundations/04-big-o/README.md)

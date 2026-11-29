# Chapter 29 – Prefix Sum

> **Volume 3 – Algorithms**
>
> *"Add everything up once, and every range becomes a subtraction."*

---

## 1. Introduction

EduVerse's teacher dashboard shows a chart of a class's study minutes for the whole year, with a range slider underneath. As the teacher drags either handle, the dashboard shows the **total minutes in the selected range**.

Each drag fires dozens of events per second. The direct approach adds up every day between the handles on every event. For a year of daily data that's up to 365 additions per event; for minute-by-minute activity data it's hundreds of thousands.

There's a better way. Compute the **running total** once: how many minutes up to and including each day. Then the total between any two days is just:

```
total(days l until r) = runningTotal[r] − runningTotal[l]
```

One subtraction, however wide the range. Building the running totals costs one pass over the data, and every query afterwards is O(1). In a Node test answering 10,000 random range queries over 100,000 values, adding up each range took about **519 ms**; building running totals and subtracting took about **0.5 ms**, including the build.

That running-total array is called a **prefix sum** array: entry i holds the sum of the first i values. It's one of the simplest precomputations in computer science and one of the most useful.

<!-- diagram: diagrams/01-range-query.mmd -->
```mermaid
flowchart TB
    Q["Total study minutes between<br/>any two dates the teacher picks"]
    Q --> N["Add up every day in the range<br/>on every slider move"]
    Q --> P["Build running totals once<br/>subtract two of them per query"]
    N --> NR["O(range length) per query"]
    P --> PR["O(n) once · O(1) per query"]
```

Prefix sums appear throughout mobile and backend systems: running balances in a payments ledger, item offsets in virtualized lists, cumulative probabilities for sampling, document chunking for AI retrieval, image filters, and the "count the runs that net to zero" trick that powers some fraud and reconciliation checks.

### Learning Objectives

After completing this chapter, you will be able to:

* Build a prefix sum array and answer range-sum queries in O(1).
* Use the n + 1 layout (`prefix[0] = 0`) to avoid special cases and off-by-one errors.
* Count or find subarrays with a given sum, including negative values, using prefix sums and a hash map.
* Use **difference arrays** for many range updates, then a prefix sum to read the result.
* Extend prefix sums to two dimensions (summed-area tables).
* Choose between a prefix array, a Fenwick tree and plain loops, depending on how often data changes.
* Avoid overflow and floating-point problems in cumulative totals.

---

## 2. Why Was the Prefix Sum Invented?

### The Problem: Repeated Range Questions

Many systems ask the same kind of question over and over: total sales this week, total minutes this month, balance at the end of each day, number of events between two times. Each question is a **sum over a contiguous range**. Answering each one from scratch means re-reading the same values again and again: q queries over ranges of average length L cost O(q·L).

### The Idea: Cumulative Totals

People were using cumulative totals long before computers. A bank passbook shows a running balance after each entry, so you never re-add the history. A ledger's "balance carried forward" does the same. Statisticians use **cumulative frequency** tables to answer "how many values are at most x?" by subtraction.

In computing, the idea appears in many places:

* **Summed-area tables**, introduced by Franklin Crow in 1984 for texture filtering in computer graphics, are two-dimensional prefix sums that give the sum of any rectangle in four lookups.
* The **Viola–Jones face detector** (2001) popularized the same structure as the **integral image**, making it fast to evaluate thousands of rectangle features per image.
* **Parallel prefix sum** ("scan") is a fundamental building block in parallel and GPU computing.

### Why Earlier Approaches Failed

Recomputing each range repeats work. Caching individual query results helps only if the exact same range is asked again. Precomputing the answer for every possible range takes O(n²) memory. The prefix sum array stores just n + 1 numbers and can answer **every** possible range.

> **Clarification:** "Prefix" means the beginning of a sequence. The prefix of length i is the first i elements, and the prefix sum is their total.

---

## 3. Problem Statement

> **How can we answer many "sum over a range" questions quickly, and what other problems become easy once we have running totals?**

### EduVerse

* Total study minutes for any date range the teacher selects.
* Attendance percentage for any span of school days.
* Peak number of live classes running at the same time, given all bookings.
* Which lessons fit in the student's free storage, in order?

### PayFlow

* A merchant's running balance after every transaction, and the net change between any two times.
* Count stretches of transactions whose net amount is exactly zero (payments fully reversed by refunds).
* The number of active payment mandates on each day, given their start and end dates.
* Daily totals for a dashboard with arbitrary date ranges.

### Engineering Challenge

| Application     | Running total | Question |
| --------------- | ------------- | -------- |
| Messaging App   | Messages per day | How many messages were sent between two dates? |
| Video Streaming | Watch seconds per day | Total watch time this quarter? |
| FinTech App     | Signed transaction amounts | Balance at any moment, net change over any window |
| EdTech App      | Study minutes per day | Total for the selected range? |
| AI Assistant    | Tokens per paragraph | Where to split a document into chunks under a token limit |

Engineers must decide:

* How many queries will there be, compared with how often the data changes?
* Are the values integers (exact) or floating point (rounding error)?
* How large can the running total get? Will it overflow?
* Is the question really a range sum, or a range **update** in disguise (difference arrays)?

---

## 4. Internal Working

### The Prefix Array

Given values `a[0], a[1], …, a[n − 1]`, the prefix sum array has **n + 1** entries:

```
prefix[0] = 0
prefix[i + 1] = prefix[i] + a[i]
```

So `prefix[i]` is the sum of the first i values, `a[0]` through `a[i − 1]`.

<!-- diagram: diagrams/02-prefix-array.mmd -->
```mermaid
flowchart TB
    subgraph V["values"]
        direction LR
        v0["30"] --- v1["45"] --- v2["0"] --- v3["60"] --- v4["20"]
    end
    V --> B["Running total, starting from 0"]
    subgraph P["prefix · one longer"]
        direction LR
        p0["0"] --- p1["30"] --- p2["75"] --- p3["75"] --- p4["135"] --- p5["155"]
    end
    B --> P
```

| Component | Role |
| --------- | ---- |
| Values `a` | The original data (minutes per day, signed amounts) |
| `prefix` | Running totals, one longer than `a`, starting with 0 |
| Range query | `sum(a[l until r]) = prefix[r] − prefix[l]` |
| Build | One pass: O(n) time, O(n) space |

### Why the Subtraction Works

`prefix[r]` is the sum of `a[0] … a[r − 1]`. `prefix[l]` is the sum of `a[0] … a[l − 1]`. Subtracting removes the shared part, leaving exactly `a[l] … a[r − 1]`.

<!-- diagram: diagrams/03-range-subtract.mmd -->
```mermaid
flowchart TB
    R["prefix[5] = 155<br/>sum of values 0..4"]
    L["prefix[1] = 30<br/>sum of value 0"]
    R --> S["155 − 30 = 125"]
    L --> S
    S --> A["sum of values 1..4<br/>45 + 0 + 60 + 20 = 125 ✓"]
```

### Why `prefix[0] = 0` Matters

With an array of length n + 1 starting at 0, the formula `prefix[r] − prefix[l]` works for **every** range, including ranges that start at index 0. Without the leading zero, a range starting at 0 needs a special case (`if (l == 0) prefix[r] else prefix[r] − prefix[l − 1]`), and that special case is where off-by-one bugs live. The half-open range `l until r` matches the convention used throughout this volume ([Binary Search](../01-binary-search/README.md#4-internal-working)).

### Build Once, Query Many

<!-- diagram: diagrams/04-build-query.mmd -->
```mermaid
sequenceDiagram
    participant D as Data
    participant P as Prefix array
    participant U as UI
    D->>P: build, one pass, O(n)
    U->>P: sum of days 10 until 40?
    P-->>U: prefix[40] − prefix[10]
    U->>P: sum of days 3 until 300?
    P-->>U: prefix[300] − prefix[3]
    Note over P: each query O(1)
```

### Pattern 2: Subarrays with a Given Sum (Prefix Sum + Hash Map)

"How many contiguous runs of transactions sum to exactly k?" A run `a[l until r]` sums to k exactly when `prefix[r] − prefix[l] = k`, in other words when an **earlier prefix equals `prefix[r] − k`**.

So walk the array once, keeping a hash map from each prefix value to how many times it has appeared:

```
seen = {0: 1}          // the empty prefix
prefix = 0
count = 0
for x in a:
    prefix += x
    count += seen[prefix - k] ?: 0
    seen[prefix] = (seen[prefix] ?: 0) + 1
```

<!-- diagram: diagrams/06-hashmap-count.mmd -->
```mermaid
flowchart TB
    S["seen = {0: 1}"] --> L["For each value:<br/>prefix += value"]
    L --> Q["count += seen[prefix − k]"]
    Q --> U["seen[prefix] += 1"]
    U --> L
    U --> R["O(n) time · O(n) space<br/>works with negative values"]
```

For k = 0, this counts runs whose **net** is zero. Two equal prefix values mean the values between them cancel out:

<!-- diagram: diagrams/05-zero-sum.mmd -->
```mermaid
flowchart TB
    A["Running net: 500 · 300 · 0 · 400 · 0 · 100"]
    A --> B["0 appears at the start,<br/>after item 2 and after item 4"]
    B --> C["Each pair of equal prefixes<br/>marks a run that nets to zero"]
    C --> D["3 pairs → 3 zero-net runs"]
```

Unlike the sliding window ([Chapter 27](../03-sliding-window/README.md#4-internal-working)), this works with **negative values**, because it never assumes that growing a range increases its sum. It's the standard tool for refunds, reversals and balance changes.

> **Note:** To find the **longest** run with sum k instead of counting runs, store the **first** index where each prefix value appeared, and compare lengths.

### Pattern 3: Difference Arrays (Range Updates)

Sometimes the question is reversed: many **updates** to ranges, then one read of all values. "Each booking occupies a room from its start hour to its end hour. How many rooms are in use at each hour?"

Instead of adding 1 to every hour of every booking (O(length) per booking), record only where each booking **starts** and **ends**:

```
diff[start] += 1
diff[end]   -= 1
```

Then one prefix sum over `diff` gives the value at every position.

<!-- diagram: diagrams/08-difference-array.mmd -->
```mermaid
flowchart TB
    B["Booking 10:00–12:00"] --> D["diff[10] += 1 · diff[12] −= 1"]
    D --> More["Repeat for every booking · O(1) each"]
    More --> P["Prefix sum of diff"]
    P --> O["Rooms in use at each hour<br/>peak = maximum"]
```

Each update is O(1), and reading all values is one O(n) pass. The difference array is the inverse of the prefix sum: taking differences of a sequence and then prefix-summing them gets you back where you started.

### Pattern 4: Two-Dimensional Prefix Sums

For a grid (an image, a heatmap of screen taps, a seating chart), a **summed-area table** `S[r][c]` holds the sum of the rectangle from the top-left corner to row r, column c (exclusive). Any rectangle's sum takes four lookups:

```
sum(rows r1 until r2, cols c1 until c2) = S[r2][c2] − S[r1][c2] − S[r2][c1] + S[r1][c1]
```

<!-- diagram: diagrams/09-2d-prefix.mmd -->
```mermaid
flowchart TB
    T["S[r][c] = sum of the rectangle<br/>from the top-left corner to r, c"]
    T --> Q["Rectangle sum =<br/>S[r2][c2] − S[r1][c2] − S[r2][c1] + S[r1][c1]"]
    Q --> W["The last term adds back<br/>the corner subtracted twice"]
    W --> O["O(1) per rectangle after O(rows × cols) build"]
```

The `+ S[r1][c1]` adds back the top-left block, which was subtracted twice (once with each strip). Building the table is O(rows × cols); each rectangle query is O(1).

---

## 5. Prefix Sum Representation

### Memory Layout

A prefix array is a plain array of n + 1 numbers, so it has the same layout and cache behaviour as any array ([Arrays](../../02-data-structures/01-arrays/README.md)). Use a **primitive** array (`LongArray`, `Float64List`, `[Int]`) rather than a list of boxed numbers.

### Choosing the Number Type

Running totals grow much larger than individual values. That changes the type you need:

<!-- diagram: diagrams/11-overflow.mmd -->
```mermaid
flowchart TB
    V["Each payment fits in Int<br/>max about ₹2.1 crore in paise"]
    V --> P["A year of merchant payments<br/>sums to far more"]
    P --> O["Int prefix wraps negative"]
    O --> F["Use Long for prefix sums<br/>amounts in paise"]
```

| Data | Individual values | Prefix type |
| ---- | ----------------- | ----------- |
| Study minutes per day | Small `Int` | `Int` is fine for years of data; `Long` costs little |
| Payment amounts in paise | `Int` up to about ₹2.1 crore | **`Long`**: a year of a merchant's sales can exceed `Int.MAX_VALUE` paise |
| Bytes per file | `Long` | `Long` |
| Probabilities | `Double` | `Double`, accepting rounding |

A 32-bit `Int` holds at most 2,147,483,647, which is ₹21,474,836.47 in paise. A busy merchant passes that in days. On the JVM the sum wraps around to a negative number silently; in Swift, it traps (crashes). Use `Long` (Kotlin), `Int` (64-bit on Swift and Dart native) for money totals.

### Floating-Point Cancellation

With floating point, `prefix[r] − prefix[l]` subtracts two large, nearly equal numbers, which loses precision even when each prefix was computed carefully. The error grows with the magnitude of the totals, not the size of the range. Prefer integer units (paise, milliseconds, minutes) and convert to `Double` only for display.

### Runtime Caveats

| Runtime | Note |
| ------- | ---- |
| JVM / Android | `LongArray` for prefixes; `Int` overflow wraps silently |
| Dart VM | `int` is 64-bit on native; `Int64List` from `dart:typed_data` stores them compactly. On the web, `int` is a JS number (exact to 2⁵³) |
| Swift | `Int` is 64-bit on modern devices; overflow traps rather than wrapping |
| JavaScript / Hermes | Numbers are doubles: integer sums are exact only up to 2⁵³ (~9 × 10¹⁵), plenty for paise; use `Float64Array` for large prefix arrays |

---

## 6. Step-by-Step Execution

### Part A: Range Sums

A student's study minutes for one week (Monday to Sunday):

| Day | Mon | Tue | Wed | Thu | Fri | Sat | Sun |
| --- | --: | --: | --: | --: | --: | --: | --: |
| Index | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| Minutes | 30 | 45 | 0 | 60 | 20 | 15 | 50 |

**Step 1: Build.** Start with `prefix[0] = 0` and add each day:

| i | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| - | - | - | - | - | - | - | - | - |
| prefix[i] | 0 | 30 | 75 | 75 | 135 | 155 | 170 | 220 |

**Step 2: Query Tuesday to Friday** (indexes 1 until 5): `prefix[5] − prefix[1] = 155 − 30 = **125**`. Check: 45 + 0 + 60 + 20 = 125.

**Step 3: Query the whole week** (0 until 7): `prefix[7] − prefix[0] = 220`.

**Step 4: Query the weekend** (5 until 7): `prefix[7] − prefix[5] = 220 − 155 = **65**`.

Each query is one subtraction, whatever the range length.

### Part B: Counting Zero-Net Runs

PayFlow wants to count stretches of consecutive transactions whose net amount is exactly zero, a sign of payments fully reversed by refunds. The signed amounts: `[+500, −200, −300, +400, −400, +100]`, with k = 0.

**Step 1:** Start with `seen = {0: 1}`, `prefix = 0`, `count = 0`.

**Step 2:** +500 → prefix 500. `seen[500 − 0]` = 0. Count 0. Now `seen = {0: 1, 500: 1}`.

**Step 3:** −200 → prefix 300. Not seen. Count 0. `seen` gains 300.

**Step 4:** −300 → prefix **0**. `seen[0] = 1`, so one run ends here (+500 −200 −300). Count **1**. Now `seen[0] = 2`.

**Step 5:** +400 → prefix 400. Not seen. Count 1.

**Step 6:** −400 → prefix **0**. `seen[0] = 2`, so two runs end here: the whole first five transactions, and (+400 −400). Count **3**. Now `seen[0] = 3`.

**Step 7:** +100 → prefix 100. Not seen. Count 3.

**Result: 3 zero-net runs** (indexes 0–2, 0–4 and 3–4), found in one pass. A brute-force check of all 21 contiguous runs finds the same three.

<!-- diagram: diagrams/07-trace.mmd -->
```mermaid
flowchart TB
    S1["+500 → prefix 500 · seen 0 times · total 0"] --> S2["−200 → prefix 300 · total 0"]
    S2 --> S3["−300 → prefix 0 · seen once · total 1"]
    S3 --> S4["+400 → prefix 400 · total 1"]
    S4 --> S5["−400 → prefix 0 · seen twice · total 3"]
    S5 --> S6["+100 → prefix 100 · total 3"]
```

---

## 7. Time Complexity

| Operation | Prefix sums | Without | Why |
| --------- | ----------: | ------: | --- |
| Build | O(n) | — | One pass, one addition per value |
| Range sum query | O(1) | O(range length) | Two lookups and a subtraction |
| q range queries | O(n + q) | O(q · L) | Build once, then constant per query |
| Count subarrays with sum k | O(n) average | O(n²) | One pass with a hash map |
| Difference array: u range updates, then read all | O(u + n) | O(u · L) | O(1) per update, one prefix pass |
| 2D rectangle sum | O(1) after O(R·C) build | O(area) | Four lookups |
| Update one value | O(n) rebuild | O(1) | Every later prefix changes |

### Why a Query Is Constant Time

The work in a query doesn't depend on the range length: it's always two array reads and one subtraction. All the work that depends on n was done once, in the build.

### Measured

10,000 random range-sum queries over 100,000 integers, in Node 24 on a laptop (best of five runs):

| Approach | Time |
| -------- | ---: |
| Add up each range | ~519 ms |
| Build prefix sums, then subtract | ~0.52 ms |

About 1,000× faster, and the prefix version includes its own build. The naive version's cost depends on how long the ranges are; the prefix version's doesn't.

### The Catch: Updates

If one value changes, every prefix after it changes, so the array must be rebuilt from that point: O(n). For data that changes often and is queried often, use a **Fenwick tree** (binary indexed tree) or a segment tree, which make both updates and queries O(log n).

<!-- diagram: diagrams/10-update-cost.mmd -->
```mermaid
flowchart TB
    U["Value at index i changes"] --> PA["Prefix array<br/>every prefix after i changes"]
    U --> FT["Fenwick tree<br/>about log2 n nodes change"]
    PA --> PR["Update O(n) · query O(1)"]
    FT --> FR["Update O(log n) · query O(log n)"]
```

---

## 8. Space Complexity

| Structure | Extra space | Why |
| --------- | ----------: | --- |
| Prefix array | O(n) | n + 1 totals |
| In-place prefix (overwrite the input) | O(1) | Possible if the original values aren't needed, but loses them |
| Hash map for subarray counting | O(n) | Up to one entry per distinct prefix value |
| Difference array | O(n) | One slot per position, plus one |
| 2D summed-area table | O(R × C) | One per cell, plus a border row and column |

The O(n) prefix array is usually the same size as the data, so it doubles memory. For data that's already in a database, a running-total query or a precomputed daily summary table is often better than holding both arrays on the device.

---

## 9. Advantages and Risks

**Advantages:**

* O(1) range sums after an O(n) build: ideal for dashboards, sliders and repeated queries.
* Handles negative values, unlike sum-based sliding windows.
* Combines with hash maps (count runs with sum k) and binary search (find where a cumulative total crosses a threshold).
* Difference arrays make bulk range updates O(1) each.
* Extends naturally to two dimensions.

**Risks:**

* **Updates are O(n)**: a prefix array is for read-heavy data.
* **Overflow**: running totals outgrow 32-bit integers quickly.
* **Floating-point cancellation** when subtracting large totals.
* **Off-by-one errors** if the leading zero is omitted or ranges mix inclusive and exclusive ends.
* **Doubled memory** for large datasets.
* **Stale prefixes** if the source data changes and nobody rebuilds.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Prefix sums over [values]. Range sums in O(1); values are in integer units such as paise. */
class PrefixSums(values: LongArray) {
    private val prefix = LongArray(values.size + 1).also { p ->
        for (i in values.indices) p[i + 1] = p[i] + values[i]
    }

    val size: Int get() = prefix.size - 1

    /** Sum of values in [from, until). */
    fun rangeSum(from: Int, until: Int): Long {
        require(from in 0..until && until <= size) { "invalid range $from until $until" }
        return prefix[until] - prefix[from]
    }
}

/** Number of contiguous runs of [values] that sum to exactly [k]. O(n) average; negatives allowed. */
fun countRunsWithSum(values: LongArray, k: Long): Int {
    val seen = HashMap<Long, Int>()
    seen[0L] = 1
    var prefix = 0L
    var count = 0
    for (v in values) {
        prefix += v
        count += seen[prefix - k] ?: 0
        seen[prefix] = (seen[prefix] ?: 0) + 1
    }
    return count
}

/** Applies range increments [start, end) to [size] positions, then returns the value at each position. */
fun applyRangeUpdates(size: Int, updates: List<Triple<Int, Int, Int>>): IntArray {
    val diff = IntArray(size + 1)
    for ((start, end, delta) in updates) {
        diff[start] += delta
        diff[end] -= delta
    }
    val out = IntArray(size)
    var running = 0
    for (i in 0 until size) {
        running += diff[i]
        out[i] = running
    }
    return out
}

fun main() {
    val week = PrefixSums(longArrayOf(30, 45, 0, 60, 20, 15, 50))
    println(week.rangeSum(1, 5))                                          // 125
    println(countRunsWithSum(longArrayOf(500, -200, -300, 400, -400, 100), 0))   // 3
    val bookings = listOf(Triple(9, 11, 1), Triple(10, 12, 1), Triple(10, 11, 1))
    println(applyRangeUpdates(24, bookings).slice(8..12))                 // [0, 1, 3, 1, 0]
}
```

What happens internally:

* `PrefixSums` builds its array once in the initializer. The class exposes only `rangeSum`, so callers can't misuse raw indexes, and the `require` turns an invalid range into a clear error instead of a wrong number.
* `countRunsWithSum` uses a `HashMap<Long, Int>`. Each `Long` key is boxed on the JVM; for very large inputs, a primitive-keyed map (from a library) avoids that allocation, but the algorithm is the same.
* `applyRangeUpdates` is a difference array: each booking touches two slots, and one pass reconstructs the counts. The array has `size + 1` slots so that a range ending at the last position has somewhere to put its `−delta`.

---

## 11. Dart Example

```dart
import 'dart:typed_data';

/// Study minutes per day with O(1) range totals.
class StudyHistory {
  StudyHistory(List<int> minutesPerDay)
      : _prefix = Int64List(minutesPerDay.length + 1) {
    for (var i = 0; i < minutesPerDay.length; i++) {
      _prefix[i + 1] = _prefix[i] + minutesPerDay[i];
    }
  }

  final Int64List _prefix;

  int get days => _prefix.length - 1;

  /// Total minutes for days [from, until).
  int total(int from, int until) {
    RangeError.checkValidRange(from, until, days);
    return _prefix[until] - _prefix[from];
  }

  /// Average minutes per day over [from, until).
  double average(int from, int until) =>
      until == from ? 0 : total(from, until) / (until - from);
}

void main() {
  final history = StudyHistory([30, 45, 0, 60, 20, 15, 50]);
  print(history.total(1, 5)); // 125 (Tue–Fri)
  print(history.total(5, 7)); // 65 (weekend)
  print(history.average(0, 7).toStringAsFixed(1)); // 31.4
}
```

* `Int64List` from `dart:typed_data` stores the prefixes as raw 64-bit integers in one block of memory, with no per-element objects. It's the Dart equivalent of Kotlin's `LongArray`.
* `RangeError.checkValidRange` throws a descriptive error if the range is invalid, the same idea as Kotlin's `require`.
* Every query is two reads and a subtraction, so a chart can call `total` on every drag event.

---

## 12. Android Example

### Running Balance from the Database

PayFlow shows a merchant's statement with a running balance next to each transaction. If the transactions are in Room, the prefix sum can be computed by SQL or in Kotlin.

```kotlin
data class StatementRow(val id: String, val amountPaise: Long, val balancePaise: Long)

@Dao
interface StatementDao {
    // SQLite window functions (SQLite 3.25+): the database computes the running total.
    @Query(
        """
        SELECT id, amountPaise,
               SUM(amountPaise) OVER (ORDER BY createdAt, id) AS balancePaise
        FROM txn WHERE merchantId = :merchantId
        ORDER BY createdAt, id
        """
    )
    suspend fun statement(merchantId: String): List<StatementRow>
}
```

* `SUM(…) OVER (ORDER BY …)` is a running total: each row's `balancePaise` is the prefix sum of `amountPaise` up to that row. Window functions arrived in SQLite 3.25, so check the SQLite version bundled with your minimum Android API level, or bundle your own SQLite build.
* The fallback is to load the rows in order and compute the running balance in one Kotlin pass, which is the same O(n) prefix build.
* The `id` tie-breaker matters: two transactions with the same timestamp must always be ordered the same way, or the running balance shown on one screen won't match the next ([Sorting](../02-sorting/README.md#20-architecture-insight)).

<!-- diagram: diagrams/14-running-balance.mmd -->
```mermaid
flowchart TB
    T["Credits and debits in time order"]
    T --> P["Running balance = prefix sum"]
    P --> Q1["Balance at any moment: one lookup"]
    P --> Q2["Net change between two moments:<br/>one subtraction"]
```

### Long Lists with Variable Row Heights

`RecyclerView` measures rows as they appear, so you rarely compute offsets yourself. But when you need to scroll to a precise pixel position (for example, restoring a reading position in a long lesson), keeping a prefix array of row heights lets you convert between "row index" and "pixel offset" in O(1) one way and O(log n) the other, using binary search over the prefix array ([Binary Search](../01-binary-search/README.md#13-flutter-example)).

---

## 13. Flutter Example

The teacher dashboard's range slider recomputes the total on every drag event. With a prefix array, each event is O(1), however much data the chart holds.

```dart
import 'package:flutter/foundation.dart';

class RangeTotalModel extends ChangeNotifier {
  RangeTotalModel(List<int> minutesPerDay)
      : _prefix = List<int>.filled(minutesPerDay.length + 1, 0) {
    for (var i = 0; i < minutesPerDay.length; i++) {
      _prefix[i + 1] = _prefix[i] + minutesPerDay[i];
    }
    _until = minutesPerDay.length;
  }

  final List<int> _prefix;
  int _from = 0;
  late int _until;

  int get total => _prefix[_until] - _prefix[_from];
  int get from => _from;
  int get until => _until;

  /// Called from RangeSlider.onChanged with day indexes.
  void select(int from, int until) {
    if (from == _from && until == _until) return; // no change, no rebuild
    _from = from;
    _until = until;
    notifyListeners();
  }
}
```

* `RangeSlider.onChanged` fires continuously while dragging. Each call to `select` is O(1), and the `total` getter is O(1), so the chart's label updates smoothly even with years of minute-level data.
* The early return skips `notifyListeners()` when the slider reports the same day indexes again (common when the thumb moves less than one day's width).
* If the underlying data changes (a late sync adds minutes to past days), the model must rebuild `_prefix`; see the [Design Decision Lab](#21-design-decision-lab) for when that's acceptable.

---

## 14. iOS Example

EduVerse's flashcard review picks the next card at random, but cards the student finds harder should come up more often. That's **weighted random sampling**: build prefix sums of the weights, draw a random number below the total, and binary-search for the first prefix greater than it.

<!-- diagram: diagrams/13-weighted-sampling.mmd -->
```mermaid
flowchart TB
    W["Flashcard weights: 1 · 4 · 2 · 3"]
    W --> P["Prefix: 1 · 5 · 7 · 10"]
    P --> R["Random r in 0 until 10 → r = 6"]
    R --> B["First prefix #gt; 6 → index 2<br/>third card"]
```

```swift
struct WeightedPicker<Item> {
    private let items: [Item]
    private let prefix: [Int]       // prefix[i] = total weight of items 0...i

    init?(_ pairs: [(item: Item, weight: Int)]) {
        var running = 0
        var prefix: [Int] = []
        prefix.reserveCapacity(pairs.count)
        for pair in pairs {
            precondition(pair.weight >= 0, "weights must be non-negative")
            running += pair.weight
            prefix.append(running)
        }
        guard running > 0 else { return nil }
        self.items = pairs.map(\.item)
        self.prefix = prefix
    }

    /// Picks an item with probability weight / totalWeight. O(log n).
    func pick<G: RandomNumberGenerator>(using rng: inout G) -> Item {
        let r = Int.random(in: 0..<prefix[prefix.count - 1], using: &rng)
        var lo = 0
        var hi = prefix.count - 1
        while lo < hi {                       // first index with prefix > r
            let mid = lo + (hi - lo) / 2
            if prefix[mid] > r { hi = mid } else { lo = mid + 1 }
        }
        return items[lo]
    }
}

var rng = SystemRandomNumberGenerator()
if let picker = WeightedPicker([("photosynthesis", 1), ("mitosis", 4), ("osmosis", 2), ("enzymes", 3)]) {
    var counts: [String: Int] = [:]
    for _ in 0..<10_000 { counts[picker.pick(using: &rng), default: 0] += 1 }
    print(counts)   // roughly 1,000 / 4,000 / 2,000 / 3,000
}
```

* This version stores **inclusive** prefixes (`prefix[i]` includes item i), which is the natural shape for sampling. The random number `r` lands in item i's slice when `prefix[i − 1] <= r < prefix[i]`.
* A weight of 0 gives an item an empty slice, so it's never picked. The failable `init?` returns `nil` when every weight is 0, because there's nothing to pick.
* `WeightedPicker` is a struct holding two arrays. Building it is O(n); each pick is O(log n). Passing the generator `inout` makes tests deterministic with a seeded generator.
* Swift's `Int` is 64-bit and traps on overflow, so an absurd total weight crashes loudly instead of silently producing a wrong distribution.

---

## 15. React Native Example

`FlatList` can skip measuring rows if you tell it each row's size and position through `getItemLayout`. With rows of different heights, a row's offset is the **prefix sum** of the heights above it.

<!-- diagram: diagrams/12-get-item-layout.mmd -->
```mermaid
flowchart TB
    H["Row heights: 64 · 120 · 64 · 200 · 64"]
    H --> P["Offsets: 0 · 64 · 184 · 248 · 448"]
    P --> G["getItemLayout(index)<br/>length = height · offset = prefix"]
    G --> J["Jump to row 4 instantly<br/>no measuring rows 0–3"]
```

```tsx
import React, { useCallback, useMemo } from 'react';
import { FlatList, Text, View } from 'react-native';

type Row = { id: string; kind: 'header' | 'lesson' | 'quiz' };
const HEIGHT: Record<Row['kind'], number> = { header: 64, lesson: 120, quiz: 200 };

export function LessonList({ rows }: { rows: readonly Row[] }) {
  // offsets[i] = total height of rows 0 until i; built once per data change.
  const offsets = useMemo(() => {
    const out = new Float64Array(rows.length + 1);
    for (let i = 0; i < rows.length; i++) out[i + 1] = out[i] + HEIGHT[rows[i].kind];
    return out;
  }, [rows]);

  const getItemLayout = useCallback(
    (_: ArrayLike<Row> | null | undefined, index: number) => ({
      length: offsets[index + 1] - offsets[index],
      offset: offsets[index],
      index,
    }),
    [offsets],
  );

  return (
    <FlatList
      data={rows}
      keyExtractor={(r) => r.id}
      getItemLayout={getItemLayout}
      renderItem={({ item }) => {
        const style = { height: HEIGHT[item.kind] };
        return (
          <View style={style}>
            <Text>{item.kind}</Text>
          </View>
        );
      }}
    />
  );
}
```

* Without `getItemLayout`, jumping to row 5,000 with `scrollToIndex` means rendering or estimating the rows above it. With it, the offset is one array read.
* Computing the offset by summing heights inside `getItemLayout` would be O(index) per call, and `FlatList` calls it often; the prefix array makes it O(1).
* `useMemo` rebuilds the offsets only when `rows` changes; `useCallback` keeps `getItemLayout` stable so `FlatList` doesn't treat it as a new prop on every render.
* The prefix array is a `Float64Array` in the JS heap. Only the computed layout numbers are passed to the native list.
* This only works if row heights are truly known in advance. If text wraps to an unknown number of lines, the real height differs from the table, and the list will jump; measure or fix the heights first.

---

## 16. FinTech Example

### Running Balances and Window Totals

A merchant's balance after each transaction is the prefix sum of signed amounts (credits positive, refunds and payouts negative). With the prefix array:

* **Balance after transaction i:** `prefix[i + 1]`, one lookup.
* **Net change between transactions l and r:** `prefix[r] − prefix[l]`, one subtraction.
* **"Did any 24-hour window exceed ₹50,000 in refunds?"** Prefix sums of refunds per minute, then compare `prefix[t + 1440] − prefix[t]` for each t: O(n) for all windows.

### Zero-Net Runs

A run of consecutive transactions that nets to exactly zero (payments followed by matching refunds) can indicate testing of stolen cards, refund abuse, or a merchant integration bug. `countRunsWithSum(amounts, 0)` from the Kotlin example counts them in one pass, and the variant that stores first indexes finds the longest. Because refunds are negative, a sliding window can't do this; prefix sums can.

### Active Mandates per Day

Recurring payment mandates (subscriptions, EMIs) each run from a start date to an end date. "How many mandates are active on each day of the year?" is a difference array: `diff[start] += 1`, `diff[end] -= 1` for each mandate, then one prefix pass. For a million mandates over 365 days, that's about a million O(1) updates plus 365 additions, instead of adding 1 to every active day of every mandate.

### Integer Money

Every one of these uses `Long` paise. A `Double` prefix of rupees makes `prefix[r] − prefix[l]` slightly wrong for large totals, and for money "slightly wrong" means a reconciliation mismatch.

---

## 17. EdTech Example

| EduVerse situation | Prefix technique |
| ------------------ | ---------------- |
| Total study minutes for any date range | 1D prefix sums |
| Attendance percentage over any span of school days | Prefix sums of 1 (present) / 0 (absent) |
| Peak number of simultaneous live classes | Difference array over minutes of the day |
| Lessons that fit in free storage, in order | Prefix sums of sizes + binary search ([Binary Search](../01-binary-search/README.md#17-edtech-example)) |
| Heatmap of where students tap on a quiz screen | 2D summed-area table for any rectangle |

**Peak concurrency.** Six live-class bookings: 9–11, 10–12, 10–11, 13–15, 14–17 and 14–16 (start inclusive, end exclusive). The difference array marks +1 at each start and −1 at each end. Prefix-summing it gives the number of classes running in each hour: 1 at 9:00, **3 at 10:00**, 1 at 11:00, 0 at 12:00, 1 at 13:00, **3 at 14:00**, 2 at 15:00, 1 at 16:00. The peak is 3, which tells the platform how many concurrent streams to provision.

**Attendance.** Store 1 for present and 0 for absent per school day. The prefix sums give "days present between any two dates" by subtraction, so a parent app can show the percentage for this week, this month or this term without re-counting.

---

## 18. AI Example

### Chunking Documents by Token Count

EduVerse's AI tutor answers questions from course notes using **retrieval-augmented generation**: the notes are split into chunks of at most, say, 500 tokens, embedded, and searched. Chunks should end at paragraph boundaries. With prefix sums of paragraph token counts, each chunk boundary is a binary search: the last prefix that's at most `start + 500`.

<!-- diagram: diagrams/15-token-chunks.mmd -->
```mermaid
flowchart TB
    T["Paragraph tokens: 120 · 80 · 200 · 150 · 90 · 300 …"]
    T --> P["Prefix: 0 · 120 · 200 · 400 · 550 · 640 · 940 …"]
    P --> B["Chunk end = last prefix ≤ start + 500"]
    B --> C["Chunks of 400 · 240 · 400 · 220 tokens"]
```

For paragraphs of 120, 80, 200, 150, 90, 300, 60, 40 and 220 tokens, the prefix sums are `0, 120, 200, 400, 550, 640, 940, 1000, 1040, 1260`, and the chunks come out at **400, 240, 400 and 220** tokens. Building the prefix array is O(n); finding each boundary is O(log n).

> **Note:** A single paragraph larger than the limit can't fit in any chunk; real chunkers split such paragraphs further, by sentence.

### Integral Images

The Viola–Jones face detector made **integral images** (2D prefix sums) famous: it evaluates many rectangle-based features per image window, and each rectangle sum costs four lookups instead of summing every pixel. Modern on-device face detection mostly uses neural networks, but integral images remain a standard trick for box blurs, adaptive thresholding in document scanning, and other image filters where many rectangle sums are needed.

### Cumulative Probabilities

Sampling the next token from a language model's probabilities uses the same prefix-sum-plus-binary-search pattern as the iOS flashcard picker ([Binary Search](../01-binary-search/README.md#18-ai-example)).

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing an analytics chart with a draggable date range, you would precompute prefix sums of daily totals so every drag event is answered in constant time. |
| **Stripe** | If designing a merchant balance view, you would compute running balances as prefix sums of signed amounts in integer minor units, with a deterministic order for ties. |
| **Razorpay** | If designing a refund-abuse signal, you would count stretches of transactions that net to zero using prefix sums and a hash map, since refunds make the values negative. |
| **Juspay** | If designing capacity planning for concurrent payment sessions, you would build a difference array of session starts and ends to find peak concurrency per minute. |
| **Nimbbl** | If designing a checkout report with arbitrary date filters, you would store daily prefix totals so each filter change needs two lookups instead of a scan. |
| **Physics Wallah** | If designing live-class scheduling, you would use a difference array over the day's minutes to find the peak number of simultaneous streams. |
| **Teachmint** | If designing attendance reports for parents, you would keep prefix counts of present days so any date range's percentage is one subtraction. |

---

## 20. Architecture Insight

A prefix sum is the simplest example of a recurring architectural trade: **pay once at write time, save on every read**.

<!-- diagram: diagrams/16-precompute-tradeoff.mmd -->
```mermaid
flowchart TB
    Q{"Many queries,<br/>few changes?"}
    Q -->|"yes"| P["Prefix array"]
    Q -->|"many changes too"| F["Fenwick or segment tree"]
    Q -->|"one query"| L["Just loop over the range"]
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Read cost vs write cost | Prefix array: O(1) reads, O(n) updates | Raw data: O(1) updates, O(range) reads |
| Exact vs fast updates | Rebuild the prefix array on change | Fenwick / segment tree: O(log n) for both |
| Client vs server | Compute prefixes on the device for interactive charts | Precompute daily rollups on the server |
| Memory vs speed | Keep the prefix array alongside the data | Recompute ranges on demand for small data |

How experienced teams apply this:

* **Precompute rollups where data is written**: daily totals and running balances are cheaper to maintain at write time than to recompute on every dashboard view.
* **Match the structure to the update rate**: prefix arrays for read-mostly data, Fenwick trees when updates and queries are both frequent.
* **Use integer units and `Long`** for every cumulative total, and test with realistic maximums.
* **Recognize the disguises**: "count runs with sum k", "peak overlap", "offset of item i" and "weighted random choice" are all prefix sums.

Experienced engineers ask:

> "Will this be read far more often than it's written — and can I precompute the answer to every range at once?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's merchant app shows two years of daily settlement totals (730 days) with a draggable range selector. Every drag event needs the total for the selected range. Occasionally (a few times a day), a late settlement correction changes the total for a past day.

**Should the team:**

* **Option A** — Keep a prefix array and rebuild it from the changed day onwards whenever a correction arrives?
* **Option B** — Use a Fenwick tree (binary indexed tree), which supports O(log n) updates and O(log n) range queries?

<!-- diagram: diagrams/17-dashboard-decision.mmd -->
```mermaid
flowchart TB
    S["730 daily totals<br/>range queries on every drag<br/>a few late corrections per day"] --> D{"Structure?"}
    D -->|"Option A"| A["Prefix array<br/>rebuild on correction"]
    D -->|"Option B"| B["Fenwick tree"]
    A --> AR["Query O(1)<br/>rebuild 730 additions, rarely"]
    B --> BR["Query and update O(log n)<br/>more code to get right"]
```

**Discussion:** Option B is the textbook answer for "range queries plus updates", and it scales: if there were millions of positions updated thousands of times a second, rebuilding a prefix array would be hopeless, and a Fenwick tree would handle it easily.

But the numbers here are small and lopsided. Queries happen dozens of times a second during a drag; corrections happen a few times a day. A rebuild touches at most 730 entries, which is microseconds of work, a few times a day. Option A answers every query with two reads and a subtraction, and it's the kind of code every engineer on the team can read and test. A Fenwick tree's index arithmetic (`i and -i`) is compact but easy to get subtly wrong, and its O(log n) queries buy nothing at this scale.

Production teams choose **Option A**. The decision rule: count reads and writes, and multiply by the cost of each. When writes are rare, or n is small, the prefix array wins on simplicity. Reach for a Fenwick or segment tree when updates are frequent **and** n is large enough that an O(n) rebuild shows up in a profile.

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

* A prefix sum array holds running totals: `prefix[0] = 0`, `prefix[i + 1] = prefix[i] + a[i]`.
* Any range sum is `prefix[r] − prefix[l]`: O(1) per query after an O(n) build (measured ~1,000× faster than re-adding ranges for 10,000 queries).
* Prefix sums plus a hash map count or find runs with sum k in O(n), and unlike sliding windows they handle negative values.
* Difference arrays turn range updates into two O(1) point updates; one prefix pass reads the result.
* 2D summed-area tables (integral images) give any rectangle sum in four lookups.
* Updates cost O(n) for a prefix array; use a Fenwick or segment tree only when updates are frequent and n is large.
* Running totals need wide integer types (`Long` paise) and integer units to avoid overflow and floating-point cancellation.

**Next chapters:** [Fast & Slow Pointer](../06-fast-slow-pointer/README.md) · [Sliding Window](../03-sliding-window/README.md) · [Binary Search](../01-binary-search/README.md)

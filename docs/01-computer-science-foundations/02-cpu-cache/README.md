# Chapter 2 – CPU Cache

> **Volume 1 – Computer Science Foundations**
>
> *"RAM is fast. Cache is faster. Your data layout decides which one you get."*

---

## 1. Introduction

The EduVerse team ships a new "Class Insights" screen. It computes the average attendance of 100,000 students in a district so a principal can compare schools.

Two engineers write the same loop.

```kotlin
// Engineer A
val total = students.sumOf { it.attendance.toDouble() }   // List<Student>

// Engineer B
val total = attendance.sum()                              // FloatArray
```

Both loops visit every student once. Both are **O(n)**. On a mid-range phone, Engineer B's version runs several times faster.

Nothing about the algorithm changed. What changed is **where the data sits in memory** — and how well that layout uses the **CPU cache**.

In [Chapter 1](../01-memory-fundamentals/README.md) we treated RAM access as O(1) and noted that this is a simplification. This chapter explains what really happens: the CPU almost never talks to RAM directly. It talks to small, very fast caches, and RAM is only consulted on a **cache miss**.

Understanding caches explains:

* Why arrays usually beat linked lists in practice, even when Big-O says they are equal.
* Why "the same algorithm" can run 5–50× faster after a data layout change.
* Why some multithreaded counters get *slower* as you add threads.
* Why on-device AI speed is limited by memory bandwidth, not arithmetic.

<!-- diagram: diagrams/01-memory-wall.mmd -->
```mermaid
flowchart TB
    CPU["CPU core at ~3 GHz<br/>one cycle ≈ 0.33 ns"]
    RAM["RAM access ≈ 100 ns<br/>≈ 300 cycles of waiting"]
    Cache["Cache hit ≈ 1–10 ns<br/>≈ 4–40 cycles"]

    CPU -->|"without a cache"| RAM
    CPU -->|"with a cache"| Cache
    Cache -->|"only on a miss"| RAM
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain why CPU caches exist and why they work (locality of reference).
* Describe the cache hierarchy — L1, L2, L3, and system-level cache — and the rough cost of each level.
* Explain cache lines, hits, misses, set-associativity, and eviction.
* Split an address into tag, set index, and offset.
* Predict which data layouts and loop orders are cache-friendly.
* Recognize false sharing in multithreaded code and fix it.
* Apply cache thinking to Android, Flutter, iOS, React Native, payments, EdTech, and on-device AI.

---

## 2. Why Was the CPU Cache Invented?

### The Memory Wall

From the 1980s onward, processor speed improved far faster than RAM latency. CPUs got dramatically faster every year; DRAM got bigger and cheaper, but the time to fetch one value barely improved.

Today a phone CPU core runs at around 3 GHz, so one clock cycle lasts about 0.33 ns. A RAM access takes roughly 100 ns. That is about **300 cycles** in which the core could have done useful work.

This gap is called the **memory wall**. Without something in between, a modern CPU would spend most of its time waiting for RAM.

### Why Not Make RAM Faster?

Two kinds of memory chips exist:

| Type | How a bit is stored | Speed | Density and cost |
| ---- | ------------------- | ----- | ---------------- |
| **DRAM** (main memory) | 1 transistor + 1 capacitor; must be refreshed constantly | Slower (~100 ns from the CPU) | Dense and cheap — gigabytes per chip |
| **SRAM** (caches) | ~6 transistors, holds its value while powered | Very fast (~1 ns) | Large and expensive — megabytes at most |

Building gigabytes of SRAM would be too big, too power-hungry, and too expensive for a phone. Instead, computers put a **small amount of SRAM** right next to the CPU and keep the data that is most likely to be needed there.

The first commercial computer with a cache, the IBM System/360 Model 85, shipped in 1968. Every phone CPU today has several levels of it.

### Why a Small Cache Works: Locality

A cache that holds a tiny fraction of RAM only helps if programs keep needing the *same small set* of data. They do. This is called **locality of reference**, and it has two forms:

| Locality | Meaning | Mobile example |
| -------- | ------- | -------------- |
| **Temporal** | Data used recently is likely to be used again soon | The current student object, a loop counter, the merchant config |
| **Spatial** | Data near recently used data is likely to be used soon | The next element of an array, the next field of an object |

Caches exploit both: they **keep recently used data** (temporal) and **load data in blocks** called cache lines, so neighbors arrive for free (spatial).

<!-- diagram: diagrams/03-locality.mmd -->
```mermaid
flowchart TB
    subgraph Temporal["Temporal locality"]
        direction TB
        T1["Used it recently"] --> T2["Likely to use it again soon"]
        T2 --> T3["e.g. loop counter,<br/>current student, config"]
    end

    subgraph Spatial["Spatial locality"]
        direction TB
        S1["Used this address"] --> S2["Likely to use the next one"]
        S2 --> S3["e.g. next array element,<br/>next field of an object"]
    end

    Temporal --> Keep["Cache keeps recent lines"]
    Spatial --> Line["Cache loads whole 64-byte lines"]
```

> **Clarification:** The cache is managed entirely by hardware. Your code never says "put this in the cache". You influence the cache only indirectly — through how you lay out data and in what order you access it.

---

## 3. Problem Statement

> **How can software keep the CPU busy instead of waiting for RAM?**

### EduVerse

The live quiz leaderboard ranks 50,000 students while scores change every second. The district dashboard aggregates attendance across 100,000 students. On entry-level phones with small caches, the same Kotlin code is either smooth or janky depending on whether the data is laid out contiguously.

### PayFlow

The PayFlow SDK runs a set of fraud rules against every transaction before it is submitted, and looks up card BIN ranges to route payments. These checks run on the checkout's critical path. Every cache miss adds latency the customer can feel.

### Engineering Challenge

| Application     | Where cache behavior matters |
| --------------- | ---------------------------- |
| Messaging App   | Scrolling long conversation lists; search over message indexes |
| Video Streaming | Decoding and post-processing frames; subtitle lookup |
| FinTech App     | Fraud rule evaluation, BIN lookup tables, concurrent counters |
| EdTech App      | Leaderboards, attendance analytics, quiz scoring |
| AI Assistant    | Matrix multiplication during inference; reading model weights |

Engineers must decide:

* How should hot data be laid out so each cache line is fully used?
* In what order should loops visit data?
* Which fields belong together, and which should be moved out of the hot path?
* How do threads avoid fighting over the same cache line?

---

## 4. Internal Working

### The Cache Hierarchy

A phone CPU has several levels of cache. Each level is larger and slower than the one before it.

| Level | Typical size | Approximate latency | Shared by |
| ----- | ------------ | ------------------: | --------- |
| L1 instruction + L1 data | 32–128 KB each | ~4 cycles | One core |
| L2 | 256 KB–16 MB | ~12–20 cycles | One core or a cluster of cores |
| L3 / cluster cache | 2–16 MB | ~30–60 cycles | All CPU cores |
| System-level cache (SLC) | several MB | ~50–80 cycles | CPU, GPU, NPU, display |
| RAM (LPDDR) | 4–16 GB | ~200–300 cycles | Everything |

> **Note:** Numbers vary widely between chips (Qualcomm Snapdragon, Google Tensor, Samsung Exynos, MediaTek Dimensity, Apple A-series). Treat them as orders of magnitude. Apple's chips, for example, use very large shared L2 caches instead of a classic L3.

L1 is split into an **instruction cache** (the code being run) and a **data cache** (the values being used). Instruction cache misses matter for app startup, where a lot of code runs exactly once.

<!-- diagram: diagrams/02-cache-hierarchy.mmd -->
```mermaid
flowchart TB
    Core["CPU core<br/>registers"]
    L1["L1 cache · per core<br/>32–128 KB · ~4 cycles<br/>separate instruction and data"]
    L2["L2 cache · per core or cluster<br/>256 KB–16 MB · ~12–20 cycles"]
    L3["L3 / system-level cache · shared<br/>several MB · ~30–60 cycles<br/>shared with GPU and NPU on phones"]
    RAM["RAM · LPDDR<br/>GBs · ~200–300 cycles"]

    Core --> L1 -->|"miss"| L2 -->|"miss"| L3 -->|"miss"| RAM
```

### Cache Lines

Caches never move single bytes. They move fixed-size blocks called **cache lines** — **64 bytes** on most ARM and x86 cores, and **128 bytes** on recent Apple cores.

When you read one `Int` (4 bytes), the hardware fetches the whole 64-byte line that contains it. The other 60 bytes come along for free. If your next read is in that line, it is a **cache hit**.

This is spatial locality made physical: **neighbors are free; strangers are expensive**.

### What Happens on a Load

When the CPU needs a value:

1. **Check L1.** If the line is there (a hit), the value arrives in about 4 cycles.
2. **On an L1 miss, check L2,** then L3 and the system-level cache.
3. **On a miss everywhere, fetch the line from RAM** (hundreds of cycles).
4. **Fill the line into the faster levels** on the way back, so the next access is a hit.
5. If the target set is full, **evict** an existing line to make room.

<!-- diagram: diagrams/04-cache-lookup.mmd -->
```mermaid
sequenceDiagram
    participant CPU as CPU
    participant L1 as L1
    participant L2 as L2
    participant Far as L3 / RAM

    CPU->>L1: load A
    alt L1 hit
        L1-->>CPU: ~4 cycles
    else L1 miss
        L1->>L2: line?
        alt L2 hit
            L2-->>L1: line
        else L2 miss
            L2->>Far: line?
            Far-->>L2: 64-byte line
            L2-->>L1: line
        end
        L1-->>CPU: value
    end
```

### The Hardware Prefetcher

Modern CPUs watch your access pattern. If you read line 100, then 101, then 102, the **prefetcher** starts fetching 103, 104, … before you ask. Sequential and constant-stride loops therefore often see almost no miss latency at all.

Prefetchers cannot predict **pointer chasing** — following a reference to an object whose address is only known once the reference is loaded. Linked lists, trees of objects, and lists of boxed values defeat them.

### Writes: Write-Back Caches

When the CPU writes a value, most caches use a **write-back** policy:

1. If the line is not in the cache, fetch it first (**write-allocate**).
2. Update the line in the cache and mark it **dirty**.
3. Write the line back to RAM only when it is evicted.

This turns many writes to the same line into a single RAM write later.

<!-- diagram: diagrams/11-write-back.mmd -->
```mermaid
flowchart TB
    W["CPU writes score = 92"] --> InCache{"Line in L1?"}
    InCache -->|"no"| Fetch["Fetch line first<br/>write-allocate"]
    Fetch --> Update
    InCache -->|"yes"| Update["Update line in cache<br/>mark dirty"]
    Update --> Later["Later: line evicted"]
    Later --> WB["Dirty line written back to RAM"]
```

### Multiple Cores: Cache Coherence

Each core has its own L1 (and often L2). If two cores cache the same line and one writes to it, the other copy becomes stale. A **cache coherence protocol** (variants of **MESI** — Modified, Exclusive, Shared, Invalid) fixes this: before a core writes a line, every other core's copy is invalidated.

Coherence keeps data correct, but it has a cost. A line that two cores keep writing must bounce back and forth between them. We'll see why that matters in [§16](#16-fintech-example) (false sharing).

> **Simplified model:** Coherence ensures all cores eventually agree on a single cache line. It does **not** make multithreaded code correct on its own — ordering and atomicity are covered in [Ch. 07 – Concurrency Basics](../07-concurrency-basics/README.md).

---

## 5. Cache Representation

### Inside a Cache Line Entry

Each slot in the cache stores more than data:

| Field | Meaning |
| ----- | ------- |
| Valid bit | Does this slot hold real data? |
| Dirty bit | Has the line been modified since it was loaded? (write-back) |
| Tag | Which memory block this line came from |
| Data | The 64 bytes themselves |
| Replacement state | Bits used to pick a victim when the set is full (approximate LRU) |

### Set-Associative Caches

A cache cannot search every slot on every access — that would be too slow. Instead it is divided into **sets**. Each memory address maps to exactly **one set**, and can live in any of that set's **ways** (slots).

* **Direct-mapped** (1 way): each address has exactly one possible slot. Simple, but two hot addresses that map to the same slot keep evicting each other.
* **N-way set-associative**: each address can go in any of N slots of its set. L1 caches are commonly 4- to 8-way, and larger caches use even more ways.
* **Fully associative**: any address can go anywhere. Used only for very small structures such as the TLB.

<!-- diagram: diagrams/06-set-associative.mmd -->
```mermaid
flowchart TB
    Req["Address → set 40, tag 7"]

    subgraph Set40["Set 40 — 8 ways"]
        direction LR
        W0["way 0<br/>tag 3"]
        W1["way 1<br/>tag 7 ✓"]
        W2["way 2<br/>tag 12"]
        W3["…"]
        W7["way 7<br/>tag 9"]
    end

    Req --> Set40
    Set40 --> Hit{"Tag found?"}
    Hit -->|"yes"| H["Hit — read data"]
    Hit -->|"no"| M["Miss — evict least<br/>recently used way, fetch line"]
```

### Splitting an Address

Consider a **32 KB, 8-way L1 cache with 64-byte lines**:

```
Lines         = 32 KB ÷ 64 B   = 512 lines
Sets          = 512 ÷ 8 ways   = 64 sets
Offset bits   = log2(64 bytes) = 6   → which byte within the line
Index bits    = log2(64 sets)  = 6   → which set to search
Tag           = remaining high bits  → which block of memory
```

Take the physical address `0x7A10` (31,248 in decimal):

```
Offset = 31,248 mod 64            = 16
Index  = (31,248 ÷ 64) mod 64     = 488 mod 64 = 40
Tag    = 31,248 ÷ 4,096           = 7
```

The cache looks only in **set 40**, compares the tag `7` against its 8 ways, and on a hit returns byte 16 of the matching line.

<!-- diagram: diagrams/05-address-breakdown.mmd -->
```mermaid
flowchart TB
    Addr["Physical address 0x7A10 = 31,248<br/>high bits → low bits"]

    subgraph Split["32 KB · 8-way · 64-byte lines → 64 sets"]
        direction LR
        Tag["Tag<br/>address ÷ 4096<br/>= 7"]
        Index["Set index<br/>6 bits<br/>= 40"]
        Offset["Byte offset<br/>6 bits<br/>= 16"]
    end

    Addr --> Split
    Tag -->|"compare with each way"| Set["Set 40 · 8 ways"]
    Index -->|"which set to search"| Set
    Offset -->|"which byte in the line"| Byte["Byte 16 of the line"]
```

> **Note:** Real L1 caches are usually indexed with virtual-address bits and tagged with physical addresses, so the TLB lookup from [Chapter 1](../01-memory-fundamentals/README.md#reading-data-from-memory) and the cache lookup can happen in parallel.

### How Your Data Maps to Lines

The same numbers can occupy very different numbers of cache lines.

```kotlin
val marks = IntArray(1_000)          // 4,000 bytes of values, side by side → ~63 cache lines
val boxed: List<Int> = marks.toList() // 1,000 references + up to 1,000 separate Integer objects
```

* `IntArray` stores the values themselves, contiguously: **16 marks per 64-byte line**.
* `List<Int>` stores **references** to `Integer` objects. Each `Integer` lives somewhere on the heap with its own object header. Reading the list means loading a reference, then following it to another line — often a different line for every element.

<!-- diagram: diagrams/08-intarray-vs-boxed-list.mmd -->
```mermaid
flowchart TB
    subgraph Prim["IntArray — values inline"]
        direction LR
        P0["95"] --- P1["88"] --- P2["72"] --- P3["91"]
    end

    subgraph Boxed["List#lt;Int#gt; — references"]
        direction LR
        R0["ref"] --- R1["ref"] --- R2["ref"] --- R3["ref"]
    end

    R0 --> O0["Integer 95<br/>somewhere on heap"]
    R1 --> O1["Integer 88<br/>somewhere else"]
    R2 --> O2["Integer 72<br/>another line"]

    Prim -.- G["16 values per cache line"]
    O1 -.- B["one extra miss per element<br/>pointer chasing"]
```

> **Note:** The JVM and ART cache `Integer` objects for small values (−128 to 127), and a freshly allocated list may happen to place its objects near each other. After garbage collection, sorting, and real-world mutation, boxed elements are usually scattered.

---

## 6. Step-by-Step Execution

Let's trace a simple sum over 1 million student marks stored in an `IntArray`.

```kotlin
fun totalMarks(marks: IntArray): Long {
    var total = 0L
    for (i in marks.indices) {
        total += marks[i]
    }
    return total
}
```

**Step 1:** `total` and `i` live in CPU registers. They never touch the cache at all.

**Step 2:** The first read, `marks[0]`, misses in every cache level. The CPU fetches the 64-byte line containing `marks[0]` through `marks[15]` from RAM — roughly 300 cycles.

**Step 3:** `marks[1]` through `marks[15]` are **hits** in L1 — about 4 cycles each.

**Step 4:** `marks[16]` needs the next line. After a few sequential lines, the **prefetcher** recognizes the pattern and starts fetching lines ahead of the loop.

**Step 5:** From here on, most lines are already on their way when the loop reaches them. The loop runs at close to the speed of L1, limited mainly by memory bandwidth.

**Step 6:** The loop finishes after touching 62,500 cache lines (4 MB ÷ 64 B). Only a handful of those caused a full-latency stall.

<!-- diagram: diagrams/07-cache-line-fill.mmd -->
```mermaid
flowchart TB
    Miss["Read marks[0]<br/>miss — fetch line"]

    subgraph Line["One 64-byte cache line = 16 Ints"]
        direction LR
        E0["[0]"]
        E1["[1]"]
        E2["[2]"]
        Dots["…"]
        E15["[15]"]
    end

    Miss --> Line
    Line --> Hits["marks[1] … marks[15]<br/>15 hits, no RAM access"]
    Hits --> Next["marks[16] → next line<br/>often prefetched already"]
```

### Now Change Only the Loop Order

EduVerse stores attendance for 2,000 students × 365 days as `Array<IntArray>` — one contiguous `IntArray` per student.

```kotlin
// Row by row: grid[student][day] with day changing fastest
for (s in 0 until students) for (d in 0 until days) total += grid[s][d]

// Column by column: student changing fastest
for (d in 0 until days) for (s in 0 until students) total += grid[s][d]
```

* **Row by row** walks consecutive addresses inside each row. ~15 of every 16 reads hit, and the prefetcher helps.
* **Column by column** jumps to a different row on every read. Each row is a separate array, so almost every read touches a new cache line. By the time the loop comes back for the next day, those lines have often been evicted.

Same data. Same O(students × days). On real devices the column-order loop can be several times slower.

<!-- diagram: diagrams/09-row-vs-column.mmd -->
```mermaid
flowchart TB
    Grid["Attendance grid<br/>Array#lt;IntArray#gt; · each row contiguous"]

    Grid --> Row["Row by row<br/>grid[s][0], grid[s][1], …"]
    Grid --> Col["Column by column<br/>grid[0][d], grid[1][d], …"]

    Row --> RowR["Consecutive addresses<br/>~15 of 16 reads hit<br/>prefetcher helps"]
    Col --> ColR["Each read in a different row<br/>new cache line almost every time"]

    RowR --> Same["Both O(rows × days)"]
    ColR --> Same
```

---

## 7. Time Complexity

Big-O counts **how many steps** an algorithm takes as input grows. Caches change **how long each step takes**. Big-O stays the same; the constant factor can change by an order of magnitude.

### Average Memory Access Time

The standard way to reason about this is **AMAT** (Average Memory Access Time):

```
AMAT = hit time + miss rate × miss penalty
```

Illustrative numbers — L1 hit 4 cycles, miss penalty ~200 cycles to RAM:

| Access pattern | Miss rate | AMAT | Relative cost |
| -------------- | --------: | ---: | ------------: |
| Sequential `IntArray` (1 miss per 16 Ints) | 6.25% | 4 + 0.0625 × 200 = **16.5 cycles** | 1× |
| Sequential with prefetching | ~0% effective | **~4–6 cycles** | ~0.3× |
| Random access / pointer chasing | ~100% | 4 + 1.0 × 200 = **204 cycles** | ~12× |

> **Real hardware caveat:** Out-of-order CPUs can overlap several misses at once, and multi-level caches make the real formula recursive. These numbers show the *shape* of the effect, not exact timings. Always measure on target devices.

### Complexity Reference

| Operation | Big-O | Cache behavior | Why |
| --------- | ----: | -------------- | --- |
| Sum an `IntArray` | O(n) | Excellent | Sequential; 16 values per line; prefetched |
| Sum a `List<Int>` | O(n) | Poor | One extra pointer dereference per element |
| Traverse a linked list | O(n) | Poor | Each node is a separate allocation; prefetcher cannot follow |
| Binary search a sorted `IntArray` | O(log n) | Fair | Early probes are far apart; the last few share lines |
| `HashMap` lookup | O(1) average | One or more misses | Bucket array → entry object → key object |
| Row-order 2D traversal | O(r × c) | Excellent | Consecutive addresses |
| Column-order 2D traversal | O(r × c) | Poor | Stride equals row length; new line per read |

### Worst Case: When the Working Set Doesn't Fit

The **working set** is the data a loop actively touches. If it fits in L1 or L2, nearly every access hits. Once it grows past a cache level, performance drops in steps — a **performance cliff** — as accesses fall through to the next, slower level.

This is why the same algorithm can scale smoothly up to a certain input size and then suddenly slow down.

---

## 8. Space Complexity

Caches are tiny compared to RAM. Using them well is a **space** problem: the fewer bytes your hot data takes, the more of it fits in each line and in each cache level.

### Example

The EduVerse insights screen needs average attendance across 100,000 students.

**Approach 1 — List of objects (array of structures):**

```kotlin
data class Student(
    val id: Int,
    val name: String,
    val photoUrl: String,
    val attendance: Float,
    val grade: Int,
)

fun average(students: List<Student>): Double =
    students.sumOf { it.attendance.toDouble() } / students.size
```

Every element is a reference to a `Student` object with a header, several fields, and references to `String` objects. The loop needs 4 bytes (`attendance`) per student but drags in whole objects, scattered across the heap.

**Approach 2 — Structure of arrays:**

```kotlin
class StudentTable(size: Int) {
    val ids = IntArray(size)
    val attendance = FloatArray(size)   // 16 values per 64-byte line
    val names = arrayOfNulls<String>(size)
}

fun average(table: StudentTable): Double =
    table.attendance.sumOf { it.toDouble() } / table.attendance.size
```

The loop reads one compact, contiguous `FloatArray`: 100,000 × 4 bytes = 400 KB, read in order. It can fit in a large L2 and is perfect for the prefetcher.

<!-- diagram: diagrams/10-aos-vs-soa.mmd -->
```mermaid
flowchart TB
    subgraph AoS["List#lt;Student#gt; — array of objects"]
        direction LR
        A0["id · name · photo<br/>attendance · grade"] --- A1["id · name · photo<br/>attendance · grade"]
    end
    AoS --> AoSR["Average attendance: loads whole objects<br/>most bytes unused"]

    AoSR ~~~ SoA

    subgraph SoA["Structure of arrays"]
        direction LR
        F1["attendance<br/>FloatArray"] --- F2["ids<br/>IntArray"] --- F3["names<br/>Array#lt;String#gt;"]
    end
    SoA --> SoAR["Average attendance: reads only attendance<br/>16 values per line"]
```

| Layout | Bytes touched per student | Cache lines per 100,000 students |
| ------ | ------------------------: | -------------------------------: |
| `FloatArray` (SoA) | 4 | ~6,250 |
| `List<Student>` (AoS) | 4-byte reference + a whole object (often 32+ bytes), in a different place | tens of thousands, scattered |

> **Note:** Structure of arrays is a tool, not a rule. Most app code should use clear domain objects. Reach for compact arrays in **measured hot paths**: large aggregations, per-frame work, and inner loops.

### Why Caches Matter More on Mobile

* **Efficiency cores have smaller caches.** Background work and many low-end phones run mostly on efficiency cores.
* **The system-level cache is shared** with the GPU, NPU, camera, and display. Your app does not get it to itself.
* **RAM access costs energy.** A DRAM access costs on the order of 100× the energy of an L1 hit (approximate). Cache-friendly code is also battery-friendly and runs cooler, which delays thermal throttling.

<!-- diagram: diagrams/13-mobile-soc-caches.mmd -->
```mermaid
flowchart TB
    subgraph CPU["CPU clusters"]
        direction LR
        Big["Performance cores<br/>large L1 + L2"]
        Little["Efficiency cores<br/>small L1 + L2"]
    end

    L3["Shared L3 / cluster cache"]
    SLC["System-level cache<br/>shared with GPU, NPU, display"]
    RAM["LPDDR RAM"]

    Big --> L3
    Little --> L3
    L3 --> SLC
    GPU["GPU"] --> SLC
    NPU["NPU"] --> SLC
    SLC --> RAM
```

---

## 9. Advantages and Risks

**Benefits of cache-aware design:**

* Large speedups on hot loops without changing the algorithm.
* Smoother scrolling and animation: per-frame work finishes within the frame budget (16.7 ms at 60 Hz, 8.3 ms at 120 Hz).
* Lower battery use and less heat, because RAM traffic drops.
* Better scaling on low-end devices with small caches.
* A clear explanation for "why is this O(n) code slow?" in interviews and design reviews.

**Risks:**

* **Premature optimization** — rewriting clear code into parallel arrays without measuring. Most code is not cache-bound.
* **Pointer-heavy data in hot paths** — lists of boxed values, linked lists, and deep object graphs.
* **Wrong traversal order** — column-order loops over row-major data.
* **False sharing** — threads writing independent variables that share a cache line.
* **Micro-benchmarks that lie** — tests whose data already fits in cache, or that the JIT optimizes away, show speedups that never happen in production.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Sums primitive values stored contiguously — 16 Ints per 64-byte cache line. */
fun sumPrimitive(values: IntArray): Long {
    var total = 0L
    for (v in values) total += v
    return total
}

/** Same algorithm over boxed Integers — each element is a reference to a separate heap object. */
fun sumBoxed(values: List<Int>): Long {
    var total = 0L
    for (v in values) total += v    // load reference, then load the Integer it points to
    return total
}

/** Visits a 2D grid along each row, matching how Array<IntArray> is laid out in memory. */
fun sumRowMajor(grid: Array<IntArray>): Long {
    var total = 0L
    for (row in grid) {
        for (v in row) total += v
    }
    return total
}
```

What happens internally:

* `sumPrimitive` walks one contiguous block. After the first few misses, the prefetcher keeps lines arriving ahead of the loop.
* `sumBoxed` does the same number of iterations, but each one loads a reference and then follows it to an `Integer` object. Those objects can be anywhere on the heap, so the prefetcher cannot help.
* `sumRowMajor` uses each row's cache lines completely before moving on.

> **Note:** Measure with **Jetpack Microbenchmark** on a real device, not a desktop JVM and not a debug build. The JIT and ART's ahead-of-time compiler can change results dramatically.

---

## 11. Dart Example

```dart
import 'dart:typed_data';

/// Scores as raw 32-bit floats, stored contiguously.
double averageTyped(Float32List scores) {
  var total = 0.0;
  for (var i = 0; i < scores.length; i++) {
    total += scores[i];
  }
  return total / scores.length;
}

/// Same loop over a growable List<double>.
double averageList(List<double> scores) {
  var total = 0.0;
  for (final s in scores) {
    total += s;
  }
  return total / scores.length;
}
```

Dart has the same layout split:

* **`dart:typed_data` lists** (`Int32List`, `Float32List`, `Float64List`, `Uint8List`) store raw numbers contiguously — the Dart equivalent of `IntArray` / `FloatArray`.
* A **`List<int>` of small integers** stores them as tagged values directly in the list (the "Smi" representation from [Chapter 1](../01-memory-fundamentals/README.md#11-dart-example)), so it is still reasonably compact.
* A **`List<double>`** stores references to boxed `double` objects in the general case. Each element can be a pointer to a separate heap object — the same pointer chasing as `List<Int>` in Kotlin.

For large numeric data — chart points, audio samples, image pixels — prefer typed lists.

---

## 12. Android Example

**Lists and per-frame work.** In a `RecyclerView` or `LazyColumn`, binding a row should only read data that is already prepared. Doing aggregation or sorting over large lists of objects inside `onBindViewHolder` or a composable means cache-unfriendly work on the main thread, inside the frame budget.

```kotlin
class InsightsViewModel(private val repo: StudentRepository) : ViewModel() {

    private val _summary = MutableStateFlow<ClassSummary?>(null)
    val summary: StateFlow<ClassSummary?> = _summary.asStateFlow()

    fun load() {
        viewModelScope.launch(Dispatchers.Default) {           // off the main thread
            val table = repo.loadAttendanceTable()             // FloatArray-backed table
            _summary.value = ClassSummary(
                average = table.attendance.average(),          // one contiguous pass
                below75 = table.attendance.count { it < 75f },
            )
        }
    }
}
```

**Bitmaps.** Image processing (blurs, filters, color transforms) should walk pixels row by row, matching the bitmap's memory layout. Work on an `IntArray` from `Bitmap.getPixels()`, or better, use GPU-accelerated APIs such as `RenderEffect`.

**Startup and the instruction cache.** Cold start runs a large amount of code once, so instruction-cache and page misses dominate. **Baseline Profiles** and **startup profiles** let ART precompile hot code and let the build tooling lay out startup classes together in the DEX file, improving code locality.

**Tools:** Jetpack Microbenchmark for loops; `simpleperf stat -e cache-misses,cache-references` to read hardware cache counters on a device.

---

## 13. Flutter Example

Flutter's low-level drawing APIs take typed lists precisely because they are compact and contiguous.

```dart
class AttendanceSparkline extends CustomPainter {
  AttendanceSparkline(this.points);

  /// x0, y0, x1, y1, … — one contiguous buffer of 32-bit floats.
  final Float32List points;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..strokeWidth = 2
      ..color = const Color(0xFF3B82F6);
    canvas.drawRawPoints(PointMode.polygon, points, paint);
  }

  @override
  bool shouldRepaint(AttendanceSparkline old) => !identical(old.points, points);
}
```

* `drawRawPoints` and `Vertices.raw` accept `Float32List`, so the engine can read your coordinates directly instead of walking a list of `Offset` objects.
* Build the `Float32List` once (or in an isolate for large datasets), not inside `paint`, which can run every frame.
* `shouldRepaint` avoids repainting when the buffer hasn't changed.

**Tools:** Flutter DevTools CPU profiler and performance overlay to find per-frame hot spots.

---

## 14. iOS Example

In Swift, **structs are stored inline** in arrays, while **class instances are stored as references**.

```swift
struct Score {            // value type: stored inline in the array
    let studentID: Int32
    let value: Float
}

final class ScoreObject { // reference type: array holds pointers to heap objects
    let studentID: Int32
    let value: Float
    init(studentID: Int32, value: Float) { self.studentID = studentID; self.value = value }
}

func average(_ scores: [Score]) -> Float {
    var total: Float = 0
    for s in scores { total += s.value }   // contiguous: 8 bytes per score, 16 per 128-byte line
    return total / Float(scores.count)
}
```

* `[Score]` is one contiguous buffer of 8-byte values.
* `[ScoreObject]` is a buffer of pointers. Every element means following a pointer to a separate heap object, plus ARC reference-count traffic when references are copied.

<!-- diagram: diagrams/14-swift-struct-vs-class.mmd -->
```mermaid
flowchart TB
    subgraph Structs["[Score] — struct"]
        direction LR
        S0["id · value"] --- S1["id · value"] --- S2["id · value"]
    end

    subgraph Classes["[ScoreObject] — class"]
        direction LR
        C0["ref"] --- C1["ref"] --- C2["ref"]
    end

    C0 --> H0["heap object<br/>header · refcount · id · value"]
    C1 --> H1["heap object<br/>elsewhere"]

    Structs -.- G["contiguous · prefetch-friendly"]
    H1 -.- B["pointer chasing + ARC traffic"]
```

Apple's recent cores use **128-byte cache lines**, so contiguous value types benefit even more. For heavy numeric work, the **Accelerate** framework and **SIMD** types are built around contiguous buffers.

**Tools:** Instruments' **CPU Counters** template can record hardware events such as L1 data cache misses on Apple silicon.

---

## 15. React Native Example

JavaScript arrays of objects behave like Kotlin lists of objects: each element is a reference to a separate heap object. **Typed arrays** store raw numbers contiguously.

```ts
// Chart data for 10,000 attendance points
const xs = new Float32Array(points.length);
const ys = new Float32Array(points.length);
points.forEach((p, i) => {
  xs[i] = p.day;
  ys[i] = p.percent;
});

function average(values: Float32Array): number {
  let total = 0;
  for (let i = 0; i < values.length; i++) total += values[i];  // contiguous reads
  return total / values.length;
}
```

* An array like `[{ day, percent }, …]` is an array of references to objects in the Hermes heap. A `Float32Array` is a single contiguous buffer.
* Typed arrays are backed by an `ArrayBuffer`. With the New Architecture, a native module can read an `ArrayBuffer` through **JSI** without copying it element by element — useful for passing large numeric data to native code.
* For truly heavy work (image processing, signal processing, ML pre-processing), move the loop into native code, where you control the memory layout fully.

---

## 16. FinTech Example

### Fraud Rules: Hot/Cold Splitting

Before submitting a payment, the PayFlow SDK evaluates fraud rules against recent transactions: amount velocity, merchant risk, unusual hours. These rules read a few fields from many transactions.

If each `Transaction` object also carries the receipt, device fingerprint, and support notes, every rule drags those cold bytes into the cache. **Hot/cold splitting** moves rarely used fields into a separate object, so more transactions fit in each cache line.

```kotlin
/** Read on every risk check — keep small. */
class TxnHot(val amountMinor: Long, val merchantId: Int, val epochSecond: Int, var riskScore: Float)

/** Read only for receipts and support screens. */
class TxnCold(val receiptHtml: String, val deviceInfo: DeviceInfo, val notes: String?)
```

For the largest windows, store the hot fields as parallel `LongArray` / `IntArray` columns.

<!-- diagram: diagrams/15-hot-cold-split.mmd -->
```mermaid
flowchart TB
    Before["Transaction<br/>amount · currency · merchantId<br/>+ receipt HTML · device info · notes"]

    Before -->|"split"| Hot["TxnHot — read every check<br/>amount · merchantId · riskScore"]
    Before -->|"split"| Cold["TxnCold — read rarely<br/>receipt · device info · notes"]

    Hot --> R["Fraud rule loop<br/>more transactions per cache line"]
    Cold --> D["Loaded only for receipts<br/>and support screens"]
```

### BIN Lookup: Sorted Arrays

Routing a card depends on its BIN (the first 6–8 digits). A `HashMap<String, Network>` lookup touches a bucket array, an entry object, and a `String` key. A **sorted `IntArray` of range starts plus binary search** keeps the whole table in a few contiguous kilobytes that stay in cache.

### False Sharing in SDK Counters

The SDK counts successes and failures from several worker threads to drive its retry and circuit-breaker logic.

```kotlin
// ❌ Two hot counters next to each other — likely in the same cache line.
//    (And `success++` on a @Volatile field isn't even atomic.)
class Stats {
    @Volatile var success = 0L
    @Volatile var failure = 0L
}
```

If thread A updates `success` and thread B updates `failure` on different cores, each write invalidates the other core's copy of the line. The line ping-pongs between cores. This is **false sharing**: the threads share no data, but they share a cache line.

```kotlin
// ✅ LongAdder spreads contended updates across separate cells (designed to avoid false sharing).
class Stats {
    val success = java.util.concurrent.atomic.LongAdder()
    val failure = java.util.concurrent.atomic.LongAdder()
}
```

`LongAdder` is available on Android API 24+. Other fixes: per-thread counters merged periodically, or padding hot fields onto separate lines.

<!-- diagram: diagrams/12-false-sharing.mmd -->
```mermaid
flowchart TB
    subgraph Line["One 64-byte cache line"]
        direction LR
        A["successCount"]
        B["failureCount"]
    end

    T1["Core 1 · thread A<br/>increments successCount"] -->|"needs line exclusively"| Line
    T2["Core 2 · thread B<br/>increments failureCount"] -->|"needs line exclusively"| Line

    Line --> Bounce["Line ping-pongs between cores<br/>each write invalidates the other copy"]
    Bounce --> Fix["Fix: separate lines<br/>padding · per-thread counters · LongAdder"]
```

---

## 17. EdTech Example

| EduVerse feature | Cache-friendly design |
| ---------------- | --------------------- |
| Attendance heatmap (students × days) | Store rows contiguously; loop in row order; compute aggregates once, not per frame |
| Live quiz leaderboard | Keep scores in an `IntArray`; sort an index array instead of moving objects |
| Offline quiz grading | Answers and the answer key as compact arrays; grade in one sequential pass |
| Search within a downloaded course | Sorted arrays or a compact trie over contiguous storage instead of object-per-node trees |

Many EduVerse students use entry-level phones where most work runs on **efficiency cores** with small caches. A layout change that is a 20% win on a flagship can be the difference between smooth and janky on a budget device. Always profile on the low-end devices you support.

---

## 18. AI Example

On-device language models are dominated by **memory traffic**, not arithmetic.

* **Generating each token reads essentially all of the model's weights.** A 0.5 GB model on a phone with ~50 GB/s of memory bandwidth can, at best, read its weights about 100 times per second — an upper bound of roughly 100 tokens/s before any computation (approximate).
* **Quantization** (for example 16-bit → 4-bit) shrinks the bytes per weight, so each cache line and each byte of bandwidth carries 4× more weights. That is a major reason quantized models run faster, not only smaller.
* **Tiling (blocking)** matrix multiplication splits the matrices into blocks that fit in cache, so each loaded block is reused many times before being evicted. Inference libraries do this for you; it is why they are much faster than a naive triple loop.
* **NPUs** have their own on-chip SRAM. Models that fit their working tiles in that SRAM avoid going out to RAM.

| Technique | Cache effect |
| --------- | ------------ |
| Quantization | More weights per cache line; less bandwidth per token |
| Tiling / blocking | Reuse data while it is still in cache |
| Operator fusion | Keep intermediate results in cache instead of writing them to RAM and reading them back |
| Shorter context | Smaller KV cache to stream through on each token |

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a keyboard's on-device next-word model, you would quantize weights and keep the vocabulary lookup in compact sorted arrays, so prediction runs within a keystroke's latency budget on low-end phones. |
| **Stripe** | If designing a payments SDK's card-number validation, you would keep BIN tables as sorted primitive arrays shipped with the SDK, rather than maps of strings. |
| **Razorpay** | If designing a checkout that evaluates many offer and discount rules, you would precompile rules into compact arrays and evaluate them in one sequential pass. |
| **PhonePe** | If designing a transaction history screen with filters, you would precompute filter indexes off the main thread and bind rows from ready-made, compact view models. |
| **Juspay** | If designing client-side payment routing, you would store success-rate statistics per gateway in parallel arrays and avoid shared counters that cause false sharing across threads. |
| **Physics Wallah** | If designing a test-series analytics screen for millions of students, you would aggregate on the server and ship compact columnar results to the app. |
| **Teachmint** | If designing a live-class attendance grid, you would store attendance as a contiguous bitset per student and traverse it in row order. |

---

## 20. Architecture Insight

A Staff Engineer does not ask engineers to "optimize for the cache" everywhere. They make sure the team **knows where the hot paths are** and gives those paths cache-friendly data.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Readability vs throughput | Rich domain objects — clear, flexible | Parallel primitive arrays — fast, rigid |
| Flexibility vs locality | Object graphs, maps, linked structures | Sorted arrays, typed buffers, flat tables |
| Simplicity vs parallelism | Shared counters and state | Per-thread state merged later (no false sharing) |
| Generality vs specialization | One model for every screen | A compact read model for the hot screen |

How experienced teams apply this:

* **Measure first.** Use profilers and hardware counters on real, low-end devices before changing layouts.
* **Separate read models from domain models.** Keep rich objects for business logic; derive compact, screen-specific tables for heavy reads.
* **Do heavy work off the main thread, once.** Precompute aggregates instead of recomputing them per frame.
* **Choose libraries that already do this.** Image loaders, inference runtimes, and databases are tuned for cache behavior.
* **Watch shared mutable state.** In SDKs used from many threads, contended counters and flags are a hidden source of slowness.

Experienced engineers ask:

> "What does this loop actually touch in memory — and how many of those bytes does it really need?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse is adding a live leaderboard to its quiz feature. 50,000 students answer questions, scores update every second, and every phone shows the top 50 plus the student's own rank. The current prototype stores `List<Student>` objects and re-sorts the whole list on every score update. On budget phones the leaderboard stutters.

**Should the team:**

* **Option A** — Keep `List<Student>` and sort it on every update, but on a background thread?
* **Option B** — Store scores in an `IntArray` indexed by student, sort an `IntArray` of indices off the main thread (or maintain the top-N incrementally), and map only the visible 50 rows back to objects?

<!-- diagram: diagrams/16-leaderboard-decision.mmd -->
```mermaid
flowchart TB
    S["Live quiz leaderboard<br/>50,000 students · scores change"] --> D{"How to rank?"}

    D -->|"Option A"| A["Sort List#lt;Student#gt;<br/>objects on every update"]
    D -->|"Option B"| B["Scores in IntArray<br/>sort an index array off the main thread"]

    A --> AR["Pointer chasing · GC churn<br/>dropped frames on low-end phones"]
    B --> BR["Contiguous reads · few allocations<br/>UI shows the top 50"]
```

**Discussion:** Option A fixes main-thread blocking but still does pointer-heavy work: each comparison follows references to scattered `Student` objects, and the sort moves references around the heap. It burns battery and still falls behind on slow devices.

Option B keeps the hot data — scores — in one contiguous array. Sorting indices by score reads that array in a cache-friendly way, allocates little, and is easy to run off the main thread. Only the 50 visible rows need full `Student` objects. Better still, because only a few scores change each second, the team can maintain the top-N with a heap (see the [Heap chapter](../../02-data-structures/13-heap/README.md)) instead of re-sorting.

Production apps typically choose **Option B**: a compact read model for the hot path, rich objects only where the UI needs them.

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

* CPU caches exist because RAM is hundreds of cycles away from the CPU — the memory wall.
* Caches work because of locality: programs reuse recent data (temporal) and touch nearby data (spatial).
* Data moves in cache lines of 64 bytes (128 on recent Apple cores); neighbors are free, strangers are expensive.
* Caches are organized in levels (L1, L2, L3, system-level cache) and sets; addresses split into tag, index, and offset.
* Big-O stays the same, but layout and access order can change the constant factor by an order of magnitude.
* Contiguous primitive data (`IntArray`, typed lists, Swift structs, typed arrays) beats pointer-heavy data in hot loops.
* False sharing makes independent threads slow each other down by writing to the same cache line.
* On mobile, cache-friendly code is also faster on low-end devices, kinder to the battery, and essential for on-device AI.

**Next chapters:** [Memory Fundamentals](../01-memory-fundamentals/README.md) · [Stack vs Heap](../03-stack-vs-heap/README.md) · [Big O](../04-big-o/README.md)

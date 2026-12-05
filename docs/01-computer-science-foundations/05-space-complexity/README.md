# Chapter 5 – Space Complexity

> **Volume 1 – Computer Science Foundations**
>
> *"Every byte you keep is a byte someone else can't use."*

---

## 1. Introduction

PayFlow adds a "Download statement" button to its merchant app. A merchant taps it, and the app exports a month of transactions as a CSV file.

The first version is short and readable:

```kotlin
val body = response.body!!.string()                       // whole response in memory
val rows = body.lines().drop(1).map { parseTransaction(it) }  // every row as an object
val csv = rows.joinToString("\n") { it.toCsvLine() }      // the whole file as one String
file.writeText(csv)
```

It works for small merchants with a few hundred transactions. Then a large merchant with **300,000 transactions** taps the button on a 3 GB phone, and the app crashes with `OutOfMemoryError`.

The algorithm is O(n) in time — one pass over the data. The problem is **space**. At its peak, the code holds the raw response, a list of lines, a list of parsed objects, and the finished CSV string — **several full copies of the data alive at once**.

A streaming version reads one row, writes one row, and repeats. It does the same work, but at any moment it holds only a small buffer and a single row. Its memory use doesn't grow with the number of transactions at all.

That's the difference between **O(n)** and **O(1)** space — and on a phone, it's the difference between crashing and working.

<!-- diagram: diagrams/01-export-naive-vs-streaming.mmd -->
```mermaid
flowchart TB
    In["Statement · 300,000 transactions"]
    In --> A["Load all → split → parse → build CSV"]
    In --> B["Read a row → convert → write a row → repeat"]
    A --> AR["Several full copies alive at once<br/>O(n) · peak in the hundreds of MB"]
    B --> BR["One buffer + one row at a time<br/>O(1) · peak in the tens of KB"]
    AR -.- C["3 GB phone: OutOfMemoryError"]
    BR -.- D["Any phone: works"]
```

[Chapter 4](../04-big-o/README.md) used Big O to measure time. This chapter applies the same tool to memory, and shows why memory is often the tighter constraint on mobile.

### Learning Objectives

After completing this chapter, you will be able to:

* Distinguish input space from auxiliary space, and peak memory from allocation churn.
* Find the hidden sources of extra memory: copies, intermediate collections, boxing, closures, and recursion.
* Compute the space complexity of loops, recursion, and multi-phase algorithms.
* Estimate real byte counts for common representations on the JVM, Dart, and Swift.
* Make time–space trade-offs deliberately: caches, indexes, streaming, in-place, and rolling arrays.
* Use lazy sequences, streaming I/O, paging, bitsets, and Bloom filters to keep memory bounded.
* Apply space thinking to payment exports, offline learning, and on-device AI.

---

## 2. Why Was Space Complexity Invented?

### Memory Has Always Been the Scarce Resource

Early computers had a few thousand words of memory. Programmers counted every word, because a program that didn't fit simply couldn't run.

Memory has grown enormously since then, but data has grown faster. And on a phone, memory is **shared** — by the OS, the foreground app, background apps, and the GPU — and the OS enforces hard per-app limits ([Chapter 1](../01-memory-fundamentals/README.md#why-memory-is-scarce-on-mobile)).

### Time Isn't the Only Cost

Two algorithms can take the same time and need very different amounts of memory — and running out of memory is usually worse than running slowly:

| Running out of… | What happens |
| --------------- | ------------ |
| Time | The app is slow; the user waits |
| Memory | The app crashes, or the OS kills it and the user loses their work |

In 1965, Juris Hartmanis, Philip Lewis, and Richard Stearns formalized **space complexity** alongside time complexity: measuring how much memory an algorithm needs as a function of its input size. The same Big O notation from [Chapter 4](../04-big-o/README.md) applies.

> **Clarification:** Space complexity doesn't replace measuring real memory. It predicts how memory *grows*. A heap dump tells you how many bytes you actually use.

---

## 3. Problem Statement

> **How much memory does this code need — and does that amount grow with the data?**

### EduVerse

EduVerse supports offline learning. Students download courses, attendance history, and quiz banks to their phones — many of them entry-level devices with 2–4 GB of RAM. Any feature that loads "all of a student's data" into memory at once scales with how long the student has used the app.

### PayFlow

PayFlow exports statements, reconciles settlements, and keeps a guard against duplicate payment submissions. Every one of these handles data that grows with a merchant's business: thousands of transactions a day, millions over a year.

### Engineering Challenge

| Application     | Where memory grows with data |
| --------------- | ---------------------------- |
| Messaging App   | Loading a whole conversation history; image previews |
| Video Streaming | Buffering too far ahead; decoded thumbnails for a catalog |
| FinTech App     | Statement exports; reconciliation; duplicate-request tracking |
| EdTech App      | Offline course data; attendance history; quiz banks |
| AI Assistant    | KV cache growing with conversation length; embeddings |

Engineers must decide:

* Does this need the whole dataset in memory, or one item at a time?
* Which copies and intermediate collections can be avoided?
* What should be remembered, and for how long?
* When is it worth spending memory to save time — and when isn't it?

---

## 4. Internal Working

### Input Space vs Auxiliary Space

| Term | Meaning |
| ---- | ------- |
| **Input space** | Memory taken by the data the function was given |
| **Auxiliary space** | Extra memory the function creates while running |
| **Total space** | Input + auxiliary |

When engineers say an algorithm "uses O(1) space," they almost always mean **auxiliary** space: it may read an n-element input, but it only adds a constant amount of extra memory. Summing an array is O(1) auxiliary space even though the array itself is O(n).

<!-- diagram: diagrams/02-input-vs-auxiliary.mmd -->
```mermaid
flowchart TB
    Total["Total space"]
    Total --> Input["Input space<br/>the data you were handed"]
    Total --> Aux["Auxiliary space<br/>everything the algorithm adds"]

    subgraph Parts["Auxiliary space includes"]
        direction TB
        V["Variables"] ~~~ DS["New collections and copies"] ~~~ St["Recursion stack"]
    end

    Aux --> Parts
    Parts -.- Note["'Space complexity' usually means auxiliary space"]
```

### Where Auxiliary Memory Comes From

| Source | Example | Space |
| ------ | ------- | ----: |
| Scalar variables | Counters, totals, indexes | O(1) |
| Collections you build | `HashSet` of seen IDs, result lists | O(n) |
| Copies | `toList()`, `sorted()`, `substring`, `split` | O(n) |
| Intermediate collections | `map { }.filter { }` on a list | O(n) per step |
| Boxing and wrappers | `List<Int>`, closures capturing variables | O(n) with a larger constant |
| Recursion | One stack frame per level ([Ch. 03](../03-stack-vs-heap/README.md#8-space-complexity)) | O(depth) |

<!-- diagram: diagrams/03-sources-of-memory.mmd -->
```mermaid
flowchart TB
    Fn["A function processing n items"]

    subgraph Sources["Hidden sources of extra memory"]
        direction TB
        C1["Collections you build — sets, maps, result lists"]
        C2["Copies — toList(), substring, sorted()"]
        C3["Intermediate collections — map → filter → take"]
        C4["Boxing and wrappers — List#lt;Int#gt;, closures"]
        C5["Recursion stack — one frame per level"]
        C1 ~~~ C2 ~~~ C3 ~~~ C4 ~~~ C5
    end

    Fn --> Sources
```

### Peak Memory vs Allocation Churn

Two different numbers matter, and they're often confused:

| Measure | Meaning | What goes wrong when it's high |
| ------- | ------- | ------------------------------ |
| **Peak live memory** | The most memory alive at any single moment | `OutOfMemoryError`, low-memory kills |
| **Allocation churn** | The total bytes allocated over time, including short-lived garbage | Garbage collection work, battery, dropped frames |

A loop that allocates and immediately discards a small object a million times has **O(1) peak space** — only one object is alive at a time — but high churn. Space complexity describes **peak** memory. Churn is about allocation rate ([Chapter 3](../03-stack-vs-heap/README.md#7-time-complexity)).

<!-- diagram: diagrams/04-peak-vs-churn.mmd -->
```mermaid
flowchart TB
    Code["Your code's memory behavior"]
    Code --> Peak["Peak live memory<br/>most bytes alive at one moment"]
    Code --> Churn["Allocation churn<br/>total bytes allocated over time"]
    Peak --> PR["Too high → OutOfMemoryError,<br/>low-memory kills"]
    Churn --> CR["Too high → GC work,<br/>battery, dropped frames"]
    PR --> Big["Space complexity<br/>describes peak"]
```

### Counting Rules

The rules mostly match time complexity, with one important difference:

| Code shape | Time | Space |
| ---------- | ---- | ----- |
| A loop allocating O(1) that is discarded each iteration | O(n) | O(1) |
| A loop adding each item to a collection | O(n) | O(n) |
| Phases one after another | **Add** | **Max** — if each phase frees its memory first |
| Recursion of depth d, O(1) per frame | — | O(d) |
| Holding two inputs of size n and m | — | O(n + m) |

Time **adds** across phases because they run one after another. Space takes the **maximum** because memory freed by one phase can be reused by the next — but only if nothing still holds a reference to it.

<!-- diagram: diagrams/05-sequential-phases.mmd -->
```mermaid
flowchart TB
    P1["Phase 1 · build index<br/>O(n), then released"] --> P2["Phase 2 · scan with a counter<br/>O(1)"]
    P2 --> P3["Phase 3 · sort a copy<br/>O(n), then released"]
    P3 --> R["Peak space = max(n, 1, n) = O(n)"]
    R -.- T["Time adds: phases run one after another<br/>Space takes the max: memory is reused"]
```

---

## 5. Space Representation

### Real Bytes Behind Big O

Space complexity hides constants, and on mobile those constants are often 5× or more. Approximate sizes on a 64-bit Android device (ART, compressed references):

| Representation | Approximate size |
| -------------- | ---------------: |
| `Int` / `Float` field or array element | 4 bytes |
| `Long` / `Double` | 8 bytes |
| Object reference | 4 bytes |
| Object header | 8 bytes, with objects rounded up to 8-byte multiples |
| Boxed `Integer` | ~16 bytes, plus the 4-byte reference pointing to it |
| `String` | an object header and fields, plus 1–2 bytes per character |
| `HashMap` entry | ~32+ bytes per entry, plus the bucket array, plus the key and value objects |

> **Note:** These are typical figures, not guarantees. They differ between ART and desktop JVMs, between versions, and between 32- and 64-bit processes. Measure with a heap dump before optimizing.

So one million marks take:

| Representation | Approximate memory |
| -------------- | -----------------: |
| `IntArray(1_000_000)` | ~4 MB |
| `ArrayList<Int>` of 1,000,000 | ~20 MB (references + `Integer` objects) |
| `HashSet<Int>` of 1,000,000 | ~40–50 MB (entries + table + `Integer` objects) |

All three are O(n). The constants differ by more than 10×.

<!-- diagram: diagrams/06-boxed-vs-primitive-bytes.mmd -->
```mermaid
flowchart TB
    N["1,000,000 marks"]
    N --> Prim["IntArray<br/>4 bytes each"]
    N --> Boxed["ArrayList#lt;Int#gt;<br/>4-byte reference + ~16-byte Integer"]
    Prim --> PR["≈ 4 MB"]
    Boxed --> BR["≈ 20 MB"]
    BR -.- Both["Both are O(n) — the constant is 5×"]
```

### Other Platforms

| Platform | Compact | Larger |
| -------- | ------- | ------ |
| Dart | `Int32List`: 4 bytes per element | `List<int>`: one 8-byte slot per element on 64-bit; `List<double>` may also box each value |
| Swift | `[Int32]`: 4 bytes per element, stored inline | `[NSNumber]` or arrays of class instances: references plus heap objects |
| JavaScript | `Int32Array`: 4 bytes per element | Arrays of objects: references plus per-object overhead |

### Measuring Instead of Guessing

```kotlin
// Rough live-heap measurement around an operation (debug builds only).
fun usedHeapBytes(): Long = Runtime.getRuntime().let { it.totalMemory() - it.freeMemory() }
```

This is a coarse, noisy signal, because the GC runs whenever it likes. For real numbers, take a heap dump in Android Studio's Memory Profiler, Xcode's Memory Graph, or Flutter DevTools, and look at **retained size** — how much memory would be freed if an object were collected.

---

## 6. Step-by-Step Execution

Let's trace the memory of the naive statement export from the introduction, for 300,000 rows of about 120 characters each — roughly 36 MB of raw text.

**Step 1 — `response.body!!.string()`.** OkHttp reads the entire body into one `String`. Depending on the characters and the runtime, that's 36–72 MB.

**Step 2 — `body.lines()`.** Splitting creates 300,000 new `String` objects — a **second full copy** of the text, plus an object header per line and a list of 300,000 references.

**Step 3 — `.map { parseTransaction(it) }`.** Each line becomes a `Transaction` object with its own fields and strings — a **third representation** of the same data. The lines from Step 2 are still referenced, so they can't be freed yet.

**Step 4 — `joinToString`.** The output CSV is built as one more `String` — a **fourth copy**. Building it also grows a `StringBuilder` by repeated doubling, which briefly needs both the old and new buffers.

**Step 5 — `file.writeText(csv)`.** Only now is anything written to disk.

At the peak, all four representations are alive together. That's several times the size of the data — easily 150–250 MB for this merchant, more than the heap limit on many phones.

<!-- diagram: diagrams/07-export-trace.mmd -->
```mermaid
flowchart TB
    S1["1 · response.string()<br/>whole body as one String"] --> S2["2 · split into lines<br/>a second copy"]
    S2 --> S3["3 · parse into objects<br/>a third representation"]
    S3 --> S4["4 · build the CSV String<br/>a fourth copy"]
    S4 --> S5["5 · write to file"]
    S4 -.- Peak["All four alive together<br/>peak ≈ several × the data size"]
```

### The Streaming Version

```kotlin
fun exportStatement(response: Response, out: File) {
    response.body!!.byteStream().bufferedReader().use { reader ->
        out.bufferedWriter().use { writer ->
            reader.readLine()                                  // skip the header row
            writer.appendLine(CSV_HEADER)
            while (true) {
                val line = reader.readLine() ?: break          // one row in memory
                writer.appendLine(parseTransaction(line).toCsvLine())
            }
        }
    }
}
```

**Step 1:** `byteStream()` gives a stream — the body isn't loaded all at once.

**Step 2:** `bufferedReader()` and `bufferedWriter()` each hold a fixed buffer of a few kilobytes.

**Step 3:** Each iteration holds one line, one `Transaction`, and one output line. Their memory becomes garbage before the next iteration.

**Step 4:** When the loop ends, `use` closes both streams.

Peak memory: two small buffers and one row — **O(1)** in the number of transactions. The same code works for 300 rows or 30 million. Time is still O(n); only space changed.

---

## 7. Time–Space Trade-offs

Memory and time can often be exchanged. The skill is choosing deliberately.

| Technique | Spend | Save | Example |
| --------- | ----- | ---- | ------- |
| Hash set / map | O(n) memory | O(n) → O(1) per lookup | Duplicate detection ([Ch. 04](../04-big-o/README.md#6-step-by-step-execution)) |
| Index | O(n) memory | O(n) → O(log n) per query | Sorted name index for search |
| Cache / memoization | Memory for results | Recomputation | Session cache, memoized Fibonacci |
| Precomputation | Memory + startup time | Per-request work | Precomputed aggregates |
| Streaming | Re-reading if needed | O(n) → O(1) memory | Statement export |
| In-place algorithm | Sometimes more complex code | O(n) → O(1) memory | Reversing an array in place |
| Recompute on demand | CPU | Memory | Derived values computed when displayed |

<!-- diagram: diagrams/08-time-space-tradeoff.mmd -->
```mermaid
flowchart TB
    Q["Same problem, two designs"]
    Q --> More["Spend memory"]
    Q --> Less["Save memory"]
    More --> M1["Hash set · index · cache · memo table"]
    M1 --> M2["Faster lookups and fewer recomputations"]
    Less --> L1["Scan · recompute · stream · in place"]
    L1 --> L2["Smaller footprint, more CPU work"]
```

### Space Complexity of Common Algorithms

| Algorithm | Auxiliary space | Why |
| --------- | --------------: | --- |
| Sum, max, count in one pass | O(1) | A few variables |
| Reverse an array in place | O(1) | Swap from both ends |
| Two-pointer techniques | O(1) | Two indexes |
| Binary search (iterative) | O(1) | Low, high, mid |
| Binary search (recursive) | O(log n) | One frame per halving |
| Heap sort | O(1) | Sorts within the array |
| Quicksort | O(log n) average | Recursion stack |
| Merge sort | O(n) | Merge buffer |
| BFS on a graph | O(V) | Queue and visited set |
| DFS on a tree | O(depth) | Stack — recursive or explicit |
| Hash-based duplicate check | O(n) | Set of seen items |
| Dynamic programming table n × m | O(n × m), often reducible | Table of subproblem results |

### Keep Only What You Need: Rolling Values

Many computations need only the last result or the last few results. Storing every intermediate value wastes memory.

```kotlin
/** O(n) space: stores every day's balance, but only the final value is used. */
fun finalBalanceTable(deltas: LongArray): Long {
    val balance = LongArray(deltas.size + 1)
    for (i in deltas.indices) balance[i + 1] = balance[i] + deltas[i]
    return balance[deltas.size]
}

/** O(1) space: each day depends only on the previous day. */
fun finalBalance(deltas: LongArray): Long {
    var balance = 0L
    for (d in deltas) balance += d
    return balance
}
```

The same idea shrinks dynamic programming tables: if row i only depends on row i − 1, keep two rows instead of n. That turns O(n × m) space into O(m). The [Dynamic Programming](../../03-algorithms/12-dynamic-programming/README.md) chapter uses this often.

<!-- diagram: diagrams/09-rolling-array.mmd -->
```mermaid
flowchart TB
    T["Daily running balance over n days"]
    T --> Full["Store every day's value<br/>array of n · O(n)"]
    T --> Roll["Keep only yesterday's value<br/>one variable · O(1)"]
    Full --> FR["Needed only if you must<br/>look back at any day"]
    Roll --> RR["Enough when each day<br/>depends only on the previous one"]
```

---

## 8. Measuring Space in Practice

Big O tells you how memory **grows**. On a phone you also need to know how much it **is**, and whether it stays inside the limits.

| Question | Tool |
| -------- | ---- |
| What is retaining memory? | Heap dump: Android Studio Memory Profiler, Xcode Memory Graph, Flutter DevTools |
| Which code allocates the most? | Allocation tracking in the same tools |
| How close is the app to its limit? | `ActivityManager.getMemoryClass()`, `os_proc_available_memory()` on iOS |
| Does memory grow over a session? | Profile a long session; look for steadily increasing retained size |
| Did a change make things worse? | Compare heap dumps before and after, at realistic data sizes |

A useful habit is to test at **two data sizes**. If doubling the data doubles peak memory, the code is O(n) in space; if peak memory stays flat, it's O(1). Unexpected growth points to a copy or a collection that shouldn't be there.

---

## 9. Advantages and Risks

**Benefits of space-aware design:**

* Features that work for the largest customers, not just typical ones.
* Fewer crashes and low-memory kills, especially on entry-level phones.
* Less garbage collection work, so smoother UI and better battery life.
* Clear reasoning about caches: what they cost, not just what they save.

**Risks:**

* **Loading everything** — reading whole files or responses into memory when they could be streamed.
* **Hidden copies** — `toList()`, `sorted()`, `split()`, and chained collection operations each create another full collection.
* **Unbounded collections** — sets, maps, and caches that only ever grow become memory leaks.
* **Ignoring constants** — boxed collections and per-object overhead can make O(n) memory 5–10× larger than expected.
* **Over-optimizing** — bit-packing everything makes code hard to read. Optimize what profiling shows is large.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
data class Txn(val id: String, val amountPaise: Long, val status: String)

/** Eager: map and filter each build a full intermediate list of up to n items. */
fun firstFailedEager(txns: List<Txn>): List<String> =
    txns.map { it.copy(status = it.status.uppercase()) }
        .filter { it.status == "FAILED" }
        .take(20)
        .map { it.id }

/** Lazy: one element flows through the whole pipeline; stops after 20 matches. */
fun firstFailedLazy(txns: List<Txn>): List<String> =
    txns.asSequence()
        .map { it.copy(status = it.status.uppercase()) }
        .filter { it.status == "FAILED" }
        .take(20)
        .map { it.id }
        .toList()

/** Streams a large file line by line: O(1) memory in the number of lines. */
fun countFailed(file: java.io.File): Int =
    file.useLines { lines -> lines.count { it.contains(",FAILED,") } }
```

What happens internally:

* In `firstFailedEager`, `map` creates a new list of n copied transactions before `filter` runs. For 100,000 transactions, that's 100,000 new objects — even though only 20 results are needed.
* In `firstFailedLazy`, `asSequence()` makes each step process one element and pass it on. Nothing is stored between steps, and processing **stops** once `take(20)` is satisfied.
* `useLines` reads the file lazily and closes it afterwards. Only the current line is in memory.

<!-- diagram: diagrams/10-sequence-vs-list.mmd -->
```mermaid
flowchart TB
    Src["100,000 transactions"]
    Src --> E1["List.map → new list of 100,000"]
    E1 --> E2["filter → another list"]
    E2 --> E3["take(20) → final list"]
    Src --> L1["asSequence().map.filter.take(20)"]
    L1 --> L2["Each element flows through all steps<br/>stops after 20 matches"]
    E3 -.- ER["O(n) intermediate memory"]
    L2 -.- LR["O(1) intermediate + O(20) result"]
```

> **Note:** Sequences have a small per-element overhead. For small collections or a single operation, lists are often faster. Use sequences for long pipelines over large data, especially with `take` or `first`.

---

## 11. Dart Example

```dart
import 'dart:convert';
import 'dart:io';

/// Lazy: `where` and `map` don't build lists until `toList` is called.
List<String> firstFailed(Iterable<Txn> txns) => txns
    .where((t) => t.status == 'FAILED')
    .map((t) => t.id)
    .take(20)
    .toList();

/// Streams a large file: only the current line is held in memory.
Future<int> countFailed(File file) async {
  var count = 0;
  final lines = file.openRead().transform(utf8.decoder).transform(const LineSplitter());
  await for (final line in lines) {
    if (line.contains(',FAILED,')) count++;
  }
  return count;
}

class Txn {
  Txn(this.id, this.status);
  final String id;
  final String status;
}
```

Dart specifics:

* `Iterable.where` and `map` are **lazy**, like Kotlin sequences. Each `toList()` or `toSet()` creates a full collection.
* `File.readAsString()` and `readAsLines()` load the entire file. `openRead()` streams it in chunks.
* Parsing JSON in another isolate with `Isolate.run` keeps the main isolate responsive, but the result is copied back unless you return it with `Isolate.exit` — for a while, both copies can exist.

---

## 12. Android Example

**Stream downloads to disk.** OkHttp's `ResponseBody.string()` and `bytes()` load the entire body into memory; its documentation warns against using them for large responses. Stream instead:

```kotlin
suspend fun download(client: OkHttpClient, url: String, target: File) = withContext(Dispatchers.IO) {
    client.newCall(Request.Builder().url(url).build()).execute().use { response ->
        check(response.isSuccessful) { "HTTP ${response.code}" }
        response.body!!.source().use { source ->
            target.sink().buffer().use { sink -> sink.writeAll(source) }   // fixed-size buffers
        }
    }
}
```

**Page large lists.** The Paging 3 library loads data in pages from Room or the network and keeps only a window of pages in memory. A transaction history of 500,000 rows costs memory proportional to the pages kept, not to the history.

<!-- diagram: diagrams/11-paging-window.mmd -->
```mermaid
flowchart TB
    DB["Room / server<br/>500,000 transactions"]
    DB -->|"load pages near the viewport"| W["Pages in memory"]
    W --> UI["RecyclerView / LazyColumn"]
    W -->|"scroll far away"| Drop["Distant pages dropped"]
    Drop -.- Size["Memory ≈ pages kept × page size<br/>O(1) in total rows"]
```

**Decode images at the size you display.** A 12-megapixel photo decoded as `ARGB_8888` is about 48 MB. Coil and Glide downsample automatically. With raw `BitmapFactory`, read the bounds first (`inJustDecodeBounds`) and set `inSampleSize`.

**Query only what you show.** `SELECT *` into a list of entities loads every column of every row. Select the needed columns and page or limit the results.

---

## 13. Flutter Example

```dart
// Decodes the image at display size instead of full resolution.
Widget thumbnail(String url) => Image.network(
      url,
      cacheWidth: 200,   // a 4000×3000 photo is decoded to 200×150: ~120 KB instead of ~48 MB
      fit: BoxFit.cover,
    );
```

* `cacheWidth` / `cacheHeight` tell Flutter to decode the image at a smaller size, which shrinks both peak memory and the `ImageCache`.
* Large lists should use `ListView.builder`, which builds widgets only for visible rows ([Ch. 04](../04-big-o/README.md#13-flutter-example)).
* Avoid keeping huge collections in widget state or providers when the UI shows only a page. Page from a local database (`sqflite`, `drift`) instead.

**Tools:** Flutter DevTools memory view — heap snapshots, and comparing them across an operation.

---

## 14. iOS Example

```swift
import Foundation

/// Streams a large file line by line (iOS 15+): memory doesn't grow with file size.
func countFailed(in url: URL) async throws -> Int {
    var count = 0
    for try await line in url.lines where line.contains(",FAILED,") {
        count += 1
    }
    return count
}

/// Keeps peak memory flat when a loop creates temporary Objective-C objects.
func makeThumbnails(_ urls: [URL]) {
    for url in urls {
        autoreleasepool {
            // load image, downsample, save thumbnail — temporaries released each iteration
            _ = url
        }
    }
}
```

* `Data(contentsOf:)` and `String(contentsOf:)` load the entire file. `URL.lines`, `FileHandle`, and `InputStream` stream it.
* `autoreleasepool` releases autoreleased Objective-C objects at the end of each iteration. Without it, a loop over thousands of images can accumulate temporaries until the loop ends.
* To create thumbnails, use ImageIO's `CGImageSourceCreateThumbnailAtIndex`, which decodes directly at the smaller size instead of decoding the full image first.
* `lazy` collection views (`array.lazy.map { }.filter { }`) avoid intermediate arrays, like Kotlin sequences.

---

## 15. React Native Example

```tsx
function TransactionList({ fetchPage }: { fetchPage: (cursor?: string) => Promise<Page> }) {
  const [items, setItems] = useState<Txn[]>([]);
  const [cursor, setCursor] = useState<string | undefined>();

  const loadMore = useCallback(async () => {
    const page = await fetchPage(cursor);          // 50 items per request, not the whole history
    setItems(prev => [...prev, ...page.items]);
    setCursor(page.nextCursor);
  }, [cursor, fetchPage]);

  return (
    <FlatList
      data={items}
      keyExtractor={t => t.id}
      renderItem={({ item }) => <TxnRow txn={item} />}
      onEndReached={loadMore}
      windowSize={5}                                 // keep ~5 screens of rows mounted
    />
  );
}
```

* `JSON.parse` on a huge response builds the entire object graph in the Hermes heap. Page the API so each response is small.
* `FlatList` keeps only a window of rows mounted (`windowSize`), so native views don't grow with the list.
* For large files, use a native-backed download or file library that writes straight to disk, instead of fetching into a JavaScript string.
* State holding every item ever loaded still grows. For very long histories, cap the in-memory list and re-fetch older pages on demand.

---

## 16. FinTech Example

### Exports Stream; They Don't Accumulate

The statement export from the introduction is the core lesson: data that grows with a merchant's business should flow through the app, not accumulate in it. Exports, uploads, reconciliation input, and log uploads should all be streamed.

### Bounded Memory for "Have We Seen This?"

PayFlow guards against double-submitted payments by remembering recent request IDs. Remembering **every** ID forever is an unbounded set — a slow memory leak.

| Approach | Memory | Trade-off |
| -------- | -----: | --------- |
| `HashSet` of every ID ever sent | O(all payments) | Grows for the life of the install |
| Set of IDs from the last 24 hours | O(payments per day) | Bounded; double-submits are a short-window risk anyway |
| Bloom filter | O(bits) — ~1.2 MB for 1,000,000 IDs at 1% false positives | "Maybe seen" must be confirmed with the server |

A **Bloom filter** is a bit array with k hash functions. Adding a key sets k bits; checking a key tests those bits. If any bit is clear, the key was **definitely never added**. If all are set, it was **probably** added — with a false-positive rate you choose. The memory needed is about

```
bits per key ≈ −ln(p) / (ln 2)²       (p = false-positive rate)
p = 1%  →  ≈ 9.6 bits per key
```

For 1,000,000 request IDs, that's about 1.2 MB — compared with roughly 100 MB for a `HashSet<String>` of the same 36-character IDs (each ID is a `String` object plus a hash-table entry, about 100 bytes together).

<!-- diagram: diagrams/12-bloom-filter.mmd -->
```mermaid
flowchart TB
    Key["Request ID"] --> H["k hash functions → k bit positions"]
    H --> Check{"All k bits set?"}
    Check -->|"no"| No["Definitely new<br/>no false negatives"]
    Check -->|"yes"| Maybe["Maybe seen<br/>confirm with the server"]
    H -.- Mem["1,000,000 IDs at 1% false positives<br/>≈ 1.2 MB of bits"]
```

The server remains the source of truth. On-device structures only avoid obviously duplicate requests.

---

## 17. EdTech Example

### Attendance as Bits

Attendance is a yes/no value per student per day. The representation decides whether each day costs 1 bit or 4 bytes.

```kotlin
/** One bit per day: 365 days fit in 6 Longs (48 bytes). */
class AttendanceYear {
    private val bits = LongArray((365 + 63) / 64)

    fun markPresent(day: Int) { bits[day / 64] = bits[day / 64] or (1L shl (day % 64)) }
    fun isPresent(day: Int): Boolean = bits[day / 64] and (1L shl (day % 64)) != 0L
    fun daysPresent(): Int = bits.sumOf { it.countOneBits() }
}
```

| Representation | Per student per year | 200,000 students |
| -------------- | -------------------: | ---------------: |
| `List<Boolean>` | ~1.5 KB (365 references) | ~290 MB |
| `BooleanArray` | 365 bytes | ~73 MB |
| Bitset (`LongArray`) | 48 bytes | ~9.6 MB |

<!-- diagram: diagrams/13-attendance-bitset.mmd -->
```mermaid
flowchart TB
    Y["One student · 365 days present/absent"]
    Y --> L["List#lt;Boolean#gt;<br/>365 references · ~1.5 KB"]
    Y --> B["BooleanArray<br/>1 byte per day · 365 B"]
    Y --> S["Bitset in LongArray<br/>1 bit per day · 48 B"]
    S -.- Big["200,000 students: ~9.6 MB<br/>instead of ~290 MB"]
```

### Offline Content Belongs on Disk

Downloaded videos, PDFs, and quiz banks belong in files or a local database, not in memory. Load only the lesson being viewed. Index downloaded content so the app can find a lesson without loading every lesson's metadata into memory.

---

## 18. AI Example

On-device AI makes space complexity concrete, because model memory dominates everything else.

**KV cache memory grows linearly with context length** — O(n) in tokens:

```
KV cache bytes = 2 × layers × KV heads × head size × context tokens × bytes per value
                 (keys and values)
```

For an example model with 16 layers, 8 KV heads, head size 64, and 16-bit values:

| Context length | KV cache |
| -------------: | -------: |
| 1,024 tokens | 32 MB |
| 4,096 tokens | 128 MB |
| 16,384 tokens | 512 MB |

That's in addition to the weights — about 0.5 GB for a 1B-parameter model at 4 bits ([Ch. 01](../01-memory-fundamentals/README.md#18-ai-example)).

<!-- diagram: diagrams/14-kv-cache-size.mmd -->
```mermaid
flowchart TB
    F["KV cache bytes =<br/>2 × layers × KV heads × head size<br/>× context tokens × bytes per value"]
    F --> E["Example model · 16 layers · 8 KV heads<br/>head size 64 · 16-bit values"]
    E --> C1["1,024 tokens → 32 MB"]
    E --> C2["4,096 tokens → 128 MB"]
    E --> C3["16,384 tokens → 512 MB"]
```

The KV cache is itself a **time–space trade-off**: it spends O(n) memory so that each new token costs O(n) time instead of O(n²) ([Ch. 04](../04-big-o/README.md#18-ai-example)). Ways to control its size:

| Technique | Effect on memory |
| --------- | ---------------- |
| Cap the context window | Bounds the KV cache |
| Quantize the KV cache (16-bit → 8-bit) | Halves it |
| Models with fewer KV heads (grouped-query attention) | Shrinks it by design |
| Summarize old turns | Keeps context short in long conversations |

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a photo backup app, you would stream uploads from disk in chunks and decode only thumbnails at display size. |
| **Stripe** | If designing a mobile dashboard's report export, you would stream rows from the API straight to a file rather than building the report in memory. |
| **Adyen** | If designing a terminal app that logs every transaction, you would write logs to a bounded on-disk ring buffer instead of keeping them in memory. |
| **Razorpay** | If designing duplicate-payment protection in an SDK, you would remember only recent request IDs in a time-windowed set and rely on the server for history. |
| **Cashfree** | If designing a settlement viewer for large merchants, you would page settlement records from a local database instead of loading the full list. |
| **Physics Wallah** | If designing offline lecture downloads, you would keep videos on disk and load only the active lecture's metadata. |
| **Teachmint** | If designing attendance sync for whole schools, you would store attendance as compact bitsets and sync only what changed. |

---

## 20. Architecture Insight

A Staff Engineer asks of every feature: **is its memory bounded?**

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Speed vs memory | Caches, indexes, precomputed data | Streaming, recomputation, in-place |
| Simplicity vs boundedness | Load everything into a list | Paging, streaming, windowing |
| Exactness vs size | Exact sets and maps | Bloom filters, sketches, sampling |
| Readability vs compactness | Lists of rich objects | Primitive arrays, bitsets |

How experienced teams apply this:

* **Unbounded data never goes fully into memory.** Anything that grows with time or customer size — history, exports, logs, downloads — is streamed or paged.
* **Every cache and collection that grows has a bound.** Size limits, time windows, or LRU eviction, plus release on memory pressure.
* **Memory budgets per feature.** Especially for SDKs and AI features, measured on the lowest-end supported device.
* **Watch peak and churn separately.** Peak decides crashes; churn decides smoothness and battery.
* **Test at two data sizes.** If peak memory doubles when the data doubles, ask whether it should.

Experienced engineers ask:

> "What happens to this feature's memory when our biggest customer uses it for a year?"

---

## 21. Design Decision Lab

**Scenario:** The PayFlow SDK must block accidental double-submits: if the same payment request ID is sent twice, the second should be rejected on the device before it reaches the network. The SDK runs inside merchant apps for years, and a busy merchant's terminal may process thousands of payments a day.

**Should the team:**

* **Option A** — Persist every request ID ever sent in a `HashSet`, loaded into memory when the SDK starts?
* **Option B** — Keep request IDs from the last 24 hours in a time-windowed set, expire older entries, and rely on the server's idempotency check for anything older?

<!-- diagram: diagrams/15-dedupe-decision.mmd -->
```mermaid
flowchart TB
    S["Block accidental double-submits<br/>on the device"] --> D{"What to remember?"}
    D -->|"Option A"| A["Every request ID ever sent<br/>HashSet, persisted"]
    D -->|"Option B"| B["IDs from the last 24 hours<br/>windowed set, expired on access"]
    A --> AR["O(all payments ever)<br/>grows for the life of the install"]
    B --> BR["O(payments per day)<br/>bounded and small"]
```

**Discussion:** Option A is exact and simple, but its memory is O(all payments ever made on this install). After two years at 2,000 payments a day, that's about 1.5 million IDs — well over 100 MB as a `HashSet<String>`, loaded into the host app's memory on every start and growing forever. It's a memory leak with a slow fuse, inside someone else's app.

Option B bounds memory by recent activity: O(payments per day). Double-submits happen within seconds or minutes, so a 24-hour window covers the real risk, and the server's idempotency keys remain the source of truth for everything else.

Production SDKs choose **Option B**. If memory is still tight, a Bloom filter for the window cuts it further, with "maybe seen" confirmed by the server. The general rule: on-device memory should be bounded by **recent** activity, never by **total** history.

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

* Space complexity describes how much memory an algorithm needs as its input grows, using the same Big O notation as time.
* Auxiliary space is the extra memory an algorithm creates; "O(1) space" usually means O(1) auxiliary space.
* Peak live memory causes crashes; allocation churn causes GC work. Space complexity describes peak.
* Time adds across phases; space takes the maximum, if earlier phases release their memory.
* Hidden memory comes from copies, intermediate collections, boxing, closures, and recursion.
* Real bytes matter on mobile: `ArrayList<Int>` takes about 5× the memory of `IntArray`, and a bitset needs 8× less than `BooleanArray` (about 32× less than `List<Boolean>`).
* Streaming, paging, lazy sequences, rolling values, bitsets, and Bloom filters keep memory bounded.
* Anything that grows with time or customer size must be streamed, paged, or bounded — never loaded whole.

**Next chapters:** [Big O](../04-big-o/README.md) · [References](../06-references/README.md) · [Concurrency Basics](../07-concurrency-basics/README.md)

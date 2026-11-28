# Chapter 9 – Dynamic Arrays

> **Volume 2 – Data Structures**
>
> *"A dynamic array is a fixed array that knows when to move house."*

---

## 1. Introduction

EduVerse adds bulk student import: a school uploads a CSV, and the app parses it into a list before validating and saving.

```kotlin
val students = mutableListOf<Student>()
for (line in csv.lineSequence().drop(1)) {
    students.add(parseStudent(line))
}
```

Nobody knows how many students the file contains until it's been read. A fixed array from [Chapter 8](../01-arrays/README.md) would force a guess — too small and it overflows, too large and it wastes memory. Yet the code still needs everything arrays are good at: O(1) access by index, fast iteration, and compact storage.

`mutableListOf()` returns an `ArrayList` — a **dynamic array**. It's a fixed array with spare room. When the room runs out, it allocates a bigger array, copies everything across, and carries on.

For a school with 100,000 students, that happens **24 times** during the import, copying about **213,000** elements in total. That's only about two copies per student, which is why `add` is described as **amortized O(1)**. But if the import code knew the count up front, it could ask for the right size once and copy nothing at all.

This chapter explains how dynamic arrays grow, why the growth must be *geometric*, what that costs in time and memory, and how to use them well on every mobile platform.

<!-- diagram: diagrams/01-fixed-vs-dynamic.mmd -->
```mermaid
flowchart TB
    Import["Import students from a CSV<br/>count unknown until the end"]
    Import --> Fixed["Fixed array<br/>guess a size"]
    Import --> Dyn["Dynamic array<br/>ArrayList · Dart List · Swift Array"]
    Fixed --> FR["Too small → overflow<br/>too big → wasted memory"]
    Dyn --> DR["Grows automatically<br/>still O(1) access by index"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain size vs capacity, and how a dynamic array grows.
* Prove that appending is amortized O(1) with geometric growth, and O(n) with additive growth.
* Explain growth factors (1.5× vs 2×) and shrinking policies.
* Account for the memory cost of spare capacity and of the copy during a resize.
* Avoid quadratic patterns: removing from the front, modifying while iterating, and building lists by copying.
* Use capacity hints and the right variant (deque, small array maps) on each platform.

---

## 2. Why Was the Dynamic Array Invented?

### Two Imperfect Options

Before dynamic arrays became standard, programs mostly chose between:

| Structure | Strength | Weakness |
| --------- | -------- | -------- |
| Fixed array | O(1) index access, compact, cache-friendly | Size must be known in advance |
| Linked list | Grows one node at a time | O(n) index access, pointer overhead, cache-unfriendly |

Most real data — search results, imported rows, messages — has an unknown size but is accessed and iterated far more often than it's inserted into. Neither option fits.

### The Idea: Over-Allocate, Then Copy Rarely

A dynamic array keeps a fixed **backing array** that's usually larger than needed. Appends fill the spare slots. When the backing array is full, it's replaced with one that's a **constant factor larger**, and the elements are copied once.

Because each resize multiplies the capacity, resizes get exponentially rarer as the list grows. The occasional O(n) copy, spread over all the appends that came before it, costs O(1) per append.

The structure has been standard library material for decades: Smalltalk's `OrderedCollection`, C++'s `std::vector` (1994), Java's `Vector` (1996) and then `ArrayList` (1998). Today it's the default list type in nearly every language — Kotlin's `MutableList`, Dart's `List`, Swift's `Array`, and JavaScript's `Array` all behave this way.

> **Clarification:** "Dynamic array", "growable array", "array list", and "vector" all mean the same structure. It's different from a **linked list** ([next chapter](../03-linked-list/README.md)), which grows by linking separately allocated nodes.

---

## 3. Problem Statement

> **How can a collection grow without limit, while keeping O(1) indexing and array-speed iteration?**

### EduVerse

Imported rosters, quiz questions added by teachers, discussion replies loaded page by page, search results — all lists whose final size isn't known when they're created.

### PayFlow

Transaction history fetched in pages, settlement rows parsed from files, batched analytics events waiting to be uploaded — all grow over time, and some grow large enough that resize copies and spare capacity become visible in memory profiles.

### Engineering Challenge

| Application     | Growing list | What can go wrong |
| --------------- | ------------ | ----------------- |
| Messaging App   | Messages loaded as the user scrolls up | Inserting at the front shifts every message |
| Video Streaming | Recently watched list | Unbounded growth over months |
| FinTech App     | Paged transaction history | Repeated resizes of a large list; memory spikes |
| EdTech App      | Bulk roster import | Avoidable copies when the count is known |
| AI Assistant    | Generated tokens, conversation turns | Reallocating a huge buffer mid-answer |

Engineers must decide:

* Is the final size known, roughly known, or unknown?
* Will elements be added at the end, the front, or the middle?
* Should the list ever shrink?
* Is the list modified while it's being iterated, or shared between threads?

---

## 4. Internal Working

### Size and Capacity

A dynamic array tracks two numbers:

| Field | Meaning |
| ----- | ------- |
| **size** | How many elements the list contains — valid indexes are `0 until size` |
| **capacity** | How many elements the backing array can hold before it must grow |

`size ≤ capacity` always. The slots between them are spare room.

<!-- diagram: diagrams/02-size-vs-capacity.mmd -->
```mermaid
flowchart TB
    subgraph Backing["Backing array · capacity 8"]
        direction LR
        U0["A"] --- U1["B"] --- U2["C"] --- U3["D"] --- U4["E"] --- F0["·"] --- F1["·"] --- F2["·"]
    end
    Backing --> S["size = 5 · valid indexes 0..4"]
    Backing --> C["capacity = 8 · room for 3 more appends"]
```

### Append

```
add(x):
    if size == capacity:
        newArray = allocate(capacity × growthFactor)
        copy elements[0 until size] into newArray
        elements = newArray
    elements[size] = x
    size = size + 1
```

* **With room** (the common case): one write — O(1).
* **When full**: allocate, copy all `size` elements, then write — O(n).

<!-- diagram: diagrams/03-append-with-room.mmd -->
```mermaid
flowchart TB
    A["add(F)"] --> Q{"size < capacity?"}
    Q -->|"yes · 5 < 8"| W["elements[5] = F<br/>size = 6"]
    W --> O["O(1)"]
```

<!-- diagram: diagrams/04-append-resize.mmd -->
```mermaid
flowchart TB
    A["add(I) · size 8 = capacity 8"] --> N["Allocate new array<br/>capacity 12 (1.5×)"]
    N --> C["Copy 8 elements across · O(n)"]
    C --> Sw["Point to the new array<br/>old one becomes garbage"]
    Sw --> W["elements[8] = I · size 9"]
```

### Growth Factors in Practice

| Implementation | Growth |
| -------------- | ------ |
| Java / Kotlin `ArrayList` (JVM, Android) | 1.5× (`old + old / 2`); first add allocates 10 slots |
| C++ `std::vector` | 2× in libstdc++ and libc++, 1.5× in MSVC |
| Swift `Array` | Roughly doubles |
| Dart `List`, JavaScript arrays | Grow geometrically (exact factor is an engine detail) |

Why 1.5× instead of 2×? A smaller factor wastes less spare capacity, and with any factor below about 1.618 (the golden ratio), the memory freed by earlier backing arrays can eventually add up to enough for a new one, which helps allocators reuse memory. A larger factor means fewer resizes. Both are amortized O(1).

### Other Operations

| Operation | What happens |
| --------- | ------------ |
| `get(i)` / `set(i, x)` | Bounds-check `i < size` (not capacity), then direct array access |
| `add(i, x)` | Grow if needed, shift elements `i until size` right, write |
| `removeAt(i)` | Shift elements after `i` left; size − 1 |
| `removeLast()` | size − 1; no shifting |
| `clear()` | size = 0 (Java also nulls out references so the GC can reclaim the objects); capacity is kept |

### Does It Shrink?

Java's `ArrayList` never shrinks on its own — after removing 99% of elements, the big backing array remains until you call `trimToSize()`. Swift's `removeAll(keepingCapacity:)` lets you choose.

If a dynamic array *does* shrink automatically, the threshold matters. Halving when the list is **half** full causes **thrashing**: at the boundary, add → grow, remove → shrink, add → grow… every operation costs O(n). The standard fix is to shrink when the list falls to **a quarter** full, so many operations must happen between resizes.

<!-- diagram: diagrams/09-shrink-thrashing.mmd -->
```mermaid
flowchart TB
    Bad["Grow when full · shrink when half full"]
    Bad --> BL["At the boundary: add → grow, remove → shrink,<br/>add → grow … O(n) every operation"]
    Good["Grow when full · shrink when a quarter full"]
    Good --> GL["After any resize, many operations<br/>must happen before the next one"]
```

---

## 5. Dynamic Array Representation

### Inside `java.util.ArrayList`

| Field | Purpose |
| ----- | ------- |
| `Object[] elementData` | The backing array (capacity = its length) |
| `int size` | Number of elements in use |
| `int modCount` | Incremented on structural changes; used to detect modification during iteration |

Because the backing array is `Object[]`, an `ArrayList<Int>` holds references to boxed `Integer`s — the same boxing cost as `Array<Int>` ([Chapter 8](../01-arrays/README.md#5-array-representation)). For large numeric data, use a primitive array, or grow an `IntArray` yourself.

### How Much Memory Is Spare?

Right after a resize by factor f, the list is about 1/f full:

| Growth factor | Worst-case unused capacity |
| ------------- | -------------------------: |
| 1.5× | about 33% |
| 2× | about 50% |

For the 100,000-student import, the final `ArrayList` has capacity 106,710 — only about 6% spare in this case, but a list that had just crossed a resize threshold could be a third empty.

### Modifying While Iterating

A for-each loop uses an iterator that walks indexes in order. If the list is structurally modified during the loop, elements shift under the iterator, which could skip or repeat elements. `ArrayList` detects this with `modCount` and throws `ConcurrentModificationException`; Dart throws `ConcurrentModificationError`.

```kotlin
// ❌ Throws ConcurrentModificationException
for (s in students) if (s.hasLeft) students.remove(s)

// ✅ One pass that compacts the array
students.removeAll { it.hasLeft }
```

<!-- diagram: diagrams/10-iterator-invalidation.mmd -->
```mermaid
flowchart TB
    L["for (s in students) if (s.left) students.remove(s)"]
    L --> Shift["remove shifts later elements left"]
    Shift --> Skip["The iterator's position is now wrong<br/>it could skip an element"]
    Skip --> CME["JVM: ConcurrentModificationException<br/>Dart: ConcurrentModificationError"]
    CME --> Fix["Fix: removeAll { } / removeWhere / iterator.remove()"]
```

> **Note:** The exception is a best-effort bug detector for a single thread, not thread safety. `ArrayList` is not safe to modify from multiple threads ([Ch. 07](../../01-computer-science-foundations/07-concurrency-basics/README.md)).

---

## 6. Step-by-Step Execution

Let's append 13 elements to a dynamic array that starts with capacity 4 and grows by 1.5× (`new = old + old / 2`).

**Step 1 — Appends 1–4.** Capacity 4. Each append writes into a free slot. Copies so far: **0**.

**Step 2 — Append 5.** Size 4 = capacity 4. Allocate capacity 4 + 2 = **6**, copy 4 elements, write the 5th. Copies so far: **4**.

**Step 3 — Append 6.** Room available. Write. Copies: 4.

**Step 4 — Append 7.** Size 6 = capacity 6. Allocate 6 + 3 = **9**, copy 6, write. Copies: **10**.

**Step 5 — Appends 8–9.** Room available. Copies: 10.

**Step 6 — Append 10.** Size 9 = capacity 9. Allocate 9 + 4 = **13**, copy 9, write. Copies: **19**.

**Step 7 — Appends 11–13.** Room available. Final: size 13, capacity 13.

13 appends cost 13 writes plus 19 copies — about 2.5 operations per append. As the list grows, that ratio settles near a constant (about 3 for a 1.5× factor).

<!-- diagram: diagrams/05-growth-trace.mmd -->
```mermaid
flowchart TB
    C4["capacity 4<br/>appends 1–4: no copies"] --> C6["full → capacity 6<br/>copy 4"]
    C6 --> C9["full → capacity 9<br/>copy 6"]
    C9 --> C13["full → capacity 13<br/>copy 9"]
    C13 -.- N["Each resize copies more,<br/>but happens after proportionally more appends"]
```

At real scale, filling an `ArrayList` with 100,000 elements causes 24 resizes and 213,413 copies. With 1,000,000 elements: 30 resizes and about 2.4 million copies. The copies grow linearly with n, so the cost per append stays constant.

---

## 7. Time Complexity

| Operation | Complexity | Why |
| --------- | ---------: | --- |
| `get(i)` / `set(i, x)` | O(1) | Direct array access |
| `add(x)` at the end | O(1) amortized, O(n) worst case | Occasional resize |
| `add(0, x)` / `add(i, x)` | O(n − i) | Shift elements right |
| `removeAt(0)` / `removeAt(i)` | O(n − i) | Shift elements left |
| `removeLast()` | O(1) | No shifting |
| `contains(x)` / `indexOf(x)` | O(n) | Linear scan |
| Iterate | O(n) | Contiguous backing array |
| `clear()` | O(n) on the JVM (nulls references), O(1) for primitives | Capacity kept |

### Why Geometric Growth Gives O(1) Amortized

**Aggregate argument (doubling).** Starting from capacity 1, appending n elements causes resizes when the size reaches 1, 2, 4, …, 2ᵏ, where 2ᵏ < n. The copies total 1 + 2 + 4 + … + 2ᵏ = 2ᵏ⁺¹ − 1 < 2n. Adding the n writes, the total work is less than 3n — so the average per append is constant. (For n = 5: resizes copy 1 + 2 + 4 = 7 elements, plus 5 writes = 12 < 15.)

**Accounting argument.** Charge every append 3 units: 1 pays for writing it, and 2 are saved. When the array doubles from capacity k to 2k, the k/2 elements added since the last resize have saved k units — exactly enough to copy all k elements. The bank never goes negative, so each append costs O(1) amortized.

<!-- diagram: diagrams/07-accounting.mmd -->
```mermaid
flowchart TB
    P["Charge 3 units per append (doubling)"]

    subgraph Split["Where the 3 units go"]
        direction TB
        W["1 · write this element now"]
        S1["1 · saved to copy this element later"]
        S2["1 · saved to copy an older element later"]
        W ~~~ S1 ~~~ S2
    end

    P --> Split
    Split --> R["At each resize, the savings cover every copy"]
    R --> O["Constant cost per append · amortized O(1)"]
```

### Why Additive Growth Is a Trap

Growing by a **constant** amount k (say +10) means a resize every k appends, and each resize copies everything:

```
copies ≈ k + 2k + 3k + … + n ≈ n² / (2k)
```

| Growth policy | Resizes for 100,000 appends | Element copies |
| ------------- | --------------------------: | -------------: |
| ×1.5 (`ArrayList`) | 24 | ~213,000 |
| ×2 (starting at 1) | 17 | ~131,000 |
| +1,000 | ~100 | ~5 million |
| +10 | ~10,000 | ~500 million |

Additive growth makes each append O(n) on average and the whole build O(n²). Any hand-written growable buffer must grow by a factor.

<!-- diagram: diagrams/06-geometric-vs-additive.mmd -->
```mermaid
flowchart TB
    G["Fill to 100,000 items"]
    G --> Geo["Grow ×1.5 each time<br/>24 resizes · ~213,000 copies"]
    G --> Add["Grow +10 each time<br/>~10,000 resizes · ~500 million copies"]
    Geo --> GR["Amortized O(1) per append"]
    Add --> AR["O(n) per append on average<br/>O(n²) in total"]
```

> **Real hardware caveat:** "Amortized O(1)" is an average. One specific append can trigger an O(n) copy of a large list. In a UI frame or a latency-sensitive path, that spike can matter — preallocate when you can.

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| Elements | O(n) |
| Spare capacity | Up to ~33% (1.5×) or ~50% (2×) extra after a resize |
| During a resize | Old and new arrays coexist: about n + 1.5n = **2.5n** slots momentarily |
| After removing most elements | Capacity stays high until trimmed (JVM) |

<!-- diagram: diagrams/08-peak-during-resize.mmd -->
```mermaid
flowchart TB
    Old["Old array · n slots"] --> Copy["Copying…"]
    New["New array · 1.5n slots"] --> Copy
    Copy --> Peak["Momentary peak ≈ 2.5n slots"]
    Peak --> After["Old array freed · 1.5n slots remain"]
```

That momentary 2.5× peak is why growing a very large list can trigger an `OutOfMemoryError` even when the final list would fit ([Ch. 05 – peak memory](../../01-computer-science-foundations/05-space-complexity/README.md#4-internal-working)).

### Capacity Hints

When you know (or can estimate) the final size, reserve it once:

| Platform | Reserve capacity |
| -------- | ---------------- |
| Kotlin / Java | `ArrayList<T>(expectedSize)`, `ensureCapacity(n)`, `buildList(capacity) { … }` |
| Swift | `reserveCapacity(n)` |
| Dart | No capacity API — `List.filled(n, x)` or `List.generate(n, …)` when the size is known |
| JavaScript | No capacity API — typed arrays when the size is fixed |

And to release unused capacity: `trimToSize()` (JVM), or create a new list from the old one.

---

## 9. Advantages and Risks

**Advantages:**

* O(1) indexing and array-speed iteration, with automatic growth.
* Amortized O(1) appends at the end.
* Compact compared with linked structures — no per-element node objects.
* The default list type in every mobile language, with rich standard APIs.

**Risks:**

* **Front insertion and removal** — `add(0, x)` and `removeAt(0)` are O(n); in a loop, O(n²).
* **Latency spikes** — an individual append can copy the whole list.
* **Memory spikes** — 2.5× momentary peak during a large resize; spare capacity that's never released.
* **Modification during iteration** — `ConcurrentModificationException` / `ConcurrentModificationError`.
* **Quadratic immutable builds** — `list = list + item` in a loop copies the whole list every time.
* **Boxing** — `ArrayList<Int>` stores references to boxed numbers.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Parses a roster. If the header states the count, reserve it once: no resizes, no copies. */
fun parseRoster(lines: List<String>, declaredCount: Int?): List<Student> {
    val students = ArrayList<Student>(declaredCount ?: 16)
    for (line in lines) students.add(parseStudent(line))
    return students
}

/** buildList: mutable while building, read-only afterwards. */
fun activeIds(students: List<Student>): List<String> = buildList(students.size) {
    for (s in students) if (!s.hasLeft) add(s.id)
}

/** Processing items in arrival order: ArrayDeque, not removeAt(0). */
fun drain(queue: ArrayDeque<UploadTask>) {
    while (queue.isNotEmpty()) {
        val task = queue.removeFirst()     // O(1) — a circular array, no shifting
        task.run()
    }
}
```

What happens internally:

* `ArrayList(capacity)` allocates the backing array once. With an accurate count, the list never resizes.
* `buildList(capacity)` gives you a `MutableList` inside the block and returns it as a read-only `List` — the efficient way to build immutable results ([Ch. 06](../../01-computer-science-foundations/06-references/README.md)).
* `ArrayDeque` is a **circular** dynamic array: it tracks a head index, so adding or removing at either end is O(1) amortized. `removeAt(0)` on an `ArrayList` would shift every remaining element.

<!-- diagram: diagrams/11-arraydeque.mmd -->
```mermaid
flowchart TB
    subgraph Ring["backing array · capacity 8"]
        direction LR
        S0["E"] --- S1["F"] --- S2["·"] --- S3["·"] --- S4["·"] --- S5["B"] --- S6["C"] --- S7["D"]
    end
    H["head = 5"] --> Ring
    Ring --> Ops["addFirst / removeFirst / addLast / removeLast<br/>O(1) amortized · no shifting"]
```

---

## 11. Dart Example

```dart
import 'dart:collection';

void main() {
  // Default lists are growable dynamic arrays.
  final ids = <String>[];
  for (var i = 0; i < 5; i++) {
    ids.add('S$i');                       // amortized O(1)
  }

  // Known size? Create it at that size instead of growing.
  final scores = List<int>.filled(50, 0);              // growable: false by default
  final squares = List<int>.generate(10, (i) => i * i);

  // Removing during iteration throws — use removeWhere.
  ids.removeWhere((id) => id.endsWith('3'));

  // Front removals in a loop: use a queue, not removeAt(0).
  final uploads = ListQueue<String>.of(['a', 'b', 'c']);
  while (uploads.isNotEmpty) {
    print(uploads.removeFirst());          // O(1)
  }

  print('${ids.length} ${scores.length} ${squares.last}');   // 4 50 81
}
```

* Dart's growable `List` is a dynamic array; there's no public capacity API, so prefer `List.filled` / `List.generate` when the length is known.
* Adding or removing elements while iterating with `for-in` throws `ConcurrentModificationError`.
* `ListQueue` (from `dart:collection`) is a circular buffer with O(1) operations at both ends.

---

## 12. Android Example

**Paged lists.** With the Paging 3 library or a manual "load more", each page is appended to the existing list. When the adapter receives a new list, `DiffUtil` compares it with the old one ([Ch. 04](../../01-computer-science-foundations/04-big-o/README.md#12-android-example)) — append pages to the end rather than inserting at the front, which would shift every item.

**`ArrayMap` and `ArraySet`.** AndroidX provides `ArrayMap` and `ArraySet`: maps and sets stored in growable arrays — a sorted array of hashes and an interleaved key/value array. Lookups use binary search (O(log n)), and inserts shift elements, but they use far less memory than `HashMap`'s per-entry objects. They're designed for small collections — up to a few hundred entries — such as bundles of options or per-screen state.

<!-- diagram: diagrams/12-arraymap.mmd -->
```mermaid
flowchart TB
    M["ArrayMap#lt;String, Int#gt;"]
    M --> H["hashes: sorted IntArray<br/>binary search · O(log n)"]
    M --> KV["array: key0, value0, key1, value1, …"]
    H --> T["Far less memory than HashMap<br/>slower for large maps"]
```

```kotlin
val selectedFilters = ArrayMap<String, Boolean>()
selectedFilters["unpaid"] = true
selectedFilters["this_week"] = false
println(selectedFilters["unpaid"])   // true — binary search over the sorted hashes
```

**Reuse buffers in hot paths.** For per-frame work (drawing, audio, sensor batches), allocate a list once, `clear()` it each frame, and refill it. `clear()` keeps the capacity, so no reallocations happen after warm-up.

---

## 13. Flutter Example

```dart
class TransactionFeed extends ChangeNotifier {
  final List<Txn> _items = [];
  List<Txn> get items => List.unmodifiable(_items);

  /// Appends a page in place: amortized O(page size).
  void appendPage(List<Txn> page) {
    _items.addAll(page);
    notifyListeners();
  }
}

class Txn {
  const Txn(this.id);
  final String id;
}
```

* Notifying listeners after an in-place `addAll` works with `ChangeNotifier`, which doesn't compare values. With `ValueNotifier`, you'd need a new list each time ([Ch. 06](../../01-computer-science-foundations/06-references/README.md#13-flutter-example)).
* The immutable alternative — `_items = [..._items, ...page]` — copies the whole list on every page. That's fine for a few hundred items but O(n²) over a long scrolling session.
* Exposing `List.unmodifiable(_items)` creates a copy on each read. For very large lists, `UnmodifiableListView(_items)` wraps without copying.

<!-- diagram: diagrams/13-immutable-append.mmd -->
```mermaid
flowchart TB
    Loop["repeat n times: list = list + item"]
    Loop --> Each["Each step copies the current list<br/>1 + 2 + … + n"]
    Each --> Total["O(n²) total"]
    Loop --> Better["Build mutably, then expose read-only<br/>buildList { } · one O(n) pass"]
```

---

## 14. iOS Example

```swift
var students: [Student] = []
students.reserveCapacity(declaredCount)     // one allocation if the count is known

for line in lines {
    students.append(Student(line: line))    // amortized O(1)
}
print(students.count, students.capacity)

students.removeAll(keepingCapacity: true)   // reuse the buffer for the next import
```

* Swift's `Array` is a dynamic array with value semantics. Its documentation describes `append` as amortized O(1) and `insert(_:at:)` / `remove(at:)` as O(n).
* **Copy-on-write:** if two variables share the same buffer and one appends, Swift first copies the entire buffer — an O(n) step hidden inside an "O(1)" append. Avoid mutating arrays that other variables or closures still reference.
* Arrays grow by roughly doubling. `capacity` shows the current backing size, and `reserveCapacity(_:)` avoids repeated growth.
* For large numeric buffers in tight loops, `withUnsafeMutableBufferPointer` avoids repeated bounds checks.

---

## 15. React Native Example

```ts
// push: amortized O(1). unshift / shift / splice at the front: O(n).
const feed: Txn[] = [];
feed.push(...page);                       // append a page

// Building results: push into one array, don't spread in a loop.
function ids(txns: Txn[]): string[] {
  const out: string[] = [];
  for (const t of txns) out.push(t.id);   // O(n) total
  return out;
}

// Known length and numeric data: allocate once.
const amounts = new Float64Array(txnCount);
```

* JavaScript arrays are dynamic arrays. `push` and `pop` are amortized O(1); `unshift`, `shift`, and `splice` near the front shift every element.
* `new Array(n)` creates an array with **holes** (empty slots), not zeros; prefer `Array.from({ length: n }, …)` or `new Array(n).fill(0)` when you need values.
* React state updates often use `[...prev, ...page]` — a full copy per update. It's correct and usually fine, but very long lists updated frequently should be paginated or virtualized.

---

## 16. FinTech Example

### Use Size Hints from the Server

PayFlow's transaction history API returns pages of 50, plus a `totalCount`. When the app needs the full list in memory (for example, to build a monthly summary), it can reserve the right capacity once:

```kotlin
suspend fun loadAll(api: TxnApi, month: YearMonth): List<Txn> {
    val first = api.page(month, cursor = null)
    val all = ArrayList<Txn>(first.totalCount)       // reserve once
    all.addAll(first.items)
    var cursor = first.nextCursor
    while (cursor != null) {
        val page = api.page(month, cursor)
        all.addAll(page.items)
        cursor = page.nextCursor
    }
    return all
}
```

If the data doesn't need to be in memory all at once, stream it instead ([Ch. 05](../../01-computer-science-foundations/05-space-complexity/README.md#6-step-by-step-execution)).

### Bound Growing Buffers

Analytics events and logs queued for upload are dynamic arrays that grow until flushed. Without a cap, an offline device grows them forever. Set a maximum size, drop or sample beyond it, and flush in batches.

### Reuse, Don't Reallocate

A batch uploader that builds a request body every few seconds can keep one `ArrayList` and `clear()` it after each upload, keeping its warmed-up capacity instead of growing a new list from 10 each time.

---

## 17. EdTech Example

| EduVerse situation | Dynamic array decision |
| ------------------ | ---------------------- |
| Bulk roster import with a count in the header | `ArrayList(count)` — zero resizes |
| Teacher reorders 30 quiz questions | Plain list; O(n) shifting of 30 items is negligible |
| Discussion replies loaded as the user scrolls down | Append pages to the end |
| Older chat messages loaded when scrolling up | Prepend with `addAll(0, page)` once per page, or a deque — never one-by-one `add(0, x)` |
| Students removed after validation | `removeAll { it.invalid }` — one pass, no exception |

Small lists forgive almost anything. The decisions above matter when lists reach thousands of items, or when operations run per keystroke or per frame.

---

## 18. AI Example

* **Generated tokens** accumulate in a growable buffer as the model streams its answer. A `StringBuilder` (a dynamic array of characters) or an `ArrayList<Int>` of token IDs grows with amortized O(1) appends.
* **The KV cache is usually preallocated**, not grown. Growing a buffer of hundreds of megabytes means copying all of it and briefly holding about 2.5× the memory — a stall in the middle of an answer, and a likely out-of-memory kill on a phone. Runtimes reserve the cache for the maximum context at session start, so failures happen up front ([Ch. 05](../../01-computer-science-foundations/05-space-complexity/README.md#18-ai-example)).
* **Conversation history** is an append-only list of turns. Old turns are summarized or dropped to keep the prompt within the context window, rather than shifting elements on every message.

<!-- diagram: diagrams/14-kv-cache-prealloc.mmd -->
```mermaid
flowchart TB
    KV["KV cache for up to 4,096 tokens"]
    KV --> Grow["Grow as tokens arrive"]
    KV --> Pre["Reserve full size at session start"]
    Grow --> GR["Copies of hundreds of MB<br/>2.5× peak during a resize · stalls mid-answer"]
    Pre --> PR["One allocation · steady latency<br/>fails early if memory is short"]
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a contacts sync that downloads tens of thousands of entries, you would size the list from the server's count to avoid repeated resizes. |
| **Stripe** | If designing an SDK's analytics queue, you would cap the growable buffer and flush in batches so offline devices don't grow it forever. |
| **Adyen** | If designing a terminal's transaction log in memory, you would use a ring buffer or a capped list rather than an ever-growing array. |
| **PhonePe** | If designing transaction history pagination, you would append pages to the end of the list instead of rebuilding it. |
| **Razorpay** | If designing a batch request builder, you would reuse one cleared list per batch to keep its capacity warm. |
| **Physics Wallah** | If designing chat for live classes, you would prepend older messages one page at a time rather than one message at a time. |
| **Teachmint** | If designing bulk student imports, you would preallocate from the row count and remove invalid rows with a single filtering pass. |

---

## 20. Architecture Insight

A Staff Engineer treats the dynamic array as the default collection — and knows exactly where its costs hide.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Convenience vs predictability | Let the list grow | Reserve capacity up front |
| Memory vs resizes | Large growth factor — fewer copies, more spare space | Small factor — less waste, more copies |
| Immutability vs cost | New list per update — safe, O(n) each | Mutate privately, expose read-only views |
| End vs front operations | Dynamic array | Deque (circular array) |

How experienced teams apply this:

* **Default to the dynamic array** — but pass capacity hints when the size is known.
* **Never build lists by repeated copying** (`list + item` in a loop); build mutably, expose read-only.
* **Use a deque for queues.** `removeAt(0)` in a loop is a quadratic bug.
* **Cap every list that grows with time** — logs, events, caches, histories.
* **Watch for latency and memory spikes** from resizing very large lists; preallocate large buffers.

Experienced engineers ask:

> "Do we know how big this will get — and are we adding at the end?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's district admin imports a CSV of 100,000 students on a mid-range phone. The file's header row states the number of records. The import parses each row into a `Student` object and keeps them all in a list for validation before saving.

**Should the team:**

* **Option A** — Use `mutableListOf()` and let it grow as rows are parsed?
* **Option B** — Read the count from the header and create `ArrayList(count)` before parsing?

<!-- diagram: diagrams/15-preallocate-decision.mmd -->
```mermaid
flowchart TB
    S["Import 100,000 students<br/>count known from the file header"] --> D{"How to build the list?"}
    D -->|"Option A"| A["mutableListOf() and append"]
    D -->|"Option B"| B["ArrayList(100_000) and append"]
    A --> AR["24 resizes · ~213,000 copies<br/>2.5× peak at the last resize"]
    B --> BR["0 resizes · 0 copies<br/>exactly the memory needed"]
```

**Discussion:** Option A works and is amortized O(1) per row, but it isn't free: 24 resizes copy about 213,000 references, generate 24 discarded backing arrays for the garbage collector, and at the final resize the old and new arrays briefly coexist — about 2.5× the final array's size in memory, at the moment the phone is already holding 100,000 student objects.

Option B allocates the backing array once, at exactly the right size. No copies, no garbage arrays, no spike. If the header turns out to be wrong, the list still grows correctly — the hint is an optimization, not a limit.

Production apps choose **Option B** whenever a reliable size hint exists, and fall back to normal growth otherwise. The broader rule: amortized O(1) is great on average, but when you know the size, don't make the computer guess.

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

* A dynamic array is a fixed backing array with spare capacity; size counts used slots, capacity counts all slots.
* Appending writes into spare capacity in O(1); when full, it allocates a larger array and copies everything — O(n).
* Geometric growth (×1.5 or ×2) makes appends amortized O(1); additive growth (+k) makes building a list O(n²).
* Filling an `ArrayList` with 100,000 elements takes 24 resizes and ~213,000 copies — about two per element.
* Spare capacity wastes up to ~33% (1.5×) or ~50% (2×), and a resize briefly needs ~2.5× the memory.
* Front insertion/removal is O(n); use a deque (circular dynamic array) for queues.
* Don't modify a list while iterating it; don't build lists by repeated copying.
* Reserve capacity when the size is known; cap lists that grow over time.

**Next chapters:** [Arrays](../01-arrays/README.md) · [Linked List](../03-linked-list/README.md) · [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md)

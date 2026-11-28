# Chapter 8 – Arrays

> **Volume 2 – Data Structures**
>
> *"An array is memory with a promise: every slot the same size, every slot right next to the last."*

---

## 1. Introduction

EduVerse is building its quiz player. A quiz has exactly 50 questions, and students can jump to any question from a grid of numbered buttons.

The first prototype stores answers as a list of objects and searches it:

```kotlin
data class Answer(val questionNo: Int, val choice: Int)

val answers = mutableListOf<Answer>()
fun answerFor(q: Int): Answer? = answers.find { it.questionNo == q }   // scans the list
```

It works, but it's the wrong shape for the data. The questions are **numbered 1 to 50** and the count is **fixed**. That's exactly what an array is for:

```kotlin
val answers = IntArray(50) { -1 }       // -1 = not answered yet
fun answerFor(q: Int): Int = answers[q - 1]   // one step, for any question
```

Jumping to question 37 now takes one address calculation instead of a search. Saving an answer is one write. The whole quiz state is 200 bytes in one contiguous block.

The **array** is the oldest and most fundamental data structure. It's also the foundation for almost every other: dynamic lists, hash tables, heaps, stacks, queues, and the tensors behind every AI model are built on arrays.

[Chapter 1](../../01-computer-science-foundations/01-memory-fundamentals/README.md#why-contiguous-memory-matters) showed why contiguous memory allows O(1) indexing, and [Chapter 2](../../01-computer-science-foundations/02-cpu-cache/README.md) showed why it's fast in practice. This chapter treats the array as a data structure: its operations, their costs, and the techniques built on it.

<!-- diagram: diagrams/01-quiz-answers-by-index.mmd -->
```mermaid
flowchart TB
    Q["Student jumps to question 37"]
    Q --> A["Array: answers[36]<br/>one address calculation"]
    Q --> L["List of answer objects<br/>search until questionNo == 37"]
    A --> AR["O(1)"]
    L --> LR["O(n)"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Define an array and explain why indexing is O(1).
* Explain the cost of every array operation: access, update, search, insert, delete, and traversal.
* Represent 2D data as an array of arrays or as one flattened array.
* Explain bounds checking and why arrays start at index 0.
* Use core array techniques: binary search, prefix sums, in-place reversal, ring buffers, and sparse arrays.
* Choose between arrays and other structures based on the operations you need.
* Recognize arrays inside platform APIs and AI tensors.

---

## 2. Why Was the Array Invented?

### The Problem: Many Values of the Same Kind

Early scientific programs worked with vectors and matrices — hundreds of numbers of the same type that had to be processed in loops. Naming each value separately (`x1`, `x2`, `x3`, …) doesn't scale, and code can't loop over separate names.

### The Idea: One Name, Numbered Slots

An array gives a group of same-type values **one name** and lets the program select an element by **number**. Because every element has the same size and they're stored next to each other, the address of element i is simply:

```
address = base + i × elementSize
```

Hardware supported this directly. Processors have had *indexed addressing modes* — load from "base register plus index times size" — since early mainframes, so array access compiles to a single instruction.

FORTRAN (1957), one of the first high-level languages, made arrays central with its `DIMENSION` statement, because the scientific computing it was built for is mostly arrays and loops. Nearly every language since has arrays.

### Why Indexes Start at 0

The index is an **offset** from the start of the array. The first element is 0 elements past the start, so its index is 0. That keeps the address formula free of a `− 1`, which is why C, Java, Kotlin, Swift, Dart, and JavaScript all use zero-based indexing.

> **Clarification:** In this chapter, **array** means a fixed-size, contiguous block — `IntArray`, `Array<T>`, Swift's storage, a typed array. Growable lists (`ArrayList`, Dart `List`, Swift `Array`, JavaScript arrays) are built on top of fixed arrays; the next chapter, [Dynamic Arrays](../02-dynamic-arrays/README.md), explains how.

---

## 3. Problem Statement

> **How can a program store many values of the same type so that any one of them can be reached instantly?**

### EduVerse

Quiz answers indexed by question number, a weekly timetable of days × periods, daily attendance for a term, a student's marks per subject — all fixed-size, numbered data.

### PayFlow

The last 20 transaction amounts for a velocity check, a sorted table of card BIN ranges, pixel buffers for a QR code, and byte arrays for encrypted payloads — all naturally arrays.

### Engineering Challenge

| Application     | Data that fits an array |
| --------------- | ----------------------- |
| Messaging App   | Image bytes, audio samples, emoji lookup tables |
| Video Streaming | Frame pixel buffers, decoded audio |
| FinTech App     | Recent-transaction window, BIN ranges, byte buffers for crypto |
| EdTech App      | Quiz answers, timetables, attendance by day |
| AI Assistant    | Tensors, embeddings, token IDs |

Engineers must decide:

* Is the data numbered and fixed-size — or does it grow, shrink, and get inserted into?
* Which operations dominate: random access, iteration, or insertion?
* Is the data dense (most slots used) or sparse?
* Should 2D data be an array of rows or one flattened array?

---

## 4. Internal Working

### Definition

An array is a collection of elements that are:

| Property | Meaning | Consequence |
| -------- | ------- | ----------- |
| **Fixed size** | Length set at creation | No growing or shrinking in place |
| **Same type** | Every slot has the same size | The address formula works |
| **Contiguous** | Slots are adjacent in memory | O(1) indexing; cache-friendly iteration |
| **Indexed from 0** | Elements are selected by position | `a[0]` … `a[length − 1]` |

<!-- diagram: diagrams/02-array-definition.mmd -->
```mermaid
flowchart TB
    subgraph Arr["marks: IntArray(5)"]
        direction LR
        E0["[0]<br/>72"] --- E1["[1]<br/>88"] --- E2["[2]<br/>95"] --- E3["[3]<br/>61"] --- E4["[4]<br/>79"]
    end
    Arr --> P1["Fixed size · 5 slots"]
    Arr --> P2["Same type · 4 bytes each"]
    Arr --> P3["Contiguous · no gaps"]
```

### Access: One Calculation

```
marks[3]  →  address = base + 3 × 4  →  one memory read
```

No searching. The cost is the same for `marks[0]` and `marks[999_999]`.

<!-- diagram: diagrams/03-address-calculation.mmd -->
```mermaid
flowchart TB
    Req["marks[3]"] --> F["address = base + index × elementSize"]
    F --> N["= 0x1000 + 3 × 4 = 0x100C"]
    N --> Load["One memory read"]
    F -.- Zero["Index 0 → offset 0<br/>that's why arrays start at 0"]
```

### Bounds Checking

If the index is outside `0 ..< length`, the formula would point at memory that doesn't belong to the array. C reads or writes it anyway — a classic source of crashes and security holes. Managed languages check every access:

| Language | Out-of-bounds access |
| -------- | -------------------- |
| Kotlin / Java | `ArrayIndexOutOfBoundsException` |
| Swift | Runtime trap ("Index out of range") — the app crashes |
| Dart | `RangeError` |
| JavaScript | Returns `undefined` for reads; writes can create holes |

The check costs a comparison per access, and optimizing compilers remove it when they can prove the index is in range — for example in a `for (i in arr.indices)` loop.

<!-- diagram: diagrams/04-bounds-check.mmd -->
```mermaid
flowchart TB
    Req["marks[i]"] --> C{"0 ≤ i < length?"}
    C -->|"yes"| Read["Read base + i × size"]
    C -->|"no"| Err["Error instead of reading<br/>someone else's memory"]
    Err --> K["Kotlin: ArrayIndexOutOfBoundsException<br/>Swift: trap · Dart: RangeError<br/>JavaScript: undefined"]
```

### Insertion and Deletion

Because elements must stay contiguous and in order, inserting or deleting in the middle **shifts** everything after it.

**Insert at index i** (with spare capacity): move elements `i … n−1` one slot right, starting from the end, then write the new value at i.

**Delete at index i:** move elements `i+1 … n−1` one slot left, closing the gap.

A fixed array can't grow, so "inserting" into a full array means allocating a bigger array and copying everything — the job of a dynamic array.

### Two-Dimensional Arrays

Two common layouts:

| Layout | Kotlin | Memory | Index |
| ------ | ------ | ------ | ----- |
| **Array of arrays** | `Array<IntArray>` | An outer array of references to separate row arrays; rows can differ in length ("jagged") | `grid[r][c]` |
| **Flattened, row-major** | `IntArray(rows * cols)` | One contiguous block, row after row | `grid[r * cols + c]` |

The flattened form is one allocation, has no per-row object overhead, and is fully contiguous — the layout used for images, matrices, and tensors. Iterate it in row order to stay cache-friendly ([Ch. 02](../../01-computer-science-foundations/02-cpu-cache/README.md#6-step-by-step-execution)).

<!-- diagram: diagrams/07-row-major.mmd -->
```mermaid
flowchart TB
    subgraph Grid["Timetable 3 days × 4 periods"]
        direction TB
        R0["day 0: P0 P1 P2 P3"]
        R1["day 1: P0 P1 P2 P3"]
        R2["day 2: P0 P1 P2 P3"]
    end
    Grid --> Flat["One IntArray(12)<br/>day0 · day1 · day2 back to back"]
    Flat --> Idx["index = day × 4 + period<br/>day 2, period 1 → 9"]
```

<!-- diagram: diagrams/08-array-of-arrays.mmd -->
```mermaid
flowchart TB
    Outer["grid: Array#lt;IntArray#gt;<br/>3 references"]
    Outer --> R0["row 0: IntArray(4)"]
    Outer --> R1["row 1: IntArray(4)"]
    Outer --> R2["row 2: IntArray(2)<br/>rows can differ · 'jagged'"]
    R2 -.- N["Rows are separate objects<br/>not guaranteed to be adjacent in memory"]
```

---

## 5. Array Representation

### Inside an Array Object (JVM / ART)

| Part | Size (typical, ART) |
| ---- | ------------------: |
| Object header | 8 bytes |
| Length field | 4 bytes |
| Elements | length × element size |

So `IntArray(50)` is about 8 + 4 + 200 = 212 bytes, rounded up to an 8-byte boundary.

### Values vs References

Every array slot has the same size. For primitives, the slot holds the value itself. For objects, the slot holds a **reference** (4 bytes on ART), and the objects live elsewhere on the heap.

| Array | Slot contents | Bytes per slot | Elements contiguous? |
| ----- | ------------- | -------------: | -------------------- |
| `IntArray` | `Int` values | 4 | Yes |
| `DoubleArray` | `Double` values | 8 | Yes |
| `Array<Int>` | References to boxed `Integer`s | 4 (+ ~16 per object) | Only the references |
| `Array<Student>` | References to `Student` objects | 4 (+ object size) | Only the references |

<!-- diagram: diagrams/09-primitive-vs-reference.mmd -->
```mermaid
flowchart TB
    subgraph Prim["IntArray · values in the slots"]
        direction LR
        P0["72"] --- P1["88"] --- P2["95"]
    end
    subgraph Refs["Array#lt;Student#gt; · references in the slots"]
        direction LR
        F0["ref"] --- F1["ref"] --- F2["ref"]
    end
    F0 --> S0["Student object"]
    F1 --> S1["Student object"]
    Prim ~~~ Refs
```

This is why Kotlin has separate primitive array types, and why [Chapter 2](../../01-computer-science-foundations/02-cpu-cache/README.md#5-cache-representation) found `IntArray` several times faster to iterate than `List<Int>`.

### Equality of Arrays

Arrays are objects, and on the JVM they **don't** override `equals`:

```kotlin
val a = intArrayOf(1, 2, 3)
val b = intArrayOf(1, 2, 3)
println(a == b)                 // false — compares references
println(a.contentEquals(b))     // true — compares elements
println(a.contentToString())    // [1, 2, 3]
```

---

## 6. Step-by-Step Execution

EduVerse lets a teacher insert a new question at position 3 (index 2) in a quiz stored in an array with spare capacity.

```kotlin
/** Inserts value at index in arr[0 until size]; returns the new size. Requires spare capacity. */
fun insertAt(arr: IntArray, size: Int, index: Int, value: Int): Int {
    require(size < arr.size) { "No spare capacity" }
    require(index in 0..size) { "Index out of range" }
    for (i in size downTo index + 1) {   // shift right, starting from the end
        arr[i] = arr[i - 1]
    }
    arr[index] = value
    return size + 1
}
```

Start: `arr = [10, 20, 30, 40, 50, _, _, _]`, `size = 5`, insert `25` at index 2.

**Step 1:** Check capacity: 5 < 8, so there's room.

**Step 2:** `i = 5`: copy `arr[4]` (50) into `arr[5]` → `[10, 20, 30, 40, 50, 50, _, _]`.

**Step 3:** `i = 4`: copy `arr[3]` (40) into `arr[4]` → `[10, 20, 30, 40, 40, 50, _, _]`.

**Step 4:** `i = 3`: copy `arr[2]` (30) into `arr[3]` → `[10, 20, 30, 30, 40, 50, _, _]`.

**Step 5:** Write 25 into `arr[2]` → `[10, 20, 25, 30, 40, 50, _, _]`. Return size 6.

Three moves for inserting at index 2 of 5 elements: **n − i** moves. Inserting at index 0 would move all 5.

> **Note:** Shifting must start from the **end**. Shifting from the front would overwrite each element before it's copied.

<!-- diagram: diagrams/05-insert-shift.mmd -->
```mermaid
flowchart TB
    B["Before: 10 · 20 · 30 · 40 · 50 · _ · _ · _"]
    B --> S1["Shift 50 → slot 5"]
    S1 --> S2["Shift 40 → slot 4"]
    S2 --> S3["Shift 30 → slot 3"]
    S3 --> W["Write 25 into slot 2"]
    W --> A["After: 10 · 20 · 25 · 30 · 40 · 50 · _ · _"]
    A -.- C["Cost: n − i moves · O(n)"]
```

Deleting reverses the process: shift later elements left and decrease the size. If order doesn't matter, there's an O(1) trick: move the **last** element into the gap.

<!-- diagram: diagrams/06-delete-shift.mmd -->
```mermaid
flowchart TB
    B["Before: 10 · 20 · 25 · 30 · 40 · 50"]
    B --> D["Remove slot 1 (20)"]
    D --> S["Shift 25, 30, 40, 50 one slot left"]
    S --> A["After: 10 · 25 · 30 · 40 · 50 · _"]
    A -.- C["Cost: n − i − 1 moves · O(n)"]
    A -.- F["If order doesn't matter: move the last<br/>element into the gap · O(1)"]
```

---

## 7. Time Complexity

| Operation | Complexity | Why |
| --------- | ---------: | --- |
| Access `a[i]` | O(1) | Address calculation |
| Update `a[i] = x` | O(1) | Address calculation |
| Traverse all elements | O(n) | Visit each once; sequential and cache-friendly |
| Search an unsorted array | O(n) | May check every element |
| Search a sorted array (binary search) | O(log n) | Halve the range each step — needs O(1) access |
| Insert / delete at the end (with capacity) | O(1) | No shifting |
| Insert / delete at index i | O(n − i) → O(n) worst | Shift the elements after i |
| Delete when order doesn't matter | O(1) | Swap with the last element |
| Copy / resize | O(n) | Every element is copied |

### Binary Search Needs Random Access

Binary search works on arrays because it can jump straight to the middle of any range. On a linked list, reaching the middle takes O(n), which destroys the advantage.

<!-- diagram: diagrams/11-binary-search.mmd -->
```mermaid
flowchart TB
    S["Sorted: 11 · 23 · 35 · 47 · 58 · 62 · 74 · 89<br/>find 62"]
    S --> M1["mid = index 3 → 47 < 62<br/>search right half"]
    M1 --> M2["mid = index 5 → 62 found"]
    M2 --> C["~log₂ n steps · needs O(1) access to any index"]
```

```kotlin
val sortedBins = intArrayOf(400000, 510000, 520000, 607000, 652100)
val pos = sortedBins.binarySearch(520000)   // 2; negative (−(insertion point) − 1) if absent
```

### Prefix Sums: O(1) Range Queries

If you need the sum of many different ranges, precompute running totals once:

```kotlin
/** prefix[i] = sum of values[0 until i]; prefix has size n + 1. */
fun prefixSums(values: IntArray): IntArray {
    val prefix = IntArray(values.size + 1)
    for (i in values.indices) prefix[i + 1] = prefix[i] + values[i]
    return prefix
}

/** Sum of values[from..to] inclusive, in O(1). */
fun rangeSum(prefix: IntArray, from: Int, to: Int): Int = prefix[to + 1] - prefix[from]
```

Building is O(n); each query is O(1). This is the core of the [Prefix Sum](../../03-algorithms/05-prefix-sum/README.md) technique.

<!-- diagram: diagrams/10-prefix-sum.mmd -->
```mermaid
flowchart TB
    A["present: 1 · 0 · 1 · 1 · 0 · 1 · 1"]
    A --> P["prefix: 0 · 1 · 1 · 2 · 3 · 3 · 4 · 5<br/>prefix[i] = total of the first i days"]
    P --> Q["Days 2..5 present = prefix[6] − prefix[2]<br/>= 4 − 1 = 3"]
    Q --> C["Build O(n) once · each query O(1)"]
```

### In-Place Reversal: Two Pointers

```kotlin
fun reverse(a: IntArray) {
    var i = 0
    var j = a.lastIndex
    while (i < j) {
        val t = a[i]; a[i] = a[j]; a[j] = t
        i++; j--
    }
}
```

O(n) time, O(1) extra space. Moving two indexes toward each other is the [Two Pointers](../../03-algorithms/04-two-pointers/README.md) technique.

> **Real hardware caveat:** Sequential array loops are as fast as memory gets, thanks to cache lines and prefetching ([Ch. 02](../../01-computer-science-foundations/02-cpu-cache/README.md)). An O(n) shift of a few thousand `Int`s is often faster in practice than an "O(1)" insertion into a pointer-based structure.

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| Storage | n × element size + a small header |
| Extra space for access, update, traversal | O(1) |
| Insert / delete in place | O(1) extra (requires spare capacity) |
| Prefix-sum table | O(n) extra |
| Copying or resizing | O(n) extra during the copy |

### The Fixed-Size Trade-off

A fixed array forces a decision at creation time:

* **Too small** → you must allocate a larger array and copy everything.
* **Too large** → memory sits unused.

When the size truly is fixed (50 questions, 7 days, 24 hours), this is perfect. When it isn't, use a dynamic array, which manages the growth for you.

### Sparse Data

If an array would be mostly empty — say, notes attached to 6 seat numbers out of 100,000 — a dense array wastes almost all its memory. Store only the used entries:

| Structure | Memory | Lookup |
| --------- | ------ | ------ |
| Dense array of 100,001 slots | O(range) | O(1) |
| Android `SparseArray` (two sorted parallel arrays) | O(entries) | O(log n) binary search |
| `HashMap<Int, V>` | O(entries), with more per-entry overhead | O(1) average |

<!-- diagram: diagrams/13-sparse-array.mmd -->
```mermaid
flowchart TB
    Need["Seat numbers 0–100,000<br/>only 6 have notes"]
    Need --> Dense["Dense array of 100,001 slots<br/>almost all empty"]
    Need --> Sparse["SparseArray<br/>keys: 12 · 480 · 9,100 · …<br/>values: n1 · n2 · n3 · …"]
    Sparse --> C["Lookup: binary search the keys · O(log n)<br/>memory ∝ entries used"]
```

---

## 9. Advantages and Risks

**Advantages:**

* O(1) access and update by index.
* The most memory-efficient collection: no per-element pointers or nodes.
* The fastest structure to iterate, thanks to contiguity and caching.
* Enables binary search, prefix sums, two pointers, and sliding windows.
* The building block for dynamic arrays, heaps, hash tables, stacks, queues, and tensors.

**Disadvantages and risks:**

* **Fixed size** — growing means allocating and copying.
* **Slow middle insertion and deletion** — O(n) shifting.
* **Off-by-one errors** — `<=` instead of `<`, or 1-based numbers used as 0-based indexes.
* **Out-of-bounds access** — crashes in Kotlin, Swift, and Dart; silent `undefined` in JavaScript.
* **Reference equality** — `==` on JVM arrays compares identity, not contents.
* **Shared mutable arrays** — passing an array passes a reference; callers can modify it ([Ch. 06](../../01-computer-science-foundations/06-references/README.md)).

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Fixed-size quiz state: one slot per question, -1 = unanswered. */
class QuizAnswers(questionCount: Int) {
    private val choices = IntArray(questionCount) { -1 }

    fun answer(questionNo: Int, choice: Int) {
        require(questionNo in 1..choices.size) { "No question $questionNo" }
        choices[questionNo - 1] = choice                 // 1-based number → 0-based index
    }

    fun choiceFor(questionNo: Int): Int = choices[questionNo - 1]
    fun answeredCount(): Int = choices.count { it >= 0 }
    fun snapshot(): IntArray = choices.copyOf()           // defensive copy: callers can't change our state
}

fun main() {
    val quiz = QuizAnswers(50)
    quiz.answer(37, 2)
    println(quiz.choiceFor(37))        // 2
    println(quiz.answeredCount())      // 1

    val marks = intArrayOf(72, 88, 95, 61, 79)
    marks.sort()                       // in place: [61, 72, 79, 88, 95]
    println(marks.binarySearch(88))    // 3
    println(marks.contentToString())
}
```

What happens internally:

* `IntArray(questionCount) { -1 }` allocates one contiguous block and fills it — no boxing, 4 bytes per answer.
* `questionNo - 1` converts a human, 1-based number into a 0-based index. Doing that conversion in exactly one place prevents off-by-one bugs.
* `copyOf()` returns a new array, so code holding the snapshot can't modify the quiz.
* `sort()` on a primitive array sorts in place (dual-pivot quicksort on the JVM); `binarySearch` requires sorted data.

| Kotlin API | Purpose |
| ---------- | ------- |
| `IntArray(n)`, `intArrayOf(...)`, `Array(n) { ... }` | Create |
| `a.indices`, `a.lastIndex`, `a.size` | Bounds |
| `copyOf()`, `copyOfRange()`, `fill()` | Copy and fill |
| `sort()`, `binarySearch()` | Sort and search |
| `contentEquals()`, `contentToString()`, `contentHashCode()` | Compare and print by contents |

---

## 11. Dart Example

```dart
import 'dart:typed_data';

void main() {
  // Fixed-length list: can't add or remove, only update.
  final answers = List<int>.filled(50, -1, growable: false);
  answers[36] = 2;                           // question 37
  // answers.add(1);                         // ❌ UnsupportedError: fixed-length list

  // Typed data: raw 32-bit ints, stored contiguously.
  final attendance = Int32List(180);         // one slot per school day, all zero
  attendance[0] = 1;

  // 2D timetable flattened row-major: 6 days × 8 periods.
  const periods = 8;
  final timetable = List<String>.filled(6 * periods, '');
  timetable[2 * periods + 3] = 'Physics';    // day 2, period 3

  print(answers[36]);                        // 2
  print(timetable.indexOf('Physics'));       // 19
}
```

Dart specifics:

* Dart has no separate built-in array type — `List` is used for both. `List.filled(n, value, growable: false)` gives fixed-length, array-like behavior.
* `dart:typed_data` lists (`Int32List`, `Float64List`, `Uint8List`) are fixed-length and store raw numbers contiguously.
* `==` on lists compares **identity**. For element-wise comparison, use `listEquals` from `package:flutter/foundation.dart` or `ListEquality` from `package:collection`.

---

## 12. Android Example

**`SparseArray` instead of `HashMap<Int, V>`.** Android's `SparseArray`, `SparseIntArray`, and `SparseBooleanArray` store keys and values in two sorted parallel arrays. They avoid boxing integer keys and the per-entry objects of a `HashMap`, at the cost of O(log n) lookups — a good trade for small and medium maps on mobile.

```kotlin
val selectedSeats = SparseBooleanArray()
selectedSeats.put(12, true)
selectedSeats.put(480, true)
println(selectedSeats.get(12))      // true — binary search on the sorted keys
println(selectedSeats.get(13))      // false — default
```

**Pixel buffers are arrays.** `Bitmap.getPixels()` fills an `IntArray` with ARGB values in row-major order: pixel (x, y) is at index `y * width + x`. Generating a QR code or applying a filter is a loop over that array.

```kotlin
fun grayscale(pixels: IntArray) {
    for (i in pixels.indices) {
        val p = pixels[i]
        val r = (p shr 16) and 0xFF
        val g = (p shr 8) and 0xFF
        val b = p and 0xFF
        val y = (r * 299 + g * 587 + b * 114) / 1000
        pixels[i] = (p and 0xFF000000.toInt()) or (y shl 16) or (y shl 8) or y
    }
}
```

**Adapter positions are indexes.** `RecyclerView` and `LazyColumn` ask for "item at position i", which is O(1) when the backing data is an array or array-backed list.

---

## 13. Flutter Example

```dart
import 'dart:async';
import 'dart:typed_data';
import 'dart:ui' as ui;
import 'package:flutter/widgets.dart';

/// Turns a raw RGBA pixel array (e.g. a generated QR code) into an image.
Future<ui.Image> imageFromPixels(Uint8List rgba, int size) {
  // rgba.length == size * size * 4 — one contiguous byte array, row-major
  final completer = Completer<ui.Image>();
  ui.decodeImageFromPixels(rgba, size, size, ui.PixelFormat.rgba8888, completer.complete);
  return completer.future;
}

/// A 7-day attendance strip: index = weekday (0 = Monday).
class WeekStrip extends StatelessWidget {
  const WeekStrip({super.key, required this.present});
  final List<bool> present;   // fixed length 7

  @override
  Widget build(BuildContext context) => Row(
        children: [
          for (var day = 0; day < 7; day++)
            Container(
              width: 24,
              height: 24,
              color: present[day] ? const Color(0xFF22C55E) : const Color(0xFFE5E7EB),
            ),
        ],
      );
}
```

* Raw pixels, audio samples, and vertex data in Flutter are `Uint8List` / `Float32List` — fixed-size, contiguous typed arrays. `decodeImageFromPixels` reads raw pixels; `Image.memory` expects encoded bytes (PNG, JPEG).
* `ListView.builder`'s `itemBuilder(context, index)` is index-based access into your data, so array-backed data keeps scrolling O(1) per row.

---

## 14. iOS Example

```swift
struct QuizAnswers {
    private var choices: [Int8]

    init(questionCount: Int) {
        choices = Array(repeating: -1, count: questionCount)   // contiguous Int8 values
    }

    mutating func answer(question: Int, choice: Int8) {
        precondition((1...choices.count).contains(question), "No question \(question)")
        choices[question - 1] = choice
    }

    func choice(for question: Int) -> Int8 { choices[question - 1] }
}

var quiz = QuizAnswers(questionCount: 50)
quiz.answer(question: 37, choice: 2)
let copy = quiz              // value semantics: an independent copy (copy-on-write)
quiz.answer(question: 1, choice: 0)
print(copy.choice(for: 1))   // -1 — the copy didn't change
```

* Swift's `Array` stores struct and primitive elements **inline and contiguously**. It's a growable value type with copy-on-write, but its storage is a fixed buffer that it reallocates when it needs more room.
* Out-of-range indexing **traps** — the app crashes immediately rather than reading wrong memory.
* `ContiguousArray` guarantees contiguous storage even for class types (a plain `Array` of classes may be bridged to `NSArray`). `withUnsafeBufferPointer` gives direct pointer access for performance-critical loops.
* `reserveCapacity(_:)` preallocates when you know the final size.

---

## 15. React Native Example

```ts
// Typed arrays: fixed length, one contiguous buffer of raw numbers.
const answers = new Int8Array(50).fill(-1);
answers[36] = 2;                      // question 37

// Ring buffer of the last 20 payment amounts for a velocity check.
class RecentAmounts {
  private buf = new Float64Array(20);
  private count = 0;
  add(amount: number) { this.buf[this.count % this.buf.length] = amount; this.count++; }
  sum(): number {
    const n = Math.min(this.count, this.buf.length);
    let s = 0;
    for (let i = 0; i < n; i++) s += this.buf[i];
    return s;
  }
}
```

* Regular JavaScript arrays are growable objects. Engines store **dense** arrays of one element type efficiently, but writing far past the end (`arr[1000] = x` on a 3-element array) creates **holes**, which can push the array into a slower representation.
* Typed arrays (`Int8Array`, `Float32Array`, `Uint8Array`) are fixed-length and contiguous — the closest JavaScript gets to a true array, and what native modules and image or audio libraries exchange.
* Out-of-range reads on any JavaScript array return `undefined` instead of throwing, so bugs can pass silently.

---

## 16. FinTech Example

### Ring Buffer for Velocity Checks

PayFlow's fraud check needs the **last 20** transaction amounts on the device. A list that removes its first element on every new payment shifts everything — O(n) per payment. A **ring buffer** reuses a fixed array in a circle:

```kotlin
/** Keeps the most recent `capacity` amounts. O(1) add, fixed memory, no shifting. */
class RecentAmounts(capacity: Int) {
    private val buf = LongArray(capacity)
    private var count = 0L

    fun add(amountPaise: Long) {
        buf[(count % buf.size).toInt()] = amountPaise   // overwrite the oldest slot
        count++
    }

    fun total(): Long {
        val n = minOf(count, buf.size.toLong()).toInt()
        var sum = 0L
        for (i in 0 until n) sum += buf[i]
        return sum
    }
}
```

<!-- diagram: diagrams/12-ring-buffer.mmd -->
```mermaid
flowchart TB
    subgraph Ring["capacity 5"]
        direction LR
        R0["[0] 900"] --- R1["[1] 120"] --- R2["[2] 450"] --- R3["[3] 300"] --- R4["[4] 780"]
    end
    New["new amount 999"] --> W["write at next = count % 5<br/>overwrites the oldest"]
    W --> Ring
    Ring -.- C["Always the last 5 · O(1) per add · fixed memory"]
```

### Sorted BIN Table

Card routing looks up which network a card's BIN prefix belongs to. Ranges stored as a **sorted `IntArray` of range starts**, plus a parallel array of networks, answer each lookup with one binary search — O(log n), a few kilobytes, no boxing.

### Byte Arrays for Sensitive Data

Encryption APIs work on `ByteArray`s. Unlike `String`s, arrays are mutable, so a card number or key held in a `ByteArray` / `CharArray` can be **overwritten with zeros** after use ([Ch. 01](../../01-computer-science-foundations/01-memory-fundamentals/README.md#16-fintech-example)).

---

## 17. EdTech Example

| EduVerse data | Array design |
| ------------- | ------------ |
| Quiz of 50 questions | `IntArray(50)` of chosen options, indexed by question − 1 |
| Weekly timetable | Flattened `Array<String?>(6 * 8)`, index `day * 8 + period` |
| Term attendance | `IntArray(daysInTerm)` of 0/1, plus prefix sums for range queries |
| Marks per subject | `IntArray(subjectCount)` with subject IDs mapped to indexes once |
| Video watch progress | `BooleanArray(segments)` marking which 10-second segments were watched |

**Range queries with prefix sums.** "How many days was Rahul present between day 30 and day 60?" With prefix sums built once per term, every such question — for every student, from any dashboard — is a single subtraction.

---

## 18. AI Example

Every tensor in an AI model is an **array**: a flat, contiguous buffer plus a **shape** and **strides**.

* A tensor of shape `[2, 3, 4]` is 24 numbers in one buffer.
* **Strides** say how far to move in the buffer for one step along each dimension. For a contiguous `[2, 3, 4]` tensor, the strides are `[12, 4, 1]`.
* The element at `[i, j, k]` is at index `i × 12 + j × 4 + k × 1`. That's the 2D row-major formula generalized to any number of dimensions.

```
index = Σ (index_d × stride_d)
```

<!-- diagram: diagrams/14-tensor-strides.mmd -->
```mermaid
flowchart TB
    T["Tensor shape [2, 3, 4]<br/>24 floats in one flat buffer"]
    T --> St["Strides [12, 4, 1]"]
    St --> I["element [1, 2, 3] → 1×12 + 2×4 + 3×1 = 23"]
    I --> R["Reshape to [6, 4] → same buffer, new shape<br/>no copy when contiguous"]
```

Consequences:

* **Reshaping is usually free.** Viewing `[2, 3, 4]` as `[6, 4]` changes only the shape and strides, not the data — as long as the buffer is contiguous.
* **Transposing changes strides, not data**, which can make the tensor non-contiguous; some operations then need an explicit copy.
* **Embeddings are float arrays.** A 384-dimension embedding is a `FloatArray(384)`; similarity search loops over these arrays, which is why contiguous layout and SIMD matter.
* **Token IDs are int arrays** passed to the model as a 1D tensor.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing an on-device keyboard, you would store key coordinates and the vocabulary's frequency table as compact arrays so each keystroke does only index lookups. |
| **Stripe** | If designing card-number validation in a mobile SDK, you would ship BIN ranges as sorted primitive arrays and look them up with binary search. |
| **Razorpay** | If designing on-device velocity checks, you would keep recent payment amounts in a fixed-size ring buffer rather than a growing list. |
| **PhonePe** | If designing a QR scanner, you would process camera frames as reused byte arrays instead of allocating a new buffer per frame. |
| **Paytm** | If designing a transaction calendar view, you would index daily totals by day of month in a fixed 31-slot array. |
| **Physics Wallah** | If designing video watch-progress tracking, you would mark watched segments in a fixed boolean or bit array per lecture. |
| **Teachmint** | If designing a timetable editor, you would store the week as a flattened days × periods array with index `day × periods + period`. |

---

## 20. Architecture Insight

A Staff Engineer reaches for an array whenever the data is **numbered, dense, and mostly read** — and avoids it when the data is constantly inserted into the middle.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Access vs insertion | Arrays — O(1) access, O(n) middle inserts | Linked or tree structures — cheaper inserts, slower access |
| Compactness vs flexibility | Fixed primitive arrays | Growable lists of objects |
| Dense vs sparse | Array indexed by key | Map or sparse array storing only used keys |
| Precompute vs compute on demand | Prefix sums, lookup tables | Loop per query |

How experienced teams apply this:

* **Map domain IDs to indexes once.** Convert subject IDs, days, or question numbers into array indexes at the boundary; use arrays internally.
* **Keep the conversion in one place.** 1-based numbers for humans, 0-based indexes for code — converted in a single function.
* **Prefer primitive arrays in hot paths.** Pixels, samples, scores, embeddings.
* **Return copies or read-only views** of internal arrays so callers can't modify them.
* **Use fixed buffers for streams.** Ring buffers for "last N", reused buffers for frames and audio.

Experienced engineers ask:

> "Is this data numbered and dense — and is it read far more often than it's inserted into?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's principal dashboard shows attendance for 2,000 students over a 180-day term. Teachers and administrators constantly ask range questions: "days present between day X and day Y" for one student, a class, or the whole school. A typical dashboard load runs thousands of these queries. Attendance for past days doesn't change.

**Should the team:**

* **Option A** — Store a 0/1 `IntArray` per student and loop over the requested range for each query?
* **Option B** — Also build a prefix-sum array per student (181 ints) once per day after attendance is finalized, and answer each query with one subtraction?

<!-- diagram: diagrams/15-range-query-decision.mmd -->
```mermaid
flowchart TB
    S["Attendance dashboard<br/>thousands of 'days present between X and Y' queries"] --> D{"How to answer?"}
    D -->|"Option A"| A["Loop over the range per query<br/>O(range) each"]
    D -->|"Option B"| B["Build prefix sums once O(n)<br/>answer each query O(1)"]
    A --> AR["Fine for a few queries<br/>slow for many or long ranges"]
    B --> BR["Extra n+1 ints of memory<br/>rebuild when data changes"]
```

**Discussion:** Option A costs O(range) per query — up to 180 steps. For a handful of queries that's nothing, but a dashboard running thousands of queries over 2,000 students does millions of steps on every load.

Option B costs one O(180) pass per student per day to build the prefix sums — about 360,000 additions for the whole school — plus 181 ints (about 724 bytes) per student, or about 1.4 MB in total. Every query afterwards is O(1). Because past attendance never changes, the prefix sums rarely need rebuilding: only today's value is appended.

Production apps choose **Option B** when queries vastly outnumber updates — a recurring pattern: **precompute an array once, answer many questions instantly**. If attendance were edited constantly, a [Fenwick tree or segment tree](../../03-algorithms/05-prefix-sum/README.md) would balance updates and queries at O(log n) each.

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

* An array is a fixed-size, contiguous block of same-type elements indexed from 0.
* Access and update are O(1) because the address is computed: base + index × size.
* Inserting or deleting in the middle shifts elements — O(n); at the end (with capacity) it's O(1).
* Searching is O(n), or O(log n) with binary search on sorted data — which needs random access.
* 2D data can be an array of arrays (jagged, separate rows) or one flattened row-major array.
* Primitive arrays hold values; object arrays hold references.
* Key techniques: binary search, prefix sums, two pointers, ring buffers, sparse arrays.
* Arrays underpin dynamic lists, hash tables, heaps, pixel buffers, and AI tensors.

**Next chapters:** [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) · [Dynamic Arrays](../02-dynamic-arrays/README.md) · [Linked List](../03-linked-list/README.md)

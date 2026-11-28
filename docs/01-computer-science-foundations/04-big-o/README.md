# Chapter 4 – Big O

> **Volume 1 – Computer Science Foundations**
>
> *"Big O doesn't tell you how fast your code is. It tells you how fast it gets slower."*

---

## 1. Introduction

EduVerse launches a "duplicate student" warning in its admin app. Before saving an import, it checks whether any student ID appears twice.

```kotlin
fun hasDuplicates(ids: List<String>): Boolean {
    for (i in ids.indices) {
        for (j in i + 1 until ids.size) {
            if (ids[i] == ids[j]) return true
        }
    }
    return false
}
```

In testing, a school with 500 students imports instantly. Then a district office imports **200,000** students on a mid-range phone, and the app freezes.

The code didn't change. The phone didn't change. Only **n** — the number of students — changed. For 500 students the loop does about 125,000 comparisons. For 200,000 it does about **20 billion**.

**Big O notation** is how engineers describe this: not how long code takes on one input, but **how the work grows as the input grows**. This function is **O(n²)**: multiply the input by 400 and the work multiplies by about 160,000.

A one-line change — remembering seen IDs in a `HashSet` — makes it **O(n)**, and the district import finishes in milliseconds.

<!-- diagram: diagrams/01-growth-intuition.mmd -->
```mermaid
flowchart TB
    Code["Duplicate check: compare every student<br/>with every other student"]
    Code --> S["School · 500 students<br/>~125,000 comparisons · instant"]
    Code --> D["District · 200,000 students<br/>~20 billion comparisons · tens of seconds or more"]
    S -.- Same["Same code, same phone"]
    D -.- Same
```

[Chapter 1](../01-memory-fundamentals/README.md#7-time-complexity) introduced O(1) and O(n) informally. This chapter makes the idea precise.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what Big O measures, and what it deliberately ignores.
* Distinguish Big O, Big Omega, and Big Theta — and best, average, and worst case.
* Derive the complexity of loops, nested loops, halving loops, and simple recursion.
* Recognize the common classes from O(1) to O(2ⁿ) and estimate their cost at real sizes.
* Explain amortized complexity, such as `ArrayList.add`.
* Spot hidden O(n²) code in Kotlin, Dart, Swift, and JavaScript collection APIs.
* Use complexity to make design decisions — and know when the constant factor matters more.

---

## 2. Why Was Big O Invented?

### The Problem with Stopwatches

The obvious way to compare two algorithms is to time them. But a timing depends on:

* The device — a flagship phone vs a budget phone.
* The compiler and runtime — debug vs release, JIT vs ahead-of-time.
* The input — 100 items vs 100,000, sorted vs random.
* Everything else running at the time.

A stopwatch tells you how one implementation behaved once, on one machine, on one input. It doesn't tell you what happens when your user base grows 100×.

### Counting Growth Instead of Seconds

Mathematicians had already solved a similar problem. In 1894 Paul Bachmann introduced the **O notation** ("order of") to describe how fast functions grow, and Edmund Landau popularized it. In the 1960s and 1970s, computer scientists — including Juris Hartmanis and Richard Stearns, who founded computational complexity theory, and Donald Knuth, who standardized Big O, Big Omega, and Big Theta for algorithms in 1976 — adopted it to describe algorithms independently of any machine.

The idea:

1. Count the **basic steps** an algorithm performs as a function of the input size **n**.
2. Keep only **how that count grows** — ignore constant factors and smaller terms, which depend on the machine.

This gives a description that survives hardware changes. An O(n²) algorithm stays O(n²) on every phone ever made.

> **Clarification:** Big O does **not** say an O(n) algorithm is faster than an O(n²) one for every input. It says that **beyond some input size**, the O(n) one will win — and keep winning by a growing margin. For small inputs, constants can dominate ([§20](#20-architecture-insight)).

---

## 3. Problem Statement

> **How can engineers predict how code will behave when the data gets much bigger than in testing?**

### EduVerse

Test schools have a few hundred students. Real districts have hundreds of thousands. Search-as-you-type, duplicate checks, attendance reports, and leaderboards all touch "every student" — and a design that's O(n) per keystroke or O(n²) per import may be fine in testing and unusable in production.

### PayFlow

The merchant dashboard reconciles payments against bank settlement files. A small merchant has 200 payments a day; a large one has 50,000. Matching each payment by scanning every settlement record is O(n × m) — 2.5 billion checks for the large merchant.

### Engineering Challenge

| Application     | Where growth bites |
| --------------- | ------------------ |
| Messaging App   | Searching all messages per keystroke; merging conversation lists |
| Video Streaming | Recommending from a full catalog; deduplicating watch history |
| FinTech App     | Reconciling payments with settlements; checking idempotency keys |
| EdTech App      | Searching students; ranking leaderboards; detecting duplicate imports |
| AI Assistant    | Attention over long contexts; searching embeddings |

Engineers must decide:

* How big can **n** really get — for the biggest customer, not the average one?
* What is the complexity of this code, including the library calls inside it?
* Is the cost paid once (an import), per user action (a keystroke), or per frame?
* Is a lower complexity worth the extra memory or code it requires?

---

## 4. Internal Working

### Step 1: Count Basic Steps

A **basic step** is anything that takes constant time: an arithmetic operation, a comparison, reading an array element, a method call that does constant work. Then express the count as a function of n.

```kotlin
fun average(scores: IntArray): Double {
    var total = 0L                    // 1 step
    for (s in scores) total += s      // n steps
    return total.toDouble() / scores.size  // 1 step
}
```

Exact count: n + 2 steps.

### Step 2: Keep Only the Growth

Big O keeps the **fastest-growing term** and drops its **constant factor**:

```
n + 2          → O(n)
3n² + 5n + 20  → O(n²)
5 log n + 100  → O(log n)
```

Why it's safe to drop them: at n = 10,000, `3n²` is 300,000,000 while `5n + 20` is 50,020. The smaller terms stop mattering as n grows, and the constant `3` depends on the machine and compiler, not on the algorithm.

<!-- diagram: diagrams/05-drop-constants.mmd -->
```mermaid
flowchart TB
    E["Exact count<br/>3n² + 5n + 20"] --> T["Keep the dominant term<br/>3n²"]
    T --> C["Drop the constant<br/>n²"]
    C --> R["O(n²)"]
    E -.- Why["At n = 10,000:<br/>3n² = 300,000,000 · 5n + 20 = 50,020"]
```

### The Formal Definition

**f(n) = O(g(n))** means: there exist constants **c > 0** and **n₀** such that

```
f(n) ≤ c · g(n)   for every n ≥ n₀
```

In words: past some input size n₀, f never grows faster than a constant multiple of g. For `3n² + 5n + 20`, choosing c = 4 and n₀ = 10 works, so it is O(n²).

### O, Ω, and Θ

| Notation | Meaning | Analogy |
| -------- | ------- | ------- |
| **O(g)** — Big O | Grows **no faster** than g (upper bound) | "At most" |
| **Ω(g)** — Big Omega | Grows **at least as fast** as g (lower bound) | "At least" |
| **Θ(g)** — Big Theta | Both O(g) and Ω(g) (tight bound) | "Exactly, up to constants" |

Technically, a linear algorithm is also O(n²) — an upper bound doesn't have to be tight. In practice, when engineers say "this is O(n)", they mean the tight bound Θ(n).

<!-- diagram: diagrams/02-big-o-family.mmd -->
```mermaid
flowchart TB
    F["f(n) = steps the code takes"]
    F --> O["Big O · O(g)<br/>grows no faster than g<br/>upper bound"]
    F --> Om["Big Omega · Ω(g)<br/>grows at least as fast as g<br/>lower bound"]
    F --> Th["Big Theta · Θ(g)<br/>both O(g) and Ω(g)<br/>tight bound"]
    Th -.- Use["Engineers usually say 'Big O'<br/>but mean the tight bound"]
```

### Rules for Combining Code

| Code shape | Rule | Result |
| ---------- | ---- | ------ |
| Blocks one after another | Add, keep the largest | O(n) + O(n²) = O(n²) |
| A loop of n iterations doing O(f) work each | Multiply | n × O(1) = O(n) |
| A loop inside a loop, both over n | Multiply | O(n²) |
| Loops over two different inputs | Keep both variables | O(n × m) or O(n + m) |
| A loop that halves (or doubles) its range each step | Logarithm | O(log n) |
| Calling a library function | Include its complexity | `list.contains` inside a loop = O(n²) |

<!-- diagram: diagrams/04-counting-steps.mmd -->
```mermaid
flowchart TB
    subgraph Seq["One after another → add"]
        direction TB
        A1["loop over n"] --> A2["loop over n"]
    end
    Seq --> AR["n + n = 2n → O(n)"]

    AR ~~~ Nest

    subgraph Nest["One inside another → multiply"]
        direction TB
        subgraph Outer["outer loop · runs n times"]
            B2["inner loop · n steps each time"]
        end
    end
    Nest --> BR["n × n → O(n²)"]
```

> **Simplified model:** Big O assumes every basic step costs the same. Real hardware doesn't — a cache miss can cost 50× a hit ([Ch. 02 – CPU Cache](../02-cpu-cache/README.md)). Big O predicts the shape of growth; profiling measures the actual time.

---

## 5. Complexity Representation

### The Common Classes

<!-- diagram: diagrams/03-complexity-classes.mmd -->
```mermaid
flowchart TB
    C1["O(1) · constant<br/>array index · HashMap get"]
    C2["O(log n) · logarithmic<br/>binary search · balanced tree"]
    C3["O(n) · linear<br/>one pass over a list"]
    C4["O(n log n) · linearithmic<br/>good sorting algorithms"]
    C5["O(n²) · quadratic<br/>nested loops over the same data"]
    C6["O(2ⁿ) · exponential<br/>trying every subset"]
    C1 --> C2 --> C3 --> C4 --> C5 --> C6
    C6 -.- Note["Down the list = work grows faster as n grows"]
```

| Class | Name | Typical example |
| ----- | ---- | --------------- |
| O(1) | Constant | Array index, `HashMap.get` (average), push onto a stack |
| O(log n) | Logarithmic | Binary search, balanced tree lookup (`TreeMap`) |
| O(n) | Linear | One pass: sum, filter, find in an unsorted list |
| O(n log n) | Linearithmic | Efficient sorting (TimSort, merge sort) |
| O(n²) | Quadratic | Comparing every pair; nested loops over the same data |
| O(2ⁿ) | Exponential | Trying every subset |
| O(n!) | Factorial | Trying every ordering |

### What the Classes Mean at Real Sizes

Number of basic steps:

| n | log₂ n | n | n log₂ n | n² | 2ⁿ |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 3.3 | 10 | 33 | 100 | 1,024 |
| 1,000 | 10 | 1,000 | ~10,000 | 1,000,000 | ~10³⁰¹ |
| 100,000 | 17 | 100,000 | ~1.7 million | 10 billion | — |
| 1,000,000 | 20 | 1,000,000 | ~20 million | 1 trillion | — |

A phone CPU core does roughly 10⁸–10⁹ simple operations per second (very approximate). So at n = 1,000,000:

* O(n log n) — ~20 million steps — well under a second.
* O(n²) — 10¹² steps — somewhere between about 17 minutes and several hours.

The gap between classes is **not** a percentage. It's the difference between "instant" and "never finishes".

### Logarithms Come from Halving

Whenever an algorithm cuts the remaining work in half each step, it finishes in about log₂ n steps. Binary search over 1,000,000 sorted items takes at most about 20 comparisons; over 1,000,000,000 items, about 30.

<!-- diagram: diagrams/07-binary-search-halving.mmd -->
```mermaid
flowchart TB
    S0["1,000,000 candidates"] --> S1["500,000"]
    S1 --> S2["250,000"]
    S2 --> S3["125,000"]
    S3 --> Dots["… halve again …"]
    Dots --> S20["1 candidate after ~20 steps<br/>log₂ 1,000,000 ≈ 20"]
```

---

## 6. Step-by-Step Execution

Let's analyze and fix the duplicate check from the introduction.

**Step 1 — Count the inner work.** The outer loop runs for i = 0 to n − 1. For each i, the inner loop runs for j = i + 1 to n − 1, which is n − 1 − i iterations.

**Step 2 — Add it up.**

```
(n − 1) + (n − 2) + … + 1 + 0 = n(n − 1) / 2
```

For n = 500: 124,750 comparisons. For n = 200,000: about 20 billion.

**Step 3 — Simplify.** n(n − 1)/2 = ½n² − ½n → keep n², drop ½ → **O(n²)**.

**Step 4 — Find the waste.** For each ID, the code rescans the rest of the list to answer "have I seen this before?" That question can be answered in O(1) average with a hash set.

**Step 5 — Rewrite.**

```kotlin
fun hasDuplicates(ids: List<String>): Boolean {
    val seen = HashSet<String>(ids.size)
    for (id in ids) {
        if (!seen.add(id)) return true   // add() returns false if the ID was already there
    }
    return false
}
```

**Step 6 — Count again.** One loop of n iterations, each doing one `add` — O(1) on average. Total: **O(n)** average time, using O(n) extra memory for the set.

**Step 7 — Compare at scale.** For 200,000 students: about 20 billion comparisons became about 200,000 hash-set operations — roughly 100,000× less work.

<!-- diagram: diagrams/08-dedupe-nested-vs-set.mmd -->
```mermaid
flowchart TB
    In["n student IDs"]
    In --> A["Nested loops<br/>compare each pair"]
    In --> B["HashSet<br/>add each ID, check if seen"]
    A --> AR["n(n−1)/2 comparisons<br/>O(n²)"]
    B --> BR["n set operations · O(1) average each<br/>O(n) average"]
```

This is the most common Big O trade in practice: **spend O(n) memory to save a factor of n in time.** [Chapter 5 – Space Complexity](../05-space-complexity/README.md) looks at the memory side.

---

## 7. Time Complexity

### Best, Average, and Worst Case

**Cases** and **bounds** are different things, and mixing them up is the most common Big O mistake.

* **Cases** describe *which input*: best case (luckiest input), average case (typical input), worst case (unluckiest input).
* **Bounds** (O, Ω, Θ) describe *how fast the cost grows* for a given case.

For linear search in a list of n items:

| Case | Input | Cost |
| ---- | ----- | ---- |
| Best | Target is the first element | Θ(1) |
| Average | Target is somewhere in the middle | Θ(n) |
| Worst | Target is last or missing | Θ(n) |

When someone says "linear search is O(n)" without qualification, they almost always mean the worst case.

<!-- diagram: diagrams/06-cases-vs-bounds.mmd -->
```mermaid
flowchart TB
    LS["Linear search in a list of n"]
    LS --> B["Best case<br/>target is first · Θ(1)"]
    LS --> A["Average case<br/>target in the middle · Θ(n)"]
    LS --> W["Worst case<br/>target missing · Θ(n)"]
    W -.- N["'Linear search is O(n)' usually means<br/>its worst case grows linearly"]
```

### Amortized Complexity

Some operations are usually cheap but occasionally expensive. **Amortized** analysis averages the cost over a long sequence of operations.

`ArrayList.add` (and Dart's `List.add`, Swift's `Array.append`, JavaScript's `push`) writes into spare capacity — O(1). When the backing array is full, it allocates a larger array (typically 1.5–2× bigger) and copies every element — O(n). Because the array grows geometrically, these copies are rare: across n appends, the total copying work is proportional to n. So each append is **amortized O(1)**.

<!-- diagram: diagrams/09-amortized-doubling.mmd -->
```mermaid
flowchart TB
    A1["Append into free slot<br/>O(1) · most appends"] --> Full{"Array full?"}
    Full -->|"no"| A1
    Full -->|"yes"| Grow["Allocate bigger array · copy n items<br/>O(n) · rare"]
    Grow --> A1
    Grow -.- Avg["Total copies for n appends ≤ 2n<br/>→ amortized O(1) per append"]
```

> **Note:** Amortized O(1) is not the same as "always O(1)". A single append can still take O(n) — which matters if it happens in the middle of an animation frame. If you know the final size, preallocate: `ArrayList(expectedSize)`.

### Complexity of Everyday Collection Operations (Kotlin / JVM)

| Operation | Complexity | Why |
| --------- | ---------: | --- |
| `ArrayList.get(i)` | O(1) | Address arithmetic |
| `ArrayList.add(x)` | O(1) amortized | Occasional resize and copy |
| `ArrayList.add(0, x)` / `removeAt(0)` | O(n) | Shifts every element |
| `list.contains(x)` / `indexOf(x)` | O(n) | Linear scan |
| `HashMap.get` / `put` / `HashSet.contains` | O(1) average | Hash → bucket |
| `TreeMap.get` / `put` | O(log n) | Balanced red-black tree |
| `list.sorted()` | O(n log n) | TimSort |
| `ArrayDeque.addFirst` / `removeFirst` | O(1) amortized | Circular buffer |
| `str1 + str2` | O(len₁ + len₂) | Strings are immutable; a new one is built |

### When Average Isn't Enough: HashMap's Worst Case

Hash maps are O(1) **on average**, assuming keys spread evenly across buckets. If many keys collide into one bucket, lookups degrade. Java 8+ (and Android 7+, which uses OpenJDK) converts large buckets into balanced trees, so the worst case becomes O(log n) for keys that implement `Comparable`, and O(n) otherwise.

<!-- diagram: diagrams/10-hashmap-cases.mmd -->
```mermaid
flowchart TB
    Get["map.get(key)"] --> H["hash(key) → bucket"]
    H --> Good["Keys spread evenly<br/>~1 entry per bucket<br/>O(1) average"]
    H --> Bad["Many keys collide<br/>one huge bucket"]
    Bad --> List["Linked bucket → O(n)"]
    Bad --> Tree["Java 8+ / Android 7+ tree bucket<br/>O(log n) for Comparable keys"]
```

### Recursion

For recursive code, write how the work at size n relates to the work at smaller sizes:

| Pattern | Recurrence | Complexity |
| ------- | ---------- | ---------- |
| Halve and recurse once (binary search) | T(n) = T(n/2) + O(1) | O(log n) |
| Process each element, recurse on the rest | T(n) = T(n − 1) + O(1) | O(n) |
| Split in half, recurse on both, merge in O(n) (merge sort) | T(n) = 2T(n/2) + O(n) | O(n log n) |
| Recurse twice on n − 1 (naive Fibonacci) | T(n) = 2T(n − 1) + O(1) | O(2ⁿ) |

The last row is why naive recursive Fibonacci becomes unusable around n = 40–50, while a loop computes it instantly. [Dynamic programming](../../03-algorithms/12-dynamic-programming/README.md) fixes exactly this kind of blow-up.

---

## 8. Space Complexity

Big O describes memory the same way it describes time: how much **extra** memory an algorithm needs as n grows.

| Code | Extra space |
| ---- | ----------: |
| Sum a list in one pass | O(1) |
| Duplicate check with a `HashSet` | O(n) |
| Recursion n levels deep | O(n) stack ([Ch. 03 – Stack vs Heap](../03-stack-vs-heap/README.md)) |
| Binary search, iterative | O(1) |
| Merge sort | O(n) |

Time and space usually trade against each other. The `HashSet` duplicate check bought a 100,000× speedup with O(n) memory — on a phone, 200,000 IDs in a set is a few megabytes, an easy trade. Sometimes the trade goes the other way, and memory is the constraint.

[Chapter 5 – Space Complexity](../05-space-complexity/README.md) covers this in depth.

---

## 9. Advantages and Risks

**Benefits:**

* Predicts behavior at sizes you haven't tested.
* Gives a shared vocabulary for design reviews and interviews.
* Makes hidden quadratic code visible before users find it.
* Focuses optimization on what matters at scale — the algorithm, not micro-tweaks.

**Risks of misuse:**

* **Ignoring constants for small n.** For 20 items, a linear scan over an array often beats a hash map.
* **Ignoring the hardware.** Two O(n) loops can differ by 10× because of cache behavior ([Chapter 2](../02-cpu-cache/README.md)).
* **Confusing cases with bounds.** Quoting a best case as if it were typical.
* **Forgetting library calls.** `contains`, `indexOf`, `remove(0)`, string concatenation, and copying collections all hide O(n) work.
* **Assuming n is small.** n is controlled by your largest customer and your most active user — not your test data.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** O(n × m): `in` on a List is a linear scan, executed once per element. */
fun enrolledSlow(all: List<Student>, enrolledIds: List<String>): List<Student> =
    all.filter { it.id in enrolledIds }

/** O(n + m) average: build a HashSet once, then each lookup is O(1). */
fun enrolledFast(all: List<Student>, enrolledIds: List<String>): List<Student> {
    val ids = enrolledIds.toHashSet()
    return all.filter { it.id in ids }
}

/** O(n²) total: each `+` copies the whole string built so far. */
fun csvSlow(names: List<String>): String {
    var out = ""
    for (name in names) out += "$name,"
    return out
}

/** O(n) total: StringBuilder appends into a growable buffer (amortized O(1)). */
fun csvFast(names: List<String>): String = buildString {
    for (name in names) append(name).append(',')
}
```

What happens internally:

* `it.id in enrolledIds` compiles to `enrolledIds.contains(it.id)`, which scans the list. Inside `filter`, that scan runs once per student.
* `toHashSet()` is one O(m) pass; afterwards each `contains` is O(1) on average.
* `out += ...` creates a new `String` each time and copies everything so far: 1 + 2 + … + n characters' worth of copying, which is O(n²) in total length.
* `buildString` appends into a `StringBuilder`, whose buffer grows geometrically like an `ArrayList`.

The standard library helps: `distinct()` and `toSet()` are O(n) average because they use hash sets internally.

---

## 11. Dart Example

```dart
/// O(n × m): List.contains is a linear scan.
List<Student> enrolledSlow(List<Student> all, List<String> enrolledIds) =>
    all.where((s) => enrolledIds.contains(s.id)).toList();

/// O(n + m) average: Set.contains is O(1) on average.
List<Student> enrolledFast(List<Student> all, List<String> enrolledIds) {
  final ids = enrolledIds.toSet();
  return all.where((s) => ids.contains(s.id)).toList();
}

class Student {
  Student(this.id, this.name);
  final String id;
  final String name;
}
```

Dart collection costs to remember:

| Operation | Complexity |
| --------- | ---------: |
| `list[i]`, `list.add(x)` | O(1), O(1) amortized |
| `list.insert(0, x)`, `list.removeAt(0)` | O(n) |
| `list.contains(x)`, `list.indexOf(x)` | O(n) |
| `set.contains(x)`, `map[key]` | O(1) average |
| `ListQueue.addFirst` / `removeFirst` | O(1) amortized |

If you process items from the front of a list in a loop, use a `Queue` (`ListQueue` from `dart:collection`) — `removeAt(0)` in a loop is O(n²).

---

## 12. Android Example

**DiffUtil.** When a `ListAdapter`'s list changes, `DiffUtil` computes the minimal set of insertions and removals using Eugene Myers' difference algorithm. Its documentation gives the cost as **O(N + D²)** — N items, D edits — plus an additional **O(MN)** when move detection is enabled. For large lists with many changes this is real work, which is why `ListAdapter` / `AsyncListDiffer` run it on a background thread.

```kotlin
class StudentAdapter : ListAdapter<Student, StudentViewHolder>(Diff) {

    object Diff : DiffUtil.ItemCallback<Student>() {
        override fun areItemsTheSame(old: Student, new: Student) = old.id == new.id   // O(1)
        override fun areContentsTheSame(old: Student, new: Student) = old == new      // O(fields)
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int) = StudentViewHolder.create(parent)
    override fun onBindViewHolder(holder: StudentViewHolder, position: Int) = holder.bind(getItem(position))
}
```

Keep the callbacks O(1): never search a list inside `areItemsTheSame`.

**Room and SQLite indexes.** `SELECT * FROM student WHERE email = ?` without an index scans every row — O(n). With an index (a B-tree), the lookup is O(log n).

```kotlin
@Entity(indices = [Index(value = ["email"], unique = true)])
data class StudentEntity(@PrimaryKey val id: String, val email: String, val name: String)
```

**Compose and RecyclerView** build and bind only the rows on screen, so scrolling a 10,000-row list costs O(visible rows) per frame, not O(n).

---

## 13. Flutter Example

```dart
// ❌ O(n) up front: builds every row immediately, even off-screen ones.
Widget buildAll(List<Course> courses) => SingleChildScrollView(
      child: Column(children: [for (final c in courses) CourseTile(course: c)]),
    );

// ✅ O(visible) per frame: builds rows lazily as they scroll into view.
Widget buildLazy(List<Course> courses) => ListView.builder(
      itemCount: courses.length,
      itemBuilder: (context, i) => CourseTile(course: courses[i]),
    );
```

* `Column` with 10,000 children creates 10,000 widgets and lays them all out — O(n) time and memory before the first frame.
* `ListView.builder` calls `itemBuilder` only for rows near the viewport, so the cost per frame depends on screen size, not list length.

<!-- diagram: diagrams/11-listview-builder.mmd -->
```mermaid
flowchart TB
    Data["10,000 course items"]
    Data --> Eager["Column / ScrollView with all children"]
    Data --> Lazy["ListView.builder · FlatList · LazyColumn"]
    Eager --> ER["Builds 10,000 widgets up front<br/>O(n) time and memory"]
    Lazy --> LR["Builds ~15 visible rows, recycles as you scroll<br/>O(visible) per frame"]
```

The same idea applies to filtering: if a search box filters a large list on every keystroke, debounce the input and run the filter in an isolate (`compute` / `Isolate.run`) so the main isolate keeps rendering.

---

## 14. iOS Example

Swift's standard library documents the complexity of each operation. A few are surprising:

```swift
struct Student { let id: String; let name: String }

// O(n × m): Array.contains is a linear scan.
func enrolledSlow(_ all: [Student], _ ids: [String]) -> [Student] {
    all.filter { ids.contains($0.id) }
}

// O(n + m) average: Set.contains is O(1) on average.
func enrolledFast(_ all: [Student], _ ids: [String]) -> [Student] {
    let idSet = Set(ids)
    return all.filter { idSet.contains($0.id) }
}
```

| Operation | Complexity | Note |
| --------- | ---------: | ---- |
| `array[i]`, `array.append(x)` | O(1), O(1) amortized | |
| `array.insert(x, at: 0)`, `array.removeFirst()` | O(n) | Shifts every element |
| `array.contains(x)`, `firstIndex(of:)` | O(n) | Linear scan |
| `set.contains(x)`, `dict[key]` | O(1) average | Hashing |
| `string.count` | **O(n)** | Characters are grapheme clusters of variable length, so Swift must walk the string |

That last row catches many developers: calling `text.count` inside a loop over a long string makes the loop quadratic. Cache the count, or work with `utf8` / `utf16` views when you need fixed-size units.

**Diffable data sources** (`UICollectionViewDiffableDataSource`) diff snapshots by item identifier, so identifiers must be unique and hashing must be cheap.

---

## 15. React Native Example

```ts
type Student = { id: string; name: string };

// O(n × m): Array.prototype.includes is a linear scan.
const enrolledSlow = (all: Student[], ids: string[]) =>
  all.filter(s => ids.includes(s.id));

// O(n + m) average: Set.has is O(1) on average.
const enrolledFast = (all: Student[], ids: string[]) => {
  const idSet = new Set(ids);
  return all.filter(s => idSet.has(s.id));
};

// O(n²): spreading copies the whole array on every iteration.
function collectSlow(rows: Student[]): Student[] {
  let out: Student[] = [];
  for (const r of rows) out = [...out, r];
  return out;
}
```

* `[...out, r]` inside a loop copies the whole array every time — O(n²) total. Use `push`, or build the result with `map` / `filter`.
* `array.shift()` usually moves every remaining element — O(n). Processing a queue with `shift()` in a loop is quadratic.
* `FlatList` renders only a window of rows around the viewport, so a 10,000-item list costs O(visible) per frame. `getItemLayout` lets it jump to any row without measuring all the rows before it.

---

## 16. FinTech Example

### Reconciliation: O(n × m) → O(n + m)

At the end of each day, the PayFlow merchant dashboard matches its payments against the bank's settlement file.

```kotlin
data class Payment(val txnId: String, val amountPaise: Long)
data class Settlement(val txnId: String, val amountPaise: Long)

/** O(n + m) average: index settlements by transaction ID, then look each payment up. */
fun unmatched(payments: List<Payment>, settlements: List<Settlement>): List<Payment> {
    val settledById = settlements.associateBy { it.txnId }          // O(m)
    return payments.filter { p ->                                     // O(n)
        val s = settledById[p.txnId]                                  // O(1) average
        s == null || s.amountPaise != p.amountPaise
    }
}
```

For a merchant with 50,000 payments and 50,000 settlements, the nested-loop version does up to 2.5 billion checks. The indexed version does about 100,000 operations.

<!-- diagram: diagrams/12-reconciliation.mmd -->
```mermaid
flowchart TB
    In["n payments · m settlement records"]
    In --> A["For each payment,<br/>scan all settlements"]
    In --> B["Build HashMap of settlements by txnId,<br/>then look up each payment"]
    A --> AR["O(n × m)<br/>50k × 50k = 2.5 billion checks"]
    B --> BR["O(n + m) average<br/>~100k operations"]
```

### Other Payment Operations

| Operation | Approach | Complexity |
| --------- | -------- | ---------: |
| Idempotency check — "have we already processed this request ID?" | `HashSet` / database unique index | O(1) average / O(log n) |
| Card BIN range lookup | Sorted array of range starts + binary search | O(log n) |
| Velocity check — "more than 5 payments in 10 minutes?" | Sliding window over a timestamp queue | O(1) amortized per payment |
| Top merchants by volume | Heap of size k | O(n log k) |

The sliding-window technique gets its own chapter: [Sliding Window](../../03-algorithms/03-sliding-window/README.md).

---

## 17. EdTech Example

**Search-as-you-type.** Filtering 200,000 students on every keystroke is O(n × L) per keystroke (n names, comparing up to L characters). Typing a 10-letter name triggers 10 full scans.

| Approach | Per keystroke | Notes |
| -------- | ------------: | ----- |
| Filter the full list | O(n × L) | Fine for a class of 50–500 |
| Sorted names + binary search for the prefix | O(L log n + k) | k = number of matches shown |
| Trie of names | O(L + k) | More memory; see [Trie](../../02-data-structures/15-trie/README.md) |
| Server-side search | Network round trip | Best for very large or shared datasets |

**Leaderboards.** Showing the top 10 of 200,000 students doesn't require sorting everyone (O(n log n)). A min-heap of size 10 finds them in O(n log 10) ≈ O(n).

**Attendance reports.** Grouping attendance by class with a `HashMap<ClassId, MutableList<Record>>` is one O(n) pass. Filtering the full list separately for each of c classes is O(n × c).

---

## 18. AI Example

Big O explains the most important performance limits of language models.

* **Attention is quadratic in context length.** When a model processes a prompt of n tokens, each token attends to every earlier token, so the attention work per layer grows as **O(n²)**. Doubling the prompt length roughly quadruples that part of the work. This is why long prompts make the time to first token grow quickly.
* **The KV cache makes generation linear per token.** When generating, the model caches the keys and values of earlier tokens. Each new token then attends to n cached entries — **O(n)** per token — instead of recomputing everything, which would be O(n²) per token.
* **Embedding search.** Finding the most similar of N stored embeddings by brute force is **O(N × d)** for d-dimensional vectors. Approximate nearest-neighbor indexes such as HNSW answer queries in time that grows roughly logarithmically in N in practice, trading a little accuracy for a large speedup.

<!-- diagram: diagrams/13-attention-kv-cache.mmd -->
```mermaid
flowchart TB
    P["Prompt of n tokens"] --> Pre["Prefill: every token attends to every earlier token<br/>O(n²) per layer"]
    Pre --> Gen["Generate token n+1"]
    Gen --> KV["With KV cache: attend to n cached keys<br/>O(n) per token"]
    Gen --> NoKV["Without cache: recompute everything<br/>O(n²) per token"]
```

| Operation | Complexity |
| --------- | ---------- |
| Prefill (processing the prompt), attention part | O(n²) per layer |
| Generating one token with a KV cache | O(n) attention + O(model size) for weights |
| Brute-force embedding search | O(N × d) |
| HNSW embedding search | Roughly O(log N) in practice |

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing contact search on a phone with 20,000 contacts, you would build a prefix index once in the background instead of scanning all contacts per keystroke. |
| **Stripe** | If designing a payout reconciliation tool, you would index records by transaction ID so matching stays linear as a merchant grows from hundreds to millions of payments. |
| **Razorpay** | If designing duplicate-payment protection, you would check idempotency keys in O(1) with a hash-based store rather than scanning recent payments. |
| **Paytm** | If designing a transaction history filter, you would push filtering into an indexed database query instead of loading everything and filtering in memory. |
| **Juspay** | If designing gateway selection over many payment methods, you would precompute rankings so each checkout does an O(1) or O(log n) lookup. |
| **Physics Wallah** | If designing a test leaderboard for a million students, you would compute top-k with a heap on the server and send only the ranks the app displays. |
| **Teachmint** | If designing bulk student import, you would detect duplicate IDs with a hash set so a district-sized import stays linear. |

---

## 20. Architecture Insight

A Staff Engineer uses Big O to ask one question early: **what happens to this design at 100× today's data?**

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Time vs memory | Hash sets and indexes — fast lookups, extra memory | Scans — no extra memory, slower at scale |
| Simplicity vs scalability | A straightforward loop that's fine for small n | An index or better algorithm that's ready for large n |
| Asymptotic vs constant factor | The best Big O | The best real speed for the n you actually have |
| Precompute vs compute on demand | Build an index once, pay memory and startup | Compute each time, pay per request |

How experienced teams apply this:

* **Know your real n.** Look at production data for the largest customers and most active users, not averages.
* **Watch for n that grows silently.** Message history, transaction history, downloaded content, and cached items grow every day a user keeps the app.
* **Classify cost by frequency.** O(n²) once a week in a background job can be fine; O(n) per frame or per keystroke may not be.
* **Check library complexity.** Most quadratic bugs are a linear library call inside a loop.
* **Measure after reasoning.** Big O picks the candidate; profiling on real devices confirms it.

Experienced engineers ask:

> "What is n for our biggest user — and how fast is it growing?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse is adding search-as-you-type to the teacher app. A teacher normally searches their own class (30–60 students). District administrators use the same screen to search all 200,000 students in their district, which the app syncs for offline use.

**Should the team:**

* **Option A** — Filter the in-memory list on every keystroke (O(n) per keystroke), debounced and off the main thread?
* **Option B** — Build a sorted name index in the background after sync, and answer each keystroke with a binary search for the prefix (O(L log n + k))?

<!-- diagram: diagrams/14-search-decision.mmd -->
```mermaid
flowchart TB
    Q["Search students as the teacher types"] --> N{"How many students<br/>on the device?"}
    N -->|"a class · ~50–500"| A["Option A · filter the list per keystroke<br/>O(n) · simple, instant"]
    N -->|"a district · ~200,000"| B["Option B · sorted name index + binary search<br/>O(log n + k) per keystroke"]
    A --> AR["Debounce input · run off the main thread"]
    B --> BR["Build index once in the background"]
```

**Discussion:** For a class of 60, Option A does 60 comparisons per keystroke — effectively instant, with no index to build or keep in sync. An index would add memory, code, and invalidation logic for no visible gain.

For a district of 200,000, Option A does 200,000 string comparisons per keystroke. Even debounced and off the main thread, results lag and the phone heats up. Option B pays O(n log n) once to sort, then each keystroke takes about 18 comparisons to find the prefix range, plus the k results shown.

Production apps typically **choose based on n**: Option A for class-sized data, Option B (or server-side search) once the dataset can exceed a few thousand entries. Both options debounce input and keep work off the main thread. The real lesson is to design for the largest n the feature can see, not the typical one.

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

* Big O describes how an algorithm's work grows with input size n, independent of any machine.
* Keep the fastest-growing term and drop constants: 3n² + 5n + 20 is O(n²).
* O is an upper bound, Ω a lower bound, Θ a tight bound; best, average, and worst case are separate questions about which input.
* Sequential code adds, nested code multiplies, halving gives logarithms.
* The classes O(1), O(log n), O(n), O(n log n), O(n²), O(2ⁿ) differ by orders of magnitude at real sizes.
* Amortized O(1) — like `ArrayList.add` — means rare expensive steps average out.
* Hidden O(n) library calls inside loops (`contains`, `indexOf`, `removeAt(0)`, string `+`, Swift `count`) are the most common source of quadratic bugs.
* Big O picks the algorithm for large n; constants, cache behavior, and real n decide what's fastest in practice.

**Next chapters:** [Stack vs Heap](../03-stack-vs-heap/README.md) · [Space Complexity](../05-space-complexity/README.md) · [References](../06-references/README.md)

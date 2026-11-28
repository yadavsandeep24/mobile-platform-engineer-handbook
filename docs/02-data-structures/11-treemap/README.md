# Chapter 18 – TreeMap

> **Volume 2 – Data Structures**
>
> *"A hash map knows where everything is. A tree map also knows what comes next."*

---

## 1. Introduction

It's 10:40, and a student opens EduVerse's timetable widget. It should show the class in progress and the next one coming up.

A [hash map](../09-hashmap/README.md) from start time to class can answer "what starts at exactly 11:15?" in O(1). But it can't answer "what's the **next** class after 10:40?" — its keys are scattered across buckets in no useful order. It would have to check every key: O(n).

A **sorted map** keeps its keys in order, so it can answer questions about **neighbors and ranges**: the largest key at or before 10:40 (the class in progress), the smallest key after it (the next class), or every key between 9:00 and 13:00.

`TreeMap` — Java's and Kotlin's sorted map — stores entries in a **balanced binary search tree**, giving O(log n) lookups, insertions, deletions, and neighbor queries. This chapter builds up the binary search tree, shows why it must stay balanced, and applies sorted maps to fee tiers, timetables, statements, and captions.

<!-- diagram: diagrams/01-next-class.mmd -->
```mermaid
flowchart TB
    Q["Now 10:40 · next class?"] --> H
    Q --> T
    subgraph H["HashMap"]
        H1["keys in no order"] --> H2["scan all keys · O(n)"]
    end
    subgraph T["TreeMap"]
        T1["keys sorted"] --> T2["ceilingKey(10:40)<br/>→ 11:15 · O(log n)"]
    end
    H ~~~ T
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain the binary search tree property and how search, insertion, and deletion work.
* Explain why unbalanced trees degrade to O(n) and how rotations and red-black rules prevent it.
* Use floor, ceiling, first, last, and range operations on a sorted map.
* Compare `TreeMap` with `HashMap` and with a sorted array plus binary search.
* Recognize B-trees in SQLite and Room indexes.
* Implement sorted lookups on platforms without a built-in sorted map (Swift, JavaScript).

---

## 2. Why Was the TreeMap Invented?

### The Problem: Order Matters

Sorted arrays support binary search in O(log n) — [Volume 3](../../03-algorithms/01-binary-search/README.md) covers it in depth — but inserting into the middle of an array shifts elements: O(n). Linked lists insert in O(1) once you're at the right place, but finding that place is O(n). Programs that need both fast updates **and** ordered queries needed something better.

### The Idea: A Tree Shaped Like Binary Search

A **binary search tree (BST)**, described by several researchers around 1960, stores keys so that a lookup follows the same path binary search would: compare with a node, go left for smaller keys, right for larger ones. Each comparison discards one subtree. Inserting means walking down to an empty spot and linking a new node — no shifting.

### Keeping It Balanced

A BST is only fast if it's bushy. Insert keys in sorted order and it degenerates into a chain. Self-balancing trees fix that: **AVL trees** (Adelson-Velsky and Landis, 1962) and **red-black trees** (from Rudolf Bayer's 1972 work, named by Guibas and Sedgewick in 1978). Java's `TreeMap` is a red-black tree.

> **Clarification:** "Tree" here is a data structure — nodes with up to two children — not the view tree or widget tree from UI frameworks.

---

## 3. Problem Statement

> **How can a program store key–value pairs so that it can insert, delete, and find keys — and also find neighbors and ranges — in O(log n)?**

### EduVerse

The class in progress and the next class; quiz score bands mapped to grades; the caption to display at a video's playback position; lessons released between two dates.

### PayFlow

Fee tiers by amount; transactions within a statement period; exchange-rate snapshots by timestamp ("the rate in effect at 14:32"); price levels in a trading order book.

### Engineering Challenge

| Application     | Sorted key | Query |
| --------------- | ---------- | ----- |
| Messaging App | Message timestamp | Messages before a cursor (paging) |
| Video Streaming | Caption start time | Caption at time t (floor) |
| FinTech App | Amount threshold | Fee tier for an amount (floor) |
| EdTech App | Class start time | Next class (ceiling) |
| AI Assistant | Character offset | Chunk containing an offset (floor) |

Engineers must decide:

* Do we need order, or only exact lookups (a hash map)?
* Is the data static (sorted array) or changing (tree)?
* Is the data in memory, or in a database with an index?
* What comparator defines the order?

---

## 4. Internal Working

### The BST Property

For every node, all keys in its **left** subtree are smaller, and all keys in its **right** subtree are larger. An in-order traversal (left, node, right) therefore visits keys in sorted order.

<!-- diagram: diagrams/02-bst-property.mmd -->
```mermaid
flowchart TB
    R["9:00"] --> L["8:00"]
    R --> Rt["10:30"]
    Rt --> RL["10:00"]
    Rt --> RR["11:15"]
    N["left subtree < node < right subtree"] ~~~ R
```

### Search

Start at the root. If the target equals the node's key, done. If it's smaller, go left; if larger, go right. If you reach null, the key isn't present. The number of comparisons is at most the tree's **height**.

<!-- diagram: diagrams/03-bst-search.mmd -->
```mermaid
flowchart TB
    S["get 10:00"] --> A{"10:00 vs 9:00"}
    A -->|"larger · go right"| B{"10:00 vs 10:30"}
    B -->|"smaller · go left"| C{"10:00 vs 10:00"}
    C -->|"equal"| F["found · 3 comparisons"]
```

### Insert and Delete

* **Insert:** search for the key; if absent, attach a new node where the search ended. If present, replace the value.
* **Delete:** a leaf is simply removed; a node with one child is replaced by that child; a node with two children is replaced by its **in-order successor** (the smallest key in its right subtree), which is then removed from there.

### Why Balance Matters

The height of a BST depends on insertion order. Random insertions give a height around 2–3 × log₂ n on average, but sorted insertions — timestamps, auto-increment IDs — produce a chain of height n, and every operation becomes O(n).

<!-- diagram: diagrams/05-degenerate.mmd -->
```mermaid
flowchart TB
    A["1"] --> B["2"]
    B --> C["3"]
    C --> D["4"]
    D --> E["5"]
    E --> N["height = n<br/>search O(n)"]
```

### Rotations

A **rotation** relinks a node with one of its children, moving one up and the other down, while keeping the BST order. Balanced trees apply rotations during insertion and deletion to keep the height logarithmic. Each rotation is O(1).

<!-- diagram: diagrams/06-rotation.mmd -->
```mermaid
flowchart TB
    subgraph Before["Before · height 3"]
        a1["1"] --> b1["2"]
        b1 --> c1["3"]
    end
    subgraph After["After rotateLeft(1) · height 2"]
        b2["2"] --> a2["1"]
        b2 --> c2["3"]
    end
    Before --> After
```

### Red-Black Trees

A red-black tree colors each node and enforces a few rules. After each insertion or deletion it recolors nodes and performs at most a few rotations to restore them. You rarely implement one yourself — but the guarantee matters: the height is at most about 2 log₂(n + 1), so every operation is O(log n).

<!-- diagram: diagrams/07-red-black.mmd -->
```mermaid
flowchart TB
    R1["every node is red or black"] --> R2["root is black"]
    R2 --> R3["a red node has<br/>no red child"]
    R3 --> R4["every root-to-null path has<br/>the same number of black nodes"]
    R4 --> H["height ≤ 2 log₂(n + 1)<br/>→ O(log n) operations"]
```

> **Simplified model:** The exact recoloring and rotation cases are an implementation detail. What an engineer needs is: balanced → height O(log n) → every operation O(log n), whatever the insertion order.

### Navigation Queries

Because the tree is ordered, one root-to-leaf walk can find neighbors of any target, present or not:

| Operation | Returns |
| --------- | ------- |
| `floorKey(x)` | Largest key ≤ x |
| `ceilingKey(x)` | Smallest key ≥ x |
| `lowerKey(x)` / `higherKey(x)` | Largest key < x / smallest key > x |
| `firstKey()` / `lastKey()` | Smallest / largest key |
| `subMap(a, b)` / `headMap(x)` / `tailMap(x)` | Views of a key range |

<!-- diagram: diagrams/08-floor-ceiling.mmd -->
```mermaid
flowchart TB
    K["keys: 8:00 · 9:00 · 10:00 · 10:30 · 11:15"] --> T["target 10:40"]
    T --> F["floorKey → 10:30<br/>class in progress"]
    T --> C["ceilingKey → 11:15<br/>next class"]
    T --> L["lowerKey → 10:30<br/>higherKey → 11:15"]
```

---

## 5. TreeMap Representation

### The JVM

`java.util.TreeMap` (what Kotlin's `sortedMapOf()` and `toSortedMap()` return) stores:

| Field | Meaning |
| ----- | ------- |
| `root` | Root entry |
| `comparator` | Defines order; null means the keys' natural order (`Comparable`) |
| `size` | Number of entries |
| `Entry` | `key`, `value`, `left`, `right`, `parent`, `color` |

<!-- diagram: diagrams/10-node-layout.mmd -->
```mermaid
flowchart TB
    subgraph Node["TreeMap.Entry"]
        direction TB
        k["key"] ~~~ v["value"]
        l["left"] ~~~ r["right"]
        p["parent"] ~~~ c["color"]
    end
    Node --> Cost["one object per entry<br/>more memory than HashMap"]
```

Each entry is an object with five references plus a color flag, so a `TreeMap` uses more memory per entry than a `HashMap` and has poorer cache locality than a sorted array.

### Other Runtimes

| Platform | Sorted map | Notes |
| -------- | ---------- | ----- |
| Kotlin / Java | `TreeMap` | Red-black tree; `NavigableMap` API |
| Dart | `SplayTreeMap` | Self-adjusting splay tree: amortized O(log n); recently accessed keys move near the root |
| Swift | No standard sorted dictionary | Sorted array + binary search, or a third-party tree |
| JavaScript | No built-in sorted map | Sorted array + binary search, or a library |
| SQLite (Room, Core Data, Drift) | B-tree indexes | `ORDER BY` and range `WHERE` clauses on indexed columns |

### B-Trees: Sorted Maps on Disk

Databases store indexes in **B-trees**: each node holds many sorted keys and has many children, so the tree is very shallow and each node fits a disk page. SQLite — under Room, Core Data, and Flutter's `sqflite` and Drift — uses B-trees for tables and indexes. When you write `WHERE createdAt BETWEEN ? AND ? ORDER BY createdAt` on an indexed column, SQLite performs a tree-map range query.

<!-- diagram: diagrams/11-btree.mmd -->
```mermaid
flowchart TB
    Root["[ 1 Mar · 1 Jun ]"] --> P1["[ Jan · Feb ]"]
    Root --> P2["[ Mar · Apr · May ]"]
    Root --> P3["[ Jun · Jul · … ]"]
    P2 --> Leaf["rows in date order<br/>range scan reads neighbors"]
```

---

## 6. Step-by-Step Execution

EduVerse stores class start times as minutes since midnight: 9:00 = 540, 10:30 = 630, 8:00 = 480, 11:15 = 675, 10:00 = 600.

<!-- diagram: diagrams/04-insert-trace.mmd -->
```mermaid
flowchart TB
    I1["put 540 · root"] --> I2["put 630 · right of 540"]
    I2 --> I3["put 480 · left of 540"]
    I3 --> I4["put 675 · right of 630"]
    I4 --> I5["put 600 · left of 630"]
    I5 --> Tree["540 · left 480 · right 630<br/>630 · left 600 · right 675"]
```

**Step 1:** `put(540, "Maths")`. The tree is empty → 540 becomes the root.

**Step 2:** `put(630, "Physics")`. 630 > 540 → attach as the right child of 540.

**Step 3:** `put(480, "Assembly")`. 480 < 540 → left child of 540.

**Step 4:** `put(675, "Chemistry")`. 675 > 540 → right; 675 > 630 → right child of 630.

**Step 5:** `put(600, "English")`. 600 > 540 → right; 600 < 630 → left child of 630. (These insertions happen to keep the tree balanced, so no rotations are needed.)

**Step 6:** `ceilingKey(640)` — the next class after 10:40. At 540: 540 < 640, go right. At 630: 630 < 640, go right. At 675: 675 ≥ 640, so it's a candidate; go left to look for something smaller but still ≥ 640. Left is null → answer **675 (11:15, Chemistry)**.

**Step 7:** `floorKey(640)` — the class in progress. At 540: ≤ 640, candidate; go right. At 630: ≤ 640, better candidate; go right. At 675: > 640, go left: null → answer **630 (10:30, Physics)**.

**Step 8:** `subMap(540, true, 630, true)` — classes from 9:00 to 10:30. Find 540, then walk successors in order: 540, 600, 630. Stop at 675 > 630.

Each query walked a single path of at most 3 nodes — the height of this tree.

---

## 7. Time Complexity

| Operation | Balanced tree (TreeMap) | Unbalanced BST (worst) | HashMap | Sorted array |
| --------- | ----------------------: | ---------------------: | ------: | -----------: |
| get / containsKey | O(log n) | O(n) | O(1) avg | O(log n) |
| put | O(log n) | O(n) | O(1) amortized | O(n) |
| remove | O(log n) | O(n) | O(1) avg | O(n) |
| floor / ceiling | O(log n) | O(n) | O(n) | O(log n) |
| first / last | O(log n) | O(n) | O(n) | O(1) |
| range of k keys | O(log n + k) | O(n) | O(n) | O(log n + k) |
| iterate in order | O(n) | O(n) | O(n log n) (sort first) | O(n) |

### Why O(log n)

Every operation walks one path from the root, doing constant work per level. In a balanced tree, each level holds roughly twice as many nodes as the one above, so a tree of n nodes has about log₂ n levels: around 20 for a million entries. A red-black tree's height is at most about twice that.

### Range Queries

<!-- diagram: diagrams/09-range-query.mmd -->
```mermaid
flowchart TB
    Q["payments from 1 Mar to 31 Mar"] --> S["descend to first key ≥ 1 Mar<br/>O(log n)"]
    S --> W["walk successors in order"]
    W --> E["stop at first key > 31 Mar"]
    E --> C["O(log n + k)<br/>k = results"]
```

Finding the start of a range costs O(log n); each subsequent key is the in-order successor, found in amortized O(1). So reporting k keys costs O(log n + k) — independent of how many keys lie outside the range.

### Comparisons Aren't Free

Each step calls the comparator. Comparing long strings is O(length), and a slow or inconsistent comparator affects every operation. The comparator must define a **total order** consistent with equality: if `compare(a, b) == 0`, the tree treats a and b as the **same key**.

---

## 8. Space Complexity

| Structure | Memory |
| --------- | ------ |
| `TreeMap` | O(n): one entry object per key, with five references + color |
| `HashMap` | O(n): node per key + bucket array |
| Sorted array of keys and values | O(n): two compact arrays, no per-entry objects |
| Recursion during traversal | O(log n) stack for balanced trees |

For static or rarely changing data, a sorted array with binary search gives the same O(log n) queries with far less memory and better cache behavior ([Design Decision Lab](#21-design-decision-lab)).

---

## 9. Advantages and Risks

**Advantages:**

* Keys always in sorted order; in-order iteration is free.
* Floor, ceiling, first, last, and range queries in O(log n).
* O(log n) worst case — no hash-flooding risk, no resize spikes.
* Custom ordering with a comparator.

**Risks:**

* **Slower exact lookups** than a hash map (O(log n) vs O(1)) and more memory per entry.
* **Inconsistent comparators** — `compare(a, b) == 0` for distinct objects silently merges them.
* **Mutable keys** — changing a field used by the comparator corrupts the order.
* **Hand-rolled unbalanced BSTs** — O(n) on sorted input.
* **No built-in sorted map** in Swift and JavaScript — teams write subtle binary-search bugs.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
import java.util.TreeMap

/** Fee percentage by minimum amount (in rupees). */
val feeTiers = TreeMap<Long, Double>().apply {
    put(0, 2.0)
    put(1_000, 1.5)
    put(10_000, 1.0)
    put(100_000, 0.8)
}

/** Returns the fee in rupees for [amount], using the tier whose threshold is the largest ≤ amount. */
fun feeFor(amount: Long): Double {
    val rate = feeTiers.floorEntry(amount)?.value ?: error("negative amount")
    return amount * rate / 100
}

fun main() {
    println(feeFor(25_000))                     // 250.0 — tier 10,000 → 1%
    println(feeFor(999))                        // 19.98 — tier 0 → 2%
    println(feeTiers.headMap(10_000).keys)      // [0, 1000] — thresholds below 10,000
    println(feeTiers.descendingMap().firstKey())   // 100000
}
```

What happens internally:

* `floorEntry` walks one root-to-leaf path, remembering the best candidate ≤ the amount: O(log n).
* `headMap` returns a **view**, not a copy — iterating it walks the tree in order.
* Keys are `Long`s with natural ordering; a `TreeMap(comparator)` constructor supports any order.

> **Note:** Real payment systems store money as integer minor units (paise) or `BigDecimal`, not `Double`. The example uses `Double` only for the percentage.

<!-- diagram: diagrams/12-fee-tiers.mmd -->
```mermaid
flowchart TB
    T["tiers: 0 → 2% · 1,000 → 1.5%<br/>10,000 → 1% · 1,00,000 → 0.8%"] --> Q["amount ₹25,000"]
    Q --> F["floorEntry(25,000)<br/>→ 10,000 · 1%"]
    F --> Fee["fee ₹250"]
```

---

## 11. Dart Example

```dart
import 'dart:collection';

void main() {
  // Minutes since midnight → class name, kept sorted by key.
  final timetable = SplayTreeMap<int, String>()
    ..[540] = 'Maths'
    ..[630] = 'Physics'
    ..[480] = 'Assembly'
    ..[675] = 'Chemistry'
    ..[600] = 'English';

  const now = 640;                                   // 10:40
  final current = timetable.lastKeyBefore(now + 1);  // largest key ≤ now
  final next = timetable.firstKeyAfter(now);         // smallest key > now
  print('${timetable[current]} → next ${timetable[next]}');   // Physics → next Chemistry
  print(timetable.keys.toList());                    // [480, 540, 600, 630, 675]
}
```

* `SplayTreeMap` is Dart's sorted map: iteration follows key order, and `firstKeyAfter` / `lastKeyBefore` give strict neighbors.
* A splay tree moves each accessed key to the root, so repeated access to the same keys is fast; its guarantees are amortized O(log n).
* There's no `floorKey`, so "≤ now" is written as `lastKeyBefore(now + 1)` for integer keys.

---

## 12. Android Example

```kotlin
import androidx.room.*
import kotlinx.coroutines.flow.Flow

@Entity(indices = [Index("createdAt")])                // B-tree index on createdAt
data class Payment(
    @PrimaryKey val id: String,
    val amountPaise: Long,
    val createdAt: Long,                               // epoch millis
)

@Dao
interface PaymentDao {
    /** Statement for a period: an index range scan, O(log n + k). */
    @Query("SELECT * FROM Payment WHERE createdAt >= :from AND createdAt < :to ORDER BY createdAt")
    fun statement(from: Long, to: Long): Flow<List<Payment>>

    /** Latest payment before a cursor, for paging backwards. */
    @Query("SELECT * FROM Payment WHERE createdAt < :before ORDER BY createdAt DESC LIMIT 1")
    suspend fun previous(before: Long): Payment?
}
```

* The index makes SQLite keep `createdAt` values in a B-tree; the range query seeks to `from` and reads rows in order until `to`.
* Without the index, SQLite would scan every row and sort them — O(n log n) per query.
* `previous` is a floor-style query (`lowerKey`) answered by the same index.

---

## 13. Flutter Example

```dart
import 'dart:collection';
import 'package:flutter/material.dart';

class StatementList extends StatelessWidget {
  const StatementList({super.key, required this.payments});
  final List<({DateTime day, int amountPaise})> payments;

  @override
  Widget build(BuildContext context) {
    // Group by day, newest day first.
    final byDay = SplayTreeMap<DateTime, List<int>>((a, b) => b.compareTo(a));
    for (final p in payments) {
      byDay.putIfAbsent(p.day, () => []).add(p.amountPaise);
    }
    return ListView(
      children: [
        for (final entry in byDay.entries) ...[
          ListTile(title: Text('${entry.key.toLocal()}'.split(' ').first)),
          for (final a in entry.value) Text('₹${(a / 100).toStringAsFixed(2)}'),
        ],
      ],
    );
  }
}
```

* A custom comparator (`b.compareTo(a)`) keeps days in descending order, so sections come out newest first without a separate sort.
* `putIfAbsent` creates each day's list once — O(log d) per payment for d days.
* For long statements, build the grouped map in a view model or isolate instead of in `build`, and use `ListView.builder`.

---

## 14. iOS Example

```swift
/// Index of the first element ≥ target in a sorted array (ceiling position).
func lowerBound<T: Comparable>(_ a: [T], _ target: T) -> Int {
    var lo = 0, hi = a.count
    while lo < hi {
        let mid = lo + (hi - lo) / 2
        if a[mid] < target { lo = mid + 1 } else { hi = mid }
    }
    return lo
}

let starts = [480, 540, 600, 630, 675]           // sorted class start times
let now = 640
let c = lowerBound(starts, now)                   // first index with value ≥ now
let next = c < starts.count ? starts[c] : nil     // ceiling → 675
let f = lowerBound(starts, now + 1)               // first index with value > now
let current = f > 0 ? starts[f - 1] : nil         // floor → 630
print(next ?? -1, current ?? -1)                  // 675 630
```

* Swift has no standard sorted dictionary, so sorted data is usually a sorted array plus binary search.
* `lowerBound` returns the insertion point: the ceiling's index. The floor is the element just before the first index whose value is > target.
* Inserting into the middle of a sorted array is O(n) — fine for hundreds of items or data that changes rarely.

---

## 15. React Native Example

```ts
type Caption = { start: number; end: number; text: string };

/** Caption visible at time t (seconds), or undefined. captions must be sorted by start. */
export function captionAt(captions: Caption[], t: number): Caption | undefined {
  let lo = 0, hi = captions.length - 1, best = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >>> 1;
    if (captions[mid].start <= t) { best = mid; lo = mid + 1; }   // candidate floor
    else hi = mid - 1;
  }
  const c = best >= 0 ? captions[best] : undefined;
  return c && t < c.end ? c : undefined;
}
```

* JavaScript has no built-in sorted map; for read-only data a sorted array with binary search is the best tool anyway.
* Called on every playback progress event, it costs about 14 comparisons for 10,000 captions instead of a scan.
* `>>> 1` halves without floating point; `lo + hi` can't overflow for array indexes in JavaScript.

<!-- diagram: diagrams/13-captions.mmd -->
```mermaid
flowchart TB
    P["playback at 72.4 s"] --> F["floor(72.4) among<br/>caption start times"]
    F --> C["caption starting at 70.1 s"]
    C --> E{"72.4 < its end?"}
    E -->|"yes"| Show["show it"]
    E -->|"no"| Hide["no caption"]
```

---

## 16. FinTech Example

### Rates in Effect at a Time

PayFlow stores exchange-rate snapshots by timestamp. The rate for a payment made at 14:32 is `floorEntry(14:32)` — the latest snapshot at or before that moment. The same pattern applies to fee schedules, tax rates, and merchant pricing that change over time.

### Statements and Order Books

* A statement is a range query: all transactions from the 1st to the end of the month, in order — a database index range scan.
* A trading order book keeps bids and asks in sorted maps keyed by price; the best bid is `lastKey()` and the best ask is `firstKey()`, both O(log n).

---

## 17. EdTech Example

| EduVerse feature | Sorted-map query |
| ---------------- | ---------------- |
| Class in progress / next class | floor / ceiling on start times |
| Grade from score | floor on band thresholds (90 → A, 75 → B, …) |
| Captions during playback | floor on caption start times |
| Lessons released this week | range query on release dates |
| Paging chat history | keys before a cursor, descending |

---

## 18. AI Example

* **Chunk lookup in retrieval.** A document is split into chunks for embedding; to cite the source of a character offset, find the chunk with the largest start offset ≤ that offset — a floor query.
* **Transcripts and timestamps.** Speech-to-text output is a sorted list of word timings; tapping a word seeks the video with a floor lookup, and playback highlights words the same way.
* **Rate limits by time.** Token-usage logs keyed by timestamp support "tokens used in the last hour" with a range query.
* **Model version routing.** A sorted map of app versions to model configurations finds the configuration for any version with a floor lookup.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a calendar widget, you would find the current and next events with floor and ceiling queries on start times. |
| **Stripe** | If designing tiered pricing, you would look up the applicable tier with a floor query on volume thresholds. |
| **Adyen** | If designing settlement reports, you would query transactions by an indexed time range. |
| **Razorpay** | If designing currency conversion, you would use the rate snapshot in effect at payment time (floor on timestamp). |
| **Paytm** | If designing passbook paging, you would fetch entries before a cursor using an indexed descending query. |
| **Physics Wallah** | If designing lecture captions, you would binary-search a sorted caption array on every playback tick. |
| **Teachmint** | If designing timetables, you would show the current and next class with neighbor queries. |

---

## 20. Architecture Insight

A Staff Engineer chooses between a hash map, a tree map, a sorted array, and a database index by asking **which queries need order and how often the data changes**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Exact lookups only | `HashMap` — O(1) | — |
| Neighbor/range queries, frequent updates | `TreeMap` — O(log n) everything | — |
| Neighbor/range queries, static data | Sorted array + binary search — compact | — |
| Large or persisted data | Database B-tree index | In-memory structure |
| Ordering rule | Natural order | Explicit comparator — test it |

How experienced teams apply this:

* **Push range queries into the database** with proper indexes rather than loading everything into memory.
* **Use sorted arrays for static lookup tables** (captions, tiers, rate snapshots shipped with the app).
* **Keep comparators consistent with equality**, and keys immutable.
* **Never hand-roll an unbalanced BST** for production data.

Experienced engineers ask:

> "Do we ever ask 'what's next' or 'what's in this range'? If not, why is this sorted?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's video player shows captions. A lecture has 10,000 captions that never change after download, and the player asks for the current caption on every progress update (several times per second).

**Should the team:**

* **Option A** — Load captions into a `TreeMap<Double, Caption>` and call `floorEntry` on each update?
* **Option B** — Keep captions in a sorted array and binary-search for the floor on each update?

<!-- diagram: diagrams/14-caption-decision.mmd -->
```mermaid
flowchart TB
    Start["10,000 captions<br/>read-only · queried every frame"] --> A
    Start --> B
    subgraph A["Option A — TreeMap"]
        A1["O(log n) floor"] --> A2["node per entry<br/>pointer chasing"]
    end
    subgraph B["Option B — sorted array"]
        B1["O(log n) binary search"] --> B2["compact<br/>cache-friendly"]
    end
    A ~~~ B
    B --> Pick["Choose B for static data"]
```

**Discussion:** Both answer the query in O(log n) — about 14 comparisons. The difference is everything else. Option A allocates an entry object per caption (plus boxed keys on the JVM), scatters them across the heap, and follows pointers on every lookup. Its strength — O(log n) insertion and deletion — is never used, because captions don't change.

Option B stores captions contiguously: less memory, faster loading (captions arrive already sorted by time), and cache-friendly binary search. It works identically on Kotlin, Swift, Dart, and JavaScript, which matters for a team sharing logic across platforms.

Production apps choose **Option B** for static data. If the data were edited constantly — a live collaborative caption editor — the tree map's O(log n) updates would win.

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

* A sorted map keeps keys in order and answers neighbor and range queries; a hash map can't.
* A binary search tree stores smaller keys to the left and larger to the right; operations cost O(height).
* Unbalanced trees degrade to O(n); red-black and AVL trees use rotations to keep height O(log n).
* `TreeMap` gives O(log n) get, put, remove, floor, ceiling, first, and last, and O(log n + k) ranges.
* Dart has `SplayTreeMap`; Swift and JavaScript use sorted arrays with binary search.
* Databases implement sorted maps as B-tree indexes — use them for persisted range queries.
* For static data, a sorted array matches a tree's query speed with less memory.

**Next chapters:** [HashSet](../10-hashset/README.md) · [TreeSet](../12-treeset/README.md) · [Heap](../13-heap/README.md)

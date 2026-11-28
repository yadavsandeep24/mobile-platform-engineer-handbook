# Chapter 17 – HashSet

> **Volume 2 – Data Structures**
>
> *"Sometimes the only question is: have I seen this before?"*

---

## 1. Introduction

PayFlow's payment provider sends a webhook whenever a payment succeeds. The provider guarantees delivery **at least once** — so when a network hiccup hides an acknowledgement, the same event arrives again.

If PayFlow's server processed every webhook it received, a customer could be credited twice for one payment. Before acting on an event, the server must answer one question: **have I already processed this event ID?**

It doesn't need a value for each ID — just whether it's present. That's a **set**: a collection of unique elements that answers "is x in here?" A **hash set** answers it in O(1) on average, using exactly the machinery of the [hash map](../09-hashmap/README.md) from Chapter 16 — keys without values.

Sets appear wherever uniqueness or membership matters: deduplicating events, tracking selected items in a list, finding absent students, blocking compromised cards, removing duplicate search results, and filtering stop words before AI processing.

<!-- diagram: diagrams/01-dedupe-events.mmd -->
```mermaid
flowchart TB
    In["webhooks arrive<br/>e1, e2, e1, e3"] --> C{"seen contains id?"}
    C -->|"no"| P["process<br/>seen.add(id)"]
    C -->|"yes"| S["skip duplicate"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how a hash set stores unique elements and why membership checks are O(1) on average.
* Replace O(n × m) list-membership loops with O(n + m) set-based ones.
* Compute union, intersection, and difference efficiently.
* Choose between hash sets, linked hash sets, sorted sets, and bitsets.
* Explain Bloom filters: their memory savings, false positives, and sizing.
* Use sets correctly in UI state on Compose, Flutter, SwiftUI, and React Native.

---

## 2. Why Was the HashSet Invented?

### The Problem: Uniqueness and Membership Are Everywhere

"Has this event been processed?", "Is this student enrolled?", "Which lessons has this user completed?" With a list, every membership check scans all elements — O(n) — and keeping a list free of duplicates means checking before every insertion.

### The Idea: A Hash Map Without Values

Sets come from mathematics (Georg Cantor's set theory, 1870s): an unordered collection where each element appears once. Once hash tables existed, the efficient implementation was obvious — use the element itself as the key and ignore the value. Java's `HashSet` literally wraps a `HashMap`, storing every element as a key with one shared placeholder value.

### Approximate Sets

In 1970, Burton Bloom asked a different question: what if a set could be **much smaller** in exchange for occasionally answering "maybe" for elements that aren't present? The **Bloom filter** he invented is used today in databases, browsers, and payment systems to avoid expensive lookups.

> **Clarification:** A set stores **elements**; a map stores **key → value** pairs. A set of IDs is equivalent to a map from ID to "present".

---

## 3. Problem Statement

> **How can a program store unique elements so that adding, removing, and checking membership takes constant time — and combine sets efficiently?**

### EduVerse

Which students are present; which lessons a student has completed; which items are selected in a multi-select list; whether a student has met a course's prerequisites.

### PayFlow

Processed webhook event IDs; blocked device IDs and card fingerprints; supported currency codes; payee IDs already shown in "recent payees".

### Engineering Challenge

| Application     | Set | Question |
| --------------- | --- | -------- |
| Messaging App | Read message IDs | Has this message been read? |
| Video Streaming | Watched episode IDs | Show the "watched" badge? |
| FinTech App | Processed event IDs | Is this webhook a duplicate? |
| EdTech App | Present student IDs | Who is absent? |
| AI Assistant | Seen document hashes | Is this document already indexed? |

Engineers must decide:

* Exact set, or approximate (Bloom filter)?
* Is ordering needed (insertion order, sorted)?
* Are elements small integers (a bitset)?
* Does the set need to forget old elements?

---

## 4. Internal Working

### A Set Is a Map with Only Keys

| Set operation | Underlying map operation |
| ------------- | ------------------------ |
| `add(x)` | `put(x, PRESENT)`; return whether x was new |
| `contains(x)` | `containsKey(x)` |
| `remove(x)` | `remove(x)` |
| iterate | iterate keys |

Everything from Chapter 16 applies unchanged: hashing to a bucket, collisions, load factor, resizing, and the `equals`/`hashCode` contract ([HashMap §4](../09-hashmap/README.md#4-internal-working)).

<!-- diagram: diagrams/03-backed-by-map.mmd -->
```mermaid
flowchart TB
    S["HashSet.add(x)"] --> M["map.put(x, PRESENT)"]
    M --> R["returns true if the<br/>key was new"]
    subgraph Map["Internal HashMap"]
        e1["Asha → PRESENT"] ~~~ e2["Ravi → PRESENT"]
    end
    M --> Map
```

### Why Sets Beat Lists for Membership

<!-- diagram: diagrams/02-list-vs-set.mmd -->
```mermaid
flowchart TB
    Q["Is order-1001 processed?"] --> A
    Q --> B
    subgraph A["List.contains"]
        A1["compare with every<br/>processed ID"] --> A2["O(n)"]
    end
    subgraph B["Set.contains"]
        B1["hash → bucket"] --> B2["O(1) average"]
    end
    A ~~~ B
```

Checking each of n items against a list of m items costs O(n × m). Converting the list to a set first costs O(m), after which each check is O(1): **O(n + m) total**. For 10,000 items against 10,000 others, that's roughly 100 million comparisons versus about 20,000 operations.

### Set Operations

<!-- diagram: diagrams/04-set-algebra.mmd -->
```mermaid
flowchart TB
    A["A = enrolled<br/>Asha, Ravi, Meera"] --> U
    B["B = present<br/>Ravi, Meera, Dev"] --> U
    U["A ∪ B · union<br/>Asha, Ravi, Meera, Dev"]
    A --> I["A ∩ B · intersection<br/>Ravi, Meera"]
    B --> I
    A --> D["A − B · difference<br/>Asha · absent"]
    B --> D
```

| Operation | Meaning | How | Cost |
| --------- | ------- | --- | ---: |
| Union A ∪ B | In A or B | Copy A, add each of B | O(n + m) |
| Intersection A ∩ B | In both | Iterate the **smaller**, keep those in the other | O(min(n, m)) |
| Difference A − B | In A, not B | Iterate A, keep those not in B | O(n) |
| Subset A ⊆ B | Every element of A in B | Check each of A in B | O(n) |

<!-- diagram: diagrams/06-intersect-smaller.mmd -->
```mermaid
flowchart TB
    Small["small set · 30 IDs"] --> L["for each id"]
    L --> P{"large set · 50,000<br/>contains id?"}
    P -->|"yes"| Keep["add to result"]
    P -->|"no"| Next["next"]
    Keep --> Cost["30 lookups, not 50,000"]
```

### Bitsets: When Elements Are Small Integers

If the elements are integers in a small known range — seat numbers 0–499, question numbers, feature flags — a **bitset** uses one bit per possible value. Membership is a shift and a mask, and set operations become bitwise AND, OR, and AND-NOT over 64 values at a time ([Chapter 8](../01-arrays/README.md)).

<!-- diagram: diagrams/07-bitset.mmd -->
```mermaid
flowchart TB
    U["seats 0–63 · one Long"] --> B["bits: 0 0 1 0 0 1 1 0 …"]
    B --> O1["contains 2: bit 2 = 1 ✓"]
    B --> O2["add 4: set bit 4"]
    B --> O3["intersect: bitwise AND<br/>64 values per operation"]
```

### Bloom Filters: Approximate Membership

A Bloom filter is a bit array of m bits and k hash functions. To add an element, set the k bits its hashes select. To check an element, test those k bits: if any is 0, the element is **definitely not** in the set; if all are 1, it's **probably** in the set — other elements may have set those bits. It can't list or remove its elements (standard version), but it is tiny.

<!-- diagram: diagrams/08-bloom-filter.mmd -->
```mermaid
flowchart TB
    X["add card fingerprint F"] --> H1["hash 1 → bit 3"]
    X --> H2["hash 2 → bit 11"]
    X --> H3["hash 3 → bit 27"]
    H1 --> Bits["bit array · m bits"]
    H2 --> Bits
    H3 --> Bits
    Bits --> Q["contains F?<br/>all 3 bits set → maybe<br/>any bit 0 → definitely not"]
```

<!-- diagram: diagrams/09-bloom-answers.mmd -->
```mermaid
flowchart TB
    Q["Bloom.contains(x)"] -->|"any bit 0"| No["definitely not in set<br/>allow"]
    Q -->|"all bits 1"| Maybe["maybe in set"]
    Maybe --> Check["confirm with server<br/>exact lookup"]
    Check --> Yes["true positive → block"]
    Check --> FP["false positive ≈ 1%<br/>→ allow"]
```

---

## 5. HashSet Representation

| Platform | Default set | Order | Notes |
| -------- | ----------- | ----- | ----- |
| Kotlin `setOf()` / `mutableSetOf()` | `LinkedHashSet` | Insertion | Extra links per entry |
| Kotlin `hashSetOf()` / Java `HashSet` | `HashMap`-backed | None | One `Node` per element on the JVM |
| Kotlin `sortedSetOf()` / Java `TreeSet` | Red-black tree | Sorted | O(log n) — [TreeSet](../12-treeset/README.md) |
| Dart `{}` with elements / `Set()` | `LinkedHashSet` | Insertion | `{}` alone is an empty **Map** |
| Swift `Set` | Open addressing | Unspecified | Value type, copy-on-write |
| JavaScript `Set` | Hash table | Insertion | SameValueZero equality |

> **Note:** In JavaScript, `Set` compares objects by **reference**. Two different objects with the same fields are both kept: `new Set([{id: 1}, {id: 1}]).size` is 2. Store IDs (strings or numbers) instead of objects when you mean "unique by ID".

### Memory

On the JVM, a `HashSet` element costs roughly what a `HashMap` entry costs — a node object of tens of bytes plus the element itself — so a set of a million boxed `Long`s uses tens of megabytes. A bitset over the same range of values needs one bit per possible value; a Bloom filter needs about 9.6 bits per element for a 1% false-positive rate.

---

## 6. Step-by-Step Execution

Let's deduplicate a webhook stream with a seen-set.

```kotlin
fun processOnce(eventIds: List<String>, handle: (String) -> Unit) {
    val seen = HashSet<String>()
    for (id in eventIds) {
        if (seen.add(id)) handle(id)          // add returns false if id was already present
    }
}

// processOnce(listOf("e1", "e2", "e1", "e3", "e2")) { println("processing $it") }
// processing e1, processing e2, processing e3
```

<!-- diagram: diagrams/05-dedupe-trace.mmd -->
```mermaid
flowchart TB
    S1["e1 · new → process · seen e1"] --> S2["e2 · new → process · seen e1, e2"]
    S2 --> S3["e1 · already seen → skip"]
    S3 --> S4["e3 · new → process · seen e1, e2, e3"]
    S4 --> S5["e2 · already seen → skip"]
    S5 --> R["processed 3 of 5"]
```

**Step 1:** `e1` — `seen.add("e1")` hashes the string, finds no equal element in its bucket, inserts it, and returns `true` → process e1.

**Step 2:** `e2` — new → process. `seen = {e1, e2}`.

**Step 3:** `e1` again — the hash leads to the same bucket, `equals` finds the existing `e1`, so `add` returns `false` → skip.

**Step 4:** `e3` — new → process. `seen = {e1, e2, e3}`.

**Step 5:** `e2` again → skip.

**Step 6:** Done: 3 of 5 events processed, each exactly once.

Using `seen.add(id)`'s return value combines the check and the insert into a single hash lookup, instead of calling `contains` and then `add`. Total cost: O(n) for n events.

---

## 7. Time Complexity

| Operation | HashSet (average) | HashSet (worst) | Bitset | Bloom filter |
| --------- | ----------------: | --------------: | -----: | -----------: |
| add | O(1) amortized | O(n) | O(1) | O(k) |
| contains | O(1) | O(n) | O(1) | O(k) |
| remove | O(1) | O(n) | O(1) | not supported |
| union / intersection | O(n + m) / O(min(n, m)) | — | O(range / 64) | OR of bit arrays (union only) |
| iterate | O(capacity + n) | — | O(range / 64) | not supported |

### Why Set-Based Loops Are Linear

```kotlin
// O(n × m): List.contains scans the whole list for every element
val unpaid = invoices.filter { it.id !in paidIdsList }

// O(n + m): build the set once, then each check is O(1)
val paidIds = paidIdsList.toHashSet()
val unpaidFast = invoices.filter { it.id !in paidIds }
```

The two lines look almost identical; the second is often hundreds of times faster for thousands of elements. This is one of the most common performance fixes in application code.

### Bloom Filter False-Positive Rate

With m bits, n elements, and k hash functions, the false-positive probability is approximately:

```
p ≈ (1 − e^(−k·n/m))^k
optimal k = (m / n) · ln 2
bits per element for target p:  m / n = −ln p / (ln 2)²   → about 9.6 bits for p = 1%
```

---

## 8. Space Complexity

| Representation | Memory for n elements | Exact? |
| -------------- | --------------------- | ------ |
| `HashSet` (JVM) | O(n), tens of bytes per element | Yes |
| `LinkedHashSet` | O(n), plus two links per element | Yes |
| Sorted array + binary search | O(n), one reference per element | Yes (static data) |
| Bitset over range R | R / 8 bytes, independent of n | Yes |
| Bloom filter at 1% | ~1.2 bytes per element | No — false positives |

### Bounding Sets That Grow with Time

A dedupe set that remembers every event ID forever grows without limit. Providers usually retry for a bounded period (hours or days), so keep IDs only for that window — with a TTL in a store such as Redis, or time-bucketed sets that are dropped whole when they expire.

<!-- diagram: diagrams/12-ttl-dedupe.mmd -->
```mermaid
flowchart TB
    In["event id + time"] --> C{"in seen set?"}
    C -->|"yes"| Skip["skip"]
    C -->|"no"| Add["process · add with expiry"]
    Add --> Ex["evict IDs older<br/>than 72 h"]
    Ex --> Bound["memory ∝ events<br/>in the window"]
```

---

## 9. Advantages and Risks

**Advantages:**

* O(1) average membership, insertion, and removal.
* Uniqueness is automatic.
* Turns quadratic list comparisons into linear ones.
* Bitsets and Bloom filters offer extreme memory savings for the right data.

**Risks:**

* **Broken equality** — objects without proper `equals`/`hashCode` (or JS objects compared by reference) aren't deduplicated.
* **Mutable elements** — changing an element after insertion strands it, as with map keys.
* **Order assumptions** — `HashSet` and Swift `Set` have no stable order.
* **Unbounded dedupe sets** — need expiry.
* **Bloom false positives** — must be confirmed when a wrong "yes" matters.
* **Mutating sets in UI state** — frameworks don't notice in-place changes.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
data class Student(val id: String, val name: String)

fun main() {
    val enrolled = setOf("S1", "S2", "S3", "S4")
    val present = setOf("S2", "S4", "S9")

    println(enrolled - present)            // [S1, S3]  absent
    println(present - enrolled)            // [S9]      not in this class
    println(enrolled intersect present)    // [S2, S4]
    println(enrolled union present)        // [S1, S2, S3, S4, S9]

    val roster = listOf(Student("S1", "Asha"), Student("S1", "Asha"), Student("S2", "Ravi"))
    println(roster.toSet().size)           // 2 — data class equality
    println(roster.distinctBy { it.id })   // unique by ID, first occurrence kept
}
```

What happens internally:

* `setOf` builds a `LinkedHashSet`, so results print in insertion order.
* `-`, `intersect`, and `union` build new sets in O(n + m); `intersect` keeps the receiver's order.
* `distinctBy` keeps a `HashSet` of seen keys while iterating — the dedupe pattern from Section 6.

<!-- diagram: diagrams/11-attendance.mmd -->
```mermaid
flowchart TB
    E["enrolled · 40 IDs"] --> D["enrolled − present"]
    P["scanned present · 37 IDs"] --> D
    D --> A["absent · 3 IDs"]
    P --> X["present − enrolled"]
    E --> X
    X --> V["visitors or<br/>wrong class"]
```

---

## 11. Dart Example

```dart
void main() {
  final completed = <String>{'algebra-1', 'algebra-2'};   // a Set literal
  final empty = {};                                         // careful: this is a Map!
  print(empty is Map);                                      // true

  final prerequisites = {'algebra-1', 'algebra-2'};
  print(completed.containsAll(prerequisites));             // true — prerequisites met

  final seen = <String>{};
  final ids = ['e1', 'e2', 'e1'];
  final firstTime = ids.where(seen.add).toList();          // add returns true if new
  print(firstTime);                                         // [e1, e2]
}
```

* `{}` with no elements and no type argument is an empty `Map`; write `<String>{}` for an empty set.
* Dart's default `Set` is a `LinkedHashSet`, so `where(seen.add)` keeps first occurrences in order.
* `containsAll`, `union`, `intersection`, and `difference` provide the set algebra.

---

## 12. Android Example

```kotlin
import androidx.lifecycle.ViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update

class LessonPickerViewModel : ViewModel() {
    private val _selected = MutableStateFlow<Set<String>>(emptySet())
    val selected: StateFlow<Set<String>> = _selected

    fun toggle(lessonId: String) {
        _selected.update { current ->
            if (lessonId in current) current - lessonId else current + lessonId   // new set each time
        }
    }
}
```

* `StateFlow` emits only when the new value is **not equal** to the old one. Returning a new immutable set from `update` produces a distinct value, and Compose recomposes the rows that read it.
* Mutating a shared `MutableSet` in place would leave the flow's value equal to itself — no emission, a stale UI, and a risk of concurrent modification.
* `current + lessonId` copies the set: O(n), which is fine for a selection of dozens of items.

<!-- diagram: diagrams/10-immutable-update.mmd -->
```mermaid
flowchart TB
    T["user taps item 7"] --> Bad["selected.add(7)<br/>same object"]
    Bad --> B2["no re-render"]
    T --> Good["new Set(selected).add(7)<br/>new object"]
    Good --> G2["state changes → re-render"]
```

---

## 13. Flutter Example

```dart
import 'package:flutter/material.dart';

class TopicFilter extends StatefulWidget {
  const TopicFilter({super.key, required this.topics});
  final List<String> topics;
  @override
  State<TopicFilter> createState() => _TopicFilterState();
}

class _TopicFilterState extends State<TopicFilter> {
  Set<String> _selected = {};

  @override
  Widget build(BuildContext context) => Wrap(
        spacing: 8,
        children: [
          for (final t in widget.topics)
            FilterChip(
              label: Text(t),
              selected: _selected.contains(t),                // O(1) per chip
              onSelected: (on) => setState(() {
                _selected = on ? {..._selected, t} : (_selected.toSet()..remove(t));
              }),
            ),
        ],
      );
}
```

* `contains` runs once per chip on every build, so a set keeps building O(number of chips) instead of O(chips × selected).
* Creating a new set inside `setState` keeps the update pattern safe if the set is later moved into a `ChangeNotifier` or Riverpod provider that compares values.

---

## 14. iOS Example

```swift
import SwiftUI

struct Lesson: Identifiable, Hashable {
    let id: Int
    let title: String
}

struct DownloadPicker: View {
    let lessons: [Lesson]
    @State private var selection = Set<Int>()          // selected lesson IDs

    var body: some View {
        List(lessons, selection: $selection) { lesson in
            Text(lesson.title)
        }
        .environment(\.editMode, .constant(.active))
        .toolbar { Text("\(selection.count) selected") }
    }
}

let watched: Set = [1, 2, 3]
let downloaded: Set = [2, 3, 5]
print(watched.isSubset(of: downloaded))              // false
print(watched.symmetricDifference(downloaded).sorted())  // [1, 5]
```

* SwiftUI's `List(_:selection:)` binds multi-selection to a `Set` of IDs.
* `Set` is a value type: SwiftUI sees a new value whenever it changes.
* `Set` order is unspecified, so the example sorts before printing.

---

## 15. React Native Example

```tsx
import React, { useCallback, useState } from 'react';
import { FlatList, Pressable, Text } from 'react-native';

export function PayeePicker({ payeeIds }: { payeeIds: string[] }) {
  const [selected, setSelected] = useState<ReadonlySet<string>>(() => new Set());

  const toggle = useCallback((id: string) => {
    setSelected((prev) => {
      const next = new Set(prev);                 // copy — React compares by reference
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }, []);

  return (
    <FlatList
      data={payeeIds}
      keyExtractor={(id) => id}
      extraData={selected}                        // re-render rows when the selection changes
      renderItem={({ item }) => (
        <Pressable onPress={() => toggle(item)}>
          <Text>{selected.has(item) ? '✓ ' : ''}{item}</Text>
        </Pressable>
      )}
    />
  );
}
```

* Calling `prev.add(id)` and returning `prev` would keep the same reference, so React would skip the re-render.
* `extraData` tells `FlatList` that rows depend on `selected`.
* Store IDs, not objects, in the set: `Set` compares objects by reference.

---

## 16. FinTech Example

### Webhook Deduplication

PayFlow records each processed event ID with a 72-hour expiry — longer than the provider's retry window. The check and the insert must be **atomic** (for example `SET id 1 NX EX 259200` in Redis, or a unique constraint in a database), or two servers receiving the same retry at once could both process it.

### On-Device Blocklists

A set of blocked device IDs or card fingerprints lets the app reject known-bad payments before calling the server. When the list is large, a Bloom filter shrinks it dramatically — with every "maybe" confirmed by the server ([Design Decision Lab](#21-design-decision-lab)).

---

## 17. EdTech Example

| EduVerse feature | Set operation |
| ---------------- | ------------- |
| Absent students | enrolled − present |
| Prerequisites met | required ⊆ completed |
| Common free periods for a group | intersection of free-slot sets |
| "New" badge on lessons | lesson IDs − seen IDs |
| Seat allocation for an exam | Bitset of taken seat numbers |

---

## 18. AI Example

* **Deduplicating training or retrieval data.** A set of content hashes (for example SHA-256 of normalized text) skips documents already indexed in a retrieval system.
* **Stop words and vocabularies.** Text preprocessing checks each word against a set of stop words or allowed terms — O(1) per word.
* **Seen suggestions.** An AI tutor tracks which practice questions a student has already seen, so it doesn't repeat them.
* **Large-scale filtering.** Web-scale data pipelines use Bloom filters to skip URLs already crawled without storing every URL exactly.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a browser's unsafe-site check, you would ship a compact approximate set and confirm matches with a server. |
| **Stripe** | If designing webhook consumers, you would dedupe event IDs atomically with an expiry beyond the retry window. |
| **Adyen** | If designing terminal blocklists, you would sync a compact set of blocked card fingerprints and verify hits online. |
| **PhonePe** | If designing contact sync, you would compute which contacts are new using set difference against the last sync. |
| **Nimbbl** | If designing a checkout, you would intersect the merchant's enabled methods with the methods supported on the device. |
| **Physics Wallah** | If designing practice sets, you would exclude questions already seen using a per-student set of IDs. |
| **Teachmint** | If designing attendance, you would compute absentees as enrolled minus present. |

---

## 20. Architecture Insight

A Staff Engineer picks a set representation from three facts: **how many elements, what kind of elements, and whether a wrong "yes" is acceptable**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Exactness | `HashSet` — exact, more memory | Bloom filter — tiny, false positives |
| Element type | Generic hash set | Bitset for small integer ranges |
| Order | `HashSet` — none | `LinkedHashSet` / sorted set |
| Lifetime | Keep forever | Expire with TTL or time buckets |
| UI state | Mutable set — cheap writes | Immutable set — reliable change detection |

How experienced teams apply this:

* **Replace `List.contains` in loops** with a set built once.
* **Make dedupe atomic and bounded** — check-and-insert in one operation, with expiry.
* **Use approximate sets only where a "maybe" can be confirmed.**
* **Treat UI selection sets as immutable values.**

Experienced engineers ask:

> "What does it cost us if this set says 'yes' when the answer is 'no'?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's risk team wants the app to warn before a payment to any of 2 million card fingerprints flagged as compromised. The list updates daily and must reach every device.

**Should the team:**

* **Option A** — Ship the exact set of fingerprints (32-byte hashes) to each device?
* **Option B** — Ship a Bloom filter sized for a 1% false-positive rate, and confirm every "maybe" with the server?

<!-- diagram: diagrams/13-blocklist-decision.mmd -->
```mermaid
flowchart TB
    Start["2 million blocked<br/>card fingerprints on device"] --> A
    Start --> B
    subgraph A["Option A — exact set"]
        A1["ship all hashes<br/>~64 MB"] --> A2["exact answers"]
    end
    subgraph B["Option B — Bloom filter"]
        B1["~2.4 MB at 1%<br/>false positives"] --> B2["confirm positives<br/>with server"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A gives exact answers offline, but 2 million × 32 bytes is about 64 MB to download and store — before any in-memory set overhead — and it must be refreshed daily. That's unacceptable for a payments SDK running on low-end phones and metered data.

Option B needs about 9.6 bits per fingerprint: roughly 2.4 MB for 2 million entries, with 7 hash functions. A "definitely not" answer — the case for 99% of legitimate cards — needs no network call. A "maybe" triggers a server check, which gives the exact answer; only about 1% of clean cards pay that extra round trip.

Production systems choose **Option B**, and many ship daily deltas rather than whole filters. The server stays the source of truth; the Bloom filter only decides when to ask it.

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

* A hash set stores unique elements as keys of a hash map: O(1) average add, contains, and remove.
* Build a set once to turn O(n × m) list-membership loops into O(n + m).
* Intersection iterates the smaller set; union and difference are linear.
* Bitsets store small integer sets in one bit per value; Bloom filters store huge sets approximately in about 9.6 bits per element at 1% error.
* Elements need correct equality and must not change after insertion; JS `Set` compares objects by reference.
* Dedupe sets must be atomic and expire old IDs.
* UI selection sets should be replaced, not mutated, so frameworks detect changes.

**Next chapters:** [HashMap](../09-hashmap/README.md) · [TreeMap](../11-treemap/README.md) · [TreeSet](../12-treeset/README.md)

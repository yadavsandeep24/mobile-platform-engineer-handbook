# Chapter 16 – HashMap

> **Volume 2 – Data Structures**
>
> *"Don't search for it. Compute where it is."*

---

## 1. Introduction

EduVerse's attendance screen shows 50,000 students across a school district. A teacher scans a student's ID card — `S-48213` — and the app must show that student's record instantly.

If the records sit in a list, the app compares the scanned ID with each record until it finds a match. On average that's 25,000 comparisons; in the worst case, all 50,000. The work grows with the number of students: O(n).

A **hash map** takes a different approach. It runs the key through a **hash function** that turns it into a number, and uses that number to compute **where** the record is stored. Finding a record then takes about the same time whether there are 50 students or 50 million: **O(1) on average**.

Hash maps — `HashMap` in Kotlin, `Map` in Dart, `Dictionary` in Swift, `Map` in JavaScript — are probably the most used data structure in application code. They hold caches, JSON objects, idempotency keys, view model state by ID, routing tables, and tokenizer vocabularies.

<!-- diagram: diagrams/01-scan-vs-hash.mmd -->
```mermaid
flowchart TB
    Q["Find student S-48213"] --> A
    Q --> B
    subgraph A["List scan"]
        A1["compare with each<br/>of 50,000 students"] --> A2["O(n)"]
    end
    subgraph B["HashMap"]
        B1["hash key → bucket"] --> B2["check 1–2 entries<br/>O(1) average"]
    end
    A ~~~ B
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how a hash function, a bucket array, and collision handling give O(1) average lookups.
* Compare separate chaining with open addressing.
* Explain load factor, resizing, and why insertion is O(1) amortized.
* Apply the `equals`/`hashCode` contract and avoid mutable-key bugs.
* Explain why worst-case lookups can be O(n), and how platforms defend against it.
* Use hash maps for caching, deduplication, idempotency, and LRU eviction on every mobile platform.

---

## 2. Why Was the HashMap Invented?

### The Problem: Lookup by Key Is Slow

Arrays give O(1) access — but only by a **position** ([Chapter 8](../01-arrays/README.md)). Real lookups use **keys**: student IDs, payment references, usernames, URLs. Scanning for a key is O(n); keeping keys sorted allows binary search in O(log n), but makes every insertion O(n).

### The Idea: Turn the Key into a Position

In 1953, Hans Peter Luhn at IBM proposed storing items in "buckets" chosen by computing a number from the key. If a function maps each key to an array index, a lookup is one computation plus one array access. Arnold Dumey described hashing in print in 1956, and open addressing with linear probing was analyzed in the 1950s and 1960s — Donald Knuth's analysis of linear probing in 1963 is one of the foundations of algorithm analysis.

### Why Collisions Are Inevitable

There are far more possible keys than array slots, so different keys must sometimes map to the same index — a **collision**. (With only 365 birthdays, 23 people have a better-than-even chance of sharing one: the **birthday paradox**.) Every hash map is therefore two things: a hash function that spreads keys evenly, and a strategy for handling collisions.

> **Clarification:** A hash map stores **key → value** pairs. A [hash set](../10-hashset/README.md) uses the same machinery to store keys alone.

---

## 3. Problem Statement

> **How can a program store key–value pairs so that inserting, finding, and removing by key takes constant time on average?**

### EduVerse

Look up students by ID during attendance; cache courses by ID; map lesson IDs to download states; count wrong answers per question.

### PayFlow

Store idempotency keys and their results; map merchant IDs to configuration; deduplicate webhook events by event ID; cache exchange rates by currency pair.

### Engineering Challenge

| Application     | Key → value | Size |
| --------------- | ----------- | ---- |
| Messaging App | Chat ID → unread count | Thousands |
| Video Streaming | Video ID → playback position | Hundreds |
| FinTech App | Idempotency key → payment result | Millions (server) |
| EdTech App | Student ID → attendance record | Tens of thousands |
| AI Assistant | Token string → token ID | ~100,000 vocabulary entries |

Engineers must decide:

* Is the key's `hashCode`/`equals` correct and stable?
* How many entries, and how much memory per entry is acceptable?
* Does iteration order matter?
* Does the map need a size limit (a cache) or thread safety?

---

## 4. Internal Working

### Components

| Component | Role |
| --------- | ---- |
| Hash function | Turns a key into an integer (`hashCode()`, `hashValue`) |
| Bucket array | Fixed-size array of slots, usually a power of two |
| Index computation | Reduces the hash to a slot: `hash & (capacity − 1)` |
| Collision strategy | Chaining (lists per bucket) or open addressing (probe other slots) |
| Load factor | Maximum `size / capacity` before resizing |

### From Key to Bucket

<!-- diagram: diagrams/02-hash-to-bucket.mmd -->
```mermaid
flowchart TB
    K["key<br/>#quot;S-48213#quot;"] --> H["hashCode()<br/>→ integer"]
    H --> S["spread bits<br/>h xor h >>> 16"]
    S --> I["index = h and (capacity − 1)"]
    I --> B["bucket 5"]
```

Java's `HashMap` mixes the high bits of `hashCode()` into the low bits (`h ^ (h >>> 16)`) because the index uses only the low bits. With a power-of-two capacity, `h & (capacity − 1)` equals `h mod capacity` for non-negative h, and a bitwise AND is cheaper than division.

### Collision Strategy 1: Separate Chaining

Each bucket holds a small linked list (or tree) of entries. Insert appends to the bucket's list; lookup walks only that list. Java's `HashMap` uses chaining.

<!-- diagram: diagrams/03-chaining.mmd -->
```mermaid
flowchart TB
    subgraph T["Bucket array · capacity 8"]
        direction TB
        b0["0 · empty"]
        b1["1"] --> n1["17 → Asha"] --> n2["25 → Ravi"] --> n3["33 → Meera"]
        b6["6"] --> n4["6 → Dev"] --> n5["14 → Lina"]
        b0 ~~~ b1 ~~~ b6
    end
```

### Collision Strategy 2: Open Addressing

All entries live in the array itself. If a key's slot is taken, the map **probes** other slots — with **linear probing**, the next one, then the next — until it finds the key or an empty slot. Probing scans contiguous memory, which is cache-friendly ([Chapter 2](../../01-computer-science-foundations/02-cpu-cache/README.md)). Swift's `Dictionary` and many high-performance tables use open addressing.

<!-- diagram: diagrams/04-open-addressing.mmd -->
```mermaid
flowchart TB
    subgraph T["Slots · capacity 8"]
        direction LR
        s0["0 · ·"] ~~~ s1["1 · 17"] ~~~ s2["2 · 25"] ~~~ s3["3 · 33"]
        s4["4 · ·"] ~~~ s5["5 · ·"] ~~~ s6["6 · 6"] ~~~ s7["7 · 14"]
    end
    N["25 hashes to 1: taken → try 2<br/>33 hashes to 1: try 2, 3<br/>14 hashes to 6: try 7"] --> T
```

> **Note:** Deleting from an open-addressed table can't simply empty a slot — that would break the probe chain for keys stored after it. Implementations mark the slot with a **tombstone** or shift later entries back.

### Resizing

As entries accumulate, chains and probe sequences get longer. When `size` exceeds `capacity × loadFactor` (Java's default load factor is 0.75), the map allocates a bucket array twice as large and **rehashes** every entry into it.

<!-- diagram: diagrams/06-resize.mmd -->
```mermaid
flowchart TB
    Full["capacity 8 · threshold 6<br/>7th entry added"] --> New["allocate 16 buckets"]
    New --> Re["recompute each index<br/>h and 15"]
    Re --> Ex["25: 1 → 9 · 33 stays 1<br/>14: 6 → 14 · 9: 1 → 9"]
    Ex --> Cost["O(n) once,<br/>amortized O(1) per put"]
```

<!-- diagram: diagrams/07-load-factor.mmd -->
```mermaid
flowchart TB
    L["load factor = size / capacity"] --> Lo["low · 0.5<br/>short chains, more memory"]
    L --> Mid["Java default · 0.75<br/>balanced"]
    L --> Hi["high · 1.0+<br/>less memory, longer chains"]
```

---

## 5. HashMap Representation

### The JVM

Java's `HashMap` (used by Kotlin's `HashMap` and `hashMapOf`) stores:

| Field | Meaning |
| ----- | ------- |
| `table` | Array of bucket heads (`Node[]`), capacity a power of two (default 16) |
| `size` | Number of entries |
| `threshold` | `capacity × loadFactor` — resize when exceeded |
| `Node` | `hash`, `key`, `value`, `next` — one object per entry |

Each entry is a separate `Node` object, and primitive keys and values are boxed (`Int` → `Integer`), so a small map entry can cost around 30–50 bytes on a 64-bit JVM or ART (approximate, and depends on object layout). Since Java 8, a bucket whose chain reaches 8 entries is converted into a red-black tree, as long as the table has at least 64 buckets; otherwise the table is resized instead.

<!-- diagram: diagrams/10-treeify.mmd -->
```mermaid
flowchart TB
    C["bucket chain reaches 8 entries<br/>table ≥ 64 buckets"] --> T["convert to red-black tree"]
    T --> O["lookup in that bucket<br/>O(n) → O(log n)"]
    C2["table < 64 buckets"] --> R["resize instead"]
```

### Other Runtimes

| Runtime | Default map | Notes |
| ------- | ----------- | ----- |
| Kotlin `mutableMapOf()` | `LinkedHashMap` | Preserves insertion order |
| Kotlin `hashMapOf()` | `HashMap` | No order guarantee |
| Dart `{}` / `Map()` | `LinkedHashMap` | Preserves insertion order |
| Swift `Dictionary` | Open addressing | Value type, copy-on-write; per-process random hash seed |
| JavaScript `Map` | Hash table | Preserves insertion order; any value as key |
| JavaScript object | Hidden classes / dictionary mode | Keys are strings or symbols |

> **Note:** Swift seeds its hasher randomly each time a process starts, so `Dictionary` iteration order can differ between runs. Never rely on it.

---

## 6. Step-by-Step Execution

Let's insert student IDs into a chained map with capacity 8 and, for readability, `index = id % 8`.

<!-- diagram: diagrams/05-insert-trace.mmd -->
```mermaid
flowchart TB
    S1["put 17 → 17 % 8 = 1"] --> S2["put 25 → 1 · collision, chain"]
    S2 --> S3["put 6 → 6"]
    S3 --> S4["put 33 → 1 · chain length 3"]
    S4 --> S5["put 14 → 6 · chain"]
    S5 --> S6["get 33 → bucket 1<br/>compare 17, 25, 33 ✓"]
```

**Step 1:** `put(17, "Asha")`. 17 % 8 = 1. Bucket 1 is empty → store the entry there.

**Step 2:** `put(25, "Ravi")`. 25 % 8 = 1 — a **collision**. Walk bucket 1: no entry has key 25, so append it. Bucket 1: 17 → 25.

**Step 3:** `put(6, "Dev")`. 6 % 8 = 6 → bucket 6.

**Step 4:** `put(33, "Meera")`. 33 % 8 = 1 → bucket 1 grows to 17 → 25 → 33.

**Step 5:** `put(14, "Lina")`. 14 % 8 = 6 → bucket 6: 6 → 14. Size is 5; the threshold is 8 × 0.75 = 6, so no resize yet.

**Step 6:** `get(33)`. Compute bucket 1, then compare keys: 17 (no), 25 (no), 33 (yes) → "Meera". Only bucket 1 was examined — the other four entries were never touched.

**Step 7:** `put(3, …)` → bucket 3, size 6. `put(9, …)` → bucket 1, size 7 > 6 → **resize** to 16 buckets and rehash with `id % 16`: 17 → 1, 33 → 1, 25 → 9, 9 → 9, 6 → 6, 14 → 14, 3 → 3. The longest chain shrinks from four entries to two.

**Step 8:** `put(25, "Ravi K")` on the resized map. Bucket 9 already contains key 25, so its value is **replaced** — a map holds at most one entry per key.

---

## 7. Time Complexity

| Operation | Average | Worst (all keys collide) | Worst with treeified buckets (Java 8+) |
| --------- | ------: | -----------------------: | -------------------------------------: |
| put | O(1) amortized | O(n) | O(log n) |
| get | O(1) | O(n) | O(log n) |
| remove | O(1) | O(n) | O(log n) |
| containsKey | O(1) | O(n) | O(log n) |
| containsValue | O(n) | O(n) | O(n) |
| iterate | O(capacity + n) | O(capacity + n) | O(capacity + n) |

### Why the Average Is O(1)

A good hash function spreads n keys roughly evenly over m buckets, so the expected chain length is the load factor n / m. Resizing keeps n / m below a constant (0.75), so the expected work per lookup is a constant: compute the hash, index the array, and compare against about one entry.

### Why Resizing Is Amortized O(1)

A resize rehashes all n entries — O(n) — but doubling means it happens only after n more insertions. Spread over those insertions, each pays O(1) extra, the same argument as dynamic arrays ([Chapter 9](../02-dynamic-arrays/README.md#7-time-complexity)).

### Why the Worst Case Is O(n)

If every key hashes to the same bucket — through a terrible `hashCode()` (e.g., returning a constant) or keys crafted by an attacker — the map degenerates into a linked list. Attackers have exploited this to slow down web servers (**hash flooding**). Defenses include randomized hash seeds (Swift, Python, Rust) and Java's treeified buckets, which cap a bucket's lookup at O(log n).

### Hashing Isn't Free

Computing the hash of a long string is O(length), and equality checks compare whole keys. Java's `String` caches its hash code after the first computation, so repeated lookups with the same string object are cheap.

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| n entries | O(n) |
| Bucket array | capacity ≥ n / loadFactor, so at least ~1.33n slots at 0.75 |
| Java/Kotlin `HashMap` entry | A `Node` object plus boxed key and value — tens of bytes each |
| Open addressing | No per-entry node; slots stored inline |

### Smaller Maps on Android

For small maps, Android provides memory-lean alternatives:

| Class | Structure | Use when |
| ----- | --------- | -------- |
| `SparseArray<E>` | Two sorted arrays (`int[]` keys, `Object[]` values) | Int keys, up to hundreds of entries |
| `ArrayMap<K, V>` | Sorted hash array + interleaved key/value array | Small maps (hundreds of entries) |
| `HashMap` | Bucket array + nodes | Large maps, frequent writes |

They avoid boxing and per-entry nodes but use binary search (O(log n)) and shift arrays on insertion (O(n)). They save memory at small sizes and lose speed at large ones.

---

## 9. Advantages and Risks

**Advantages:**

* O(1) average insert, lookup, and delete by key.
* Keys can be any type with a proper hash and equality.
* The basis of caches, sets, indexes, deduplication, and counting.

**Risks:**

* **Broken `equals`/`hashCode`** — equal keys in different buckets; lookups fail.
* **Mutable keys** — changing a key after insertion strands the entry.
* **Worst-case O(n)** — poor hash functions or hash flooding.
* **Memory overhead** — nodes and boxing on the JVM.
* **No order** — unless you use a linked or sorted map.
* **Unbounded caches** — a map used as a cache without eviction is a memory leak.
* **Not thread-safe** — concurrent writes to `HashMap` can corrupt it.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** A payment reference used as a map key: a data class gives correct equals/hashCode. */
data class PaymentKey(val merchantId: String, val reference: String)

class PaymentResults {
    private val results = HashMap<PaymentKey, String>()

    /** Returns the stored result for a retried payment, or runs [charge] exactly once. */
    fun getOrCharge(key: PaymentKey, charge: () -> String): String =
        results.getOrPut(key) { charge() }
}

fun main() {
    val store = PaymentResults()
    var charges = 0
    val key = PaymentKey("m-42", "order-1001")
    repeat(3) { store.getOrCharge(key) { charges++; "charged ₹300" } }
    println(charges)                 // 1 — retries reuse the first result

    val wordCounts = "to be or not to be".split(" ").groupingBy { it }.eachCount()
    println(wordCounts)              // {to=2, be=2, or=1, not=1}
}
```

What happens internally:

* A `data class` generates `equals` and `hashCode` from its constructor properties, so two `PaymentKey` objects with the same fields find the same entry.
* `getOrPut` computes the bucket once and calls `charge` only when the key is absent.
* `groupingBy { }.eachCount()` builds a `LinkedHashMap`, so the counts appear in first-seen order.

<!-- diagram: diagrams/08-equals-hashcode.mmd -->
```mermaid
flowchart TB
    G["get(key)"] --> H["hashCode picks bucket"]
    H --> E["equals compares entries<br/>in that bucket"]
    E --> R1["equal objects, equal hashes<br/>→ found"]
    E --> R2["equal objects, different hashes<br/>→ wrong bucket, null"]
```

---

## 11. Dart Example

```dart
class StudentId {
  const StudentId(this.school, this.number);
  final String school;
  final int number;

  @override
  bool operator ==(Object other) =>
      other is StudentId && other.school == school && other.number == number;

  @override
  int get hashCode => Object.hash(school, number);   // combine fields consistently with ==
}

void main() {
  final attendance = <StudentId, bool>{};
  attendance[const StudentId('DPS', 48213)] = true;
  print(attendance[StudentId('DPS', 48213)]);         // true — a different but equal object

  final counts = <String, int>{};
  for (final q in ['q1', 'q3', 'q1']) {
    counts.update(q, (c) => c + 1, ifAbsent: () => 1);
  }
  print(counts);                                      // {q1: 2, q3: 1}
}
```

* Dart's default `Map` is a `LinkedHashMap`: iteration follows insertion order.
* Overriding `==` without `hashCode` would compile, but lookups with equal objects would usually miss. `Object.hash` combines fields correctly.
* `update(..., ifAbsent:)` performs the lookup and the write in one call.

---

## 12. Android Example

```kotlin
import android.graphics.Bitmap
import android.util.LruCache
import android.util.SparseArray

/** Memory-bounded thumbnail cache: evicts the least recently used bitmaps. */
class ThumbnailCache(maxBytes: Int) : LruCache<String, Bitmap>(maxBytes) {
    override fun sizeOf(key: String, value: Bitmap): Int = value.byteCount
}

val cache = ThumbnailCache(maxBytes = (Runtime.getRuntime().maxMemory() / 8).toInt())

// Int keys without boxing: question number → selected option.
val answers = SparseArray<String>().apply {
    put(1, "B")
    put(7, "D")
}
```

* `LruCache` wraps a `LinkedHashMap` in access order: each `get` moves the entry to the most-recent end, and inserts beyond `maxSize` evict from the least-recent end.
* `sizeOf` makes the limit a byte budget rather than an entry count — essential for bitmaps.
* `SparseArray` stores sorted `int` keys and values in two arrays: no boxing, no node objects, and O(log n) lookups.

<!-- diagram: diagrams/11-lru.mmd -->
```mermaid
flowchart TB
    subgraph Map["HashMap · key → node"]
        k1["thumb:42"] ~~~ k2["thumb:7"] ~~~ k3["thumb:19"]
    end
    subgraph List["Recency list"]
        direction LR
        MRU["most recent"] --> n1["42"] --> n2["7"] --> n3["19"] --> LRU["evict next"]
    end
    Map --> List
```

---

## 13. Flutter Example

```dart
class CourseRepository {
  CourseRepository(this._fetch);
  final Future<String> Function(int id) _fetch;

  final _cache = <int, String>{};
  final _inFlight = <int, Future<String>>{};

  /// Many widgets can ask for the same course; only one network call is made.
  Future<String> course(int id) async {
    final cached = _cache[id];
    if (cached != null) return cached;
    return _inFlight.putIfAbsent(id, () async {
      try {
        final value = await _fetch(id);
        _cache[id] = value;
        return value;
      } finally {
        _inFlight.remove(id);
      }
    });
  }
}
```

* Two maps: completed results, and futures for requests still in progress. A second caller during the fetch receives the **same** future instead of starting a new request.
* `finally` removes the in-flight entry even if the fetch fails, so a later call can retry.
* Flutter's own `ImageCache` keeps decoded images in maps keyed by image provider, with size limits.

<!-- diagram: diagrams/13-inflight-dedupe.mmd -->
```mermaid
flowchart TB
    W1["widget A asks course 12"] --> M{"inFlight has 12?"}
    W2["widget B asks course 12"] --> M
    M -->|"no"| F["start fetch<br/>store future"]
    M -->|"yes"| S["return the same future"]
    F --> D["one network call<br/>remove key when done"]
```

---

## 14. iOS Example

```swift
struct LessonKey: Hashable {          // Hashable synthesized from stored properties
    let courseId: Int
    let lessonId: Int
}

var progress: [LessonKey: Double] = [:]
progress[LessonKey(courseId: 3, lessonId: 12)] = 0.4
progress[LessonKey(courseId: 3, lessonId: 12), default: 0] += 0.2
print(progress[LessonKey(courseId: 3, lessonId: 12)]!)   // 0.6000000000000001 (floating point)

let byCourse = Dictionary(grouping: [3, 3, 5], by: { $0 })
print(byCourse.mapValues(\.count).sorted { $0.key < $1.key })   // [(key: 3, value: 2), (key: 5, value: 1)]
```

* Swift synthesizes `Hashable` (both `==` and `hash(into:)`) for structs whose properties are all `Hashable`.
* `Dictionary` is a value type with copy-on-write: assigning it is cheap until one copy is mutated.
* The `default:` subscript reads, modifies, and writes in place. Iteration order isn't stable across runs, so the example sorts before printing.
* `NSCache` is a thread-safe cache that evicts automatically under memory pressure.

---

## 15. React Native Example

```ts
import { useEffect, useState } from 'react';

const priceCache = new Map<string, number>();   // module-level: shared by all components

export function usePrice(pair: string, fetchPrice: (p: string) => Promise<number>) {
  const [price, setPrice] = useState<number | undefined>(priceCache.get(pair));

  useEffect(() => {
    let cancelled = false;
    if (!priceCache.has(pair)) {
      fetchPrice(pair).then((p) => {
        priceCache.set(pair, p);
        if (!cancelled) setPrice(p);
      });
    }
    return () => { cancelled = true; };          // don't update state after unmount
  }, [pair, fetchPrice]);

  return price;
}
```

* `Map` accepts any key type, preserves insertion order, and has an O(1) `size`. Plain objects convert keys to strings and inherit prototype properties — prefer `Map` for dynamic keys.
* The cache lives in the JS heap; a large cache increases Hermes garbage-collection work. Cap it or evict old entries.
* `WeakMap` holds object keys weakly, so entries disappear when the key object is collected.

---

## 16. FinTech Example

### Idempotency Keys

PayFlow's API stores a map from **idempotency key** to the result of the first request. When a network timeout makes the app retry, the server finds the key and returns the stored result instead of charging again. Entries expire after a retention period (for example 24 hours) to bound storage.

<!-- diagram: diagrams/12-idempotency.mmd -->
```mermaid
sequenceDiagram
    participant App as PayFlow app
    participant API as Payment API
    participant Store as Key store
    App->>API: pay ₹300, key K1
    API->>Store: get K1
    Store-->>API: none
    API->>Store: put K1 → charged
    API--xApp: response lost
    App->>API: retry, key K1
    API->>Store: get K1
    Store-->>API: charged
    API-->>App: same result, no new charge
```

### Deduplicating Webhooks

Payment providers deliver webhooks at least once, so the same event can arrive twice. Keeping processed event IDs in a map (or set) with expiry makes processing idempotent.

### Mutable Keys Are a Payments Bug

Using a mutable cart object as a key, then adding an item, changes its hash — the entry is stranded in its old bucket. Use immutable keys: IDs, or data classes with `val` properties.

<!-- diagram: diagrams/09-mutable-key.mmd -->
```mermaid
flowchart TB
    P["put(cart, total)<br/>hash → bucket 3"] --> M["cart.items.add(x)<br/>hash now → bucket 7"]
    M --> G["get(cart) searches bucket 7"]
    G --> L["returns null<br/>entry stranded in bucket 3"]
```

---

## 17. EdTech Example

| EduVerse feature | Key → value |
| ---------------- | ----------- |
| Attendance by ID card scan | Student ID → record |
| Offline course cache | Course ID → course (LRU-bounded) |
| Quiz analytics | Question ID → wrong-answer count |
| Download manager | Lesson ID → download state |
| Localization | String key → translated text |

---

## 18. AI Example

* **Tokenizer vocabularies** map token strings to integer IDs (and back) — maps with on the order of 100,000 entries, consulted for every piece of text sent to a model.
* **Embedding and response caches** key results by a hash of the input (for example SHA-256 of the normalized text), so repeated questions skip an expensive model call.
* **KV-cache and session lookup** on servers map conversation IDs to cached state.
* **Feature stores** for fraud models map user or device IDs to recent features in O(1).

> **Clarification:** A **cryptographic** hash such as SHA-256 is designed to make collisions practically impossible to find, and is slow by hash-table standards. A hash map's `hashCode` is fast and collisions are expected. Use a cryptographic hash to create a cache **key** from content; the map then hashes that key normally.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing an image-heavy feed, you would bound the thumbnail cache by bytes with LRU eviction. |
| **Stripe** | If designing a payments API, you would store idempotency keys with their first response and an expiry. |
| **Razorpay** | If designing webhook consumers, you would deduplicate events by ID before applying side effects. |
| **Juspay** | If designing payment-method routing, you would map method and bank to a gateway config fetched remotely. |
| **Cashfree** | If designing payout status lookups, you would key in-flight requests so duplicate polls share one call. |
| **Physics Wallah** | If designing an AI doubt-solver, you would cache answers keyed by a hash of the normalized question. |
| **Teachmint** | If designing attendance, you would index students by ID in a map for instant card-scan lookup. |

---

## 20. Architecture Insight

A Staff Engineer sees a hash map as three decisions: **what the key is, how big the map may grow, and who may touch it concurrently**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Order | `HashMap` — no order, slightly lighter | `LinkedHashMap` — insertion or access order |
| Memory | `HashMap` — fast at any size | `ArrayMap` / `SparseArray` — lean when small |
| Bounds | Unbounded — simple | LRU / TTL — predictable memory |
| Concurrency | Confined to one thread — fast | `ConcurrentHashMap` / actor — shared |
| Collision defense | Fast fixed hash | Randomized seed — resists flooding |

How experienced teams apply this:

* **Use immutable, value-based keys** (IDs, data classes, `Hashable` structs).
* **Never let a cache grow unbounded** — size it by bytes or entries, and expire by time when data goes stale.
* **Confine maps to one thread or actor**, or use concurrent maps.
* **Don't depend on iteration order** unless the type guarantees it.

Experienced engineers ask:

> "What's the key, what's the bound, and who else writes to this map?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's course catalog shows thousands of thumbnails as students scroll. Decoded thumbnails are cached in memory with a budget of 32 MB.

**Should the team:**

* **Option A** — Use a plain `HashMap<String, Bitmap>` and clear it entirely whenever it exceeds 32 MB?
* **Option B** — Use an LRU cache (hash map + recency-ordered list, e.g. `LruCache`) that evicts only the least recently used thumbnails?

<!-- diagram: diagrams/14-cache-decision.mmd -->
```mermaid
flowchart TB
    Start["Thumbnail cache<br/>limited memory"] --> A
    Start --> B
    subgraph A["Option A — HashMap, clear when full"]
        A1["simple"] --> A2["periodic miss storms"]
    end
    subgraph B["Option B — LRU cache"]
        B1["map + recency list"] --> B2["evicts only<br/>the coldest entry"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is simple, but each clear throws away the thumbnails on screen right now. The next frames trigger a burst of decodes — a "miss storm" — causing visible flicker and jank, and it repeats every time the budget fills.

Option B keeps the working set — what the student is looking at and just scrolled past — and evicts only the coldest entry when space is needed. The hash map gives O(1) lookup; the linked list gives O(1) "move to most recent" and "evict least recent". Measuring entries by `byteCount` keeps the memory budget accurate.

Production apps choose **Option B**. Image libraries such as Coil, Glide, and Kingfisher are built around LRU memory caches for this reason.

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

* A hash map computes a key's position: hash → bucket index → compare a few entries.
* Collisions are handled by chaining (lists per bucket) or open addressing (probing).
* Resizing at a load factor (0.75 in Java) keeps chains short; puts are O(1) amortized.
* Operations are O(1) on average and O(n) in the worst case (O(log n) with Java's treeified buckets).
* Equal keys must have equal hash codes, and keys must not change after insertion.
* Android's `SparseArray` and `ArrayMap` save memory for small maps; `LruCache` bounds caches.
* Idempotency keys, deduplication, caches, and tokenizers are all hash maps.

**Next chapters:** [Deque](../08-deque/README.md) · [HashSet](../10-hashset/README.md) · [TreeMap](../11-treemap/README.md)

# HashSet — Interview Questions

## Beginner

1. What is a set, and how is it different from a list?
2. How does a hash set check membership in O(1) on average?
3. How is a hash set related to a hash map?
4. What happens when you add an element that's already in a set?
5. Name three uses of sets in a mobile app.

## Intermediate

1. Why is `list.filter { it in otherList }` slow, and how do you fix it?
2. How do you compute union, intersection, and difference, and what do they cost?
3. What's the difference between `HashSet`, `LinkedHashSet`, and `TreeSet`?
4. Why does `new Set([{id: 1}, {id: 1}])` in JavaScript have size 2?
5. What is a bitset, and when would you use one?

## Senior

1. How does a Bloom filter work, and what are its guarantees?
2. How do you size a Bloom filter for a target false-positive rate?
3. How do you deduplicate webhook events safely across multiple servers?
4. Why should UI selection state use immutable sets?
5. What happens if you mutate an element after adding it to a hash set?

## Staff Engineer

1. Design an on-device blocklist of millions of compromised identifiers for a payments SDK.
2. Design "don't show the same recommendation twice" for an AI tutor used across devices.
3. How would you dedupe analytics events end to end, from the mobile client to the data warehouse?

---

# Model Interview Answers

## Beginner

### Q1. What is a set, and how is it different from a list?

**Answer**

A set is a collection of unique elements: adding something already present has no effect. A list keeps every element, including duplicates, in a specific order with index access. Sets are built for one question — "is x in here?" — which a hash set answers in O(1) on average, while a list must scan in O(n).

---

### Q2. How does a hash set check membership in O(1) on average?

**Answer**

It computes the element's hash code, uses it to pick a bucket in an internal array, and compares the element only with the few entries in that bucket. Because the set resizes to keep the number of entries per bucket small, the work doesn't grow with the size of the set. In the worst case, if many elements collide, it degrades to O(n).

---

### Q3. How is a hash set related to a hash map?

**Answer**

A hash set is a hash map that stores only keys. Java's `HashSet` is implemented on top of a `HashMap`: each element is a key, and all keys share one placeholder value. So everything about hash maps — hash codes, buckets, load factor, resizing, and the `equals`/`hashCode` contract — applies to sets too.

---

### Q4. What happens when you add an element that's already in a set?

**Answer**

Nothing changes: the set keeps one copy. Most APIs report whether the element was new — Kotlin and Java's `add` returns `false`, Dart's `add` returns `false`, and Swift's `insert` returns `(inserted: false, memberAfterInsert:)`. Using that return value lets you check and insert in one lookup, which is the core of deduplication.

---

### Q5. Name three uses of sets in a mobile app.

**Answer**

Tracking selected items in a multi-select list; deduplicating events, messages, or search results by ID; and recording which items a user has seen, read, or completed (for "new" badges and progress). Others include permission or feature-flag sets, blocklists, and computing differences between two syncs.

---

## Intermediate

### Q1. Why is `list.filter { it in otherList }` slow, and how do you fix it?

**Answer**

`it in otherList` calls `List.contains`, which scans the list — O(m) per check — so the whole filter is O(n × m). For 10,000 elements each, that's about 100 million comparisons. Convert `otherList` to a set once (`toHashSet()`, O(m)); each check is then O(1) on average, and the filter is O(n + m). The code barely changes, but it can be orders of magnitude faster.

---

### Q2. How do you compute union, intersection, and difference, and what do they cost?

**Answer**

Union: copy one set and add every element of the other — O(n + m). Intersection: iterate the smaller set and keep elements the larger one contains — O(min(n, m)) lookups. Difference A − B: iterate A and keep elements not in B — O(n). Subset A ⊆ B: check every element of A in B — O(n). All rely on O(1) average membership checks.

---

### Q3. What's the difference between `HashSet`, `LinkedHashSet`, and `TreeSet`?

**Answer**

`HashSet` has O(1) average operations and no ordering guarantee. `LinkedHashSet` adds a doubly linked list through the entries, keeping insertion order at the cost of extra memory — it's what Kotlin's `setOf` and `mutableSetOf` return. `TreeSet` keeps elements sorted in a red-black tree with O(log n) operations, and supports range queries such as "first element greater than x". Choose by whether you need order and which kind.

---

### Q4. Why does `new Set([{id: 1}, {id: 1}])` in JavaScript have size 2?

**Answer**

JavaScript's `Set` uses SameValueZero equality, which compares objects by reference, not by contents. The two object literals are different objects, so both are kept. JavaScript has no way to override equality or hashing for objects. To dedupe by content, store a primitive key — the ID string or number — or use a `Map` from ID to object.

---

### Q5. What is a bitset, and when would you use one?

**Answer**

A bitset represents a set of small non-negative integers with one bit per possible value: bit i is 1 if i is in the set. Membership and insertion are a shift and a mask, and union, intersection, and difference are bitwise OR, AND, and AND-NOT over 64 values per machine word. Use it when values fall in a known, dense range — seat numbers, question indexes, feature flags, days of the year. For sparse values over a huge range, a hash set uses less memory.

---

## Senior

### Q1. How does a Bloom filter work, and what are its guarantees?

**Answer**

A Bloom filter is an array of m bits with k independent hash functions. Adding an element sets the k bits its hashes select. Checking an element tests those k bits: if any is 0, the element was never added; if all are 1, it was probably added — other elements may have set those bits. So it has **no false negatives** but some **false positives**, and the standard version can't delete elements or list them. Its value is memory: about 1.2 bytes per element for a 1% false-positive rate, regardless of element size.

---

### Q2. How do you size a Bloom filter for a target false-positive rate?

**Answer**

For n elements and target rate p, the bit count is m = −n · ln p / (ln 2)², and the optimal number of hash functions is k = (m / n) · ln 2. For p = 1%, that's about 9.6 bits per element and k ≈ 7; for 0.1%, about 14.4 bits per element and k ≈ 10. Size for the maximum expected n, because the false-positive rate climbs quickly once the filter holds more elements than it was designed for. Implementations often derive the k hashes from two base hashes (double hashing).

---

### Q3. How do you deduplicate webhook events safely across multiple servers?

**Answer**

A per-server in-memory set doesn't work: retries can land on different servers, and restarts lose state. Use a shared store and make check-and-insert a single atomic operation — Redis `SET key value NX EX ttl`, or a database insert into a table with a unique constraint on the event ID. Only the caller that succeeded processes the event. Set the expiry beyond the provider's retry window. Ideally make the side effect itself idempotent too (for example, crediting with a unique constraint on the payment ID), so a crash between processing and recording can't double-apply.

---

### Q4. Why should UI selection state use immutable sets?

**Answer**

UI frameworks decide what to re-render by comparing state: React compares references, `StateFlow` compares with `equals`, and Flutter providers often compare values. Mutating a set in place keeps the same reference — and, for `StateFlow`, the old and new values are the same object and therefore equal — so the UI doesn't update. Creating a new set on each change produces a new value the framework can detect. Immutable state is also safe to read from other threads. Copying is O(n), which is negligible for selection-sized sets.

---

### Q5. What happens if you mutate an element after adding it to a hash set?

**Answer**

The set placed the element in a bucket based on its hash at insertion time. If a field used in `hashCode` changes, `contains` with the same object hashes to a different bucket and returns false, while the element sits stranded in its old bucket. The set may also allow a duplicate to be added, and `remove` fails. Use immutable elements — IDs, strings, data classes with `val` properties, Swift structs — or remove the element before changing it and re-add it afterwards.

---

## Staff Engineer

### Q1. Design an on-device blocklist of millions of compromised identifiers for a payments SDK.

**Answer**

Store identifiers as salted or keyed hashes so the list doesn't expose raw card data. Ship a Bloom filter sized for the expected maximum count at about 1% false positives (~1.2 bytes per entry), signed by the server so it can't be tampered with, and versioned. Devices download small daily deltas — or a fresh filter when deltas get large — over a CDN with integrity checks. On a "maybe", the SDK asks the server, which gives the exact answer; on "definitely not", it proceeds without a network call. The server remains authoritative and re-checks every payment anyway. Monitor filter age per device, false-positive rate (server confirmations that returned "not blocked"), download size, and latency added to checkout. Roll out new filter formats behind a version field so old SDKs keep working.

---

### Q2. Design "don't show the same recommendation twice" for an AI tutor used across devices.

**Answer**

Keep the authoritative seen-set on the server per student, keyed by question or recommendation ID, with time-bucketed expiry if repeats are allowed after a period (spaced repetition may want them). The recommender filters candidates against it — a set difference — before ranking. On the device, keep a local set of IDs shown since the last sync, so an offline session doesn't repeat items, and merge sets on sync (union is conflict-free, which makes it easy to replicate). For very large histories, the server can use a per-student Bloom filter for fast pre-filtering and an exact store for confirmation. Track repeat rate, recommendation coverage, and sync lag as metrics.

---

### Q3. How would you dedupe analytics events end to end, from the mobile client to the data warehouse?

**Answer**

Assign each event a UUID on the device when it's created, and persist events in a local queue so retries resend the same IDs. The client may still send duplicates after timeouts, so the ingestion service dedupes by event ID within a window — an expiring set in Redis, or a Bloom filter with exact confirmation at high volume — and the warehouse load uses `MERGE` or a unique key so late duplicates are dropped. Duplicates outside the dedupe window are tolerated and removed in batch jobs that group by event ID. Monitor duplicate rates per app version and platform: a spike usually means a client retry bug. Document the guarantee as at-least-once delivery with effectively-once counting.

# HashMap — Interview Questions

## Beginner

1. What is a hash map?
2. What is a hash function?
3. What is a collision, and why can't it be avoided?
4. What are the average time complexities of `put`, `get`, and `remove`?
5. Name three uses of hash maps in a mobile app.

## Intermediate

1. Explain separate chaining and open addressing.
2. What is the load factor, and what happens when it's exceeded?
3. What is the `equals`/`hashCode` contract, and what breaks if you violate it?
4. Why is `put` O(1) amortized rather than O(1)?
5. How do `HashMap`, `LinkedHashMap`, and Dart's and JavaScript's default maps differ in iteration order?

## Senior

1. When is a hash map lookup O(n), and how do platforms defend against it?
2. Why are mutable keys dangerous?
3. When would you use `SparseArray` or `ArrayMap` instead of `HashMap` on Android?
4. How do you implement an LRU cache with O(1) operations?
5. How do you make a hash map safe to use from multiple threads?

## Staff Engineer

1. Design idempotency handling for a payments API and its mobile SDK.
2. Design a memory and disk cache layer for an image-heavy app.
3. A production crash dashboard shows `OutOfMemoryError` traced to a map. How do you investigate and prevent it?

---

# Model Interview Answers

## Beginner

### Q1. What is a hash map?

**Answer**

A hash map stores key–value pairs and finds a value by its key in constant time on average. It computes a number from the key with a hash function and uses it to pick a slot in an internal array, so it doesn't search through every entry. Examples are Kotlin's `HashMap`, Dart's `Map`, Swift's `Dictionary`, and JavaScript's `Map`.

---

### Q2. What is a hash function?

**Answer**

A hash function turns a key into an integer called its hash code. It must be deterministic — the same key always gives the same hash during a run — and it should spread different keys evenly across the possible values. The map reduces the hash to a bucket index, for example with `hash & (capacity − 1)`. In Kotlin and Java it's `hashCode()`, in Dart `hashCode`, and in Swift `hash(into:)`.

---

### Q3. What is a collision, and why can't it be avoided?

**Answer**

A collision happens when two different keys map to the same bucket. It can't be avoided because there are vastly more possible keys than buckets — by the pigeonhole principle, some keys must share. Even with few keys, collisions come sooner than intuition suggests (the birthday paradox). Hash maps therefore always include a collision strategy, such as a list per bucket or probing for another slot.

---

### Q4. What are the average time complexities of `put`, `get`, and `remove`?

**Answer**

All three are O(1) on average: compute the hash, index the bucket array, and compare against a small, roughly constant number of entries. `put` is O(1) amortized, because occasionally the table resizes and rehashes all entries. In the worst case, when many keys collide, operations can degrade to O(n), or O(log n) in Java 8+ buckets that have been converted to trees.

---

### Q5. Name three uses of hash maps in a mobile app.

**Answer**

In-memory caches (images by URL, courses by ID); JSON objects decoded into maps; and lookup tables such as unread counts by chat ID or download states by lesson ID. Others include deduplicating events by ID, counting occurrences, localization tables, and request deduplication maps of in-flight calls.

---

## Intermediate

### Q1. Explain separate chaining and open addressing.

**Answer**

With separate chaining, each bucket holds a list (or tree) of all entries that hashed there; lookup walks that one list. It handles high load gracefully but allocates a node per entry — Java's `HashMap` works this way. With open addressing, entries live directly in the array; on a collision, the map probes other slots (linear probing tries the next slot) until it finds the key or an empty slot. It avoids nodes and is cache-friendly, but performance drops sharply as the table fills, and deletion needs tombstones. Swift's `Dictionary` uses open addressing.

---

### Q2. What is the load factor, and what happens when it's exceeded?

**Answer**

The load factor is the number of entries divided by the number of buckets. It equals the expected chain length, so it controls lookup speed. When size exceeds `capacity × maxLoadFactor` (0.75 by default in Java), the map allocates a bucket array twice as large and rehashes every entry into it. A lower maximum gives faster lookups at the cost of memory; if you know the final size, presize the map to avoid repeated resizes.

---

### Q3. What is the `equals`/`hashCode` contract, and what breaks if you violate it?

**Answer**

If two objects are equal according to `equals`, they must return the same `hashCode`. (Unequal objects may share a hash code; that's just a collision.) If you override `equals` but not `hashCode`, two equal keys usually land in different buckets, so `get` with an equal key returns null and `put` creates duplicates. Kotlin data classes, Swift's synthesized `Hashable`, and Dart's `Object.hash` help you keep the two consistent.

---

### Q4. Why is `put` O(1) amortized rather than O(1)?

**Answer**

Most `put` calls do constant work, but when the load factor is exceeded, one `put` triggers a resize that rehashes all n entries — O(n). Because the capacity doubles, the next resize happens only after about n more insertions, so the total resize cost over n insertions is O(n), or O(1) per insertion on average. That's amortized O(1), the same argument as for a dynamic array.

---

### Q5. How do `HashMap`, `LinkedHashMap`, and Dart's and JavaScript's default maps differ in iteration order?

**Answer**

Java and Kotlin's `HashMap` makes no ordering guarantee — order depends on hashes and capacity and can change after a resize. `LinkedHashMap` threads a doubly linked list through the entries, giving insertion order (or access order, for LRU caches). Kotlin's `mutableMapOf()` returns a `LinkedHashMap`. Dart's default `Map` is a `LinkedHashMap`, and JavaScript's `Map` also iterates in insertion order. Swift's `Dictionary` order is unspecified and changes between runs because of per-process hash seeding.

---

## Senior

### Q1. When is a hash map lookup O(n), and how do platforms defend against it?

**Answer**

When many keys land in the same bucket — because of a weak `hashCode` (a constant, or one that ignores most fields) or keys crafted by an attacker who knows the hash function (hash flooding) — the bucket becomes a long list and lookups are O(n). Defenses include randomized per-process hash seeds (Swift, Python, Rust), so attackers can't predict collisions; Java 8+'s conversion of long chains (8+ entries, with a table of 64+ buckets) into red-black trees, capping lookups at O(log n); and limits on request sizes for untrusted input. For your own types, use well-mixed hash combiners such as `Objects.hash`, `Object.hash`, or synthesized `Hashable`.

---

### Q2. Why are mutable keys dangerous?

**Answer**

The map places an entry in the bucket for the key's hash at insertion time. If a field used in `hashCode` changes later, the key now hashes to a different bucket; `get` looks there and finds nothing, while the entry sits stranded in its old bucket. The map then reports the key missing and may let you insert a duplicate. Use immutable keys — IDs, strings, data classes with `val` properties, Swift structs with `let` — and never mutate an object while it's a key.

---

### Q3. When would you use `SparseArray` or `ArrayMap` instead of `HashMap` on Android?

**Answer**

For small maps — up to roughly hundreds of entries — where memory matters, such as per-view or per-item state. `SparseArray` maps `int` keys to objects in two sorted arrays, avoiding boxing and node objects; `ArrayMap` stores hashes in a sorted array and keys and values interleaved in another. Both use binary search (O(log n)) and shift arrays on insertion and deletion (O(n)), so they're slower for large or write-heavy maps. Verify the trade-off with Android Studio's Memory Profiler rather than assuming.

---

### Q4. How do you implement an LRU cache with O(1) operations?

**Answer**

Combine a hash map from key to node with a doubly linked list ordered by recency. `get` finds the node in O(1) and moves it to the front of the list; `put` inserts at the front, and when the cache exceeds capacity, removes the tail node and its map entry. Moving and removing a node are O(1) because each node knows its neighbors. On the JVM, `LinkedHashMap(capacity, 0.75f, accessOrder = true)` with `removeEldestEntry` overridden does this, and Android's `LruCache` adds size-by-bytes accounting.

---

### Q5. How do you make a hash map safe to use from multiple threads?

**Answer**

Concurrent unsynchronized writes to `HashMap` can corrupt its internal structure and lose updates. Options: confine the map to one thread or coroutine dispatcher (or a Swift actor); use `ConcurrentHashMap`, which allows concurrent reads and fine-grained locking on writes, with atomic operations such as `computeIfAbsent` and `merge`; or publish immutable snapshots that readers access without locks. Avoid `Collections.synchronizedMap` for hot paths — one lock serializes everything — and remember that a check-then-act sequence (`if (!containsKey) put`) isn't atomic even on a concurrent map.

---

## Staff Engineer

### Q1. Design idempotency handling for a payments API and its mobile SDK.

**Answer**

The SDK generates a unique idempotency key (a UUID) when the user initiates a payment, persists it with the pending payment, and sends it with every attempt, including retries after timeouts and app restarts. The server stores key → (request fingerprint, status, response) in a durable store with a TTL (for example 24 hours or more). On a request, it looks up the key: if absent, it records "in progress" atomically (insert-if-absent) and processes the payment; if present and complete, it returns the stored response; if in progress, it returns a retryable status; and if the request body differs from the stored fingerprint, it rejects the request as key reuse. Scope keys per merchant to avoid cross-tenant collisions. Monitor duplicate-key hit rates, in-progress conflicts, and storage growth, and document retry behavior for merchant integrations.

---

### Q2. Design a memory and disk cache layer for an image-heavy app.

**Answer**

Use two tiers. The memory tier is an LRU cache of decoded bitmaps bounded by bytes — a fraction of the app's heap limit — keyed by URL plus requested size and transformations, so different sizes don't collide. The disk tier is an LRU cache of encoded files bounded by total bytes, keyed by a hash of the URL. Deduplicate in-flight requests with a map of key → pending job, so ten cells requesting one image share one download. Trim the memory cache on `onTrimMemory` or iOS memory warnings, decode off the main thread at the display size, and honor HTTP caching headers for freshness. Measure hit rates per tier, decode time, memory use, and bytes downloaded per session. In practice, build on Coil, Glide, Kingfisher, or Flutter's `ImageCache` and tune them rather than rewriting.

---

### Q3. A production crash dashboard shows `OutOfMemoryError` traced to a map. How do you investigate and prevent it?

**Answer**

Reproduce with a heap dump: Android Studio's Memory Profiler or LeakCanary will show the map's retained size and what holds it — often a static or singleton cache, or listeners registered by key and never removed. Check whether the map grows without bound (a cache with no eviction, a dedupe set without expiry), whether values retain large objects such as bitmaps or Activities, and whether keys are mutable or lack proper `equals`/`hashCode`, which silently creates duplicates. Fix by bounding the map (LRU by bytes, TTL expiry), removing entries on lifecycle events, using weak references where ownership is elsewhere, and fixing key equality. Prevent recurrence with a memory regression test, cache-size metrics in telemetry, and a review rule that every long-lived map documents its bound and owner.

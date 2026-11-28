# Doubly Linked List — Interview Questions

## Beginner

1. What is a doubly linked list, and how does it differ from a singly linked list?
2. Why can a doubly linked list remove a node in O(1)?
3. What are sentinel nodes, and why use two of them?
4. What is the memory cost of the extra `prev` pointer?
5. Name two real systems that use doubly linked lists.

## Intermediate

1. Walk through inserting a node after another node. Why does the order of updates matter?
2. What invariant must every doubly linked list operation preserve?
3. How do you implement an LRU cache with O(1) `get` and `put`?
4. How does `LinkedHashMap` support LRU caching?
5. How would you implement back/forward navigation history?

## Senior

1. Why must `prev` be weak in a Swift doubly linked list?
2. Why does an LRU cache need synchronization even for `get`?
3. Should an image cache be bounded by item count or by bytes? Why?
4. Big O says an O(1) LRU should crush an array-based one. Why is the measured gap often smaller?
5. How would you add expiry (TTL) to an LRU cache?

## Staff Engineer

1. Design the memory caching layer for a mobile app's images, API responses, and AI embeddings.
2. Your LRU cache's hit rate is 15%. What do you investigate, and what might you change?
3. How would you design a cache shared by an SDK and its host app without hurting the host's memory?

---

# Model Interview Answers

## Beginner

### Q1. What is a doubly linked list, and how does it differ from a singly linked list?

**Answer**

In a doubly linked list, each node holds a value, a `next` reference, and a `prev` reference to its predecessor. A singly linked list only has `next`. The extra link allows traversal in both directions and removal of any node you hold in O(1), at the cost of one more reference per node and more pointer updates per operation.

---

### Q2. Why can a doubly linked list remove a node in O(1)?

**Answer**

To remove a node, its neighbors must be linked to each other. A doubly linked node knows both neighbors directly: set `node.prev.next = node.next` and `node.next.prev = node.prev`. In a singly linked list you'd have to walk from the head to find the predecessor, which is O(n).

---

### Q3. What are sentinel nodes, and why use two of them?

**Answer**

Sentinels are permanent dummy nodes: a HEAD before the first real node and a TAIL after the last. With both, every real node always has non-null neighbors, so insertion and removal never need special cases for the first node, the last node, or an empty list. An empty list is simply HEAD linked to TAIL, and the least recently used item in an LRU cache is always `TAIL.prev`.

---

### Q4. What is the memory cost of the extra `prev` pointer?

**Answer**

One extra reference per node — 4 bytes with compressed references on ART, 8 bytes with full 64-bit references — which, with object padding, makes a doubly linked node about 24 bytes versus about 16 for a singly linked node. For large collections of small values, that overhead can exceed the data; for caches of large values like bitmaps, it's negligible.

---

### Q5. Name two real systems that use doubly linked lists.

**Answer**

Java's `LinkedHashMap` threads its entries onto a doubly linked list, and Android's `LruCache` is built on it. Java's `LinkedList` is doubly linked. The Linux kernel uses `list_head`, a circular doubly linked list embedded in its structures. Dart's `dart:collection` `LinkedList` is doubly linked, and browsers' back/forward history behaves like one.

---

## Intermediate

### Q1. Walk through inserting a node after another node. Why does the order of updates matter?

**Answer**

To insert `x` between `a` and `b = a.next`: set `x.prev = a`, `x.next = b`, then `b.prev = x`, then `a.next = x`. Setting the new node's links first uses `a.next` before it's changed. If you updated `a.next = x` first, you'd lose the reference to `b` unless you saved it beforehand. All four updates are needed; missing one breaks the invariant.

---

### Q2. What invariant must every doubly linked list operation preserve?

**Answer**

For every pair of neighbors, `a.next == b` exactly when `b.prev == a`. Equivalently, for every node, `node.next.prev == node` and `node.prev.next == node`. If an operation updates one direction but not the other, forward and backward traversals disagree, removals unlink the wrong nodes, and the list corrupts silently. Debug builds can assert this invariant after each operation.

---

### Q3. How do you implement an LRU cache with O(1) `get` and `put`?

**Answer**

Combine a hash map from key to node with a doubly linked list ordered by recency, using head and tail sentinels. `get`: look up the node in the map; if found, unlink it and insert it after HEAD, then return its value. `put`: if the key exists, update the value and move the node to the front; otherwise create a node, insert it after HEAD, and add it to the map — and if the size exceeds capacity, remove `TAIL.prev` from the list and its key from the map. Each step is O(1) average.

---

### Q4. How does `LinkedHashMap` support LRU caching?

**Answer**

`LinkedHashMap` keeps a doubly linked list through its entries. With the constructor flag `accessOrder = true`, every `get` and `put` moves the accessed entry to the end of that list, so the head of the list is the least recently used entry. Overriding `removeEldestEntry` to return true when `size > capacity` makes the map evict that entry automatically after each insertion. Android's `LruCache` wraps exactly this, adding thread safety and size-based capacity.

---

### Q5. How would you implement back/forward navigation history?

**Answer**

Keep the visited pages in a doubly linked list with a cursor at the current page. Back moves the cursor to `cursor.prev`, Forward to `cursor.next`, both O(1). Visiting a new page discards everything after the cursor (the forward history), appends the new page, and moves the cursor to it. Cap the history length by dropping from the head. Two stacks (back and forward) are an equivalent alternative.

---

## Senior

### Q1. Why must `prev` be weak in a Swift doubly linked list?

**Answer**

ARC frees an object only when its strong reference count reaches zero. If node A strongly references B through `next` and B strongly references A through `prev`, each keeps the other's count above zero, so neither is ever freed — a retain cycle for every adjacent pair, leaking the whole list. Making `prev` weak means ownership flows one way through `next`, and the back-link only observes. `unowned(unsafe)` avoids the small cost of weak references but crashes if misused.

---

### Q2. Why does an LRU cache need synchronization even for `get`?

**Answer**

In an LRU cache, `get` reorders the list by moving the accessed node to the front — it's a structural write. If two threads call `get` concurrently, both can relink the same pointers at once and corrupt the list, or race with a `put` that's evicting. So all operations must be synchronized (a lock or `@Synchronized`), or the cache must be confined to one thread. Android's `LruCache` synchronizes internally; a plain `LinkedHashMap` in access order does not.

---

### Q3. Should an image cache be bounded by item count or by bytes? Why?

**Answer**

By bytes. Images vary enormously in decoded size — a 100×100 thumbnail is about 40 KB and a full-screen image about 10 MB — so "100 items" says nothing about memory use. A byte budget, such as a fraction of the app's heap, keeps memory predictable. Android's `LruCache.sizeOf` and Flutter's `ImageCache.maximumSizeBytes` exist for this. Pair it with trimming on memory pressure, and decode at display size so each entry is as small as possible.

---

### Q4. Big O says an O(1) LRU should crush an array-based one. Why is the measured gap often smaller?

**Answer**

The array-based version's O(n) work is a linear search plus shifting contiguous memory, which modern CPUs do extremely quickly thanks to caching, prefetching, and fast memory moves. The O(1) version does hashing, pointer chasing through scattered nodes, and allocation, which miss the cache more at larger sizes. In a Node.js benchmark of 200,000 accesses, the O(1) design was about 3× faster at both capacity 1,000 and 10,000. Its main advantage is predictability: cost per access doesn't grow with capacity, which matters most for large caches and latency-sensitive paths.

---

### Q5. How would you add expiry (TTL) to an LRU cache?

**Answer**

Store a timestamp with each entry. On `get`, if the entry is older than the TTL, remove it and treat it as a miss (lazy expiry). Optionally, periodically scan from the least recent end to remove expired entries, so stale entries don't occupy capacity. Use an injected clock so tests can control time, and a monotonic clock in production so wall-clock changes don't break expiry. Capacity and TTL work together: LRU bounds memory, TTL bounds staleness.

---

## Staff Engineer

### Q1. Design the memory caching layer for a mobile app's images, API responses, and AI embeddings.

**Answer**

Use separate caches with separate budgets, so one type can't starve the others. Images: an LRU sized in bytes (via the image library), decoding at display size, backed by a disk cache. API responses: a small LRU with TTLs, keyed by request, with invalidation on writes and logout — usually backed by a database for offline use. Embeddings: an LRU keyed by content ID, sized in bytes, since each embedding is a fixed-size float array. All caches register for memory pressure callbacks and shrink proportionally, expose hit rate and size metrics, are thread-safe or confined to one thread, and are cleared on user switch for privacy. Set budgets from measurements on the lowest-end supported device.

---

### Q2. Your LRU cache's hit rate is 15%. What do you investigate, and what might you change?

**Answer**

First, confirm what's being measured: per-request hit rate, and whether misses are cold starts. Then examine the access pattern — key distribution, reuse distance, and working-set size versus capacity. If the working set is slightly larger than capacity, a modest increase may raise the hit rate sharply; if accesses are mostly one-time scans, LRU is flushed by them, and a scan-resistant policy (keeping new items on probation, as in 2Q or segmented LRU) or simply not caching scan traffic helps. Check key design too: unnormalized keys (different query parameter orders, sizes) split one item into many. If the cache can't be made useful, remove it and reclaim the memory.

---

### Q3. How would you design a cache shared by an SDK and its host app without hurting the host's memory?

**Answer**

Give the SDK its own small, explicitly bounded cache rather than sharing the host's unbounded one, with a default budget that's conservative and configurable by the host. Size it in bytes, use TTLs, and respond to the host process's memory pressure callbacks by shrinking or clearing. Avoid holding host objects (Activities, Views) in cache entries. Expose metrics and a `clear()` API, document the memory footprint, and allow hosts with their own image or HTTP caches to plug those in instead of duplicating. Test the SDK's peak footprint in a sample app on a low-end device as part of release.

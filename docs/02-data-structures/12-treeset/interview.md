# TreeSet — Interview Questions

## Beginner

1. What is a sorted set?
2. How is a `TreeSet` different from a `HashSet`?
3. What do `first`, `last`, `floor`, and `ceiling` return?
4. What happens when you add an element that's already in a `TreeSet`?
5. Give two mobile features that benefit from a sorted set.

## Intermediate

1. How is `TreeSet` implemented, and what do its operations cost?
2. How do you check whether a new booking overlaps existing non-overlapping bookings in O(log n)?
3. What are `headSet`, `tailSet`, and `subSet`, and are they copies?
4. When would you use a heap instead of a `TreeSet`?
5. How do you implement a sorted set in Swift or JavaScript?

## Senior

1. Why can a `TreeSet` silently lose elements, and how do you prevent it?
2. How do you keep the top k items from a stream, and what are the trade-offs between a sorted set and a heap?
3. How would you support duplicates (a multiset) with sorted-set operations?
4. Why doesn't `TreeSet` answer rank queries quickly, and what does?
5. How do you use a sorted set safely from multiple threads?

## Staff Engineer

1. Design a booking system for tutors and students across time zones, online and offline.
2. Design duplicate-payment warnings for an app where offline payments sync out of order.
3. Design a leaderboard for a live class quiz with thousands of students.

---

# Model Interview Answers

## Beginner

### Q1. What is a sorted set?

**Answer**

A sorted set is a collection of unique elements kept in sorted order. Like any set, it ignores duplicates; unlike a hash set, it can tell you the smallest and largest elements, the nearest element above or below a value, and all elements in a range. Kotlin and Java provide `TreeSet`, and Dart provides `SplayTreeSet`.

---

### Q2. How is a `TreeSet` different from a `HashSet`?

**Answer**

A `HashSet` stores elements in hash buckets: O(1) average membership, but no order. A `TreeSet` stores elements in a balanced binary search tree: O(log n) for every operation, but elements iterate in sorted order and it supports neighbor and range queries. A `TreeSet` decides equality with its comparator; a `HashSet` uses `equals` and `hashCode`. Use a hash set for membership, a tree set when order matters.

---

### Q3. What do `first`, `last`, `floor`, and `ceiling` return?

**Answer**

`first()` returns the smallest element and `last()` the largest. `floor(x)` returns the largest element less than or equal to x, and `ceiling(x)` the smallest element greater than or equal to x; both return null when no such element exists, and x doesn't need to be in the set. For {10, 20, 30}, `floor(25)` is 20 and `ceiling(25)` is 30.

---

### Q4. What happens when you add an element that's already in a `TreeSet`?

**Answer**

The set doesn't change, and `add` returns false. "Already in the set" means an existing element compares as equal — `compare(existing, new) == 0` — which may differ from `equals` if the comparator only looks at some fields. That's why a comparator on, say, start time alone would treat two different bookings at the same time as duplicates.

---

### Q5. Give two mobile features that benefit from a sorted set.

**Answer**

Booking or calendar conflict checks, where only the neighboring bookings need comparing; and "what's next" features such as the next homework deadline or the earliest pending reminder. Others include unique sorted filter tags, top-k leaderboards, and finding the next missing downloaded segment.

---

## Intermediate

### Q1. How is `TreeSet` implemented, and what do its operations cost?

**Answer**

Java's `TreeSet` wraps a `TreeMap`, a red-black tree: each element is a key, and all keys share a placeholder value. Because the tree stays balanced, its height is O(log n), so `add`, `remove`, `contains`, `first`, `last`, `floor`, `ceiling`, `pollFirst`, and `pollLast` are all O(log n). Iterating k elements in a range is O(log n + k), and iterating the whole set in order is O(n).

---

### Q2. How do you check whether a new booking overlaps existing non-overlapping bookings in O(log n)?

**Answer**

Keep bookings in a sorted set ordered by start time (with a unique tiebreaker). For a new half-open interval [s, e), find `floor` — the booking starting at or before s — and `ceiling` — the booking starting at or after s. The new booking overlaps if the floor ends after s or the ceiling starts before e. No other booking can overlap: because existing bookings don't overlap one another, every other booking is separated from the new one by one of these two neighbors. That's two O(log n) lookups instead of an O(n) scan.

---

### Q3. What are `headSet`, `tailSet`, and `subSet`, and are they copies?

**Answer**

They return the elements below a bound (`headSet`), at or above a bound (`tailSet`), or between two bounds (`subSet`), with options for inclusive or exclusive ends. They're live **views** backed by the original tree, not copies: creating one is O(1), changes to the set show through, and modifying the view (for example `headSet(cutoff).clear()`) modifies the set. Adding an element outside a view's range through the view throws an exception.

---

### Q4. When would you use a heap instead of a `TreeSet`?

**Answer**

When you only need the minimum (or maximum): a binary heap stores elements in a compact array, peeks in O(1), inserts and removes the top in O(log n), allows duplicates naturally, and has better cache behavior. A `TreeSet` is the better choice when you also need to remove arbitrary elements in O(log n), find neighbors, iterate in order, or reject duplicates. Priority queues for schedulers and Dijkstra's algorithm usually use heaps.

---

### Q5. How do you implement a sorted set in Swift or JavaScript?

**Answer**

Keep a sorted array. Insertion uses binary search to find the first index whose element is ≥ the new one; if that element equals the new one, skip it, otherwise insert there. Lookups, floor, and ceiling are O(log n) binary searches; insertions and deletions are O(n) because of shifting, which is fine for up to a few thousand elements. For larger or write-heavy data, use a tree library or an indexed SQLite table. In JavaScript, remember to sort numbers with `(a, b) => a - b`.

---

## Senior

### Q1. Why can a `TreeSet` silently lose elements, and how do you prevent it?

**Answer**

A `TreeSet` treats any two elements whose comparator returns 0 as the same element, so adding the second does nothing. A comparator that compares only part of an object — payments by amount, bookings by start time, candidates by score — drops distinct objects that tie. Mutating a field the comparator reads after insertion also breaks the tree's order, so lookups and removals fail. Prevent both by adding a unique tiebreaker (`compareBy({ it.score }, { it.id })`), keeping elements immutable, and testing with deliberately tied data.

---

### Q2. How do you keep the top k items from a stream, and what are the trade-offs between a sorted set and a heap?

**Answer**

Keep a collection of at most k items whose smallest element is the current threshold. For each new item, add it, and if the size exceeds k, remove the smallest. With a min-heap, peek is O(1) and each update O(log k), and it handles duplicates without tiebreakers — the usual choice. With a sorted set, each update is also O(log k), and you additionally get the items in sorted order without sorting, plus arbitrary removal (for example when an item's score changes), but you need a unique tiebreaker. Both use O(k) memory regardless of stream length.

---

### Q3. How would you support duplicates (a multiset) with sorted-set operations?

**Answer**

Two common approaches. Store counts in a `TreeMap<E, Int>`: adding increments the count, removing decrements it and deletes the key at zero, and neighbor queries work on the keys — memory is proportional to distinct values. Or make every element unique with a tiebreaker such as an insertion sequence number or ID, so the set holds each occurrence separately — needed when the duplicates carry different data. Sliding-window medians, for example, often use the second approach or two heaps.

---

### Q4. Why doesn't `TreeSet` answer rank queries quickly, and what does?

**Answer**

The rank of x — how many elements are smaller — requires counting, and a red-black tree's nodes don't store subtree sizes, so `headSet(x).size()` walks k elements: O(k). An order-statistic tree augments each node with its subtree size, updated during insertions, deletions, and rotations, giving rank and "k-th element" in O(log n). Standard libraries don't include one; on servers, Redis sorted sets (skip lists with span information) provide `ZRANK` in O(log n), which is why leaderboards often live there.

---

### Q5. How do you use a sorted set safely from multiple threads?

**Answer**

`TreeSet` isn't thread-safe: concurrent modification can corrupt the tree or throw `ConcurrentModificationException` during iteration. Options are `ConcurrentSkipListSet`, a concurrent sorted set based on a skip list, with O(log n) expected operations and weakly consistent iterators; confining the set to a single thread, coroutine dispatcher, or actor; or wrapping access in a lock, keeping critical sections short. Remember that compound actions — check floor and ceiling, then add — must be atomic together, so a concurrent set alone doesn't make a booking check safe; the whole check-and-add needs one lock or a single-threaded owner.

---

## Staff Engineer

### Q1. Design a booking system for tutors and students across time zones, online and offline.

**Answer**

Store all times in UTC as half-open intervals and convert only for display. The server is authoritative: per tutor, bookings are kept in an indexed table (or an interval structure in memory) and a booking is accepted with an atomic conflict check — floor and ceiling neighbors inside a transaction, or a database exclusion constraint on overlapping ranges. Clients cache the tutor's availability and run the same neighbor check locally to grey out taken slots, but an offline booking is only a request until the server confirms it; show it as pending and resolve conflicts with a clear message and alternative slots. Hold a slot briefly during checkout with an expiring reservation to avoid double booking under contention. Handle daylight-saving transitions with a proper time-zone library. Monitor conflict rates, confirmation latency, and pending bookings that never confirm.

---

### Q2. Design duplicate-payment warnings for an app where offline payments sync out of order.

**Answer**

On the device, keep recent payments in a map keyed by (payee, amount, currency) to a sorted set of timestamps, pruned beyond the warning window. For each new payment, check `floor(t)` and `ceiling(t)`; if either is within the window, ask the user to confirm before sending. Because offline payments may be timestamped earlier than ones already synced, checking both neighbors is essential. Every payment still carries an idempotency key, so retries of the same payment never double-charge — the warning targets genuinely separate payments made by mistake. The server runs the same check across devices (the user may pay from a phone and a tablet) and can hold a suspicious payment for confirmation. Track warning rates, the confirmation rate, and support tickets about duplicates to tune the window.

---

### Q3. Design a leaderboard for a live class quiz with thousands of students.

**Answer**

Keep the authoritative scores on the server in a structure that supports O(log n) updates and rank queries — a Redis sorted set (`ZINCRBY`, `ZREVRANK`, `ZREVRANGE`) or an order-statistic tree — with ties broken by the time the score was reached. Clients don't need the whole board: send each student the top 10 plus their own rank and neighbors, and push updates in batches (for example every second) over a WebSocket rather than per answer, to bound fan-out. Clients can render optimistic rank changes and reconcile with server snapshots. Validate answers on the server to prevent score tampering. Load-test bursts at question deadlines, and monitor update latency, message fan-out, and dropped connections.

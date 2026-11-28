# Circular Linked List — Interview Questions

## Beginner

1. What is a circular linked list?
2. Why is it common to keep a reference to the tail rather than the head?
3. How do you know when to stop traversing a circular list?
4. What does a circular list with one node look like?
5. Name two real uses of circular structures.

## Intermediate

1. How do you insert at the front and at the back of a circular list using only a tail reference?
2. How do you rotate a circular list by one position, and what does it cost?
3. Explain how a circular doubly linked list can use a single sentinel.
4. How would you implement round-robin selection over a fixed set of servers without a linked list?
5. Solve the Josephus problem for n = 7, k = 3. Who survives?

## Senior

1. What's the difference between a circular list and a linked list with an accidental cycle, and how do you detect the latter?
2. Why does a circular linked list leak memory in Swift, and how do you prevent it?
3. When would you choose a circular linked list over an array with a wrapping index?
4. What is weighted round robin, and why is the "smooth" variant preferred?
5. How do ring buffers relate to circular lists, and where are they used in mobile apps?

## Staff Engineer

1. Design client-side load balancing across payment gateways with health checks and different capacities.
2. How would you make round-robin selection safe and fair when many threads pick the next item concurrently?
3. Explain how sliding-window attention bounds memory for long conversations, and the trade-offs.

---

# Model Interview Answers

## Beginner

### Q1. What is a circular linked list?

**Answer**

A circular linked list is a linked list whose last node points back to the first node instead of to null. Following `next` from any node eventually visits every node and returns to the start. It can be singly linked (only `next`) or doubly linked (the first node's `prev` also points to the last node).

---

### Q2. Why is it common to keep a reference to the tail rather than the head?

**Answer**

In a circular list, the first node is `tail.next`, so a tail reference gives O(1) access to both ends. With only a head reference, reaching the last node to insert at the back would take O(n). One tail reference therefore supports O(1) insertion at both front and back, and O(1) removal from the front.

---

### Q3. How do you know when to stop traversing a circular list?

**Answer**

There's no null at the end, so stop when you return to the node you started from — comparing node identity, not values. A do-while loop works well: visit the start node, move to `next`, and continue while the current node isn't the start. Alternatively, track the size and stop after that many steps. A loop that waits for null never ends.

---

### Q4. What does a circular list with one node look like?

**Answer**

The single node's `next` points to itself, and the tail reference points to that node, so `tail.next == tail`. This is the case most often mishandled: removing that node must set the tail to null, and traversal must still visit it exactly once.

---

### Q5. Name two real uses of circular structures.

**Answer**

Round-robin scheduling — of CPU time, network requests across servers, or turns among participants — is the classic use. Others include endlessly looping carousels (circular indexing), ring buffers for "the last N" items such as logs or audio samples, flashcard rotation, and the rolling key/value caches of sliding-window attention models. The Linux kernel's general-purpose lists are circular doubly linked lists.

---

## Intermediate

### Q1. How do you insert at the front and at the back of a circular list using only a tail reference?

**Answer**

Both start the same way: set `x.next = tail.next` (the current first node), then `tail.next = x`. For a front insertion, that's all — `x` is now the first node. For a back insertion, also set `tail = x`. If the list is empty, set `x.next = x` and `tail = x`. All cases are O(1).

---

### Q2. How do you rotate a circular list by one position, and what does it cost?

**Answer**

Set `tail = tail.next`. The old first node becomes the new tail, so the front item moves to the back. It's O(1) and doesn't unlink or allocate anything — which is why round robin maps so naturally onto a circular list: "serve the front, then rotate."

---

### Q3. Explain how a circular doubly linked list can use a single sentinel.

**Answer**

A single dummy node sits in the circle: its `next` is the first real node and its `prev` is the last. Every real node therefore has non-null neighbors, and an empty list is the sentinel pointing to itself in both directions. Inserting at the front is "insert after the sentinel" and at the back "insert before the sentinel". The Linux kernel's `list_head` uses this design.

---

### Q4. How would you implement round-robin selection over a fixed set of servers without a linked list?

**Answer**

Store the servers in an array and keep a counter; the next server is `servers[counter % servers.size]`, then increment the counter. It's O(1), allocation-free, and cache-friendly. For concurrent access, use an atomic counter (`getAndIncrement`) and `Math.floorMod` to stay non-negative if it ever overflows. This beats a linked list for fixed or rarely changing sets.

---

### Q5. Solve the Josephus problem for n = 7, k = 3. Who survives?

**Answer**

People 1–7 in a circle, removing every 3rd: remove 3, then 6, then 2, then 7, then 5, then 1 — leaving **4**. Using the recurrence (0-based) J(1) = 0, J(n) = (J(n − 1) + 3) mod n: J(2) = 1, J(3) = 1, J(4) = 0, J(5) = 3, J(6) = 0, J(7) = 3 → 0-based 3 = person 4.

---

## Senior

### Q1. What's the difference between a circular list and a linked list with an accidental cycle, and how do you detect the latter?

**Answer**

A circular list is deliberately cyclic and code knows to stop on returning to the start. An accidental cycle is a bug in a list that should end in null — for example, a node relinked back into the chain — and it makes normal traversals loop forever. Detect it with Floyd's algorithm: move one pointer one step and another two steps; if they ever meet, there's a cycle. It uses O(1) memory, versus O(n) for a visited set.

---

### Q2. Why does a circular linked list leak memory in Swift, and how do you prevent it?

**Answer**

ARC frees an object when its strong reference count reaches zero. In a circular list, every node is strongly referenced by the previous node's `next`, all the way around, so even after the app drops its reference to the tail, every node still has a count of one — a retain cycle spanning the whole list. Break the circle before releasing it (set `tail.next = nil`, turning it into a chain that frees normally), do that in a `deinit` of an owning class, or avoid the problem with an array and a wrapping index.

---

### Q3. When would you choose a circular linked list over an array with a wrapping index?

**Answer**

When membership changes frequently and the set is large — participants joining and leaving a rotation, with node handles kept in a map so removal is O(1) in a doubly circular list. Arrays need O(n) to insert or remove in the middle and must keep the rotation position consistent across removals. For fixed or small sets (a few servers, a carousel's items), the array with a modulo index is simpler, faster, and has no cycle to manage.

---

### Q4. What is weighted round robin, and why is the "smooth" variant preferred?

**Answer**

Weighted round robin gives each member turns in proportion to its weight — for example, a gateway with weight 3 gets three requests for every one sent to a gateway with weight 1. The naive approach repeats each member weight times in a row (A, A, A, B), which sends bursts to one member. Smooth weighted round robin, used by nginx, keeps a running "current weight" per member, adds each member's weight every round, picks the highest, and subtracts the total from the winner. For 3:1 it yields A, A, B, A — the same proportions, but spread evenly.

---

### Q5. How do ring buffers relate to circular lists, and where are they used in mobile apps?

**Answer**

A ring buffer is a circular structure implemented as a fixed array with head/tail indexes that wrap modulo the capacity. It has circular behavior without linked nodes: O(1) insertion, overwriting the oldest item when full, fixed memory, and contiguous storage. Mobile uses include recent log lines attached to crash reports, audio and sensor sample buffers, frame-time history for performance monitoring, the last N transactions for velocity checks, and queue implementations such as `ArrayDeque` and Dart's `ListQueue`.

---

## Staff Engineer

### Q1. Design client-side load balancing across payment gateways with health checks and different capacities.

**Answer**

Keep the gateway list in an immutable snapshot (array) published atomically, and route with smooth weighted round robin over the healthy gateways, so traffic follows capacity without bursts. Track health per gateway from both active checks and passive signals (error rate, latency, timeouts); trip a circuit breaker to remove a gateway, and reintroduce it gradually (probe traffic, then ramped weight) when it recovers. Recompute the snapshot when health changes rather than mutating shared state on the request path. Combine with idempotency keys so retries to another gateway can't double charge, and cap retries. Prefer server-side routing configuration that the client fetches and caches with a TTL, so weights can change without an app release. Monitor per-gateway success rates and selection counts.

---

### Q2. How would you make round-robin selection safe and fair when many threads pick the next item concurrently?

**Answer**

Use an atomic counter: each caller does `index = floorMod(counter.getAndIncrement(), size)`, which is lock-free, gives each caller a distinct turn, and distributes evenly. Read the member list from an immutable snapshot (swapped atomically when membership changes), so a concurrent change never yields an out-of-range index or a half-updated list. If selection involves more state — such as smooth weighted round robin's per-member current weights — protect it with a short lock or confine it to a single thread or actor. Avoid shared mutable linked circles on the request path; they need locking for every rotation.

---

### Q3. Explain how sliding-window attention bounds memory for long conversations, and the trade-offs.

**Answer**

With sliding-window attention, each token attends only to the previous W tokens, so only W tokens' keys and values need to be kept. A rolling buffer stores token i's entries at slot `i mod W`, overwriting the entry from W tokens earlier — a ring buffer — so KV-cache memory stays fixed at W entries regardless of conversation length, and per-token attention cost is O(W) rather than growing with context. The trade-off is that information beyond the window is no longer directly attended to; models compensate with stacked layers (which let information propagate further than W), summarization of earlier turns, or retrieval. On mobile, that predictable memory makes long sessions feasible on constrained devices.

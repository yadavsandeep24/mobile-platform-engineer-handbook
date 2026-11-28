# Linked List — Interview Questions

## Beginner

1. What is a singly linked list?
2. What is the time complexity of accessing the i-th element of a linked list, and why?
3. How do you insert a node at the head of a linked list?
4. What happens at the end of a singly linked list?
5. Why do you need a `tail` reference for efficient appends?

## Intermediate

1. When is linked-list insertion O(1), and when isn't it?
2. How do you reverse a singly linked list in place?
3. What is a sentinel (dummy) node, and why use one?
4. How do you find the middle of a linked list in one pass?
5. Why is removing a node harder in a singly linked list than in a doubly linked list?

## Senior

1. Linked lists and arrays are both O(n) to iterate. Why is iterating a linked list usually much slower?
2. How do you detect a cycle in a linked list with O(1) extra memory?
3. Where do linked lists appear inside Android, React, or other platform internals?
4. What happens when you release the head of a very long linked list in Swift, and why does it matter?
5. When would you actually choose a linked list over `ArrayList` or `ArrayDeque` in a mobile app?

## Staff Engineer

1. Design a data structure for a cancellable task queue where tasks can remove themselves in O(1), and explain the trade-offs.
2. How would you get linked-list behavior with array-like performance?
3. Design a tamper-evident audit trail for payment events on a device.

---

# Model Interview Answers

## Beginner

### Q1. What is a singly linked list?

**Answer**

A singly linked list is a sequence of nodes where each node holds a value and a reference to the next node; the last node's reference is null. The list keeps a reference to the first node (the head), and often to the last (the tail). Nodes are separate objects that can be anywhere in memory, connected only by those references.

---

### Q2. What is the time complexity of accessing the i-th element of a linked list, and why?

**Answer**

O(n). There's no address formula, because nodes aren't stored contiguously. To reach the i-th node you start at the head and follow `next` i times. In the worst case — the last element — that's n steps.

---

### Q3. How do you insert a node at the head of a linked list?

**Answer**

Create the new node, set its `next` to the current head, then set head to the new node. If the list was empty, also set the tail to the new node. It's O(1): two or three reference updates regardless of the list's length.

---

### Q4. What happens at the end of a singly linked list?

**Answer**

The last node's `next` reference is null, which marks the end. Traversal loops stop when they reach null. Every traversal must handle that case, and the empty list (head is null) too; forgetting either is a common source of null pointer errors.

---

### Q5. Why do you need a `tail` reference for efficient appends?

**Answer**

Without a tail reference, appending requires walking from the head to the last node — O(n) — before linking the new node. With a tail reference, you link the new node after the tail and update the tail in O(1). The cost is keeping the tail correct in every operation, especially when removing the last node or emptying the list.

---

## Intermediate

### Q1. When is linked-list insertion O(1), and when isn't it?

**Answer**

It's O(1) when you already hold the node you're inserting after (or you're inserting at the head or at a tracked tail): you just update two references. It isn't O(1) when you must first find the position — by index or by value — because that search is O(n). So "insert at index i" is O(i) overall, not O(1).

---

### Q2. How do you reverse a singly linked list in place?

**Answer**

Keep three references: `prev` (initially null), `curr` (initially head), and a temporary `next`. In a loop: save `next = curr.next`, point `curr.next = prev`, then advance `prev = curr` and `curr = next`. When `curr` becomes null, `prev` is the new head. It's O(n) time and O(1) extra space. Saving `next` before overwriting `curr.next` is essential, or the rest of the list is lost.

---

### Q3. What is a sentinel (dummy) node, and why use one?

**Answer**

A sentinel is a permanent node placed before the first real node, holding no meaningful value. With it, every real node has a predecessor, so inserting or removing at the front uses the same code as anywhere else — no special case for updating `head`. It reduces bugs in list manipulation code, at the cost of one extra node.

---

### Q4. How do you find the middle of a linked list in one pass?

**Answer**

Use two pointers starting at the head: slow moves one node per step, fast moves two. When fast reaches the end (fast or fast.next is null), slow is at the middle. It's one pass, O(n) time and O(1) extra space, without first counting the length.

---

### Q5. Why is removing a node harder in a singly linked list than in a doubly linked list?

**Answer**

To remove a node you must update its predecessor's `next` to skip it. A singly linked node doesn't know its predecessor, so if you only hold the node itself, you must walk from the head to find the predecessor — O(n). A doubly linked node has a `prev` reference, so you can unlink it in O(1). (A trick for singly linked lists — copying the next node's value into this node and removing the next node — fails for the last node and breaks external references to nodes.)

---

## Senior

### Q1. Linked lists and arrays are both O(n) to iterate. Why is iterating a linked list usually much slower?

**Answer**

Array elements are contiguous, so each cache line holds several elements and the prefetcher streams upcoming lines. Linked-list nodes are separate allocations, scattered over time by allocation order and garbage collection; each step requires loading the current node's `next` before the next address is even known, so the CPU can't prefetch and many steps are cache misses. In a Node.js measurement, summing a million numbers took about 1 ms in an array and 60–75 ms in a linked list with scattered nodes. Lists also cost a whole object per element, adding memory and GC work.

---

### Q2. How do you detect a cycle in a linked list with O(1) extra memory?

**Answer**

Floyd's cycle detection: move a slow pointer one step and a fast pointer two steps at a time. If there's no cycle, fast reaches null. If there is a cycle, fast eventually laps slow and they meet. To find where the cycle starts, reset one pointer to the head and move both one step at a time; they meet at the cycle's first node. It runs in O(n) time with two pointers, versus O(n) memory for a visited set.

---

### Q3. Where do linked lists appear inside Android, React, or other platform internals?

**Answer**

Android's `MessageQueue` keeps pending `Message`s in a singly linked list sorted by delivery time, and `Message.obtain()` reuses messages from a linked free list capped at 50. `LruCache` is built on `LinkedHashMap`, which threads entries onto a doubly linked list for O(1) recency updates. React links fibers with child, sibling, and return pointers, and stores each component's hooks as a linked list in call order — which is why hooks must be called in the same order on every render. Memory allocators use free lists, and Dart's `dart:collection` offers an intrusive `LinkedList`.

---

### Q4. What happens when you release the head of a very long linked list in Swift, and why does it matter?

**Answer**

ARC frees an object as soon as its last strong reference disappears, on the thread that dropped it. Releasing the head frees the head, which releases its `next`, and so on — every node is freed immediately, in one go. That work is proportional to the list length: on a laptop, about 40 ms for a million nodes, enough to drop frames if it happens on the main thread. Avoid it by keeping lists short, using arrays (whose storage is freed in one step), or handing the last reference to a background queue so the release happens there. (Tested with a current Swift toolchain, the release chain didn't overflow the stack even on a 512 KB thread, but the time cost remains.)

---

### Q5. When would you actually choose a linked list over `ArrayList` or `ArrayDeque` in a mobile app?

**Answer**

Rarely as a general collection. Choose a linked structure when objects need O(1) self-removal from a large, frequently changing collection (intrusive lists of tasks or subscriptions); for LRU ordering combined with a hash map (`LinkedHashMap`); for object pools and free lists; for immutable lists that share tails (undo histories); or for time-ordered queues where insertions land near the head. For queues, stacks, and sequences of typical app sizes, arrays and deques are faster and use less memory. Benchmark at realistic n before choosing a list.

---

## Staff Engineer

### Q1. Design a data structure for a cancellable task queue where tasks can remove themselves in O(1), and explain the trade-offs.

**Answer**

Use a doubly linked list whose nodes are the tasks themselves (intrusive) or are referenced by the tasks, so each task can unlink itself in O(1) given its own node. Track head and tail for O(1) enqueue and dequeue. Alternatively, use a `LinkedHashMap<TaskId, Task>` for O(1) removal by ID while preserving insertion order. Trade-offs: per-node memory overhead and slower iteration than an array; more complex invariants; the need for thread safety if tasks cancel from other threads (guard with a lock or confine to one dispatcher). If queues are small (tens of items), an `ArrayDeque` with linear removal is simpler and just as fast, so choose based on measured queue sizes.

---

### Q2. How would you get linked-list behavior with array-like performance?

**Answer**

Store the links as indexes in primitive arrays instead of object references: `values` and `next` (and `prev` for doubly linked) as parallel arrays, with a free list of unused slots also threaded through `next`. Insertions and removals are still O(1) relinks, but the data sits in a few contiguous arrays — no per-node objects, far less GC pressure, and better cache behavior. Tokenizers, allocators, and game engines use this pattern. The trade-off is manual slot management, and a fixed capacity unless the arrays grow.

---

### Q3. Design a tamper-evident audit trail for payment events on a device.

**Answer**

Model it as a hash chain: each entry stores the event data, a timestamp, and the hash of the previous entry, and its own hash covers all three. Verification recomputes each hash and checks each `prevHash`; editing, inserting, or deleting a middle entry breaks the chain from that point on. Store entries append-only in an array or a local database for fast iteration. Because an attacker with full device access could rewrite the entire chain, periodically anchor the latest hash on the server (or sign entries with a key held in the Android Keystore / iOS Secure Enclave). Never store card data in the log, cap its size with a retention policy, and include the chain head in support uploads so disputes can be verified.

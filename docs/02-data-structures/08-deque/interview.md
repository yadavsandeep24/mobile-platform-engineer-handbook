# Deque — Interview Questions

## Beginner

1. What is a deque?
2. What are the core deque operations and their costs?
3. How can a deque act as a stack and as a queue?
4. Give two real examples where you need both ends of a sequence.
5. What's the difference between "deque" and "dequeue"?

## Intermediate

1. How does a ring buffer implement `addFirst` in O(1)?
2. Compare a ring-buffer deque with a doubly linked deque.
3. How do you keep a moving average of the last k values in O(1) per update?
4. How do you count events in the last 60 seconds?
5. Which deque types should you use in Kotlin, Dart, Swift, and JavaScript?

## Senior

1. Explain the sliding window maximum algorithm and prove it's O(n).
2. When would you choose a monotonic deque over a heap for a rolling maximum?
3. How do work-stealing schedulers use deques?
4. How would you implement a "recently viewed" list that stays fast with 10,000 items?
5. What bugs are common in hand-written ring-buffer deques?

## Staff Engineer

1. Design client-side and server-side velocity limits for a payments SDK.
2. Design conversation-context management for an AI tutor with a fixed token budget.
3. How would you build an in-app performance monitor that tracks frame times without affecting performance?

---

# Model Interview Answers

## Beginner

### Q1. What is a deque?

**Answer**

A deque, short for double-ended queue and pronounced "deck", is a sequence that allows adding and removing items at both the front and the back. It combines the abilities of a stack and a queue. Good implementations make all four end operations O(1). It's used for bounded histories, sliding windows, and task scheduling.

---

### Q2. What are the core deque operations and their costs?

**Answer**

`addFirst`, `addLast`, `removeFirst`, `removeLast`, and peeking at `first` and `last`. With a ring buffer or a doubly linked list, all are O(1) — additions are amortized O(1) in a ring buffer because it occasionally grows. A ring buffer also allows O(1) access by index, while inserting or removing in the middle costs O(n).

---

### Q3. How can a deque act as a stack and as a queue?

**Answer**

As a stack, use one end only: `addLast` to push and `removeLast` to pop. As a queue, add at one end and remove at the other: `addLast` to enqueue and `removeFirst` to dequeue. That's why Java recommends `ArrayDeque` for both roles, and Kotlin's `ArrayDeque` is the usual choice for each.

---

### Q4. Give two real examples where you need both ends of a sequence.

**Answer**

A capped undo history: undo removes the newest action from the back, while the cap drops the oldest from the front. A chat screen: new messages are appended at the bottom, while scrolling up loads older messages at the top. Others include sliding-window calculations, recent-items lists, and trimming an AI conversation to a token budget.

---

### Q5. What's the difference between "deque" and "dequeue"?

**Answer**

A deque is the data structure: a double-ended queue. "Dequeue" is the operation that removes the front item from a queue. They're pronounced differently — "deck" and "dee-cue" — and confusing them in an interview or code review causes needless misunderstanding.

---

## Intermediate

### Q1. How does a ring buffer implement `addFirst` in O(1)?

**Answer**

The ring buffer stores a `head` index for the front item. `addFirst` moves the head one slot backwards, wrapping from 0 to capacity − 1 with `head = (head − 1 + C) % C`, writes the item there, and increments the size. No elements move. The `+ C` matters because in most languages `-1 % C` is −1. If the buffer is full, it first grows by copying the items in order into a larger array.

---

### Q2. Compare a ring-buffer deque with a doubly linked deque.

**Answer**

Both give O(1) operations at the ends. The ring buffer stores references contiguously — less memory, better cache behavior, and O(1) index access — but grows by occasional O(n) copies. The doubly linked deque allocates a node with two pointers per item and has poor locality, but never resizes and can remove a node in the middle in O(1) if you hold a reference to it. Ring buffers are the default; linked deques suit LRU caches, which combine them with a hash map.

---

### Q3. How do you keep a moving average of the last k values in O(1) per update?

**Answer**

Keep the values in a deque and a running sum. On each new value, `addLast` it and add it to the sum; if the size exceeds k, `removeFirst` and subtract that value. The average is `sum / size`. Each update does constant work regardless of k, and memory is O(k). With floating point, occasionally recompute the sum from scratch to limit accumulated rounding error.

---

### Q4. How do you count events in the last 60 seconds?

**Answer**

Store event timestamps in a deque. For each new event (or each query) at time t, remove from the front while the oldest timestamp is at or before t − 60 s, then `addLast(t)`. The deque's size is the count in the window. Each timestamp is added once and removed once, so it's O(1) amortized per event, and memory is proportional to the events in the window. Use a monotonic clock, not wall-clock time, so the user changing the device time can't break it.

---

### Q5. Which deque types should you use in Kotlin, Dart, Swift, and JavaScript?

**Answer**

Kotlin: `kotlin.collections.ArrayDeque` (or `java.util.ArrayDeque`; `ConcurrentLinkedDeque` or `LinkedBlockingDeque` for threads). Dart: `ListQueue` from `dart:collection`. Swift: `Deque` from the Swift Collections package. JavaScript has no built-in deque: use an array with a moving head index for queue-style use, or a ring-buffer class for both ends, because `shift` and `unshift` are O(n) on large arrays.

---

## Senior

### Q1. Explain the sliding window maximum algorithm and prove it's O(n).

**Answer**

Keep a deque of indexes whose values decrease from front to back. For each new index i: pop from the back while the back's value is less than or equal to the new value — those can never be a maximum again, because the new value is larger and stays in the window longer. Push i. Pop the front if it has left the window (index ≤ i − k). The front is the window maximum. Each index is pushed once and popped at most once, so there are at most 2n deque operations in total: O(n) time and O(k) space.

---

### Q2. When would you choose a monotonic deque over a heap for a rolling maximum?

**Answer**

Choose the monotonic deque when the window slides in arrival order (values expire oldest first): it's O(1) amortized per update and simple. A heap costs O(log k) per update and can't remove an arbitrary expired value efficiently, so it needs lazy deletion — leaving stale entries until they reach the top. A heap is the better fit when items leave in an order other than arrival, or when you need the top several values rather than just the maximum.

---

### Q3. How do work-stealing schedulers use deques?

**Answer**

Each worker thread has its own deque. The worker pushes and pops its own tasks at one end — stack-like, so it works on recently created, cache-warm tasks. When a worker runs out of work, it steals from the opposite end of another worker's deque, taking the oldest task, which in divide-and-conquer workloads tends to be the largest. Because owner and thief use opposite ends, they rarely contend, and the owner's fast path can avoid locks. Java's `ForkJoinPool` works this way.

---

### Q4. How would you implement a "recently viewed" list that stays fast with 10,000 items?

**Answer**

A deque alone needs O(n) to find and move an item that's viewed again. Combine a hash map from item ID to node with a doubly linked list ordered by recency: on each view, look up the node in O(1), unlink it, and move it to the front; when over capacity, remove the tail node and its map entry. Everything is O(1). This is an LRU cache — `LinkedHashMap` with access order in Kotlin and Java implements it directly. Persist the list compactly (IDs only) and rebuild on launch.

---

### Q5. What bugs are common in hand-written ring-buffer deques?

**Answer**

Negative indexes from `head − 1` without adding the capacity; confusing empty with full when storing only head and tail; copying in array order instead of queue order when growing, which scrambles items after a wrap; forgetting to clear vacated slots, which keeps objects alive; off-by-one errors in the back index (`head + size − 1`); and iterating without wrapping indexes. Prefer the platform's deque, and if you must write one, test with property-based tests that compare it against a simple list.

---

## Staff Engineer

### Q1. Design client-side and server-side velocity limits for a payments SDK.

**Answer**

On the client, keep a time-window deque of recent attempts per account (monotonic clock), and warn or disable the pay button when the limit is reached — fast feedback that also reduces load. Treat it as advisory: a modified client can bypass it. On the server, enforce authoritative limits per account, device, card, and IP with sliding-window counters in a fast store such as Redis — sorted sets of timestamps, or approximate sliding windows from per-interval buckets for scale. Configure limits remotely by risk tier, return a clear error code the SDK maps to a user message, and respond with step-up authentication rather than hard blocks where possible. Monitor block rates, false positives (support tickets), and fraud caught, and roll out new limits in shadow mode first, logging what would have been blocked.

---

### Q2. Design conversation-context management for an AI tutor with a fixed token budget.

**Answer**

Reserve parts of the budget: system prompt and lesson context pinned, room for the model's answer, and the remainder for conversation. Keep turns in a deque with each turn's token count cached. After each new turn, trim from the front until the conversation fits, never splitting a question from its answer. Instead of discarding trimmed turns, fold them into a running summary — generated asynchronously, possibly by a smaller model — and keep it pinned. For long-term facts, retrieve relevant earlier turns or notes by embedding search. Count tokens with the model's own tokenizer. Measure answer quality against conversation length, cost per session, and how often trimming occurs, and tune the reserves through remote config.

---

### Q3. How would you build an in-app performance monitor that tracks frame times without affecting performance?

**Answer**

Capture frame timestamps with `Choreographer` or `JankStats` on Android, `CADisplayLink` on iOS, and `SchedulerBinding.addTimingsCallback` in Flutter. Store intervals in a fixed-size ring buffer — preallocated, so recording a frame allocates nothing — with running aggregates for the average, and histogram buckets for percentiles instead of sorting. Do the recording work in O(1) per frame, and compute and upload summaries off the main thread at intervals (for example per screen or every 30 s), sampled to a fraction of sessions. Tag summaries with screen, device class, and app version so regressions can be traced to a release. Gate the monitor behind remote config, verify its own overhead with Macrobenchmark or Instruments, and alert on slow-frame and frozen-frame rates.

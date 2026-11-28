# Queue — Interview Questions

## Beginner

1. What is a queue, and what does FIFO mean?
2. What are the core queue operations?
3. How is a queue different from a stack?
4. Why is removing from the front of a plain array a poor way to dequeue?
5. Name three queues inside a mobile app.

## Intermediate

1. How does a ring buffer implement a queue with O(1) enqueue and dequeue?
2. How do you implement a queue using two stacks, and what does each operation cost?
3. Why do ring buffers usually store a size (or leave one slot empty) instead of only head and tail indexes?
4. What is breadth-first search, and why does it need a queue?
5. Which queue types should you use in Kotlin, Dart, Swift, and JavaScript?

## Senior

1. What is backpressure, and what policies can a bounded queue use when it's full?
2. What is head-of-line blocking, and how do you avoid it in a retry queue?
3. Explain the microtask and event queues in Dart and JavaScript, and how they can starve the UI.
4. How does the Android main thread's MessageQueue relate to jank and ANRs?
5. How would you make a queue safe for multiple producer threads and one consumer?

## Staff Engineer

1. Design an offline payment outbox for a mobile SDK.
2. Design the upload pipeline for assignment photos in an app used on unreliable networks.
3. How would you monitor and operate the queues in a mobile platform?

---

# Model Interview Answers

## Beginner

### Q1. What is a queue, and what does FIFO mean?

**Answer**

A queue is a collection where items are added at the back and removed from the front. FIFO — first in, first out — means the item that has waited longest is always served next, like people in a line. It's used whenever work should be handled fairly in arrival order: uploads, messages, payments made offline, and events on the main thread.

---

### Q2. What are the core queue operations?

**Answer**

`enqueue` (also `offer` or `addLast`) adds an item at the back; `dequeue` (`poll` or `removeFirst`) removes and returns the front item; `peek` returns the front without removing it; and `isEmpty`/`size` report the contents. With a good implementation, all are O(1) — enqueue is amortized O(1) if the queue grows by resizing.

---

### Q3. How is a queue different from a stack?

**Answer**

A stack removes the most recently added item (last in, first out); a queue removes the oldest (first in, first out). A stack suits nested work that must finish innermost-first, such as function calls and undo. A queue suits fair, ordered processing of independent work, such as uploads and events. Swapping one for the other in a traversal changes depth-first search into breadth-first search.

---

### Q4. Why is removing from the front of a plain array a poor way to dequeue?

**Answer**

Array elements must stay contiguous starting at index 0, so removing the first element shifts every remaining element one position left. With n items, each dequeue costs about n moves, and draining the queue costs O(n²). Kotlin's `removeAt(0)`, Swift's `removeFirst()`, and JavaScript's `shift()` on large arrays all have this cost. A ring buffer avoids it by moving the front index instead of the elements.

---

### Q5. Name three queues inside a mobile app.

**Answer**

The main thread's event queue (Android's `MessageQueue` with `Looper`, iOS's main dispatch queue, the Dart and JavaScript event loops); persisted job queues such as WorkManager for uploads and sync; and app-level queues such as an offline outbox, a download manager, or analytics event batching. Network libraries also queue requests to limit concurrent connections.

---

## Intermediate

### Q1. How does a ring buffer implement a queue with O(1) enqueue and dequeue?

**Answer**

It stores items in a fixed array with a `head` index and a `size`. Enqueue writes at `(head + size) % capacity` and increments size; dequeue reads `items[head]`, clears that slot, and advances `head` modulo the capacity. Nothing shifts, so both are O(1). When full, it allocates a larger array (typically double) and copies the items in queue order, which keeps enqueue amortized O(1). The items stay contiguous, which is cache-friendly.

---

### Q2. How do you implement a queue using two stacks, and what does each operation cost?

**Answer**

Enqueue pushes onto an inbox stack. Dequeue pops from an outbox stack; if the outbox is empty, first pop everything from the inbox and push it onto the outbox, which reverses the order so the oldest item is on top. A single dequeue can cost O(n) when it triggers a transfer, but each item is moved at most once, so over any sequence of operations each costs O(1) amortized.

---

### Q3. Why do ring buffers usually store a size (or leave one slot empty) instead of only head and tail indexes?

**Answer**

With only `head` and `tail`, both an empty buffer and a full buffer have `head == tail`, so you can't tell them apart. The fixes are to store `size` explicitly, to keep one slot permanently empty (full means `(tail + 1) % C == head`), or to use ever-increasing counters and compare their difference with the capacity. Storing size is the simplest to read.

---

### Q4. What is breadth-first search, and why does it need a queue?

**Answer**

BFS explores a graph or tree level by level: first the start node, then all nodes one step away, then two steps, and so on. A queue enforces that order — newly discovered nodes go to the back, so all nodes at the current distance are processed before any farther ones. BFS is O(V + E) and finds shortest paths in unweighted graphs, such as the fewest-prerequisites path to a course.

---

### Q5. Which queue types should you use in Kotlin, Dart, Swift, and JavaScript?

**Answer**

Kotlin: `ArrayDeque` for single-threaded queues, `Channel` for coroutines, and `ConcurrentLinkedQueue` or `ArrayBlockingQueue` for threads. Dart: `ListQueue` from `dart:collection`, and `StreamController` for asynchronous event streams. Swift: `Deque` from Swift Collections, or an array with a moving head index; serial `DispatchQueue` for ordered work. JavaScript: arrays for small queues, and a ring-buffer class for large ones, because `shift()` is O(n).

---

## Senior

### Q1. What is backpressure, and what policies can a bounded queue use when it's full?

**Answer**

Backpressure is a consumer's way of slowing producers when it falls behind, instead of letting a queue grow without limit. A bounded queue that's full can block or suspend the producer (Kotlin `Channel` with `SUSPEND`), drop the oldest item (`DROP_OLDEST` — right for camera frames or sensor readings where only fresh data matters), or reject the new item (load shedding, rate limiting). The right choice depends on whether losing an item is acceptable. Monitor queue depth to see whether consumers keep up.

---

### Q2. What is head-of-line blocking, and how do you avoid it in a retry queue?

**Answer**

Head-of-line blocking happens when the item at the front can't be processed — for example a payment the server keeps rejecting — and every item behind it waits. Avoid it by classifying failures: retry transient errors with exponential backoff and jitter, and move permanent failures (4xx responses, or too many attempts) to a dead-letter queue. Where strict order is needed only per account or per chat, use one queue per key so one stuck key doesn't block others.

---

### Q3. Explain the microtask and event queues in Dart and JavaScript, and how they can starve the UI.

**Answer**

Both runtimes run one task at a time from an event queue (timers, I/O, input events). Between tasks, they drain the microtask queue completely — future and promise callbacks. Because microtasks always run before the next event, a chain of microtasks that keeps scheduling more never lets the event loop reach rendering or input, so the app freezes. Long synchronous work has the same effect. Move heavy work to another isolate (`Isolate.run`) or worker thread, and break long loops into chunks that yield back to the event loop. Flutter DevTools and the React Native performance monitor show the resulting frame drops.

---

### Q4. How does the Android main thread's MessageQueue relate to jank and ANRs?

**Answer**

The main thread's `Looper` processes messages from its `MessageQueue` one at a time — input, drawing, lifecycle callbacks, and anything posted with a `Handler`. A frame must be produced within about 16 ms at 60 Hz, so a slow message delays the draw and causes jank. If an input event waits about five seconds, the system shows an ANR. Find culprits with Android Studio's Profiler (system trace), StrictMode, and Perfetto. Move disk, network, and heavy computation off the main thread with coroutines and `Dispatchers.IO` or `Dispatchers.Default`.

---

### Q5. How would you make a queue safe for multiple producer threads and one consumer?

**Answer**

Use a concurrent queue rather than adding locks around a plain one: `ConcurrentLinkedQueue` (lock-free, unbounded), `ArrayBlockingQueue` or `LinkedBlockingQueue` (bounded, blocking), or a Kotlin `Channel` for coroutines. On iOS, confine the queue to a serial `DispatchQueue` or an actor. Bound the queue so producers can't exhaust memory. A single consumer preserves processing order; with several consumers, processing order is no longer guaranteed. Test with stress tests under thread sanitizers where available.

---

## Staff Engineer

### Q1. Design an offline payment outbox for a mobile SDK.

**Answer**

Write each payment to a local SQLite/Room table — with a client-generated idempotency key, account ID, amount, status, attempt count, and creation time — inside a transaction, before telling the user it's pending. A WorkManager (Android) or `BGTaskScheduler` (iOS) job drains the table when connectivity returns, sending rows oldest first **per account**, so one stuck account doesn't block others. The server deduplicates by idempotency key, making at-least-once delivery effectively exactly-once. Retry transient failures with exponential backoff and jitter; move permanent failures to a dead-letter state the user can see. Encrypt the table, cap its size, and expire stale items according to business rules (some offline payments may need re-authorization). Expose outbox depth, oldest-item age, retry counts, and dead-letter rates in telemetry, and roll the feature out behind a server flag.

---

### Q2. Design the upload pipeline for assignment photos in an app used on unreliable networks.

**Answer**

Save photos to app storage and record an upload job in a persisted queue before showing "submitted — uploading". Compress and resize on device to cut bytes. Upload with a resumable protocol (chunked uploads with a server-side session) so a dropped connection resumes rather than restarts. Run at most one or two uploads concurrently, require a network constraint, and respect battery and data-saver settings. Order uploads per assignment so pages arrive in sequence; retry with backoff; and surface permanently failed items to the student before the deadline. Keep an idempotency key per page so retries don't create duplicates. Track success rate, time to upload, bytes sent, and the age of the oldest pending upload, alerting when deadlines approach with uploads still queued.

---

### Q3. How would you monitor and operate the queues in a mobile platform?

**Answer**

Treat each queue as a service with SLOs. Record queue depth, enqueue and dequeue rates, the age of the oldest item (the best early warning), processing latency, retry counts, and dead-letter volume — sampled and sent with app telemetry. Set SLOs such as "99% of outbox items delivered within 5 minutes of connectivity". Provide debug tooling: an internal screen showing queue contents, and remote config to pause, drain, or purge a queue and adjust concurrency or retry limits without a release. Version persisted queue schemas and test migrations, since a bad migration can strand queued items. Alert on growing age and dead-letter spikes after each release.

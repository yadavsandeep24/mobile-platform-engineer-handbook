# Queue — Homework

## Exercise 1

A ring buffer has capacity 4 and starts empty with `head = 0`. Perform: `enqueue(A)`, `enqueue(B)`, `enqueue(C)`, `dequeue()`, `dequeue()`, `enqueue(D)`, `enqueue(E)`, `enqueue(F)`. After each operation, write the array, `head`, and `size`. Does any operation need to grow the buffer?

## Exercise 2

A queue is built from two stacks (inbox and outbox). Perform: `enqueue(1)`, `enqueue(2)`, `enqueue(3)`, `dequeue()`, `enqueue(4)`, `dequeue()`, `dequeue()`, `dequeue()`. Show both stacks after each step and the value each dequeue returns. How many individual stack moves happen in total?

## Exercise 3

Run BFS on this prerequisite graph starting from `Intro`, visiting neighbors in the order listed. Show the queue after each node is processed, and give the visit order.

```
Intro   → Arrays, Strings
Arrays  → Lists, Sorting
Strings → Sorting
Lists   → Graphs
Sorting → Graphs
```

## Exercise 4

This JavaScript code processes 100,000 queued analytics events. Explain its time complexity and rewrite it to be O(n).

```js
while (events.length > 0) {
  const e = events.shift();
  send(e);
}
```

## Exercise 5

EduVerse's live-translation feature captures camera frames at 30 per second, but its on-device model handles only 12 per second. A developer puts frames in an unbounded queue. Describe what happens after one minute, and propose a better design.

---

# Model Homework Answers

### Exercise 1

| Operation | Array | head | size |
| --------- | ----- | ---: | ---: |
| `enqueue(A)` | [A, ·, ·, ·] | 0 | 1 |
| `enqueue(B)` | [A, B, ·, ·] | 0 | 2 |
| `enqueue(C)` | [A, B, C, ·] | 0 | 3 |
| `dequeue()` → A | [·, B, C, ·] | 1 | 2 |
| `dequeue()` → B | [·, ·, C, ·] | 2 | 1 |
| `enqueue(D)` (slot 3) | [·, ·, C, D] | 2 | 2 |
| `enqueue(E)` (slot (2+2)%4 = 0) | [E, ·, C, D] | 2 | 3 |
| `enqueue(F)` (slot (2+3)%4 = 1) | [E, F, C, D] | 2 | 4 |

No growth is needed: the buffer becomes exactly full. The queue order is C, D, E, F.

---

### Exercise 2

| Step | Inbox (bottom → top) | Outbox (bottom → top) | Returns | Moves |
| ---- | -------------------- | --------------------- | ------- | ----: |
| `enqueue(1)` | 1 | — | — | 1 |
| `enqueue(2)` | 1, 2 | — | — | 1 |
| `enqueue(3)` | 1, 2, 3 | — | — | 1 |
| `dequeue()` | — | 3, 2 | 1 | 3 transfer + 1 pop |
| `enqueue(4)` | 4 | 3, 2 | — | 1 |
| `dequeue()` | 4 | 3 | 2 | 1 |
| `dequeue()` | 4 | — | 3 | 1 |
| `dequeue()` | — | — | 4 | 1 transfer + 1 pop |

Total: 4 pushes to the inbox + 4 transfers + 4 pops = **12 moves** for 8 operations — each item moved at most three times (push, transfer, pop), which is why the cost is amortized O(1).

---

### Exercise 3

| Processed | Newly enqueued | Queue after |
| --------- | -------------- | ----------- |
| Intro | Arrays, Strings | Arrays, Strings |
| Arrays | Lists, Sorting | Strings, Lists, Sorting |
| Strings | — (Sorting already seen) | Lists, Sorting |
| Lists | Graphs | Sorting, Graphs |
| Sorting | — (Graphs already seen) | Graphs |
| Graphs | — | empty |

Visit order: **Intro, Arrays, Strings, Lists, Sorting, Graphs**. A node is marked as seen when enqueued, so it's never enqueued twice.

---

### Exercise 4

Each `shift()` removes index 0 and moves every remaining element down one slot, so draining n events costs about n²/2 moves — roughly 5 billion for 100,000 events. Iterate with an index instead, then clear the array:

```js
for (let i = 0; i < events.length; i++) {
  send(events[i]);
}
events.length = 0;
```

If items keep arriving while processing, use a ring-buffer queue (as in the chapter's React Native example) so both enqueue and dequeue stay O(1).

---

### Exercise 5

The queue grows by 30 − 12 = 18 frames per second: after one minute it holds about 1,080 frames. At roughly 8 MB per full-resolution frame, that's several gigabytes, so the app is killed for using too much memory long before then. Even before that, translations lag further and further behind the camera — after a minute, the model would be working on frames from more than a minute earlier.

Better: use a bounded queue of 1–3 frames with a **drop-oldest** policy (Kotlin `Channel(capacity = 1, onBufferOverflow = DROP_OLDEST)`, or CameraX `ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST`). The model always processes a recent frame, memory stays fixed, and latency stays low. Downscale frames to the model's input size before queueing.

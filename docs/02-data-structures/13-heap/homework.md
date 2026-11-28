# Heap — Homework

## Exercise 1

Insert 7, 2, 9, 4, 1, 6 into an empty min-heap one at a time. Show the array after each insertion and count the swaps.

## Exercise 2

Starting from the final heap in Exercise 1, extract the minimum twice. Show the array after each extraction.

## Exercise 3

Heapify the array `[15, 3, 17, 10, 84, 19, 6, 22, 9]` into a min-heap using Floyd's method. Show the array after sifting each non-leaf index, from the last non-leaf to the root.

## Exercise 4

Find the 3 largest values in the stream `20, 5, 40, 15, 35, 10, 50, 25` using a size-3 min-heap. Show the heap (as a set of values) after each element and say which elements are discarded immediately.

## Exercise 5

A developer uses this code to process the most urgent support tickets first. Explain the bug and fix it.

```kotlin
data class Ticket(val id: Int, var urgency: Int)

val queue = PriorityQueue(compareByDescending<Ticket> { it.urgency })
val t = Ticket(1, urgency = 2)
queue.add(t); queue.add(Ticket(2, 5)); queue.add(Ticket(3, 3))
t.urgency = 10                 // customer escalated
println(queue.poll()?.id)      // expected 1
```

---

# Model Homework Answers

### Exercise 1

| Insert | Array | Swaps |
| ------ | ----- | ----: |
| 7 | [7] | 0 |
| 2 | [2, 7] | 1 |
| 9 | [2, 7, 9] | 0 |
| 4 | [2, 4, 9, 7] | 1 (4 ↔ 7) |
| 1 | [1, 2, 9, 7, 4] | 2 (1 ↔ 4, 1 ↔ 2) |
| 6 | [1, 2, 6, 7, 4, 9] | 1 (6 ↔ 9) |

Total: **5 swaps**.

---

### Exercise 2

**First extract:** return 1. Move the last element (9) to the root: `[9, 2, 6, 7, 4]`. Children 2 and 6 → swap with 2: `[2, 9, 6, 7, 4]`. Children of index 1 are 7 and 4 → swap with 4: `[2, 4, 6, 7, 9]`.

**Second extract:** return 2. Move 9 to the root: `[9, 4, 6, 7]`. Children 4 and 6 → swap with 4: `[4, 9, 6, 7]`. Child of index 1 is 7 → swap: `[4, 7, 6, 9]`.

---

### Exercise 3

n = 9, so the last non-leaf is index 9 / 2 − 1 = 3.

| Sift index (value) | Array after |
| ------------------ | ----------- |
| 3 (10) | children 22, 9 → swap with 9 → [15, 3, 17, 9, 84, 19, 6, 22, 10] |
| 2 (17) | children 19, 6 → swap with 6 → [15, 3, 6, 9, 84, 19, 17, 22, 10] |
| 1 (3) | children 9, 84 → 3 is smaller → no change |
| 0 (15) | children 3, 6 → swap with 3 → [3, 15, 6, 9, 84, 19, 17, 22, 10]; children of index 1 are 9, 84 → swap with 9 → [3, 9, 6, 15, 84, 19, 17, 22, 10]; children of index 3 are 22, 10 → swap with 10 → [3, 9, 6, 10, 84, 19, 17, 22, 15] |

Final heap: **[3, 9, 6, 10, 84, 19, 17, 22, 15]**.

---

### Exercise 4

| Element | Action | Heap (values) | Root |
| ------- | ------ | ------------- | ---- |
| 20 | add | {20} | 20 |
| 5 | add | {5, 20} | 5 |
| 40 | add | {5, 20, 40} | 5 |
| 15 | 15 > 5 → replace root | {15, 20, 40} | 15 |
| 35 | 35 > 15 → replace | {20, 35, 40} | 20 |
| 10 | 10 ≤ 20 → **discard** | {20, 35, 40} | 20 |
| 50 | 50 > 20 → replace | {35, 40, 50} | 35 |
| 25 | 25 ≤ 35 → **discard** | {35, 40, 50} | 35 |

Top 3: **50, 40, 35**. Discarded immediately: 10 and 25.

---

### Exercise 5

Changing `urgency` after insertion doesn't move the ticket inside the heap. Ticket 1 sits where urgency 2 placed it, below ticket 2 (urgency 5) at the root, so `poll()` returns **2**, not 1 — and the heap may now be internally inconsistent, giving wrong results later too.

Fix: make the priority immutable and remove and re-insert on change.

```kotlin
data class Ticket(val id: Int, val urgency: Int)

fun escalate(queue: PriorityQueue<Ticket>, old: Ticket, newUrgency: Int) {
    queue.remove(old)                            // O(n) search + O(log n) fix
    queue.add(old.copy(urgency = newUrgency))    // O(log n)
}
```

For frequent priority changes, use lazy deletion (insert a new entry with a version number and skip stale ones on `poll`) or an indexed heap with decrease-key.

# Deque — Homework

## Exercise 1

Starting with an empty deque, perform: `addLast(1)`, `addLast(2)`, `addFirst(0)`, `addFirst(-1)`, `removeLast()`, `removeFirst()`, `addLast(9)`. Write the deque contents (front → back) after each operation and the value each removal returns.

## Exercise 2

A ring-buffer deque has capacity 4, `head = 0`, and contains `[A, B, ·, ·]` (size 2). Perform `addFirst(Z)`, `addFirst(Y)`, then `removeLast()`. Show the array, `head`, and `size` after each step.

## Exercise 3

Compute the sliding window **minimum** for `[4, 2, 12, 3, 8, 1, 7]` with k = 3 using a monotonic deque. Show the deque (as values) after each element.

## Exercise 4

PayFlow allows at most 3 payments in any 10-second window. Payments arrive at t = 0, 2, 5, 9, 11, 12, 20 seconds. Using a deque of timestamps that expires entries at or before t − 10, which payments are flagged?

## Exercise 5

This Kotlin bounded history is meant to keep the 3 most recent actions. Find the bug and fix it.

```kotlin
class History<T>(private val cap: Int = 3) {
    private val items = ArrayDeque<T>()
    fun add(x: T) {
        items.addLast(x)
        if (items.size > cap) items.removeLast()
    }
    fun undo(): T? = items.removeLastOrNull()
}
```

---

# Model Homework Answers

### Exercise 1

| Operation | Deque (front → back) | Returns |
| --------- | -------------------- | ------- |
| `addLast(1)` | 1 | — |
| `addLast(2)` | 1, 2 | — |
| `addFirst(0)` | 0, 1, 2 | — |
| `addFirst(-1)` | −1, 0, 1, 2 | — |
| `removeLast()` | −1, 0, 1 | 2 |
| `removeFirst()` | 0, 1 | −1 |
| `addLast(9)` | 0, 1, 9 | — |

---

### Exercise 2

| Step | Array | head | size | Order from head |
| ---- | ----- | ---: | ---: | --------------- |
| start | [A, B, ·, ·] | 0 | 2 | A, B |
| `addFirst(Z)` → head = (0 − 1 + 4) % 4 = 3 | [A, B, ·, Z] | 3 | 3 | Z, A, B |
| `addFirst(Y)` → head = 2 | [A, B, Y, Z] | 2 | 4 | Y, Z, A, B |
| `removeLast()` → index (2 + 4 − 1) % 4 = 1 → B | [A, ·, Y, Z] | 2 | 3 | Y, Z, A |

---

### Exercise 3

For the minimum, pop from the back while the back value is **greater than or equal to** the new value.

| i | Value | Deque (values, front → back) | Window min |
| - | ----- | ---------------------------- | ---------- |
| 0 | 4 | 4 | — |
| 1 | 2 | 2 (popped 4) | — |
| 2 | 12 | 2, 12 | 2 |
| 3 | 3 | 2, 3 (popped 12) | 2 |
| 4 | 8 | 3, 8 (2 at index 1 expired) | 3 |
| 5 | 1 | 1 (popped 8, 3) | 1 |
| 6 | 7 | 1, 7 | 1 |

Result: **[2, 2, 3, 1, 1]**.

---

### Exercise 4

| Payment at t | Expire ≤ t − 10 | Deque after adding | Count | Flagged? |
| -----------: | --------------- | ------------------ | ----: | -------- |
| 0 | — | 0 | 1 | No |
| 2 | — | 0, 2 | 2 | No |
| 5 | — | 0, 2, 5 | 3 | No |
| 9 | — | 0, 2, 5, 9 | 4 | **Yes** |
| 11 | 0 | 2, 5, 9, 11 | 4 | **Yes** |
| 12 | 2 | 5, 9, 11, 12 | 4 | **Yes** |
| 20 | 5, 9 | 11, 12, 20 | 3 | No |

Payments at t = 9, 11, and 12 are flagged. (This records flagged attempts too; a design that records only allowed payments would give different results — decide which the business wants.)

---

### Exercise 5

When the history is over capacity, the code removes the **newest** item (`removeLast`) — the one just added — instead of the oldest. After adding A, B, C, D, the history is A, B, C, and D is lost.

```kotlin
fun add(x: T) {
    items.addLast(x)
    if (items.size > cap) items.removeFirst()   // drop the oldest
}
```

Now adding A, B, C, D leaves B, C, D, and `undo()` returns D.

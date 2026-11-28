# Doubly Linked List — Homework

## Exercise 1

A doubly linked list with HEAD and TAIL sentinels contains `A ⇄ B ⇄ C`. Write the exact sequence of reference assignments to:

1. Insert `X` between `A` and `B`.
2. Then remove `C`.

## Exercise 2

An LRU cache has capacity 3. Starting empty, apply: `put(1)`, `put(2)`, `put(3)`, `get(1)`, `put(4)`, `get(2)`, `put(5)`, `get(3)`. After each operation, give the recency order (most recent first) and say which key, if any, was evicted, and whether each `get` was a hit or a miss.

## Exercise 3

Implement `moveToBack(node)` and `removeFirst()` for a doubly linked list with HEAD and TAIL sentinels. State the time complexity of each.

## Exercise 4

This Swift code leaks memory. Explain why, and fix it.

```swift
final class Lesson {
    let id: String
    var next: Lesson?
    var prev: Lesson?
    init(id: String) { self.id = id }
}
```

## Exercise 5

Design back/forward history for EduVerse's lesson viewer with these rules: Back and Forward are O(1); opening a new lesson discards the forward history; at most 50 lessons are kept. Describe the structure and each operation.

---

# Model Homework Answers

### Exercise 1

1. Insert `X` after `A` (where `A.next == B`):
   ```
   X.prev = A
   X.next = B          // = A.next
   B.prev = X
   A.next = X
   ```
   List: `A ⇄ X ⇄ B ⇄ C`.
2. Remove `C` (where `C.prev == B` and `C.next == TAIL`):
   ```
   B.next = TAIL       // C.prev.next = C.next
   TAIL.prev = B       // C.next.prev = C.prev
   ```
   List: `A ⇄ X ⇄ B`. Optionally set `C.prev = C.next = null`.

---

### Exercise 2

| Operation | Result | Order (most recent first) |
| --------- | ------ | ------------------------- |
| `put(1)` | — | 1 |
| `put(2)` | — | 2 · 1 |
| `put(3)` | — | 3 · 2 · 1 |
| `get(1)` | hit | 1 · 3 · 2 |
| `put(4)` | evicts 2 | 4 · 1 · 3 |
| `get(2)` | miss | 4 · 1 · 3 |
| `put(5)` | evicts 3 | 5 · 4 · 1 |
| `get(3)` | miss | 5 · 4 · 1 |

---

### Exercise 3

```kotlin
fun moveToBack(n: Node) {
    // unlink
    n.prev!!.next = n.next
    n.next!!.prev = n.prev
    // insert before TAIL
    n.prev = tail.prev
    n.next = tail
    tail.prev!!.next = n
    tail.prev = n
}

fun removeFirst(): Node? {
    val first = head.next
    if (first === tail) return null          // empty
    head.next = first!!.next
    first.next!!.prev = head
    first.prev = null; first.next = null
    return first
}
```

Both are **O(1)**: a constant number of reference updates. The sentinels mean neither needs to check whether the node is the first or last real node (only `removeFirst` checks for an empty list).

---

### Exercise 4

`next` and `prev` are both strong references. For neighbors A and B, A strongly holds B (`next`) and B strongly holds A (`prev`). Each keeps the other's reference count above zero, so ARC never frees them — every pair in the list forms a retain cycle, and the whole list leaks once the app drops its references.

```swift
final class Lesson {
    let id: String
    var next: Lesson?
    weak var prev: Lesson?       // weak: ownership flows only through next
    init(id: String) { self.id = id }
}
```

The list must keep a strong reference to its first node (and nodes are owned by their predecessor's `next`).

---

### Exercise 5

**Structure:** a doubly linked list of visited lessons, plus a `cursor` pointing to the current lesson and a `count`.

* **Back:** if `cursor.prev` exists, `cursor = cursor.prev` — O(1).
* **Forward:** if `cursor.next` exists, `cursor = cursor.next` — O(1).
* **Open lesson L:** drop everything after the cursor (`cursor.next = null`, and adjust `count`), append a node for L after the cursor, move the cursor to it. If `count > 50`, remove the first node (the oldest). Dropping the forward part is O(1) for the link; with a tracked `count`, recompute by subtracting the dropped nodes (O(k) for k dropped nodes, or keep a per-node index).
* **Display:** walk from the cursor in either direction.

An equivalent design is two stacks: Back pushes the current lesson onto a forward stack and pops from the back stack; opening a lesson clears the forward stack.

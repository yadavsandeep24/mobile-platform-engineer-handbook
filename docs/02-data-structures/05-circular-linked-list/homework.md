# Circular Linked List — Homework

## Exercise 1

A circular list keeps only a `tail` reference. Starting empty, perform: `addLast(A)`, `addLast(B)`, `addFirst(Z)`, `rotate()`, `removeFirst()`. After each operation, write the order starting from the first node, and name the tail.

## Exercise 2

Write a function `printAll(tail)` that prints every element of a singly circular list exactly once. It must work for an empty list and a single-node list.

## Exercise 3

Solve the Josephus problem for n = 6, k = 2 by simulation, listing the order of removals. Then confirm the survivor with the recurrence J(1) = 0, J(n) = (J(n − 1) + k) mod n.

## Exercise 4

PayFlow routes payments round robin over three gateways stored in an array, using `gateways[counter % 3]`. Gateway B (index 1) is removed after the counter reaches 5. Explain what can go wrong with fairness if the counter isn't adjusted, and propose a fix.

## Exercise 5

Explain why this Swift ring leaks memory, and fix it so that all nodes are freed when the ring is discarded.

```swift
final class Node { var next: Node!; let id: Int; init(_ id: Int) { self.id = id } }

final class Ring {
    var tail: Node?
    func add(_ id: Int) {
        let n = Node(id)
        if let t = tail { n.next = t.next; t.next = n } else { n.next = n }
        tail = n
    }
}
```

---

# Model Homework Answers

### Exercise 1

| Operation | Order from first | Tail |
| --------- | ---------------- | ---- |
| `addLast(A)` | A | A |
| `addLast(B)` | A → B | B |
| `addFirst(Z)` | Z → A → B | B |
| `rotate()` | A → B → Z | Z |
| `removeFirst()` | B → Z | Z |

`rotate()` sets `tail = tail.next` (B → Z), so Z moves to the back. `removeFirst()` removes `tail.next` (A).

---

### Exercise 2

```kotlin
fun <T> printAll(tail: Node<T>?) {
    val start = tail?.next ?: return       // empty list: print nothing
    var node: Node<T> = start
    do {
        println(node.value)
        node = node.next
    } while (node !== start)
}
```

The `do-while` prints the start node before checking the condition, so a single node (whose `next` is itself) is printed exactly once. Comparing with `!==` checks node identity rather than equal values.

---

### Exercise 3

Circle 1–6, removing every 2nd person:

1. Remove **2** → 1, 3, 4, 5, 6
2. Remove **4** → 1, 3, 5, 6
3. Remove **6** → 1, 3, 5
4. Remove **3** → 1, 5
5. Remove **1** → 5

Survivor: **5**.

Recurrence (0-based, k = 2): J(1) = 0, J(2) = (0 + 2) mod 2 = 0, J(3) = (0 + 2) mod 3 = 2, J(4) = (2 + 2) mod 4 = 0, J(5) = (0 + 2) mod 5 = 2, J(6) = (2 + 2) mod 6 = 4. 0-based 4 is person **5**. ✓

---

### Exercise 4

With `[A, B, C]` and the counter at 5, the next index is 5 % 3 = 2 → C. After removing B, the array is `[A, C]` and the next index is 5 % 2 = 1 → C again. C gets two turns in a row, and the rotation jumps around depending on where the counter happens to be — some gateways are served twice in a row and others skipped.

Fixes:

* Keep the counter reduced modulo the current size (`counter = (counter + 1) % size`), and when removing the element at index `i`, decrement the counter if `i` is before it — so it still points at the same next gateway.
* Or publish a new immutable snapshot of healthy gateways and a fresh counter whenever membership changes, accepting one small discontinuity per change.

---

### Exercise 5

Every node is strongly held by the previous node's `next`, all the way around the circle. When the `Ring` object is discarded, the nodes still reference each other in a cycle, so none of their reference counts reaches zero and they all leak.

```swift
final class Ring {
    var tail: Node?

    func add(_ id: Int) {
        let n = Node(id)
        if let t = tail { n.next = t.next; t.next = n } else { n.next = n }
        tail = n
    }

    func removeAll() {
        tail?.next = nil      // break the circle: it becomes a chain
        tail = nil            // the chain now frees from the first node onwards
    }

    deinit { removeAll() }
}
```

Breaking the circle turns it into an ordinary chain owned from its first node; once the tail reference is dropped, ARC frees the nodes in order.

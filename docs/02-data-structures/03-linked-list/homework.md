# Linked List — Homework

## Exercise 1

Starting from an empty singly linked list with head and tail references, perform: `addLast(10)`, `addLast(20)`, `addFirst(5)`, `removeFirst()`, `addLast(30)`. After each operation, write the list and the values of head and tail.

## Exercise 2

Write a function that removes the **first** node with a given value from a singly linked list and returns the (possibly new) head. Handle the empty list, removing the head, removing the last node, and a value that isn't present. Then rewrite it using a sentinel node.

## Exercise 3

Write a function that returns the k-th node from the **end** of a singly linked list in one pass, using O(1) extra memory. What should happen if k is larger than the list length?

## Exercise 4

A teammate proposes replacing the `ArrayList<Message>` behind a chat screen with a linked list, "because linked lists have O(1) insertion". The screen loads 2,000 messages, shows them in a scrolling list, and occasionally inserts one new message at the end. Evaluate the proposal.

## Exercise 5

Write a function that detects whether a singly linked list has a cycle, using O(1) extra memory. Explain why it terminates in both cases.

---

# Model Homework Answers

### Exercise 1

| Operation | List | head | tail |
| --------- | ---- | ---- | ---- |
| `addLast(10)` | 10 | 10 | 10 |
| `addLast(20)` | 10 → 20 | 10 | 20 |
| `addFirst(5)` | 5 → 10 → 20 | 5 | 20 |
| `removeFirst()` | 10 → 20 | 10 | 20 |
| `addLast(30)` | 10 → 20 → 30 | 10 | 30 |

---

### Exercise 2

```kotlin
class Node<T>(val value: T, var next: Node<T>? = null)

/** Without a sentinel: the head needs a special case. */
fun <T> removeFirst(head: Node<T>?, target: T): Node<T>? {
    if (head == null) return null                  // empty list
    if (head.value == target) return head.next     // removing the head
    var prev: Node<T> = head
    var curr = head.next
    while (curr != null) {
        if (curr.value == target) {
            prev.next = curr.next                  // works for the last node too (next is null)
            return head
        }
        prev = curr
        curr = curr.next
    }
    return head                                    // not found
}

/** With a sentinel: one code path for every position. */
fun <T> removeFirstWithSentinel(head: Node<T>?, target: T): Node<T>? {
    @Suppress("UNCHECKED_CAST")
    val dummy = Node(null as T, head)
    var prev = dummy
    while (prev.next != null) {
        if (prev.next!!.value == target) {
            prev.next = prev.next!!.next
            break
        }
        prev = prev.next!!
    }
    return dummy.next
}
```

Both are O(n) time and O(1) extra space. The sentinel version removes the head special case because the dummy node is the head's predecessor. (If the list also tracks a tail, removing the last node must update it.)

---

### Exercise 3

Move a `fast` pointer k nodes ahead, then move `fast` and `slow` together until `fast` reaches the end. `slow` is then k nodes from the end.

```kotlin
fun <T> kthFromEnd(head: Node<T>?, k: Int): Node<T>? {
    require(k >= 1)
    var fast = head
    repeat(k) {
        fast = fast?.next ?: return if (it == k - 1) head else null   // fewer than k nodes → null
    }
    var slow = head
    while (fast != null) {
        fast = fast!!.next
        slow = slow!!.next
    }
    return slow
}
```

One pass, O(1) extra memory. If k is larger than the length, there's no k-th node from the end, so return null (or throw, if the caller treats it as a bug). Note the boundary: when k equals the length, the answer is the head.

---

### Exercise 4

The proposal makes things worse:

* **Insertion isn't the bottleneck.** New messages are appended at the end, which is already O(1) amortized for `ArrayList`.
* **Scrolling needs index access.** `RecyclerView` / `LazyColumn` ask for "item at position i" constantly. That's O(1) for an `ArrayList` and O(i) for a linked list — scrolling deep into 2,000 messages would walk the list on every bind.
* **Iteration and memory are worse.** 2,000 node objects add ~16–24 bytes each plus GC work, and traversal suffers cache misses.
* **DiffUtil works by position.** Diffing a list without O(1) index access is slower.

Keep the `ArrayList`. If messages were constantly inserted at the *front* (loading older history), prepend a page at a time with `addAll(0, page)`, or use an `ArrayDeque`.

---

### Exercise 5

```kotlin
fun <T> hasCycle(head: Node<T>?): Boolean {
    var slow = head
    var fast = head
    while (fast?.next != null) {
        slow = slow!!.next
        fast = fast.next!!.next
        if (slow === fast) return true      // compare node identity, not values
    }
    return false
}
```

* **No cycle:** `fast` moves two nodes per step and reaches the null at the end in at most n/2 steps, so the loop ends and returns false.
* **Cycle:** both pointers eventually enter the cycle. Inside it, the gap between them shrinks by one node each step (fast gains one node per step), so fast catches slow within one lap of the cycle, and the function returns true.

O(n) time, O(1) extra memory. Comparing with `===` matters: two different nodes can hold equal values.

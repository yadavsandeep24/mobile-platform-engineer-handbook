# Fast & Slow Pointer — Homework

## Exercise 1

EduVerse's next-lesson links form this chain: `0 → 1 → 2 → 3 → 4 → 5 → 2`. Trace Floyd's algorithm: show `slow` and `fast` after each step of phase 1, then phase 2 and phase 3. Give μ (tail length), λ (loop length) and the entrance.

## Exercise 2

Using the loop `while (fast != null && fast.next != null) { slow = slow.next; fast = fast.next.next }`, which node is returned as the middle of a list with nodes 0–6 (7 nodes)? With nodes 0–7 (8 nodes)? What happens if you leave out the `fast.next != null` check?

## Exercise 3

Write a function that returns the kth node from the end of a singly linked list in one pass (k = 1 is the last node). Trace it for k = 2 on nodes `A → B → C → D → E → F`. What should it do if k is larger than the list?

## Exercise 4

A quiz shuffler uses the function f(x) = (x² + 1) mod 10 as a toy random generator, starting from x = 3. Use Floyd's algorithm to find where the sequence starts repeating and its period, without storing the sequence. Then write out the sequence to check.

## Exercise 5

PayFlow's gateway fallback config is `A → B`, `B → C`, `C → D`, `D → B`, `E → (none)`. Using one coloring pass (new / on current path / done), find which gateways are **on** a cycle and which merely **lead into** one. Why is this better than running Floyd from each gateway when there are thousands of entries?

---

# Model Homework Answers

### Exercise 1

**Phase 1** (both start at 0):

| Step | slow | fast |
| ---: | ---: | ---: |
| 1 | 1 | 2 |
| 2 | 2 | 4 |
| 3 | 3 | 2 (4 → 5 → 2) |
| 4 | 4 | 4 (2 → 3 → 4) |

They meet at **node 4** after 4 steps.

**Phase 2:** `a` restarts at 0, `b` stays at 4; both move one step:

| Step | a | b |
| ---: | -: | -: |
| 1 | 1 | 5 |
| 2 | 2 | 2 |

They meet at the **entrance, node 2**, after 2 steps, so **μ = 2**.

**Phase 3:** from node 2: 3, 4, 5, back to 2. **λ = 4**.

Check with the formula: `slow` took μ + a = 4 steps to the meeting point, so μ + a = 4 = 1 × λ. ✓

---

### Exercise 2

* **7 nodes (0–6):** `slow` moves to 1, 2, 3 while `fast` moves to 2, 4, 6. Now `fast.next` is null, so the loop stops: **node 3**, the exact middle.
* **8 nodes (0–7):** `slow` goes 1, 2, 3, 4 while `fast` goes 2, 4, 6, then null (7's next). The loop stops with `slow` at **node 4**, the **second** of the two middles (3 and 4).

Without the `fast.next != null` check, `fast.next.next` is evaluated when `fast` is the last node, so `fast.next` is null and reading its `next` crashes (a `NullPointerException` in Java, a compile error in Kotlin because of null safety, which is the language preventing exactly this bug).

---

### Exercise 3

Move `lead` k steps ahead, then move `lead` and `trail` together until `lead` falls off the end. `trail` is then k nodes from the end.

```kotlin
fun <T> kthFromEnd(head: ListNode<T>?, k: Int): ListNode<T>? {
    require(k >= 1)
    var lead = head
    repeat(k) {
        lead = lead?.next ?: return if (it == k - 1) head else null   // list shorter than k
    }
    var trail = head
    while (lead != null) {
        lead = lead?.next
        trail = trail?.next
    }
    return trail
}
```

Trace for k = 2 on `A → B → C → D → E → F`:

* `lead` moves 2 steps: A → B → C. `trail` = A.
* Together: (D, B), (E, C), (F, D), (null, E).
* `lead` is null: return **E**, the second from the end.

If k is larger than the list, `lead` runs out during the head start, and the function returns `null` (or throws, if your API prefers). If k equals the list length, the head start ends exactly at null and the head is the answer, which the `it == k − 1` check handles. One pass: O(n) time, O(1) space.

---

### Exercise 4

Apply Floyd with `next = f` and compare values.

**Phase 1** (from 3):

| Step | slow | fast |
| ---: | ---: | ---: |
| 1 | 0 | 1 |
| 2 | 1 | 5 |
| 3 | 2 | 7 |
| 4 | 5 | 1 |
| 5 | 6 | 5 |
| 6 | 7 | 7 |

They meet at **7** after 6 steps.

**Phase 2:** `a` restarts at 3, `b` stays at 7: one step later both are at **0**. So the tail has length **μ = 1** (just the starting value 3) and the cycle starts at **0**.

**Phase 3:** from 0: 1, 2, 5, 6, 7, back to 0. Period **λ = 6**.

Check: the sequence is 3, 0, 1, 2, 5, 6, 7, 0, 1, 2, 5, … It repeats from 0 with period 6. A generator with only 10 possible states can never have a period longer than 10, which is why real generators use enormous state spaces.

---

### Exercise 5

Walk from each unvisited gateway, marking gateways as "on path" (1) as you go and "done" (2) when the walk ends.

* **Start at A:** A (1) → B (1) → C (1) → D (1) → B, which is already on the current path: **cycle B → C → D → B**. Mark A, B, C, D done.
* **Start at E:** E (1) → none: no cycle. Mark E done.

On a cycle: **B, C, D**. Leads into a cycle: **A** (following its fallbacks never ends either, so its config is also broken). Safe: **E**.

Every gateway was visited once, so the pass is **O(n)** with O(n) state. Floyd from each gateway is O(chain length) per gateway, and with thousands of gateways that share long fallback tails, each walk re-traverses the same tail, which can add up to O(n²). In this chapter's lab, that difference was about 5 ms versus 1 second for 50,000 lessons. Floyd is the better choice only when validating a single chain, or when you can't store per-node state.

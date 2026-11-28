# Stack — Homework

## Exercise 1

Starting with an empty stack, perform: `push(4)`, `push(7)`, `pop()`, `push(1)`, `push(9)`, `peek()`, `pop()`, `pop()`. Write the stack contents (bottom → top) and the returned value after each operation.

## Exercise 2

Trace the bracket-matching algorithm on `[{()}](` and on `{[}]`. For each, show the stack after every character and the final verdict.

## Exercise 3

Evaluate the postfix expression `5 1 2 + 4 * + 3 -`, showing the stack after each token.

## Exercise 4

Use the monotonic stack algorithm to compute the next greater element for `[4, 5, 2, 25, 10]`. Show which indexes are popped at each step.

## Exercise 5

EduVerse's notes editor uses this undo manager. A student types "A", "B", "C", undoes twice, then types "D". What do the undo and redo stacks contain, and what does a further `redo()` return? Then find the bug in this `pop` and fix it.

```kotlin
class ArrayStack<T> {
    private var items = arrayOfNulls<Any>(16)
    private var size = 0
    fun push(x: T) { if (size == items.size) items = items.copyOf(size * 2); items[size++] = x }
    @Suppress("UNCHECKED_CAST")
    fun pop(): T = items[--size] as T
}
```

---

# Model Homework Answers

### Exercise 1

| Operation | Stack (bottom → top) | Returns |
| --------- | -------------------- | ------- |
| `push(4)` | 4 | — |
| `push(7)` | 4, 7 | — |
| `pop()` | 4 | 7 |
| `push(1)` | 4, 1 | — |
| `push(9)` | 4, 1, 9 | — |
| `peek()` | 4, 1, 9 | 9 |
| `pop()` | 4, 1 | 9 |
| `pop()` | 4 | 1 |

---

### Exercise 2

`[{()}](`:

| Char | Action | Stack |
| ---- | ------ | ----- |
| `[` | push | `[` |
| `{` | push | `[ {` |
| `(` | push | `[ { (` |
| `)` | pop `(` ✓ | `[ {` |
| `}` | pop `{` ✓ | `[` |
| `]` | pop `[` ✓ | empty |
| `(` | push | `(` |

End of input with `(` still open → **unbalanced**.

`{[}]`:

| Char | Action | Stack |
| ---- | ------ | ----- |
| `{` | push | `{` |
| `[` | push | `{ [` |
| `}` | pop `[` ✗ — expected `{` | — |

Mismatch → **unbalanced** (returns immediately at the third character).

---

### Exercise 3

| Token | Stack |
| ----- | ----- |
| 5 | 5 |
| 1 | 5, 1 |
| 2 | 5, 1, 2 |
| + | 5, 3 |
| 4 | 5, 3, 4 |
| * | 5, 12 |
| + | 17 |
| 3 | 17, 3 |
| - | 14 |

Result: **14**.

---

### Exercise 4

Values: index 0 = 4, 1 = 5, 2 = 2, 3 = 25, 4 = 10.

| i | Value | Popped (answer = value) | Stack of waiting indexes |
| - | ----- | ----------------------- | ------------------------ |
| 0 | 4 | — | [0] |
| 1 | 5 | 0 → 5 | [1] |
| 2 | 2 | — | [1, 2] |
| 3 | 25 | 2 → 25, 1 → 25 | [3] |
| 4 | 10 | — | [3, 4] |

Indexes 3 and 4 remain → −1. Result: **[5, 25, 25, −1, −1]**.

---

### Exercise 5

| Step | Undo stack | Redo stack |
| ---- | ---------- | ---------- |
| type A, B, C | A, B, C | — |
| undo | A, B | C |
| undo | A | C, B |
| type D | A, D | — (cleared) |

A further `redo()` returns **null** — the new edit cleared the redo history.

The `pop` bug: it decrements `size` but leaves the popped object in `items[size]`, so the array keeps it reachable and the garbage collector can't free it (a loitering reference). It also crashes with an index error on an empty stack.

```kotlin
@Suppress("UNCHECKED_CAST")
fun pop(): T? {
    if (size == 0) return null          // underflow handled
    val x = items[--size] as T
    items[size] = null                  // clear the slot so the object can be collected
    return x
}
```

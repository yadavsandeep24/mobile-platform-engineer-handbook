# Dynamic Arrays — Homework

## Exercise 1

A dynamic array starts with capacity 2 and doubles when full. Trace appending 9 elements: after each resize, give the new capacity and the number of elements copied. What is the total number of copies, and the final capacity?

## Exercise 2

A hand-written buffer grows by **+100 slots** each time it fills. Estimate the total number of element copies to append 50,000 elements, starting from capacity 100. Then estimate it for doubling from capacity 100. What does this show?

## Exercise 3

What's wrong with this code, and how would you fix it? Give its current complexity and the fixed one.

```kotlin
fun processUploads(queue: MutableList<UploadTask>) {
    while (queue.isNotEmpty()) {
        val task = queue.removeAt(0)
        task.run()
    }
}
```

## Exercise 4

This EduVerse code removes students who have left. It crashes. Explain why, and give two correct versions.

```kotlin
for (student in roster) {
    if (student.hasLeft) roster.remove(student)
}
```

## Exercise 5

Implement a minimal growable `IntList` backed by an `IntArray`, with `add(value)`, `get(index)`, and `size`. It must grow geometrically and avoid boxing.

---

# Model Homework Answers

### Exercise 1

| Append # | Before append | Action | Copies | New capacity |
| -------: | ------------- | ------ | -----: | -----------: |
| 1–2 | capacity 2 | write | 0 | 2 |
| 3 | full (2/2) | grow, copy 2 | 2 | 4 |
| 4 | room | write | 0 | 4 |
| 5 | full (4/4) | grow, copy 4 | 4 | 8 |
| 6–8 | room | write | 0 | 8 |
| 9 | full (8/8) | grow, copy 8 | 8 | 16 |

Total copies: 2 + 4 + 8 = **14**. Final size 9, capacity **16**.

---

### Exercise 2

**+100 growth:** resizes happen at sizes 100, 200, …, 49,900 — that's 499 resizes, copying 100 + 200 + … + 49,900 = 100 × (1 + 2 + … + 499) = 100 × 124,750 = **12,475,000** copies.

**Doubling from 100:** resizes at 100, 200, 400, …, 25,600 (capacity then reaches 51,200): 100 + 200 + 400 + … + 25,600 = 100 × (2⁹ − 1) = **51,100** copies.

Additive growth does about 244× more copying here, and the gap widens as n grows: additive is O(n²) total, geometric is O(n).

---

### Exercise 3

`removeAt(0)` shifts every remaining element left. With n tasks, the loop does (n − 1) + (n − 2) + … + 0 shifts: **O(n²)**.

```kotlin
fun processUploads(queue: ArrayDeque<UploadTask>) {
    while (queue.isNotEmpty()) {
        queue.removeFirst().run()     // O(1): circular array, head index moves
    }
}
```

Now **O(n)** total. (If the caller must pass a `MutableList`, iterate it in order and then call `clear()` once.)

---

### Exercise 4

Removing from the list inside a for-each loop modifies it structurally while its iterator is active. `ArrayList`'s iterator detects the change and throws `ConcurrentModificationException`; without that check, elements would shift under the iterator and some would be skipped.

```kotlin
// 1. One pass, compacts the array internally
roster.removeAll { it.hasLeft }

// 2. Explicit iterator removal
val it = roster.iterator()
while (it.hasNext()) {
    if (it.next().hasLeft) it.remove()
}
```

Version 1 is preferred: it's clearer and O(n). Version 2 is O(n²) in the worst case on an `ArrayList`, because each `remove` shifts the rest.

---

### Exercise 5

```kotlin
class IntList(initialCapacity: Int = 8) {
    private var data = IntArray(maxOf(initialCapacity, 1))
    var size = 0
        private set

    fun add(value: Int) {
        if (size == data.size) data = data.copyOf(data.size * 2)   // geometric growth
        data[size++] = value
    }

    operator fun get(index: Int): Int {
        if (index !in 0 until size) throw IndexOutOfBoundsException("Index $index, size $size")
        return data[index]
    }
}
```

`add` is amortized O(1); `get` is O(1). Values are stored as raw `Int`s in an `IntArray`, so there's no boxing — each element costs 4 bytes instead of a reference plus an `Integer` object. Note that `get` checks against `size`, not `data.size`: slots beyond `size` are spare capacity, not elements.

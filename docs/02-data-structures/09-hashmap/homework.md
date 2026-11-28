# HashMap — Homework

## Exercise 1

Insert the keys 12, 44, 13, 88, 23, 94, 11 into a chained hash map with 8 buckets using `index = key % 8`. Draw each bucket's chain. How many comparisons does `get(94)` need?

## Exercise 2

Insert the same keys (12, 44, 13, 88, 23, 94, 11) into an open-addressing table with 8 slots and linear probing. Show the final slots. How many slots does `get(11)` examine?

## Exercise 3

A map has capacity 16 and load factor 0.75. Starting empty, how many insertions trigger resizes before it holds 100 entries, and what is the final capacity?

## Exercise 4

Explain why this Kotlin code prints `null`, and fix it.

```kotlin
class Seat(val row: Int, val number: Int) {
    override fun equals(other: Any?) =
        other is Seat && other.row == row && other.number == number
}

fun main() {
    val bookings = HashMap<Seat, String>()
    bookings[Seat(3, 14)] = "Asha"
    println(bookings[Seat(3, 14)])
}
```

## Exercise 5

Implement an LRU cache in Kotlin with capacity 2, using `LinkedHashMap`. Then trace `put(A)`, `put(B)`, `get(A)`, `put(C)`. Which key is evicted?

---

# Model Homework Answers

### Exercise 1

| Key | key % 8 |
| --- | ------: |
| 12 | 4 |
| 44 | 4 |
| 13 | 5 |
| 88 | 0 |
| 23 | 7 |
| 94 | 6 |
| 11 | 3 |

```
0: 88
3: 11
4: 12 → 44
5: 13
6: 94
7: 23
```

`get(94)` goes to bucket 6 and makes **1** comparison.

---

### Exercise 2

| Key | Home slot | Placed at |
| --- | --------: | --------: |
| 12 | 4 | 4 |
| 44 | 4 (taken) | 5 |
| 13 | 5 (taken) | 6 |
| 88 | 0 | 0 |
| 23 | 7 | 7 |
| 94 | 6 (taken) → 7 (taken) → 0 (taken) | **1** |
| 11 | 3 | 3 |

Final slots: `[88, 94, ·, 11, 12, 44, 13, 23]`.

`get(11)` examines **1** slot (slot 3). Note how a single collision at slot 4 pushed 13 and then 94 away from their home slots — **primary clustering**, the weakness of linear probing. `get(94)` examines slots 6, 7, 0, 1: four slots.

---

### Exercise 3

Resizes happen when size exceeds the threshold (capacity × 0.75):

| Capacity | Threshold | Resize when adding entry |
| -------: | --------: | -----------------------: |
| 16 | 12 | 13th |
| 32 | 24 | 25th |
| 64 | 48 | 49th |
| 128 | 96 | 97th |
| 256 | 192 | — |

**Four** resizes (at the 13th, 25th, 49th, and 97th insertions); final capacity **256**. Presizing — `HashMap(134)`, since 100 / 0.75 ≈ 134, which rounds up to 256 — avoids all four.

---

### Exercise 4

`Seat` overrides `equals` but not `hashCode`, so it inherits identity-based `hashCode` from `Any`. The two `Seat(3, 14)` objects are equal but almost certainly have different hash codes, so `get` searches a different bucket and returns `null`.

Fix by making it a data class, which generates both:

```kotlin
data class Seat(val row: Int, val number: Int)
```

Or override `hashCode` consistently: `override fun hashCode() = 31 * row + number`.

---

### Exercise 5

```kotlin
class LruCache<K, V>(private val capacity: Int) :
    LinkedHashMap<K, V>(capacity, 0.75f, true) {          // true = access order
    override fun removeEldestEntry(eldest: MutableMap.MutableEntry<K, V>?): Boolean =
        size > capacity
}
```

| Operation | Order (least → most recent) |
| --------- | --------------------------- |
| `put(A)` | A |
| `put(B)` | A, B |
| `get(A)` | B, A |
| `put(C)` | A, C — **B evicted** |

`get(A)` moved A to the most recent end, so B became the least recently used and was evicted when C pushed the size over 2.

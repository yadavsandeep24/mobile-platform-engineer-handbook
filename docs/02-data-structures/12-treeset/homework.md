# TreeSet — Homework

## Exercise 1

Add 50, 20, 80, 20, 60, 10, 90 to an empty `TreeSet<Int>`. Write the set in iteration order, then give `first()`, `last()`, `floor(55)`, `ceiling(55)`, `lower(20)`, `higher(90)`, and `headSet(60)`.

## Exercise 2

A tutor has bookings [9:00, 10:00), [10:30, 11:00), and [13:00, 14:00). For each request, decide whether it can be booked, showing the floor and ceiling you check: (a) [10:00, 10:30), (b) [10:45, 11:15), (c) [8:00, 9:30), (d) [11:00, 13:00).

## Exercise 3

Using `TreeSet` with `compareBy { it.score }`, a developer adds four quiz results: (Asha, 80), (Ravi, 90), (Meera, 80), (Dev, 70). What does the set contain, and why? Fix the comparator.

## Exercise 4

Write a Kotlin function `keepTop(scores: Sequence<Int>, k: Int): List<Int>` that returns the k largest **distinct** scores in descending order using a `TreeSet`. What are its time and space complexities?

## Exercise 5

A reminder set contains times 9:00, 9:15, 9:30, 10:00, and 11:00. At 9:40, the app calls `headSet(9:40, inclusive = true).clear()`. What remains, which reminder should the next OS alarm be scheduled for, and what is the cost of the clear?

---

# Model Homework Answers

### Exercise 1

Iteration order: **[10, 20, 50, 60, 80, 90]** (the second 20 is ignored).

| Query | Result |
| ----- | ------ |
| `first()` | 10 |
| `last()` | 90 |
| `floor(55)` | 50 |
| `ceiling(55)` | 60 |
| `lower(20)` | 10 |
| `higher(90)` | null |
| `headSet(60)` | [10, 20, 50] (exclusive by default) |

---

### Exercise 2

| Request | Floor (start ≤ s) | Ceiling (start ≥ s) | Result |
| ------- | ----------------- | ------------------- | ------ |
| (a) [10:00, 10:30) | [9:00, 10:00) ends 10:00 ≤ 10:00 ✓ | [10:30, 11:00) starts 10:30 ≥ 10:30 ✓ | **Book** |
| (b) [10:45, 11:15) | [10:30, 11:00) ends 11:00 > 10:45 ✗ | — | **Reject** |
| (c) [8:00, 9:30) | none | [9:00, 10:00) starts 9:00 < 9:30 ✗ | **Reject** |
| (d) [11:00, 13:00) | [10:30, 11:00) ends 11:00 ≤ 11:00 ✓ | [13:00, 14:00) starts 13:00 ≥ 13:00 ✓ | **Book** |

Half-open intervals let back-to-back bookings (a) and (d) fit exactly.

---

### Exercise 3

The comparator treats Asha and Meera as the same element because both scored 80, so Meera's result is silently not added. The set contains **(Dev, 70), (Asha, 80), (Ravi, 90)** — three results instead of four.

```kotlin
val results = TreeSet(compareBy<Result>({ it.score }, { it.name }))
```

Now ties are broken by name, and all four results are kept: Dev 70, Asha 80, Meera 80, Ravi 90.

---

### Exercise 4

```kotlin
import java.util.TreeSet

fun keepTop(scores: Sequence<Int>, k: Int): List<Int> {
    val top = TreeSet<Int>()
    for (s in scores) {
        top.add(s)                         // duplicates ignored
        if (top.size > k) top.pollFirst()  // drop the smallest
    }
    return top.descendingSet().toList()
}

// keepTop(sequenceOf(70, 95, 80, 95, 60, 88), 3) → [95, 88, 80]
```

Time: O(n log k) for n scores, since the set never exceeds k + 1 elements. Space: O(k).

---

### Exercise 5

`headSet(9:40, true)` covers 9:00, 9:15, and 9:30; clearing it removes them. Remaining: **10:00, 11:00**. The next OS alarm should be scheduled for **10:00** (`first()`).

Cost: O(log n) to locate the range boundary plus O(log n) per removed element in a red-black tree — O(k log n) for k removed elements, which is small here. Creating the view itself is O(1).

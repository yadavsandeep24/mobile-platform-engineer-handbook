# TreeMap — Homework

## Exercise 1

Insert the keys 50, 30, 70, 20, 40, 60, 80, 35 into an empty (unbalanced) binary search tree. Draw the tree, give its height, and list the keys in in-order traversal.

## Exercise 2

Using the tree from Exercise 1, find `floorKey(45)`, `ceilingKey(45)`, `floorKey(15)`, and `higherKey(80)`. List the nodes visited for `floorKey(45)`.

## Exercise 3

Insert 10, 20, 30, 40, 50 into an unbalanced BST. What is the height? Then show how a balanced tree containing the same keys could look, and its height. How many comparisons does a search for 50 need in each?

## Exercise 4

A developer stores payments in a `TreeMap<Payment, String>` with `compareBy { it.amount }`. Two different payments of ₹500 are added. What happens, and how do you fix it?

## Exercise 5

EduVerse's grading table maps minimum scores to grades: 0 → F, 40 → D, 55 → C, 70 → B, 85 → A. Write a Kotlin function using `TreeMap` that returns the grade for a score, and give the grades for 39, 40, 84, and 100.

---

# Model Homework Answers

### Exercise 1

```
            50
          /    \
        30      70
       /  \    /  \
     20   40  60   80
          /
        35
```

Height: **4** levels (50 → 30 → 40 → 35). In-order traversal: **20, 30, 35, 40, 50, 60, 70, 80** — sorted, as the BST property guarantees.

---

### Exercise 2

| Query | Answer |
| ----- | ------ |
| `floorKey(45)` | 40 |
| `ceilingKey(45)` | 50 |
| `floorKey(15)` | null (no key ≤ 15) |
| `higherKey(80)` | null (no key > 80) |

`floorKey(45)` visits: 50 (> 45, go left) → 30 (≤ 45, candidate 30, go right) → 40 (≤ 45, candidate 40, go right) → null. Answer: 40. (35 is never visited: it's in 40's left subtree, and anything there is smaller than 40.)

---

### Exercise 3

Unbalanced: 10 → 20 → 30 → 40 → 50, each a right child. Height **5**; searching for 50 takes **5** comparisons.

Balanced:

```
        30
       /  \
     20    40
    /        \
  10          50
```

Height **3**; searching for 50 takes **3** comparisons (30, 40, 50). With a million sorted keys, the difference is a million steps versus about 20.

---

### Exercise 4

The comparator treats any two payments with equal amounts as the **same key** (`compare == 0`), so the second `put` replaces the first payment's value, and the map ends up with one entry — a silently lost payment.

Fix by breaking ties on a unique field:

```kotlin
val byAmount = TreeMap<Payment, String>(compareBy<Payment>({ it.amount }, { it.id }))
```

Now payments are ordered by amount, then by ID, and distinct payments never compare as equal.

---

### Exercise 5

```kotlin
import java.util.TreeMap

val grades = TreeMap(mapOf(0 to "F", 40 to "D", 55 to "C", 70 to "B", 85 to "A"))

fun gradeFor(score: Int): String =
    grades.floorEntry(score)?.value ?: throw IllegalArgumentException("score < 0")
```

| Score | Floor key | Grade |
| ----: | --------: | ----- |
| 39 | 0 | F |
| 40 | 40 | D |
| 84 | 70 | B |
| 100 | 85 | A |

Boundary scores (40) map to their own band because floor includes equality.

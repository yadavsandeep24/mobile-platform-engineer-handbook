# HashSet — Homework

## Exercise 1

Given `A = {1, 3, 5, 7, 9}` and `B = {3, 6, 9, 12}`, compute A ∪ B, A ∩ B, A − B, B − A, and the symmetric difference. Is `{3, 9}` a subset of both?

## Exercise 2

This Kotlin function finds orders that haven't been refunded. Give its time complexity for 20,000 orders and 5,000 refunds, and rewrite it to be linear.

```kotlin
fun notRefunded(orders: List<String>, refunds: List<String>): List<String> =
    orders.filter { it !in refunds }
```

## Exercise 3

Write a function that returns the first ID that appears twice in a stream of payment IDs, or null if none repeats. Trace it on `["p4", "p9", "p2", "p9", "p4"]`.

## Exercise 4

A bitset stores exam seat numbers 0–63 in a single `Long`. Seats 2, 5, and 6 are taken. Write the bit operations to check whether seat 5 is taken, to take seat 10, and to free seat 2. What is the value of the `Long` after these changes?

## Exercise 5

EduVerse wants a Bloom filter for 500,000 seen-question IDs with a false-positive rate of 1%. Calculate the number of bits, the size in kilobytes, and the optimal number of hash functions. What does a false positive mean for a student, and is it acceptable here?

---

# Model Homework Answers

### Exercise 1

| Expression | Result |
| ---------- | ------ |
| A ∪ B | {1, 3, 5, 6, 7, 9, 12} |
| A ∩ B | {3, 9} |
| A − B | {1, 5, 7} |
| B − A | {6, 12} |
| Symmetric difference | {1, 5, 6, 7, 12} |

`{3, 9}` is a subset of both A and B — it's exactly their intersection.

---

### Exercise 2

`it !in refunds` scans the refunds list for every order: up to 20,000 × 5,000 = 100 million comparisons — O(n × m).

```kotlin
fun notRefunded(orders: List<String>, refunds: List<String>): List<String> {
    val refunded = refunds.toHashSet()          // O(m)
    return orders.filter { it !in refunded }    // O(n), O(1) per check
}
```

Now it's about 25,000 operations — O(n + m).

---

### Exercise 3

```kotlin
fun firstRepeat(ids: List<String>): String? {
    val seen = HashSet<String>()
    for (id in ids) {
        if (!seen.add(id)) return id
    }
    return null
}
```

| Step | id | `seen.add` | seen |
| ---- | -- | ---------- | ---- |
| 1 | p4 | true | {p4} |
| 2 | p9 | true | {p4, p9} |
| 3 | p2 | true | {p4, p9, p2} |
| 4 | p9 | **false** | → return **p9** |

O(n) time and O(n) space. Note that the answer is p9, not p4: p9's second appearance comes first.

---

### Exercise 4

Seats 2, 5, 6 → bits 2, 5, 6 set: `0b1100100` = 100.

```kotlin
var seats = (1L shl 2) or (1L shl 5) or (1L shl 6)   // 100
val taken5 = (seats and (1L shl 5)) != 0L            // true
seats = seats or (1L shl 10)                         // take seat 10 → 1124
seats = seats and (1L shl 2).inv()                   // free seat 2  → 1120
```

Final value: bits 5, 6, and 10 → 32 + 64 + 1024 = **1120**.

---

### Exercise 5

m = −n · ln p / (ln 2)² = 500,000 × 4.605 / 0.4805 ≈ **4.79 million bits**, which is about **599 KB** (4,792,529 / 8 ≈ 599,066 bytes). Optimal k = (m / n) · ln 2 ≈ 9.585 × 0.693 ≈ 6.6 → **7 hash functions**.

A false positive means the filter says a question was seen when it wasn't, so the tutor skips a question the student never saw — about 1 in 100 unseen questions. That costs nothing important: there are plenty of other questions, and no false negatives means the student never gets a repeat. It's acceptable here, unlike in a payment blocklist where every "maybe" must be confirmed.

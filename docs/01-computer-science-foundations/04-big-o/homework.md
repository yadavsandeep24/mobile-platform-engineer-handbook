# Big O — Homework

## Exercise 1

Give the Big O time complexity of each function, and explain why.

```kotlin
fun a(xs: IntArray): Int { var m = xs[0]; for (x in xs) if (x > m) m = x; return m }

fun b(xs: IntArray): Int { var c = 0; for (i in xs.indices) for (j in xs.indices) if (xs[i] == xs[j]) c++; return c }

fun c(n: Int): Int { var i = n; var steps = 0; while (i > 1) { i /= 2; steps++ }; return steps }

fun d(xs: IntArray, ys: IntArray): Int { var s = 0; for (x in xs) s += x; for (y in ys) s += y; return s }
```

## Exercise 2

Simplify each expression to Big O:

1. 7n + 300
2. 2n² + 100n log n + 5
3. n³ / 1000 + n²
4. 4 log n + 12
5. 3ⁿ + n⁵

## Exercise 3

An O(n²) report takes 2 seconds for 10,000 students. Roughly how long will it take for 40,000 students? How long would an O(n log n) report take at 40,000 if it took 2 seconds at 10,000?

## Exercise 4

The following PayFlow code finds payments whose merchant is on a blocklist. Give its complexity, then rewrite it to be faster.

```kotlin
fun blocked(payments: List<Payment>, blocklist: List<String>): List<Payment> =
    payments.filter { p -> blocklist.any { it == p.merchantId } }
```

## Exercise 5

An EduVerse screen builds a list of quiz results by inserting each new result at the front:

```kotlin
val results = ArrayList<Result>()
for (r in incoming) results.add(0, r)
```

What is the total complexity for n results? Propose two better approaches.

---

# Model Homework Answers

### Exercise 1

* **a — O(n).** One pass, constant work per element.
* **b — O(n²).** Two nested loops, each over all n elements: n × n comparisons.
* **c — O(log n).** `i` halves every iteration, so the loop runs about log₂ n times.
* **d — O(n + m).** Two separate loops over two different inputs; they add, and both variables are kept.

---

### Exercise 2

1. **O(n)**
2. **O(n²)** — n² grows faster than n log n.
3. **O(n³)** — the 1/1000 is a constant factor.
4. **O(log n)**
5. **O(3ⁿ)** — any exponential with base > 1 outgrows any polynomial.

---

### Exercise 3

* **O(n²):** n grows 4×, so time grows about 4² = 16×: **≈ 32 seconds**.
* **O(n log n):** the ratio is (40,000 × log 40,000) ÷ (10,000 × log 10,000) = 4 × (15.3 ÷ 13.3) ≈ 4.6×, so **≈ 9 seconds**.

The quadratic report goes from tolerable to unacceptable; the linearithmic one barely changes character.

---

### Exercise 4

`blocklist.any { ... }` scans the blocklist for every payment: **O(n × m)** for n payments and m blocked merchants.

```kotlin
fun blocked(payments: List<Payment>, blocklist: List<String>): List<Payment> {
    val blockedIds = blocklist.toHashSet()           // O(m)
    return payments.filter { it.merchantId in blockedIds }  // O(n), O(1) average per lookup
}
```

Total: **O(n + m)** average time, O(m) extra memory.

---

### Exercise 5

`add(0, r)` shifts every existing element right by one. The i-th insertion moves i elements, so the total is 0 + 1 + … + (n − 1) = n(n − 1)/2 → **O(n²)**.

Better approaches:

1. **Append, then reverse once:** `results.add(r)` for each (amortized O(1)), then `results.reverse()` (O(n)). Total O(n).
2. **Use a deque:** `ArrayDeque<Result>` supports `addFirst` in amortized O(1). Total O(n).

(Or, if the UI just needs newest-first, keep appending and display the list in reverse order — no reordering at all.)

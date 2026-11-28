# Sorting — Homework

## Exercise 1

Trace insertion sort on `[5, 2, 4, 6, 1, 3]`. After inserting each element, show the array, the number of comparisons and the number of shifts. What are the totals, and how do they compare with n²/4?

## Exercise 2

Is this selection sort stable? Prove your answer with a three-element example of EduVerse students `(score, name)`.

```kotlin
fun selectionSort(a: MutableList<Pair<Int, String>>) {
    for (i in a.indices) {
        var min = i
        for (j in i + 1 until a.size) if (a[j].first < a[min].first) min = j
        val t = a[i]; a[i] = a[min]; a[min] = t
    }
}
```

## Exercise 3

A PayFlow developer writes this comparator for amounts stored as `Long` paise. Find the bug, give a pair of amounts that sorts in the wrong order, and fix it.

```kotlin
val byAmount = Comparator<Txn> { a, b -> (a.amountPaise - b.amountPaise).toInt() }
```

## Exercise 4

A hand-written quicksort always picks the **last** element as the pivot (Lomuto partition). How many comparisons does it make on an already-sorted array of 1,000 items, and how deep does the recursion go? What would you change?

## Exercise 5

EduVerse sorts quiz results (scores 0–10) with counting sort. Sort `Asha 7, Ben 3, Chen 7, Dev 10, Esha 3, Farah 0` step by step: counts, starting positions, output. Is the result stable? What is the complexity for a million students with scores 0–100?

---

# Model Homework Answers

### Exercise 1

| Insert | Array after | Comparisons | Shifts |
| -----: | ----------- | ----------: | -----: |
| 2 | `[2, 5, 4, 6, 1, 3]` | 1 | 1 |
| 4 | `[2, 4, 5, 6, 1, 3]` | 2 | 1 |
| 6 | `[2, 4, 5, 6, 1, 3]` | 1 | 0 |
| 1 | `[1, 2, 4, 5, 6, 3]` | 4 | 4 |
| 3 | `[1, 2, 3, 4, 5, 6]` | 4 | 3 |

Totals: **12 comparisons, 9 shifts**. n²/4 = 9, so this input is close to the average case. The number of shifts equals the number of **inversions** (pairs that are out of order), which is why insertion sort is fast on nearly sorted data and slow on random data.

---

### Exercise 2

**Not stable.** The long-distance swap can jump an element over an equal one.

Input: `(2, "Asha"), (2, "Ben"), (1, "Chen")`.

* `i = 0`: the minimum is `(1, "Chen")` at index 2. Swap indexes 0 and 2 → `(1, "Chen"), (2, "Ben"), (2, "Asha")`.
* `i = 1`: `(2, "Ben")` is already the minimum of the rest (Asha isn't strictly smaller).

Result: `Chen, Ben, Asha`. Asha was before Ben in the input, and is now after Ben, even though their scores are equal. To make it stable, shift the elements between `i` and `min` right by one and place the minimum at `i` (like insertion sort) instead of swapping, or use a stable algorithm.

---

### Exercise 3

`a.amountPaise - b.amountPaise` is a `Long`. `.toInt()` keeps only the low 32 bits, so any difference outside about ±2.1 billion paise (about ₹2.1 crore) can change sign.

Example: ₹3 crore (`3_000_000_000` paise) versus ₹0. The difference is 3,000,000,000, and `.toInt()` gives **−1,294,967,296**, so the comparator says ₹3 crore comes *before* ₹0.

Fix: never subtract in comparators.

```kotlin
val byAmount = compareBy<Txn> { it.amountPaise }
// or: Comparator { a, b -> a.amountPaise.compareTo(b.amountPaise) }
```

Even a pure `Int` subtraction overflows for values near `Int.MIN_VALUE` and `Int.MAX_VALUE`.

---

### Exercise 4

On sorted input, the last element is always the largest, so each partition puts every other element on its left and nothing on its right. The partition of k elements makes k − 1 comparisons:

999 + 998 + … + 1 = 1,000 × 999 / 2 = **499,500 comparisons**, with recursion **999 levels deep**.

A run on random input took about 10,800 comparisons with a depth of 18. The fixes:

* Choose the pivot at random, or as the median of the first, middle and last elements.
* Recurse into the smaller side and loop over the larger one, which bounds the stack at O(log n).
* Switch to heap sort if the depth exceeds about 2 log₂ n (introsort).
* Or, in production, simply call the platform's sort.

At 999 levels, a recursive implementation is also at risk of a stack overflow on a thread with a small stack ([Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md)).

---

### Exercise 5

**Counts** (only non-zero shown): score 0 → 1, score 3 → 2, score 7 → 2, score 10 → 1.

**Starting positions** (running total of counts before each score): 0 → 0, 3 → 1, 7 → 3, 10 → 5.

**Placement**, walking the input in order and advancing each score's position after use:

| Student | Score | Position | Next position for that score |
| ------- | ----: | -------: | ---------------------------: |
| Asha | 7 | 3 | 4 |
| Ben | 3 | 1 | 2 |
| Chen | 7 | 4 | 5 |
| Dev | 10 | 5 | 6 |
| Esha | 3 | 2 | 3 |
| Farah | 0 | 0 | 1 |

Output: **Farah 0, Ben 3, Esha 3, Asha 7, Chen 7, Dev 10**.

It's **stable**: Ben stays before Esha and Asha before Chen, because the input is walked in order and each score's slots are filled left to right.

For a million students with scores 0–100: O(n + k) = about 1,000,000 + 101 steps, with O(n + k) extra space for the output and counts. A comparison sort would need about n log₂ n ≈ 20 million comparisons. If you only need a summary (how many students got each score), the counts alone are the answer: O(n) time and O(k) space.

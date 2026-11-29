# Binary Search — Homework

## Exercise 1

PayFlow's fraud service stores sorted risk scores: `[5, 10, 25, 25, 25, 40, 60]`. Using the half-open template (`lo = 0`, `hi = n`, `while lo < hi`, `mid = (lo + hi) / 2`), trace **lower bound** and **upper bound** for 25. Give `lo`, `hi`, `mid` and `a[mid]` at each step, both results, and the number of 25s.

## Exercise 2

This function is meant to return the first index with `a[i] >= x`. Find the bugs, show an input where it fails, and fix it.

```kotlin
fun firstAtLeast(a: IntArray, x: Int): Int {
    var lo = 0
    var hi = a.size - 1
    while (lo <= hi) {
        val mid = (lo + hi) / 2
        if (a[mid] < x) lo = mid + 1 else hi = mid
    }
    return lo
}
```

## Exercise 3

PayFlow must send five payout batches **in order**, with sizes (in thousands of rupees) `[7, 2, 5, 10, 8]`, within **2 days**. Each day it can send consecutive batches up to a daily limit. What's the smallest daily limit that works? Solve it with binary search on the answer: give the search range, the probes, and the complexity.

## Exercise 4

EduVerse keeps the last few attendance sync timestamps in a ring buffer. After wrapping, the array is `[50, 60, 70, 10, 20, 30, 40]`: sorted, then rotated. Find the index of the **oldest** timestamp in O(log n), and trace your search.

## Exercise 5

PayFlow's transaction list holds sorted timestamps `[100, 105, 110, 110, 120, 130, 150]`. Write `countInRange(ts, from, to)` returning the number of timestamps `t` with `from <= t < to`, in O(log n). What does it return for `from = 110`, `to = 130`?

---

# Model Homework Answers

### Exercise 1

**Lower bound of 25** (move `lo` right while `a[mid] < 25`):

| Step | lo | hi | mid | a[mid] | Action |
| ---: | -: | -: | --: | -----: | ------ |
| 1 | 0 | 7 | 3 | 25 | not < 25 → `hi = 3` |
| 2 | 0 | 3 | 1 | 10 | < 25 → `lo = 2` |
| 3 | 2 | 3 | 2 | 25 | not < 25 → `hi = 2` |

Result: **2**.

**Upper bound of 25** (move `lo` right while `a[mid] <= 25`):

| Step | lo | hi | mid | a[mid] | Action |
| ---: | -: | -: | --: | -----: | ------ |
| 1 | 0 | 7 | 3 | 25 | ≤ 25 → `lo = 4` |
| 2 | 4 | 7 | 5 | 40 | > 25 → `hi = 5` |
| 3 | 4 | 5 | 4 | 25 | ≤ 25 → `lo = 5` |

Result: **5**. The 25s occupy indexes 2 until 5, so there are 5 − 2 = **3** of them. Each search took 3 probes, and would still take about log₂ n probes however many duplicates there were.

---

### Exercise 2

Two real bugs and one latent one:

1. **Mixed templates → infinite loop.** It uses the closed-window condition `lo <= hi` with the half-open update `hi = mid`. When `lo == hi` and `a[mid] >= x`, `hi = mid` doesn't change anything, so the loop never ends. For `a = [1, 3, 5]`, `x = 3`, the window narrows to `lo = hi = 1` and stays there forever. (For `x = 9`, it happens to terminate, which is why such bugs survive casual testing.)
2. **Wrong starting `hi`.** With `hi = a.size - 1`, the answer "past the end" (`a.size`, when every element is less than `x`) can only be reached by accident.
3. **Minor:** `(lo + hi) / 2` can overflow for huge arrays.

Fixed, using the half-open template consistently:

```kotlin
fun firstAtLeast(a: IntArray, x: Int): Int {
    var lo = 0
    var hi = a.size                 // half-open: lo until hi
    while (lo < hi) {
        val mid = (lo + hi) ushr 1
        if (a[mid] < x) lo = mid + 1 else hi = mid
    }
    return lo                       // a.size if every element is less than x
}
```

---

### Exercise 3

**Monotonic test:** "Can all batches be sent in at most 2 days with a daily limit `c`?" If a limit works, any bigger limit also works, so the test is false…false true…true.

**Range:** the limit must be at least the largest batch (10), or that batch can never be sent, and the sum (32) always works in one day. Search `10..32`.

**Checking a limit** is a greedy pass: fill each day with batches in order until the next one doesn't fit.

| Probe | lo | hi | mid | Days needed | Fits in 2? |
| ----: | -: | -: | --: | ----------: | ---------- |
| 1 | 10 | 32 | 21 | 2 (7+2+5 / 10+8) | yes → `hi = 21` |
| 2 | 10 | 21 | 15 | 3 (7+2+5 / 10 / 8) | no → `lo = 16` |
| 3 | 16 | 21 | 18 | 2 (7+2+5 / 10+8) | yes → `hi = 18` |
| 4 | 16 | 18 | 17 | 3 (7+2+5 / 10 / 8) | no → `lo = 18` |

Answer: **18** (thousand rupees). Each check is O(n) over n batches, and the search makes O(log S) checks over the range S = sum − max, so the total is **O(n log S)**.

---

### Exercise 4

The oldest timestamp is the minimum, at the wrap point. Compare `a[mid]` with `a[hi]`: if `a[mid] > a[hi]`, the wrap is to the right of `mid`; otherwise it's at `mid` or to its left.

```kotlin
fun oldestIndex(a: LongArray): Int {
    var lo = 0
    var hi = a.lastIndex
    while (lo < hi) {
        val mid = (lo + hi) ushr 1
        if (a[mid] > a[hi]) lo = mid + 1 else hi = mid
    }
    return lo
}
```

| Step | lo | hi | mid | a[mid] | a[hi] | Action |
| ---: | -: | -: | --: | -----: | ----: | ------ |
| 1 | 0 | 6 | 3 | 10 | 40 | 10 ≤ 40 → `hi = 3` |
| 2 | 0 | 3 | 1 | 60 | 10 | 60 > 10 → `lo = 2` |
| 3 | 2 | 3 | 2 | 70 | 10 | 70 > 10 → `lo = 3` |

Result: **index 3** (timestamp 10), in O(log n). It also works on an unrotated array (returns 0). With duplicate timestamps, `a[mid] == a[hi]` gives no information and needs `hi--`, which makes the worst case O(n).

---

### Exercise 5

The timestamps in `[from, to)` are exactly those from `lowerBound(from)` up to (not including) `lowerBound(to)`:

```kotlin
fun lowerBound(a: LongArray, x: Long): Int {
    var lo = 0
    var hi = a.size
    while (lo < hi) {
        val mid = (lo + hi) ushr 1
        if (a[mid] < x) lo = mid + 1 else hi = mid
    }
    return lo
}

fun countInRange(ts: LongArray, from: Long, to: Long): Int =
    if (to <= from) 0 else lowerBound(ts, to) - lowerBound(ts, from)
```

For `from = 110`, `to = 130`: `lowerBound(110) = 2` and `lowerBound(130) = 5`, so the count is **3** (110, 110, 120). Two binary searches: **O(log n)** time, O(1) space, independent of how many timestamps fall in the range.

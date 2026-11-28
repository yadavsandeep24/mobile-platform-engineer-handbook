# Coding Interviews — Homework

## Exercise 1

Run steps 1–3 of the framework (clarify, examples, brute force) on this problem, writing down at least four clarifying questions with plausible answers:

> *EduVerse stores attendance as a list of student IDs, one entry per check-in. Return the first student ID that appears exactly once.*

## Exercise 2

For each constraint, give a target complexity and one technique that could reach it:

1. n ≤ 15 tasks; find the order of tasks that minimizes total cost.
2. n ≤ 2,000 courses; count pairs of courses with clashing times.
3. n ≤ 10⁶ payments; find the merchant with the highest total.
4. A sorted array of up to 10⁹ card BIN ranges (conceptually); find the range for a card.

## Exercise 3

PayFlow keeps card BIN range starts in a sorted `IntArray`. This function should return the index of the first element that is `>= target`, or `sorted.size` if there is none. Find the bug, give an input that exposes it, and fix it.

```kotlin
fun firstAtLeast(sorted: IntArray, target: Int): Int {
    var lo = 0
    var hi = sorted.size - 1
    while (lo < hi) {
        val mid = (lo + hi) / 2
        if (sorted[mid] < target) lo = mid + 1 else hi = mid
    }
    return lo
}
```

## Exercise 4

Write a function, in Kotlin or Dart, that merges overlapping watched-time intervals for an EduVerse video — for example `[0, 30], [20, 50], [70, 90]` becomes `[0, 50], [70, 90]` — and returns the total seconds watched. State its time and space complexity.

## Exercise 5

Record yourself (audio is enough) solving a medium problem in 45 minutes while talking aloud. Then score yourself on the four rubric dimensions from [§9](./README.md#9-scoring-rubric), using 1–4 for each, and write the single habit you'll change next time. Describe what a model self-review looks like.

---

# Model Homework Answers

### Exercise 1

Clarifying questions (with plausible answers):

* How large can the list be? → *Up to about 100,000 check-ins.*
* Are IDs strings or numbers? → *Strings.*
* What if no ID appears exactly once? → *Return null.*
* "First" by what order? → *By position in the list.*
* Can the list be empty? → *Yes; return null.*

Examples:

```
["s1", "s2", "s1", "s3", "s2"] → "s3"
["s1", "s1"]                   → null
[]                             → null
```

Brute force: for each position i, count how many times `ids[i]` appears in the whole list; return the first with count 1. That's n scans of n items → **O(n²)** time, O(1) extra space. The optimization (step 4) would be one pass to count with a `HashMap`, then a second pass to find the first ID with count 1 — O(n) time, O(u) space.

---

### Exercise 2

1. **n ≤ 15 → exponential, but not factorial.** Trying every order is 15! ≈ 1.3 × 10¹² — too many — so use dynamic programming over subsets (bitmask DP), about 2¹⁵ × 15 ≈ 500,000 states.
2. **n ≤ 2,000 → O(n²) is acceptable** (about 4 million pair checks). Comparing every pair works; sorting by start and sweeping is better but not required.
3. **n ≤ 10⁶ → O(n).** One pass summing into a `HashMap<merchantId, Long>`, then one pass over the map for the maximum.
4. **Huge, sorted → O(log n).** Binary search on range starts: about 30 comparisons for 10⁹ entries.

---

### Exercise 3

The bug: `hi` starts at `sorted.size - 1`, so the search can never return `sorted.size`. When every element is smaller than the target, it returns the last index instead of "none".

```
firstAtLeast(intArrayOf(10, 20, 30), 35)  → returns 2, expected 3
```

The fix is to search the half-open range `[0, size)`:

```kotlin
/** Index of the first element >= [target] in [sorted], or sorted.size if none. O(log n). */
fun firstAtLeast(sorted: IntArray, target: Int): Int {
    var lo = 0
    var hi = sorted.size              // half-open: hi is one past the last candidate
    while (lo < hi) {
        val mid = lo + (hi - lo) / 2  // avoids overflow of lo + hi on huge arrays
        if (sorted[mid] < target) lo = mid + 1 else hi = mid
    }
    return lo
}
```

Checks worth saying aloud: the empty array returns 0 (= size, correct); `target` smaller than everything returns 0; the loop always shrinks `[lo, hi)`, so it terminates. Binary search bugs almost always hide in the boundaries, which is why tracing "target above every element" is a standard edge case. See [Arrays](../../02-data-structures/01-arrays/README.md#7-time-complexity).

---

### Exercise 4

```kotlin
/** Total seconds covered by [intervals], counting overlaps once. O(n log n) time, O(n) space. */
fun totalWatched(intervals: List<IntRange>): Int {
    if (intervals.isEmpty()) return 0
    val sorted = intervals.sortedBy { it.first }
    var total = 0
    var start = sorted.first().first
    var end = sorted.first().last
    for (r in sorted.drop(1)) {
        if (r.first <= end) {
            end = maxOf(end, r.last)          // overlaps: extend the current block
        } else {
            total += end - start              // gap: close the block
            start = r.first
            end = r.last
        }
    }
    return total + (end - start)
}

// totalWatched(listOf(0..30, 20..50, 70..90)) == 50 + 20 == 70
```

Sorting is **O(n log n)**; the sweep is O(n). `sortedBy` and `drop` create new lists, so extra space is **O(n)**. Clarify in the round whether `[0, 30]` and `[30, 40]` should merge (here they do, because `30 <= 30`) and whether intervals are inclusive.

---

### Exercise 5

A model self-review is short, specific and evidence-based:

| Dimension | Score | Evidence |
| --------- | ----: | -------- |
| Problem solving | 3 | Found the brute force fast; needed 6 minutes of silence to see the HashMap idea |
| Coding | 3 | Clean helper functions; one off-by-one in the loop bound |
| Verification | 2 | Traced only the happy path; the interviewer would have found the empty-input crash |
| Communication | 2 | Went quiet for long stretches while thinking |

**Habit to change:** when stuck, narrate what I'm considering every 30–60 seconds ("I'm wondering whether sorting helps…"), and always trace one edge case before saying "done".

The value is in the evidence column: "communication 2" is useless without the "long silences" note that tells you what to practise.

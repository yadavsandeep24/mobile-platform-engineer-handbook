# Space Complexity — Homework

## Exercise 1

Give the **auxiliary** space complexity of each function, and explain why.

```kotlin
fun a(xs: IntArray): Int { var best = Int.MIN_VALUE; for (x in xs) best = maxOf(best, x); return best }

fun b(xs: IntArray): IntArray = xs.sortedArray()

fun c(n: Int): Int = if (n <= 1) n else c(n - 1) + 1

fun d(xs: List<String>): Int = xs.toSet().size

fun e(xs: IntArray) { var i = 0; var j = xs.lastIndex; while (i < j) { val t = xs[i]; xs[i] = xs[j]; xs[j] = t; i++; j-- } }
```

## Exercise 2

EduVerse keeps 2,000,000 quiz scores in memory. Estimate the memory for each representation, using the approximate sizes from this chapter: `IntArray`, `ArrayList<Int>`, and `HashSet<Int>` (assume about 48 bytes per element for the set, everything included). Which would you choose, and why?

## Exercise 3

This code counts failed transactions in a log file that can be hundreds of megabytes. What is its space complexity, and what goes wrong on a phone? Rewrite it to use O(1) auxiliary space.

```kotlin
fun countFailed(file: File): Int =
    file.readLines().filter { it.contains(",FAILED,") }.size
```

## Exercise 4

Design a compact representation for which of 200,000 students submitted each of 52 weekly assignments in a year. Estimate its memory, compare it with `List<List<Boolean>>`, and show how to check and set one value.

## Exercise 5

An on-device model has 24 layers, 4 KV heads, head size 128, and stores its KV cache in 16-bit values. How much KV cache memory does it need for a 2,048-token context, and for an 8,192-token context? What could you do if the 8,192-token version doesn't fit?

---

# Model Homework Answers

### Exercise 1

* **a — O(1).** One variable, regardless of array length.
* **b — O(n).** `sortedArray()` returns a sorted copy of the whole array.
* **c — O(n).** No objects, but n nested calls means n stack frames alive at the deepest point.
* **d — O(n).** `toSet()` builds a set that can hold every distinct string — up to n entries.
* **e — O(1).** Reverses in place with two indexes and one temporary.

---

### Exercise 2

* `IntArray`: 2,000,000 × 4 bytes ≈ **8 MB**.
* `ArrayList<Int>`: 2,000,000 × (4-byte reference + ~16-byte `Integer`) ≈ **40 MB**.
* `HashSet<Int>`: 2,000,000 × ~48 bytes ≈ **96 MB** — and it can't even keep duplicate scores.

Choose **`IntArray`** (or a `FloatArray` if scores have decimals): it's 5× smaller than the boxed list and 12× smaller than the set, and it's also faster to iterate. A set only makes sense if the task is about distinct values, and it doesn't preserve order or duplicates.

---

### Exercise 3

`readLines()` loads the entire file into a list of strings — O(n) in file size — and `filter` builds a second list of matching lines. For a file of hundreds of megabytes, that's likely an `OutOfMemoryError`.

```kotlin
fun countFailed(file: File): Int =
    file.useLines { lines -> lines.count { it.contains(",FAILED,") } }
```

`useLines` streams the file lazily and closes it afterwards; `count` keeps only a counter. Auxiliary space is **O(1)** in the number of lines (plus the current line and a read buffer). Time is still O(n).

---

### Exercise 4

Use one bit per student per assignment. 52 assignments fit in a single `Long` (64 bits), so store one `Long` per student in a `LongArray`:

```kotlin
class Submissions(students: Int) {
    private val bits = LongArray(students)           // 52 of each Long's 64 bits are used

    fun submit(student: Int, week: Int) { bits[student] = bits[student] or (1L shl week) }
    fun submitted(student: Int, week: Int): Boolean = bits[student] and (1L shl week) != 0L
    fun count(student: Int): Int = bits[student].countOneBits()
}
```

* Memory: 200,000 × 8 bytes ≈ **1.6 MB**.
* `List<List<Boolean>>`: 200,000 × 52 references × 4 bytes ≈ 41.6 MB, plus 200,000 inner list objects and their arrays — **around 45 MB or more**.

The bitset is roughly 25–30× smaller, and counting a student's submissions is a single `countOneBits()` call.

---

### Exercise 5

KV cache bytes = 2 × layers × KV heads × head size × tokens × bytes per value
= 2 × 24 × 4 × 128 × tokens × 2 = **49,152 bytes per token**.

* 2,048 tokens: 49,152 × 2,048 = 100,663,296 bytes ≈ **96 MB**.
* 8,192 tokens: 49,152 × 8,192 = 402,653,184 bytes ≈ **384 MB**.

If 384 MB doesn't fit (alongside the weights): cap the context at a smaller size and summarize older turns; quantize the KV cache to 8 bits (halving it to about 192 MB); offer the long context only on devices with enough memory; or use a model with fewer KV heads.

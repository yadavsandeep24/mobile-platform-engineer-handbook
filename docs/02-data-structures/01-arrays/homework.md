# Arrays — Homework

## Exercise 1

An `IntArray` starts at memory address `0x2000`. What is the address of element 25? What would it be for a `LongArray` and a `ByteArray` starting at the same address?

## Exercise 2

Write a function that removes the element at a given index from `arr[0 until size]`, keeping the remaining elements in order, and returns the new size. State its time complexity. Then write an O(1) version for when order doesn't matter.

## Exercise 3

An EduVerse timetable has 6 days and 8 periods per day, stored as a flattened row-major array.

1. What is the index of day 4, period 6 (both zero-based)?
2. Which day and period is index 29?
3. Write the loop that counts free periods (empty strings) for each day, in cache-friendly order.

## Exercise 4

A student's attendance for 10 days is `[1, 1, 0, 1, 1, 1, 0, 0, 1, 1]`.

1. Build the prefix-sum array.
2. Using it, how many days were they present from day 3 to day 7 (inclusive, zero-based)?
3. What are the time costs of building and of each query?

## Exercise 5

PayFlow needs the average of the last 10 transaction amounts after every payment. Design a structure that adds a payment and returns the current average, both in O(1), without shifting elements.

---

# Model Homework Answers

### Exercise 1

address = base + index × elementSize

* `IntArray` (4 bytes): 0x2000 + 25 × 4 = 0x2000 + 100 = 0x2000 + 0x64 = **0x2064**.
* `LongArray` (8 bytes): 0x2000 + 200 = 0x2000 + 0xC8 = **0x20C8**.
* `ByteArray` (1 byte): 0x2000 + 25 = 0x2000 + 0x19 = **0x2019**.

(On the JVM the elements start after the array's header, but the principle is identical.)

---

### Exercise 2

```kotlin
/** Removes arr[index], shifting later elements left. O(n − index). */
fun removeAt(arr: IntArray, size: Int, index: Int): Int {
    require(index in 0 until size)
    for (i in index until size - 1) arr[i] = arr[i + 1]
    return size - 1
}

/** Removes arr[index] by moving the last element into its place. O(1); order not preserved. */
fun removeUnordered(arr: IntArray, size: Int, index: Int): Int {
    require(index in 0 until size)
    arr[index] = arr[size - 1]
    return size - 1
}
```

The ordered version moves `size − index − 1` elements: O(n) in the worst case (removing index 0). The unordered version does one move: O(1).

---

### Exercise 3

1. index = day × 8 + period = 4 × 8 + 6 = **38**.
2. day = 29 / 8 = **3**, period = 29 % 8 = **5**.
3. Loop day by day, period by period, so the index increases by 1 each step:

```kotlin
fun freePerDay(timetable: Array<String>, days: Int = 6, periods: Int = 8): IntArray {
    val free = IntArray(days)
    for (day in 0 until days) {
        for (period in 0 until periods) {
            if (timetable[day * periods + period].isEmpty()) free[day]++
        }
    }
    return free
}
```

---

### Exercise 4

1. `prefix[i]` = days present among the first i days:
   ```
   values: 1  1  0  1  1  1  0  0  1  1
   prefix: 0  1  2  2  3  4  5  5  5  6  7
   ```
2. Days 3..7 = `prefix[8] − prefix[3]` = 5 − 2 = **3** (days 3, 4, 5 present; 6, 7 absent).
3. Building is **O(n)**, one pass. Each query is **O(1)**, one subtraction.

---

### Exercise 5

Use a ring buffer plus a running total. When the buffer is full, subtract the amount being overwritten before adding the new one.

```kotlin
class RollingAverage(private val window: Int = 10) {
    private val buf = LongArray(window)
    private var count = 0L
    private var total = 0L

    /** Adds an amount and returns the average of the last `window` amounts. O(1). */
    fun add(amountPaise: Long): Double {
        val slot = (count % window).toInt()
        if (count >= window) total -= buf[slot]   // drop the oldest amount
        buf[slot] = amountPaise
        total += amountPaise
        count++
        return total.toDouble() / minOf(count, window.toLong())
    }
}
```

Each `add` does a constant amount of work and never shifts elements. Memory is fixed at `window` longs.

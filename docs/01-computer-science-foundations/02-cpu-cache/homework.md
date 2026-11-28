# CPU Cache — Homework

## Exercise 1

In your own words, explain the memory wall and why adding a small, fast cache solves most of it. Why can't phones simply use SRAM for all of their memory?

## Exercise 2

A CPU has a **64 KB, 4-way set-associative L1 data cache with 64-byte lines**.

1. How many lines and how many sets does it have?
2. How many offset bits and index bits are there?
3. For the address 0x12345 (74,565 in decimal), what are the offset, set index, and tag?

## Exercise 3

An `IntArray` holds 1,000,000 marks. Using illustrative numbers — 4-cycle L1 hit, 200-cycle miss penalty, no prefetching — estimate the average memory access time for:

1. A sequential loop over the array.
2. Reading the same 1,000,000 elements in random order.

How many times slower is the random version?

## Exercise 4

EduVerse stores a class's attendance as `Array<IntArray>`: 60 students × 200 days, `grid[student][day]`. A teacher's report needs the attendance percentage **per day** (how many students attended on each day).

The current code loops over days in the outer loop and students in the inner loop. Explain why this is cache-unfriendly, and rewrite the loop to compute the same result in a cache-friendly way.

## Exercise 5

The PayFlow SDK tracks `success` and `failure` counts in one object, updated from 8 worker threads. Under load, throughput gets worse as more threads are added. Explain the likely cause and propose two fixes, with their trade-offs.

---

# Model Homework Answers

### Exercise 1

CPU speed improved much faster than RAM latency, so a RAM access now costs hundreds of CPU cycles — the memory wall. Because programs have locality (they reuse recent data and touch nearby data), a small cache holding recently used lines satisfies most accesses in a few cycles, and RAM is only reached on misses. Phones can't use SRAM for everything because each SRAM bit needs about six transistors versus one transistor and a capacitor for DRAM: gigabytes of SRAM would be far too large, power-hungry, and expensive.

---

### Exercise 2

1. Lines = 64 KB ÷ 64 B = **1,024**. Sets = 1,024 ÷ 4 ways = **256**.
2. Offset bits = log2(64) = **6**. Index bits = log2(256) = **8**.
3. For 74,565:
   * Offset = 74,565 mod 64 = **5** (64 × 1,165 = 74,560).
   * Line number = 74,565 ÷ 64 = 1,165 (integer division). Set index = 1,165 mod 256 = **141** (256 × 4 = 1,024; 1,165 − 1,024 = 141).
   * Tag = 74,565 ÷ (64 × 256) = 74,565 ÷ 16,384 = **4** (integer division).

---

### Exercise 3

1. Sequential: one miss per 16 Ints (64 ÷ 4), so the miss rate is 1/16 = 6.25%. AMAT = 4 + 0.0625 × 200 = **16.5 cycles**.
2. Random: the array is 4 MB, larger than the caches, so almost every read misses. AMAT ≈ 4 + 1.0 × 200 = **204 cycles**.

The random version is about 204 ÷ 16.5 ≈ **12× slower**, with exactly the same number of operations. With prefetching, the sequential loop would be even faster, widening the gap.

---

### Exercise 4

With days outer and students inner, the loop reads `grid[0][d]`, `grid[1][d]`, … `grid[59][d]` — one element from each of 60 different row arrays, a new cache line for almost every read. It then repeats that for the next day; for larger classes those lines may already have been evicted.

Cache-friendly version: walk each row in order and accumulate into a per-day array.

```kotlin
fun presentPerDay(grid: Array<IntArray>, days: Int): IntArray {
    val present = IntArray(days)
    for (row in grid) {                 // one student at a time
        for (d in 0 until days) {       // consecutive addresses within the row
            present[d] += row[d]        // row[d] is 1 if present, 0 if absent
        }
    }
    return present
}
```

Both `row` and `present` are read sequentially, so each cache line is used fully. The work is still O(students × days).

---

### Exercise 5

The two counters are adjacent fields of one object, so they almost certainly share a cache line. Each increment from one core invalidates the line in every other core's cache — **false sharing** — plus true contention on each counter. More threads means more line bouncing, so throughput falls.

Fixes:

1. **`LongAdder`** for each counter: it spreads contended updates across separate cells and sums them on read. Trade-off: reading the total is slower and not an atomic snapshot of both counters at once — fine for metrics.
2. **Per-thread counters merged periodically** (for example, each worker keeps local counts and publishes them every second). Trade-off: totals lag slightly, and the code is more complex.

Padding the fields onto separate cache lines also removes false sharing, but not the true contention on each individual counter.

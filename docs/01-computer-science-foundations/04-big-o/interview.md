# Big O — Interview Questions

## Beginner

1. What does Big O notation describe?
2. Why do we drop constants and lower-order terms?
3. What is the complexity of a single loop over n items? Of two nested loops over n items?
4. What does O(1) mean? Give an example.
5. Why is binary search O(log n)?

## Intermediate

1. What is the difference between Big O, Big Omega, and Big Theta?
2. What is the difference between best, average, and worst case, and how do they relate to O, Ω, and Θ?
3. What does "amortized O(1)" mean for `ArrayList.add`?
4. Why is calling `list.contains()` inside a loop a problem, and how do you fix it?
5. What is the complexity of a function that loops over n items and, inside, loops over m different items?

## Senior

1. A HashMap is "O(1)". When is that not true?
2. When can an O(n²) algorithm be the better choice over an O(n log n) one?
3. How would you find the hidden quadratic behavior in a screen that becomes slow for power users?
4. Analyze the complexity of naive recursive Fibonacci, and explain how to make it linear.
5. Explain the complexity of RecyclerView's `DiffUtil`, and how you'd keep list updates smooth.

## Staff Engineer

1. How would you build "complexity awareness" into a large mobile team's engineering process?
2. Your app's on-device AI feature gets slower as conversations grow. Explain why in Big O terms and propose a strategy.
3. A payments dashboard is fast for most merchants but times out for the largest ones. How do you approach it?

---

# Model Interview Answers

## Beginner

### Q1. What does Big O notation describe?

**Answer**

Big O describes how the amount of work an algorithm does grows as its input size n grows. It ignores machine-specific details — CPU speed, compiler, constant factors — and keeps only the shape of the growth, such as linear or quadratic. That lets you predict how code behaves at sizes you haven't tested.

---

### Q2. Why do we drop constants and lower-order terms?

**Answer**

Because as n grows, the fastest-growing term dominates. At n = 10,000, 3n² is 300 million while 5n + 20 is about 50,000 — negligible. Constant factors depend on the hardware and compiler rather than the algorithm, so they don't describe the algorithm's scaling. Dropping them keeps the comparison machine-independent.

---

### Q3. What is the complexity of a single loop over n items? Of two nested loops over n items?

**Answer**

A single loop doing constant work per item is O(n). Two nested loops, each running over n items, do n × n units of work: O(n²). If the inner loop only runs over the remaining items (j > i), it does n(n − 1)/2 iterations — still O(n²).

---

### Q4. What does O(1) mean? Give an example.

**Answer**

O(1) — constant time — means the work doesn't grow with input size. Reading `array[i]` costs the same for 10 or 10 million elements, because the address is computed directly. `HashMap.get` is O(1) on average, and pushing onto a stack is O(1).

---

### Q5. Why is binary search O(log n)?

**Answer**

Binary search compares the target with the middle element of a sorted range and discards half of the range each step. Starting from n items, after k steps n/2ᵏ remain, and it stops when one remains, so k ≈ log₂ n. A million items need about 20 steps; a billion need about 30.

---

## Intermediate

### Q1. What is the difference between Big O, Big Omega, and Big Theta?

**Answer**

Big O is an upper bound: f grows no faster than g. Big Omega is a lower bound: f grows at least as fast as g. Big Theta is a tight bound: both at once. A linear algorithm is technically O(n²) too, since that's still an upper bound, but it is Θ(n). In everyday engineering, "O(n)" usually means the tight bound.

---

### Q2. What is the difference between best, average, and worst case, and how do they relate to O, Ω, and Θ?

**Answer**

Cases describe which input you're considering: best (luckiest), average (typical), worst (unluckiest). Bounds describe how the cost grows for that case. They're independent: you can give a Θ bound for each case. Linear search is Θ(1) in its best case and Θ(n) in its worst. A common mistake is equating "Big O" with "worst case" and "Big Omega" with "best case" — they're different questions.

---

### Q3. What does "amortized O(1)" mean for `ArrayList.add`?

**Answer**

Most appends write into spare capacity in O(1). When the backing array is full, it allocates a larger one (1.5–2× bigger) and copies all n elements — O(n). Because capacity grows geometrically, those copies are rare enough that the total cost of n appends is O(n), so the average per append is O(1). Any single append can still be O(n), so preallocating capacity helps in latency-sensitive code.

---

### Q4. Why is calling `list.contains()` inside a loop a problem, and how do you fix it?

**Answer**

`List.contains` scans the list — O(m). Calling it once per element of an n-item loop makes the whole thing O(n × m), quadratic when both are similar in size. The fix is to build a `HashSet` from the list once (O(m)) and use it for lookups (O(1) average each), making the total O(n + m). The same applies to `indexOf`, Swift `contains`, and JavaScript `includes`.

---

### Q5. What is the complexity of a function that loops over n items and, inside, loops over m different items?

**Answer**

O(n × m). Keep both variables, because the inputs are independent: if m is a fixed small number, it's effectively O(n); if m grows with n, it's quadratic. If instead the loops run one after the other, the cost is O(n + m).

---

## Senior

### Q1. A HashMap is "O(1)". When is that not true?

**Answer**

O(1) is the average case, assuming keys spread evenly across buckets. With a poor `hashCode` or deliberately colliding keys, many entries land in one bucket and lookups degrade — to O(n) for a linked bucket, or O(log n) in Java 8+ / Android 7+ when buckets are converted to trees and keys are `Comparable`. Individual `put`s can also take O(n) when the table resizes and rehashes, though that is amortized O(1). And computing the hash of a long string key is itself O(key length).

---

### Q2. When can an O(n²) algorithm be the better choice over an O(n log n) one?

**Answer**

When n is small and bounded. Insertion sort beats merge sort for small arrays because it has tiny constants, no allocation, and excellent cache behavior — which is why TimSort uses insertion sort for short runs. A linear scan over 20 items beats building a hash set. Big O describes behavior as n grows large; for small n, constant factors and memory access patterns dominate, so measure.

---

### Q3. How would you find the hidden quadratic behavior in a screen that becomes slow for power users?

**Answer**

Reproduce with realistic data from the largest users — seeded databases, or production-sized fixtures. Profile with Android Studio's CPU profiler, Instruments' Time Profiler, or Flutter DevTools, and look for functions whose time grows faster than the data. Then audit the hot path for linear operations inside loops: `contains`, `indexOf`, `remove(0)`, string concatenation, copying collections, unindexed database queries, and per-row work inside list callbacks. Add a benchmark at two data sizes so a quadratic regression shows up as a 4× time increase when data doubles.

---

### Q4. Analyze the complexity of naive recursive Fibonacci, and explain how to make it linear.

**Answer**

`fib(n) = fib(n-1) + fib(n-2)` makes two recursive calls per call, giving the recurrence T(n) = T(n − 1) + T(n − 2) + O(1), which grows exponentially — roughly O(1.6ⁿ), usually stated as O(2ⁿ). The same subproblems are recomputed many times. Memoization (caching each fib(k)) or a bottom-up loop that keeps the last two values computes each value once: O(n) time, and O(1) extra space for the loop.

---

### Q5. Explain the complexity of RecyclerView's `DiffUtil`, and how you'd keep list updates smooth.

**Answer**

`DiffUtil` uses Myers' difference algorithm: O(N + D²), where N is the number of items and D the number of edits, plus an additional O(MN) when move detection is enabled. For small edits that's near-linear; for large lists with many changes it can be expensive. Keep it smooth by using `ListAdapter` / `AsyncListDiffer` so diffing runs on a background thread, keeping `areItemsTheSame` and `areContentsTheSame` O(1), using stable IDs, disabling move detection when it isn't needed, and paging very large datasets.

---

## Staff Engineer

### Q1. How would you build "complexity awareness" into a large mobile team's engineering process?

**Answer**

Make n visible: publish percentile data sizes per feature (P50, P99, max) from production so engineers design for the largest realistic users. Add design-review prompts — "what is n, how often does this run, what is its complexity?" — for features touching user-generated data. Add benchmarks at two or three data sizes in CI so superlinear regressions fail builds. Use lint rules for common traps (string concatenation in loops, `contains` on lists in loops). Track performance metrics segmented by data size in production. The aim is to catch scaling issues in review, not in one-star reviews.

---

### Q2. Your app's on-device AI feature gets slower as conversations grow. Explain why in Big O terms and propose a strategy.

**Answer**

Processing the prompt (prefill) has attention cost O(n²) per layer in context length n, and each generated token costs O(n) attention with a KV cache, so both time to first token and per-token time grow with conversation length, while KV-cache memory grows O(n). Strategies: cap the context window, summarize older turns into a short memory, retrieve only the relevant past messages (embedding search) instead of including everything, reuse the KV cache across turns instead of re-running prefill on the whole history, and pick model size by device tier. Measure time to first token and tokens/s at several conversation lengths.

---

### Q3. A payments dashboard is fast for most merchants but times out for the largest ones. How do you approach it?

**Answer**

This is a scaling problem by definition: cost grows faster than merchant size. Profile with the largest merchant's real data volume and identify superlinear steps — nested matching loops, unindexed queries, client-side filtering of full histories, N+1 API calls. Fix the algorithms first: index by transaction ID (O(n + m) matching), push filtering and aggregation into indexed queries, precompute daily aggregates. Then change the contract: paginate results, compute heavy reports asynchronously, and add server-side limits. Finally, add load tests at the largest-merchant size, and alert on latency per merchant-size bucket so the next outlier is caught early.

# Space Complexity — Interview Questions

## Beginner

1. What is space complexity?
2. What is the difference between input space and auxiliary space?
3. What is the space complexity of summing an array? Of copying it?
4. Why does recursion use memory even if it creates no objects?
5. Why does memory matter more on mobile than on a server?

## Intermediate

1. What is the difference between peak memory and allocation churn?
2. Why does space take the maximum across sequential phases, while time adds?
3. What is the space complexity of merge sort, quicksort, and heap sort?
4. How do Kotlin sequences reduce memory compared with chained list operations?
5. Give three examples of time–space trade-offs.

## Senior

1. How would you export a very large dataset from a mobile app without running out of memory?
2. Why can `ArrayList<Int>` use about five times the memory of `IntArray`, and when does it matter?
3. How would you detect and fix a collection that grows without bound?
4. What is a Bloom filter, and when would you use one in a mobile app?
5. How do you reduce a dynamic programming solution's space from O(n × m) to O(m)?

## Staff Engineer

1. How would you set and enforce memory budgets across features in a large app or SDK?
2. Estimate the memory an on-device LLM feature needs, and explain how you'd fit it on mid-range phones.
3. Your app's crash-free rate drops for long-time users only. How do you investigate a space problem that grows with account age?

---

# Model Interview Answers

## Beginner

### Q1. What is space complexity?

**Answer**

Space complexity describes how much memory an algorithm needs as a function of its input size, using Big O notation. An algorithm that uses a fixed number of variables is O(1) space; one that builds a collection proportional to its input is O(n). Like time complexity, it predicts how memory grows, not exact bytes.

---

### Q2. What is the difference between input space and auxiliary space?

**Answer**

Input space is the memory taken by the data the function was given. Auxiliary space is the extra memory the function creates while running: variables, new collections, copies, and recursion stack. When people say an algorithm "uses O(1) space," they usually mean O(1) auxiliary space — it may read a large input but adds only a constant amount of memory.

---

### Q3. What is the space complexity of summing an array? Of copying it?

**Answer**

Summing an array is O(1) auxiliary space: it only needs a running total and an index, no matter how long the array is. Copying it is O(n): the copy holds every element. Many convenient APIs — `toList()`, `sorted()`, `filter` — copy, so they add O(n) space even when they look like a single call.

---

### Q4. Why does recursion use memory even if it creates no objects?

**Answer**

Each recursive call pushes a stack frame with its return address, saved registers, and local variables, and the frame stays until that call returns. A recursion n levels deep holds n frames at once, so it uses O(n) stack space. On a thread with a stack of about 1 MB, deep recursion can overflow even though no heap objects are allocated.

---

### Q5. Why does memory matter more on mobile than on a server?

**Answer**

A phone's RAM is shared between the OS, the foreground app, background apps, and the GPU, and each app has a hard limit. Exceeding it causes an `OutOfMemoryError` or the OS kills the app, often losing the user's work. There's no swapping to disk and no adding more RAM, and many users have entry-level devices with 2–4 GB. Running slowly is an annoyance; running out of memory is a crash.

---

## Intermediate

### Q1. What is the difference between peak memory and allocation churn?

**Answer**

Peak live memory is the most memory alive at any one moment; if it exceeds the app's limit, the app crashes or is killed. Allocation churn is the total amount allocated over time, including short-lived objects that become garbage quickly; high churn makes the garbage collector work harder, costing CPU, battery, and sometimes frames. A loop creating and discarding a small object per iteration has O(1) peak but high churn. Space complexity describes peak.

---

### Q2. Why does space take the maximum across sequential phases, while time adds?

**Answer**

Phases running one after another each take their own time, so total time is the sum. But memory freed by one phase can be reused by the next, so total space is the largest phase's peak — provided nothing still references the earlier phase's data. If a phase keeps its result referenced (for example, a list held in a variable that's still in scope), its memory does add to later phases.

---

### Q3. What is the space complexity of merge sort, quicksort, and heap sort?

**Answer**

Merge sort needs O(n) auxiliary space for the buffer used when merging. Quicksort sorts in place but recurses; its stack is O(log n) on average, and O(n) in the worst case unless the implementation always recurses into the smaller partition first. Heap sort is O(1) auxiliary space: it builds a heap inside the array and sorts in place. That's why heap sort is attractive when memory is tight, even though it's usually slower in practice.

---

### Q4. How do Kotlin sequences reduce memory compared with chained list operations?

**Answer**

Each list operation like `map` or `filter` builds a complete new list before the next step runs, so a chain of k steps over n items creates k intermediate lists of up to n elements. A sequence is lazy: each element passes through every step before the next element starts, so no intermediate collections exist, and with `take` or `first` processing stops early. The trade-off is a small per-element overhead, so sequences help most with long pipelines over large data.

---

### Q5. Give three examples of time–space trade-offs.

**Answer**

A hash set for duplicate detection spends O(n) memory to turn an O(n²) algorithm into O(n). A cache or memoization table stores results to avoid recomputation — memoized Fibonacci goes from O(2ⁿ) time to O(n) time with O(n) memory. Streaming goes the other way: processing data one item at a time reduces memory from O(n) to O(1), but if you need the data again, you must read it again.

---

## Senior

### Q1. How would you export a very large dataset from a mobile app without running out of memory?

**Answer**

Stream it end to end. Read the source incrementally — a streaming HTTP body, a database cursor, or paged API calls — transform one record at a time, and write each output record to a buffered file writer. Avoid `string()`, `readText()`, building the whole output in memory, and collecting into lists. Peak memory becomes a few buffers plus one record: O(1) in the number of records. Run it in a background worker such as WorkManager, report progress, and test with the largest real customer's data size.

---

### Q2. Why can `ArrayList<Int>` use about five times the memory of `IntArray`, and when does it matter?

**Answer**

`IntArray` stores raw 4-byte values. `ArrayList<Int>` stores a 4-byte reference per element to a boxed `Integer` object, each of which has an object header and padding — about 16 bytes — so roughly 20 bytes per element instead of 4. Both are O(n). It matters for large collections in memory — hundreds of thousands or millions of numbers — and in hot loops, where the extra objects also cost cache misses and GC work. For a list of 20 items, it doesn't matter.

---

### Q3. How would you detect and fix a collection that grows without bound?

**Answer**

Detect it by profiling a long session or a simulated year of usage, taking heap dumps at intervals, and looking for objects whose count and retained size keep rising; production signals include memory growing with session length or with account age. Common culprits are caches without limits, listener lists that never remove entries, logs kept in memory, and "seen" sets. Fix by giving every such collection a bound — an LRU size limit, a time window, or a persistent store with paging — and by releasing caches on memory pressure.

---

### Q4. What is a Bloom filter, and when would you use one in a mobile app?

**Answer**

A Bloom filter is a bit array plus k hash functions that answers set membership approximately: "definitely not present" or "probably present", with a false-positive rate you choose and no false negatives. It needs about 9.6 bits per element at 1% false positives — about 1.2 MB for a million keys, far less than a hash set of strings. Use it when a "maybe" can be cheaply confirmed elsewhere: skipping already-seen content IDs, avoiding duplicate requests before checking the server, or checking a local blocklist. Standard Bloom filters can't delete entries.

---

### Q5. How do you reduce a dynamic programming solution's space from O(n × m) to O(m)?

**Answer**

Look at which earlier results each cell depends on. If row i depends only on row i − 1 (as in edit distance or longest common subsequence), keep just two rows of length m and swap them each iteration, or even a single row updated carefully in the right order. That reduces space from O(n × m) to O(m) while time stays O(n × m). The trade-off is that you lose the full table, so reconstructing the actual solution (not just its value) needs extra work.

---

## Staff Engineer

### Q1. How would you set and enforce memory budgets across features in a large app or SDK?

**Answer**

Measure first: per-feature peak memory and retained size on the lowest-end supported device, at realistic data sizes. Set budgets from the device's per-app limit minus headroom, allocated per feature or SDK — for example, image cache, feature caches, and an SDK budget for third-party code. Enforce with automated tests that take heap measurements during scripted flows and fail on regressions, and give every cache a configurable size tied to the budget and to `onTrimMemory` / memory warnings. Track production metrics — memory footprint, OOM rate, low-memory kills — segmented by device RAM tier and feature. Make the budgets part of design review, so new features declare their memory cost up front.

---

### Q2. Estimate the memory an on-device LLM feature needs, and explain how you'd fit it on mid-range phones.

**Answer**

Weights: parameters × bits ÷ 8 — about 0.5 GB for a 1B model at 4 bits. KV cache: 2 × layers × KV heads × head size × context × bytes per value — for 16 layers, 8 KV heads, head size 64, 16-bit values and 4,096 tokens, about 128 MB. Plus activations, the runtime, and the rest of the app. To fit mid-range phones: choose a smaller or more aggressively quantized model per device tier, use models with grouped-query attention, cap the context and summarize older turns, quantize the KV cache, memory-map weights so clean pages can be dropped under pressure, and unload the model when the feature isn't in use. Validate peak memory on target devices and gate the feature by available memory.

---

### Q3. Your app's crash-free rate drops for long-time users only. How do you investigate a space problem that grows with account age?

**Answer**

Segment crash and low-memory-kill rates by account age, data volume, and device RAM to confirm the correlation. Reproduce by seeding a test account with a long-time user's data volume — years of history, many downloads, a large local database. Profile the main flows with heap dumps and look for memory proportional to history: screens that load full histories, unbounded caches, "seen" sets, and in-memory logs. Fix by paging and streaming history, bounding caches and sets, and moving large data to disk with indexes. Add a regression test with a large seeded account, and monitor memory and crash rates by data-volume bucket.

# CPU Cache — Interview Questions

## Beginner

1. What is a CPU cache, and why does it exist?
2. What is a cache hit and a cache miss?
3. What is a cache line?
4. What are temporal and spatial locality?
5. Why are L1, L2, and L3 caches different sizes and speeds?

## Intermediate

1. Why is iterating over an array usually faster than iterating over a linked list, even though both are O(n)?
2. Why can `IntArray` be faster than `List<Int>` in Kotlin?
3. Explain how an address is split into tag, index, and offset in a set-associative cache.
4. Why does traversing a 2D array in row order often beat column order?
5. What does the hardware prefetcher do, and what access patterns defeat it?

## Senior

1. What is false sharing, how do you detect it, and how do you fix it?
2. How would you speed up a slow aggregation over 100,000 objects in a mobile app without changing its Big-O?
3. What is structure-of-arrays vs array-of-structures, and when would you choose each?
4. How do write-back caches and cache coherence affect multithreaded performance?
5. How would you benchmark a cache-sensitive change on Android or iOS so the results are trustworthy?

## Staff Engineer

1. Your team's on-device AI feature is slow on mid-range phones. How do memory bandwidth and caches shape your strategy?
2. How would you introduce data-oriented design into a large mobile codebase without hurting readability everywhere?
3. A payments SDK used by thousands of apps shows CPU spikes under concurrency. How would you investigate and prevent cache-related contention?

---

# Model Interview Answers

## Beginner

### Q1. What is a CPU cache, and why does it exist?

**Answer**

A CPU cache is a small amount of very fast memory (SRAM) built next to the CPU cores. It holds copies of recently used data from RAM. It exists because RAM takes around 100 ns to respond — hundreds of CPU cycles — so without a cache the CPU would spend most of its time waiting. The cache keeps the data the CPU is likely to need close at hand.

---

### Q2. What is a cache hit and a cache miss?

**Answer**

A cache hit means the data the CPU wants is already in the cache, so it arrives in a few cycles. A cache miss means it isn't, so the hardware must fetch it from a slower level — the next cache or, ultimately, RAM, which can cost hundreds of cycles. Fast code keeps the hit rate high.

---

### Q3. What is a cache line?

**Answer**

A cache line is the fixed-size block that caches move between levels — 64 bytes on most ARM and x86 cores, 128 bytes on recent Apple cores. When you read one byte, the whole line containing it is loaded. That is why reading neighboring data is cheap: it arrives with the first miss.

---

### Q4. What are temporal and spatial locality?

**Answer**

Temporal locality means data used recently is likely to be used again soon, like a loop counter or the current user object. Spatial locality means data near recently used data is likely to be used next, like the next element of an array. Caches exploit temporal locality by keeping recent lines, and spatial locality by loading whole lines.

---

### Q5. Why are L1, L2, and L3 caches different sizes and speeds?

**Answer**

Fast memory must be small and physically close to the core; larger memory is slower to search and farther away. So caches are layered: L1 is tiny (tens of KB) and responds in about 4 cycles, L2 is larger and slower, and L3 or a system-level cache is larger still and shared across cores. Each level catches misses from the level above before falling back to RAM.

---

## Intermediate

### Q1. Why is iterating over an array usually faster than iterating over a linked list, even though both are O(n)?

**Answer**

An array is contiguous, so each cache line holds several elements and the hardware prefetcher can fetch upcoming lines in advance. A linked list stores each node in a separate allocation; reaching the next node requires loading a pointer first, so the CPU cannot prefetch, and each node is often a new cache miss. Big-O counts steps, but the cost per step differs by an order of magnitude.

---

### Q2. Why can `IntArray` be faster than `List<Int>` in Kotlin?

**Answer**

`IntArray` stores raw 4-byte values side by side — 16 per 64-byte line. `List<Int>` stores references to boxed `Integer` objects, each with its own header and located anywhere on the heap. Iterating the list means loading a reference and then following it, usually to a different cache line per element. The boxed list also uses several times more memory and creates garbage-collection work.

---

### Q3. Explain how an address is split into tag, index, and offset in a set-associative cache.

**Answer**

The lowest bits are the **offset** — the byte within the line (6 bits for 64-byte lines). The next bits are the **index** — which set to search (6 bits for 64 sets). The remaining high bits are the **tag**, compared against the tags of each way in that set. For a 32 KB, 8-way cache with 64-byte lines there are 64 sets, so address 31,248 has offset 16, index 40, and tag 7.

---

### Q4. Why does traversing a 2D array in row order often beat column order?

**Answer**

In Kotlin/Java, `Array<IntArray>` stores each row as its own contiguous array. Row-order loops read consecutive addresses, so each cache line is fully used and the prefetcher helps. Column-order loops jump to a different row on every read, touching a new cache line almost every time, and the lines are often evicted before the loop returns for the next column. Both are O(rows × columns), but column order can be several times slower.

---

### Q5. What does the hardware prefetcher do, and what access patterns defeat it?

**Answer**

The prefetcher watches the sequence of cache misses. When it sees a sequential or constant-stride pattern, it fetches upcoming lines before the program asks for them, hiding RAM latency. It is defeated by unpredictable access: pointer chasing through linked lists, trees, and boxed collections, random indexes, and hash-table probes, because the next address is not known until the current load completes.

---

## Senior

### Q1. What is false sharing, how do you detect it, and how do you fix it?

**Answer**

False sharing happens when threads on different cores write to different variables that happen to share a cache line. Coherence forces the line to bounce between cores on every write, so throughput collapses even though the threads share no data. Symptoms: a concurrent counter or stats object that gets slower as you add threads, and high cache-miss or coherence counts in `simpleperf` or Instruments. Fixes: `LongAdder` (which spreads updates over separate cells), per-thread counters merged periodically, or padding hot fields onto separate lines.

---

### Q2. How would you speed up a slow aggregation over 100,000 objects in a mobile app without changing its Big-O?

**Answer**

First, measure on a low-end device to confirm the loop is the bottleneck. Then make the hot data compact and contiguous: extract the fields the aggregation needs into primitive arrays (`FloatArray`, typed lists, Swift structs), or split hot fields from cold ones. Make sure loops follow memory order. Move the work off the main thread and compute it once rather than per frame. Finally, re-measure — layout changes typically bring several-fold speedups on large data.

---

### Q3. What is structure-of-arrays vs array-of-structures, and when would you choose each?

**Answer**

Array-of-structures (AoS) is a list of objects, each holding all its fields — natural and readable, good when you usually use many fields of one item together. Structure-of-arrays (SoA) stores each field in its own array — ideal when a loop reads one or two fields across many items, because every byte loaded is useful and the data is prefetch-friendly. Use AoS by default and SoA for measured hot paths such as analytics, rendering data, and ML pre-processing.

---

### Q4. How do write-back caches and cache coherence affect multithreaded performance?

**Answer**

With write-back caches, a write updates the local cache line and marks it dirty; RAM is updated later. To keep cores consistent, a coherence protocol like MESI invalidates other cores' copies before a core may write. If several cores frequently write the same line — a shared counter, a lock, or falsely shared fields — that line constantly moves between cores, each transfer costing tens to hundreds of cycles. Reducing shared writes is often the biggest multithreaded win.

---

### Q5. How would you benchmark a cache-sensitive change on Android or iOS so the results are trustworthy?

**Answer**

Use Jetpack Microbenchmark on Android or XCTest performance tests on iOS, on real release builds and real devices, including a low-end one. Use realistic data sizes — small test data fits in cache and hides the effect. Make sure the result is used so the compiler can't remove the loop, warm up before measuring, lock clocks where the tooling supports it, and report the spread over many runs, not just one number. Confirm the cause with hardware counters (`simpleperf`, Instruments CPU Counters).

---

## Staff Engineer

### Q1. Your team's on-device AI feature is slow on mid-range phones. How do memory bandwidth and caches shape your strategy?

**Answer**

Token generation reads essentially all model weights per token, so it is bound by memory bandwidth: speed ≈ bandwidth ÷ bytes of weights. The levers are reducing bytes and increasing reuse. Quantize (for example to 4-bit), pick a smaller model for lower device tiers, cap context length to bound the KV cache, and use a runtime that tiles and fuses operators and can target the NPU. Set per-tier targets (tokens/s, time to first token, peak memory), measure on representative devices, and gate features by tier rather than shipping one model to everyone.

---

### Q2. How would you introduce data-oriented design into a large mobile codebase without hurting readability everywhere?

**Answer**

Keep domain models as they are, and introduce compact **read models** only where profiling shows hot paths — large lists, analytics, per-frame rendering, sync. Hide the layout behind a small API (for example a `StudentTable` with typed columns) so callers don't handle parallel arrays directly. Add microbenchmarks for those paths in CI to catch regressions, document the pattern with one or two reference implementations, and review new hot paths in design reviews. The goal is a few well-owned fast paths, not a codebase-wide rewrite.

---

### Q3. A payments SDK used by thousands of apps shows CPU spikes under concurrency. How would you investigate and prevent cache-related contention?

**Answer**

Reproduce the load with many concurrent payment and retry calls, and profile with `simpleperf` / Instruments, looking at lock contention and cache-miss counters around shared state. Typical culprits are global counters, metrics maps, and locks written from every thread, plus fields that falsely share cache lines. Replace shared counters with `LongAdder` or per-thread aggregation, shard maps, prefer immutable snapshots for configuration that is read often, and keep hot SDK state small. Add a concurrency benchmark to CI, and track SDK CPU time per transaction and P99 latency in production telemetry so regressions in host apps are visible.

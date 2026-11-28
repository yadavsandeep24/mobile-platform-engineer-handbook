# Arrays — Interview Questions

## Beginner

1. What is an array?
2. Why is accessing an element by index O(1)?
3. Why do arrays start at index 0?
4. What happens if you access an index outside an array's bounds?
5. What is the time complexity of searching an unsorted array?

## Intermediate

1. Why is inserting into the middle of an array O(n)?
2. What is the difference between `Array<Int>` and `IntArray` in Kotlin?
3. How would you store a 2D grid in a single array, and why might you?
4. What are prefix sums, and what problem do they solve?
5. How do you delete an element in O(1) if order doesn't matter?

## Senior

1. Arrays and linked lists are both O(n) to traverse. Why are arrays usually much faster?
2. When would you choose a sparse representation over a dense array?
3. How does a ring buffer work, and where would you use one in a mobile app?
4. Why does `==` return false for two Kotlin arrays with the same contents, and how should you compare them?
5. Explain how binary search depends on arrays, and its edge cases.

## Staff Engineer

1. How would you design the in-memory data model for a feature that needs both fast random access and frequent insertions?
2. Explain how AI tensors are represented as arrays, and why contiguity and strides matter for mobile inference.
3. Your team's analytics screen recomputes range totals from raw arrays on every load. How would you redesign it?

---

# Model Interview Answers

## Beginner

### Q1. What is an array?

**Answer**

An array is a fixed-size collection of elements of the same type, stored next to each other in memory and accessed by a zero-based index. Because every element has the same size and they're contiguous, the program can compute the address of any element directly. It's the most basic data structure and the foundation of many others, such as dynamic lists, heaps, and hash tables.

---

### Q2. Why is accessing an element by index O(1)?

**Answer**

The address of element i is `base + i × elementSize` — one multiplication and one addition, then one memory read. That calculation takes the same time for index 0 or index one million, so access doesn't depend on the array's length. No searching is involved.

---

### Q3. Why do arrays start at index 0?

**Answer**

The index is an offset from the start of the array. The first element is zero elements past the start, so its index is 0, and the address formula `base + i × size` needs no `− 1` adjustment. C used this convention, and most languages since — Java, Kotlin, Swift, Dart, JavaScript — follow it.

---

### Q4. What happens if you access an index outside an array's bounds?

**Answer**

In C, the program reads or writes whatever memory is there, which can crash or corrupt data and is a common security vulnerability. Managed languages check the index first: Kotlin and Java throw `ArrayIndexOutOfBoundsException`, Swift traps and crashes the app, and Dart throws `RangeError`. JavaScript returns `undefined` for out-of-range reads, which can hide bugs.

---

### Q5. What is the time complexity of searching an unsorted array?

**Answer**

O(n). Without order, the target could be anywhere, so in the worst case — the target is last or missing — every element must be checked. If the array is sorted, binary search finds it in O(log n).

---

## Intermediate

### Q1. Why is inserting into the middle of an array O(n)?

**Answer**

Arrays must stay contiguous and ordered, so inserting at index i means moving every element from i to the end one slot to the right to make room — n − i moves. In the worst case (inserting at the front), that's all n elements. And if the array is full, it must be copied into a larger array first, which is also O(n).

---

### Q2. What is the difference between `Array<Int>` and `IntArray` in Kotlin?

**Answer**

`IntArray` compiles to a primitive `int[]`: each slot holds a 4-byte value, contiguously. `Array<Int>` compiles to `Integer[]`: each slot holds a reference to a boxed `Integer` object on the heap. `Array<Int>` uses several times more memory, iterates more slowly because of pointer chasing and cache misses, and creates garbage-collection work. Use `IntArray` (and the other primitive arrays) for numeric data.

---

### Q3. How would you store a 2D grid in a single array, and why might you?

**Answer**

Use row-major order: allocate `IntArray(rows * cols)` and access cell (r, c) at index `r * cols + c`. It's one allocation instead of one per row, has no per-row object overhead, and is fully contiguous, which makes row-order iteration cache-friendly. Images, matrices, and tensors use this layout. The trade-off is that all rows must have the same length, and the indexing arithmetic is less readable than `grid[r][c]`.

---

### Q4. What are prefix sums, and what problem do they solve?

**Answer**

A prefix-sum array stores running totals: `prefix[i]` is the sum of the first i elements, with `prefix[0] = 0`. Building it takes O(n). Afterwards, the sum of any range `[from, to]` is `prefix[to + 1] − prefix[from]`, which is O(1). It turns many range-sum queries over unchanging data — like attendance between two dates — from O(range) each into O(1) each.

---

### Q5. How do you delete an element in O(1) if order doesn't matter?

**Answer**

Overwrite the element to delete with the last element, then decrease the size by one. No shifting is needed, so it's O(1). This is useful for unordered collections such as a set of active download IDs or a pool of reusable objects, but it changes the order of the remaining elements, so it's wrong when order matters.

---

## Senior

### Q1. Arrays and linked lists are both O(n) to traverse. Why are arrays usually much faster?

**Answer**

Array elements are contiguous, so each cache line holds several of them and the hardware prefetcher fetches upcoming lines in advance — most accesses hit in L1. Linked-list nodes are separate allocations scattered on the heap; each step requires loading a pointer before the next address is known, so the prefetcher can't help, and many steps are cache misses costing hundreds of cycles. Arrays also have no per-node overhead. Big-O is the same; the constant factor can differ by 10× or more.

---

### Q2. When would you choose a sparse representation over a dense array?

**Answer**

When most slots would be empty. A dense array's memory is proportional to the key range; a sparse structure's is proportional to the number of entries. For example, notes on 50 seat numbers out of 100,000 would waste almost all of a dense array. Android's `SparseArray` family stores sorted keys and values in two parallel arrays — O(log n) lookups, no boxing — which suits small and medium maps. For large or frequently modified sparse data, a `HashMap` gives O(1) average lookups at a higher per-entry cost.

---

### Q3. How does a ring buffer work, and where would you use one in a mobile app?

**Answer**

A ring buffer is a fixed-size array used in a circle: a write index advances with each insert and wraps around with modulo, overwriting the oldest element once full. Adding is O(1), memory is fixed, and nothing is ever shifted. Mobile uses include keeping the last N transactions for a fraud velocity check, recent log lines for crash reports, audio sample buffers, and frame-time history for performance monitoring.

---

### Q4. Why does `==` return false for two Kotlin arrays with the same contents, and how should you compare them?

**Answer**

JVM arrays don't override `equals`, so `==` falls back to identity: it's true only if both references point to the same array object. Use `contentEquals()` to compare elements, `contentHashCode()` for a matching hash, and `contentToString()` to print them. This also matters for data classes with array properties: their generated `equals` compares those arrays by identity, so prefer lists in data classes or override `equals` and `hashCode`.

---

### Q5. Explain how binary search depends on arrays, and its edge cases.

**Answer**

Binary search repeatedly jumps to the middle of the remaining range and discards half. That requires O(1) access to any index — which arrays provide and linked lists don't. Edge cases: the array must be sorted by the same comparison used to search; compute the midpoint as `lo + (hi - lo) / 2` to avoid integer overflow; get the loop bounds right (`lo <= hi` vs `lo < hi`) to avoid infinite loops or missed elements; and decide what to return when the target is absent — Kotlin's `binarySearch` returns `−(insertionPoint) − 1`. With duplicates, plain binary search returns any matching index, not necessarily the first.

---

## Staff Engineer

### Q1. How would you design the in-memory data model for a feature that needs both fast random access and frequent insertions?

**Answer**

First quantify: how large is n, how often are insertions versus reads, and where do insertions happen? For small n (hundreds to a few thousand), a plain array-backed list is usually fastest overall, because shifting contiguous memory is cheap. If insertions are mostly at the ends, use a circular buffer or deque. If they're at arbitrary positions and n is large, consider a balanced tree or a rope / gap buffer (as text editors do), or keep an append-only array plus an index that defines order. Often the best answer is to separate the write model (append-only log) from a read model (an array rebuilt or patched in the background). Benchmark the realistic mix before committing.

---

### Q2. Explain how AI tensors are represented as arrays, and why contiguity and strides matter for mobile inference.

**Answer**

A tensor is a flat buffer plus a shape and strides; element `[i, j, k]` lives at `i × s0 + j × s1 + k × s2`. Contiguous tensors can be reshaped without copying and read sequentially, which uses the cache and SIMD units well. Operations like transpose change only the strides, leaving the data non-contiguous; kernels then either handle strided access slowly or require a copy, costing memory and time. On mobile, that means choosing the data layout your runtime and accelerator expect (for example NHWC vs NCHW), avoiding needless layout conversions between operations, and reusing preallocated buffers for inputs and outputs.

---

### Q3. Your team's analytics screen recomputes range totals from raw arrays on every load. How would you redesign it?

**Answer**

Measure the query pattern: how many range queries per load, over what data size, and how often the underlying data changes. If data is mostly historical and queries are numerous, precompute prefix sums (or per-day, per-week aggregates) once when data is finalized, persist them, and answer each query in O(1). If data changes frequently with interleaved queries, use a Fenwick tree for O(log n) updates and queries. Move precomputation off the main thread or to the server, keep the aggregates in compact primitive arrays, and add a benchmark with production-scale data to confirm the dashboard's load time.

# Heap — Interview Questions

## Beginner

1. What is a heap?
2. What's the difference between a min-heap and a max-heap?
3. How is a heap stored in an array?
4. What are the costs of peek, insert, and extract in a binary heap?
5. Is a heap the same as heap memory?

## Intermediate

1. Walk through inserting an element into a min-heap.
2. Walk through extracting the minimum from a min-heap.
3. How do you find the k largest elements of a large stream?
4. Why is building a heap with heapify O(n) rather than O(n log n)?
5. Why does printing a `PriorityQueue` not show sorted order?

## Senior

1. How do you maintain a running median?
2. How do you merge k sorted lists efficiently?
3. Compare a heap with a sorted set (`TreeSet`) and with sorting.
4. What happens if you change an element's priority while it's in a heap, and how do you handle priority changes?
5. How does heapsort work, and why isn't it the default library sort?

## Staff Engineer

1. Design a live "top 10" leaderboard for a quiz with 50,000 participants.
2. How would you compute p50, p95, and p99 latency on device for performance monitoring?
3. Design top-k nearest-neighbor retrieval for an on-device AI tutor with 200,000 embedded passages.

---

# Model Interview Answers

## Beginner

### Q1. What is a heap?

**Answer**

A heap is a binary tree in which each parent is ordered relative to its children — smaller in a min-heap, larger in a max-heap — so the root is always the minimum or maximum. It's a complete tree, filled level by level from the left, which lets it be stored in a plain array. It gives O(1) access to the root and O(log n) insertion and removal, and it's the usual implementation of a priority queue.

---

### Q2. What's the difference between a min-heap and a max-heap?

**Answer**

In a min-heap, every parent is less than or equal to its children, so the root holds the smallest element. In a max-heap, every parent is greater than or equal to its children, so the root holds the largest. The algorithms are identical except for the comparison direction; in Kotlin, `PriorityQueue()` is a min-heap and `PriorityQueue(compareByDescending { it })` a max-heap.

---

### Q3. How is a heap stored in an array?

**Answer**

The tree is written level by level into the array: the root at index 0, its children at 1 and 2, their children at 3–6, and so on. For the element at index i, the children are at 2i + 1 and 2i + 2, and the parent is at (i − 1) / 2 using integer division. Because the tree is complete, there are no gaps and no pointers are needed, which makes heaps compact and cache-friendly.

---

### Q4. What are the costs of peek, insert, and extract in a binary heap?

**Answer**

Peek is O(1) because the minimum (or maximum) is always at index 0. Insert and extract are O(log n): each moves one element along a single path between the root and a leaf, and a complete binary tree of n elements has about log₂ n levels — 20 for a million elements. Building a heap from n elements at once is O(n), and finding an arbitrary element is O(n).

---

### Q5. Is a heap the same as heap memory?

**Answer**

No. Heap memory is the region where a program allocates objects at runtime, managed by a garbage collector or reference counting. The heap data structure is a tree-shaped arrangement of values that keeps the minimum or maximum at the top. They simply share a name. A heap data structure's array itself is usually allocated in heap memory, which adds to the confusion.

---

## Intermediate

### Q1. Walk through inserting an element into a min-heap.

**Answer**

Append the element at the end of the array, which is the next free position in the bottom level, keeping the tree complete. Then sift up: compare it with its parent at (i − 1) / 2, and if it's smaller, swap them and continue from the parent's position. Stop when the parent is smaller or equal, or when the element reaches the root. For example, inserting 1 into `[3, 5, 8]` gives `[3, 5, 8, 1]` → swap with 5 → `[3, 1, 8, 5]` → swap with 3 → `[1, 3, 8, 5]`. At most log₂ n swaps.

---

### Q2. Walk through extracting the minimum from a min-heap.

**Answer**

Save the root, which is the minimum. Move the last element of the array into the root position and shrink the array by one. Then sift down: compare the element with its children and, if it's larger than the smaller child, swap with that child and continue. Stop when it's no larger than both children or it reaches a leaf. Swapping with the smaller child keeps the heap property between siblings. The cost is O(log n).

---

### Q3. How do you find the k largest elements of a large stream?

**Answer**

Keep a min-heap of at most k elements. For each new element, if the heap has fewer than k, add it; otherwise compare it with the root — the smallest of the current top k — and if it's larger, replace the root and sift down. At the end, the heap holds the k largest. Time is O(n log k) and memory O(k), regardless of stream length, so it works on unbounded streams. For the k smallest, use a max-heap of size k.

---

### Q4. Why is building a heap with heapify O(n) rather than O(n log n)?

**Answer**

Heapify sifts down each non-leaf node, starting from the last one and moving back to the root. The cost of sifting a node is its height, not log n. About half the nodes are leaves (height 0), a quarter have height 1, an eighth height 2, and so on; only the root has height log n. Summing n/2^(h+1) × h over all heights gives at most n, so the total is O(n). Inserting one by one is O(n log n) because each new element may travel the full height.

---

### Q5. Why does printing a `PriorityQueue` not show sorted order?

**Answer**

`toString()` and iteration walk the underlying array, which only satisfies the heap property: parents before children, siblings in any order. `[1, 3, 2, 5, 9, 8]` is a valid min-heap but isn't sorted. Only the root is guaranteed to be the minimum. To get sorted output, repeatedly call `poll()` (destructive, O(n log n)) or copy and sort. This catches many developers out when debugging.

---

## Senior

### Q1. How do you maintain a running median?

**Answer**

Use two heaps: a max-heap holding the lower half of the values and a min-heap holding the upper half. Insert each new value into the lower heap if it's at most the lower heap's top, otherwise into the upper heap, then rebalance so the lower heap has the same number of elements as the upper heap or one more. The median is the lower heap's top (odd count) or the average of both tops (even count). Each insertion is O(log n) and reading the median is O(1). For a sliding window, you also need deletions — use lazy deletion or a balanced tree multiset.

---

### Q2. How do you merge k sorted lists efficiently?

**Answer**

Put the first element of each list into a min-heap, along with which list it came from. Repeatedly extract the minimum, append it to the output, and insert the next element from the same list. The heap never holds more than k elements, so each of the N total elements costs O(log k), for O(N log k) overall, compared with O(N log N) for concatenating and sorting. It's how databases merge sorted runs and how apps can merge per-account timelines. Don't mutate a cursor's key while it's in the heap — poll, advance, and re-insert.

---

### Q3. Compare a heap with a sorted set (`TreeSet`) and with sorting.

**Answer**

A heap gives O(1) peek and O(log n) insert and extract in a compact array, allows duplicates, and builds in O(n), but it can't search, remove arbitrary elements, or iterate in order efficiently. A `TreeSet` gives O(log n) for everything, including arbitrary removal, neighbor queries, and ordered iteration, but uses a node per element and rejects comparator duplicates. Sorting gives the complete order in O(n log n) once and is best when the data is static and you need all of it ordered. Use a heap for "repeatedly take the best", a tree set when you need order and arbitrary updates, and a sort for one-off full orderings.

---

### Q4. What happens if you change an element's priority while it's in a heap, and how do you handle priority changes?

**Answer**

The heap's array position for the element was determined by its old priority; changing the key in place can leave a parent larger than its child, so subsequent operations return wrong results without any error. Handle priority changes by removing and re-inserting (`PriorityQueue.remove(o)` is O(n) because it must search), by lazy deletion — insert a new entry with the new priority and skip stale entries when they reach the top, using a version number — or with an indexed heap that tracks each element's position in a map and supports decrease-key in O(log n). Dijkstra implementations commonly use lazy deletion.

---

### Q5. How does heapsort work, and why isn't it the default library sort?

**Answer**

Heapsort builds a max-heap in place with heapify (O(n)), then repeatedly swaps the root — the maximum — with the last element of the heap, shrinks the heap by one, and sifts the new root down. After n − 1 steps the array is sorted ascending. It's O(n log n) in the worst case with O(1) extra memory. Libraries usually prefer other algorithms because heapsort isn't stable (equal elements may be reordered), and its sift-downs jump between distant array positions, which is cache-unfriendly; tuned quicksort, merge sort, or hybrid sorts like TimSort and introsort run faster in practice, and introsort falls back to heapsort only to guarantee the worst case.

---

## Staff Engineer

### Q1. Design a live "top 10" leaderboard for a quiz with 50,000 participants.

**Answer**

Scores change continuously, so a size-10 heap alone isn't enough: a participant already in the top 10 may change score, and someone outside may overtake them. Keep authoritative scores on the server in a structure that supports O(log n) updates and ordered range reads — a Redis sorted set (`ZINCRBY`, `ZREVRANGE 0 9`) or an in-memory balanced tree keyed by (score, time reached, user ID). Compute the top 10 once per tick (for example every second) and broadcast it to all clients, rather than per answer, to bound fan-out; send each participant their own rank separately. Clients render the snapshot and animate changes. Validate answers server-side to prevent tampering, load-test the burst at each question's deadline, and monitor update latency and broadcast size.

---

### Q2. How would you compute p50, p95, and p99 latency on device for performance monitoring?

**Answer**

Exact percentiles over everything require storing all samples. For a bounded recent window, keep samples in a ring buffer and sort a copy when reporting (cheap for a few thousand samples), or use two heaps for a running median. For long sessions, use a fixed-bucket histogram with logarithmic bucket boundaries: recording is O(1) and allocation-free, memory is constant, and percentiles are estimated from cumulative counts with bounded relative error; histograms also merge across devices on the server, which percentiles don't. Mergeable sketches such as t-digest or DDSketch give tighter guarantees. Record on the hot path with O(1) work, aggregate off the main thread, upload summaries per screen and app version, and validate the instrumentation's overhead with benchmarks.

---

### Q3. Design top-k nearest-neighbor retrieval for an on-device AI tutor with 200,000 embedded passages.

**Answer**

A brute-force scan computes similarity with every embedding and keeps the best k in a bounded min-heap (by similarity): O(N × d) time and O(k) extra memory. With 200,000 passages at 384 dimensions, quantizing embeddings to 8-bit integers cuts memory roughly fourfold versus 32-bit floats and speeds up dot products with SIMD; scanning on a background thread may then be fast enough. If latency is too high, use an approximate index (HNSW graph or IVF clustering) that visits only a fraction of the vectors, still keeping candidates in a heap, trading a little recall for speed. Precompute and memory-map the index, update it incrementally when content changes, and measure recall against brute force, query latency on low-end devices, memory, and battery impact before choosing.

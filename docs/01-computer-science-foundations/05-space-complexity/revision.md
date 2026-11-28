# Space Complexity — Revision Sheet

## Remember These Concepts

* Space complexity describes how memory grows with input size, in Big O.
* Auxiliary space = extra memory the algorithm creates; "O(1) space" usually means auxiliary.
* Peak live memory decides crashes; allocation churn decides GC work. Space complexity is about peak.
* Time adds across phases; space takes the max — if earlier phases release their memory.
* Hidden memory: copies, intermediate collections, boxing, closures, recursion stack.
* Constants matter on mobile: `ArrayList<Int>` ≈ 5× `IntArray`; bitset ≈ 1/8 of `BooleanArray`.
* Trade memory for time with sets, indexes, caches; trade time for memory with streaming and recomputation.
* Stream or page anything that grows with time or customer size.
* Every growing collection needs a bound: size limit, time window, or LRU.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Input space | Memory used by the data passed in |
| Auxiliary space | Extra memory the algorithm allocates |
| Peak live memory | Most memory alive at one moment |
| Allocation churn | Total bytes allocated over time |
| Retained size | Memory freed if an object were collected |
| In-place algorithm | Uses O(1) auxiliary space by modifying the input |
| Streaming | Processing data one piece at a time without holding all of it |
| Lazy sequence | Pipeline that processes one element through all steps at a time |
| Rolling array | Keeping only the last few results instead of a full table |
| Bitset | One bit per boolean value |
| Bloom filter | Bit array for approximate membership: "definitely not" or "maybe" |
| KV cache | Per-token keys and values stored by an LLM during generation |

## Key Formulas / Rules

```
Total space        = input + auxiliary
Sequential phases  → space = max(phase peaks), time = sum
Recursion          → O(depth) stack
Bloom filter       ≈ −ln(p) / (ln 2)² bits per key   (1% → ≈ 9.6 bits)
KV cache bytes     = 2 × layers × KV heads × head size × tokens × bytes per value
Bitmap bytes       = width × height × 4   (ARGB_8888)
```

## Related Chapters

* [01 – Memory Fundamentals](../01-memory-fundamentals/README.md) — RAM limits, process death, image memory
* [03 – Stack vs Heap](../03-stack-vs-heap/README.md) — recursion stack and allocation rate
* [04 – Big O](../04-big-o/README.md) — the notation, and the time side of each trade-off
* [06 – References](../06-references/README.md) — sharing vs copying, and what keeps memory alive

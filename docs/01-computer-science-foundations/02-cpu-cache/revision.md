# CPU Cache — Revision Sheet

## Remember These Concepts

* RAM is hundreds of CPU cycles away — the memory wall. Caches hide most of that latency.
* Caches work because of temporal locality (reuse) and spatial locality (neighbors).
* Data moves in cache lines: 64 bytes on most cores, 128 bytes on recent Apple cores.
* The hierarchy is L1 → L2 → L3 / system-level cache → RAM; each level is bigger and slower.
* Set-associative caches split an address into tag, set index, and byte offset.
* Prefetchers hide latency for sequential and strided access, but not for pointer chasing.
* Big-O doesn't change; the constant factor can change by 10× or more.
* Contiguous primitive data beats pointer-heavy data in hot loops.
* False sharing: threads writing different variables on the same line slow each other down.
* On phones, cache-friendly code is faster on low-end devices and uses less battery.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Cache hit / miss | Data found / not found in a cache level |
| Cache line | Fixed-size block moved between cache levels |
| Memory wall | The growing gap between CPU speed and RAM latency |
| SRAM / DRAM | Fast, expensive cache memory / dense, cheaper main memory |
| Set-associative | Each address maps to one set and may use any way within it |
| Tag / index / offset | Address parts identifying the block, the set, and the byte |
| Eviction | Removing a line (usually approximately least recently used) to make room |
| Write-back | Writes update the cache and mark the line dirty; RAM updated on eviction |
| Prefetcher | Hardware that fetches upcoming lines before they are requested |
| Cache coherence (MESI) | Protocol keeping each core's copy of a line consistent |
| False sharing | Independent variables on one line, written by different cores |
| Working set | The data a piece of code actively touches |
| AoS / SoA | Array of structures (objects) / structure of arrays (columns) |
| AMAT | Average memory access time |

## Key Formulas / Rules

```
AMAT        = hit time + miss rate × miss penalty
Sets        = cache size ÷ (line size × ways)
Offset bits = log2(line size)        Index bits = log2(sets)
Ints per 64-byte line = 16           Doubles per 64-byte line = 8
Rule: walk memory in the order it is laid out
```

## Related Chapters

* [01 – Memory Fundamentals](../01-memory-fundamentals/README.md) — RAM, addresses, and the memory hierarchy
* [03 – Stack vs Heap](../03-stack-vs-heap/README.md) — where objects live, and why scattered objects miss more
* [04 – Big O](../04-big-o/README.md) — what Big-O measures and what it hides
* [07 – Concurrency Basics](../07-concurrency-basics/README.md) — coherence, contention, and shared state

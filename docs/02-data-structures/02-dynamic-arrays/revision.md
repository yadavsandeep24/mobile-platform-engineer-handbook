# Dynamic Arrays — Revision Sheet

## Remember These Concepts

* A dynamic array = a fixed backing array + spare capacity.
* size = elements used; capacity = backing array length; size ≤ capacity.
* Append with room: O(1). Append when full: allocate ×factor, copy, write — O(n).
* Geometric growth → amortized O(1) appends; additive growth → O(n²) total.
* Java/Kotlin `ArrayList` grows 1.5× from 10; C++ vector 1.5–2×; Swift roughly 2×.
* Spare capacity: up to ~33% (1.5×) or ~50% (2×); resize peak ≈ 2.5n.
* Front insert/remove is O(n) — use a deque for queues.
* Modifying during for-each → `ConcurrentModificationException` / `Error`.
* `list + item` in a loop is O(n²); build mutably, expose read-only.
* Reserve capacity when the size is known; cap lists that grow with time.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Backing array | The fixed array a dynamic array stores elements in |
| Size | Number of elements in use |
| Capacity | Length of the backing array |
| Growth factor | Multiplier applied on resize (1.5×, 2×) |
| Amortized cost | Average cost per operation over a sequence |
| Resize | Allocate a larger array and copy elements |
| Thrashing | Repeated grow/shrink at a boundary |
| Hysteresis | Shrinking at a lower threshold (¼) than growing (full) |
| Circular buffer / deque | Array with a moving head; O(1) at both ends |
| Fail-fast iterator | Iterator that throws on concurrent structural modification |
| Copy-on-write | Shared buffer copied on first mutation (Swift) |

## Key Formulas / Rules

```
Doubling: copies for n appends < 2n; total work < 3n         → amortized O(1)
Factor r: copies per element ≈ 1 / (r − 1)                   (1.5× → ~2, 2× → ~1)
Additive +k: copies ≈ n² / (2k)                               → O(n²) total
ArrayList: new = old + old/2; first capacity 10
100,000 appends (ArrayList): 24 resizes, ~213,000 copies
Resize peak ≈ (1 + r) × n slots
Shrink at ¼ full, not ½
```

## Related Chapters

* [Arrays](../01-arrays/README.md) — the fixed array underneath
* [Linked List](../03-linked-list/README.md) — the other way to grow a sequence
* [04 – Big O](../../01-computer-science-foundations/04-big-o/README.md) — amortized analysis
* [05 – Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md) — peak memory and spare capacity

# Arrays — Revision Sheet

## Remember These Concepts

* An array is fixed-size, contiguous, same-type, and indexed from 0.
* Access and update are O(1): address = base + index × size.
* Middle insert/delete shifts elements: O(n). End operations (with capacity): O(1).
* Unsorted search is O(n); binary search on sorted arrays is O(log n).
* Out-of-bounds access throws in Kotlin, traps in Swift, throws in Dart, returns `undefined` in JS.
* 2D data: array of arrays (jagged) or flattened row-major (`r * cols + c`).
* Primitive arrays hold values; object arrays hold references.
* Techniques: prefix sums, two pointers, binary search, ring buffers, sparse arrays.
* JVM arrays compare by identity — use `contentEquals`.
* Tensors are flat arrays with a shape and strides.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Index | Zero-based position of an element |
| Contiguous | Stored in adjacent memory |
| Bounds check | Verifying `0 ≤ i < length` before access |
| Row-major | Rows stored one after another |
| Jagged array | Array of arrays with different row lengths |
| Prefix sum | Running total enabling O(1) range sums |
| Two pointers | Two indexes moving through an array |
| Ring buffer | Fixed array reused circularly with modulo |
| Sparse array | Stores only used indexes (sorted keys + values) |
| Stride | Distance in the buffer for one step along a dimension |

## Key Formulas / Rules

```
address(i)        = base + i × elementSize
2D index          = row × cols + col
row, col          = index / cols, index % cols
prefix[i+1]       = prefix[i] + a[i]
sum(a[l..r])      = prefix[r+1] − prefix[l]
ring slot         = count % capacity
tensor index      = Σ index_d × stride_d
Insert at i       → shift from the end backwards
```

## Related Chapters

* [01 – Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) — contiguous memory and address arithmetic
* [02 – CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md) — why array iteration is fast
* [Dynamic Arrays](../02-dynamic-arrays/README.md) — how growable lists are built on fixed arrays
* [Prefix Sum](../../03-algorithms/05-prefix-sum/README.md) and [Two Pointers](../../03-algorithms/04-two-pointers/README.md) — array techniques in depth

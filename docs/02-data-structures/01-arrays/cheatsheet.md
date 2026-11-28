# Arrays — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Array | Fixed-size, contiguous, same-type, 0-indexed |
| Access | O(1) via address arithmetic |
| Middle insert/delete | O(n) shifting |
| Search | O(n) unsorted · O(log n) sorted |
| 2D | Array of arrays, or flattened row-major |
| Primitive vs object | Values vs references in the slots |

## Key Formulas

```
address = base + i × size
2D: index = r × cols + c      r = index / cols, c = index % cols
prefix sum: sum(l..r) = prefix[r+1] − prefix[l]
ring buffer: slot = count % capacity
```

## Complexity Quick Reference

| Operation | Time | Extra space |
| --------- | ---: | ----------: |
| Access / update | O(1) | O(1) |
| Traverse | O(n) | O(1) |
| Linear search | O(n) | O(1) |
| Binary search (sorted) | O(log n) | O(1) |
| Insert / delete at end (capacity) | O(1) | O(1) |
| Insert / delete at index i | O(n − i) | O(1) |
| Unordered delete (swap with last) | O(1) | O(1) |
| Copy / resize | O(n) | O(n) |
| Build prefix sums / range query | O(n) / O(1) | O(n) |
| Reverse in place | O(n) | O(1) |

## Platform Arrays

| Platform | Fixed, contiguous values | Notes |
| -------- | ------------------------ | ----- |
| Kotlin | `IntArray`, `LongArray`, `FloatArray`, `ByteArray` | `Array<T>` holds references; compare with `contentEquals` |
| Android | `SparseArray`, `SparseIntArray`, `Bitmap.getPixels(IntArray)` | Sparse = sorted keys, O(log n) |
| Dart | `Int32List`, `Float32List`, `Uint8List`, `List.filled(growable: false)` | `==` is identity; use `listEquals` |
| Swift | `[Int]`, `ContiguousArray`, `withUnsafeBufferPointer` | Value type, copy-on-write; out-of-range traps |
| JavaScript | `Int32Array`, `Float32Array`, `Uint8Array` | Plain arrays can have holes; reads past end → `undefined` |

## Production Checklist

- [ ] Use arrays for numbered, dense, mostly-read data
- [ ] Primitive arrays for numeric data in hot paths (no boxing)
- [ ] 1-based human numbers converted to 0-based indexes in one place
- [ ] Loops use `indices` / `until` — no `<=` off-by-one
- [ ] Internal arrays returned as copies or read-only views
- [ ] Ring buffers for "last N"; prefix sums for repeated range queries
- [ ] Sparse structures when most slots would be empty
- [ ] Compare array contents with `contentEquals` / `listEquals`, not `==`

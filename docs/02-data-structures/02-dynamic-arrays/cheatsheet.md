# Dynamic Arrays — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Dynamic array | Fixed backing array with spare capacity |
| Size / capacity | Used slots / total slots |
| Append | O(1) amortized; O(n) on resize |
| Growth | Geometric (×1.5, ×2) — never +k |
| Spare memory | ≤ ~33% (1.5×), ≤ ~50% (2×) |
| Resize peak | ≈ 2.5n slots (1.5×) |
| Queue | Use a deque, not `removeAt(0)` |

## Growth by Platform

| Platform | Type | Growth | Reserve capacity |
| -------- | ---- | ------ | ---------------- |
| Kotlin / Java | `ArrayList` | 1.5×, starts at 10 | `ArrayList(n)`, `ensureCapacity`, `buildList(n)` |
| Swift | `Array` | ~2× | `reserveCapacity(n)` |
| Dart | `List` (growable) | Geometric | — (`List.filled` / `List.generate` if size known) |
| JavaScript | `Array` | Geometric | — (typed arrays if size fixed) |
| C++ | `std::vector` | 2× (libstdc++/libc++), 1.5× (MSVC) | `reserve(n)` |

## Key Formulas

```
Copies per element ≈ 1 / (r − 1)
Additive +k → n² / (2k) copies
Doubling → < 3n total work
```

## Complexity Quick Reference

| Operation | Time |
| --------- | ---: |
| `get` / `set` | O(1) |
| `add` at end | O(1) amortized |
| `add(i, x)` / `removeAt(i)` | O(n − i) |
| `removeLast` | O(1) |
| `contains` / `indexOf` | O(n) |
| Deque `addFirst` / `removeFirst` | O(1) amortized |
| `list + item` (immutable) | O(n) |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| `removeAt(0)` in a loop | `ArrayDeque.removeFirst()` |
| Remove inside for-each | `removeAll { }`, `removeWhere`, `iterator.remove()` |
| `list = list + item` in a loop | `buildList { }`, or mutate privately |
| Many resizes for a known size | Pass a capacity hint |
| Huge capacity kept after removals | `trimToSize()` / new list |
| Unbounded queue or log | Cap it; flush or drop |
| `ArrayList<Int>` for big numeric data | `IntArray` or a primitive growable list |

## Production Checklist

- [ ] Capacity hints wherever the final size is known
- [ ] Queues use deques or circular buffers
- [ ] No structural modification inside for-each loops
- [ ] Immutable results built with `buildList` / one pass, not repeated copies
- [ ] Lists that grow over time have a cap
- [ ] Large buffers (AI, media) preallocated, not grown mid-operation
- [ ] Hot paths reuse a cleared list instead of allocating new ones

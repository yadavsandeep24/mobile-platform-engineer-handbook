# Coding Interviews — Cheat Sheet

## At a Glance

| Step | Do | Say |
| ---- | -- | --- |
| 1. Clarify | Size, order, empty, duplicates, return type | "Let me make sure I understand…" |
| 2. Examples | One normal, one edge case | "For this input I'd expect…" |
| 3. Brute force | Simplest correct idea + its cost | "This is O(n²) because…" |
| 4. Optimize | Find repeated work; pick a structure | "The repeated question is…" |
| 5. Code | Small named pieces | "I'll handle the empty case first." |
| 6. Test | Trace line by line, then edges | "Now the map holds…" |
| 7. Analyze | Time, space, follow-ups | "O(n) time, O(u) space…" |

## Pattern Picker

| Signal | Technique | Complexity |
| ------ | --------- | ---------: |
| Sorted input, pair sum | Binary search / two pointers | O(log n) / O(n) |
| Contiguous range, time window | Sliding window | O(n) |
| Seen before, counts, duplicates | HashMap / HashSet | O(n) avg |
| Top k, k smallest | Heap of size k | O(n log k) |
| Dependencies, grid, shortest path | BFS / DFS / topological sort | O(V + E) |
| Count ways, minimum cost | Dynamic programming | varies |
| Recently used, evict oldest | HashMap + doubly linked list | O(1) per op |
| Intervals, clashes | Sort by start, sweep | O(n log n) |

## Constraints → Target

| Largest n | Target |
| --------: | ------ |
| ~10 | O(n!) |
| ~20 | O(2ⁿ) |
| ~500 | O(n³) |
| ~5,000 | O(n²) |
| 10⁵–10⁶ | O(n log n) / O(n) |
| 10⁹+ | O(log n) / O(1) |

## Standard Library Quick Reference

| Need | Kotlin | Dart | Swift | TypeScript |
| ---- | ------ | ---- | ----- | ---------- |
| Hash map | `HashMap` | `Map` | `Dictionary` | `Map` |
| Hash set | `HashSet` | `Set` | `Set` | `Set` |
| Deque | `ArrayDeque` | `ListQueue` | `Array` (or a ring buffer) | `Array` (`shift` is O(n)) |
| Heap | `PriorityQueue` | `package:collection` | write one | write one |
| Sorted map | `TreeMap` | `SplayTreeMap` | — | — |

## Production Checklist (for your interview code)

- [ ] Clarified input size, order, empty input and return type before coding
- [ ] Stated the brute force and its complexity
- [ ] No `!!`, force unwraps or unchecked casts
- [ ] Money in integer minor units
- [ ] Traced one example and at least two edge cases
- [ ] Stated time and space complexity with reasons
- [ ] Mobile practical: cancellation, lifecycle cleanup, main-thread safety handled

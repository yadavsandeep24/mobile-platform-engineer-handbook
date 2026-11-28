# Heap — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Structure | Complete binary tree in an array |
| Property | Parent ≤ children (min-heap) |
| Peek | O(1) |
| Insert / extract | O(log n) |
| Build | O(n) |
| Classic uses | Top k, running median, k-way merge, scheduling, heapsort |

## Complexity Quick Reference

| Operation | Binary heap | TreeSet | Sorted array |
| --------- | ----------: | ------: | -----------: |
| peek min | O(1) | O(log n) | O(1) |
| insert | O(log n) | O(log n) | O(n) |
| extract min | O(log n) | O(log n) | O(1)* |
| build | O(n) | O(n log n) | O(n log n) |
| remove arbitrary | O(n) | O(log n) | O(n) |
| top k of n stream | O(n log k) | O(n log k) | — |

\* descending order, removing from the end

## Heaps by Platform

| Platform | Type | Notes |
| -------- | ---- | ----- |
| Kotlin / Android | `PriorityQueue` | Min-heap; `compareByDescending` for max |
| Dart / Flutter | `HeapPriorityQueue` (`package:collection`) | `first`, `removeFirst` |
| Swift / iOS | `Heap` (Swift Collections) | Min-max heap: `popMin`, `popMax` |
| JS / React Native | Write a ~30-line class | Comparator-based |

## Production Checklist

- [ ] Bound top-k heaps at k elements
- [ ] Use a min-heap for the k largest, a max-heap for the k smallest
- [ ] Don't mutate priorities in place — remove/re-insert or use lazy deletion
- [ ] Don't rely on heap iteration order
- [ ] Comparators don't subtract (overflow); ties handled where order matters
- [ ] Heapify when you have all elements up front

# Heap — Revision Sheet

## Remember These Concepts

* Heap property: parent ≤ children (min-heap) or ≥ (max-heap); root = min/max.
* Complete binary tree stored in an array — no pointers.
* Insert = append + sift up; extract = move last to root + sift down (smaller child).
* peek O(1); insert/extract O(log n); heapify O(n); search O(n).
* Top k largest: min-heap of size k → O(n log k) time, O(k) memory.
* Running median: max-heap (lower half) + min-heap (upper half).
* Merge k sorted lists: heap of cursors → O(N log k).
* Iteration order isn't sorted; never mutate a key inside a heap.
* Heapsort: in place, O(n log n), not stable.
* Unrelated to heap memory.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Min-heap / max-heap | Root is the smallest / largest |
| Complete binary tree | All levels full except the last, filled left to right |
| Sift up / sift down | Restore the heap property after insert / extract |
| Heapify | Build a heap from an array in O(n) |
| Bounded heap | Heap capped at k elements |
| Min-max heap | Heap with O(1) access to both min and max |
| Lazy deletion | Skip stale entries when they reach the top |
| Decrease-key | Lower an element's priority in an indexed heap |
| Heapsort | Sort by repeatedly extracting the max |

## Key Formulas / Rules

```
left = 2i + 1      right = 2i + 2      parent = (i − 1) / 2
last non-leaf = n / 2 − 1
height = ⌊log₂ n⌋
top k largest:  if size < k push; else if x > peek: poll, push
running median: balance so |low| − |high| ∈ {0, 1}
```

## Related Chapters

* [Priority Queue](../14-priority-queue/README.md) — the heap as a scheduler
* [TreeSet](../12-treeset/README.md) — ordered alternative with arbitrary removal
* [Deque](../08-deque/README.md) — sliding-window max without a heap
* [Graph](../16-graph/README.md) — Dijkstra's algorithm uses a heap

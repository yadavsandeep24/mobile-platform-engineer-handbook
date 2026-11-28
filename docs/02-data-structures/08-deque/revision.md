# Deque — Revision Sheet

## Remember These Concepts

* A deque (double-ended queue, "deck") adds and removes at both ends in O(1).
* Stack = one end; queue = add at one end, remove at the other.
* Ring buffer deque: `addFirst` moves head backwards with `(head − 1 + C) % C`.
* Doubly linked deque: O(1) ends and O(1) removal of a held node.
* Bounded history: `addLast`, and `removeFirst` when over capacity.
* Moving average: running sum + deque → O(1) per update.
* Time windows: expire from the front, append at the back.
* Monotonic deque: sliding window max/min in O(n).
* Work stealing: owner uses one end, thieves the other.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Deque | Double-ended queue |
| Ring buffer | Circular array with wrapping head index |
| Bounded deque | Capped size; oldest items dropped |
| Sliding window | The last k items or last T seconds |
| Monotonic deque | Deque kept in increasing or decreasing order |
| Dominated value | One that can never be the answer again |
| Work stealing | Idle workers take tasks from busy workers' deques |
| Velocity check | Limit on events per time window |

## Key Formulas / Rules

```
addFirst:    head = (head − 1 + C) % C; items[head] = x
back index:  (head + size − 1) % C
window max:  pop back while v[back] <= v[i]; push i; pop front if front <= i − k
window min:  pop back while v[back] >= v[i]
time window: while front <= t − T: removeFirst; addLast(t)
moving avg:  sum += new; if size > k: sum −= removeFirst
```

## Related Chapters

* [Stack](../06-stack/README.md) — one end
* [Queue](../07-queue/README.md) — ring buffers
* [Doubly Linked List](../04-doubly-linked-list/README.md) — linked deques
* [HashMap](../09-hashmap/README.md) — LRU cache = map + linked deque
* [Heap](../13-heap/README.md) — the alternative for rolling maxima

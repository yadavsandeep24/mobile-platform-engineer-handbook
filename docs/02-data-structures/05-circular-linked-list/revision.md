# Circular Linked List — Revision Sheet

## Remember These Concepts

* The last node's `next` points to the first — no `null` at the end.
* Keep `tail`; the head is `tail.next` → O(1) access to both ends.
* Insert: `x.next = tail.next; tail.next = x` (+ `tail = x` for the back).
* Rotate: `tail = tail.next` — O(1), nothing unlinked.
* Stop traversal on returning to the start (do-while); handle empty and single-node lists.
* Circular doubly linked lists need only one sentinel (Linux `list_head`).
* Round robin, turn-taking, carousels, rolling caches are circular behaviors.
* For fixed sets, use an array with `index % size`; for "last N", a ring buffer.
* Under ARC, a circular list is a retain cycle — break it before discarding.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Circular linked list | Last node links back to the first |
| Tail reference | Pointer to the last node; first = `tail.next` |
| Rotate | Move the front item to the back |
| Round robin | Serving members in a repeating cycle |
| Weighted round robin | Turns in proportion to weights |
| Smooth weighted round robin | Interleaves weighted turns evenly (nginx) |
| Josephus problem | Eliminate every k-th member of a circle |
| Ring buffer | Fixed array with wrapping indexes |
| Sliding-window attention | Each token attends to the last W tokens |
| Rolling buffer cache | KV cache slot = token index mod W |

## Key Formulas / Rules

```
first = tail.next
insert: x.next = tail.next; tail.next = x; (back: tail = x)
remove first: if tail.next == tail → tail = null else tail.next = tail.next.next
rotate: tail = tail.next
circular index: i % size        (Math.floorMod for possibly negative i)
Josephus (0-based): J(1)=0, J(n)=(J(n−1)+k) mod n
rolling cache slot = token % W
```

## Related Chapters

* [Linked List](../03-linked-list/README.md) — the linear version and cycle detection
* [Doubly Linked List](../04-doubly-linked-list/README.md) — sentinels and O(1) removal
* [Arrays](../01-arrays/README.md) — ring buffers and modulo indexing
* [Queue](../07-queue/README.md) — circular buffers as queues

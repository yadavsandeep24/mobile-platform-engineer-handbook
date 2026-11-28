# Linked List — Revision Sheet

## Remember These Concepts

* A singly linked list is a chain of nodes: `value` + `next`; the last `next` is null.
* Keep `head` (and `tail` for O(1) appends) correct in every operation.
* O(1): insert/remove at head, insert after a node you hold, append with a tail.
* O(n): access by index, search, removing a node without its predecessor (singly).
* "O(1) insert" assumes you already hold the node — finding it is O(n).
* Relink in order: `x.next = b.next`, then `b.next = x`.
* Sentinel nodes remove head special cases; fast/slow pointers find middles and cycles.
* Nodes cost ~16–24 bytes each and are scattered → iteration up to ~60× slower than arrays.
* Linked lists live inside message queues, free lists, LRU caches, React hooks.
* Default to arrays and deques; use linked structures for specific mechanics.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Node | Object holding a value and a `next` reference |
| Head / tail | First / last node |
| Singly linked | Each node points only forward |
| Sentinel (dummy) node | Permanent node before the first real node |
| Traversal | Following `next` from the head |
| Intrusive list | Elements contain their own link fields |
| Free list | Linked list of reusable objects or memory blocks |
| Fast/slow pointers | Two pointers moving at different speeds |
| Floyd's algorithm | Cycle detection with fast/slow pointers |
| Back-pointer chain | Nodes pointing to parents, sharing prefixes |

## Key Formulas / Rules

```
Insert at head:     node.next = head; head = node
Insert after b:     x.next = b.next; b.next = x        (order matters)
Remove after a:     a.next = a.next.next
Reverse:            next = curr.next; curr.next = prev; prev = curr; curr = next
Middle:             slow += 1, fast += 2 → slow at middle when fast ends
Cycle:              fast meets slow (compare identity)
Node size (ART):    ~16 bytes singly, ~24 bytes java.util.LinkedList
```

## Related Chapters

* [Dynamic Arrays](../02-dynamic-arrays/README.md) — the array-based alternative
* [Doubly Linked List](../04-doubly-linked-list/README.md) — O(1) removal and LRU caches
* [02 – CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md) — why pointer chasing is slow
* [Fast & Slow Pointers](../../03-algorithms/06-fast-slow-pointer/README.md) — the technique in depth

# Linked List — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Node | `value` + `next` |
| Head / tail | First / last node; null when empty |
| Strength | O(1) splice with a node handle; no shifting or resizing |
| Weakness | O(n) index access; cache-unfriendly; per-node overhead |
| Sentinel | Dummy first node — no head special case |
| Fast/slow | Middle, cycle detection, k-th from end |

## Complexity Quick Reference

| Operation | Singly linked | Dynamic array |
| --------- | ------------: | ------------: |
| Access by index | O(n) | O(1) |
| Search | O(n) | O(n) |
| Insert at head | O(1) | O(n) |
| Append (with tail) | O(1) | O(1) amortized |
| Insert after held node | O(1) | O(n) |
| Remove head | O(1) | O(n) |
| Remove held node | O(n) (needs predecessor) | O(n) |
| Reverse in place | O(n), O(1) space | O(n), O(1) space |

## Measured (Node.js, one machine)

| Workload | Array | Linked list |
| -------- | ----: | ----------: |
| Sum 1,000,000 | ~1 ms | ~2 ms in order · ~60–75 ms scattered |
| 50,000 front inserts | ~190 ms | ~0.5 ms |

## Key Formulas

```
x.next = b.next; b.next = x        ← insert after b
a.next = a.next.next               ← remove after a
Node ≈ 16 B (singly), 24 B (java.util.LinkedList)
```

## Where Linked Structures Live

| Platform | Example |
| -------- | ------- |
| Android | `MessageQueue` (sorted singly linked), `Message.obtain()` free list, `LruCache` via `LinkedHashMap` |
| Dart / Flutter | `dart:collection` `LinkedList` (intrusive, O(1) `unlink`) |
| Swift / iOS | No built-in list; releasing a long list frees every node at once (~40 ms per million nodes) |
| React / RN | Fibers (child/sibling/return), hooks list per component |
| AI | Beam-search back-pointers, BPE symbol lists |

## Production Checklist

- [ ] Default to `ArrayList` / `ArrayDeque` / `Array` / `List` for app collections
- [ ] Use linked structures only for O(1) self-removal, LRU, pools, shared tails, or time-ordered queues
- [ ] Callers hold node handles when O(1) removal is required
- [ ] Head, tail, and size updated correctly in empty and single-node cases
- [ ] Iterative (not recursive) traversal; very long lists released off the main thread
- [ ] Cycle detection or invariants where external code can relink nodes
- [ ] Benchmark at realistic n before choosing a list

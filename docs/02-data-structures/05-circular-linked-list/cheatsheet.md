# Circular Linked List — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Circular list | `last.next = first` |
| Reference kept | `tail` (first = `tail.next`) |
| Rotate | `tail = tail.next` |
| Traversal stop | Back at the start node |
| Edge cases | Empty (`tail == null`), single node (`tail.next == tail`) |
| Alternative | Array + `index % size`, ring buffer |

## Key Formulas

```
insertFront/Back: x.next = tail.next; tail.next = x; (back: tail = x)
removeFirst:      tail.next = tail.next.next   (or tail = null if single)
next item:        items[i++ % size]
Josephus:         J(n) = (J(n−1) + k) mod n
```

## Complexity Quick Reference

| Operation | Circular (tail) | Array + modulo |
| --------- | --------------: | -------------: |
| Next item / rotate | O(1) | O(1) |
| Insert front / back | O(1) | O(n) / O(1) amortized |
| Remove first | O(1) | O(n) (or O(1) with a moving head) |
| Remove last | O(n) singly · O(1) doubly | O(1) |
| Remove held node | O(n) singly · O(1) doubly | O(n) |
| Access by index | O(n) | O(1) |
| Josephus simulation | O(n × k) | — (recurrence O(n)) |

## Circular Patterns by Platform

| Platform | Pattern |
| -------- | ------- |
| Kotlin / Android | `ArrayDeque` rotation; `AtomicInteger` counter `% size`; `Int.MAX_VALUE` adapter count + modulo for carousels |
| Dart / Flutter | `ListQueue` rotation; `PageView.builder` without `itemCount` + modulo |
| Swift / iOS | Array + modulo; linked rings must break the cycle (`tail.next = nil`) |
| JS / React Native | Counter `% length`, adjusted on removal |
| AI | Rolling KV buffer (`token % W`), ring buffer of recent tokens |

## Production Checklist

- [ ] Prefer array + wrapping index for fixed or small sets
- [ ] Use a ring buffer for "last N" data
- [ ] Linked circles keep `tail` and handle empty / single-node cases
- [ ] Traversals stop on returning to the start (compare identity) or after `size` steps
- [ ] Rotation counters are atomic when shared across threads; `floorMod` against overflow
- [ ] Removing members keeps the rotation fair (adjust the index)
- [ ] Swift rings break the cycle in `deinit`

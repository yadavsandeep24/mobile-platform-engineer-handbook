# Deque — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Deque | Add/remove at both ends |
| Default implementation | Ring buffer |
| Pronunciation | "deck" — not "dequeue" |
| Classic uses | Bounded history, sliding windows, work stealing, chat paging |
| Window trick | Monotonic deque → O(n) |
| Trap | Negative modulo in `addFirst` |

## Complexity Quick Reference

| Operation | Ring buffer | Doubly linked |
| --------- | ----------: | ------------: |
| add at either end | O(1) amortized | O(1) |
| remove at either end | O(1) | O(1) |
| get(i) | O(1) | O(n) |
| remove held node | O(n) | O(1) |
| sliding window max (n items) | O(n) total | O(n) total |

## Deques by Platform

| Platform | Type | Front / back operations |
| -------- | ---- | ----------------------- |
| Kotlin / Android | `ArrayDeque` | `addFirst`, `addLast`, `removeFirst`, `removeLast` |
| Dart / Flutter | `ListQueue` | `addFirst`, `addLast`, `removeFirst`, `removeLast` |
| Swift / iOS | `Deque` (Swift Collections) | `prepend`, `append`, `popFirst`, `popLast` |
| JS / React Native | Ring buffer or array + head index | avoid `shift` / `unshift` on large arrays |

## Production Checklist

- [ ] Use the platform deque rather than a hand-written ring buffer
- [ ] Remove the **oldest** end when enforcing a cap
- [ ] Keep window aggregates incremental (sums, monotonic deques)
- [ ] Use a monotonic clock for time windows
- [ ] Bound every deque that grows with time
- [ ] Use map + linked deque (LRU) when items move within the sequence
- [ ] Synchronize or use concurrent deques across threads

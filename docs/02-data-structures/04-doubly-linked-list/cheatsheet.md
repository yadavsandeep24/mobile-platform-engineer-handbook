# Doubly Linked List — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Node | `prev` + `value` + `next` |
| Key benefit | O(1) remove/move of a held node; traverse both ways |
| Sentinels | HEAD and TAIL dummies; no null checks |
| Invariant | `a.next == b ⇔ b.prev == a` |
| LRU cache | HashMap + doubly linked list |
| Cost | ~24 B per node; 4 updates per insert |

## Key Formulas

```
insertAfter(a, x): x.prev=a; x.next=a.next; a.next.prev=x; a.next=x
remove(x):         x.prev.next=x.next; x.next.prev=x.prev
MRU = HEAD.next · LRU = TAIL.prev
```

## Complexity Quick Reference

| Operation | Doubly | Singly | Array |
| --------- | -----: | -----: | ----: |
| Access by index | O(n) | O(n) | O(1) |
| Insert/remove at ends | O(1) | O(1)/O(n) | O(n)/O(1) |
| Remove held node | **O(1)** | O(n) | O(n) |
| Move held node to front | **O(1)** | O(n) | O(n) |
| Reverse traversal | O(n) | — | O(n) |
| LRU get / put | O(1) avg | — | O(n) |

## Measured (Node.js, 200,000 accesses)

| Capacity | Map-based LRU | Array recency list |
| -------: | ------------: | -----------------: |
| 1,000 | ~31 ms | ~102 ms |
| 10,000 | ~326 ms | ~910 ms |

## LRU by Platform

| Platform | Built-in | Notes |
| -------- | -------- | ----- |
| Android | `LruCache`, `LinkedHashMap(…, true)` | `LruCache` is synchronized; `sizeOf` for bytes |
| Dart / Flutter | `Map` (insertion order), `ImageCache` | remove + re-insert = move to most recent |
| Swift / iOS | — (custom); `NSCache` isn't strict LRU | `weak var prev` |
| JS / React Native | `Map` (insertion order) | delete + set = move to most recent |

## Production Checklist

- [ ] Reuse platform LRUs instead of hand-rolled lists where possible
- [ ] Hand-rolled lists use two sentinels and preserve the invariant (assert in debug)
- [ ] Caches bounded in bytes when values vary in size
- [ ] Caches shrink on memory pressure; TTLs where data goes stale
- [ ] LRU caches synchronized or confined to one thread
- [ ] Swift back-references are `weak`
- [ ] Hit rate and size measured in production

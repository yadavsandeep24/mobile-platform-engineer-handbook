# Doubly Linked List — Revision Sheet

## Remember These Concepts

* Each node has `prev`, `value`, `next` — traversal both ways, O(1) removal of a held node.
* Invariant: `A.next == B ⇔ B.prev == A`.
* Two sentinels (HEAD, TAIL) remove all null checks; empty list = HEAD ⇄ TAIL.
* Insert after `a`: set `x.prev`, `x.next`, then `b.prev = x`, then `a.next = x`.
* Remove `x`: `x.prev.next = x.next`; `x.next.prev = x.prev`.
* Move to front = remove + insert after HEAD = O(1).
* LRU cache = hash map (key → node) + doubly linked list (recency); victim = `TAIL.prev`.
* Platform LRUs: `LruCache`, `LinkedHashMap(accessOrder = true)`, Dart `Map`, JS `Map`, Flutter `ImageCache`.
* Swift: make `prev` weak to avoid retain cycles.
* Bound caches in bytes, add TTLs, synchronize — an LRU `get` mutates.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Doubly linked list | Nodes link to both neighbors |
| Sentinel | Permanent dummy node at an end |
| Invariant | Condition true after every operation |
| LRU cache | Evicts the least recently used entry |
| Access order | Ordering by most recent access (`LinkedHashMap`) |
| `removeEldestEntry` | Hook that evicts the oldest entry on insert |
| `sizeOf` | `LruCache` hook defining an entry's cost |
| TTL | Time to live — expiry of cached entries |
| Hit rate | Fraction of lookups served from the cache |
| Retain cycle | Mutual strong references that ARC can't free |
| Cursor | Pointer to the current node in a history list |

## Key Formulas / Rules

```
Insert x after a (b = a.next):  x.prev=a; x.next=b; b.prev=x; a.next=x
Remove x:                        x.prev.next=x.next; x.next.prev=x.prev
MRU = HEAD.next   LRU = TAIL.prev
LRU get/put: O(1) average; evict when size > capacity
Node ≈ 24 B; LinkedHashMap entry ≈ 32–40 B
```

## Related Chapters

* [Linked List](../03-linked-list/README.md) — the singly linked foundation
* [Circular Linked List](../05-circular-linked-list/README.md) — when the tail links back to the head
* [HashMap](../09-hashmap/README.md) — the other half of an LRU cache
* [05 – Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md) — bounding caches

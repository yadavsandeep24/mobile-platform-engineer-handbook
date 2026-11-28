# HashMap — Revision Sheet

## Remember These Concepts

* Hash map = hash function + bucket array + collision strategy.
* index = `hash & (capacity − 1)` with power-of-two capacity.
* Chaining: list per bucket (Java). Open addressing: probe other slots (Swift).
* Resize when size > capacity × load factor (0.75); double and rehash.
* O(1) average, O(1) amortized put, O(n) worst; Java treeifies long chains (≥ 8, table ≥ 64) → O(log n).
* Equal keys must have equal hash codes; keys must be immutable.
* Kotlin `mutableMapOf`, Dart `{}`, and JS `Map` keep insertion order; `HashMap` and Swift `Dictionary` don't.
* LRU cache = hash map + doubly linked list (`LinkedHashMap` access order, `LruCache`).
* `SparseArray` / `ArrayMap` save memory for small Android maps.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Hash code | Integer computed from a key |
| Bucket | Slot in the table |
| Collision | Two keys in the same bucket |
| Separate chaining | Each bucket holds a list of entries |
| Open addressing | Colliding entries probe for another slot |
| Linear probing | Try the next slot, then the next |
| Tombstone | Marker left by a deletion in open addressing |
| Load factor | size / capacity |
| Rehash | Recompute every entry's bucket after resizing |
| Hash flooding | Attack using deliberately colliding keys |
| LRU | Least recently used eviction |

## Key Formulas / Rules

```
index      = (h ^ (h >>> 16)) & (capacity − 1)      // Java HashMap
threshold  = capacity × loadFactor                 // resize when size > threshold
expected chain length ≈ size / capacity
presize    = expectedSize / loadFactor
a == b  ⇒  a.hashCode() == b.hashCode()
```

## Related Chapters

* [Arrays](../01-arrays/README.md) — the bucket array
* [Dynamic Arrays](../02-dynamic-arrays/README.md) — doubling and amortized cost
* [Doubly Linked List](../04-doubly-linked-list/README.md) — LRU ordering
* [HashSet](../10-hashset/README.md) — keys without values
* [TreeMap](../11-treemap/README.md) — sorted keys, O(log n)

# TreeMap — Revision Sheet

## Remember These Concepts

* A sorted map keeps keys in order and supports neighbor and range queries.
* BST property: left subtree < node < right subtree; in-order traversal is sorted.
* Operations cost O(height); sorted insertions make an unbalanced BST O(n).
* Rotations rebalance in O(1); red-black trees keep height ≤ ~2 log₂(n + 1).
* `TreeMap`: O(log n) get/put/remove/floor/ceiling/first/last; ranges O(log n + k).
* The comparator defines equality: `compare == 0` means same key.
* Dart: `SplayTreeMap`; Swift/JS: sorted array + binary search.
* SQLite indexes are B-trees: indexed range queries are O(log n + k).
* Static data → sorted array; changing data → tree; persisted data → indexed database.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Binary search tree | Ordered binary tree |
| Height | Longest root-to-leaf path |
| Balanced tree | Height kept O(log n) |
| Rotation | O(1) relinking that preserves order |
| Red-black tree | Balanced BST using node colors |
| AVL tree | Balanced BST using height differences ≤ 1 |
| Splay tree | Self-adjusting BST; amortized O(log n) |
| In-order successor | Next larger key |
| Floor / ceiling | Largest ≤ x / smallest ≥ x |
| B-tree | Wide, shallow tree used by databases |

## Key Formulas / Rules

```
search:     x < node → left; x > node → right; equal → found
floor(x):   node ≤ x → candidate, go right; else go left
ceiling(x): node ≥ x → candidate, go left; else go right
successor:  right once, then left as far as possible
balanced height ≈ log₂ n   (red-black ≤ 2 log₂(n + 1))
range query = O(log n + k)
```

## Related Chapters

* [HashMap](../09-hashmap/README.md) — O(1) exact lookups without order
* [TreeSet](../12-treeset/README.md) — sorted sets on the same tree
* [Heap](../13-heap/README.md) — fast min/max without full order
* [Binary Search](../../03-algorithms/01-binary-search/README.md) — the sorted-array alternative

# HashSet — Revision Sheet

## Remember These Concepts

* A set stores unique elements; a hash set answers membership in O(1) average.
* `HashSet` = `HashMap` with only keys (Java uses a shared placeholder value).
* `add` returns whether the element was new — use it to check and insert at once.
* Replace `List.contains` in loops with a set: O(n × m) → O(n + m).
* Intersection iterates the smaller set.
* Kotlin `setOf`, Dart sets, and JS `Set` keep insertion order; `HashSet` and Swift `Set` don't.
* JS `Set` compares objects by reference — store IDs.
* Bitset: one bit per possible small integer; set algebra via bitwise ops.
* Bloom filter: no false negatives, ~1% false positives at ~9.6 bits per element.
* Dedupe must be atomic and expire old IDs; UI selection sets should be replaced, not mutated.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Set | Collection of unique elements |
| Union / intersection / difference | In either / in both / in first only |
| Symmetric difference | In exactly one of the two |
| Subset | Every element is also in the other set |
| LinkedHashSet | Hash set that keeps insertion order |
| Bitset | One bit per possible value |
| Bloom filter | Compact probabilistic set |
| False positive | "Maybe present" for an absent element |
| SameValueZero | JavaScript equality used by `Set` and `Map` |

## Key Formulas / Rules

```
membership in loop:  build set once → O(n + m)
A ∩ B:               iterate smaller, probe larger → O(min(n, m))
bitset:              contains i → (bits >> i) & 1;  add i → bits |= 1 << i
Bloom bits:          m = −n · ln p / (ln 2)²   (≈ 9.6 n for p = 1%)
Bloom hashes:        k = (m / n) · ln 2         (≈ 7 for p = 1%)
false positive rate: p ≈ (1 − e^(−kn/m))^k
```

## Related Chapters

* [HashMap](../09-hashmap/README.md) — the machinery underneath
* [Arrays](../01-arrays/README.md) — bitsets
* [TreeSet](../12-treeset/README.md) — sorted sets and range queries
* [Trie](../15-trie/README.md) — sets of strings with prefix search

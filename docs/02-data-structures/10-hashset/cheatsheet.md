# HashSet — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Set | Unique elements, membership queries |
| Implementation | Hash map keys |
| Average cost | O(1) add / contains / remove |
| Big win | Set instead of `List.contains` in loops |
| Compact variants | Bitset (small ints), Bloom filter (approximate) |
| Gotchas | Object equality, mutable elements, `{}` is a Map in Dart |

## Complexity Quick Reference

| Operation | HashSet | TreeSet | Bitset | Bloom filter |
| --------- | ------: | ------: | -----: | -----------: |
| add | O(1) avg | O(log n) | O(1) | O(k) |
| contains | O(1) avg | O(log n) | O(1) | O(k), may be wrong "yes" |
| remove | O(1) avg | O(log n) | O(1) | — |
| union | O(n + m) | O(n + m) | O(R / 64) | O(m bits) |
| intersection | O(min(n, m)) | O(n + m) | O(R / 64) | — |
| memory | tens of bytes / element | node / element | R bits | ~9.6 bits / element at 1% |

## Sets by Platform

| Platform | Default | Ordered | Notes |
| -------- | ------- | ------- | ----- |
| Kotlin / Android | `setOf` (`LinkedHashSet`) | yes (insertion) | `hashSetOf`, `sortedSetOf`, `java.util.BitSet` |
| Dart / Flutter | `<T>{}` (`LinkedHashSet`) | yes (insertion) | `{}` alone is a Map |
| Swift / iOS | `Set` | no | `List(selection:)` binds a `Set` |
| JS / React Native | `Set` | yes (insertion) | reference equality for objects |

## Production Checklist

- [ ] No `List.contains` / `includes` inside loops over large data
- [ ] Elements have correct, immutable equality (store IDs in JS)
- [ ] Dedupe uses an atomic check-and-insert with expiry
- [ ] UI selection sets are replaced on change
- [ ] Bloom filters are sized for maximum n and positives are confirmed when it matters
- [ ] Bitsets for dense small-integer domains

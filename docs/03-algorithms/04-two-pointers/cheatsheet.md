# Two Pointers — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Two coordinated indexes replace a nested loop |
| Converging | Pair sums, reverse, palindrome, partition |
| Reader / writer | In-place filter, dedupe, compaction |
| One per sequence | Merge, intersect, diff, sync |
| Needs | Sorted input for pairs and sequence walks |
| Time | O(n) or O(n + m) |
| Space | O(1) in place |

## Templates

```kotlin
// Converging (sorted)
var l = 0; var r = a.lastIndex
while (l < r) {
    val s = a[l] + a[r]
    if (s == t) return l to r
    if (s < t) l++ else r--
}

// Reader / writer
var w = 0
for (x in a) if (keep(x)) a[w++] = x     // logical size = w

// Two sequences
var i = 0; var j = 0
while (i < a.size && j < b.size) {
    when {
        a[i] == b[j] -> { both(a[i]); i++; j++ }
        a[i] < b[j] -> onlyA(a[i++])
        else -> onlyB(b[j++])
    }
}
// then handle the leftovers of a and b
```

## Complexity Quick Reference

| Problem | Time | Space |
| ------- | ---: | ----: |
| Pair sum, sorted | O(n) | O(1) |
| Pair sum, unsorted (sort first) | O(n log n) | O(1)–O(n) |
| Pair sum, hash set | O(n) average | O(n) |
| Reverse / palindrome | O(n) | O(1) |
| Remove in place | O(n) | O(1) |
| Merge / intersect / diff | O(n + m) | O(1) + output |
| 3Sum | O(n²) | O(1) + output |
| Three-way partition | O(n) | O(1) |
| `removeAt` in a loop | O(n²) | O(1) |

## Platform APIs

| Platform | In-place filter | Partition | Avoid |
| -------- | --------------- | --------- | ----- |
| Kotlin / Android | `removeAll { }`, `removeIf { }`, `retainAll { }` | — | `removeAt` in a loop |
| Dart | `removeWhere`, `retainWhere` | — | `removeAt` in a loop |
| Swift | `removeAll(where:)` | `partition(by:)` (unstable) | `remove(at:)` in a loop |
| JavaScript | write index + `length = w` | — | `splice` in a loop |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| Unsorted input to converging/merge | Sort, or fetch sorted (`ORDER BY`) |
| Different ordering on each side | One documented comparison rule |
| Forgetting leftovers after a merge | Copy the rest of both lists |
| `a[l] + a[r]` overflow | `Long` sums |
| Duplicate results in 3Sum | Skip equal values after each match |
| Mutating UI state in place | Copy, then publish a new list |
| Dedupe on unsorted data | Sort first, or use a set |
| Suffix scan overlapping the prefix | Bound it by `length − prefix` |

## Production Checklist

- [ ] Sorted-order contracts documented for anything clients merge or diff
- [ ] Debug assertions that inputs are ascending
- [ ] Library compaction instead of `removeAt` loops
- [ ] Merges used instead of re-sorting combined sources
- [ ] In-place algorithms only on exclusively owned data
- [ ] Duplicates and ties handled deliberately

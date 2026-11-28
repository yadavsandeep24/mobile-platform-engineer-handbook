# Trie — Revision Sheet

## Remember These Concepts

* A trie stores strings as character paths; shared prefixes share nodes.
* Each node: children (char → node) + `isWord` flag.
* insert, search, startsWith: O(L), independent of the number of words.
* Suggestions: walk to the prefix node, then DFS (or read cached top-k).
* Longest-prefix match: walk as far as possible, remember the last rule.
* Children as array (small alphabet), map (Unicode), or sorted list (compact).
* Naive tries are memory-hungry; radix trees collapse single-child chains.
* Normalize text and branch on grapheme clusters or code points.
* Build off the main thread or ship a prebuilt index.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Trie / prefix tree | Tree of characters storing strings |
| Word-end marker | Flag that a stored word ends at a node |
| Radix / Patricia tree | Trie with single-child chains merged into string edges |
| Longest-prefix match | Most specific stored prefix of an input |
| Top-k per node | Precomputed best completions for each prefix |
| Grapheme cluster | User-perceived character |
| Normalization (NFC/NFKC) | Canonical Unicode form for comparison |
| Constrained decoding | Restricting model output to valid continuations |

## Key Formulas / Rules

```
insert:   for ch in word: node = node.children.getOrPut(ch) { Node() }; node.isWord = true
search:   walk; missing edge → false; end → node.isWord
prefix:   walk; missing edge → false; end → true
LPM:      walk while edge exists; best = node.rule ?: best
nodes:    trie ≤ total characters; radix ≤ ~2 × words
```

## Related Chapters

* [HashSet](../10-hashset/README.md) — exact string membership
* [TreeMap](../11-treemap/README.md) — sorted keys and range queries
* [Graph](../16-graph/README.md) — trees are graphs; DFS traversal
* [Binary Search](../../03-algorithms/01-binary-search/README.md) — prefix ranges in sorted arrays

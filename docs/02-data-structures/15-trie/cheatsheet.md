# Trie — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Structure | Tree of characters, word-end flags |
| Core cost | O(L) per operation |
| Best for | Autocomplete, prefix search, longest-prefix match |
| Memory fix | Radix tree, packed arrays |
| Ranking | Top-k cached per node |
| Unicode | Normalize; branch on graphemes or code points |

## Complexity Quick Reference

| Operation | Trie | Hash set | Sorted array |
| --------- | ---: | -------: | -----------: |
| insert | O(L) | O(L) avg | O(n) |
| exact search | O(L) | O(L) avg | O(L log n) |
| starts-with | O(L) | O(n × L) | O(L log n) |
| k completions | O(L + subtree) | O(n × L) | O(L log n + k) |
| ranked top-k (cached) | O(L + k) | — | — |
| longest prefix | O(L) | O(L²) | O(L² log n) |

## Tries by Platform

| Platform | Child map key | Notes |
| -------- | ------------- | ----- |
| Kotlin / Android | `Char` (UTF-16 unit) or code point | Build on `Dispatchers.Default`; ICU for graphemes |
| Dart / Flutter | rune or grapheme (`characters`) | `Autocomplete.optionsBuilder` |
| Swift / iOS | `Character` (grapheme cluster) | Children owned by parent — no cycles |
| JS / React Native | `for…of` code points | Debounce with `useEffect` cleanup |

## Production Checklist

- [ ] Use a hash set if only exact matches are needed
- [ ] Same normalization at insert and query time
- [ ] Build off the main thread or ship a prebuilt index
- [ ] Compress (radix tree) and measure memory
- [ ] Cache top-k IDs per node for ranked suggestions
- [ ] Debounce input; walk incrementally per keystroke
- [ ] Ship prefix tables as versioned, signed data

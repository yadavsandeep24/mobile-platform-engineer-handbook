# Union-Find — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Purpose | Groups that merge; "same group?" queries |
| Storage | `parent[]` + `size[]` int arrays |
| Optimizations | Union by size/rank + path compression |
| Cost | O(α(n)) amortized ≈ O(1) |
| Classic uses | Incremental connectivity, Kruskal, dedupe, clustering |
| Limits | No deletion, no paths |

## Complexity Quick Reference

| Version | find | union |
| ------- | ---: | ----: |
| Naive | O(n) | O(n) |
| Union by size/rank | O(log n) | O(log n) |
| + path compression | O(α(n)) amortized | O(α(n)) amortized |

| Task | Union-find | BFS/DFS per query |
| ---- | ---------: | ----------------: |
| Add link | ≈ O(1) | O(1) |
| Connected? | ≈ O(1) | O(V + E) |
| Components of a static graph | O(E α(V)) | O(V + E) |

## Union-Find by Platform

| Platform | Storage | Notes |
| -------- | ------- | ----- |
| Kotlin / Android | `IntArray` | ID → index via `HashMap` |
| Dart / Flutter | `List<int>` | Record swaps `(a, b) = (b, a)` |
| Swift / iOS | `[Int]` in a struct | `find` is `mutating` |
| JS / React Native | `Int32Array` | Compact for large n |

## Production Checklist

- [ ] Compare roots (`find`), never parents
- [ ] Union by size/rank and path compression (or halving)
- [ ] Group metadata stored and merged at roots
- [ ] Super-connector attributes filtered before union
- [ ] Durable link log; periodic rebuild for expiry
- [ ] Separate graph store when explanations are needed
- [ ] Monitor the largest group size

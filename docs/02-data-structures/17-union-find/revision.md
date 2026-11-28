# Union-Find — Revision Sheet

## Remember These Concepts

* Union-find (DSU) maintains disjoint groups that only merge.
* `find(x)` → root representative; `union(a, b)` → merge roots; connected ⇔ same root.
* Stored as `parent[]` and `size[]` (or `rank[]`) integer arrays.
* Union by size/rank → height O(log n).
* Path compression (or halving) → flattens trees during find.
* Both together → O(α(n)) amortized, effectively constant.
* Undirected cycle: edge whose endpoints already share a root.
* Kruskal: sorted edges + union-find → minimum spanning tree.
* Metadata lives at roots and merges on union.
* No deletions, no paths: rebuild periodically; keep a graph for explanations.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Disjoint sets | Groups with no shared elements |
| Representative / root | Element that names a group |
| Union by size / rank | Attach the smaller tree under the larger |
| Path compression | Point visited nodes directly at the root |
| Path halving | Point each visited node at its grandparent |
| α(n) | Inverse Ackermann function, ≤ 4 in practice |
| Minimum spanning tree | Cheapest edge set connecting all vertices |
| Super-connector | Attribute shared by too many unrelated elements |

## Key Formulas / Rules

```
find:      while parent[r] != r: r = parent[r]; then compress path to r
union:     ra, rb = find(a), find(b); if equal → false
           attach smaller under larger; size[ra] += size[rb]; groups--
connected: find(a) == find(b)          (never parent[a] == parent[b])
height with union by size ≤ log₂ n
m operations: O(m α(n))
```

## Related Chapters

* [Graph](../16-graph/README.md) — components with BFS/DFS
* [HashMap](../09-hashmap/README.md) — mapping IDs to indexes
* [Heap](../13-heap/README.md) — the other workhorse of greedy graph algorithms
* [Greedy Algorithms](../../03-algorithms/11-greedy/README.md) — Kruskal as a greedy algorithm

# Graph — Revision Sheet

## Remember These Concepts

* A graph = vertices + edges; directed or undirected; weighted or not.
* Adjacency list O(V + E) is the default; matrix O(V²) for small dense graphs; CSR for large static graphs.
* BFS (queue) → fewest-edge shortest paths; DFS (stack/recursion) → cycles, topological order, components.
* Mark visited (BFS: when enqueued) → each vertex processed once → O(V + E).
* Directed cycle: DFS reaches a gray vertex.
* Dijkstra: min-heap, relax edges, skip stale entries; O((V + E) log V); no negative weights.
* Topological sort orders DAGs: builds, DI, migrations, prerequisites.
* Large shared graphs live on the server; small personal ones can ship to devices.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Vertex / edge | Entity / connection |
| Degree | Number of edges at a vertex |
| Path / cycle | Sequence of edges / path back to start |
| DAG | Directed acyclic graph |
| Sparse / dense | E ≪ V² / E close to V² |
| Adjacency list / matrix | Neighbor lists / V × V grid |
| CSR | Neighbor arrays with offsets |
| Relaxation | Improving a tentative distance |
| Connected component | Maximal mutually reachable group |
| Topological order | Order respecting all edge directions |

## Key Formulas / Rules

```
undirected: Σ degrees = 2E
BFS / DFS:  O(V + E) list, O(V²) matrix
Dijkstra:   if dist[u] + w < dist[v]: dist[v] = dist[u] + w; push(v)
            O((V + E) log V)
CSR:        neighbors(v) = nbr[off[v] ..< off[v + 1]]
matrix bits = V²;   list entries = E (directed) or 2E (undirected)
```

## Related Chapters

* [Queue](../07-queue/README.md) — drives BFS
* [Stack](../06-stack/README.md) — drives DFS
* [Priority Queue](../14-priority-queue/README.md) — drives Dijkstra
* [Union-Find](../17-union-find/README.md) — incremental connectivity
* [DFS](../../03-algorithms/07-dfs/README.md) · [BFS](../../03-algorithms/08-bfs/README.md) · [Topological Sort](../../03-algorithms/09-topological-sort/README.md)

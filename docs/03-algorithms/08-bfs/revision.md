# BFS — Revision Sheet

## Remember These Concepts

* BFS explores level by level using a queue (first in, first out).
* First discovery = shortest path in **unweighted** graphs (fewest edges).
* Mark visited on **enqueue**; record distance and parent at discovery.
* Rebuild the path by following parents from the goal and reversing.
* Multi-source BFS: all sources at distance 0 → distance to the nearest source.
* Depth-limited BFS: stop after k levels ("within k hops").
* Weighted edges → Dijkstra (priority queue); 0/1 weights → 0-1 BFS (deque).
* O(V + E) time; O(V) space; queue holds the frontier.
* The queue must be O(1) at both ends: `ArrayDeque`, `ListQueue`, head index; not `shift()` / `removeFirst()` on arrays.
* Bound BFS on big graphs: depth, budget, hub exclusion, early exit.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Queue | First-in, first-out container |
| Level / distance | Number of edges from the start |
| Frontier | Discovered but not yet expanded nodes (the queue) |
| Parent link | Node a node was discovered from |
| Shortest path tree | Tree formed by parent links |
| Multi-source BFS | BFS starting from several nodes at once |
| Depth-limited BFS | BFS that stops after k levels |
| Dijkstra | Shortest paths with non-negative weights, priority queue |
| 0-1 BFS | Shortest paths with weights 0 or 1, deque |
| Bidirectional BFS | Two searches from start and goal that meet |

## Key Formulas / Rules

```
dist[start] = 0;  on discovery: dist[v] = dist[u] + 1, parent[v] = u
Time:  O(V + E) list;  O(V²) matrix;  O(R × C) grid
Space: O(V) visited/dist/parent + O(frontier) queue
Mark on enqueue → each node enqueued ≤ 1 time
Dijkstra: O((V + E) log V)
Grid index: id = row × cols + col
```

## Related Chapters

* [DFS](../07-dfs/README.md) — the depth-first counterpart
* [Topological Sort](../09-topological-sort/README.md) — Kahn's algorithm is a BFS over in-degrees
* [Queue](../../02-data-structures/07-queue/README.md) and [Deque](../../02-data-structures/08-deque/README.md) — the structures BFS runs on
* [Priority Queue](../../02-data-structures/14-priority-queue/README.md) — what Dijkstra adds
* [Graph](../../02-data-structures/16-graph/README.md) — representations

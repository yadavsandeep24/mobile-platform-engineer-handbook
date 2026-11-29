# Topological Sort — Revision Sheet

## Remember These Concepts

* A topological order puts every node after all its dependencies.
* It exists exactly when the graph is a DAG (no cycles); usually there are many.
* In-degree = number of unfinished dependencies; 0 means ready.
* Kahn: queue ready nodes; on taking one, decrement dependants; enqueue those at 0. O(V + E).
* Order shorter than V → the leftover nodes are in or behind a cycle.
* DFS alternative: reverse the finish order (three colors detect cycles).
* Levels: tasks in a level are independent and can run in parallel.
* Critical path: longest chain of durations = minimum total time.
* Declare dependencies, derive order; check cycles at build time.
* Break ties deterministically (declaration order or a priority queue).

## Important Terms

| Term | Meaning |
| ---- | ------- |
| DAG | Directed acyclic graph |
| Topological order | Ordering consistent with every edge |
| In-degree | Number of incoming edges (dependencies) |
| Dependants | Nodes that depend on a given node |
| Kahn's algorithm | In-degree + queue topological sort |
| Level | Depth in the dependency graph; parallel batch |
| Critical path | Longest-duration dependency chain |
| Slack | How much a task can be delayed without delaying the total |
| Completion-driven scheduling | Starting each task as soon as its own dependencies finish |

## Key Formulas / Rules

```
indegree[v] = |dependencies[v]|      ready ⇔ indegree = 0
Kahn: take u; for v in dependants[u]: if --indegree[v] == 0: enqueue v
Cycle ⇔ |order| < V
level[v] = 0 if no deps, else 1 + max(level[d])
finish[v] = duration[v] + max(finish[d])     total = max finish
Time O(V + E); with a min-heap for ties O(V log V + E)
```

## Related Chapters

* [DFS](../07-dfs/README.md) — finish order and three-color cycle detection
* [BFS](../08-bfs/README.md) — Kahn's algorithm is a BFS over in-degrees
* [Dynamic Programming](../12-dynamic-programming/README.md) — critical path as DP on a DAG
* [Graph](../../02-data-structures/16-graph/README.md) — adjacency representations
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — running levels safely in parallel

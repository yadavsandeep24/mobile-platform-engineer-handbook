# DFS — Revision Sheet

## Remember These Concepts

* DFS follows one branch as deep as possible, then backtracks; it uses a stack.
* Recursive DFS uses the call stack; iterative DFS uses an explicit stack on the heap.
* Graphs need a visited set; trees don't.
* Pre-order: work on entering a node. Post-order: work after its children finish.
* Directed cycle detection needs three colors: an edge to a **gray** node is a back edge.
* DFS from every unvisited node = connected components; on grids = flood fill.
* Time O(V + E) with adjacency lists; space O(V) plus the stack depth.
* Recursion depth is limited: measured overflows near ~6,700 (JVM, 1 MB stack) and ~4,400 (Node).
* Use explicit stacks and depth caps for data you don't control.
* DFS finds a path, not the shortest; use BFS for fewest steps.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Vertex / node | An item in a graph |
| Edge | A connection between two nodes (directed or undirected) |
| Adjacency list | Map from each node to its neighbours |
| Visited set | Nodes already processed |
| Pre-order / post-order | Work before / after a node's children |
| White / gray / black | Unvisited / on current path / finished |
| Back edge | Edge to a gray node: a cycle in a directed graph |
| Connected component | A maximal group of mutually reachable nodes |
| Flood fill | DFS over a grid of cells |
| Finish order | Order in which nodes turn black; reversed = topological order |

## Key Formulas / Rules

```
Time:   O(V + E) adjacency list;  O(V²) adjacency matrix;  O(R × C) grid
Space:  O(V) visited + O(depth) stack (O(log n) balanced, O(n) chain)
Cycle:  edge u → v with color[v] == gray  → cycle
Safe:   edge u → v with color[v] == black → already finished
Topo:   reverse of the DFS finish order (if no cycle)
Iterative post-order: push (node, exit) before children; process on exit
```

## Related Chapters

* [BFS](../08-bfs/README.md) — level-by-level traversal and shortest paths
* [Topological Sort](../09-topological-sort/README.md) — ordering from DFS finish times
* [Backtracking](../10-backtracking/README.md) — DFS over a tree of choices
* [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md) — why deep recursion overflows
* [Graph](../../02-data-structures/16-graph/README.md) — adjacency lists and matrices

# Graph — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Model | Vertices + edges |
| Default storage | Adjacency list |
| Traversals | BFS (queue), DFS (stack) — O(V + E) |
| Shortest path | BFS (unweighted), Dijkstra (non-negative weights) |
| Cycle check | DFS gray vertex / Kahn's leftover vertices |
| Ordering | Topological sort (DAGs) |

## Complexity Quick Reference

| Operation | Adjacency list | Matrix |
| --------- | -------------: | -----: |
| Memory | O(V + E) | O(V²) |
| Edge check | O(deg) | O(1) |
| Neighbors | O(deg) | O(V) |
| BFS / DFS | O(V + E) | O(V²) |
| Topological sort | O(V + E) | O(V²) |
| Dijkstra (binary heap) | O((V + E) log V) | O(V²) |

## Graphs in Mobile Platforms

| Platform | Graph | Notes |
| -------- | ----- | ----- |
| Android | Navigation graph, Gradle modules, Hilt/Dagger DI | DI cycles fail at compile time |
| Flutter | Route trees, widget tree (a tree is a graph) | Keep traversals bounded |
| iOS | Storyboard segues, SwiftUI navigation paths | `Heap` for Dijkstra |
| React Native | Navigation stacks, init dependencies | Topological init order |
| AI | Model op graphs, knowledge graphs, agent DAGs, HNSW | |

## Production Checklist

- [ ] Adjacency lists or CSR for sparse graphs
- [ ] Visited set in every traversal
- [ ] Explicit stack for deep DFS
- [ ] Cycles rejected when edges are added
- [ ] Dijkstra only with non-negative weights
- [ ] Large multi-user graphs stay on the server
- [ ] Device graphs shipped as compact, versioned data

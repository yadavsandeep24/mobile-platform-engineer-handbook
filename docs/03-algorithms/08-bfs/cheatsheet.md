# BFS — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Explore nearest nodes first, level by level |
| Data structure | Queue (FIFO) |
| Finds | Shortest paths by number of edges |
| Mark visited | When enqueued |
| Path | Follow parent links back from the goal |
| Many sources | Multi-source BFS |
| Weighted | Use Dijkstra instead |
| Time / space | O(V + E) / O(V) |

## Template

```kotlin
val dist = HashMap<T, Int>().apply { put(start, 0) }
val parent = HashMap<T, T>()
val queue = ArrayDeque<T>().apply { addLast(start) }
while (queue.isNotEmpty()) {
    val u = queue.removeFirst()
    for (v in neighbours(u)) {
        if (v in dist) continue
        dist[v] = dist.getValue(u) + 1
        parent[v] = u
        if (v == goal) return rebuild(parent, start, goal)
        queue.addLast(v)
    }
}
```

## Complexity Quick Reference

| Task | Time | Space |
| ---- | ---: | ----: |
| BFS, adjacency list | O(V + E) | O(V) |
| BFS, matrix | O(V²) | O(V) |
| Grid R × C | O(R·C) | O(R·C) |
| Multi-source | O(V + E) | O(V) |
| Depth-limited (k) | O(k-hop neighbourhood) | same |
| Dijkstra | O((V + E) log V) | O(V) |
| All-pairs by BFS | O(V·(V + E)) | O(V²) |

## Choosing a Search

| Question | Algorithm |
| -------- | --------- |
| Fewest steps, equal costs | BFS |
| Nearest of many sources | Multi-source BFS |
| Within k hops | Depth-limited BFS |
| Costs 0 or 1 | 0-1 BFS |
| Non-negative costs | Dijkstra |
| Any path / cycles / order | DFS |

## Queues by Platform

| Platform | Use | Avoid |
| -------- | --- | ----- |
| Kotlin / Android | `ArrayDeque`, `IntArray` + indexes | `ArrayList.removeAt(0)` |
| Dart | `ListQueue` | `List.removeAt(0)` |
| Swift | Array + head index, `swift-collections` `Deque` | `Array.removeFirst()` |
| JavaScript | Array / typed array + head index | `shift()` on large queues |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| Marking on dequeue | Mark on enqueue |
| BFS with weighted edges | Dijkstra / 0-1 BFS |
| O(n) dequeue | Circular buffer or head index |
| Frontier explosion | Depth limit, budget, skip hubs |
| No visited set on cyclic graph | Always track visited |
| Precomputing all pairs | On-demand BFS or landmark distances |

## Production Checklist

- [ ] Edge costs confirmed equal before using BFS
- [ ] O(1) queue implementation
- [ ] Depth or budget limits on large graphs
- [ ] Hub nodes handled
- [ ] Large searches off the main thread
- [ ] Map/graph data validated for reachability at build time

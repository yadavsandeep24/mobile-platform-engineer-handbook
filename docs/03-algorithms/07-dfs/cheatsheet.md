# DFS — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Go deep first, backtrack at dead ends |
| Data structure | Stack (call stack or explicit) |
| Graphs | Visited set required |
| Cycle check (directed) | Three colors; gray target = cycle |
| Components | DFS from each unvisited node |
| Time / space | O(V + E) / O(V) |
| Main risk | Stack overflow with recursion on deep data |

## Templates

```kotlin
// Iterative pre-order
val visited = HashSet<T>(); val stack = ArrayDeque<T>()
stack.addLast(start)
while (stack.isNotEmpty()) {
    val n = stack.removeLast()
    if (!visited.add(n)) continue
    visit(n)
    neighbours(n).asReversed().forEach { if (it !in visited) stack.addLast(it) }
}

// Three-color cycle check (recursive; small trusted graphs)
fun visit(u: T): Boolean {               // true = cycle found
    color[u] = GRAY
    for (v in adj[u].orEmpty()) {
        if (color[v] == GRAY) return true
        if (color[v] == null && visit(v)) return true
    }
    color[u] = BLACK
    return false
}
```

## Complexity Quick Reference

| Task | Time | Space |
| ---- | ---: | ----: |
| Traverse tree | O(n) | O(depth) |
| Traverse graph (list) | O(V + E) | O(V) |
| Traverse graph (matrix) | O(V²) | O(V) |
| Cycle detection | O(V + E) | O(V) |
| Connected components | O(V + E) | O(V) |
| Flood fill R × C | O(R·C) | O(R·C) |

## DFS vs BFS

| Need | Use |
| ---- | --- |
| Shortest path by edges | BFS |
| Nearest first | BFS |
| Any path, reachability | Either |
| Cycle detection (directed) | DFS (colors) |
| Topological order | DFS finish order (or Kahn's BFS) |
| Subtree totals | DFS post-order |
| All combinations | DFS (backtracking) |

## Platform Traversal APIs

| Platform | Tree | Children |
| -------- | ---- | -------- |
| Android Views | `View` / `ViewGroup` | `childCount`, `getChildAt(i)` |
| Compose (tests) | Semantics tree | `onAllNodes(…)`, `onChildren()` |
| Flutter | `Element` tree | `visitChildElements` (not during build) |
| iOS UIKit | `UIView` | `subviews` |
| Web / RN data | Plain objects | Your own fields; `WeakSet` for visited |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| Recursion on server/user data | Explicit stack + depth cap |
| No visited set on a graph | Add one (identity-keyed for objects) |
| Two-state cycle detection (directed) | Three colors |
| Walking UI trees off the main thread | Main thread only, after layout |
| Using DFS for shortest paths | BFS |
| `getChildAt` order vs drawing order | Decide which order you need |

## Production Checklist

- [ ] Untrusted trees traversed iteratively with limits
- [ ] Dependency graphs checked for cycles at build time
- [ ] Cycle errors report the full path
- [ ] UI tree audits run in debug builds or tests
- [ ] Visited sets sized and keyed correctly
- [ ] Deep-payload regression tests exist

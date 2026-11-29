# Topological Sort — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Goal | Order tasks so dependencies come first |
| Exists when | Graph has no cycle (DAG) |
| Main algorithm | Kahn: in-degrees + ready queue |
| Alternative | Reverse DFS finish order |
| Cycle check | Fewer than V nodes ordered |
| Parallelism | Levels, or completion-driven scheduling |
| Minimum time | Critical path |
| Time / space | O(V + E) |

## Template

```kotlin
val indeg = deps.mapValuesTo(LinkedHashMap()) { it.value.toSet().size }
val dependants = HashMap<T, MutableList<T>>()
deps.forEach { (n, ds) -> ds.toSet().forEach { dependants.getOrPut(it) { mutableListOf() } += n } }
val queue = ArrayDeque(indeg.filterValues { it == 0 }.keys)
val order = mutableListOf<T>()
while (queue.isNotEmpty()) {
    val u = queue.removeFirst(); order += u
    for (v in dependants[u].orEmpty()) {
        indeg[v] = indeg.getValue(v) - 1
        if (indeg.getValue(v) == 0) queue.addLast(v)
    }
}
val hasCycle = order.size < indeg.size
```

## Complexity Quick Reference

| Task | Time | Space |
| ---- | ---: | ----: |
| Kahn | O(V + E) | O(V + E) |
| DFS order | O(V + E) | O(V) |
| Levels / critical path | O(V + E) | O(V) |
| Deterministic (min-heap) | O(V log V + E) | O(V) |
| Naive rescan | up to O(V²) | O(V) |

## Kahn vs DFS

| | Kahn | DFS |
| - | ---- | --- |
| Gives levels | Yes | Extra pass |
| Recursion | No | Yes (or explicit stack) |
| Cycle report | Stuck set | Exact back edge |
| Best for | Schedulers, startup | Compilers, existing DFS |

## Platform Tools

| Platform | Ordering support |
| -------- | ---------------- |
| Android | AndroidX App Startup `Initializer.dependencies()` (sequential, main thread) |
| Gradle / Xcode | Task and target dependency graphs |
| Swift | Your scheduler + `withThrowingTaskGroup` |
| Flutter / Dart | Your scheduler + `Future.wait` per level |
| React Native | Your scheduler + `Promise.all` per level |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| Hand-written init order | Declared dependencies + sort |
| Duplicate declarations | Deduplicate before counting |
| Unknown dependency names | Validate names first |
| Hash-map tie order | Declaration order or priority queue |
| Undeclared shared state | Declare it; randomize order in tests |
| Expecting parallelism to fix startup | Shorten the critical path |
| Cycles found on devices | Check in a unit test / build step |

## Production Checklist

- [ ] Every component declares dependencies
- [ ] Cycle check in CI with full path in the error
- [ ] Deterministic tie-breaking
- [ ] Per-task timing and critical path in startup traces
- [ ] Thread requirements declared per task
- [ ] Non-critical work deferred off startup

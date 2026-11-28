# Backtracking — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Build a solution step by step; undo when stuck |
| Traversal | DFS over a tree of choices |
| Worst case | Exponential |
| Make it fast | Prune early, order choices, sort input |
| Memory | O(depth) with one mutable partial solution |
| Ship safely | Caps, budgets, cancellation, background thread |

## Template

```kotlin
fun search(state: State) {
    if (state.isComplete()) { record(state.copy()); return }
    if (!state.canStillSucceed()) return            // bound
    for (option in state.optionsOrdered()) {        // most promising / constrained first
        if (!state.isConsistent(option)) continue   // feasibility
        state.apply(option)                         // choose
        search(state)                               // explore
        state.undo(option)                          // unchoose
    }
}
```

## Complexity Quick Reference

| Problem | Worst-case nodes | Space |
| ------- | ---------------: | ----: |
| Subsets | O(2ⁿ) | O(n) |
| Combinations of size k | O(C(n, k)) | O(k) |
| Permutations | O(n!) | O(n) |
| Assign n variables k values | O(kⁿ) | O(n) |
| Subset sum via DP (integers) | O(n × target) | O(target) |

## Measured Effect of Pruning and Ordering

| Case | Without | With |
| ---- | ------: | ---: |
| 24 invoices, subset sum | 33.5 M nodes | 139 K nodes (pruning) |
| 40 exams, 6 slots | 39,255 nodes | 41 nodes (most constrained first) |
| 50 exams, 6 slots | > 50 M nodes, no answer | 51 nodes |

## Platform Patterns

| Platform | Run in background | Stop it |
| -------- | ----------------- | ------- |
| Android | `withContext(Dispatchers.Default)` | `ensureActive()`, `withTimeoutOrNull` |
| iOS | `Task { }` | `Task.checkCancellation()` |
| Flutter | `Isolate.run` | Node budget (isolates can't be interrupted) |
| React Native | Native module or server | Result cap, node budget |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| State not fully undone | Pair every choose with an unchoose |
| Recording the shared list | Record a copy |
| Duplicate solutions | Skip equal options at the same node |
| Search freezes UI | Background thread + budget |
| Exponential output | Return first / best / capped results |
| Bad variable order | Most constrained first |
| Unbounded input | Cap it in the product |

## Production Checklist

- [ ] Maximum input size measured and enforced
- [ ] Node or time budget with a defined fallback
- [ ] Cancellable, off the UI thread
- [ ] Pruning and ordering in place
- [ ] Tested against brute force on small random inputs
- [ ] Budget-exhaustion events logged

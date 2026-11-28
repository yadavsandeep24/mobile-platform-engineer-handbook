# Stack — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Rule | Last in, first out |
| Operations | push, pop, peek, isEmpty — O(1) |
| Default implementation | End of a dynamic array |
| Underflow | Return null / check `isEmpty()` |
| Classic uses | Brackets, postfix, undo/redo, DFS, back stack, call stack |
| Avoid | `java.util.Stack` |

## Key Patterns

```
balanced brackets      O(n)   push openers, match closers, end empty
postfix evaluation     O(n)   numbers push; operator pops two, pushes result
undo / redo            O(1)   two stacks; new edit clears redo
next greater element   O(n)   monotonic decreasing stack of indexes
iterative DFS          O(n)   pop node, push children
streamed JSON          O(n)   bracket stack ignoring strings/escapes
```

## Complexity Quick Reference

| Operation | Array-backed | Linked |
| --------- | -----------: | -----: |
| push | O(1) amortized | O(1) |
| pop / peek | O(1) | O(1) |
| search | O(n) | O(n) |
| Memory per item | 1 reference + spare capacity | 1 node |

## Stacks by Platform

| Platform | Stack type | Navigation stack |
| -------- | ---------- | ---------------- |
| Kotlin / Android | `ArrayDeque` (`addLast` / `removeLastOrNull`) | Navigation back stack, `popUpTo` |
| Dart / Flutter | `List` (`add` / `removeLast`) | `Navigator` (`push`, `pushAndRemoveUntil`) |
| Swift / iOS | `Array` (`append` / `popLast`) | `UINavigationController`, `NavigationStack` |
| JS / React Native | `Array` (`push` / `pop`) | React Navigation stack navigator |

## Production Checklist

- [ ] Use `ArrayDeque` / arrays, not `java.util.Stack`
- [ ] Handle underflow without crashing
- [ ] Clear popped slots in custom array stacks
- [ ] Bound undo history and other user-fed stacks
- [ ] Use explicit stacks for deep or user-controlled trees
- [ ] Cap nesting depth when parsing untrusted input
- [ ] Pop finished payment flows off the back stack

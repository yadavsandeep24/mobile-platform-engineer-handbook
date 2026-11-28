# Stack — Revision Sheet

## Remember These Concepts

* A stack is LIFO: push, pop, and peek at the top — all O(1).
* Array-backed: the top is the **end** of a dynamic array (push amortized O(1)).
* Linked: the top is the **head** of a singly linked list.
* Underflow = pop/peek on empty; use `removeLastOrNull()`, `popLast()`, or check `isEmpty()`.
* Stacks model nested work: calls, brackets, navigation, undo, DFS.
* Undo/redo = two stacks; a new edit clears redo; cap the undo history.
* Monotonic stack: each index pushed once, popped at most once → O(n).
* Explicit stacks replace recursion and survive any depth.
* Prefer `ArrayDeque` over `java.util.Stack` (synchronized, extends `Vector`).
* Clear the vacated slot on pop to avoid loitering references.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| LIFO | Last in, first out |
| Push / pop / peek | Add on top / remove top / read top |
| Underflow | Pop or peek on an empty stack |
| Overflow | Exceeding a bounded stack's capacity (e.g., the call stack) |
| Back stack | Stack of navigation destinations |
| Postfix (RPN) | Operators after operands: `3 4 +` |
| Shunting-yard | Dijkstra's infix → postfix algorithm |
| Monotonic stack | Stack kept in increasing or decreasing order |
| Loitering reference | Popped object still referenced by the array |

## Key Formulas / Rules

```
array stack:  push → items[size++] = x      pop → x = items[--size]; items[size] = null
balanced:     opener → push; closer → pop must match; end → stack empty
postfix:      number → push; operator → b = pop, a = pop, push(a op b)
next greater: while stack not empty and v[top] < v[i]: result[pop] = v[i]; push(i)
undo/redo:    record → undo.push, redo.clear; undo → redo.push(undo.pop)
```

## Related Chapters

* [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md) — the call stack
* [Dynamic Arrays](../02-dynamic-arrays/README.md) — the default backing store
* [Linked List](../03-linked-list/README.md) — the linked stack
* [Queue](../07-queue/README.md) — first in, first out
* [Deque](../08-deque/README.md) — both ends; bounded undo

# References — Revision Sheet

## Remember These Concepts

* A reference is a handle to a heap object; assignment and parameter passing copy the handle.
* Aliases: two references, one object — changes through one are visible through the other.
* Kotlin, Java, Dart, JS, and Swift classes pass references by value ("call by sharing").
* Identity (`===`) ≠ equality (`==`); override `equals` and `hashCode` together.
* Shallow copies share elements; only safe when the elements are immutable.
* Read-only views aren't immutable; copy with `toList()` for a snapshot.
* Strong references keep objects alive; weak references don't.
* GC leaks are reachable-but-unneeded objects; ARC leaks are also retain cycles.
* UI frameworks detect changes by reference — assign new immutable values.
* Immutable by default, one owner per mutable state, copy at boundaries, scope to lifecycles.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Reference | Handle to a heap object |
| Alias | Another reference to the same object |
| Call by sharing | Passing a copy of a reference to a function |
| Identity | Same object (`===`, `identical`) |
| Equality | Same value (`==`, `equals`, `Equatable`) |
| Shallow copy | New container, shared elements |
| Deep copy | New container and new elements |
| Read-only view | Reference that can't modify the object |
| Immutable object | Object that can never change |
| Weak reference | Reference that doesn't keep its object alive |
| `unowned` | Swift non-owning reference that doesn't become nil |
| Retain cycle | Objects strongly referencing each other under ARC |
| Defensive copy | Copying input at a boundary so callers can't change it later |

## Key Formulas / Rules

```
a == b  ⇒  a.hashCode() == b.hashCode()      (required)
Shallow copy is independent  ⇔  elements are immutable
Leak = reachable from a GC root, but no longer needed
UI update needs a new reference (or a framework-observable collection)
```

## Related Chapters

* [03 – Stack vs Heap](../03-stack-vs-heap/README.md) — where references and objects live; GC roots
* [05 – Space Complexity](../05-space-complexity/README.md) — sharing vs copying memory costs
* [07 – Concurrency Basics](../07-concurrency-basics/README.md) — shared mutable state across threads
* [01 – Memory Fundamentals](../01-memory-fundamentals/README.md) — leaks and memory limits on mobile

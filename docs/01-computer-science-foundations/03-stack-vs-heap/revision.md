# Stack vs Heap — Revision Sheet

## Remember These Concepts

* The stack tracks function calls; the heap holds data that outlives a call.
* Each call pushes a frame (return address, saved registers, locals); each return pops it.
* Every thread has its own small, fixed-size stack; the heap is large and shared.
* Stack allocation and freeing are one instruction each.
* Heap allocation is cheap in managed runtimes; GC or ARC does the real work later.
* Locals hold primitives directly and references to heap objects.
* The GC starts from roots — stack slots, registers, statics — and keeps what it can reach.
* Deep recursion overflows the stack; use iteration, `tailrec`, or depth limits.
* Value types (`value class`, Swift structs, Smis) avoid heap objects in the common case.
* Suspended coroutines live in small heap objects, not thread stacks.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Stack | Per-thread, last-in-first-out memory for function calls |
| Heap | Shared memory for objects with independent lifetimes |
| Stack frame | The block one function call uses on the stack |
| Stack pointer (SP) | Register holding the address of the top of the stack |
| Return address | Where execution continues after a function returns |
| Stack overflow | The call chain needs more stack than the thread has |
| GC root | A starting point for reachability: stack slots, registers, statics |
| Escaping closure | A closure that outlives the function that created it |
| Value class | Kotlin wrapper type compiled to its underlying value where possible |
| `tailrec` | Kotlin modifier turning tail self-recursion into a loop |
| Continuation | Heap object holding a suspended coroutine's state |
| Isolate | Dart unit of execution with its own stack and heap |

## Key Formulas / Rules

```
Stack needed for recursion ≈ depth × frame size
Max safe depth            ≈ stack size ÷ frame size     (1 MB ÷ 200 B ≈ 5,000)
Threads' reserved stacks  ≈ thread count × stack size
Rule: anything a user or server controls must have a depth limit
```

## Related Chapters

* [01 – Memory Fundamentals](../01-memory-fundamentals/README.md) — RAM, virtual memory, mobile memory limits
* [02 – CPU Cache](../02-cpu-cache/README.md) — why the stack is cache-friendly and scattered heap objects aren't
* [05 – Space Complexity](../05-space-complexity/README.md) — counting stack space in recursive algorithms
* [06 – References](../06-references/README.md) — value vs reference semantics in depth
* [07 – Concurrency Basics](../07-concurrency-basics/README.md) — threads, coroutines, and shared heap data

# Stack vs Heap — Cheat Sheet

## At a Glance

| | Stack | Heap |
| --- | --- | --- |
| Holds | Function frames: locals, return addresses | Objects with independent lifetimes |
| Owner | One per thread | Shared by all threads |
| Size | ~0.5–8 MB per thread | Up to the app's memory limit |
| Allocate / free | Move the stack pointer — one instruction | Bump pointer or allocator; freed by GC / ARC |
| Lifetime | Ends when the function returns | Until unreachable (GC) or refcount 0 (ARC) |
| Failure | Stack overflow | OutOfMemoryError, leaks, GC pressure |

## Typical Stack Sizes (approximate)

| Thread | Stack |
| ------ | ----: |
| Android main thread | ~8 MB |
| Android threads you create | ~1 MB |
| iOS main thread | 1 MB |
| iOS secondary threads | 512 KB |

## Key Formulas

```
Recursion stack ≈ depth × frame size
Max depth       ≈ stack size ÷ frame size
```

## Complexity Quick Reference

| Operation | Cost | Why |
| --------- | ---: | --- |
| Push / pop a frame | O(1) | Adjust the stack pointer |
| Heap allocation (ART, Dart, Hermes) | O(1) typical | Thread-local bump pointer |
| Tracing GC | ∝ live data, amortized | Find and move/mark live objects |
| ARC release | O(1) + cascades | Decrement count; free owned objects |
| Recursive tree walk | O(depth) stack | One frame per level |
| Iterative tree walk | O(pending) heap | Explicit `ArrayDeque` |

## What Lives Where

| Language | Stack / registers | Heap |
| -------- | ----------------- | ---- |
| Kotlin | Local primitives, references | All objects, arrays, strings, capturing lambdas |
| Dart | References, Smis | Other objects, closure contexts |
| Swift | Non-escaping structs and enums | Classes, escaping-closure captures, `Array` / `String` buffers |
| JS (Hermes) | Running function's values | Objects, arrays, closures |

## Production Checklist

- [ ] No unbounded recursion on user- or server-controlled data (trees, threads, JSON)
- [ ] Depth and size limits on all untrusted nested input; graceful fallback
- [ ] No allocation in `onDraw`, per-frame callbacks, or inference loops
- [ ] Coroutines (with a concurrency limit) instead of one thread per task
- [ ] Value types for money and IDs in hot code (`value class`, Swift `struct`)
- [ ] Callbacks hold only the data they need; cancelled with their scope
- [ ] `const` widgets in Flutter; stable props in React Native lists
- [ ] Allocation rate measured, not just memory size

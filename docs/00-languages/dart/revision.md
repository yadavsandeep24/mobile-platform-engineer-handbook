# Dart — Revision Sheet

## Remember These Concepts

* Dart is statically and **soundly** typed; `var` infers a fixed type, and `dynamic` turns checking off.
* `var` = reassignable, `final` = assigned once at runtime, `const` = compile-time constant, canonicalized.
* **Null safety:** types are non-nullable by default; `T?` allows null; flow analysis promotes checked locals (and private final fields since 3.2).
* `!` and `late` move null checks to runtime: `TypeError` / `LateInitializationError`.
* Classes: initializing formals, initializer lists, `const`, named, redirecting and `factory` constructors; `_name` is library-private.
* Class modifiers (Dart 3): `abstract`, `base`, `interface`, `final`, `sealed`, `mixin class`.
* Mixins are linearized left to right; extensions are resolved statically and don't work on `dynamic`.
* Dart 3: **sealed classes** + exhaustive `switch`, **patterns**, **records**; enhanced enums have fields and methods.
* Generics are **reified** (`is List<int>` works); collection literals support `if`, `for`, `...` and (3.8+) `?element`.
* Each loop iteration gets a fresh variable, so closures capture per-iteration values.
* `Exception` = expected failure, handle it; `Error` = bug, fix it. Async errors surface only where the future is awaited.
* **Isolate** = own heap + event loop; no shared mutable memory; messages are copied.
* Event loop: sync code → **all microtasks** → next event → all microtasks → …
* `async` ≠ background: CPU work goes to `Isolate.run` / `compute`.
* Debug = **JIT** (hot reload); release = **AOT** native code (tree-shaken, no runtime codegen).
* Platform channels = async messages to Kotlin/Swift; **FFI** = synchronous calls into C.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Sound type system | Static types are guaranteed to hold at runtime |
| Type promotion | Compiler narrows `T?` to `T` after a null check |
| `late` | Non-nullable variable initialized later, or lazily |
| Mixin | Reusable members applied with `with` |
| Extension | Static methods that read like instance methods on an existing type |
| Extension type | Zero-cost compile-time wrapper around another type (3.3+) |
| Sealed class | Closed hierarchy, enabling exhaustive `switch` |
| Pattern | Matches and destructures values in `switch`, `if-case` and declarations |
| Record | Anonymous, immutable, value-equal tuple: `(int, {String name})` |
| Microtask | High-priority follow-up run before the next event |
| Isolate | Independent worker with its own heap and event loop |
| Kernel | Intermediate binary produced by the common front end |
| Hot reload | Inject changed code into the running VM, keeping state |
| Platform channel | Encoded async message between Dart and Kotlin/Swift |
| FFI | Direct calls from Dart to C functions |

## Key Formulas / Rules

```
order of execution   = synchronous code → all microtasks → one event → all microtasks → …
async function       = runs synchronously until its first await
I/O work             → async/await on the main isolate
CPU work > ~1 frame  → Isolate.run / compute  (≈16 ms at 60 Hz)
isolate message cost ∝ size of the object graph copied
string building      → StringBuffer, not + in a loop (O(n) vs O(n²))
a == b               ⇒ a.hashCode == b.hashCode   (or Set/Map break)
sealed + switch      ⇒ missing case is a compile error
```

## Related Chapters

* [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) — how memory works under any language
* [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md) — Dart VM allocation and GC
* [References](../../01-computer-science-foundations/06-references/README.md) — reachability and leaks
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — isolates vs threads vs coroutines
* [Flutter](../../04-mobile-platform/flutter/README.md) — how Dart code becomes pixels

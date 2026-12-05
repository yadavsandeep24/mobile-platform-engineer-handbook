# Swift — Cheat Sheet

## At a Glance

| Concept | Syntax | Remember |
| ------- | ------ | -------- |
| Constant / variable | `let x = 1` / `var y = 2` | Prefer `let` |
| Optional | `String?` | `if let`, `guard let`, `?.`, `??`; avoid `!` |
| Value type | `struct`, `enum` | Copied; COW for collections |
| Reference type | `class`, `actor` | Shared; ARC-managed |
| Sum type | `enum E { case a(Int) }` | Exhaustive `switch` |
| Abstraction | `protocol` + `extension` | Default implementations |
| Generic | `func f<T: P>(_ x: T)` | Specialised, static |
| Opaque / existential | `some P` / `any P` | Static vs boxed |
| Closure capture | `{ [weak self] in … }` | Break cycles in stored closures |
| Errors | `throws`, `try`, `do`/`catch` | `try?` loses the reason |
| Async | `async`, `await`, `Task {}` | Suspends, doesn't block |
| Shared state | `actor` | Re-check after `await` |
| UI thread | `@MainActor` | Compiler-checked |
| Thread-safe type | `Sendable` | Required across tasks in Swift 6 mode |

## Cost Quick Reference

| Operation | Cost |
| --------- | ---: |
| Copy a small struct | O(1) |
| Copy an `Array` / `String` | O(1) |
| First write to a shared collection | O(n) |
| `retain` / `release` | O(1), atomic |
| Static call | O(1), inlinable |
| Call through `any P` | O(1), indirect |
| `string.count` | O(n) |
| `array.append` | O(1) amortised |

## Swift vs Other Platform Languages

| Concept | Swift | Kotlin | Dart | TypeScript |
| ------- | ----- | ------ | ---- | ---------- |
| Null safety | `T?`, `if let` | `T?`, `?.let` | `T?`, promotion | `T \| undefined`, `?.` |
| Default value | `??` | `?:` | `??` | `??` |
| Force unwrap | `!` | `!!` | `!` | `!` |
| Sum type | `enum` + payload | `sealed` | `sealed class` | discriminated union |
| User value types | `struct` | — | records | — |
| Concurrency | actors, tasks | coroutines | isolates | event loop |
| Memory | ARC | GC | GC | GC |

## Version Guide

| Feature | Minimum |
| ------- | ------: |
| ABI stability (runtime in the OS) | Swift 5.0 |
| `some` return types, property wrappers | Swift 5.1 |
| Result builders | Swift 5.4 |
| `async`/`await`, actors, `Sendable` | Swift 5.5 |
| `any` keyword | Swift 5.6 |
| `if let x` shorthand | Swift 5.7 |
| Macros, `package` access, C++ interop | Swift 5.9 |
| Typed throws, Swift 6 language mode | Swift 6.0 |
| `@Observable` | Swift 5.9 + iOS 17 |

## Production Checklist

- [ ] No `!`, `try!` or `as!` outside provably safe code (lint rule)
- [ ] Models are structs/enums; classes only where identity or lifecycle is needed
- [ ] Delegates are `weak`; stored closures capture `[weak self]`
- [ ] UI-facing types are `@MainActor`; cross-task types are `Sendable`
- [ ] Long-running tasks are cancelled when their screen goes away
- [ ] Shared mutable state lives in actors; state re-checked after `await`
- [ ] Money in integer minor units, never `Double`
- [ ] Hot paths use generics / `some`, `final` classes; profiled with Instruments
- [ ] Leak checks in UI tests; Memory Graph Debugger before release
- [ ] Modules split by package; `public` surface minimal; Swift 6 mode per module when clean

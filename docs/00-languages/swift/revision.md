# Swift — Revision Sheet

## Remember These Concepts

* Swift compiles ahead of time (source → SIL → LLVM → ARM64). No VM, no garbage collector; ARC frees objects when their last strong reference goes.
* `let` for constants, `var` for variables; types are inferred at compile time.
* `T?` is `Optional<T>`. Unwrap with `if let`, `guard let`, `?.`, `??`; `!` crashes on `nil`.
* Structs and enums are values (copied); classes and actors are references (shared, with identity).
* Collections use copy-on-write: copying is O(1), the first write to a shared buffer is O(n).
* Enums with associated values + exhaustive `switch` make impossible states unrepresentable.
* Protocols + extensions give shared behaviour; generics and `some` are static, `any` is a dynamic box.
* Closures capture variables by reference; capture lists copy values or set `weak`/`unowned`.
* Retain cycles leak: break them with `weak` delegates and `[weak self]` in stored closures.
* Errors: `throws` + `try`; handle with `do`/`catch`, `try?`, `Result`, typed throws (Swift 6).
* Concurrency: `async`/`await`, `Task`, `async let`, task groups, actors, `@MainActor`, `Sendable`; cancellation is cooperative.
* Swift 6 language mode turns data races into compile errors.
* Interop: C and Objective-C headers import directly; nullability decides optionality; `@objc` exposes Swift to Objective-C.
* SwiftUI uses property wrappers (`@State`), result builders (`@ViewBuilder`), opaque types (`some View`) and macros (`@Observable`).

## Important Terms

| Term | Meaning |
| ---- | ------- |
| ARC | Automatic Reference Counting — compiler-inserted retain/release |
| Optional | Enum of `.some(value)` or `.none` |
| Value type | Copied on assignment (`struct`, `enum`) |
| Reference type | Shared on assignment (`class`, `actor`) |
| Copy-on-write | Share a buffer until a copy is mutated |
| Associated value | Data carried by an enum case |
| Protocol extension | Default implementation for all conformers |
| Associated type | Type placeholder chosen by each conformer |
| Opaque type (`some`) | One hidden concrete type |
| Existential (`any`) | Box holding any conforming type |
| Witness table | Function table used for protocol dispatch |
| Capture list | `[x, weak self]` — how a closure captures |
| Actor | Reference type that serialises access to its state |
| `@MainActor` | Global actor for the main (UI) thread |
| `Sendable` | Safe to share across concurrency domains |
| Actor reentrancy | Other calls may run inside an actor at each `await` |
| SIL | Swift Intermediate Language, where ARC is optimised |
| Property wrapper | Type that implements a property's storage |
| Result builder | Turns a block of statements into one value |

## Key Formulas / Rules

```
struct copy           = O(size of fields); collection copy = O(1) until first write
first write to shared = O(n) copy, then write
weak    → Optional, becomes nil;  unowned → non-optional, traps if dead
any P   = 40 B on 64-bit (3-word buffer + metadata + witness table), heap box if value > 24 B
class instance header = 16 B on 64-bit (metadata pointer + reference counts)
string.count          = O(n) (grapheme clusters)
after every await inside an actor: re-check state before acting
async/await, actors: Swift 5.5+ · any: 5.6+ · if let x: 5.7+ · macros, package: 5.9+ · typed throws, Swift 6 mode: 6.0+
```

## Related Chapters

* [References](../../01-computer-science-foundations/06-references/README.md) — strong, weak and reference counting
* [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) — how memory is organised
* [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md) — where values and objects live
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threads, races and locks
* [iOS](../../04-mobile-platform/ios/README.md) — the platform Swift runs on

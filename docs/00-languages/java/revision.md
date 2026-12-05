# Java — Revision Sheet

## Remember These Concepts

* `javac` → `.class` bytecode → D8/R8 → DEX → ART (interpreter + JIT + profile-guided AOT).
* Primitives hold values; references point to heap objects managed by the GC.
* `==` compares identity for references; use `equals` (and override `hashCode` with it).
* No null safety: annotate nullability, return `Optional`, validate at boundaries.
* Model data with records, closed states with sealed interfaces, constants with enums.
* Generics are invariant and erased; PECS: Producer `extends`, Consumer `super`.
* Checked exceptions = expected failures; unchecked = bugs; try-with-resources closes before `catch`.
* Concurrency: executors, futures, atomics, locks; `volatile` = visibility, not atomicity.
* On Android: syntax desugars; library APIs depend on API level or core library desugaring; no virtual threads.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Bytecode | Portable instructions for a virtual machine |
| DEX | Android's bytecode format, run by ART |
| D8 / R8 | Dexer / dexer + shrinker + optimizer |
| Desugaring | Rewriting newer language or library features for older runtimes |
| Autoboxing | Automatic `int` ↔ `Integer` conversion |
| Platform type | Kotlin's view (`T!`) of an unannotated Java type |
| Record | Immutable data class with generated members |
| Sealed interface | Interface with a fixed list of permitted subtypes |
| Type erasure | Generic type arguments removed at runtime |
| Happens-before | JMM guarantee that one action's effects are visible to another |

## Key Formulas / Rules

```
a.equals(b)  ⇒  a.hashCode() == b.hashCode()
Integer cache guaranteed for −128..127 → never rely on == for boxed values
? extends T → read as T (producer);  ? super T → write T (consumer)
try-with-resources order: body → close() → catch → finally
money: BigDecimal from String, or long minor units — never double
syntax feature → desugared;  library API → API level or core library desugaring
```

## Related Chapters

* [Kotlin](../kotlin/README.md) — the same runtime with null safety and coroutines
* [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) — heap, GC and memory
* [References](../../01-computer-science-foundations/06-references/README.md) — identity, equality and reference semantics
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threads, races and locks
* [HashMap](../../02-data-structures/09-hashmap/README.md) — why `equals`/`hashCode` matter
* [Android](../../04-mobile-platform/android/README.md) — ART, processes and the main thread

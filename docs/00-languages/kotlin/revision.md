# Kotlin — Revision Sheet

## Remember These Concepts

* Kotlin compiles to JVM bytecode (→ DEX on Android); same runtime, GC and collections as Java.
* `val` = read-only reference, `var` = mutable; types are inferred but static.
* `String` vs `String?`; handle nulls with `?.`, `?:`, smart casts — `!!` can crash.
* `==` is `equals`; `===` is identity.
* Data classes, sealed interfaces + exhaustive `when`, objects, enums and value classes model domains.
* Extension and scope functions add readable helpers; most compile to static or inlined code.
* `out` = producer (covariant), `in` = consumer (contravariant); `reified` needs `inline`.
* Read-only collections aren't immutable; sequences are lazy.
* No checked exceptions; `Result` / sealed results; never swallow `CancellationException`.
* Coroutines: `suspend`, `launch`, `async`, dispatchers, scopes; structured concurrency.
* `Flow` is cold; `StateFlow` is hot, conflated UI state; `SharedFlow` for events.
* KMP: `commonMain` + `expect`/`actual`; iOS gets a native framework.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Smart cast | Automatic cast after a type or null check |
| Platform type | `T!` — Java type with unknown nullability |
| Data class | Class with generated `equals`/`hashCode`/`toString`/`copy` |
| Sealed interface | Closed set of subtypes; enables exhaustive `when` |
| Value class | Type-safe wrapper usually represented by its underlying value |
| Suspend function | Function that can pause without blocking a thread |
| Structured concurrency | Coroutines form a parent–child tree with shared cancellation |
| Dispatcher | Decides which thread(s) run a coroutine |
| Cold / hot flow | Runs per collector / exists independently of collectors |
| `expect` / `actual` | KMP declaration in common code / platform implementation |

## Key Formulas / Rules

```
x?.f() → null if x is null;  x ?: d → d if x is null;  x!! → throws if null
Source<out T>: Source<Child> is a Source<Parent>
Sink<in T>:    Sink<Parent> is a Sink<Child>
parent waits for children; cancel parent → cancel children; child fails → siblings cancelled
catch specific exceptions in suspend code; rethrow CancellationException
UI state: private MutableStateFlow → public StateFlow → collectAsStateWithLifecycle
scope = lifetime of the work: lifecycleScope < viewModelScope < app scope; WorkManager beyond the process
```

## Related Chapters

* [Java](../java/README.md) — the shared runtime, collections and interop from the Java side
* [Kotlin Multiplatform](../../04-mobile-platform/kotlin-multiplatform/README.md) — sharing Kotlin with iOS
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threads, races and locks
* [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) — heap, GC and leaks
* [Android](../../04-mobile-platform/android/README.md) — lifecycles, the main thread and ANRs

# Kotlin — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Runs on | JVM / ART (via DEX), native (Kotlin/Native), JS / Wasm |
| Typing | Static with inference; `val` by default |
| Null safety | `T` vs `T?` in the type system |
| Data modelling | `data class`, `sealed interface`, `object`, `enum class`, `value class` |
| Errors | Unchecked exceptions, `Result`, sealed results |
| Concurrency | Coroutines, structured concurrency, `Flow` / `StateFlow` |
| Java interop | Full, both directions; `@Jvm*` annotations for Java callers |
| Android status | Preferred language (Kotlin-first since 2019) |

## Syntax Quick Reference

| Kotlin | Meaning |
| ------ | ------- |
| `val x = 1` / `var y = 2` | Read-only / mutable |
| `x?.foo()` / `x ?: d` / `x!!` | Safe call / default / assert non-null |
| `if (x is T)` | Type check + smart cast |
| `when (s) { is A -> … }` | Exhaustive over sealed types |
| `fun T.ext()` | Extension function |
| `a.copy(b = 1)` | Modified copy of a data class |
| `inline fun <reified T>` | Type available at runtime |

## Cost of Abstractions

| Feature | Cost |
| ------- | ---: |
| Null-safety operators | ~0 |
| Inline lambdas (`map`, `let`) | No allocation |
| Capturing non-inline lambda | 1 object |
| `List` chain of k steps | O(k·n) time, k intermediate lists |
| `Sequence` chain | O(n) worst case, stops early, per-element overhead |
| `List<Int>` | 1 boxed object per element |
| Suspended coroutine | 1 continuation object per suspended frame |

## Coroutine Scopes on Android

| Scope / tool | Cancelled when | Use for |
| ------------ | -------------- | ------- |
| `lifecycleScope` + `repeatOnLifecycle` | UI stops / is destroyed | Collecting UI updates |
| `viewModelScope` | `ViewModel.onCleared` | Screen data loading and actions |
| Injected app scope (`SupervisorJob`) | Process ends | Process-wide caches, sync triggers |
| WorkManager `CoroutineWorker` | Work completes (survives process death) | Guaranteed uploads and sync |
| `GlobalScope` | Never | Don't |

## Production Checklist

- [ ] No unexplained `!!`; platform types declared explicitly at Java boundaries
- [ ] Domain outcomes modelled as sealed types; no `else` on sealed `when`
- [ ] Data classes used as keys have only `val` properties
- [ ] No `GlobalScope`; scopes and dispatchers injected
- [ ] Blocking work in `withContext(Dispatchers.IO)`; repositories main-safe
- [ ] No broad `catch`/`runCatching` swallowing `CancellationException`
- [ ] UI state as one `StateFlow`, collected lifecycle-aware
- [ ] Java-facing APIs use `@JvmOverloads`/`@JvmStatic`/`@Throws` and callback adapters

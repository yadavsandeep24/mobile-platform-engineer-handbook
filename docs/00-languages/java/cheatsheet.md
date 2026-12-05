# Java — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Runs on | JVM (desktop/server), ART via DEX (Android) |
| Typing | Static, nominal; `var` for local inference |
| Null safety | None — annotations, `Optional`, checks |
| Memory | Garbage collected; leaks = unwanted reachability |
| Data modelling | `record`, `enum`, `sealed interface` |
| Errors | Checked (`IOException`) vs unchecked (`RuntimeException`) |
| Concurrency | Threads, `ExecutorService`, `CompletableFuture`, atomics |
| Android status | Fully supported; Kotlin-first for new code |

## Collections Complexity

| Collection | Get / lookup | Add | Remove | Ordered? |
| ---------- | -----------: | --: | -----: | -------- |
| `ArrayList` | O(1) by index | O(1) amortized at end | O(n) | Insertion |
| `LinkedList` | O(n) | O(1) at ends | O(1) at ends | Insertion |
| `ArrayDeque` | O(1) at ends | O(1) amortized | O(1) at ends | Insertion |
| `HashMap` / `HashSet` | O(1) average | O(1) average | O(1) average | No |
| `LinkedHashMap` | O(1) average | O(1) average | O(1) average | Insertion or access |
| `TreeMap` / `TreeSet` | O(log n) | O(log n) | O(log n) | Sorted |
| `PriorityQueue` | O(1) peek | O(log n) | O(log n) poll | Heap order |

## Modern Java on Android (conservative)

| Feature | Android |
| ------- | ------- |
| Lambdas, method refs, default methods | Yes (desugared) |
| `var`, switch expressions, text blocks | Yes (compile-time) |
| `java.time`, streams | API 26 / 24+, or core library desugaring |
| Records, sealed types | Recent AGP — verify your version |
| Pattern matching for `switch` | Verify toolchain support first |
| Virtual threads | No — use coroutines |

## Common Pitfalls

| Pitfall | Fix |
| ------- | --- |
| `==` on `String` / `Integer` | `equals` |
| `equals` without `hashCode` | Override both, or use a record |
| `double` money | `BigDecimal` (from String) / `long` paise |
| Remove inside for-each | `removeIf` / `Iterator.remove()` |
| Anonymous inner class in `Activity` | Static nested class, lifecycle-aware APIs |
| `volatile int count; count++` | `AtomicInteger` |

## Production Checklist

- [ ] Public APIs annotated `@Nullable` / `@NonNull`
- [ ] Value types immutable; `equals`/`hashCode` consistent (prefer records)
- [ ] Money in `BigDecimal` or minor units with explicit rounding
- [ ] No disk or network on the main thread (`StrictMode` in debug)
- [ ] Every executor has an owner and a shutdown
- [ ] Lint `NewApi` clean at minimum SDK; desugaring requirements documented
- [ ] LeakCanary in debug builds; no static references to `Context`/`View`
- [ ] Checked exceptions handled or wrapped with context — never swallowed

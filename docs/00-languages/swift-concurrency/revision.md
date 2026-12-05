# Swift Concurrency — Revision Sheet

## Remember These Concepts

* Every `await` is a potential suspension point: the task's frame moves to the heap and its thread runs other work.
* Non-actor async code runs on a cooperative pool of about one thread per core — never block in it.
* Structured children (`async let`, task groups) are cancelled with and awaited by their parent.
* `Task {}` inherits actor, priority and task-locals; `Task.detached` inherits nothing; neither inherits cancellation.
* Cancellation is a cooperative flag: cancellation-aware APIs throw, loops call `checkCancellation()`, `withTaskCancellationHandler` forwards to legacy cancel methods.
* A throwing task group cancels the remaining children on the first escaping error and waits for them.
* Actors serialise access but are reentrant: state can change at every `await`.
* `@MainActor` and custom global actors are shared isolation domains; crossing them needs `await` and `Sendable` values.
* Swift 6 mode: `Sendable` violations and global mutable state are errors; region-based isolation allows sending a value the sender no longer uses.
* `AsyncStream` bridges push APIs; pick a buffering policy; `onTermination` stops the producer.
* Continuations bridge callbacks; resume exactly once.
* `@TaskLocal` carries context to child tasks; awaiting escalates priority, blocking hides it.
* Test with injected dependencies and time; profile with the Swift Concurrency instruments, Hangs and Thread Sanitizer.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Suspension point | An `await` where the task may pause without blocking |
| Cooperative pool | Fixed-size thread pool for non-isolated async code |
| Structured concurrency | Children bounded by a parent scope |
| Unstructured task | `Task {}` — independent lifetime, inherits context |
| Detached task | `Task.detached` — independent, inherits nothing |
| Task group | Dynamic set of child tasks |
| Actor reentrancy | Other calls run inside an actor at each `await` |
| Global actor | App-wide actor attached by attribute (`@MainActor`) |
| Actor hop | Switching execution to another actor's executor |
| `Sendable` | Safe to cross isolation domains |
| Region-based isolation | Compiler tracking that allows sending non-`Sendable` values once |
| Continuation | Handle that resumes a suspended task from a callback |
| Buffering policy | What `AsyncStream` keeps when the consumer is slow |
| Task-local | Scoped value inherited by child tasks |
| Priority escalation | Raising a task's priority when a higher-priority task awaits it |

## Key Formulas / Rules

```
pool threads ≈ CPU cores; n blocking jobs take ≈ ceil(n / cores) rounds
check + update inside an actor: no await in between
continuation: resume exactly once on every path
throwing group: first escaping error → cancelAll → await all → rethrow
onTermination fires on: finish · consumer task cancelled · last reference released
Task {} inherits actor + priority + task-locals; never cancellation
async/await, actors: Swift 5.5 · complete checking sound: 5.10 · makeStream: 5.9 · Swift 6 mode: 6.0
Task.sleep(for:): iOS 16 · discarding task groups: iOS 17 · Mutex: iOS 18 · publisher.values: iOS 15
```

## Related Chapters

* [Swift](../swift/README.md) — the language basics, including the async/await introduction
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threads, races, locks
* [References](../../01-computer-science-foundations/06-references/README.md) — why tasks capturing `self` keep it alive
* [iOS](../../04-mobile-platform/ios/README.md) — app lifecycle and UI frameworks

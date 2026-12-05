# Swift Concurrency — Cheat Sheet

## At a Glance

| Need | Use |
| ---- | --- |
| Run a few things in parallel | `async let` |
| Run n things in parallel | `withTaskGroup` / `withThrowingTaskGroup` |
| Start async work from sync code | `Task { }` — store the handle |
| Escape the current actor and context | `Task.detached` (rarely) |
| Tie work to a view | `.task { }`, `.task(id:)` |
| Protect mutable state | `actor`; check + update without `await` |
| UI state | `@MainActor` |
| Share a domain across types | `@globalActor` |
| Wrap a callback | `withCheckedThrowingContinuation` |
| Wrap a delegate / stream | `AsyncStream.makeStream` + `onTermination` |
| Forward cancellation to legacy code | `withTaskCancellationHandler` |
| Carry request context | `@TaskLocal` |
| Timeout | Task group: operation vs sleeping child |

## Cancellation Quick Reference

| Code | Behaviour |
| ---- | --------- |
| `task.cancel()` | Sets the flag on the task and its structured children |
| `Task.isCancelled` | Read the flag |
| `try Task.checkCancellation()` | Throw `CancellationError` if set |
| `Task.sleep` | Throws `CancellationError` |
| `URLSession` async APIs | Throw `URLError(.cancelled)` |
| `async let` going out of scope | Cancelled and awaited automatically |
| `Task {}` inside a cancelled task | **Not** cancelled |

## Buffering Policies

| Policy | Keeps | Use for |
| ------ | ----- | ------- |
| `.unbounded` | Everything | Small, finite streams |
| `.bufferingNewest(n)` | Latest n | Locations, prices, progress |
| `.bufferingOldest(n)` | First n | Ordered events where new ones can be dropped |

## Cost Quick Reference

| Operation | Cost |
| --------- | ---: |
| Create a task | O(1), one allocation |
| Suspend / resume | O(1) |
| Actor hop | O(1) + queue wait |
| Group with n children | O(n) |
| `cancel()` on a tree | O(children) |
| Blocking call in the pool | Holds 1 of ≈ cores threads |

## Swift vs Other Platforms

| Concept | Swift | Kotlin | Dart | JavaScript |
| ------- | ----- | ------ | ---- | ---------- |
| Async function | `async` | `suspend` | `async` / `Future` | `async` / `Promise` |
| Parallel waits | task group | `coroutineScope` + `async` | `Future.wait` | `Promise.all` |
| Cancellation | built in | built in | streams only | `AbortController` |
| Shared state | actor (reentrant) | `Mutex` (held across suspend) | isolate | single thread |
| Streams | `AsyncStream` | `callbackFlow` | `StreamController` | async iterators |
| Race checks | compile time | none | by design | by design (JS) |

## Production Checklist

- [ ] Every unstructured `Task` has an owner that cancels it
- [ ] Screens use `.task` / `.task(id:)` or cancel stored tasks on exit
- [ ] No blocking calls (semaphores, sync I/O) in async code
- [ ] Actor methods: no `await` between check and update; in-flight work deduplicated
- [ ] UI types `@MainActor`; cross-domain types `Sendable`; no unjustified `@unchecked Sendable`
- [ ] Every continuation resumed exactly once on every path
- [ ] Streams have bounded buffers and stop producers in `onTermination`
- [ ] Long loops check cancellation
- [ ] Polling and retries have deadlines, backoff and jitter
- [ ] Tests inject time and dependencies; Thread Sanitizer in CI
- [ ] Swift 6 language mode per module when clean

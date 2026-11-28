# SDK Design Interviews — Revision Sheet

## Remember These Concepts

* An SDK runs inside someone else's app: their process, main thread, memory, app size and crash rate.
* Public API is forever; keep it small and make everything else internal.
* Start with the integrator's first ten lines of code.
* Framework: integrator journey → public API → threading and lifecycle → errors and results → footprint → security and privacy → versioning, compatibility, observability.
* Normal outcomes are typed results; exceptions are for misuse.
* Never hold a host's `Activity` or view controller; return results with lifecycle-safe APIs.
* No work at app launch; budget size, startup, memory and dependencies.
* Source compatibility ≠ binary compatibility; automate checks in CI.
* Semantic versioning: MAJOR breaking, MINOR features, PATCH fixes.
* Payments: publishable key in the app, amount fixed server-side, card data to tokenization, fulfil on webhooks.
* Observe health with sampled, privacy-safe telemetry by SDK version.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| SDK | A library other developers embed in their apps |
| Integrator | The developer using your SDK |
| Public API surface | Every public type and member integrators can use |
| Explicit API mode | Kotlin compiler mode requiring explicit visibility on public declarations |
| Source compatibility | Integrator code still compiles |
| Binary compatibility | Already-compiled code still works without recompiling |
| Semantic versioning | MAJOR.MINOR.PATCH meaning breaking / feature / fix |
| Deprecation | Marking an API for future removal, with a replacement |
| Drop-in UI | SDK-provided screens shown with one call |
| Headless API | Logic-only API; the host builds the UI |
| Publishable key | A client-safe key that can't move money on its own |
| Hyrum's Law | With enough users, every observable behaviour gets depended on |

## Key Formulas / Rules

```
Public = forever · internal = free to change
Outcomes → results · misuse → exceptions (fail fast in debug)
Results on the main thread · methods callable from any thread
initialize() = store config, no I/O
Adding a defaulted Kotlin parameter or a data class property breaks binary compatibility
Client result → display · server webhook → fulfilment
```

## Related Chapters

* [References](../../01-computer-science-foundations/06-references/README.md) — leaks from holding host objects
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threading contracts
* [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md) — memory and size budgets
* [System Design Interviews](../system-design/README.md) — idempotency, retries and sync
* [Mobile Platform Interviews](../mobile-platform/README.md) — lifecycle and process death

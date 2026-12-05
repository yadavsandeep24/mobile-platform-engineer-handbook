# SDK Engineering — Revision Sheet

## Remember These Concepts

* An SDK shares the host's process, main thread, startup, dependencies and download size.
* Small, typed, idiomatic public API; configuration objects in, result values out; documented threading.
* Source compatibility (still compiles) ≠ binary compatibility (precompiled code still runs).
* Kotlin default params, interface methods and public data classes break binaries; `@JvmOverloads` and builders help.
* Swift binary SDKs need library evolution; non-frozen enums need `@unknown default` in clients.
* Semantic versioning: patch = fixes, minor = additions, major = breaks.
* Deprecate with a named replacement; remove only in a major version.
* Minimize dependencies; one version per library per app; never expose dependency types.
* Lazy initialization, no main-thread work, never throw into host code, callbacks on main thread once.
* Measure size and startup in reference host apps; ship privacy manifests, consumer R8 rules, signatures.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| SDK | Library embedded in other developers' apps |
| Public API surface | Everything callers can depend on |
| Source compatibility | Old callers still compile |
| Binary compatibility | Old compiled callers still link and run |
| `@JvmOverloads` | Generates overloads for Kotlin default parameters |
| Library evolution | Swift resilience for binary frameworks (`.swiftinterface`) |
| `@frozen` | Swift type whose layout can't change |
| Semantic versioning | MAJOR.MINOR.PATCH compatibility promise |
| Caret range | `^2.4.0` = `>=2.4.0 <3.0.0` |
| Shading | Bundling a relocated private copy of a dependency |
| Consumer rules | R8/ProGuard rules shipped in an AAR |
| Privacy manifest | Apple's declaration of data use and required-reason APIs |

## Key Formulas / Rules

```
next version: any break → MAJOR+1.0.0; any addition → MINOR+1.0; else PATCH+1
^X.Y.Z (X ≥ 1) accepts versions ≥ X.Y.Z with the same X
Kotlin f(a, b = d) on JVM = f(a, b) + f$default(...)  →  f(a) disappears unless @JvmOverloads
SDK size cost = download(app with SDK) − download(app without SDK), release build
SDK startup cost = cold start(with) − cold start(without); target ≈ 0
```

## Related Chapters

* [SDK Design Interview](../../09-interview/sdk-design/README.md) — how these ideas are tested
* [Performance](../performance/README.md) — startup and size budgets
* [Kotlin Multiplatform](../kotlin-multiplatform/README.md) — sharing an SDK core
* [React Native](../react-native/README.md) and [Flutter](../flutter/README.md) — framework bindings

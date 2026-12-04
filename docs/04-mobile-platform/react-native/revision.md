# React Native — Revision Sheet

## Remember These Concepts

* React Native renders real native views; app logic runs in Hermes on the JS thread.
* UI thread: native views, input, mounting. JS thread: React render, effects, handlers.
* Old bridge: batched async JSON; serialization cost, no sync calls, eager modules, untyped.
* JSI: C++ interface; direct, optionally synchronous calls; foundation of the New Architecture.
* TurboModules: lazy native APIs via JSI. Codegen: typed TS spec → native interfaces.
* Fabric: render (JS, shadow nodes) → commit (Yoga layout) → mount (minimal mutations on UI thread).
* Hermes compiles JS to bytecode at build time; faster startup.
* Two heaps: Hermes (JS objects) and native (shadow nodes, views, images).
* Sync native calls only for cheap in-memory reads; everything else returns a `Promise`.
* OTA bundles must match the native runtime version; secrets stay native.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Bridge | Old async JSON channel between JS and native |
| JSI | JavaScript Interface: C++ API to the JS engine |
| Host object | C++ object exposed to JavaScript through JSI |
| TurboModule | Lazily loaded native module called via JSI |
| Codegen | Generates native interfaces from typed specs |
| Fabric | New Architecture renderer with a C++ shadow tree |
| Shadow tree | Immutable C++ tree of host components with layout |
| Yoga | C++ Flexbox layout engine |
| Mount | Applying view mutations on the UI thread |
| Hermes | Meta's JS engine with bytecode precompilation |
| OTA update | Downloading a new JS bundle without a store release |

## Key Formulas / Rules

```
re-render cost ≈ components re-rendered (memo stops propagation if props are equal)
mount cost ≈ number of mutations (differences between trees)
bridge call ≈ O(message size) × 2 (encode + decode) + queueing; JSI call ≈ O(1) + conversion
Number.MAX_SAFE_INTEGER = 2^53 − 1 = 9007199254740991 → send 64-bit IDs as strings
bundle may run ⇔ bundle.runtimeVersion == app.runtimeVersion
```

## Related Chapters

* [Flutter](../flutter/README.md) — the own-renderer alternative; Pigeon vs Codegen
* [Android](../android/README.md) and [iOS](../ios/README.md) — the hosts and threads underneath
* [Rendering](../rendering/README.md) — frames, vsync and lists across platforms
* [SDK Engineering](../sdk-engineering/README.md) — shipping native SDKs to framework users

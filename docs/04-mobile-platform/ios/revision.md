# iOS — Revision Sheet

## Remember These Concepts

* Apps are suspended seconds after leaving the screen; suspended apps run no code.
* Suspended apps can be terminated by jetsam with no callback; save on entering the background.
* Launch: kernel → `dyld` → `UIApplicationMain` → app delegate → scene → first frame.
* The main thread runs a run loop; all UI work is on it (`@MainActor`); 250 ms or more unresponsive is a hang.
* ARC frees class instances when the strong count reaches zero; cycles leak.
* `[weak self]` in stored closures; `weak` delegates; cancel long tasks and subscriptions.
* Footprint = dirty + compressed memory; jetsam limits it; memory warnings mean "free caches now".
* Background work uses system mechanisms: background URLSession, `beginBackgroundTask`, `BGTaskScheduler`, declared modes, push.
* Secrets in the Keychain; sensitive screens masked when inactive.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Suspended | In memory, frozen, no code runs |
| Jetsam | Kernel mechanism that terminates processes under memory pressure |
| Footprint | Dirty + compressed memory charged to the app |
| Run loop | The main thread's event loop |
| `@MainActor` | Global actor for main-thread code, checked by the compiler |
| ARC | Automatic Reference Counting |
| Retain cycle | Objects strongly referencing each other; never freed |
| `nsurlsessiond` | System daemon that runs background transfers |
| `BGTaskScheduler` | System-scheduled refresh and processing tasks |
| Keychain | Encrypted system store for secrets |
| MetricKit | On-device metrics and diagnostics delivered to the app |

## Key Formulas / Rules

```
frame budget = 1000 ms / refresh rate   (60 Hz ≈ 16.7 ms, 120 Hz ≈ 8.3 ms)
hang ≥ 250 ms main-thread unresponsiveness
decoded image bytes ≈ width_px × height_px × 4
strong count: +1 per strong reference, weak/unowned add 0; deinit at 0
background time is for finishing, not doing
```

## Related Chapters

* [Android](../android/README.md) — the same lifecycle ideas on Android
* [References](../../01-computer-science-foundations/06-references/README.md) — strong and weak references
* [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) — pages and footprints
* [Flutter](../flutter/README.md) — Flutter's engine on iOS
* [Offline-First](../offline-first/README.md) — storage and background sync in depth

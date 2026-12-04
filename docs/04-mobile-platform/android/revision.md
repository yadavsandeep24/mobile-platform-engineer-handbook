# Android — Revision Sheet

## Remember These Concepts

* Android treats processes as disposable: cached in the background, killed by `lmkd` under memory pressure.
* Stack: app → framework → ART and native libraries → HAL → Linux kernel.
* Kotlin → JVM bytecode → DEX (D8/R8) → run by ART with JIT and profile-guided AOT.
* Every app process is forked from Zygote; preloaded pages are shared copy-on-write.
* Four components: Activity, Service, BroadcastReceiver, ContentProvider; started by Intents.
* Binder carries every call to `system_server`; ~1 MB transaction buffer per process.
* Rotation recreates the Activity; the ViewModel survives. Process death runs no callback; saved state survives. Swipe-away leaves only disk.
* The main thread runs a Looper; messages run to completion, so slow ones delay frames; blocked input for ~5 s causes an ANR.
* Background work: coroutines (screen-scoped), WorkManager (guaranteed, deferrable), foreground services (user-visible, now).
* Flows that leave the app save an ID first and ask the server on return.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| ART | Android Runtime: runs DEX, JIT/AOT, GC |
| DEX | Dalvik Executable bytecode format |
| Zygote | Pre-warmed process that forks every app |
| Binder | Kernel IPC used for system calls between processes |
| Parcel | Flat buffer of data sent over Binder |
| Looper / MessageQueue | Main-thread event loop and its time-ordered queue |
| Choreographer | Schedules frame callbacks on vsync |
| ANR | Application Not Responding dialog |
| `lmkd` | Low-memory killer daemon |
| `SavedStateHandle` | ViewModel-side access to saved instance state |
| Configuration change | Rotation, theme, locale, window size change |

## Key Formulas / Rules

```
frame budget = 1000 ms / refresh rate   (60 Hz ≈ 16.7 ms, 120 Hz ≈ 8.3 ms)
lateness of message k = start time of k − due time of k
  (every message waits for all earlier messages to finish)
survival:  field < ViewModel (config change) < saved state (process death) < disk (everything)
saved state: IDs and indexes only — tens of KB at most
```

## Related Chapters

* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threads and event loops
* [Priority Queue](../../02-data-structures/14-priority-queue/README.md) — the MessageQueue's ordering
* [iOS](../ios/README.md) — the same ideas on Apple platforms
* [Rendering](../rendering/README.md) — what happens inside each frame
* [Offline Sync](../../08-system-design/offline-sync/README.md) — durable outboxes

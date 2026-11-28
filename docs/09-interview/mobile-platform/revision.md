# Mobile Platform Interviews — Revision Sheet

## Remember These Concepts

* The platform round tests how well you understand the mobile environment, not API trivia.
* Eight topic areas: lifecycle, memory, threading, rendering, networking, storage and security, build and release, observability.
* Five-layer answer: what it is → how it works inside → how it fails → how you detect it → how you fix and prevent it.
* Check in with the interviewer after the first three layers.
* `ViewModel` survives rotation, not process death; saved state survives background kills; the database survives everything.
* Frame budget: 16.7 ms at 60 Hz, 8.3 ms at 120 Hz. Miss it and a frame drops.
* The main thread draws and handles input; disk, network, parsing and decoding go elsewhere.
* Measure before fixing; verify with the same measurement; watch a production metric afterwards.
* Map every concept across Android, iOS, Flutter and React Native.
* For the platform you know less well, answer from the concept and flag what you'd verify.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Process death | The OS kills a background app's process to reclaim memory |
| Saved instance state | Small state the OS hands back when recreating a screen |
| ANR | Android's "App Not Responding": main thread blocked too long |
| Jank | Visible stutter from dropped frames |
| Cold / warm / hot start | Launch with no process / process alive / screen alive |
| Retain cycle | Objects holding strong references to each other under ARC |
| GC root | A reference the garbage collector always treats as live |
| Isolate | A Dart unit of execution with its own heap and thread |
| JSI | React Native's C++ interface for direct JS–native calls |
| Keystore / Keychain | Platform services for protecting keys and secrets |
| Thermal throttling | The OS slows the processor to limit heat |

## Key Formulas / Rules

```
Frame budget = 1000 ms / refresh rate      → 60 Hz ≈ 16.7 ms, 120 Hz ≈ 8.3 ms
Bitmap bytes = width × height × 4          (ARGB_8888)
Model weights ≈ parameters × bytes/param   → 1B params at 4-bit ≈ 0.5 GB
Android input ANR ≈ 5 s without a response
Saved state: small values only (Binder buffer ≈ 1 MB, shared)
```

## Related Chapters

* [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) — RAM, addresses and why memory runs out
* [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md) — where objects live
* [References](../../01-computer-science-foundations/06-references/README.md) — strong, weak and retain cycles
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threads and the main thread
* [Coding Interviews](../coding/README.md) — the practical coding round
* [System Design Interviews](../system-design/README.md) — the same knowledge applied to whole systems

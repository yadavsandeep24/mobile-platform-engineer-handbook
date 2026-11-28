# Memory Fundamentals — Cheat Sheet

## At a Glance

| Concept          | Summary                                         |
| ---------------- | ----------------------------------------------- |
| RAM              | Fast, volatile working memory for running apps  |
| Storage          | Slow, persistent; data must be loaded into RAM  |
| CPU              | Executes program instructions                   |
| Memory Address   | Identifies one byte in memory                   |
| Random Access    | Directly access any memory location             |
| Virtual Memory   | Per-process address space mapped to RAM in pages |
| MMU / TLB        | Hardware that translates virtual → physical addresses |
| Page Fault       | Access to an unmapped/non-resident page; OS steps in |
| Variable         | Represents stored data in source code           |
| Reference        | Address of a heap object                        |
| GC / ARC         | Reclaim unreachable objects (Kotlin, Dart / Swift) |
| Process Death    | OS kills the app; all in-memory state is lost   |

## Memory Hierarchy

| Level | Size on a phone | Approx. latency |
| ----- | --------------- | --------------: |
| Registers | bytes | ~0.3 ns |
| L1–L3 cache | KB–MB | ~1–10 ns |
| RAM | 4–16 GB | ~100 ns |
| Flash | 64 GB–1 TB | ~50–100 µs |
| Network | — | ~20–500 ms |

## Key Formulas

```
Array index address   = Base Address + (Index × Element Size)
Max addressable bytes = 2^(address bits)        // 32-bit → 4 GB
Bitmap memory         = width × height × bytes per pixel   // ARGB_8888 = 4
AI model weights      = parameters × bits per weight ÷ 8
```

## Complexity Quick Reference

| Operation                        | Complexity | Reason              |
| -------------------------------- | ---------: | ------------------- |
| Read a known memory address      |       O(1) | Direct access       |
| Search an unsorted collection    |       O(n) | Sequential search   |
| Access an array element by index |       O(1) | Address calculation |
| Find an object without an index  |       O(n) | Sequential lookup   |

## Platform Memory Signals

| | Android | iOS | React Native |
| --- | --- | --- | --- |
| Per-app limit | Java heap cap (`getMemoryClass()`) → `OutOfMemoryError` | Footprint limit → jetsam | Host OS limit, shared by JS + native heaps |
| Pressure warning | `onTrimMemory()` | `didReceiveMemoryWarning` | `AppState` `memoryWarning` event |
| Process killer | `lmkd` (low-memory killer) | jetsam | Host OS (`lmkd` / jetsam) |
| Lifetime model | Tracing GC (ART) | ARC (reference counting) | Hermes GC (JS) + ART / ARC (native) |
| Leak tools | LeakCanary, Memory Profiler | Memory Graph Debugger, Instruments | Hermes heap snapshots + native profilers |

## Production Checklist

- [ ] Decode images at display size; bounded LRU image cache
- [ ] Every in-memory cache has an owner, a size cap, and a TTL
- [ ] Caches shrink on `onTrimMemory` / memory warnings
- [ ] State the user would hate to lose is persisted (survives process death)
- [ ] Sensitive data in `CharArray`/`ByteArray`, wiped after use, never logged
- [ ] Memory budget per feature/SDK, tested on the lowest-RAM supported device
- [ ] No Activity/Context/`self` captured by long-lived objects or closures
- [ ] React Native: every `useEffect` subscription, timer, and listener has a cleanup; long lists use `FlatList`
- [ ] Production metrics: footprint, OOM rate, low-memory kills, by device RAM tier

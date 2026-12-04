# iOS — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Code model | Native machine code, ARC, no GC, no VM |
| App states | Not running → inactive ⇄ active → background → suspended |
| Termination | Jetsam, no callback; save on `.background` |
| UI thread | Main run loop, `@MainActor`; hang ≥ 250 ms |
| Memory | Footprint = dirty + compressed; limits per device |
| Secrets | Keychain with a strict accessibility class |

## Budgets (approximate)

| Item | Value |
| ---- | ----: |
| Frame at 60 / 120 Hz | 16.7 / 8.3 ms |
| Hang threshold | 250 ms |
| Launch watchdog | about 20 s |
| Time before suspension | a few seconds |
| `beginBackgroundTask` | system-decided, typically up to about 30 s |
| `BGAppRefreshTask` | about 30 s, when the system chooses |

## Background Work

| Need | Use |
| ---- | --- |
| Large upload or download | Background `URLSession` |
| Finish a just-started task | `beginBackgroundTask` / `endBackgroundTask` |
| Occasional refresh | `BGAppRefreshTask` + refresh on foreground |
| Heavy maintenance | `BGProcessingTask` (power, network constraints) |
| Continuous audio, location, VoIP | Background modes |
| Server has news | Push (alert or silent, throttled) |

## ARC Quick Rules

| Situation | Use |
| --------- | --- |
| Delegate property | `weak var delegate` |
| Stored closure that uses `self` | `[weak self]` |
| Child that can't outlive its parent | `unowned` (carefully) |
| Repeating `Timer` | `[weak self]` + `invalidate()` |
| Long `Task` | Store it and `cancel()` on dismissal |

## Production Checklist

- [ ] State saved on `.background`; screens restore after termination
- [ ] No strong `self` in stored closures; Memory Graph clean after dismissing each screen
- [ ] No synchronous I/O on the main thread; Swift 6 concurrency checking enabled
- [ ] Downloads and uploads on background `URLSession`
- [ ] Caches released on memory warnings and on entering the background
- [ ] Images decoded at display size
- [ ] Secrets in the Keychain; sensitive views masked when inactive
- [ ] MetricKit collected: hangs, launch, memory and background exits per release
- [ ] Phased release with a gate on hangs and terminations

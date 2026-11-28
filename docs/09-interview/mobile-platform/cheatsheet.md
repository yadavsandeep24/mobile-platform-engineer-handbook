# Mobile Platform Interviews — Cheat Sheet

## At a Glance

| Layer | Question | Example (leak) |
| ----- | -------- | -------------- |
| 1. What | One-sentence definition | Unneeded object still referenced |
| 2. How | Runtime mechanism | Reachable from a GC root / retain cycle |
| 3. Fails | What users see | Memory grows → OOM, background kills |
| 4. Detect | Tools and metrics | LeakCanary, Instruments, OOM rate |
| 5. Fix | Code + guardrails | Lifecycle scopes, `[weak self]`, CI checks |

## What Survives What

| Event | ViewModel | Saved state | Database |
| ----- | :-------: | :---------: | :------: |
| Rotation | ✓ | ✓ | ✓ |
| Killed in background | ✗ | ✓ | ✓ |
| Swiped away / force-stopped | ✗ | ✗ | ✓ |

## Numbers (approximate)

| Fact | Value |
| ---- | ----- |
| Frame budget 60 / 90 / 120 Hz | 16.7 / 11.1 / 8.3 ms |
| Android input ANR | ~5 s |
| Bitmap memory | width × height × 4 bytes |
| Full-screen 1080 × 2400 bitmap | ~10 MB |
| 1B-parameter model at 4-bit | ~0.5 GB weights |

## Concept Map Across Platforms

| Concept | Android | iOS | Flutter | React Native |
| ------- | ------- | --- | ------- | ------------ |
| Screen state holder | `ViewModel` | `ObservableObject` / `@Observable` | `ChangeNotifier` / Riverpod | hooks / store |
| Restore after kill | `SavedStateHandle` | `@SceneStorage`, `NSUserActivity` | `RestorationMixin` | persist + rehydrate |
| Cancel with lifecycle | `viewModelScope`, `repeatOnLifecycle` | `.task`, `Task.cancel()` | `dispose` | `useEffect` cleanup |
| Background work | WorkManager | `BGTaskScheduler`, background `URLSession` | platform plugins | native modules |
| Off-main CPU work | `Dispatchers.Default` | tasks off `@MainActor` | `Isolate.run` | native module / worklet |
| Leak tool | LeakCanary | Instruments Leaks | DevTools Memory | Hermes heap snapshot |
| Secrets | Keystore | Keychain | `flutter_secure_storage` (wraps both) | Keychain/Keystore libraries |

## Production Checklist

- [ ] No disk, network or parsing on the main thread (StrictMode / Main Thread Checker clean)
- [ ] Critical flows survive process death (tested with `adb shell am kill`)
- [ ] Images decoded at display size, caches bounded
- [ ] Listeners, timers and subscriptions released with the lifecycle
- [ ] Must-finish work in WorkManager / background `URLSession`
- [ ] Tokens in Keystore / Keychain; sensitive screens protected
- [ ] Cold start, frames, ANRs, crashes and OOMs tracked per release and device class
- [ ] Staged rollout with a halt threshold

# Android — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Process model | Forked from Zygote; killed by `lmkd` when cached and memory is low |
| Runtime | ART runs DEX; JIT + profile-guided AOT |
| Entry points | Activity, Service, BroadcastReceiver, ContentProvider |
| IPC | Binder; ~1 MB buffer per process |
| UI thread | One Looper; 16.7 ms frames at 60 Hz; ANR after ~5 s blocked input |
| State | ViewModel (rotation), saved state (process death), disk (everything) |

## Costs and Limits (approximate)

| Item | Value |
| ---- | ----: |
| Frame budget at 60 / 90 / 120 Hz | 16.7 / 11.1 / 8.3 ms |
| Input dispatch ANR | 5 s |
| Foreground broadcast receiver | 10 s |
| Binder transaction buffer | ~1 MB per process |
| Recommended saved state | tens of KB |
| Per-app ART heap | a few hundred MB, device-dependent |

## Background Work

| Need | Use |
| ---- | --- |
| Only while the screen is open | Coroutine in `viewModelScope` |
| Must happen eventually, survive reboot | WorkManager (constraints, backoff) |
| User-visible, must start now | WorkManager `setForeground` or typed foreground service |
| At an exact time | `AlarmManager` exact alarm (permission) or server push |
| React to a system event | Short `BroadcastReceiver` → enqueue work |

## Production Checklist

- [ ] Every screen survives "Don't keep activities"
- [ ] User-created data written to Room/DataStore as it happens
- [ ] Saved state holds only IDs and indexes
- [ ] StrictMode on in debug; no disk or network on the main thread
- [ ] LeakCanary in debug and UI tests
- [ ] Large memory released in `onTrimMemory(TRIM_MEMORY_UI_HIDDEN)`
- [ ] Background work through WorkManager; foreground services declare a type
- [ ] External hand-offs (payments) reconcile with the server on return
- [ ] Monitoring: ANR rate, crash rate, `ApplicationExitInfo` reasons, cold start p90

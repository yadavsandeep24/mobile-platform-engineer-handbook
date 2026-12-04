# React Native — Homework

## Exercise 1

PayFlow's server returns transaction IDs as 64-bit integers, for example `9007199254740993`. A React Native screen reads them with `JSON.parse` and displays them. What does the user see, and why? What is the largest integer a JS `number` holds exactly? Propose a fix for both the API and the TurboModule spec.

## Exercise 2

Using the diff model from the [Kotlin example](./README.md#10-kotlin-example), the list changes from rows `[t1 pending, t2 success, t3 pending]` to `[t1 pending, t3 success]`. List the mutations. How many native views are touched, out of the nine in the old tree?

## Exercise 3

A transaction list renders 20 visible rows. Each row is wrapped in `memo`. The parent passes `onPress={() => select(item.id)}` to every row and keeps `selectedId` in state. When the user selects one row, how many rows re-render? How many if the parent passes a `useCallback`-wrapped `onSelect` and each row receives `selected={item.id === selectedId}`? Explain.

## Exercise 4

Classify each native method as synchronous or asynchronous in a TurboModule spec, and justify: (a) `isBiometricsAvailable()` that reads a cached flag; (b) `readLessonFile(id)` returning 2 MB of text; (c) `currentLocale()`; (d) `signPayload(bytes)` using a hardware-backed key; (e) `getFreeDiskBytes()` from a filesystem stat call.

## Exercise 5

EduVerse ships native builds with runtime versions `4.0` and `4.1` (4.1 added a new TurboModule, `Recorder`). OTA bundles: bundle A (JS bug fix, no new native calls), bundle B (new screen using `Recorder`). Which bundles may each runtime receive? What happens if bundle B reaches a 4.0 app, and how do update services prevent it?

---

# Model Homework Answers

### Exercise 1

The user sees **9007199254740992** — off by one. JS numbers are IEEE-754 doubles with a 53-bit significand, so the largest exactly representable integer is `Number.MAX_SAFE_INTEGER` = 2⁵³ − 1 = **9007199254740991**. `JSON.parse` rounds larger integers to the nearest representable double, silently.

Fix: send IDs as **strings** in the API (`"id": "9007199254740993"`) and declare them as `string` in the TurboModule spec. Native code passing Kotlin `Long` or Swift `Int64` IDs to JS must convert them to strings too. Money in paise fits safely (a balance would need to exceed about ₹90 trillion to lose precision).

---

### Exercise 2

```
Update(tag=st-t3, changed={text=success})
Delete(tag=row-t2)
```

Two mutations: update one `Text`, and delete row t2's view (its two child texts go with it). The other views — the list, row t1 and its texts, row t3 and its amount — are untouched. The UI thread's work is proportional to the two differences, not the nine views.

---

### Exercise 3

**First version: all 20 rows re-render.** The inline arrow creates a new function on every parent render, so each row's `onPress` prop changes and `memo`'s shallow comparison fails for every row.

**Second version: 2 rows re-render** — the previously selected row (`selected` became `false`) and the newly selected row (`selected` became `true`). `onSelect` is the same function across renders thanks to `useCallback`, and the other 18 rows receive identical props, so `memo` skips them.

---

### Exercise 4

| Method | Choice | Why |
| ------ | ------ | --- |
| (a) Cached flag | Sync | Constant-time memory read |
| (b) 2 MB file | Async | File I/O and a large string conversion would block the JS thread |
| (c) Locale | Sync | Cheap, already in memory |
| (d) Hardware signing | Async | Secure hardware operations can take noticeable time and may prompt for biometrics |
| (e) Free disk bytes | Async (or sync only if cached) | A filesystem call is usually fast but can stall on a busy device; don't risk the JS thread |

Rule: synchronous only when it's guaranteed to be fast and in-memory.

---

### Exercise 5

| Runtime | Bundle A | Bundle B |
| ------- | :------: | :------: |
| 4.0 | Yes | **No** |
| 4.1 | Yes | Yes |

Bundle B calls `Recorder`, which doesn't exist in the 4.0 binary. `TurboModuleRegistry.getEnforcing('Recorder')` would throw when the module is loaded — a crash or broken screen.

Update services prevent this by targeting bundles at a **runtime version** (or native build fingerprint): each app only downloads bundles built for its exact runtime. Bundle A is published separately for 4.0 and 4.1. Teams also avoid `getEnforcing` for optional features in shared code and use `TurboModuleRegistry.get`, checking for `null`.

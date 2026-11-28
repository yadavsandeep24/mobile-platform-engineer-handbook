# References — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Reference | Handle to a heap object |
| Assignment | Copies the handle → alias |
| Passing to a function | Copy of the handle → can mutate, can't reassign caller's variable |
| Identity vs equality | Same object vs same value |
| Shallow vs deep copy | Shared elements vs duplicated elements |
| Read-only vs immutable | Can't change through this reference vs can't change at all |
| Strong vs weak | Keeps alive vs doesn't |
| Leak | Reachable but unneeded |

## Identity and Equality by Platform

| | Kotlin | Dart | Swift | JavaScript |
| --- | --- | --- | --- | --- |
| Identity | `===` | `identical()` | `===` (classes) | `===` / `Object.is` |
| Equality | `==` → `equals()` | `==` → `operator ==` | `==` → `Equatable` | none built in |
| Value type | `data class`, `value class` | records, `const` | `struct`, `enum` | — |
| Can't reassign | `val` | `final` | `let` | `const` |

## Non-Owning References

| Platform | Weak | Notes |
| -------- | ---- | ----- |
| Kotlin / Android | `WeakReference`, `WeakHashMap` | Prefer lifecycle scoping; `LruCache` over `SoftReference` |
| Dart | `WeakReference`, `Finalizer` | Dart 2.17+ |
| Swift | `weak` (becomes nil), `unowned` (doesn't) | Delegates and back-references are `weak` |
| JavaScript | `WeakMap`, `WeakRef` (where supported) | Keys/targets don't stay alive |

## Complexity Quick Reference

| Operation | Cost |
| --------- | ---: |
| Copy a reference | O(1) |
| Shallow copy | O(n) |
| Deep copy | O(graph size) |
| `===` | O(1) |
| `==` on data class / list | O(size) |
| `hashCode()` on a list | O(n) |
| Swift COW copy | O(1), O(n) on first write |

## Common Bugs and Fixes

| Bug | Fix |
| --- | --- |
| "Draft" edits change the original | `toMutableList()` + immutable elements; save `toList()` snapshot |
| `HashSet` / `HashMap` misses equal keys | Override `hashCode` with `equals`, or use `data class` |
| Activity leak via singleton listener | Unregister in matching lifecycle callback; `repeatOnLifecycle` |
| Swift retain cycle with closure | `[weak self]` capture; `weak var delegate` |
| UI doesn't update after `list.add` | Assign a new list; `mutableStateListOf` |
| SDK state changed by caller | Defensive copy at the boundary |
| Inference result changes after next run | Copy values out of the output buffer |

## Production Checklist

- [ ] State classes are immutable (`val`, read-only collections, structs)
- [ ] Each piece of mutable state has exactly one owner
- [ ] Module and SDK boundaries copy inputs and return snapshots
- [ ] No long-lived object references an Activity, View, or Fragment
- [ ] Every listener or subscription is removed by the lifecycle that added it
- [ ] `equals` and `hashCode` are consistent; map keys are small and stable
- [ ] UI state updates assign new values instead of mutating in place
- [ ] LeakCanary / Memory Graph checks in debug and CI

# Kotlin Multiplatform — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Shares | Logic by default; UI optionally (Compose Multiplatform) |
| Android | Kotlin/JVM — ordinary Kotlin library |
| iOS | Kotlin/Native → framework + Objective-C header |
| Platform access | `expect`/`actual`, or injected interfaces |
| Memory on iOS | Tracing GC; Swift references retain Kotlin objects |
| Delivery | XCFramework via SPM, CocoaPods or direct Gradle build |

## Kotlin → Swift

| Kotlin | Swift |
| ------ | ----- |
| `Int` / `Long` | `Int32` / `Int64` |
| `String`, `List`, `Map` | `String`, `[T]`, `[K: V]` |
| Default arguments | Not exported |
| `sealed interface` | Protocol + subclasses (`default` needed) |
| `object` | Class with `shared` |
| `suspend fun` | `async throws` |
| `Flow<T>` | Needs wrapper (SKIE, KMP-NativeCoroutines) |
| Top-level function in `Ids.kt` | `IdsKt.function()` |

## Costs

| Item | Cost |
| ---- | ---: |
| Android runtime overhead | None |
| iOS call into Kotlin | Small, constant |
| Strings and collections across the boundary | O(size) when bridged |
| iOS binary | + a few MB runtime per framework (approximate) |
| Build | Kotlin/Native slower than JVM; build only needed architectures |

## What to Share

| Share | Keep native |
| ----- | ----------- |
| Validation, money, scoring rules | UI |
| Models and serialization | Payment card entry, UPI intents |
| Networking, repositories, sync | Keystore / Keychain, biometrics |
| State machines, retry policy | Media players, background scheduling |

## Production Checklist

- [ ] Public API designed for Swift (no default args, sealed results, no raw Flows)
- [ ] Exceptions caught at the boundary; `CancellationException` rethrown
- [ ] `commonTest` runs on JVM and iOS simulator in CI
- [ ] Golden test vectors shared with any other implementation
- [ ] One umbrella framework; dSYMs archived
- [ ] Binary-compatibility and header diff checks on every release
- [ ] `[weak self]` in Swift closures passed to Kotlin
- [ ] iOS engineers review the Swift-facing API

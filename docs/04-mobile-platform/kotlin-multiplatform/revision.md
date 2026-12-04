# Kotlin Multiplatform — Revision Sheet

## Remember These Concepts

* KMP shares Kotlin logic across Android and iOS; UI stays native by default.
* Compose Multiplatform optionally shares UI; it's a separate choice.
* Source sets: `commonMain` (shared), `androidMain`, `iosMain`, `commonTest`.
* `expect` declares; `actual` implements per platform. Prefer injected interfaces for stateful services.
* Android: Kotlin/JVM, no extra runtime. iOS: Kotlin/Native via LLVM → framework + Objective-C header.
* Swift sees Kotlin through Objective-C: `Int` → `Int32`, no default arguments, sealed → subclasses, suspend → `async throws`, Flow needs a wrapper.
* Kotlin/Native tracing GC + Swift ARC; cross-boundary cycles need `[weak self]`.
* Undeclared Kotlin exceptions crash Swift callers; return sealed results.
* Ship one umbrella framework; deliver via SPM, CocoaPods or direct integration.
* Adopt incrementally; verify with `commonTest` on every target and golden vectors.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| KMP | Kotlin Multiplatform |
| Source set | Folder of code compiled for a set of targets |
| `expect` / `actual` | Common declaration / platform implementation |
| Kotlin/Native | Compiler from Kotlin to native code via LLVM |
| XCFramework | Apple bundle with frameworks for several architectures |
| Umbrella framework | One framework exporting all shared modules |
| SKIE | Plugin that improves the Swift API of KMP frameworks |
| Swift export | JetBrains' in-progress direct Swift API generation |
| Golden test vectors | Shared file of inputs and expected outputs |
| Compose Multiplatform | Jetpack Compose for iOS, desktop and web |

## Key Formulas / Rules

```
money: paise = rupees × 100 + paise digits   (integers only, never Double × 100)
Kotlin Int ↔ Swift Int32;  Kotlin Long ↔ Swift Int64
suspend fun f(): T   →   func f() async throws -> T
top-level fun in Ids.kt   →   IdsKt.fn() in Swift
n separate K/N frameworks → n runtimes + incompatible types → use 1 umbrella
```

## Related Chapters

* [Android](../android/README.md) and [iOS](../ios/README.md) — the two hosts
* [Flutter](../flutter/README.md) and [React Native](../react-native/README.md) — UI-sharing alternatives
* [SDK Engineering](../sdk-engineering/README.md) — versioning and distributing shared code
* [Payment System](../../08-system-design/payment-system/README.md) — the state machine PayFlow shares

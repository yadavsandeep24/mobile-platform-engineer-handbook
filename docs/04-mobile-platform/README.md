# Volume 4 – Mobile Platform

> *"Every app is a guest of its operating system. Platform engineers know the house rules."*

Volumes 1–3 explained how computers, data structures and algorithms work. This volume looks at the platforms mobile apps actually run on — Android, iOS, Flutter, React Native and Kotlin Multiplatform — and at the cross-cutting engineering every production app needs: rendering, navigation, performance, offline-first design and SDK engineering.

Each chapter explains what the platform does underneath your code: how processes start and die, how a frame reaches the screen, how JavaScript or Dart talks to native code, how an SDK lives inside someone else's app. That knowledge is what turns "it works on my phone" into an app that survives process death, budget devices, bad networks and years of releases.

## Chapters

| Chapter | What you'll learn |
| ------- | ----------------- |
| [Android](./android/README.md) | Zygote and ART, app components, Binder, the Looper, lifecycles, process death and background work |
| [iOS](./ios/README.md) | App states, the run loop, ARC and retain cycles, jetsam, background execution and the Keychain |
| [Flutter](./flutter/README.md) | The engine and embedder, the three trees, the frame pipeline, keys, isolates and platform channels |
| [React Native](./react-native/README.md) | The old bridge, JSI, TurboModules, Codegen, Fabric, Hermes and the two heaps |
| [Kotlin Multiplatform](./kotlin-multiplatform/README.md) | Source sets, `expect`/`actual`, Kotlin/Native, Swift interop and sharing logic with native UI |
| [Rendering](./rendering/README.md) | Vsync, buffering, the frame pipeline on each platform, layers, overdraw and measuring jank |
| [Navigation](./navigation/README.md) | Back stacks, typed routes, verified deep links, synthetic stacks, auth redirects and link security |
| [Performance](./performance/README.md) | Startup critical paths, Baseline Profiles, lab and field metrics, budgets and regression gates |
| [Offline-First](./offline-first/README.md) | Local sources of truth, real connectivity, storage choices, freshness, migrations and eviction |
| [SDK Engineering](./sdk-engineering/README.md) | API design, source and binary compatibility, semantic versioning, dependencies and distribution |

## How to Read This Volume

Read **Android** and **iOS** first: every other chapter builds on their lifecycles, threads and memory models. **Flutter**, **React Native** and **Kotlin Multiplatform** can then be read in any order — together they compare the three main ways of sharing code across platforms. The last five chapters are cross-cutting: **Rendering** before **Performance** works best, and **Offline-First** pairs with Volume 8's [Offline Sync](../08-system-design/offline-sync/README.md).

Every chapter follows the book's structure: concepts and internal working, a step-by-step worked example, cost analysis, platform examples in Kotlin, Dart, Android, Flutter, iOS and React Native, applications to FinTech, EdTech and AI, and a Design Decision Lab.

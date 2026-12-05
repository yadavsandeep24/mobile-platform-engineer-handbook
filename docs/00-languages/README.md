# Volume 0 – Languages

> *"You can't reason about a platform until you can read its language fluently."*

Every later volume shows examples in Kotlin, Swift, Dart, and TypeScript, side by side. This volume makes sure you can read and write all of them — and understand how each one manages memory, models absence (null and optionals), handles errors, and runs concurrent work. It also introduces the declarative UI frameworks the platform volumes build on.

Each chapter teaches one language or framework from first principles, through a mobile lens, and compares its ideas with the others: Kotlin nullable types next to Swift optionals, coroutines next to Swift concurrency and Dart isolates, sealed classes next to Swift enums and TypeScript discriminated unions.

## Chapters

| Chapter | What you'll learn |
| ------- | ----------------- |
| [Java](./java/README.md) | The JVM and ART, classes and interfaces, generics, exceptions, threads, and what modern Java features Android can use |
| [Kotlin](./kotlin/README.md) | Null safety, data and sealed classes, extensions, lambdas, collections, Java interop, and Multiplatform basics |
| [Kotlin Coroutines](./kotlin-coroutines/README.md) | Suspend functions, structured concurrency, dispatchers, cancellation, exceptions, Flow, and testing |
| [Jetpack Compose](./jetpack-compose/README.md) | Declarative UI, composition and recomposition, state, side effects, and performance |
| [Swift](./swift/README.md) | Optionals, value and reference types, protocols, generics, closures, error handling, and ARC |
| [Swift Concurrency](./swift-concurrency/README.md) | async/await, tasks and cancellation, task groups, actors, `Sendable`, and async sequences |
| [SwiftUI](./swiftui/README.md) | Views as values, state and data flow, layout, navigation, and performance |
| [Dart](./dart/README.md) | Sound null safety, classes and mixins, records and patterns, futures, streams, and isolates |
| [JavaScript](./javascript/README.md) | Scope and closures, prototypes, the event loop, promises, and JavaScript in React Native |
| [TypeScript](./typescript/README.md) | Structural types, unions and narrowing, generics, strict mode, and typing React Native code |

## How to Read This Volume

You don't need every chapter before starting Volume 1. Read the languages of the platforms you work on, then come back to the others when a later chapter's examples need them:

* **Android:** Java → Kotlin → Kotlin Coroutines → Jetpack Compose
* **iOS:** Swift → Swift Concurrency → SwiftUI
* **Flutter:** Dart
* **React Native:** JavaScript → TypeScript

Every chapter follows the book's structure: concepts and internal working, a worked example, cost analysis, comparisons with the other platform languages, applications to FinTech, EdTech, and AI, and a Design Decision Lab.

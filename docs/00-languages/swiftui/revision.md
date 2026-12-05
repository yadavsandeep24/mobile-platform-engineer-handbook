# SwiftUI — Revision Sheet

## Remember These Concepts

* SwiftUI is declarative: **UI = f(state)**. You change state; SwiftUI updates the real views.
* A `View` is a small value-type description (a struct). `body` returns more descriptions. The thing on screen is owned by SwiftUI.
* `some View` hides a concrete type that encodes the whole structure: stacks, `if`/`else` branches and every modifier.
* **Identity** decides which view is which: structural (position and type) or explicit (`ForEach` ids, `.id(_:)`).
* `@State`, `.task`, focus and platform views live as long as the **identity**, not the struct.
* `@State` owns values; `@Binding` writes a parent's value; `@Observable` models are observed per property; `@Bindable` makes bindings to a passed-in model; `@Environment` passes values down the tree.
* `ObservableObject` invalidates **every** observer on **any** `@Published` change; `@Observable` only invalidates views that read the changed property.
* `body` re-runs only when its inputs or the state it read change. Keep it fast and free of side effects.
* Modifiers wrap views, so order matters.
* Layout: parent **proposes**, child **chooses** its size, parent **places**.
* `List` / `LazyVStack` build rows on demand; ids must come from the data.
* `NavigationStack(path:)`: navigation is an array of `Hashable` values.
* `.task(id:)` runs on the main actor and cancels on disappear or id change; cancellation is cooperative.
* Animations interpolate views that keep identity; transitions animate views being inserted or removed.
* `UIViewRepresentable` puts UIKit in SwiftUI; `UIHostingController` / `UIHostingConfiguration` put SwiftUI in UIKit.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Declarative UI | Describe the UI for a state; the framework applies the changes |
| `body` | Computed property returning a view's content |
| Opaque type (`some View`) | One concrete type, hidden from the caller but known to the compiler |
| `@ViewBuilder` | Result builder turning statements and `if`/`switch` into one view value |
| Structural identity | Identity from position and type in `body` |
| Explicit identity | Identity from an id (`ForEach`, `.id(_:)`) |
| Attribute graph | SwiftUI's private graph of identities, state and dependencies |
| Property wrapper | Attribute like `@State` that adds storage behaviour to a property |
| Projected value (`$x`) | The extra value a wrapper exposes, e.g. a `Binding` |
| Observation | iOS 17 framework behind `@Observable`; per-property tracking |
| Transaction | The context of one state change, including its animation |
| Representable | Wrapper that hosts a UIKit view inside SwiftUI |

## Key Formulas / Rules

```
update cost      ≈ number of views that read changed state × size of their body output
new identity     → fresh @State, onAppear, new .task, transition (not animation)
same identity    → state kept, body re-run if inputs changed, animation possible
@State init      → used only the first time the identity appears
ForEach id       → stable data id; never index for mutable lists, never UUID() in the view
frame budget     ≈ 16.7 ms at 60 Hz, ≈ 8.3 ms at 120 Hz (body + diff + layout + render)
async in views   → .task(id:) by default; check Task.isCancelled in loops
```

## Related Chapters

* [Volume 4: iOS](../../04-mobile-platform/ios/README.md) — app lifecycle, run loop, memory limits and Instruments
* [Rendering](../../04-mobile-platform/rendering/README.md) — frame budgets, hitches and the render pipeline
* [React Native](../../04-mobile-platform/react-native/README.md) — the same declarative model in JavaScript
* [Flutter](../../04-mobile-platform/flutter/README.md) — widgets, elements and keys
* [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) — stack, heap and value vs reference types
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threads, the main thread and cancellation

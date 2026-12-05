# SwiftUI — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| View | Value-type description; `body` returns content |
| Identity | Position + type, or explicit id; state lives with identity |
| Local state | `@State private var x = …` |
| Parent's state | `@Binding var x`, pass `$x` |
| Model (iOS 17+) | `@Observable` class; own it with `@State`, edit with `@Bindable` |
| Model (iOS 13–16) | `ObservableObject` + `@StateObject` (owner) / `@ObservedObject` |
| Shared values | `.environment(model)` + `@Environment(Model.self)` |
| Async work | `.task(id:)`; `@MainActor` models |
| Lists | `List` / `LazyVStack` + `ForEach` with stable ids |
| Navigation | `NavigationStack(path:)` + `.navigationDestination(for:)` |
| Animation | `withAnimation { }`, `.animation(_:value:)`, `.transition` |
| UIKit interop | `UIViewRepresentable`, `UIHostingController`, `UIHostingConfiguration` |
| Previews | `#Preview { MyView() }` |

## Update Costs

| Operation | Cost |
| --------- | ---: |
| Create a view struct | O(1) |
| Re-run one `body` | O(size of its output) |
| Change an `@Observable` property | O(readers of it) |
| Change a `@Published` property | O(observers of the object) |
| `ForEach` diff of n items | O(n) |
| First render: `VStack` of n rows | O(n) |
| First render: `List` / `LazyVStack` | O(visible rows) |
| `AnyView` wrapped-type change | O(subtree) |

## Cross-Platform Map

| SwiftUI | Jetpack Compose | Flutter | React Native |
| ------- | --------------- | ------- | ------------ |
| `body` re-run | Recomposition | `build` | Re-render |
| `@State` | `remember { mutableStateOf() }` | `State` + `setState` | `useState` |
| `@Binding` | value + `onValueChange` | value + callback | props + callback |
| `@Observable` | state in class / `StateFlow` | `ChangeNotifier` / Riverpod | store / context |
| `@Environment` | `CompositionLocal` | `InheritedWidget` / `Provider` | `useContext` |
| `.id(x)` / `ForEach` ids | `key(x)` / `items(key=)` | `Key` | `key` prop |
| `.task(id:)` | `LaunchedEffect(key)` | `initState` / `dispose` | `useEffect` + cleanup |
| `List` / `LazyVStack` | `LazyColumn` | `ListView.builder` | `FlatList` |
| `NavigationStack(path:)` | Navigation back stack | `Navigator` 2 / `go_router` | React Navigation |

## Modifier Order Rules

| Want | Order |
| ---- | ----- |
| Filled chip | `.padding()` → `.background()` |
| Colour the whole frame | `.frame()` → `.background()` |
| Margin outside the fill | `.background()` → `.padding()` |
| Whole area tappable | `.padding()` → `.contentShape()` → `.onTapGesture` |
| Rounded clip of content | content modifiers → `.clipShape()` |

## Production Checklist

- [ ] Every `ForEach` / `List` uses stable data ids (no indices for mutable data, no `UUID()` in views)
- [ ] No network calls, state writes, sorting or formatter creation in `body`
- [ ] Owned models are `@State private var model = Model()`; models are `@MainActor`
- [ ] State reads pushed down to the leaf views that display them
- [ ] View-lifetime async work uses `.task(id:)`; loops check `Task.isCancelled`
- [ ] No `AnyView` in rows; `@ViewBuilder` / enums for variable content
- [ ] Long content uses `List` or `LazyVStack`
- [ ] `updateUIView` is cheap and idempotent; delegates live in a coordinator
- [ ] Previews for loading, empty, error and dark-mode states
- [ ] Profiled with the Instruments SwiftUI template on the oldest supported device

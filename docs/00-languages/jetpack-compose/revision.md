# Jetpack Compose — Revision Sheet

## Remember These Concepts

* Compose is declarative: composables describe UI for the current state; the runtime applies only the differences.
* The compiler plugin adds `$composer` and `$changed`, wraps each call in a group keyed by call site, and makes functions restartable and skippable.
* The slot table stores groups and remembered values **by position** (positional memoization); `key(id)` gives explicit identity.
* Reading snapshot state during composition subscribes the current scope; writing it invalidates only those scopes.
* Recomposition reruns invalid scopes at the next frame and **skips** calls whose arguments are unchanged.
* Stable arguments compare with `equals`; unstable ones by identity (strong skipping, default since Kotlin 2.0.20); interfaces like `List` are uncertain.
* `@Immutable` / `@Stable` are promises the compiler trusts — never put them on mutable classes.
* `remember` → recomposition; `rememberSaveable` → rotation + process death; `ViewModel` → rotation; saved state / disk → the rest.
* `derivedStateOf` when inputs change more often than the result; always inside `remember`.
* Hoist state: stateless `Screen(state, callbacks)` + thin `Route` with `ViewModel` + `collectAsStateWithLifecycle`.
* Effects: `LaunchedEffect` (coroutine, key), `DisposableEffect` (setup + `onDispose`), `SideEffect` (after each recomposition), `rememberCoroutineScope` (from events), `rememberUpdatedState` (latest value, no restart).
* Three phases: composition → layout → drawing; defer fast-changing reads with lambda modifiers.
* Modifiers wrap left to right, so order changes size, background and touch target.
* Layout: constraints down, sizes up, then place; each child measured once per pass.
* Lazy lists compose only visible items; use `key` from data and `contentType`.
* Compose is a library: ship Baseline Profiles and measure release builds.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Composable | A `@Composable` function that emits UI |
| Composition | The tree recorded by running composables (slot table + UI tree) |
| Recomposition | Rerunning composables whose read state changed |
| Recompose scope | The smallest restartable unit (a composable or composable lambda) |
| Skipping | Not calling a composable because its inputs are unchanged |
| Slot table | Positional storage of groups, arguments and remembered values |
| Positional memoization | Finding a stored value by its position in the call tree |
| Snapshot | Isolated, transactional view of all state objects |
| Stability | Whether the compiler can trust a type's equality and change notifications |
| Strong skipping | All restartable composables skippable; unstable args compared by identity |
| State hoisting | Moving state to the caller; composable takes value + callback |
| UDF | Unidirectional data flow: state down, events up |
| Applier | Runtime component that inserts, moves and removes nodes in a tree |
| CompositionLocal | Value passed implicitly down the composition |
| Baseline Profile | List of hot code ART compiles ahead of time at install |

## Key Formulas / Rules

```
UI = f(state)                          → change state, never the UI directly
skip(call) ⇔ every arg unchanged       → stable: equals · unstable: === · uncertain: runtime check
state read in phase P                  → change reruns P and the phases after it
cost per change ≈ size of the scopes that read the state  (not the size of the screen)
LazyColumn frame ≈ O(visible items)    Column frame ≈ O(all items)
derivedStateOf worth it ⇔ inputs change more often than output
effect key changes                     → old effect cancelled/disposed, new one starts
```

## Related Chapters

* [Android](../../04-mobile-platform/android/README.md) — lifecycles, main thread and process model under Compose
* [Rendering](../../04-mobile-platform/rendering/README.md) — vsync, RenderThread and the frame pipeline below the draw phase
* [Navigation](../../04-mobile-platform/navigation/README.md) — back stacks and deep links
* [Performance](../../04-mobile-platform/performance/README.md) — Baseline Profiles, startup and jank
* [Big O](../../01-computer-science-foundations/04-big-o/README.md) — reasoning about work that grows with n

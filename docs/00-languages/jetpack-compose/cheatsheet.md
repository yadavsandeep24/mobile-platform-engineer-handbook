# Jetpack Compose — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Composable | `@Composable fun Name(state, onEvent, modifier: Modifier = Modifier)` |
| Local state | `var x by remember { mutableStateOf(v) }` |
| Survives rotation | `rememberSaveable { … }` (Bundle-able or custom `Saver`) |
| Screen state | `ViewModel` + `StateFlow<UiState>` + `collectAsStateWithLifecycle()` |
| Derived value | `remember { derivedStateOf { … } }` |
| Coroutine tied to screen | `LaunchedEffect(key) { … }` |
| Listener + cleanup | `DisposableEffect(key) { …; onDispose { … } }` |
| Launch from click | `val scope = rememberCoroutineScope()` |
| Latest callback in long effect | `val cb by rememberUpdatedState(onX)` |
| Defer read to layout | `Modifier.offset { IntOffset(…) }` |
| Defer read to draw | `Modifier.drawBehind { }` / `graphicsLayer { }` |
| List identity | `items(list, key = { it.id }, contentType = { … })` |
| Implicit value | `CompositionLocalProvider(LocalX provides v) { }` |
| Views in Compose | `AndroidView(factory = { }, update = { })` |
| Compose in Views | `ComposeView(ctx).apply { setContent { } }` |
| Type-safe route | `@Serializable data class R(val id: String)` + `composable<R>` + `toRoute()` |

## State Lifetimes

| Holder | Recomposition | Leaves composition | Rotation | Process death |
| ------ | :-----------: | :----------------: | :------: | :-----------: |
| local `val` | ✗ | ✗ | ✗ | ✗ |
| `remember` | ✓ | ✗ | ✗ | ✗ |
| `rememberSaveable` | ✓ | ✗ (kept for lazy items and back-stack destinations) | ✓ | ✓ |
| `ViewModel` | ✓ | ✓ (scoped to owner) | ✓ | ✗ |
| `SavedStateHandle` / disk | ✓ | ✓ | ✓ | ✓ |

## Cost Table

| Operation | Cost |
| --------- | ---: |
| First composition | O(n) calls |
| Recompose one scope | O(k) calls in scope, minus skipped |
| Skip check | O(params) |
| `remember` lookup | O(1) |
| State write | O(readers) invalidated |
| Layout pass | O(nodes remeasured) |
| `LazyColumn` frame | O(visible) |
| `Column` + `forEach` | O(all items) |

## Production Checklist

* [ ] Screens are stateless `XScreen(state, callbacks)`; a thin `XRoute` wires the `ViewModel`.
* [ ] UI state is an immutable `data class`; collections replaced, not mutated.
* [ ] Flows collected with `collectAsStateWithLifecycle`; upstream uses `WhileSubscribed(5_000)`.
* [ ] No side effects (network, analytics, navigation) in composable bodies.
* [ ] Every `LaunchedEffect` / `DisposableEffect` key reflects what should restart it.
* [ ] Fast-changing values (scroll, animation, timers, streams) read in the smallest scope or a lambda modifier.
* [ ] Lazy lists have `key` from data and `contentType` for mixed rows.
* [ ] No sorting, parsing or formatting of large data during composition.
* [ ] Payment / submit buttons disabled from state while in flight; idempotency key in `SavedStateHandle`.
* [ ] Compiler reports checked in CI for hot composables; no false `@Immutable`.
* [ ] Baseline Profile for startup and key journeys; performance measured on release builds.
* [ ] Semantics: content descriptions, 48 dp touch targets, UI tests via semantics tree.

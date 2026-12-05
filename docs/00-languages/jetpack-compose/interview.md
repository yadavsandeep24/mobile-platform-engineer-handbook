# Jetpack Compose — Interview Questions

## Beginner

1. What is the difference between declarative UI (Compose) and the imperative Android View system?
2. What does the `@Composable` annotation do?
3. What is recomposition?
4. What is the difference between `remember` and `rememberSaveable`?
5. What is a `Modifier`, and why does the order of modifiers matter?

## Intermediate

1. What is state hoisting, and why do stateless composables matter?
2. Explain stability in Compose. What makes a type stable or unstable?
3. Why do lazy list items need stable keys, and what does `contentType` add?
4. Compare `LaunchedEffect`, `DisposableEffect`, `SideEffect` and `rememberCoroutineScope`.
5. When should you use `derivedStateOf`, and when is it unnecessary?

## Senior

1. A screen with a scrolling list janks. How do you find out which composables recompose too often, and how do you fix them?
2. Explain the three phases of a Compose frame and how deferring state reads improves performance.
3. What is strong skipping mode, and how did it change the old advice about unstable parameters?
4. How do you connect a `ViewModel` to Compose safely, and why prefer `collectAsStateWithLifecycle` over `collectAsState`?
5. How do you migrate a large View-based app to Compose without a rewrite?

## Staff Engineer

1. Design a Compose design system shared by ten feature teams. What rules and tooling do you put in place?
2. Your Compose app's startup and first-scroll performance is worse than the old View app on low-end devices. How do you diagnose it and set up guardrails?
3. Design a Compose payment UI SDK that merchants embed in their apps. What API do you expose, and how do you keep it correct and fast?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between declarative UI (Compose) and the imperative Android View system?

With Views, you build a tree of view objects and change them step by step: `setText`, `setVisibility`, `setEnabled`. The screen ends up as the sum of every change you made, so any missed update leaves the UI out of sync with the data. With Compose, you write functions that describe the UI for the current state. When the state changes, Compose calls the affected functions again and applies only the differences to the screen. You never write "change this view"; you change the state, and the UI follows.

### Q2. What does the `@Composable` annotation do?

It marks a Kotlin function as one that emits UI and can take part in a composition. The Compose compiler plugin rewrites such functions: it adds hidden parameters (a `Composer` and change flags), wraps the body in a group so the runtime can remember values by position, and makes the function skippable and restartable. Because of this, composables can only be called from other composables. They don't return a View; they describe UI by calling other composables.

### Q3. What is recomposition?

Recomposition is Compose calling some composable functions again because state they read has changed. Compose records which composables read which state objects. When a state changes, only those composables are scheduled to run again at the next frame. Children whose inputs haven't changed are skipped, so a small change usually reruns only a small part of the UI.

### Q4. What is the difference between `remember` and `rememberSaveable`?

`remember` stores a value in the composition so it survives recomposition, but it's lost when the composable leaves the composition or when the Activity is recreated, for example on rotation. `rememberSaveable` also saves the value into the Activity's saved-instance `Bundle`, so it survives rotation and even the system killing the app in the background. The value must be storable in a `Bundle` or come with a custom `Saver`. Use it for small UI values the user would notice losing, such as text in a field or a selected tab.

### Q5. What is a `Modifier`, and why does the order of modifiers matter?

A `Modifier` is an ordered chain of decorations and behaviours for a composable: size, padding, background, click handling, accessibility information. Each modifier wraps the ones after it. So `padding(16.dp).background(Green)` adds space first and paints green only inside it, while `background(Green).padding(16.dp)` paints green behind the padding as well. The same applies to `clickable`: placed before `padding`, the padding is part of the touch target.

## Intermediate

### Q1. What is state hoisting, and why do stateless composables matter?

State hoisting moves state out of a composable to its caller: the composable receives the value as a parameter and reports changes through a callback, like `CouponField(code, onCodeChange)`. The composable becomes stateless, so it can be reused, shown in a `@Preview` with any value and tested without a `ViewModel`. Hoisting also gives one source of truth: two composables that need the same value read it from the common owner instead of keeping copies that drift. For screens, state is usually hoisted all the way to a `ViewModel` exposing a `StateFlow`, giving unidirectional data flow: state flows down, events flow up. On mobile this matters because the owner can outlive rotation, while the stateless UI is recreated freely.

### Q2. Explain stability in Compose. What makes a type stable or unstable?

A type is stable when the compiler can trust its `equals` to give the same result for the same instances, and when any change to a public property is reported to Compose. Primitives, `String`, function types, `State` objects and classes with only `val` properties of stable types are stable. A class with a `var` property, or a class from a module compiled without the Compose compiler, is unstable. Interface types such as `List` are uncertain, because the real object may be a mutable `ArrayList`. Stability decides how arguments are compared when deciding to skip: stable ones with `equals`, unstable ones by identity under strong skipping. `@Immutable` and `@Stable` let you promise stability, but a false promise causes missed UI updates. Checking costs O(p) comparisons per call, which is why cheap, reliable equality matters on lists with many rows.

### Q3. Why do lazy list items need stable keys, and what does `contentType` add?

By default a lazy list identifies items by index. If an item is inserted, removed or moved, every later item's remembered state, animation and position stays attached to the old index, so state appears on the wrong row. A key from the data (`key = { it.id }`) makes state follow the item, and lets the list keep scroll position when data changes. On Android, keys must be storable in a `Bundle` because they're saved for scroll restoration. `contentType` tells the list which items have the same structure, so it only reuses one item's composition for another of the same type, which makes reuse cheaper and avoids rebuilding very different rows. Lazy lists compose O(visible) items per frame, so these hints keep per-item work small.

### Q4. Compare `LaunchedEffect`, `DisposableEffect`, `SideEffect` and `rememberCoroutineScope`.

`LaunchedEffect(key)` starts a coroutine when the composable enters composition, cancels and restarts it when the key changes, and cancels it when the composable leaves; use it for suspending work tied to the screen. `DisposableEffect(key)` runs setup with an `onDispose` cleanup on the same schedule; use it to register and unregister listeners. `SideEffect` runs after every successful recomposition with no cleanup; use it to publish Compose state to non-Compose objects. `rememberCoroutineScope` gives a scope tied to the composable's lifetime that you launch from event callbacks, like a click that scrolls a list. None of them should be used for one-time business work, which belongs in a `ViewModel`, because composition can restart on rotation.

### Q5. When should you use `derivedStateOf`, and when is it unnecessary?

Use `derivedStateOf` when a value is computed from state that changes more often than the result, for example "show the scroll-to-top button" computed from a scroll index that changes on every frame. Readers then recompose only when the Boolean flips, not on every scroll event. It's unnecessary when the result changes as often as its inputs, such as combining a first and last name; there it only adds bookkeeping, and plain code or `remember(first, last) { … }` is better. It must be wrapped in `remember`, otherwise a new derived state is created on every recomposition. In a test with 20 scroll changes, a direct reader ran 21 times while a derived reader ran 3 times.

## Senior

### Q1. A screen with a scrolling list janks. How do you find out which composables recompose too often, and how do you fix them?

First reproduce on a **release** build with a Baseline Profile on a mid-range device, because debug builds are interpreted and unoptimised. Use Android Studio's Layout Inspector to see recomposition and skip counts per composable while scrolling, and a Perfetto system trace with composition tracing to see which frames miss their budget and why. Then check the usual causes: a frequently changing value (scroll offset, timer, animation) read high in the tree; list items without stable keys; parameters that are new unstable instances every time; heavy work or allocations in composable bodies (sorting, formatting, parsing); and `Column` used where a `LazyColumn` is needed. Fixes include deferring reads to `Modifier.offset { }`, `graphicsLayer { }` or `drawBehind { }`; passing lambdas instead of values; splitting state so the fast-changing part is read in a small composable; adding `key` and `contentType`; moving computation into the `ViewModel` or `remember(inputs)`; and using compiler reports to find unstable parameters. Finally, lock it in with a Macrobenchmark scroll test that tracks frame-time percentiles in CI.

### Q2. Explain the three phases of a Compose frame and how deferring state reads improves performance.

Each frame runs composition (run composables, decide what to show), layout (measure with constraints and place children) and drawing (record drawing commands into display lists). Compose records state reads per phase: a read in a composable body invalidates composition, a read inside a layout lambda invalidates layout only, and a read inside a draw lambda invalidates drawing only. A later phase is cheaper, because it skips composition and often layout. So a collapsing header should use `Modifier.offset { IntOffset(0, -scroll.value / 2) }` instead of `Modifier.offset(y = …dp)`, and a progress bar should read progress inside `drawBehind`, receiving `() -> Float` instead of `Float`. For animations at 120 Hz, this can turn an O(screen) recomposition per frame into an O(1) redraw of one node. Measure with Layout Inspector's recomposition counts to confirm the composable no longer recomposes during the animation.

### Q3. What is strong skipping mode, and how did it change the old advice about unstable parameters?

Before strong skipping, a composable with any unstable parameter was not skippable at all: it reran whenever its parent recomposed. That produced the classic advice to avoid `List` parameters and wrap everything in `@Immutable` classes. Strong skipping, on by default since Kotlin 2.0.20, makes every restartable composable skippable. Stable arguments are compared with `equals`, unstable ones by instance identity, and lambdas inside composables are remembered automatically based on what they capture. The new pitfall is identity: passing a freshly created unstable object each time (`DraftBox(Draft("x"))`) still reruns the child even if contents are equal, while passing the same remembered or `ViewModel`-owned instance skips. Interface types like `List` are "uncertain" and decided at runtime. In practice: keep UI state immutable, create objects in the `ViewModel` rather than during composition, and use compiler reports and a stability configuration file instead of blanket annotations.

### Q4. How do you connect a `ViewModel` to Compose safely, and why prefer `collectAsStateWithLifecycle` over `collectAsState`?

The `ViewModel` exposes a read-only `StateFlow<UiState>` of an immutable data class and plain functions for events. A thin route composable obtains it with `viewModel()` (scoped to the Activity or the navigation destination), collects the flow and passes state and callbacks to a stateless screen. `collectAsStateWithLifecycle` collects only while the lifecycle is at least `STARTED`, so when the app goes to the background, upstream flows (location, sockets, database queries) stop, saving battery and work; `collectAsState` keeps collecting in the background. Combined with `stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), initial)`, upstream work stops shortly after the UI stops listening but survives a quick rotation. Never pass the `ViewModel` deep into the tree, never store a `Context` or composable lambda in it, and use `SavedStateHandle` for values that must survive process death. Watch LeakCanary for leaked Activities caused by context references.

### Q5. How do you migrate a large View-based app to Compose without a rewrite?

Start with the foundations: a Compose theme that maps the existing design tokens so new and old screens look the same, and a small set of shared components. Then migrate bottom-up or screen-by-screen. `ComposeView` lets you put Compose inside existing XML layouts, Fragments and `RecyclerView` rows, with a suitable `ViewCompositionStrategy` (for Fragments, dispose on the view lifecycle). `AndroidView` lets new Compose screens reuse Views that are expensive to rewrite, such as maps, video players or charts. New screens are written in Compose by default; old screens move when they're touched for features. Keep the architecture (ViewModels, repositories) unchanged so only the UI layer moves. Track APK size and startup, add Baseline Profiles early because Compose code is JIT-compiled at first, and measure each migrated screen's frame timing so regressions are caught per screen.

## Staff Engineer

### Q1. Design a Compose design system shared by ten feature teams. What rules and tooling do you put in place?

The design system is its own module with a theme (Material 3 color, typography and shape tokens, plus brand-specific tokens provided through `staticCompositionLocalOf`) and stateless components. API rules: every component takes `modifier: Modifier = Modifier` as the first optional parameter, receives state and callbacks instead of owning business state, uses slot parameters (`content: @Composable () -> Unit`) for flexibility, and accepts only stable or immutable types. Each component ships previews for light, dark, font scale and RTL, screenshot tests and accessibility checks (content descriptions, 48 dp touch targets, contrast). Tooling in CI: Compose compiler reports with a baseline so a component losing skippability fails the build; a stability configuration file for shared model types; lint rules banning direct Material usage in feature modules where design-system components exist; and API compatibility checks on the public surface. Measure adoption and performance: component recomposition counts in sample screens, Macrobenchmark journeys, and a Baseline Profile that includes the design-system code. Versioning is semantic, with deprecation windows and migration notes, and changes roll out behind a feature flag on one team's screens before the rest.

### Q2. Your Compose app's startup and first-scroll performance is worse than the old View app on low-end devices. How do you diagnose it and set up guardrails?

Set explicit budgets first: for example, cold-start time to first frame and P90 frame time during the first scroll of the home feed on a named set of low-end devices, tracked as SLOs from field data (Android vitals, custom traces) and lab data (Macrobenchmark). The usual root cause is that Compose is library code that starts interpreted and JIT-compiled, so generate a Baseline Profile covering startup and the first scrolls, and verify with Macrobenchmark's compilation modes that it's applied. Then trace startup with Perfetto: look for work in `Application.onCreate`, synchronous I/O before the first frame, and a large first composition. Reduce the first frame to what's visible (lazy layouts, defer below-the-fold content, placeholders), move parsing and formatting into the `ViewModel` off the main thread, and check R8 is enabled with full optimisation. In CI, run Macrobenchmark on every merge to main with regression thresholds, keep compiler reports clean for hot paths, and alert on field regressions per release with a staged rollout so a bad build stops at a small percentage.

### Q3. Design a Compose payment UI SDK that merchants embed in their apps. What API do you expose, and how do you keep it correct and fast?

Expose one entry composable, for example `PaymentSheet(state: PaymentSheetState, modifier: Modifier = Modifier)`, plus a `rememberPaymentSheetState(config)` state holder and a non-Compose launcher for View-based merchants (which wraps the same UI in a `ComposeView` or an Activity). Merchants pass immutable configuration (amount in minor units, currency, merchant ID) and receive results through a single callback or a result flow with a sealed result type; they never pass mutable objects into the UI. Inside, the SDK owns a state machine (`Idle → Submitting → Success / Failed`) in a `ViewModel` scoped to the sheet, keeps the idempotency key in `SavedStateHandle` so retries after rotation or process death never double-charge, and disables Pay on `Submitting`. Theming is accepted through a small token set, not by exposing Material internals, so merchant themes can't break layout. Keep the SDK fast inside unknown host apps: ship a library Baseline Profile, avoid heavy dependencies, keep composables skippable with immutable models, and report the SDK's own performance and error signals (time to sheet shown, payment latency, failure codes) through a merchant-safe telemetry hook without personal data. Roll out new versions with semantic versioning, binary-compatibility checks and a server-side kill switch for new payment flows.

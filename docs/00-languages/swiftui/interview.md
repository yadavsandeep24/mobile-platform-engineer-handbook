# SwiftUI — Interview Questions

## Beginner

1. What is the difference between declarative and imperative UI?
2. What is a SwiftUI `View`, and what does `body` do?
3. What is `@State` used for?
4. What is the difference between `@State` and `@Binding`?
5. Why does the order of SwiftUI modifiers matter?

## Intermediate

1. What is view identity in SwiftUI, and what is the difference between structural and explicit identity?
2. Compare `@Observable` with `ObservableObject`. Why does Apple recommend `@Observable` on iOS 17+?
3. Explain SwiftUI's layout process.
4. When would you use `List` or `LazyVStack` instead of `VStack`, and why must `ForEach` ids be stable?
5. How does `.task` differ from starting a `Task` in `.onAppear`?

## Senior

1. A SwiftUI screen drops frames while typing in a text field. How do you investigate and fix it?
2. When is `AnyView` a problem, and what do you use instead?
3. How do you design navigation for a large SwiftUI app that needs deep links and state restoration?
4. How do memory leaks happen in a SwiftUI app, and how do you find them?
5. How do you integrate SwiftUI into a large existing UIKit app, and what pitfalls do you watch for?

## Staff Engineer

1. Define the SwiftUI state-management architecture and review rules for a 30-engineer iOS organisation.
2. Design a SwiftUI payment SDK screen that merchants embed in both SwiftUI and UIKit apps, supporting iOS 15+.
3. How would you measure and protect SwiftUI performance across releases?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between declarative and imperative UI?

In imperative UI, such as UIKit or Android Views, you create view objects and change their properties step by step when something happens, for example setting a label's text and disabling a button. In declarative UI, such as SwiftUI, you describe what the screen should look like for the current state, and the framework works out which views to create, update or remove. Declarative code can't forget to update a view, because there is no list of updates — only one description. The cost is that you must understand how the framework decides what changed.

### Q2. What is a SwiftUI `View`, and what does `body` do?

A `View` is a type, usually a small `struct`, that describes part of the user interface. It is not the thing drawn on screen; SwiftUI creates and owns the real views. `body` is a computed property that returns the view's content as other views, such as `Text`, `VStack` or your own views. SwiftUI calls `body` whenever the view's inputs or the state it reads change, so `body` should be fast and have no side effects.

### Q3. What is `@State` used for?

`@State` marks a value that a view owns and that can change, such as whether a toggle is on or the text in a field. SwiftUI stores the value outside the struct, tied to the view's identity, so it survives when the struct is recreated. When the value changes, SwiftUI re-runs the `body` of every view that read it. `@State` properties should be `private`, because the view is their owner.

### Q4. What is the difference between `@State` and `@Binding`?

`@State` owns a value: the storage lives with the view that declares it. `@Binding` doesn't own anything; it is a two-way connection to a value owned somewhere else, usually a parent's `@State`. The parent passes `$value` to the child, and when the child writes to its binding, the parent's state changes. This lets reusable controls like a stepper or toggle row edit data without owning it.

### Q5. Why does the order of SwiftUI modifiers matter?

Each modifier returns a new view that wraps the one before it, so a chain of modifiers builds layers from the inside out. `.padding().background(.yellow)` colours the padded area, while `.background(.yellow).padding()` colours only the text and adds clear space around it. The same applies to frames, gestures and clipping. Reading a chain from top to bottom tells you how the layers are nested.

## Intermediate

### Q1. What is view identity in SwiftUI, and what is the difference between structural and explicit identity?

Identity is how SwiftUI decides whether a view in the new `body` output is the same view as before or a different one. **Structural identity** comes from the view's position and type in the `body` structure; for example, the two branches of an `if`/`else` are different identities, which the type system encodes as `_ConditionalContent<A, B>`. **Explicit identity** comes from an identifier: the ids in `ForEach`/`List` or the `.id(_:)` modifier. Identity matters because `@State`, `.task`, focus and platform views live exactly as long as the identity — a new identity means fresh state and a transition instead of an animation. Use stable data ids for lists, avoid `if`/`else` that swaps a view for a modified copy of itself, and use `.id(_:)` deliberately when you *want* to reset a view.

### Q2. Compare `@Observable` with `ObservableObject`. Why does Apple recommend `@Observable` on iOS 17+?

`ObservableObject` publishes one `objectWillChange` event for the whole object, so every view observing it re-runs `body` when *any* `@Published` property changes, even properties it never reads. `@Observable` is a macro from the Observation framework that instruments each property's getter and setter, so SwiftUI records exactly which properties each `body` read and invalidates only those views. In a measured example, changing a coupon field re-ran one body with `@Observable` and both observing bodies with `ObservableObject`; on a large screen the difference grows with the number of observers. `@Observable` also needs fewer wrappers: a plain `let` or `var` is enough to observe, `@State` owns a model, and `@Bindable` creates bindings. The trade-off is availability: it needs iOS 17, so SDKs with older minimum versions still use `ObservableObject`.

### Q3. Explain SwiftUI's layout process.

Layout is a negotiation in three steps. The parent **proposes** a size to each child; the child **chooses** its own size based on its content (a `Text` fits its string, a `Spacer` or `Color` takes what's offered); then the parent **places** each child at a position using alignment. A child can't be forced to a size — modifiers like `.frame` work by inserting a new parent that proposes a fixed size and reports it upward. Stacks offer space to their least flexible children first and divide the rest among flexible ones. Custom containers can implement the same steps with the `Layout` protocol (`sizeThatFits` and `placeSubviews`), which is usually better than `GeometryReader`, which takes all offered space and can cause extra layout passes.

### Q4. When would you use `List` or `LazyVStack` instead of `VStack`, and why must `ForEach` ids be stable?

`VStack` creates and lays out every child immediately, so its first render is O(n) in the number of rows. `List` and `LazyVStack` create rows only as they approach the screen, so first render cost depends on the visible rows, which matters for long feeds like transaction history. `ForEach` uses ids to diff the old and new collections into inserts, deletes and moves, and each row's state belongs to its id. Index ids shift when an item is inserted, moving state and animations to the wrong rows; `UUID()` created in the view changes every update, destroying and rebuilding every row. Ids should come from the data, such as a server transaction id.

### Q5. How does `.task` differ from starting a `Task` in `.onAppear`?

`.task` starts an async operation tied to the view's identity and **cancels it automatically** when the view disappears; `.task(id:)` also cancels and restarts it when the id changes. A `Task { }` started in `.onAppear` is unstructured: it keeps running after the user leaves, can update state for a screen that is gone, and may race with a later load whose response arrives first. Both run on the main actor because `View` is main-actor isolated, so awaiting network work doesn't block the UI. Cancellation is cooperative, so long loops inside `.task` must still check `Task.isCancelled`.

## Senior

### Q1. A SwiftUI screen drops frames while typing in a text field. How do you investigate and fix it?

First reproduce on a real, older device and record with the **Instruments SwiftUI template** (view body counts and durations) plus Time Profiler and the hitches instruments, to see which bodies run per keystroke and how long they take. A quick local check is `Self._printChanges()` or a `let _ = print` in suspicious bodies. The usual causes are: the text binding lives in a model that a high-level view reads, so the whole screen re-runs per keystroke; the screen observes an `ObservableObject` whose `@Published` text invalidates every observer; or `body` does expensive work such as filtering a large array or creating formatters. Fixes are to keep the text in `@State` local to the field or in a small child view, move to `@Observable` so only readers of the text update, debounce derived work (search) in a `.task(id: query)` with `Task.sleep`, and precompute formatted values in the model. Verify by comparing body counts and hitch time before and after, and add the scenario to a performance test so it doesn't regress.

### Q2. When is `AnyView` a problem, and what do you use instead?

`AnyView` erases a view's concrete type. SwiftUI then can't use the static structure encoded in the type to match identities; it must compare at runtime, and when the wrapped type changes it destroys and rebuilds the whole subtree, losing state and animations. A few `AnyView`s at stable boundaries are fine; the problem is `AnyView` inside list rows or used to "fix" every `some View` type mismatch. Alternatives are `@ViewBuilder` functions and properties, which let `if`/`switch` return different types as a conditional container; `Group`; generic views (`Card<Content: View>`); and enums with a `switch` for data-driven UI, such as server-driven blocks. The compile-time cost is longer type names, which is why SwiftUI uses `some View` to hide them.

### Q3. How do you design navigation for a large SwiftUI app that needs deep links and state restoration?

Use `NavigationStack(path:)` with a path made of `Hashable` route values — an enum such as `Route.lesson(id:)` per feature, or `NavigationPath` for mixed types — owned by a router object. Each feature registers its screens with `.navigationDestination(for:)`, so features don't need to know each other's views. Deep links and push notifications parse a URL into an array of routes and assign the path, which also gives you a testable function from URL to navigation state. State restoration encodes the path (`NavigationPath.codableRepresentation` or a `Codable` route enum) into `@SceneStorage` or disk. Tabs each own their own stack, and modal flows (sheets, full-screen covers) are driven by optional state rather than pushed. The main pitfalls are routes carrying whole models instead of ids (stale data, hard to encode) and multiple places writing the path.

### Q4. How do memory leaks happen in a SwiftUI app, and how do you find them?

View structs are values and don't leak, but the reference types around them do. Common causes: an `@Observable` model that stores a closure or a long-running `Task` capturing `self` strongly, creating a retain cycle; a model held by a singleton or static cache; a Combine subscription stored without being cancelled; unstructured `Task { }` work that keeps a screen's model alive after the screen is gone; and representables whose coordinators register for notifications and never unregister. To find them, open and close the screen repeatedly and watch memory in Xcode's debug gauge, then use the **Memory Graph Debugger** to see which objects survive and which reference keeps them alive, and **Instruments Allocations/Leaks** for growth over time. Fixes are `[weak self]` in stored closures, `.task` instead of unstructured tasks, cancelling stored tasks in a `stop()` method, and clear ownership (`@State` owns screen models). A `deinit` log on screen models is a cheap check in debug builds.

### Q5. How do you integrate SwiftUI into a large existing UIKit app, and what pitfalls do you watch for?

Start at the leaves: new cells with `UIHostingConfiguration`, then whole screens with `UIHostingController` added through proper view controller containment (`addChild`, `didMove(toParent:)`). Keep navigation in UIKit until most screens are SwiftUI, and share state through plain `@Observable` models that both sides can read. In the other direction, wrap UIKit components SwiftUI lacks (camera previews, legacy custom controls) with `UIViewRepresentable`, keeping `updateUIView` cheap and idempotent and delegates in a coordinator. Pitfalls: sizing — set `sizingOptions` so Auto Layout sees SwiftUI's intrinsic size; recreating hosting controllers in `cellForItemAt` instead of reusing configurations; safe-area and keyboard handling differences; and two sources of truth when a UIKit controller and a SwiftUI view each keep a copy of the same state. Measure startup and scroll performance before and after each migration step.

## Staff Engineer

### Q1. Define the SwiftUI state-management architecture and review rules for a 30-engineer iOS organisation.

Set the **minimum iOS version** first, because it decides the APIs: with iOS 17+, standardise on `@Observable` models annotated `@MainActor`, `@State` for owned models and local values, `@Bindable` for editing passed-in models, and `@Environment` for app services; ban new `ObservableObject` code except at SDK boundaries. Each feature owns a model and a `Route` enum; navigation goes through one router per tab; dependencies (API clients, clocks) are injected through the environment so previews and tests can swap them. Review rules: no side effects in `body`; stable data ids in every `ForEach`; no `AnyView` in rows; `.task` instead of unstructured tasks for view-lifetime work; reads pushed down to leaf views; every screen has previews for loading, error and empty states. Enforce what you can with SwiftLint custom rules and the Swift 6 language mode for data-race safety. Track adoption and health through a dashboard: body counts and hitch rate per screen from performance tests, crash-free sessions, and the remaining count of legacy patterns. Roll out with a migration guide, one pilot team, and office hours, not a big-bang rewrite.

### Q2. Design a SwiftUI payment SDK screen that merchants embed in both SwiftUI and UIKit apps, supporting iOS 15+.

The public API is small: a SwiftUI `PayFlowCheckoutView(configuration:onResult:)` and a UIKit `PayFlowCheckoutViewController` that wraps it in a `UIHostingController`, both reporting a single `Result<PaymentResult, PaymentError>`. Internally, because iOS 15 lacks Observation, the state lives in a `@MainActor` `ObservableObject` hidden behind an internal protocol, so the SDK can move to `@Observable` when its minimum reaches 17 without changing the public API. The model is a state machine (`ready → paying → paid/failed`) with one idempotency key per attempt reused across retries, double-tap protection by state, and `.task` for status polling so it stops when the merchant dismisses the sheet. The SDK must not leak into the host: no global appearance changes, theming through a configuration value, Dynamic Type and dark mode supported, and no dependency on the host's navigation stack (present modally or accept a container). SLOs to publish and monitor: payment success rate and p95 time-to-interactive of the sheet; observability through structured events (sheet shown, method selected, attempt started, result) with no card data. Roll out behind a remote flag per merchant with staged percentages, and ship a sample app plus UI tests that run against both entry points.

### Q3. How would you measure and protect SwiftUI performance across releases?

Define budgets: for example, key screens hitch-free during scroll on the oldest supported device, a cold-start time-to-first-frame target, and a maximum body count per interaction on critical screens. Measure in three places. In CI, XCTest performance tests with `XCTOSSignpostMetric` and hitch metrics on fixed scenarios (open checkout, scroll history, type in search), compared against a baseline with failure thresholds. Before release, Instruments sessions (SwiftUI template, hitches, Time Profiler) on real low-end devices for any screen that changed. In production, MetricKit hitch and launch metrics plus custom signposts, segmented by device class and OS version, on a dashboard with alerts on regressions. Protect gains with code review rules (stable ids, no work in `body`, narrow observation, no `AnyView` in rows), ownership of each critical screen's budget by a team, and release gating: a regression above threshold blocks the release train or ships behind a flag until fixed.

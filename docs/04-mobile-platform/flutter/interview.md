# Flutter — Interview Questions

## Beginner

1. What is Flutter, and how is it different from native development?
2. What is the difference between a StatelessWidget and a StatefulWidget?
3. What does `setState` do?
4. What is hot reload?
5. Why does Flutter use Dart?

## Intermediate

1. Explain the widget, element and render object trees.
2. When does Flutter reuse an element, and why do lists need keys?
3. How does layout work in Flutter?
4. What are isolates, and when would you use one?
5. How does Flutter communicate with native Android and iOS code?

## Senior

1. A Flutter screen janks on low-end Android devices. How do you diagnose and fix it?
2. How do you choose between MethodChannel, Pigeon, FFI and platform views?
3. What is Impeller, and why did Flutter move from Skia to it?
4. How would you add Flutter to an existing large native app?
5. How do you prevent memory leaks in a Flutter app?

## Staff Engineer

1. Should EduVerse rewrite its native apps in Flutter? How would you make and stage that decision?
2. Design a Flutter SDK for PayFlow that merchants can integrate, keeping one payment core.
3. Define performance budgets and the CI and production monitoring for a large Flutter app.

---

# Model Interview Answers

## Beginner

### Q1. What is Flutter, and how is it different from native development?

**Answer**

Flutter is Google's UI toolkit for building apps for Android, iOS, web and desktop from one Dart codebase. Native development uses each platform's own language and UI framework, such as Kotlin with Jetpack Compose or Swift with SwiftUI, so every feature is built twice. Flutter instead brings its own rendering engine and draws every pixel itself, so the UI looks the same on every device. It still runs inside a normal Android or iOS app and can call native code when it needs platform features.

---

### Q2. What is the difference between a StatelessWidget and a StatefulWidget?

**Answer**

A `StatelessWidget` describes UI that depends only on its constructor arguments; it has no data of its own that changes over time. A `StatefulWidget` has a separate, long-lived `State` object that can hold changing data, such as a counter or a text field's contents, and can call `setState` to rebuild. The widget objects themselves are always immutable and recreated often; the `State` object is what survives rebuilds.

---

### Q3. What does `setState` do?

**Answer**

`setState` runs the function you give it, marks the widget's element as needing a rebuild, and asks Flutter to schedule a new frame. On the next frame, Flutter calls that widget's `build` method again and updates whatever changed on screen. It rebuilds the whole subtree below that widget, so calling it high in the tree can be expensive.

---

### Q4. What is hot reload?

**Answer**

Hot reload injects changed Dart code into the running app during development, usually in about a second, and rebuilds the widget tree while keeping the app's current state. It works because debug builds run Dart on a JIT-compiling virtual machine that can accept new code. Release builds are compiled ahead of time to native code and don't support hot reload.

---

### Q5. Why does Flutter use Dart?

**Answer**

Dart supports both just-in-time compilation, which enables hot reload during development, and ahead-of-time compilation to fast native machine code for release builds. Its garbage collector is designed to allocate and free many short-lived objects cheaply, which suits Flutter's habit of recreating widget objects on every rebuild. Dart also has a single-threaded event loop per isolate, which avoids data races in UI code. And Google controls Dart, so it can evolve it with Flutter's needs.

---

## Intermediate

### Q1. Explain the widget, element and render object trees.

**Answer**

**Widgets** are immutable, lightweight descriptions of the UI, recreated on every rebuild. **Elements** are long-lived objects that represent a widget's position in the tree; they hold the `State` for stateful widgets and decide whether a new widget updates the existing element or replaces it. **Render objects** do the expensive work — layout, painting and hit testing — and are updated in place rather than recreated. Separating them lets Flutter rebuild descriptions freely while keeping state and expensive layout data stable. A rebuild that produces identical render-object properties causes no layout or paint work.

---

### Q2. When does Flutter reuse an element, and why do lists need keys?

**Answer**

When a parent rebuilds, Flutter reuses the existing element in a slot only if `Widget.canUpdate` is true: the new widget has the same `runtimeType` and the same `key` as the old one. Without keys, children are matched by position, so if you remove or insert an item, each element (and its `State`) gets matched to a different item's widget — a checked box appears to jump to the next row. Giving each stateful item a stable `ValueKey(id)` makes Flutter match by key, so state follows the item. Reconciliation stays linear: a pass over the children with a key lookup for the reordered middle.

---

### Q3. How does layout work in Flutter?

**Answer**

Layout is a single pass: constraints go down, sizes go up, and the parent sets positions. Each parent passes `BoxConstraints` (minimum and maximum width and height) to its children; each child picks a size within them and returns it; the parent then sets each child's offset. Because each render object is normally laid out once per frame, the cost grows linearly with the number of render objects needing layout. Relayout boundaries stop changes inside a subtree from forcing the parent to lay out again. Intrinsic measurements (`IntrinsicHeight`) break the single-pass model and should be avoided in long lists.

---

### Q4. What are isolates, and when would you use one?

**Answer**

An isolate is an independent Dart worker with its own memory heap and event loop; isolates share no mutable memory and communicate by passing messages. The main isolate runs your UI, so any long synchronous computation there — parsing a multi-megabyte JSON response, image processing, encryption — delays frames. You'd move that work to another isolate, most simply with `Isolate.run`, which runs a function and returns its result. Data passed in and out is copied (with some optimizations), so for very large data you design the boundary to send compact results.

---

### Q5. How does Flutter communicate with native Android and iOS code?

**Answer**

Mainly through **platform channels**: a `MethodChannel` sends an asynchronous, named call with arguments encoded by a standard codec (numbers, strings, lists, maps, bytes); a native handler in Kotlin or Swift runs and replies, completing a Dart `Future`. `EventChannel` does the same for streams. **Pigeon** generates type-safe channel code for all three languages from one Dart definition. **`dart:ffi`** calls C functions directly and synchronously. **Platform views** embed real native views in the widget tree. Messages are serialized and copied, so large data uses files, textures or FFI.

---

## Senior

### Q1. A Flutter screen janks on low-end Android devices. How do you diagnose and fix it?

**Answer**

I'd reproduce in **profile mode** on a representative low-end device, never debug mode. DevTools' Performance view shows each frame split into UI-thread and raster-thread time. If the **UI thread** is slow, I'd check rebuild stats and the CPU profiler: typical fixes are moving `setState` lower or using fine-grained listeners, `const` widgets, `ListView.builder` with `itemExtent`, avoiding intrinsic layouts, and moving parsing to an isolate. If the **raster thread** is slow, I'd look for `saveLayer`-heavy effects (`Opacity` on large subtrees, clips, `BackdropFilter`), oversized images (use `cacheWidth`/`cacheHeight`) and missing `RepaintBoundary` around animations. I'd confirm with before/after frame-time percentiles, and add an integration test that records frame timings so the regression doesn't return.

---

### Q2. How do you choose between MethodChannel, Pigeon, FFI and platform views?

**Answer**

I'd choose by what's being integrated. For native **UI** that can't be redrawn — maps, video players, web views, secure card fields — use a **platform view**, accepting its compositing cost and keeping such views few. For **C/C++ libraries** where calls are frequent or must be synchronous, use **`dart:ffi`**, preferably from a background isolate for heavy calls. For **platform APIs**, a `MethodChannel` is fine for a couple of simple calls, but anything larger — an SDK wrapper — should use **Pigeon**, so Dart, Kotlin and Swift are generated from one contract and mismatches become compile errors instead of runtime `MissingPluginException`s. Across all of them, large payloads should avoid serialization through files or shared memory.

---

### Q3. What is Impeller, and why did Flutter move from Skia to it?

**Answer**

Impeller is Flutter's newer rendering engine, replacing Skia as the default on iOS and on modern Android devices. With Skia, GPU shaders were compiled the first time a visual effect appeared, which caused noticeable "shader compilation jank" on the first run of animations. Impeller uses a smaller, known set of shaders that are compiled when the engine is built, so there's no runtime shader compilation. It's designed around modern GPU APIs (Metal on iOS, Vulkan on Android, with an OpenGL fallback) and gives more predictable frame times. Engineers still profile raster-thread time, because expensive effects remain expensive.

---

### Q4. How would you add Flutter to an existing large native app?

**Answer**

I'd use **add-to-app**: package the Flutter module as an Android library (AAR) and an iOS framework, and open Flutter screens from native navigation with `FlutterActivity` or `FlutterViewController`. Engine startup is the main cost, so I'd pre-warm a `FlutterEngine` (cached with `FlutterEngineCache`) at a quiet moment, or use `FlutterEngineGroup` when several Flutter screens must coexist with lower memory per engine. A typed Pigeon API carries navigation, authentication tokens and analytics between native and Flutter. I'd start with a self-contained feature, measure app size, memory and screen-open time against a native baseline, and expand only if the numbers and team velocity justify it.

---

### Q5. How do you prevent memory leaks in a Flutter app?

**Answer**

Most Flutter leaks come from objects that aren't disposed: `AnimationController`, `TextEditingController`, `ScrollController`, `StreamSubscription`, `ChangeNotifier` listeners and `Timer`s that keep a `State` reachable after its widget is gone. The rule is that whatever you create in `initState`, you dispose or cancel in `dispose`. Native-side leaks happen in plugins that hold strong references to the engine or activity. DevTools' Memory view (heap snapshots and diffs) finds Dart leaks, and the `leak_tracker` package can detect undisposed objects in tests. Separately, I'd watch native memory — decoded images and textures don't appear in the Dart heap — with Android Studio Profiler or Instruments.

---

## Staff Engineer

### Q1. Should EduVerse rewrite its native apps in Flutter? How would you make and stage that decision?

**Answer**

**Frame it as a business decision with technical evidence.** The goals are faster delivery of matching features on both platforms with fewer engineers; the risks are migration cost, app size, platform fidelity and team skills.

**Prototype:** build one representative feature (the quiz flow) in Flutter via add-to-app and measure developer velocity, crash-free rate, frame times on low-end devices, app size increase, accessibility and screen-open latency against native baselines.

**Decide by surface:** UI-heavy, shared features (quizzes, timetable) suit Flutter; deeply platform-specific features (background downloads, widgets, DRM video) stay native behind plugins.

**Stage:** never a big-bang rewrite. Migrate screen by screen behind feature flags, starting with new features, then low-risk screens. Keep one shared design system and a typed bridge.

**Success criteria and exit points** are agreed up front — for example, no regression in crash-free users or p90 frame time, and a measurable increase in features shipped per quarter. The migration can stop at any stage with a working hybrid app.

---

### Q2. Design a Flutter SDK for PayFlow that merchants can integrate, keeping one payment core.

**Answer**

**Architecture:** the payment core stays in the native Android and iOS SDKs (card entry, 3-D Secure, UPI intents, device fingerprinting). The Flutter package is a federated plugin with a Pigeon-generated API, so Dart, Kotlin and Swift share one contract.

**Public Dart API:** small and stable — `PayFlow.initialize(publishableKey)`, `startCheckout(orderToken)` returning a `sealed` result (`Pending(paymentId)`, `Cancelled`, `Failed(code)`), and an event stream for analytics. Amounts and order details come from a server-created order token, so the client can't tamper with them. Card data never enters Dart.

**Versioning:** semantic versioning, with the plugin pinned to compatible native SDK versions and a compatibility matrix for Flutter versions. Deprecations last at least two minor releases.

**Quality:** an example app, integration tests on Firebase Test Lab or device farms for both platforms, size budgets per release, and no crash in the host app from SDK errors (all errors map to `Failed`).

**Observability:** SDK telemetry with version tags, checkout funnel and error codes, opt-in and privacy-reviewed. See [SDK Engineering](../sdk-engineering/README.md).

---

### Q3. Define performance budgets and the CI and production monitoring for a large Flutter app.

**Answer**

**Budgets per device tier** (low-end reference device and flagship):

* Cold start to first frame p90.
* p90 and p99 UI and raster frame times on key journeys (each under the frame budget for 60 Hz on low-end, 120 Hz on flagships).
* Jank rate (share of frames over budget).
* Peak memory including native images.
* App download size per ABI.

**CI:** `integration_test` with `traceAction` records frame timings for scripted journeys on real devices, comparing against baselines and failing on significant regressions. Size analysis (`--analyze-size`) runs on every merge. Lints enforce `const` usage.

**Production:** report `FrameTiming` aggregates (jank rate, p90 build and raster times) per screen and release, startup traces and memory exits, with dashboards per app version.

**Rollout:** staged rollouts gated on these metrics plus crash-free rate. Each budget has an owning team, and quarterly reviews fund fixes for the worst screens. Budgets are only useful if regressions block release, so the CI gate is the most important part.

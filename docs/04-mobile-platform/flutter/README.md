# Flutter

> **Volume 4 – Mobile Platform**
>
> *"Flutter doesn't ask the platform to draw a button. It draws the button itself — every pixel, every frame."*

---

## 1. Introduction

EduVerse's teacher app is built with Flutter. Mrs Rao opens the attendance screen for her class of 60 students and taps **present** next to each name.

On her new phone, it feels instant. On the school's budget Android tablet, every tap makes the list stutter.

The code looks innocent:

* The attendance screen is one `StatefulWidget` holding a `Set` of present students.
* Each tap calls `setState`, which tells Flutter "this screen changed".
* So Flutter rebuilds all 60 rows, compares them with the old ones, and lays the list out again — about 60 times more work than the tap needed.

The fix isn't a faster tablet. It's understanding what Flutter does between `setState` and the pixels on the glass: the **widget, element and render object trees**, the **build, layout and paint** phases, and the threads that turn a description into a frame.

**Flutter** is Google's open-source UI toolkit for building apps for Android, iOS, web and desktop from one Dart codebase. Unlike React Native, which drives the platform's native views, Flutter brings its own rendering engine and **draws every pixel itself**. That gives identical UI on every platform and full control over performance — and it means you need to know how its pipeline works.

This chapter explains Flutter's architecture, the three trees, the frame pipeline, the Dart runtime, isolates and platform channels, and how production apps such as EduVerse and PayFlow use them.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    T["teacher taps 'present'<br/>for student 7"] --> S["setState on the<br/>whole screen"]
    S --> R["60 rows rebuilt<br/>and relaid out"]
    R --> J["frame misses 16.7 ms<br/>list stutters"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe Flutter's layers: framework, engine and embedder.
* Explain the widget, element and render object trees and why there are three.
* Trace a frame through build, layout, paint and rasterization.
* Explain when Flutter reuses elements, and why lists need keys.
* Explain Dart's AOT and JIT compilation, garbage collection and isolates.
* Choose between MethodChannel, Pigeon, FFI and platform views for native code.
* Keep rebuilds small so frames fit the budget on low-end devices.

---

## 2. Why Was Flutter Invented?

### The Problem: Two Apps for Every Feature

By the early 2010s, a mobile company typically built every feature twice — once in Java for Android and once in Objective-C or Swift for iOS. Two teams, two codebases, two sets of bugs, and features that never quite matched.

### Earlier Cross-Platform Approaches

| Approach | Example | How it renders | Main weakness |
| -------- | ------- | -------------- | ------------- |
| Web view | PhoneGap / Cordova (2009) | HTML in an embedded browser | Slow, didn't feel native |
| Native widgets from JavaScript | React Native (2015) | Drives real platform views over a bridge | Bridge overhead (since reduced by the [New Architecture](../react-native/README.md)); platform differences leak |
| Own renderer | Flutter (1.0 in 2018) | Draws everything with its own engine | Larger app size; must re-implement platform look and feel |

### Flutter's Bet: Own the Pixels

Flutter started inside Google in 2015 (first shown as "Sky"). Its team, many from the Chrome rendering team, asked: what if the app drew its UI directly, like a game engine, with a modern reactive framework on top?

* **Consistency:** the same pixels on every device and OS version. No "this button looks different on Samsung".
* **Performance:** no bridge between app code and the UI — the framework talks directly to its own renderer.
* **Productivity:** **hot reload** injects code changes into the running app in about a second, keeping its state.

### Why Dart?

Flutter needed a language that could:

* **Compile ahead of time (AOT)** to fast native ARM code for release builds — no interpreter, fast startup.
* **Compile just in time (JIT)** during development, so hot reload can patch running code.
* **Allocate and free short-lived objects very cheaply**, because Flutter rebuilds lightweight widget objects constantly.

Dart did all three, and Google controlled its roadmap.

### Skia, Then Impeller

Flutter originally rendered with **Skia**, the 2D graphics library also used by Chrome and Android. Skia compiled GPU **shaders** the first time an effect appeared, which caused "first-run jank". Flutter's newer renderer, **Impeller**, pre-compiles its shaders at build time. Impeller has been the default on iOS since 2023 and on most modern Android devices since late 2024.

---

## 3. Problem Statement

> **How can one codebase draw a fast, native-feeling UI on every platform, and stay smooth when the UI changes 60 or 120 times a second on low-end hardware?**

### EduVerse

The teacher app marks attendance for 60 students on budget tablets. The student app plays animated quizzes and must embed the existing native video player. The AI tutor streams tokens from a native on-device model.

### PayFlow

Merchants with Flutter apps want PayFlow checkout. Payments involve card forms, 3-D Secure and UPI intents that PayFlow already implements and certifies natively on Android and iOS.

### Engineering Challenge

| Application     | Flutter challenge | Technique |
| --------------- | ----------------- | --------- |
| Messaging App | Long chat lists | `ListView.builder`, keys, `const` widgets |
| Video Streaming | Native player inside a Flutter screen | Platform views or textures |
| FinTech App | Existing native SDKs | Pigeon bridge over native code |
| EdTech App | Smooth lists on budget devices | Small rebuild scopes, fixed item extents |
| AI Assistant | Streaming output from native models | `EventChannel`, isolates for heavy Dart work |

Engineers must decide:

* How small can each rebuild be?
* Which work must leave the UI thread, and how?
* Which features stay in Dart, and which call native code?
* How do native and Dart code talk, and with what type safety?

---

## 4. Internal Working

### Three Layers

<!-- diagram: diagrams/02-architecture.mmd -->
```mermaid
flowchart TB
    APP["your app · Dart widgets"] --> FW["framework · Dart<br/>widgets · rendering · gestures"]
    FW --> EN["engine · C++<br/>Dart runtime · Impeller · text"]
    EN --> EM["embedder<br/>Android Activity · iOS view controller"]
    EM --> OS["OS · GPU · input · channels"]
```

| Layer | Language | Contains |
| ----- | -------- | -------- |
| Framework | Dart | Widgets (Material, Cupertino), rendering, animation, gestures |
| Engine | C++ | Dart runtime, Impeller/Skia renderer, text layout, platform-channel plumbing |
| Embedder | Kotlin/Java, Swift/Objective-C, C++ | Hosts the engine: `FlutterActivity` on Android, `FlutterViewController` on iOS; input, surfaces, lifecycle |

On Android, a Flutter app is a normal APK with **one Activity** hosting a `FlutterView`. On iOS, it's a normal app whose root view controller is a `FlutterViewController`. Everything the [Android](../android/README.md) and [iOS](../ios/README.md) chapters say about lifecycles still applies.

### Threads

The engine organizes work into **task runners**:

<!-- diagram: diagrams/03-threads.mmd -->
```mermaid
flowchart TB
    P["platform thread<br/>Android main · iOS main<br/>plugins · input"] --> U["UI task runner · Dart<br/>build · layout · paint<br/>on the main thread since 3.29"]
    U -->|"layer tree"| R["raster thread<br/>Impeller → GPU commands"]
    U ~~~ IO["background threads<br/>image decode · file I/O"]
```

| Runner | Runs | Must not |
| ------ | ---- | -------- |
| Platform | Native code: plugins, input from the OS, lifecycle | Block (it's the OS main thread) |
| UI | Your Dart code: `build`, layout, paint, animations, `Future`s | Do heavy computation — move it to an isolate |
| Raster | Turns the layer tree into GPU commands with Impeller | — it's the engine's; your effects make it slow |
| I/O and workers | Image decoding, file reads | — |

> **Real hardware caveat:** Historically, the UI runner had its own thread. Since Flutter 3.29, on Android and iOS the engine runs Dart on the platform's main thread by default, which allows synchronous calls into native code. The roles above still apply: a slow `build` still blocks input and frames.

### The Three Trees

Flutter keeps three parallel trees, each with a different job.

<!-- diagram: diagrams/04-three-trees.mmd -->
```mermaid
flowchart TB
    W["Widget tree<br/>immutable config<br/>rebuilt often"] --> E["Element tree<br/>identity + State<br/>long-lived"]
    E --> R["RenderObject tree<br/>size · position · paint<br/>updated in place"]
```

| Tree | Object | Lifetime | Job |
| ---- | ------ | -------- | --- |
| Widget | `Text`, `ListTile`, `Padding` | Recreated on every rebuild | Immutable description: "a tile with this title" |
| Element | `StatelessElement`, `StatefulElement` | Long-lived | Identity and position in the tree; owns the `State` object |
| RenderObject | `RenderParagraph`, `RenderFlex` | Long-lived | Size, position, hit testing, painting |

Why three? Because they change at different rates:

* **Widgets are cheap**, so Flutter recreates them freely. A `build` method returns a fresh description every time.
* **Elements are the memory.** They decide whether a new widget is an update to the old one (keep state) or something new (start fresh).
* **Render objects are expensive** (they hold layout results and paint data), so Flutter patches them in place instead of recreating them.

### When Is an Element Reused?

When a parent rebuilds, each child slot has an old element and a new widget. Flutter reuses the element only if `Widget.canUpdate(old, new)` is true: **same `runtimeType` and same `key`**.

<!-- diagram: diagrams/05-can-update.mmd -->
```mermaid
flowchart TB
    N["new widget at this slot"] --> Q{"same runtimeType<br/>and same key?"}
    Q -->|"yes"| U["update element<br/>keep State · patch RenderObject"]
    Q -->|"no"| X["unmount old element<br/>create new one · State lost"]
```

If the type or key changes, the old element — and its `State` — is thrown away. This one rule explains most "my state jumped to another row" bugs (see [§11](#11-dart-example)).

### The Frame Pipeline

When something changes, Flutter schedules a frame. On the next **vsync** signal from the display, it runs these phases:

<!-- diagram: diagrams/06-frame-pipeline.mmd -->
```mermaid
flowchart TB
    V["vsync"] --> A["animate · tickers"]
    A --> B["build dirty elements"]
    B --> L["layout dirty<br/>render objects"]
    L --> P["paint → layer tree"]
    P --> R["raster thread<br/>Impeller draws on GPU"]
```

**Animate:** tickers advance animations to the frame's timestamp.

**Build:** every element marked dirty calls its widget's `build`. Children are compared with `canUpdate`, reused or replaced.

**Layout:** render objects marked "needs layout" are laid out (see below).

**Paint:** render objects marked "needs paint" record drawing commands into **layers**. The result is a **layer tree**.

**Composite and rasterize:** the layer tree goes to the raster thread, where Impeller turns it into GPU commands, and the GPU produces the frame.

The UI and raster work are **pipelined**: while the raster thread draws frame N, the UI thread can build frame N + 1. Each has roughly the full frame budget (16.7 ms at 60 Hz). [Rendering](../rendering/README.md) explains vsync and GPU composition across platforms.

### Layout: Constraints Down, Sizes Up

Flutter's layout is a single pass over the tree:

<!-- diagram: diagrams/07-layout-constraints.mmd -->
```mermaid
flowchart TB
    PA["parent · Column<br/>max width 360"] -->|"constraints<br/>w ≤ 360"| CH["child · ListTile"]
    CH -->|"size<br/>360 × 56"| PA
    PA --> POS["parent sets child's<br/>offset · y = 112"]
```

1. A parent passes **constraints** (minimum and maximum width and height) down to each child.
2. The child chooses a **size** within those constraints and reports it up.
3. The parent decides where to put the child (its **offset**).

Because each render object is normally laid out once per frame, layout cost grows linearly with the number of render objects that need it. When a child's size can't affect its parent (for example, the parent forced a tight size), the child becomes a **relayout boundary**: a change inside it doesn't make the parent lay out again.

### setState, Precisely

<!-- diagram: diagrams/08-setstate.mmd -->
```mermaid
flowchart TB
    T["onTap → setState"] --> D["element marked dirty<br/>frame scheduled"]
    D --> B["next vsync: build()<br/>of that element only"]
    B --> C["children compared<br/>with canUpdate"]
    C --> RO["changed render objects<br/>markNeedsLayout / Paint"]
```

`setState(fn)` runs `fn`, marks **this element** dirty, and asks for a frame. On the next frame, only dirty elements rebuild — but each rebuild re-runs `build` for that widget, which creates all its child widgets, which are compared one by one. So the cost of `setState` depends on **where** you call it: high in the tree means a large subtree is rebuilt.

### Talking to Native Code

Dart can't call Android or iOS APIs directly. Flutter offers four mechanisms:

<!-- diagram: diagrams/09-method-channel.mmd -->
```mermaid
sequenceDiagram
    participant D as Dart
    participant E as engine
    participant N as Kotlin handler
    D->>E: invokeMethod batteryLevel
    E->>N: binary message
    N->>N: read BatteryManager
    N-->>E: result.success 82
    E-->>D: Future completes
```

| Mechanism | How it works | Best for |
| --------- | ------------ | -------- |
| `MethodChannel` / `EventChannel` | Async messages, encoded by a standard codec (maps, lists, strings, numbers) | A few simple calls; streams of events |
| Pigeon | Code generator: you write a Dart interface, it generates type-safe Dart, Kotlin and Swift | Larger APIs (SDK wrappers) |
| `dart:ffi` | Direct, synchronous calls into C functions | C/C++ libraries (SQLite, crypto, ML runtimes) |
| Platform views | Embed a real native view (map, video player, card field) in the widget tree | Native UI you can't rebuild in Flutter |

<!-- diagram: diagrams/12-interop-options.mmd -->
```mermaid
flowchart TB
    N["need native code"] --> Q1{"native UI?"}
    Q1 -->|"yes"| PV["platform view"]
    Q1 -->|"no"| Q2{"C library ·<br/>sync and fast?"}
    Q2 -->|"yes"| FFI["dart:ffi"]
    Q2 -->|"no"| Q3{"API larger than<br/>a few calls?"}
    Q3 -->|"yes"| PG["Pigeon · typed codegen"]
    Q3 -->|"no"| MC["MethodChannel"]
```

> **Note:** Channel messages are serialized and copied, so sending a 10 MB image through a `MethodChannel` costs real time. Large data goes through files, shared textures or FFI with native memory.

---

## 5. Widget and Runtime Representation

### What Lives Where

| Object | Heap | Notes |
| ------ | ---- | ----- |
| Widgets, elements, `State`, render objects | Dart heap | Managed by Dart's GC |
| Decoded images | Native (engine) memory and GPU textures | Not visible in the Dart heap view; counts toward the OS memory limit |
| Layer tree, shaders, GPU buffers | Engine and GPU memory | Raster thread |
| Platform views | Native heap | Real Android `View` / iOS `UIView` |

`ImageCache` keeps decoded images and by default holds up to 1,000 images or 100 MB, whichever comes first. On low-memory devices, apps lower these limits and decode at display size with `cacheWidth` / `cacheHeight`.

### The Dart Runtime

| Mode | Compilation | Used for |
| ---- | ----------- | -------- |
| Debug | JIT on the Dart VM | Hot reload, assertions, slower code |
| Profile | AOT, with tracing on | Measuring performance on a real device |
| Release | AOT to native machine code | Shipping; fast startup, no JIT |

* **Garbage collection:** Dart's GC is generational. New objects go in a small **new space** collected by a fast copying scavenger; long-lived objects are promoted to **old space**, collected concurrently. Rebuilding thousands of short-lived widget objects per second is cheap because they die young.
* **Isolates:** Dart has no shared-memory threads. An **isolate** is an independent worker with its own heap and event loop; isolates communicate by message passing. `Isolate.run` runs a function in a new isolate and returns its result. [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) covers why this avoids data races.
* **Event loop:** each isolate runs microtasks before events, one at a time — the same model as Android's Looper ([Android §11](../android/README.md#11-dart-example)).

### Runtime Caveats

* **JVM / ART:** in a Flutter app on Android, your Dart code doesn't run on ART. Only the embedder and plugins do.
* **Swift / ARC:** plugin code on iOS follows ARC rules; a plugin that captures the registrar strongly in a long-lived closure can leak the engine.
* **App size:** a release APK includes the engine and the AOT snapshot (`libflutter.so`, `libapp.so`), adding several MB compared with an equivalent native app.

---

## 6. Step-by-Step Execution

Mrs Rao's attendance screen has 60 `StudentRow`s in a `ListView.builder`, each listening to its own `ValueNotifier<bool>` (see the [Flutter example](#13-flutter-example)). She taps student 7.

<!-- diagram: diagrams/10-worked-example.mmd -->
```mermaid
flowchart TB
    T["tap on row 7"] --> V["ValueNotifier for<br/>student 7 changes"]
    V --> B["one ValueListenableBuilder<br/>rebuilds its ListTile"]
    B --> L["same size · no relayout"]
    L --> P["repaint one tile layer"]
    P --> R["raster thread draws frame<br/>well under budget"]
```

**Step 1 — Input:** The OS delivers the touch to the embedder, which forwards it to the engine and then to Dart. Flutter's **hit test** walks the render tree from the root, finds the `ListTile` under her finger, and the gesture recognizer decides it's a tap.

**Step 2 — State change:** `onTap` calls `model.toggle("s7")`, which flips student 7's `ValueNotifier` from `false` to `true`. The notifier calls its listeners. Only one listener exists: the `ValueListenableBuilder` in row 7. It calls `setState` on itself, marking **one element** dirty and scheduling a frame.

**Step 3 — Build:** On the next vsync, Flutter rebuilds the dirty element: row 7's builder runs and returns a new `ListTile` widget with a check icon. The name `Text` was passed as `child`, so the same widget instance is reused and not rebuilt.

**Step 4 — Reconcile:** For each child slot, `canUpdate` is true (same types, no key change). The existing elements are updated. The icon's render object gets a new glyph to draw.

**Step 5 — Layout:** The icon's size hasn't changed, and the list uses a fixed `itemExtent`, so no layout is needed beyond the icon itself.

**Step 6 — Paint:** Only the icon's area is marked as needing paint. Flutter repaints that tile's layer; the other 59 rows' layers are reused.

**Step 7 — Rasterize:** The updated layer tree goes to the raster thread. Impeller draws the frame and hands it to the display.

**Step 8 — Compare:** With `setState` on the whole screen, Step 3 would have rebuilt the list, every visible row's `ListTile`, `Text` and `Icon`, and compared them all. The fix turned "rebuild about 60 rows" into "rebuild one", and the budget tablet stopped stuttering.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| `setState` at a node | O(size of that subtree) per frame | `build` re-runs and every child widget is created and compared |
| Element reconciliation of a child list | O(n) | One pass with `canUpdate`; keyed lists add a hash map lookup per child |
| Layout | O(render objects needing layout) | Each laid out once per frame; relayout boundaries stop propagation |
| Paint | O(layers marked dirty) | Clean layers are reused; `RepaintBoundary` creates separate layers |
| `ListView.builder` | O(visible items) per frame | Only on-screen items (plus a small cache area) exist |
| `ListView(children: [...])` | O(all items) to build | Every child is created up front, even off-screen |
| MethodChannel call | O(message size) + a thread hop | Encode, copy, decode |

**Best case:** a tap changes one small widget deep in the tree, with a fixed size. Build, layout and paint each touch a handful of objects.

**Worst case:** `setState` at the root on every animation tick, an unbounded `ListView(children:)`, intrinsic-size layouts (`IntrinsicHeight`, which measures children twice), and `saveLayer`-heavy effects (opacity on large subtrees, blurs), which add raster cost.

> **Clarification:** Rebuilding is not the same as repainting. A rebuild that produces identical render-object properties does no layout or paint work. But the `build` calls and comparisons still cost UI-thread time, and on low-end devices that's often the bottleneck.

---

## 8. Space Complexity

| Structure | Memory | Grows with |
| --------- | -----: | ---------- |
| Element tree | O(mounted widgets) | Visible UI plus offstage routes kept alive |
| Render tree | O(render objects) | Visible UI |
| Layer tree | O(layers) | `RepaintBoundary`s, opacity, clips |
| Image cache | Up to 100 MB / 1,000 images by default | Image count × decoded size |
| Each isolate | Its own heap | Data copied into it |

Things that quietly grow memory:

* Routes kept under the current one (the whole navigation stack stays mounted).
* `AutomaticKeepAliveClientMixin` on many list items.
* Full-resolution image decoding: a 4000 × 3000 photo is about 48 MB decoded.
* Controllers, `StreamSubscription`s and `AnimationController`s that are never disposed — they keep their `State` alive.

---

## 9. Advantages and Risks

**Advantages:**

* One codebase, pixel-identical UI on Android, iOS, web and desktop.
* Fast development with hot reload.
* No bridge between UI code and rendering; high and predictable frame rates when rebuilds are scoped well.
* AOT-compiled Dart: fast startup and execution.
* Full control of every pixel: custom designs and animations are straightforward.

**Risks:**

* **Large rebuilds** — `setState` too high in the tree; jank on low-end devices.
* **Platform fidelity** — Flutter re-implements platform widgets, so new OS designs and accessibility features may lag.
* **App size** — the engine adds several MB.
* **Native integration cost** — anything platform-specific needs channels, Pigeon, FFI or platform views; platform views have performance costs.
* **Lifecycle leaks** — undisposed controllers and subscriptions.
* **Heavy work on the UI isolate** — JSON parsing or image processing blocks frames unless moved to an isolate.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

The Android side of a platform channel: a `FlutterPlugin` that answers Dart's `batteryLevel` call.

```kotlin
import android.os.BatteryManager
import android.content.Context
import io.flutter.embedding.engine.plugins.FlutterPlugin
import io.flutter.plugin.common.MethodCall
import io.flutter.plugin.common.MethodChannel

/**
 * Android side of the "eduverse/device" channel. Dart calls invokeMethod('batteryLevel');
 * this handler runs on the Android main (platform) thread and replies asynchronously.
 */
class DevicePlugin : FlutterPlugin, MethodChannel.MethodCallHandler {
    private lateinit var channel: MethodChannel
    private lateinit var context: Context

    override fun onAttachedToEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        context = binding.applicationContext
        channel = MethodChannel(binding.binaryMessenger, "eduverse/device")
        channel.setMethodCallHandler(this)
    }

    override fun onMethodCall(call: MethodCall, result: MethodChannel.Result) {
        when (call.method) {
            "batteryLevel" -> {
                val bm = context.getSystemService(BatteryManager::class.java)
                val level = bm?.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) ?: -1
                if (level >= 0) result.success(level) else result.error("UNAVAILABLE", "No battery info", null)
            }
            else -> result.notImplemented()
        }
    }

    override fun onDetachedFromEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        channel.setMethodCallHandler(null)       // drop the reference so the engine can be freed
    }
}
```

What happens internally:

* `MethodChannel` is identified by its name. The engine routes binary messages with that name to this handler.
* Arguments and results are encoded by `StandardMessageCodec`: `Int`, `String`, `List`, `Map` and byte arrays cross the boundary; arbitrary objects don't.
* The handler runs on the platform thread. Long work here would block the Android main thread — start a coroutine and call `result.success` when done (on the main thread).
* `result` must be called exactly once. Never calling it leaves the Dart `Future` waiting forever.

---

## 11. Dart Example

A runnable model of Flutter's element reuse rule. It shows why removing an item from an unkeyed list moves state to the wrong row.

```dart
/// A widget is just immutable configuration: a type, an optional key, and data.
class Widget {
  const Widget(this.type, this.label, {this.key});
  final String type;
  final String label;
  final String? key;
}

/// An element is the long-lived object that owns State (here: a "present" checkbox).
class Element {
  Element(this.widget);
  Widget widget;
  bool present = false;            // State that lives in the element, not the widget
  @override
  String toString() => '${widget.label}:${present ? 'present' : 'absent'}';
}

/// Flutter's rule: an element is reused for a new widget only if type and key match.
bool canUpdate(Widget a, Widget b) => a.type == b.type && a.key == b.key;

/// Simplified reconciliation: match by key when keys exist, otherwise by position.
List<Element> updateChildren(List<Element> old, List<Widget> next) {
  final byKey = {for (final e in old) if (e.widget.key != null) e.widget.key: e};
  final result = <Element>[];
  for (var i = 0; i < next.length; i++) {
    final w = next[i];
    final candidate = w.key != null ? byKey[w.key] : (i < old.length ? old[i] : null);
    if (candidate != null && canUpdate(candidate.widget, w)) {
      candidate.widget = w;          // reuse element and its State
      result.add(candidate);
    } else {
      result.add(Element(w));        // new element, fresh State
    }
  }
  return result;
}

void main() {
  for (final useKeys in [false, true]) {
    Widget row(String name) => Widget('StudentRow', name, key: useKeys ? name : null);
    var elements = updateChildren([], [row('Asha'), row('Bilal'), row('Chen')]);
    elements[1].present = true;                         // teacher marks Bilal present
    elements = updateChildren(elements, [row('Bilal'), row('Chen')]);   // Asha leaves the list
    print('${useKeys ? 'with keys   ' : 'without keys'} $elements');
  }
}
```

Output:

```
without keys [Bilal:absent, Chen:present]
with keys    [Bilal:present, Chen:absent]
```

<!-- diagram: diagrams/11-keys.mmd -->
```mermaid
flowchart TB
    B["before: Asha · Bilal ✓ · Chen"] --> NK["remove Asha<br/>no keys"]
    B --> K["remove Asha<br/>ValueKey per student"]
    NK --> NR["Bilal · Chen ✓<br/>tick moved to Chen"]
    K --> KR["Bilal ✓ · Chen<br/>tick stays with Bilal"]
```

* Without keys, position 0 now holds Bilal's widget but Asha's old element (state: absent), and position 1 holds Chen's widget with Bilal's old element (state: present). The tick "moves" to Chen.
* With keys, each new widget finds the element that has the same key, so the state follows the student.
* Real Flutter's `updateChildren` is smarter (it scans matching ends of the list first, then uses a key map for the middle), but the rule is the same: **use a `ValueKey` with a stable id** for stateful items in lists that can reorder, insert or remove.

---

## 12. Android Example

**Add-to-app:** embedding a Flutter screen in an existing native Android app, with a pre-warmed engine so it opens instantly.

```kotlin
import android.app.Application
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.embedding.engine.FlutterEngineCache
import io.flutter.embedding.engine.dart.DartExecutor

/** Pre-warms one Flutter engine at startup so the Flutter quiz screen opens without a delay. */
class EduVerseApp : Application() {
    override fun onCreate() {
        super.onCreate()
        val engine = FlutterEngine(this)
        engine.navigationChannel.setInitialRoute("/quiz")
        engine.dartExecutor.executeDartEntrypoint(DartExecutor.DartEntrypoint.createDefault())
        FlutterEngineCache.getInstance().put(QUIZ_ENGINE, engine)
    }

    companion object { const val QUIZ_ENGINE = "quiz_engine" }
}

/** An existing native screen that opens the Flutter quiz. */
class HomeActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // ... native UI; when the student taps "Start quiz":
        startQuiz()
    }

    private fun startQuiz() {
        val intent: Intent = FlutterActivity.withCachedEngine(EduVerseApp.QUIZ_ENGINE).build(this)
        startActivity(intent)
    }
}
```

* Creating a `FlutterEngine` loads the Dart AOT snapshot and starts the isolate — the expensive part. Doing it in `Application.onCreate` moves that cost from "tap" to "launch".
* That's a trade-off: it adds memory (tens of MB, approximately) and launch time even for users who never open the quiz. Many apps pre-warm lazily instead, for example when the home screen becomes idle.
* `setInitialRoute` must be called before the entrypoint runs; after that, navigate through a channel.

---

## 13. Flutter Example

The fixed attendance screen: one notifier per student, keyed rows, a fixed item extent, and roster parsing in an isolate.

```dart
import 'dart:convert';
import 'dart:isolate';

import 'package:flutter/material.dart';

class Student {
  const Student(this.id, this.name);
  final String id;
  final String name;
}

/// Parses a large roster off the UI thread; Isolate.run copies the result back.
Future<List<Student>> parseRoster(String json) => Isolate.run(() {
      final list = jsonDecode(json) as List<dynamic>;
      return [
        for (final m in list.cast<Map<String, dynamic>>()) Student(m['id'] as String, m['name'] as String),
      ];
    });

/// Holds who is present. Each row listens only to its own student's value.
class AttendanceModel {
  final Map<String, ValueNotifier<bool>> _present = {};
  ValueNotifier<bool> presentOf(String id) => _present.putIfAbsent(id, () => ValueNotifier(false));
  void toggle(String id) => presentOf(id).value = !presentOf(id).value;
  void dispose() {
    for (final n in _present.values) {
      n.dispose();
    }
  }
}

class AttendanceList extends StatelessWidget {
  const AttendanceList({super.key, required this.students, required this.model});
  final List<Student> students;
  final AttendanceModel model;

  @override
  Widget build(BuildContext context) => ListView.builder(
        itemCount: students.length,
        itemExtent: 56,                                   // fixed height: layout skips measuring rows
        itemBuilder: (context, i) {
          final s = students[i];
          return StudentRow(key: ValueKey(s.id), student: s, model: model);
        },
      );
}

class StudentRow extends StatelessWidget {
  const StudentRow({super.key, required this.student, required this.model});
  final Student student;
  final AttendanceModel model;

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<bool>(
        valueListenable: model.presentOf(student.id),
        builder: (context, present, child) => ListTile(
          title: child,                                   // the name Text is built once and reused
          trailing: Icon(present ? Icons.check_circle : Icons.radio_button_unchecked),
          onTap: () => model.toggle(student.id),
        ),
        child: Text(student.name),
      );
}
```

What happens internally:

* `ListView.builder` creates rows lazily as they scroll into view; `itemExtent` lets the list compute positions without laying out each child to measure it.
* A tap changes one `ValueNotifier`, which rebuilds one `ValueListenableBuilder` — not the list.
* The `child` parameter is built once by the parent and passed through, so the name `Text` isn't recreated on each toggle.
* `Isolate.run` parses the roster on another isolate. The JSON string is copied in and the `List<Student>` copied back, so for very large payloads, parse to compact data or stream it.
* In larger apps the same scoping comes from Riverpod's `select`, Provider's `Selector`, or Bloc's `buildWhen`; the principle is "rebuild what changed, nothing more".

> **Note:** Flutter DevTools' **Performance** view shows frame times split into UI and raster; its **rebuild stats** count rebuilds per widget. Always profile in **profile mode** on a real low-end device, never in debug mode.

---

## 14. iOS Example

The iOS side of the same channel, written as a Flutter plugin in Swift.

```swift
import Flutter
import UIKit

/// iOS side of the "eduverse/device" channel, mirroring the Android plugin.
public final class DevicePlugin: NSObject, FlutterPlugin {
    public static func register(with registrar: FlutterPluginRegistrar) {
        let channel = FlutterMethodChannel(name: "eduverse/device", binaryMessenger: registrar.messenger())
        registrar.addMethodCallDelegate(DevicePlugin(), channel: channel)
    }

    public func handle(_ call: FlutterMethodCall, result: @escaping FlutterResult) {
        switch call.method {
        case "batteryLevel":
            UIDevice.current.isBatteryMonitoringEnabled = true
            let level = UIDevice.current.batteryLevel            // 0.0 – 1.0, or -1 if unknown
            if level < 0 {
                result(FlutterError(code: "UNAVAILABLE", message: "No battery info", details: nil))
            } else {
                result(Int(level * 100))
            }
        default:
            result(FlutterMethodNotImplemented)
        }
    }
}
```

* The channel name and method names are a contract between three codebases (Dart, Kotlin, Swift). A typo fails only at runtime with `MissingPluginException` or `notImplemented` — the main reason teams adopt **Pigeon**, which generates all three sides from one definition.
* `FlutterError` arrives in Dart as a `PlatformException` with the same `code`.
* On the simulator, `batteryLevel` returns −1, which this plugin maps to an error the Dart side handles.

---

## 15. React Native Example

React Native solves the same list problem with different machinery: it renders **native views**, and reconciles a tree of React elements. The ideas map closely.

```tsx
import { memo, useCallback, useState } from 'react';
import { FlatList, Pressable, Text } from 'react-native';

type Student = { id: string; name: string };

/** One row; memo skips re-rendering rows whose props did not change. */
const StudentRow = memo(function StudentRow(
  { student, present, onToggle }: { student: Student; present: boolean; onToggle: (id: string) => void },
) {
  return (
    <Pressable onPress={() => onToggle(student.id)}>
      <Text>{student.name} {present ? '✓' : '○'}</Text>
    </Pressable>
  );
});

/** keyExtractor plays the role of Flutter's ValueKey: identity follows the student, not the index. */
export function AttendanceList({ students }: { students: Student[] }) {
  const [present, setPresent] = useState<Record<string, boolean>>({});
  const onToggle = useCallback((id: string) => setPresent((p) => ({ ...p, [id]: !p[id] })), []);

  return (
    <FlatList
      data={students}
      keyExtractor={(s) => s.id}
      getItemLayout={(_, index) => ({ length: 56, offset: 56 * index, index })}
      renderItem={({ item }) => <StudentRow student={item} present={!!present[item.id]} onToggle={onToggle} />}
    />
  );
}
```

| Flutter | React Native |
| ------- | ------------ |
| Widget | React element |
| Element | Fiber (React's internal node) |
| RenderObject | Shadow node (Yoga layout) + native view |
| `Key` / `ValueKey` | `key` / `keyExtractor` |
| `const` widget, `child` reuse | `memo`, `useCallback` |
| `ListView.builder` + `itemExtent` | `FlatList` + `getItemLayout` |
| Impeller draws pixels | Native views draw themselves |

* `useCallback` keeps `onToggle` the same function across renders, so `memo` can skip rows whose `present` didn't change.
* JS state lives in the Hermes heap; the native views live in the native heap. See [React Native](../react-native/README.md).

---

## 16. FinTech Example

### Wrapping the Native PayFlow SDK

PayFlow's card form, 3-D Secure screens and UPI intent handling already exist — certified and security-reviewed — in its Android and iOS SDKs. The Flutter plugin is a thin, typed layer over them.

```dart
import 'dart:async';

import 'package:flutter/services.dart';

/// Result of PayFlow's native checkout, mapped from the platform reply.
sealed class CheckoutResult {
  const CheckoutResult();
}

class CheckoutPending extends CheckoutResult {
  const CheckoutPending(this.paymentId);
  final String paymentId;                         // the server decides the final status
}

class CheckoutCancelled extends CheckoutResult {
  const CheckoutCancelled();
}

class CheckoutFailed extends CheckoutResult {
  const CheckoutFailed(this.code);
  final String code;
}

/// Wraps the native PayFlow SDK. Card data never enters Dart: the native SDK owns the card form.
class PayFlowCheckout {
  static const _channel = MethodChannel('payflow/checkout');

  static Future<CheckoutResult> start({required String orderId, required int amountPaise}) async {
    try {
      final reply = await _channel.invokeMapMethod<String, Object?>(
        'startCheckout',
        {'orderId': orderId, 'amountPaise': amountPaise},
      );
      return switch (reply?['status']) {
        'pending' => CheckoutPending(reply!['paymentId'] as String),
        'cancelled' => const CheckoutCancelled(),
        _ => const CheckoutFailed('UNKNOWN_REPLY'),
      };
    } on PlatformException catch (e) {
      return CheckoutFailed(e.code);
    }
  }
}
```

* **Card data never enters Dart.** The native SDK presents its own secure card screen, so the merchant's Dart code (and its logs, crash reports and analytics) never sees a card number. This keeps the merchant's compliance scope small.
* Amounts travel as integer **paise**, never as floating-point rupees.
* The result is only `pending` with a payment id: the merchant's server confirms the final status with PayFlow, as in [Payment System](../../08-system-design/payment-system/README.md).
* The `sealed` class makes callers handle every outcome with an exhaustive `switch`. In production, PayFlow generates this layer with Pigeon so the Dart, Kotlin and Swift sides can't drift.

---

## 17. EdTech Example

EduVerse's rules for smooth Flutter on budget devices:

| Rule | Why |
| ---- | --- |
| Call `setState` (or notify) as low in the tree as possible | Rebuild cost is the subtree size |
| Use `const` constructors for static widgets | `const` instances are canonicalized; Flutter skips rebuilding identical instances |
| `ListView.builder` with `itemExtent` or `prototypeItem` | Lazy rows; no per-row measuring |
| `ValueKey(id)` on stateful list rows | State follows the item |
| `cacheWidth` / `cacheHeight` on images | Decode at display size; less memory |
| `RepaintBoundary` around animated parts (quiz timer) | The animation repaints its own layer only |
| Avoid `Opacity` on large subtrees; use `FadeTransition` or color alpha | Less offscreen compositing on the raster thread |
| Parse large JSON with `Isolate.run` | Keeps the UI isolate free for frames |
| Profile in profile mode on a 2–3 GB RAM device | Debug mode is far slower and misleading |

---

## 18. AI Example

### Streaming Tokens From a Native Model

EduVerse's tutor runs an on-device language model through native code (for example, a C++ runtime called from Kotlin and Swift). Tokens stream to Dart through an `EventChannel`.

```dart
import 'dart:async';

import 'package:flutter/services.dart';

/// Streams tokens from a native on-device model through an EventChannel.
class TutorStream {
  static const _events = EventChannel('eduverse/tutor_tokens');

  /// Each listen starts native generation for [prompt]; cancelling the subscription stops it.
  static Stream<String> answer(String prompt) =>
      _events.receiveBroadcastStream(prompt).map((token) => token as String);
}

/// Appends tokens to the visible answer and stops generation when the screen closes.
class TutorAnswerController {
  final StringBuffer text = StringBuffer();
  StreamSubscription<String>? _sub;

  void ask(String prompt, void Function() onUpdate) {
    _sub?.cancel();
    text.clear();
    _sub = TutorStream.answer(prompt).listen((t) {
      text.write(t);
      onUpdate();
    });
  }

  Future<void> dispose() async => _sub?.cancel();
}
```

* Listening calls the native `onListen` with the prompt; cancelling calls `onCancel`, where the native side must stop generating. Forgetting `dispose` keeps the model running — and burning battery — after the student leaves.
* Inference runs on native threads; only small token strings cross the channel, so the UI isolate stays free.
* At tens of tokens per second, calling `onUpdate` per token can trigger many rebuilds. Batch updates per frame (for example, coalesce tokens and notify at most once per vsync) to keep rebuild counts low.
* For C/C++ runtimes, `dart:ffi` with a background isolate can replace the channel and avoid encoding entirely.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a large Flutter app shared across platforms, you would enforce rebuild-scope guidelines and track frame times per release in profile builds. |
| **Razorpay** | If designing a Flutter plugin for an existing payments SDK, you would wrap the native SDKs with a typed bridge so card data stays in native code. |
| **Cashfree** | If designing a merchant-facing Flutter SDK, you would expose a small sealed result type and keep the payment core shared with the native SDKs. |
| **Nimbbl** | If designing checkout for apps built with different frameworks, you would keep one native core and add thin Flutter and React Native layers. |
| **Physics Wallah** | If designing a Flutter video lecture app, you would embed the native player through a platform view or texture and keep quiz overlays in Flutter. |
| **Teachmint** | If designing classroom tools for budget tablets, you would profile on low-end devices and scope rebuilds to individual rows. |

---

## 20. Architecture Insight

A Staff Engineer treats Flutter as **a rendering engine plus a framework** and decides deliberately where its boundary with the platform lies.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| UI ownership | Everything in Flutter — consistent, fast to build | Platform views for native UI — native fidelity, compositing cost |
| Native interop | MethodChannel — quick, stringly typed | Pigeon / FFI — typed or synchronous, more setup |
| State management | `setState` — simple, coarse | Fine-grained (`ValueNotifier`, Riverpod `select`) — precise, more structure |
| Adoption | Full Flutter app | Add-to-app — incremental, two runtimes in memory |
| Rendering | Default widgets | Custom painting — full control, more maintenance |

How experienced teams apply this:

* **Keep business logic platform-free** in Dart packages with unit tests; keep native code in plugins with clear, typed contracts.
* **Measure in profile mode on low-end devices**, and track UI- and raster-thread frame times in CI with integration tests.
* **Wrap certified native SDKs** (payments, DRM, ML runtimes) rather than rewriting them.
* **Use lints** (`flutter_lints`, `prefer_const_constructors`) and review rebuild scopes in code review.
* **Monitor production** with frame metrics (`FrameTiming`), crash reporting and app size per release. See [Performance](../performance/README.md).

Experienced engineers ask:

> "When this value changes, exactly which widgets need to rebuild — and how many actually do?"

---

## 21. Design Decision Lab

**Scenario:** Merchants building Flutter apps want PayFlow checkout. PayFlow already ships certified native SDKs for Android and iOS, including card entry, 3-D Secure and UPI intent handling.

**Should the team:**

* **Option A** — Rewrite checkout in pure Dart, drawing the card form in Flutter and handling 3-D Secure and UPI in Dart?
* **Option B** — Build a thin Flutter plugin that wraps the native SDKs through a Pigeon-generated, typed API?

<!-- diagram: diagrams/13-sdk-decision.mmd -->
```mermaid
flowchart TB
    Start["merchants want PayFlow<br/>in Flutter apps"] --> A
    Start --> B
    subgraph A["Option A — rewrite in Dart"]
        A1["new card form · 3DS ·<br/>UPI intents in Dart"] --> A2["third codebase<br/>to certify and secure"]
    end
    subgraph B["Option B — wrap native SDKs"]
        B1["Pigeon API over<br/>Android + iOS SDKs"] --> B2["one payment core ·<br/>thin Dart layer"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A gives a pure-Flutter experience and full UI control, but creates a third payment implementation to secure, certify and keep in sync with two others. Card numbers would pass through Dart memory, merchant logs and possibly crash reports, widening the compliance scope. UPI intents and 3-D Secure would still need native code anyway.

Option B keeps one payment core per platform, already tested and certified. The Dart layer is small: start checkout, receive a typed result. Pigeon removes stringly typed channel bugs. Card entry happens in native screens, so card data never touches Dart. The cost is a less "Flutter-native" look for those screens, which PayFlow can theme to match.

Production teams choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* Flutter draws every pixel with its own engine (Impeller), hosted by a platform embedder; the framework is Dart.
* Three trees: immutable widgets (descriptions), long-lived elements (identity and state), render objects (layout and paint).
* An element is reused only if runtime type and key match; stateful list items need stable keys.
* Each frame runs animate → build → layout → paint on the UI side, then rasterization on the raster thread.
* Layout is one pass: constraints down, sizes up, parent sets position.
* Rebuild cost is the size of the subtree under `setState`; scope rebuilds as low as possible.
* Dart compiles AOT for release and JIT for hot reload; isolates give concurrency without shared memory.
* Native code is reached through channels, Pigeon, FFI or platform views; wrap certified native SDKs rather than rewriting them.

**Next chapters:** [React Native](../react-native/README.md) · [Rendering](../rendering/README.md) · [Kotlin Multiplatform](../kotlin-multiplatform/README.md)

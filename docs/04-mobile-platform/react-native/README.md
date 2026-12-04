# React Native

> **Volume 4 – Mobile Platform**
>
> *"Write React, get real native views — and know exactly where the line between them runs."*

---

## 1. Introduction

A merchant builds their shop app with React Native and adds PayFlow checkout. Testers report two problems:

* After tapping **Pay now**, the spinner sometimes appears a moment late, so people tap twice.
* The transaction history list stutters when scrolled quickly on mid-range Android phones.

The JavaScript code is simple. The cause is the boundary between JavaScript and the native platform:

* The tap starts on the native **UI thread**, but the handler runs on the **JavaScript thread**.
* The new state must travel back to the UI thread before any native view changes.
* In the app's older React Native version, every crossing went through the **bridge**: messages were serialized to JSON, queued, sent in batches and parsed on the other side.

Upgrading to the **New Architecture** — JSI, TurboModules and Fabric — removed the JSON bridge, let JavaScript call native code directly, and made rendering more efficient. Fixing the list also needed changes in JavaScript: stable keys, memoized rows and fixed item heights.

**React Native** is Meta's open-source framework for building mobile apps with React and JavaScript (usually TypeScript). Unlike Flutter, which draws its own pixels, React Native renders **real platform views**: a `<Text>` becomes a native text view on Android and iOS. Your app logic runs in a JavaScript engine (Hermes) inside the app.

This chapter explains how React Native works — its threads, the old bridge, JSI, TurboModules, Codegen, the Fabric renderer, Yoga layout, Hermes and over-the-air updates — and how to build fast, safe apps with it.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    T["user taps Pay now"] --> B["JS handler runs"]
    B --> Q["update waits in<br/>the bridge queue"]
    Q --> S["spinner appears late<br/>list stutters on scroll"]
    S --> N["New Architecture:<br/>what changed?"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe React Native's threads and what runs on each.
* Explain the old bridge and why it limited performance.
* Explain JSI, TurboModules, Codegen and Fabric, and how they fit together.
* Trace a state update through Fabric's render, commit and mount phases.
* Explain the JavaScript heap versus the native heap.
* Write a typed TurboModule spec and implement it natively.
* Decide what belongs in JavaScript and what belongs in native code.

---

## 2. Why Was React Native Invented?

### The Problem: Web Teams, Native Apps

By 2013, Facebook's web teams moved fast with React: change code, refresh, see it. Its mobile teams shipped native apps on slow release cycles, with every feature written twice. Early attempts to use web views (HTML in an embedded browser) felt slow and non-native.

### "Learn Once, Write Anywhere"

React Native, open-sourced in 2015, kept React's model — UI as a function of state, described with components — but rendered native views instead of HTML. Engineers could use one language and much shared code across iOS and Android, while users got real platform controls, scrolling and accessibility.

### The Original Design: An Asynchronous Bridge

The first architecture connected two worlds:

<!-- diagram: diagrams/02-old-bridge.mmd -->
```mermaid
flowchart TB
    JS["JS thread<br/>React · app logic"] -->|"JSON batch · async"| BR["bridge"]
    BR --> NA["native modules<br/>and UI manager"]
    NA -->|"JSON batch · async"| BR
    BR --> JS
    NA --> UI["UI thread<br/>native views"]
```

* JavaScript ran on its own thread in a JavaScript engine.
* Every interaction with native code — creating a view, reading storage, receiving a tap — became a JSON message.
* Messages were batched and sent **asynchronously** over the bridge, then parsed on the other side.

This was simple and safe, because the two sides never shared memory. But it had costs:

* **Serialization:** large data was encoded to JSON and decoded again, in both directions.
* **Asynchrony everywhere:** JavaScript could never get an immediate answer from native code — not even to measure a view's size.
* **Eager startup:** every native module was created at launch, used or not.
* **Weak contracts:** method names and argument types were strings checked at runtime.

### The New Architecture

Meta rebuilt the core over several years. React Native 0.76 (October 2024) made the **New Architecture** the default, and recent versions run only on it.

<!-- diagram: diagrams/03-new-architecture.mmd -->
```mermaid
flowchart TB
    JS["JavaScript on Hermes"] --> JSI["JSI · C++ interface<br/>direct calls · shared references"]
    JSI --> TM["TurboModules<br/>lazy · typed native APIs"]
    JSI --> FA["Fabric renderer<br/>C++ shadow tree"]
    TM --> N["Kotlin · Swift · C++"]
    FA --> V["native views"]
```

| Piece | What it replaced | What it does |
| ----- | ---------------- | ------------ |
| **JSI** (JavaScript Interface) | The JSON bridge | A C++ API that lets JavaScript hold references to C++ objects and call their methods directly, synchronously if needed |
| **TurboModules** | Native modules | Native APIs loaded lazily on first use, called through JSI |
| **Codegen** | Runtime string checks | Generates native interfaces from typed TypeScript specs at build time |
| **Fabric** | The old UI manager | A C++ renderer that builds and lays out the view tree and supports React's concurrent features |
| **Hermes** | JavaScriptCore on Android | A JavaScript engine optimized for mobile startup, compiling to bytecode at build time |

---

## 3. Problem Statement

> **How can an app written in JavaScript drive real native views and native APIs fast enough to feel native, while keeping a clean, safe boundary between the two worlds?**

### EduVerse

The student app shows lesson lists, quizzes and a storage screen for downloaded lessons. The downloads live in native code; JavaScript needs their size instantly and must clear them without freezing the UI.

### PayFlow

PayFlow ships a React Native SDK for merchants. Card entry, UPI intents and request signing must stay native; JavaScript gets a typed, promise-based API and never sees card data or private keys.

### Engineering Challenge

| Application     | React Native challenge | Technique |
| --------------- | ---------------------- | --------- |
| Messaging App | Long, fast-changing lists | `FlatList`/FlashList, keys, `memo` |
| Video Streaming | Native player in a JS screen | Fabric native component |
| FinTech App | Secure native SDK from JS | TurboModule with typed spec |
| EdTech App | Native storage queried from JS | Synchronous JSI call for cheap reads |
| AI Assistant | Streaming tokens to the UI | Batched state updates per frame |

Engineers must decide:

* Which work stays in JavaScript, and which moves to native code?
* Which native calls may be synchronous, and which must be asynchronous?
* How is the JavaScript–native contract typed and versioned?
* How many re-renders does each interaction cause?

---

## 4. Internal Working

### Threads

<!-- diagram: diagrams/04-threads.mmd -->
```mermaid
flowchart TB
    JS["JS thread<br/>render · effects · handlers"] --> SH["shadow tree<br/>Yoga layout · C++"]
    SH --> UI["UI thread<br/>mount native views · input"]
    UI -->|"events"| JS
    JS ~~~ BG["native background threads<br/>modules' async work"]
```

| Thread | Runs | Blocking it causes |
| ------ | ---- | ------------------ |
| UI (main) thread | Native views, input, mounting Fabric's changes | Frozen scrolling and animations |
| JS thread | React rendering, effects, event handlers, your app logic | Delayed responses to taps; JS-driven animations stutter |
| Background threads | Async work inside native modules; Fabric layout can also run off the main thread | — |

React Native can be smooth on the UI thread while the JS thread is busy — native scrolling keeps working — but anything that needs JavaScript (a tap handler, a JS-driven animation, rendering a new list item) waits. This is why animation libraries such as Reanimated run animations on the UI thread.

### JSI: The Foundation

**JSI** is a C++ interface to the JavaScript engine. With it, native code can:

* Expose **host objects** and **host functions**: C++ objects JavaScript sees as normal objects and functions.
* Let JavaScript call them **directly**, with arguments converted to C++ values — no JSON.
* Return values **synchronously**, in the same call stack.

<!-- diagram: diagrams/06-jsi-call.mmd -->
```mermaid
sequenceDiagram
    participant J as JavaScript
    participant C as C++ host object
    participant K as Kotlin module
    J->>C: LessonCache.cachedBytes
    C->>K: cachedBytes via JNI
    K-->>C: 52428800.0
    C-->>J: number · same call stack
```

> **Clarification:** Synchronous doesn't mean "always use it". A synchronous call blocks the JS thread until it returns. Reading a cached number is fine; reading a file, hitting the network or decrypting data must stay asynchronous and return a `Promise`.

### TurboModules and Codegen

A **TurboModule** is a native API (in Kotlin, Java, Swift, Objective-C or C++) exposed to JavaScript through JSI.

You start from a **typed spec** in TypeScript. At build time, **Codegen** reads it and generates the native interfaces and C++ glue:

<!-- diagram: diagrams/08-codegen.mmd -->
```mermaid
flowchart TB
    SP["NativeLessonCache.ts<br/>typed Spec"] --> CG["Codegen at build time"]
    CG --> KT["Java/Kotlin abstract class"]
    CG --> OC["Objective-C protocol"]
    CG --> CPP["C++ JSI bindings"]
    KT --> IMP["you implement<br/>the native methods"]
    OC --> IMP
```

* On Android, it generates an abstract Java class, such as `NativeLessonCacheSpec`, which you extend in Kotlin.
* On iOS, it generates an Objective-C protocol and a C++ JSI class, which an Objective-C++ class implements (often calling Swift).
* If the native side doesn't match the spec, the build fails — no more runtime "method not found".

TurboModules are **lazy**: a module is created the first time JavaScript uses it, not at startup.

<!-- diagram: diagrams/07-lazy-modules.mmd -->
```mermaid
flowchart TB
    S["app start"] --> E["old bridge: init all modules<br/>Camera · Bluetooth · Payments"]
    S --> L["TurboModules: init none"]
    L --> U["first call to Payments"]
    U --> I["init Payments only"]
```

### Fabric: The Renderer

Fabric turns React's output into native views in three phases:

<!-- diagram: diagrams/05-fabric-pipeline.mmd -->
```mermaid
flowchart TB
    R["render · JS<br/>React reconciles<br/>creates shadow nodes"] --> C["commit<br/>Yoga computes layout<br/>tree becomes next tree"]
    C --> D["diff old vs new tree"]
    D --> M["mount · UI thread<br/>create · update · delete views"]
```

**Render (JS thread):** React calls your components and reconciles the result with the previous render. For each host component (`View`, `Text`, `Image` …), Fabric creates an immutable **shadow node** in C++, through JSI.

**Commit:** The new **shadow tree** is laid out by **Yoga**, a C++ implementation of CSS Flexbox, which computes every node's position and size. The laid-out tree becomes the "next" tree.

**Mount (UI thread):** Fabric diffs the previous and next trees and produces a list of **mutations** — create, update, delete, insert, remove — then applies them to real native views.

Because shadow trees are immutable C++ data, Fabric can build and lay out a tree off the main thread, read layout synchronously when React needs it (for `useLayoutEffect` measurement), and support React 18's concurrent rendering (transitions that can be interrupted).

### Hermes

**Hermes** is a JavaScript engine built by Meta for React Native and the default engine.

<!-- diagram: diagrams/11-hermes.mmd -->
```mermaid
flowchart TB
    SRC["TypeScript / JS"] --> MB["Metro bundles"]
    MB --> HC["hermesc compiles<br/>to bytecode at build"]
    HC --> APK["bytecode in APK / IPA"]
    APK --> RUN["launch: memory-map<br/>and run · no parsing"]
```

* At build time, Metro bundles your code and the Hermes compiler turns it into **bytecode**.
* At launch, the app memory-maps the bytecode and starts executing — there's no parsing or compiling JavaScript source on the phone, which shortens startup.
* Hermes uses a garbage collector designed for mobile (concurrent, with small pauses). Debugging uses React Native DevTools; memory is inspected with Hermes heap snapshots.

### Over-the-Air Updates

Because app logic is JavaScript bytecode, a new bundle can be downloaded and applied without a store release — services such as Expo's EAS Update do this.

<!-- diagram: diagrams/12-ota.mmd -->
```mermaid
flowchart TB
    FIX["JS-only bug fix"] --> PUB["publish bundle<br/>for runtime version 5.2"]
    PUB --> APP["app on native build 5.2<br/>downloads in background"]
    APP --> NEXT["applied on next launch"]
    PUB -.->|"native code changed?"| STORE["needs a store release"]
```

* A bundle must match the **native runtime** it runs on: new native modules or changed specs need a store release.
* App store policies allow updating interpreted code within limits — it mustn't change the app's purpose. Check the current policies before relying on it.
* OTA is a powerful rollback tool for JS-only bugs, and needs the same staged rollout and monitoring as a store release.

---

## 5. Memory and Boundary Representation

### Two Heaps

<!-- diagram: diagrams/09-heaps.mmd -->
```mermaid
flowchart TB
    subgraph JSH["Hermes heap · GC"]
        ST["state · props<br/>React elements · fibers"]
    end
    subgraph NH["native heap"]
        SN["shadow nodes · C++"]
        VW["views · images<br/>ARC or ART objects"]
    end
    ST -->|"JSI references"| SN
    SN --> VW
```

| Lives in | Examples | Managed by | Inspect with |
| -------- | -------- | ---------- | ------------ |
| JS heap (Hermes) | State, props, React elements and fibers, closures, parsed JSON | Hermes GC | Hermes heap snapshots in React Native DevTools |
| Native heap (C++) | Shadow nodes, JSI host objects | Reference counting (`shared_ptr`) | Native profilers |
| Native heap (platform) | Views, bitmaps, image caches, native module data | ART GC on Android, ARC on iOS | Android Studio Profiler, Instruments |

Two consequences:

* **A small JS heap doesn't mean a small app.** Images and views live natively; a list that mounts too many rows grows the native heap even if JavaScript looks lean.
* **References across the boundary keep objects alive.** A JS closure holding a host object keeps its C++ (and possibly platform) memory alive until the JS GC collects the closure. Subscriptions that are never removed leak on both sides.

### What Crosses the Boundary

| Value in TypeScript spec | Android (Kotlin) | iOS (Objective-C) |
| ------------------------ | ---------------- | ----------------- |
| `number` | `Double` | `NSNumber *` or `double` |
| `string` | `String` | `NSString *` |
| `boolean` | `Boolean` | `BOOL` / `NSNumber *` |
| `Object` / typed object | `ReadableMap` | `NSDictionary *` or generated struct |
| `Array<T>` | `ReadableArray` | `NSArray *` |
| `Promise<T>` | `Promise` parameter | resolve and reject blocks |

> **Note:** JavaScript numbers are 64-bit floating point, so they hold integers exactly only up to 2⁵³ − 1. Money in paise fits easily; 64-bit IDs don't — send those as strings.

### Runtime Caveats

* **JVM / ART:** your JS doesn't run on ART; only native modules and views do. A Kotlin `Long` becomes a JS `number` — beware precision.
* **Swift:** Swift can implement module logic, but the TurboModule class itself is Objective-C++ (for the C++ JSI glue). Swift objects follow ARC — avoid strong cycles between module and callback closures.
* **Dart VM:** Flutter has no equivalent bridge for UI, because it draws in the same engine that runs Dart. Its Pigeon tool is the counterpart to Codegen ([Flutter](../flutter/README.md)).

---

## 6. Step-by-Step Execution

The merchant app, on the New Architecture, shows a `PayButton` with a status `Text`. The user taps **Pay now**.

<!-- diagram: diagrams/10-worked-example.mmd -->
```mermaid
flowchart TB
    T["tap on UI thread"] --> E["event to JS thread"]
    E --> S["setState: status pending"]
    S --> R["render → new shadow nodes"]
    R --> C["commit · Yoga layout"]
    C --> M["mount on UI thread<br/>one Text updated · spinner created"]
```

**Step 1 — Touch (UI thread):** Android delivers the touch to the native view. React Native's touch handling forwards an event to the JS thread.

**Step 2 — Handler (JS thread):** `onPress` runs and calls `setStatus('pending')`. React schedules a re-render of `PayButton`. A discrete user event like a tap is processed at high priority.

**Step 3 — Render (JS thread):** React calls `PayButton`. It returns a `Text` with "Processing…" and a new `ActivityIndicator`. React reconciles: the `Text` element has the same type and position, so it's an update; the indicator is new. Fabric clones the changed shadow nodes through JSI — unchanged subtrees are shared with the previous tree, not copied.

**Step 4 — Commit:** Yoga lays out the nodes whose content or style changed. "Processing…" is wider than "Pay now", so the button's layout is recomputed; siblings outside the button keep their positions.

**Step 5 — Diff:** Fabric compares the previous and new trees and produces two mutations: update the `Text`'s text, and create and insert the indicator view (see the [Kotlin example](#10-kotlin-example)).

**Step 6 — Mount (UI thread):** The mutations are applied to native views. The user sees the spinner on the next frame.

**Step 7 — The native call:** Meanwhile, the handler calls `PayFlow.startCheckout(...)`, a TurboModule method returning a `Promise`. JSI invokes the Kotlin method directly; it presents PayFlow's native checkout screen and later resolves the promise, which resumes the `async` function on the JS thread.

**Step 8 — Compare:** On the old bridge, Step 2's update and the native view operations were serialized as JSON, queued, and flushed in batches; under load, the spinner could arrive frames late. Here, each crossing is a direct C++ call.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Re-render after `setState` | O(components re-rendered) | React re-runs each component in the subtree unless `memo` stops it |
| Commit (Yoga layout) | O(dirty nodes and their affected ancestors) | Only changed nodes and nodes whose size depends on them are recomputed |
| Mount | O(mutations) | Only differences between trees become view operations |
| JSI call | O(1) + argument conversion | Direct C++ call; converting a large object still costs O(size) |
| Old bridge call | O(message size) × 2 + queueing | JSON encode and decode on both sides, batched asynchronously |
| `FlatList` render | O(rendered window) | Renders items near the viewport (controlled by `windowSize` and batch props) |
| `ScrollView` with `.map()` | O(all items) | Every item is rendered and mounted up front |

**Best case:** a tap changes one leaf component that is `memo`ized elsewhere; one component renders, Yoga relays out one node, one mutation mounts.

**Worst case:** state at the root of the app changes on every keystroke or token, with unmemoized children and inline objects as props — the whole tree re-renders on the JS thread, and every frame waits for it.

> **Clarification:** Re-rendering is JavaScript work; mounting is native work. A re-render that produces identical shadow nodes causes no mutations — but the JS thread time is still spent, and on mid-range Android phones that's usually the bottleneck.

---

## 8. Space Complexity

| Structure | Memory | Grows with |
| --------- | -----: | ---------- |
| Fiber tree (JS heap) | O(mounted components) | Screens kept in the navigation stack too |
| Shadow tree (C++) | O(host components) | Each committed revision shares unchanged nodes |
| Native views | O(mounted host components) | Rows mounted by lists |
| Hermes bytecode | O(bundle size), memory-mapped | Mostly clean pages, reloaded from disk if evicted |
| Image caches | Configurable, native | Decoded size: width × height × 4 bytes |

Things that quietly grow memory:

* Listeners and intervals not removed in `useEffect` cleanup.
* Large arrays kept in state when only a page is shown.
* `FlatList` with a very large `windowSize`, or `removeClippedSubviews` disabled for huge lists.
* Every screen in a stack navigator stays mounted until it's popped.

---

## 9. Advantages and Risks

**Advantages:**

* Real native views: platform look, accessibility and text behaviour come for free.
* React's component model and a huge JavaScript ecosystem.
* Fast iteration with Fast Refresh, and JS-only updates over the air.
* Direct, typed access to native code through JSI, TurboModules and Codegen.
* Incremental adoption: React Native screens can live inside existing native apps.

**Risks:**

* **JS thread saturation** — heavy logic or excessive re-renders delay every interaction.
* **Boundary leaks** — subscriptions and host-object references kept alive across two heaps.
* **Number precision** — 64-bit integers lose precision as JS numbers.
* **Native dependency upgrades** — libraries must support the New Architecture and the current React Native version.
* **OTA mismatches** — a JS bundle that calls native APIs the installed binary doesn't have.
* **Secrets in JS** — anything in the bundle or JS memory is extractable; keys and card data belong in native code.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

A simplified model of Fabric's mount-phase diff, runnable on the JVM: compare two shadow trees and emit only the view operations needed.

```kotlin
/** A node in a shadow tree: a stable tag (React key), a view type and its props. */
data class ShadowNode(val tag: String, val type: String, val props: Map<String, String>, val children: List<ShadowNode> = emptyList())

/** A host-view change the mount phase applies on the UI thread. */
sealed interface Mutation {
    data class Create(val tag: String, val type: String) : Mutation
    data class Update(val tag: String, val changed: Map<String, String>) : Mutation
    data class Delete(val tag: String) : Mutation
}

/**
 * Simplified version of what Fabric's differ does after a commit:
 * compare the previous and next shadow trees and emit only the view operations needed.
 */
fun diff(old: ShadowNode?, new: ShadowNode?, out: MutableList<Mutation> = mutableListOf()): List<Mutation> {
    when {
        old == null && new != null -> {
            out += Mutation.Create(new.tag, new.type)
            new.children.forEach { diff(null, it, out) }
        }
        old != null && new == null -> out += Mutation.Delete(old.tag)
        old != null && new != null -> {
            val changed = new.props.filter { (k, v) -> old.props[k] != v }
            if (changed.isNotEmpty()) out += Mutation.Update(new.tag, changed)
            val oldByTag = old.children.associateBy { it.tag }
            val newTags = new.children.map { it.tag }.toSet()
            new.children.forEach { diff(oldByTag[it.tag], it, out) }
            old.children.filter { it.tag !in newTags }.forEach { diff(it, null, out) }
        }
    }
    return out
}

fun row(id: String, amount: String, status: String) =
    ShadowNode("row-$id", "View", mapOf("bg" to "white"), listOf(
        ShadowNode("amt-$id", "Text", mapOf("text" to amount)),
        ShadowNode("st-$id", "Text", mapOf("text" to status)),
    ))

fun main() {
    val before = ShadowNode("list", "ScrollView", emptyMap(),
        listOf(row("t1", "₹499", "pending"), row("t2", "₹120", "success")))
    val after = ShadowNode("list", "ScrollView", emptyMap(),
        listOf(row("t1", "₹499", "success"), row("t2", "₹120", "success"), row("t3", "₹75", "pending")))
    diff(before, after).forEach(::println)
}
```

Output:

```
Update(tag=st-t1, changed={text=success})
Create(tag=row-t3, type=View)
Create(tag=amt-t3, type=Text)
Create(tag=st-t3, type=Text)
```

What happens internally:

* Nodes are matched by tag — the role React's `key` plays. Row t1's status changed, so it gets one `Update`; row t2 is identical and produces nothing.
* The new row t3 has no old match, so its view and both texts are created.
* Real Fabric also emits `Insert`/`Remove` operations (attaching views to parents in order) and handles reordering. The principle is the same: the UI thread does work proportional to the **differences**, not to the size of the tree.

---

## 11. Dart Example

Why lazy TurboModules shorten startup: a runnable comparison of eager and lazy module registries. The init times are illustrative, not measurements.

```dart
/// A native module the app might use.
class NativeModule {
  NativeModule(this.name, this.initMs) {
    print('  init $name ($initMs ms)');
  }
  final String name;
  final int initMs;
}

/// Eager registry (the old bridge's default): every module is created at startup.
/// Lazy registry (TurboModules): a module is created the first time it is used.
class ModuleRegistry {
  ModuleRegistry(this.factories, {required this.lazy}) {
    if (!lazy) {
      for (final name in factories.keys) {
        get(name);
      }
    }
  }
  final Map<String, NativeModule Function()> factories;
  final bool lazy;
  final Map<String, NativeModule> _live = {};

  NativeModule get(String name) => _live.putIfAbsent(name, factories[name]!);

  int get initCostMs => _live.values.fold(0, (sum, m) => sum + m.initMs);
}

void main() {
  final factories = <String, NativeModule Function()>{
    'Camera': () => NativeModule('Camera', 40),
    'Bluetooth': () => NativeModule('Bluetooth', 25),
    'Payments': () => NativeModule('Payments', 60),
    'Storage': () => NativeModule('Storage', 5),
  };
  for (final lazy in [false, true]) {
    print(lazy ? 'lazy (TurboModules):' : 'eager (old bridge):');
    final registry = ModuleRegistry(factories, lazy: lazy);
    registry.get('Storage');                       // the home screen only needs storage
    print('  startup init cost: ${registry.initCostMs} ms');
  }
}
```

Output:

```
eager (old bridge):
  init Camera (40 ms)
  init Bluetooth (25 ms)
  init Payments (60 ms)
  init Storage (5 ms)
  startup init cost: 130 ms
lazy (TurboModules):
  init Storage (5 ms)
  startup init cost: 5 ms
```

* `putIfAbsent` creates a module on first access and caches it — the essence of lazy loading.
* Apps with dozens of native modules (analytics, maps, payments, camera) pay the eager cost on every launch, even if the user only opens the home screen.
* The same idea applies to SDK initialization in any framework: initialize on first use, not in `Application.onCreate` or `didFinishLaunching` ([Performance](../performance/README.md)).

---

## 12. Android Example

The Android implementation of the `LessonCache` TurboModule. `NativeLessonCacheSpec` is the abstract class Codegen generates from the TypeScript spec in the [React Native example](#15-react-native-example).

```kotlin
import com.facebook.react.BaseReactPackage
import com.facebook.react.bridge.NativeModule
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.module.model.ReactModuleInfo
import com.facebook.react.module.model.ReactModuleInfoProvider
import java.io.File
import kotlin.concurrent.thread

/**
 * Android implementation of the LessonCache TurboModule.
 * NativeLessonCacheSpec is generated by Codegen from the TypeScript spec.
 */
class LessonCacheModule(private val context: ReactApplicationContext) : NativeLessonCacheSpec(context) {
    private val dir: File get() = File(context.filesDir, "lessons")

    /** Synchronous: runs on the JS thread through JSI, so it must be fast. */
    override fun cachedBytes(): Double =
        dir.listFiles()?.sumOf { it.length() }?.toDouble() ?: 0.0

    /** Asynchronous: deletes files on a background thread and resolves the JS Promise. */
    override fun clear(promise: Promise) {
        thread(name = "lesson-cache-clear") {
            val ok = dir.deleteRecursively()
            if (ok) promise.resolve(null) else promise.reject("E_CLEAR", "Could not delete lessons")
        }
    }
}

/** Registers the module lazily: it is created the first time JS asks for "LessonCache". */
class LessonCachePackage : BaseReactPackage() {
    override fun getModule(name: String, reactContext: ReactApplicationContext): NativeModule? =
        if (name == NativeLessonCacheSpec.NAME) LessonCacheModule(reactContext) else null

    override fun getReactModuleInfoProvider() = ReactModuleInfoProvider {
        mapOf(
            NativeLessonCacheSpec.NAME to ReactModuleInfo(
                NativeLessonCacheSpec.NAME, LessonCacheModule::class.java.name,
                false,   // canOverrideExistingModule
                false,   // needsEagerInit
                false,   // isCxxModule
                true,    // isTurboModule
            )
        )
    }
}
```

What happens internally:

* `cachedBytes()` is declared synchronous in the spec, so JSI calls it on the JS thread and returns the `Double` immediately. Listing a directory of a few dozen files is fast; listing thousands would belong in an async method.
* `clear()` takes a `Promise`. The method returns at once; the JS `await` resumes when the background thread calls `resolve` or `reject`.
* `getModule` is called only when JavaScript first accesses `LessonCache`, so the module costs nothing at startup.
* The package is added to the app's package list (autolinking does this for libraries).

---

## 13. Flutter Example

Flutter's counterpart to Codegen is **Pigeon**: a typed Dart definition generates the Dart, Kotlin and Swift code for both sides of a channel.

```dart
import 'package:pigeon/pigeon.dart';

/// Flutter's counterpart to a TurboModule spec: one Dart definition,
/// generated Dart, Kotlin and Swift code for both sides of the channel.
@ConfigurePigeon(PigeonOptions(
  dartOut: 'lib/src/lesson_cache.g.dart',
  kotlinOut: 'android/app/src/main/kotlin/com/eduverse/LessonCache.g.kt',
  swiftOut: 'ios/Runner/LessonCache.g.swift',
))
@HostApi()
abstract class LessonCacheApi {
  int cachedBytes();       // generated Dart method still returns a Future: channels are async

  @async
  void clear();            // native side completes when the deletion finishes
}
```

| | React Native | Flutter |
| --- | --- | --- |
| Spec language | TypeScript | Dart |
| Generator | Codegen | Pigeon |
| Transport | JSI (direct C++ calls) | Platform channel messages (or FFI) |
| Synchronous calls | Yes, for methods declared synchronous | Channel calls are async; FFI is sync |
| Generated native side | Abstract class / protocol to implement | Interface to implement (`suspend fun` / `async throws` for `@async`) |

* Running `dart run pigeon --input pigeons/lesson_cache.dart` generates `Future<int> cachedBytes()` in Dart, and native interfaces with `cachedBytes()` and an asynchronous `clear()` for Kotlin and Swift.
* Both tools solve the same problem: a single source of truth for the boundary, checked at compile time.

---

## 14. iOS Example

On iOS, the TurboModule class is Objective-C++ (for the C++ JSI glue), and the logic is often written in Swift.

```swift
import Foundation

/// Swift implementation called by the Objective-C++ TurboModule class (RCTLessonCache.mm).
@objc(LessonCacheImpl)
public final class LessonCacheImpl: NSObject {
    @objc public static let shared = LessonCacheImpl()

    private var lessonsDir: URL {
        FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("lessons", isDirectory: true)
    }

    /// Synchronous and cheap: sums file sizes from directory metadata.
    @objc public func cachedBytes() -> Double {
        let files = (try? FileManager.default.contentsOfDirectory(
            at: lessonsDir, includingPropertiesForKeys: [.fileSizeKey])) ?? []
        return files.reduce(0) { sum, url in
            sum + Double((try? url.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? 0)
        }
    }

    /// Asynchronous: deletes on a background queue, then reports the outcome.
    @objc public func clear(completion: @escaping (NSError?) -> Void) {
        DispatchQueue.global(qos: .utility).async {
            do {
                try FileManager.default.removeItem(at: self.lessonsDir)
                completion(nil)
            } catch {
                completion(error as NSError)
            }
        }
    }
}
```

The Objective-C++ class implements the protocol Codegen generated and forwards to Swift:

```objc
// RCTLessonCache.mm
#import <LessonCacheSpec/LessonCacheSpec.h>   // generated by Codegen
#import "EduVerse-Swift.h"                       // exposes LessonCacheImpl

@interface RCTLessonCache : NSObject <NativeLessonCacheSpec>
@end

@implementation RCTLessonCache
RCT_EXPORT_MODULE(LessonCache)

- (NSNumber *)cachedBytes {
  return @([[LessonCacheImpl shared] cachedBytes]);
}

- (void)clear:(RCTPromiseResolveBlock)resolve reject:(RCTPromiseRejectBlock)reject {
  [[LessonCacheImpl shared] clearWithCompletion:^(NSError *error) {
    if (error) { reject(@"E_CLEAR", error.localizedDescription, error); } else { resolve(nil); }
  }];
}

- (std::shared_ptr<facebook::react::TurboModule>)getTurboModule:
    (const facebook::react::ObjCTurboModule::InitParams &)params {
  return std::make_shared<facebook::react::NativeLessonCacheSpecJSI>(params);
}
@end
```

* `@objc` exposes the Swift class and methods to Objective-C under the names shown (`clear(completion:)` becomes `clearWithCompletion:`).
* `getTurboModule:` returns the generated C++ JSI class, which converts JS arguments and calls the Objective-C methods.
* The Swift code captures `self` inside a dispatched block; that's safe because `shared` lives for the whole process — there's no cycle to leak.

---

## 15. React Native Example

The TypeScript spec that drives Codegen, and a screen that uses it.

```ts
import type { TurboModule } from 'react-native';
import { TurboModuleRegistry } from 'react-native';

/** The contract Codegen turns into Kotlin, Objective-C++ and C++ glue. */
export interface Spec extends TurboModule {
  cachedBytes(): number;          // synchronous: returns directly through JSI
  clear(): Promise<void>;         // asynchronous: native resolves later
}

export default TurboModuleRegistry.getEnforcing<Spec>('LessonCache');
```

```tsx
import { useCallback, useEffect, useState } from 'react';
import { Button, Text, View } from 'react-native';
import LessonCache from './NativeLessonCache';

/** Shows how much space downloaded lessons use, with a button to clear them. */
export function StorageScreen() {
  const [bytes, setBytes] = useState(() => LessonCache.cachedBytes());   // sync JSI call, no await
  const [clearing, setClearing] = useState(false);

  useEffect(() => {
    const id = setInterval(() => setBytes(LessonCache.cachedBytes()), 5000);
    return () => clearInterval(id);                                       // stop polling on unmount
  }, []);

  const onClear = useCallback(async () => {
    setClearing(true);
    try {
      await LessonCache.clear();                                          // file I/O on a native thread
      setBytes(LessonCache.cachedBytes());
    } finally {
      setClearing(false);
    }
  }, []);

  return (
    <View>
      <Text>Downloaded lessons: {(bytes / 1e6).toFixed(1)} MB</Text>
      <Button title={clearing ? 'Clearing…' : 'Clear downloads'} onPress={onClear} disabled={clearing} />
    </View>
  );
}
```

What happens internally:

* The file name must start with `Native` and the interface must be named `Spec` for Codegen to find it.
* `getEnforcing` throws immediately if the native module isn't registered — a clear failure instead of a crash later.
* The initial `useState` call runs `cachedBytes()` synchronously during the first render, so the screen never flashes "0 MB".
* The interval is cleared in the `useEffect` cleanup; without it, the timer would keep calling into native code after the screen closes and keep the component's closure alive in the JS heap.

---

## 16. FinTech Example

### A PayFlow SDK That Keeps Secrets Native

PayFlow's React Native SDK is a TurboModule over its native SDKs. JavaScript starts checkout and receives a typed result; card entry, UPI intents and request signing happen natively.

```ts
import type { TurboModule } from 'react-native';
import { TurboModuleRegistry } from 'react-native';

export interface Spec extends TurboModule {
  /** Presents PayFlow's native card or UPI screen; card data never reaches JavaScript. */
  startCheckout(orderToken: string, idempotencyKey: string): Promise<{ status: string; paymentId: string | null }>;
}

export default TurboModuleRegistry.getEnforcing<Spec>('PayFlowCheckout');
```

```ts
import PayFlow from './NativePayFlow';

export type CheckoutResult =
  | { kind: 'pending'; paymentId: string }      // the server confirms the final status
  | { kind: 'cancelled' }
  | { kind: 'failed'; code: string };

/** One idempotency key per checkout attempt, reused if the same attempt is retried. */
export async function payForCourse(orderToken: string, attemptKey: string): Promise<CheckoutResult> {
  try {
    const r = await PayFlow.startCheckout(orderToken, attemptKey);
    if (r.status === 'pending' && r.paymentId) return { kind: 'pending', paymentId: r.paymentId };
    if (r.status === 'cancelled') return { kind: 'cancelled' };
    return { kind: 'failed', code: 'UNKNOWN_STATUS' };
  } catch (e: unknown) {
    const code = typeof e === 'object' && e !== null && 'code' in e ? String((e as { code: unknown }).code) : 'NATIVE_ERROR';
    return { kind: 'failed', code };
  }
}
```

* The order amount lives inside a server-created `orderToken`, so JavaScript can't change it.
* The **idempotency key** identifies the attempt: if the user double-taps or the app retries after a timeout, the server recognizes the same key and doesn't charge twice ([Reliability](../../08-system-design/reliability/README.md)).
* The discriminated union forces callers to handle every outcome; `pending` means "ask your server", never "paid".
* Native rejections carry a `code` (from `promise.reject(code, …)`), which the SDK maps to stable error codes merchants can handle.

---

## 17. EdTech Example

EduVerse's React Native performance rules:

| Rule | Why |
| ---- | --- |
| Lists: `FlatList` (or FlashList) with `keyExtractor` and `getItemLayout` | Virtualized rendering; no measuring for fixed-height rows |
| `memo` rows and `useCallback` handlers | Unchanged rows skip re-rendering |
| Keep state close to where it's used | Root-level state re-renders the whole app |
| Run animations on the UI thread (Reanimated, native driver) | They stay smooth when the JS thread is busy |
| Heavy work (parsing, crypto, image processing) in native modules | Frees the JS thread |
| Synchronous TurboModule methods only for cheap reads | Sync calls block the JS thread |
| Clean up every listener, timer and subscription | Prevents leaks in both heaps |
| OTA for JS-only content fixes, staged and monitored | Fast rollback without store review delays |
| Profile release builds on a mid-range Android device | Debug builds and simulators mislead |

---

## 18. AI Example

### Streaming Tutor Answers Without Flooding the JS Thread

EduVerse's tutor streams tokens from a server over a WebSocket. Updating state on every token re-renders dozens of times per second; batching per frame keeps the JS thread free.

```tsx
import { useEffect, useRef, useState } from 'react';
import { Text } from 'react-native';

/** Streams tutor tokens over a WebSocket and batches UI updates to one per frame. */
export function TutorAnswer({ url, question }: { url: string; question: string }) {
  const [answer, setAnswer] = useState('');
  const pending = useRef('');

  useEffect(() => {
    const ws = new WebSocket(url);
    let frame: number | null = null;
    ws.onopen = () => ws.send(JSON.stringify({ question }));
    ws.onmessage = (e) => {
      pending.current += String(e.data);
      if (frame === null) {
        frame = requestAnimationFrame(() => {        // many tokens → one render per frame
          frame = null;
          const chunk = pending.current;
          pending.current = '';
          setAnswer((a) => a + chunk);
        });
      }
    };
    return () => {                                    // leaving the screen stops the stream
      if (frame !== null) cancelAnimationFrame(frame);
      ws.close();
    };
  }, [url, question]);

  return <Text>{answer}</Text>;
}
```

* Tokens accumulate in a ref (no re-render), and `requestAnimationFrame` flushes them at most once per frame.
* The cleanup closes the socket and cancels any pending frame, so a student who leaves mid-answer doesn't keep the stream and its closures alive.
* On-device models belong in native code (a TurboModule wrapping a native runtime), streaming tokens back with the same batching on the JS side.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing a React Native payments SDK, you would keep card entry and keys in native code and expose a small, typed promise-based API. |
| **Razorpay** | If designing checkout for React Native merchants, you would publish a TurboModule with a typed spec so mismatches fail at build time. |
| **Juspay** | If designing a payments SDK used from many frameworks, you would share one native core and generate thin bindings for each framework. |
| **Cashfree** | If designing an SDK for apps on mixed React Native versions, you would test against the New Architecture and publish a compatibility matrix. |
| **Physics Wallah** | If designing a lesson app in React Native, you would virtualize long lists and run video and downloads in native modules. |
| **Teachmint** | If designing for mid-range Android phones, you would profile release builds and keep JS-thread work per interaction small. |

---

## 20. Architecture Insight

A Staff Engineer treats React Native as **two runtimes with a typed boundary**, and places each piece of work on the right side.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Logic location | JavaScript — shared, OTA-updatable | Native — fast, secure, platform APIs |
| Native calls | Synchronous — simple code, blocks the JS thread | Asynchronous — non-blocking, more states |
| Contracts | Untyped modules — quick | Codegen specs — compile-time safety |
| Updates | OTA bundles — fast fixes | Store releases — required for native changes |
| UI | Pure JS components | Native components via Fabric — native performance and fidelity |

How experienced teams apply this:

* **Keep the JS thread's work per interaction small**: scoped state, memoization, virtualization.
* **Put security-sensitive and heavy work natively**, behind typed TurboModule specs.
* **Version the boundary**: a spec change is a native change; OTA bundles declare which runtime version they need.
* **Upgrade React Native regularly**: falling many versions behind makes the New Architecture migration of dependencies painful.
* **Monitor both heaps and both threads**: JS errors, JS-thread long tasks, native crashes, ANRs and hangs. See [Observability](../../08-system-design/observability/README.md).

Experienced engineers ask:

> "Does this need to run in JavaScript at all — and if it crosses the boundary, does it need an answer right now?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's React Native SDK must sign every API request with a device-bound private key, so the server can detect requests replayed from other devices.

**Should the team:**

* **Option A** — Generate and store the key in JavaScript (with a JS crypto library and encrypted storage), signing requests in JS?
* **Option B** — Expose a TurboModule that generates the key in the Android Keystore or iOS Secure Enclave and returns only signatures to JavaScript?

<!-- diagram: diagrams/13-signing-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow RN SDK must<br/>sign each request"] --> A
    Start --> B
    subgraph A["Option A — sign in JS"]
        A1["private key in JS<br/>memory and storage"] --> A2["key extractable ·<br/>slow crypto in JS"]
    end
    subgraph B["Option B — TurboModule"]
        B1["key in Keystore /<br/>Secure Enclave"] --> B2["never leaves hardware ·<br/>JS gets a signature"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A keeps everything in one language and could be updated over the air, but the private key exists in JS memory and in app storage. Anyone with a rooted device or a debugger can extract it, which defeats the purpose of a device-bound key. JS crypto is also slower and blocks the JS thread during signing.

Option B generates the key inside hardware-backed storage, where it's marked non-exportable. JavaScript sends the bytes to sign and gets a signature back through an asynchronous TurboModule method; signing runs on a native thread. The spec is typed with Codegen, and the cost is native code on two platforms — which PayFlow's native SDKs already have.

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

* React Native renders real native views from React components; app logic runs in Hermes on the JS thread.
* The old bridge exchanged batched, asynchronous JSON messages; it was slow for large data and never synchronous.
* JSI lets JavaScript call C++ host objects directly; TurboModules (lazy, typed native APIs) and Fabric (the C++ renderer) are built on it.
* Codegen turns a typed TypeScript spec into native interfaces, so mismatches fail at build time.
* Fabric renders in three phases: render (JS), commit (Yoga layout), mount (minimal view mutations on the UI thread).
* Memory is split between the Hermes heap and native heaps; listeners and references across the boundary must be cleaned up.
* Keep JS work per interaction small, keep sync native calls cheap, and keep secrets and heavy work native.

**Next chapters:** [Kotlin Multiplatform](../kotlin-multiplatform/README.md) · [Rendering](../rendering/README.md) · [SDK Engineering](../sdk-engineering/README.md)

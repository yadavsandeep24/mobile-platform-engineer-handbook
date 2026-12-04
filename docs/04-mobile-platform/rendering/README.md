# Rendering

> **Volume 4 – Mobile Platform**
>
> *"A smooth app is one that finishes every frame before the display asks for it."*

---

## 1. Introduction

EduVerse's quiz feed is a scrolling list of cards: a question, an image, a countdown timer and four answer buttons. On the team's test phones it scrolls smoothly.

Then the app reaches students with new 120 Hz phones, and reviews start mentioning "laggy scrolling".

Nothing changed in the code. What changed is the **frame budget**:

* A 60 Hz display shows a new image every 16.7 ms. The feed's work for each frame took about 10 ms, so it always finished in time.
* A 120 Hz display shows a new image every 8.3 ms. The same 10 ms of work now misses the deadline on many frames.
* When a frame misses its deadline, the display shows the previous image again. The student sees the list stop for a moment and then jump: a **hitch**, also called **jank**.

To fix it, the team has to understand **rendering**: how a change in app state becomes pixels on glass — vsync, buffers, the UI thread, the GPU, layers and the system compositor — and where the time goes in each frame.

This chapter explains the rendering pipeline that Android, iOS, Flutter and React Native share, how each platform implements it, how to measure smoothness, and how to keep frames within budget.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    F["EduVerse quiz feed<br/>images · timers · cards"] --> S["60 Hz phone<br/>16.7 ms per frame · smooth"]
    F --> T["120 Hz phone<br/>8.3 ms per frame"]
    T --> J["same work no longer fits<br/>visible stutter"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain refresh rate, vsync and the frame budget at 60, 90 and 120 Hz.
* Explain double and triple buffering and why they exist.
* Trace a frame through input, layout, drawing, GPU rendering and composition.
* Describe Android's and iOS's rendering architectures.
* Explain layers, compositing, offscreen rendering and overdraw.
* Measure jank with frame durations, missed vsyncs, percentiles and hitch ratios.
* Design lists and animations that stay within budget.

---

## 2. Why Is Rendering Designed This Way?

### Displays Refresh at Fixed Intervals

A phone display redraws its whole image many times per second — its **refresh rate**. Each redraw scans the image out of a block of memory called a **frame buffer**. The moment a new scan begins is signalled by **vsync** (vertical synchronization), a name inherited from CRT televisions, whose electron beam returned to the top of the screen between frames.

### The Problem: Tearing

If the app draws into the same buffer the display is reading, the display can show the top half of one frame and the bottom half of the next — **tearing**.

<!-- diagram: diagrams/03-tearing.mmd -->
```mermaid
flowchart TB
    S["single buffer<br/>app draws while display reads"] --> T["tearing: top half old,<br/>bottom half new"]
    D["double buffering<br/>draw into back buffer"] --> W["swap at vsync"]
    W --> C["display always shows<br/>a complete frame"]
```

The fix is **double buffering**: the app draws into a back buffer while the display reads the front buffer, and the two swap only at vsync. **Triple buffering** adds a third buffer so the app can start the next frame even while one finished frame is waiting to be shown.

### Mobile Rendering Grew Up in Steps

* **Software rendering:** early Android drew views with the CPU.
* **GPU acceleration:** Android 3.0 (2011) added hardware-accelerated 2D drawing, on by default from Android 4.0.
* **Project Butter:** Android 4.1 (2012) aligned all rendering work to vsync with the **Choreographer** and added triple buffering — the biggest smoothness improvement in Android's history.
* **RenderThread:** Android 5.0 (2014) moved GPU command submission off the UI thread.
* **Core Animation:** iOS was built from the start around a layer tree rendered by a separate **render server** process, so animations kept running smoothly even when apps were busy.
* **High refresh rates:** 90 Hz and 120 Hz displays (Apple calls theirs ProMotion) halved the time available for each frame, and **variable refresh rates** let the display slow down when nothing moves, to save power.

---

## 3. Problem Statement

> **How can an app produce a new, complete image before every display refresh — every 8.3 ms on a 120 Hz phone — while doing real work like binding data, decoding images and running animations?**

### EduVerse

The quiz feed scrolls with images and live countdowns. Video lessons play inside cards. The AI tutor streams text that grows token by token.

### PayFlow

The payment success animation must be smooth on low-end phones. The card entry screen must never appear in screenshots or screen recordings.

### Engineering Challenge

| Application     | Rendering challenge | Technique |
| --------------- | ------------------- | --------- |
| Messaging App | Long lists with images | Virtualization, async image decode |
| Video Streaming | Video plus UI overlays | Hardware overlay surfaces |
| FinTech App | Secure screens, smooth confirmations | Secure surfaces, UI-thread animations |
| EdTech App | Animated cards in a scrolling feed | Layers for animated parts, low overdraw |
| AI Assistant | Text that grows every few milliseconds | Batched updates, incremental layout |

Engineers must decide:

* What work happens on the UI thread in each frame, and how much?
* Which parts of the screen deserve their own layers?
* Which visual effects are worth their GPU cost?
* How is smoothness measured in the lab and in production?

---

## 4. Internal Working

### Vsync and the Frame Budget

<!-- diagram: diagrams/02-vsync.mmd -->
```mermaid
flowchart TB
    D["display refreshes<br/>every 8.3 ms at 120 Hz"] --> V["vsync signal"]
    V --> A["app starts frame N"]
    A -->|"ready before next vsync"| OK["shown on time"]
    A -->|"late"| L["previous frame shown again<br/>user sees a hitch"]
```

| Refresh rate | Frame budget |
| -----------: | -----------: |
| 60 Hz | 16.7 ms |
| 90 Hz | 11.1 ms |
| 120 Hz | 8.3 ms |

The budget is 1000 ms ÷ refresh rate. When a frame isn't ready at vsync, nothing new is shown for that refresh: the user sees the previous frame for 16.7 ms (at 60 Hz) or longer. A frame that takes 2.5 budgets hides 2 refreshes.

> **Clarification:** The budget is shared by everything the frame needs on the critical path — input handling, your code, layout, drawing and GPU work. On real devices, aim to use well under the full budget, because the OS, other apps and thermal limits take their share.

### The Frame Pipeline

Every platform follows the same shape:

<!-- diagram: diagrams/04-pipeline.mmd -->
```mermaid
flowchart TB
    I["input · animations"] --> L["measure · layout"]
    L --> R["record draw commands<br/>UI thread"]
    R --> G["GPU rendering<br/>RenderThread · render server"]
    G --> C["system compositor<br/>SurfaceFlinger · Core Animation"]
    C --> P["pixels on the display"]
```

**1. Input and animation:** touch events are processed; animations advance to the frame's target time.

**2. Measure and layout:** sizes and positions are computed for anything that changed.

**3. Record drawing:** the UI toolkit records **draw commands** ("draw this text here, this image there") into a **display list** or layer tree. Recording is cheap compared with actually drawing pixels.

**4. GPU rendering:** a separate thread or process turns the commands into GPU work and renders into a buffer.

**5. Composition:** the system **compositor** combines the buffers of every visible window — your app, the status bar, the keyboard — into the final image.

**6. Display:** at a vsync, the composed image is scanned out.

The stages are **pipelined**: while the GPU renders frame N, the UI thread can work on frame N + 1. That raises throughput but adds latency: a touch typically appears on screen two or three refreshes after the frame that processed it.

### Android's Rendering Path

<!-- diagram: diagrams/05-android-stack.mmd -->
```mermaid
flowchart TB
    CH["Choreographer · vsync"] --> UI["UI thread<br/>measure · layout · draw → RenderNodes"]
    UI -->|"sync"| RT["RenderThread<br/>Skia · Vulkan / GL"]
    RT -->|"queue buffer"| BQ["BufferQueue"]
    BQ --> SF["SurfaceFlinger + HWC<br/>composite all windows"]
```

| Component | Runs in | Job |
| --------- | ------- | --- |
| **Choreographer** | App, UI thread | Receives vsync; runs input, animation and traversal (measure, layout, draw) callbacks in order |
| **UI thread** | App | Measures and lays out views or composables; records draw operations into **RenderNodes** (display lists) |
| **RenderThread** | App | Takes the synced display lists and issues GPU commands with Skia over Vulkan or OpenGL ES |
| **BufferQueue** | Shared | Passes finished buffers from the app to the compositor |
| **SurfaceFlinger** | System process | Composites all window surfaces, with help from the **Hardware Composer (HWC)**, which can combine layers in display hardware without the GPU |

* The **sync** step copies changed display lists to the RenderThread. After that, the UI thread is free to start the next frame.
* Jetpack Compose and Views share this path: Compose's layout and drawing phases produce the same kind of RenderNodes.
* Flutter replaces the UI thread's View work with its own pipeline and draws with Impeller into a surface, which SurfaceFlinger composites like any other ([Flutter](../flutter/README.md#4-internal-working)).

### iOS's Rendering Path

<!-- diagram: diagrams/06-ios-stack.mmd -->
```mermaid
flowchart TB
    RL["main run loop"] --> CT["layout · display<br/>update CALayer tree"]
    CT -->|"commit transaction"| RS["render server<br/>separate process"]
    RS --> GPU["GPU renders layers<br/>Metal"]
    GPU --> DSP["display at next vsync"]
```

* UIKit and SwiftUI views are backed by **CALayer** objects: a tree of rectangles with contents, transforms, opacity and effects.
* At the end of each run loop iteration, Core Animation **commits** a transaction: the changed layer properties are sent to the **render server**, a system process.
* The render server renders the layer tree with the GPU (Metal) and composites it with other apps' content.
* Because the render server owns animations, a `UIView.animate` or Core Animation animation keeps running smoothly even if the app's main thread is briefly busy — but anything that needs the main thread (new content, layout, gesture handling) still stalls.

> **Note:** On iPhones with ProMotion, apps must add `CADisableMinimumFrameDurationOnPhone` to Info.plist to run custom animations above 60 Hz. System scrolling and animations get high refresh rates automatically.

### Layers and Compositing

When part of the screen is drawn into its own **layer** (a texture on the GPU), the compositor can move, fade, scale or clip it every frame without re-recording or re-rendering its content.

<!-- diagram: diagrams/07-layer-compositing.mmd -->
```mermaid
flowchart TB
    A["card content<br/>drawn once into a layer"] --> C["compositor"]
    B["header layer"] --> C
    T["timer layer<br/>redrawn each second"] --> C
    C --> F["frame: move · fade · clip<br/>without re-recording"]
```

* **Scrolling** is cheap when content is in layers: the compositor only changes positions.
* **Animating transform and opacity** is cheap; animating size or text changes requires layout and redrawing.
* Too many layers cost GPU memory and composition time, so layers are a tool for parts that change independently, not for everything.

### Offscreen Rendering

Some effects can't be drawn in one pass. The GPU must first render the content into a separate **offscreen buffer**, apply the effect, then composite the result.

<!-- diagram: diagrams/08-offscreen.mmd -->
```mermaid
flowchart TB
    E["effect: mask · shadow without path<br/>group opacity · blur"] --> O["render subtree into<br/>offscreen buffer"]
    O --> A["apply the effect"]
    A --> M["composite back<br/>into the frame"]
    M --> X["extra GPU passes<br/>and memory per frame"]
```

| Effect | Why it may go offscreen | Cheaper alternative |
| ------ | ----------------------- | ------------------- |
| Shadow without a path (iOS) | The GPU must render the shape to find its outline | Set `shadowPath` |
| Masks and clips with anti-aliasing | Content rendered then masked | Pre-rounded images, simple rectangular clips |
| Group opacity on a subtree | Children must be combined before fading | Fade individual leaves, or use a layer only during the animation |
| Blur and backdrop filters | Reads what's behind, then blurs | Use sparingly; static pre-blurred assets |

### Overdraw

**Overdraw** is painting the same pixel several times in one frame. Each layer of opaque background under the visible content costs GPU **fill rate** — work proportional to the number of pixels painted.

<!-- diagram: diagrams/09-overdraw.mmd -->
```mermaid
flowchart TB
    W["window background"] --> L["list background"]
    L --> C["card background"]
    C --> T["text"]
    T --> X["pixel under the text<br/>painted 4 times"]
```

Android's **Debug GPU overdraw** developer option colours pixels by how many times they were drawn. Removing redundant backgrounds (window, container and card all painting white) is often the cheapest GPU win.

### Lists: Virtualization and Recycling

A list of 10,000 quiz items can't create 10,000 rows. Every mobile list component **virtualizes**: it creates only the rows near the viewport, and **recycles** rows that scroll off for rows scrolling on.

<!-- diagram: diagrams/10-recycling.mmd -->
```mermaid
flowchart TB
    D["10,000 quiz items in data"] --> V["about 8 rows visible"]
    V --> OFF["row scrolls off top"]
    OFF --> POOL["view pool"]
    POOL --> ON["rebound to the item<br/>scrolling on at the bottom"]
    ON --> V
```

| Platform | Component | Reuse mechanism |
| -------- | --------- | --------------- |
| Android Views | `RecyclerView` | `ViewHolder` pool; `DiffUtil` for minimal updates |
| Jetpack Compose | `LazyColumn` | Composes visible items; reuses layout nodes; `key` keeps identity |
| iOS UIKit | `UICollectionView` / `UITableView` | `dequeueReusableCell`; diffable data sources |
| SwiftUI | `List`, `LazyVStack` | Creates rows lazily |
| Flutter | `ListView.builder` | Builds visible items only |
| React Native | `FlatList`, FlashList | Windowed rendering; FlashList recycles views |

The per-frame cost of scrolling is then the cost of **binding** the one or two rows that appear, not the size of the list.

### Matching Frame Rate to Content

Displays with variable refresh rates can run at 120 Hz while something moves and drop much lower when nothing does, saving power.

<!-- diagram: diagrams/12-frame-rate.mmd -->
```mermaid
flowchart TB
    C["content on screen"] --> S{"what is moving?"}
    S -->|"scrolling · gestures"| H["request 120 Hz"]
    S -->|"30 fps video"| V["request 30 or 60 Hz"]
    S -->|"nothing"| L["let the display drop<br/>to its lowest rate"]
```

Apps can hint what they need: Android's `Surface.setFrameRate()` (for example, 30 Hz for a 30 fps video surface) and iOS's `CADisplayLink.preferredFrameRateRange` or `UIView` animation frame rate ranges.

---

## 5. Frame and Buffer Representation

### What a Frame Is Made Of

| Structure | Where | Contents |
| --------- | ----- | -------- |
| View / composable / widget tree | App, CPU | The UI's structure and state |
| Display list (RenderNode) / layer tree | App, CPU → GPU | Recorded draw commands and layer properties |
| Textures | GPU memory | Images, glyph atlases, layer contents |
| Window buffer | Shared graphics memory | The app's rendered pixels for one frame |
| Composed frame | Display memory | All windows combined |

### Buffer Memory

A full-screen buffer holds 4 bytes per pixel (red, green, blue, alpha).

| Screen | One buffer | Three buffers |
| ------ | ---------: | ------------: |
| 1080 × 2400 | 1080 × 2400 × 4 ≈ 10.4 MB | ≈ 31.1 MB |

These buffers live in graphics memory, which counts toward the app's footprint on iOS and the device's memory pressure on Android. Every extra full-screen layer or offscreen buffer adds roughly another 10 MB at this resolution.

### Runtime Caveats

* **JVM / ART:** a `Bitmap`'s pixels live in native memory (Android 8+), and uploading them to a GPU texture takes time on the RenderThread the first time they're drawn.
* **Swift / ARC:** a `UIImage` is decoded lazily, often on the main thread at first display — decode ahead of time with `prepareForDisplay` or `preparingThumbnail(of:)` to avoid hitches.
* **Dart VM:** Flutter's picture recording happens in Dart on the UI task runner; rasterization happens on the raster thread in C++. Both have to fit the budget ([Flutter](../flutter/README.md)).

---

## 6. Step-by-Step Execution

Priya scrolls EduVerse's quiz feed on a 120 Hz Android phone. Here is one frame, with an 8.3 ms budget.

<!-- diagram: diagrams/11-worked-frame.mmd -->
```mermaid
flowchart TB
    V["vsync t=0"] --> IN["input: finger moved 14 px"]
    IN --> BIND["RecyclerView binds 1 new row"]
    BIND --> LAY["layout + draw record<br/>UI thread · 3.1 ms"]
    LAY --> RT["RenderThread GPU work · 4.2 ms"]
    RT --> SF["composited at next vsync<br/>shown at t≈16.7 ms"]
```

**Step 1 — Vsync (t = 0):** The display signals vsync. The Choreographer on the UI thread wakes up and runs its callbacks in order: input, animation, then traversal.

**Step 2 — Input:** Her finger has moved 14 px since the last frame. `RecyclerView` scrolls its children by 14 px. One new row's top edge enters the viewport.

**Step 3 — Bind:** `RecyclerView` takes a recycled `ViewHolder` from its pool and calls `onBindViewHolder` for the new quiz card: set the question text, request the image from the image loader (already decoded in memory, prefetched off the main thread), start the countdown.

**Step 4 — Layout and record:** Only the new row needs measuring and layout; the moved rows just change position. The UI thread records the new row's draw operations into its RenderNode. Total UI-thread time: about 3.1 ms.

**Step 5 — Sync:** The changed RenderNodes are synced to the RenderThread. The UI thread is now free.

**Step 6 — GPU rendering:** The RenderThread replays the display lists with Skia over Vulkan, uploads the new card's image texture, and renders into the next buffer: about 4.2 ms. It queues the buffer in the BufferQueue at t ≈ 7.3 ms — before the next vsync at 8.3 ms. The frame made its budget.

**Step 7 — Composition:** At the next vsync (t ≈ 8.3 ms), SurfaceFlinger takes the newest buffer and composites it with the status bar and navigation bar, using the Hardware Composer where it can.

**Step 8 — Display:** The composed frame is scanned out on the following refresh, around t ≈ 16.7 ms. From vsync to pixels took two refreshes, but a new frame still arrived every 8.3 ms — which is what smoothness means.

**The bad frame:** On another frame, a card's image wasn't prefetched. `onBindViewHolder` decoded a 2 MB JPEG on the UI thread: 18 ms. The frame took about 25 ms, three refresh intervals, so two refreshes showed the old frame. That's the hitch students noticed.

---

## 7. Time Complexity

| Work per frame | Cost | Why |
| -------------- | ---: | --- |
| Scrolling a virtualized list | O(rows entering the viewport) | Only new rows are bound and laid out; others move |
| Re-laying out a subtree | O(nodes in the subtree) | Each changed node is measured and placed |
| Recording draw commands | O(views that changed) | Unchanged RenderNodes and layers are reused |
| GPU rendering | O(pixels painted) — fill rate | Overdraw multiplies this |
| Offscreen effect | O(pixels of the effect area) × extra passes | Render, apply, composite |
| Composition | O(layers × their area) | Layers the HWC can't handle fall back to the GPU |
| Non-virtualized list | O(all items) | Every row exists and may lay out |

**Best case:** a scroll frame binds nothing new; the compositor moves existing content. Both threads finish in a few milliseconds.

**Worst case:** a frame binds rows with synchronous image decoding, deep nested layouts that measure children twice, full-screen blurs and stacked opaque backgrounds. CPU and GPU both exceed the budget.

### Measuring Smoothness

| Metric | Definition | Typical use |
| ------ | ---------- | ----------- |
| Janky (slow) frame | Frame duration > one refresh interval | Lab tests, `FrameMetrics`, JankStats |
| Missed vsyncs | Σ (⌈duration ÷ interval⌉ − 1) | How many refreshes showed stale content |
| Frozen frame | Frame duration > 700 ms | Android vitals, Firebase Performance |
| Frame time percentiles | p50 / p90 / p99 of durations | Regression dashboards |
| Hitch time ratio | Hitch milliseconds per second of scrolling | Apple's metric; under about 5 ms/s is good, over 10 ms/s is critical (approximate guidance) |

The [Kotlin example](#10-kotlin-example) computes these from a real-looking frame trace.

---

## 8. Space Complexity

| Item | Memory | Grows with |
| ---- | -----: | ---------- |
| Window buffers | screen width × height × 4 × buffer count | Resolution |
| Layers | width × height × 4 each | Number and size of layers |
| Offscreen buffers | effect area × 4 | Effects active this frame |
| Textures for images | decoded width × height × 4 | Images on screen; decode at display size |
| Display lists | O(draw operations) | View count |
| List rows | O(visible rows + pool) | Viewport size, not data size |

GPU memory is limited and shared with the system. Too many layers or full-resolution textures cause memory pressure, which on iOS can terminate the app ([iOS](../ios/README.md#8-memory-budgets)).

---

## 9. Advantages and Risks

**Advantages of the modern pipeline:**

* Vsync and buffering eliminate tearing.
* Separate GPU threads and system compositors keep animations and scrolling smooth even when app code is briefly busy.
* Layers make scrolling, fading and moving content cheap.
* Variable refresh rates give smoothness when moving and save power when still.

**Risks:**

* **Main-thread work** — I/O, decoding and heavy binding push frames past the budget.
* **Deep layouts** — nested layouts that measure children multiple times.
* **Overdraw** — stacked opaque backgrounds waste fill rate.
* **Offscreen effects** — masks, shadows without paths, blurs and group opacity.
* **Texture uploads** — first-time image uploads on the render thread.
* **Measuring the wrong thing** — averages hide hitches; debug builds and emulators mislead.
* **Thermal throttling** — sustained load lowers CPU and GPU clocks, so frames that fit when cool miss when hot.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Turning a frame trace into smoothness metrics: janky frames, missed vsyncs and percentiles, at two refresh rates.

```kotlin
import kotlin.math.ceil

/** Summary of one scroll session's frames against a refresh rate. */
data class FrameReport(val frames: Int, val janky: Int, val missedVsyncs: Int, val p50: Double, val p90: Double, val worst: Double)

/** Nearest-rank percentile of an already sorted list. */
fun percentile(sorted: List<Double>, p: Double): Double = sorted[(ceil(p / 100 * sorted.size).toInt() - 1).coerceAtLeast(0)]

/**
 * A frame is janky if it took longer than one refresh interval.
 * A frame of duration d occupies ceil(d / budget) intervals, so it hides ceil(d / budget) − 1 vsyncs.
 */
fun analyze(frameMs: List<Double>, refreshHz: Int): FrameReport {
    val budget = 1000.0 / refreshHz
    val missed = frameMs.sumOf { (ceil(it / budget).toInt() - 1).coerceAtLeast(0) }
    val sorted = frameMs.sorted()
    return FrameReport(
        frames = frameMs.size,
        janky = frameMs.count { it > budget },
        missedVsyncs = missed,
        p50 = percentile(sorted, 50.0),
        p90 = percentile(sorted, 90.0),
        worst = sorted.last(),
    )
}

fun main() {
    // Frame durations (ms) recorded while scrolling EduVerse's quiz feed.
    val frames = listOf(6.0, 7.5, 7.0, 9.5, 6.5, 24.0, 7.0, 8.0, 7.5, 41.0, 6.0, 7.0)
    for (hz in listOf(60, 120)) println("$hz Hz: ${analyze(frames, hz)}")
}
```

Output:

```
60 Hz: FrameReport(frames=12, janky=2, missedVsyncs=3, p50=7.0, p90=24.0, worst=41.0)
120 Hz: FrameReport(frames=12, janky=3, missedVsyncs=7, p50=7.0, p90=24.0, worst=41.0)
```

What happens internally:

* At 60 Hz (16.7 ms), only the 24 ms and 41 ms frames are janky. They occupy 2 and 3 intervals, hiding 1 + 2 = 3 refreshes.
* At 120 Hz (8.3 ms), the 9.5 ms frame also misses. The 24 ms frame now hides 2 refreshes and the 41 ms frame hides 4: 1 + 2 + 4 = 7. The same trace looks more than twice as bad.
* The median (7 ms) looks healthy at both rates. Percentiles and missed-vsync counts reveal what averages hide, which is why dashboards track p90 and p99 rather than means.

---

## 11. Dart Example

Apple's **hitch time ratio** for the same trace: milliseconds of lateness per second of scrolling.

```dart
/// iOS-style hitch time ratio: milliseconds of lateness per second of scrolling.
/// A frame's hitch time is how far it ran past its deadline, rounded up to whole intervals.
double hitchRatio(List<double> frameMs, int refreshHz) {
  final interval = 1000 / refreshHz;
  var hitchMs = 0.0;
  var totalMs = 0.0;
  for (final d in frameMs) {
    final intervals = (d / interval).ceil();          // vsyncs this frame occupied
    hitchMs += (intervals - 1) * interval;            // time beyond its own interval
    totalMs += intervals * interval;
  }
  return hitchMs / (totalMs / 1000);                  // ms of hitch per second
}

void main() {
  const frames = [6.0, 7.5, 7.0, 9.5, 6.5, 24.0, 7.0, 8.0, 7.5, 41.0, 6.0, 7.0];
  for (final hz in [60, 120]) {
    print('$hz Hz: ${hitchRatio(frames, hz).toStringAsFixed(1)} ms/s');
  }
}
```

Output:

```
60 Hz: 200.0 ms/s
120 Hz: 368.4 ms/s
```

* At 60 Hz, 3 missed intervals × 16.7 ms = 50 ms of hitch over 15 intervals (250 ms) of scrolling: 50 ÷ 0.25 s = 200 ms/s.
* At 120 Hz, 7 × 8.3 ≈ 58.3 ms of hitch over 19 intervals (≈ 158.3 ms): ≈ 368.4 ms/s.
* This 12-frame trace was chosen to contain two bad frames, so the ratios are extreme. Real sessions have thousands of frames; a healthy scroll stays under about 5 ms/s.
* The ratio normalizes by time, so a short session with one bad hitch and a long smooth session are comparable — useful for dashboards across devices with different refresh rates.

---

## 12. Android Example

Measuring real frames with the platform's `FrameMetrics` API, and protecting a sensitive screen at the compositor level.

```kotlin
import android.app.Activity
import android.os.Handler
import android.os.HandlerThread
import android.view.FrameMetrics
import android.view.Window

/**
 * Records how long each frame of this window took, using the platform FrameMetrics API (API 24+).
 * Callbacks arrive on a background thread, so measuring never adds main-thread work.
 */
class FrameRecorder(private val onFrame: (totalMs: Double, deadlineMs: Double) -> Unit) {
    private val thread = HandlerThread("frame-metrics").apply { start() }
    private val listener = Window.OnFrameMetricsAvailableListener { _, metrics, _ ->
        val totalMs = metrics.getMetric(FrameMetrics.TOTAL_DURATION) / 1_000_000.0
        val deadlineMs = metrics.getMetric(FrameMetrics.DEADLINE) / 1_000_000.0     // API 31+: the frame's budget
        onFrame(totalMs, deadlineMs)
    }

    fun start(activity: Activity) = activity.window.addOnFrameMetricsAvailableListener(listener, Handler(thread.looper))

    fun stop(activity: Activity) {
        activity.window.removeOnFrameMetricsAvailableListener(listener)
        thread.quitSafely()
    }
}
```

What happens internally:

* After each frame, the framework reports nanosecond timings for every stage (input, animation, layout, draw, sync, GPU) to the listener on the given handler's thread.
* `TOTAL_DURATION` covers the frame from vsync to the buffer being queued; `DEADLINE` (Android 12+) is the budget that frame had, which adapts to the current refresh rate. Comparing the two counts janky frames without hard-coding 16.7 ms.
* Feeding these durations into the [Kotlin example's](#10-kotlin-example) `analyze` gives per-screen reports. Jetpack's **JankStats** library builds on the same data and adds UI-state tags ("scrolling quiz feed").
* In the lab, **Macrobenchmark** with `FrameTimingMetric` measures scroll jank on real devices in CI; **Perfetto** traces show exactly which stage overran.

---

## 13. Flutter Example

Flutter reports UI-thread (build) and raster durations per frame, and `RepaintBoundary` gives frequently changing widgets their own layer.

```dart
import 'package:flutter/scheduler.dart';
import 'package:flutter/widgets.dart';

/// Collects build (UI thread) and raster durations for every frame Flutter produces.
class FrameStats {
  final List<Duration> build = [];
  final List<Duration> raster = [];

  void start() => SchedulerBinding.instance.addTimingsCallback(_onTimings);
  void stop() => SchedulerBinding.instance.removeTimingsCallback(_onTimings);

  void _onTimings(List<FrameTiming> timings) {         // delivered in batches, roughly once a second
    for (final t in timings) {
      build.add(t.buildDuration);
      raster.add(t.rasterDuration);
    }
  }

  /// Frames where either thread exceeded the budget for [refreshHz].
  int jankyFrames(int refreshHz) {
    final budget = Duration(microseconds: 1000000 ~/ refreshHz);
    var count = 0;
    for (var i = 0; i < build.length; i++) {
      if (build[i] > budget || raster[i] > budget) count++;
    }
    return count;
  }
}

/// The quiz countdown repaints every frame; RepaintBoundary gives it its own layer
/// so the rest of the card is not repainted 120 times a second.
class QuizCard extends StatelessWidget {
  const QuizCard({super.key, required this.question, required this.countdown});
  final Widget question;
  final Widget countdown;

  @override
  Widget build(BuildContext context) => Column(
        children: [
          RepaintBoundary(child: countdown),
          question,
        ],
      );
}
```

* `FrameTiming` arrives in batches, so collecting it costs almost nothing per frame. Because Flutter's UI and raster work are pipelined, each is checked against the full budget separately.
* Without the `RepaintBoundary`, every countdown tick would repaint the whole card (and any ancestor up to the nearest boundary). With it, only the countdown's layer is re-recorded; the compositor reuses the question's layer.
* Boundaries aren't free — each layer uses GPU memory — so add them around parts that repaint at a different rate from their surroundings, and check with DevTools' "highlight repaints".

---

## 14. iOS Example

Watching frame pacing with `CADisplayLink`, and a card shadow that doesn't force an offscreen pass.

```swift
import UIKit

/// Measures frame pacing with CADisplayLink and asks for up to 120 Hz while animating.
final class FramePacer: NSObject {
    private var link: CADisplayLink?
    private var lastTimestamp: CFTimeInterval = 0
    private(set) var hitches = 0

    func start() {
        let link = CADisplayLink(target: self, selector: #selector(tick(_:)))
        link.preferredFrameRateRange = CAFrameRateRange(minimum: 60, maximum: 120, preferred: 120)
        link.add(to: .main, forMode: .common)               // .common keeps ticking while scrolling
        self.link = link
    }

    func stop() {
        link?.invalidate()                                  // the run loop retains the link until invalidated
        link = nil
    }

    @objc private func tick(_ link: CADisplayLink) {
        let expected = link.targetTimestamp - link.timestamp   // this frame's interval
        if lastTimestamp > 0, link.timestamp - lastTimestamp > expected * 1.5 {
            hitches += 1                                        // at least one frame was skipped
        }
        lastTimestamp = link.timestamp
    }
}

/// A card with a cheap shadow: an explicit shadowPath avoids an offscreen pass to find the shape.
final class QuizCardView: UIView {
    override func layoutSubviews() {
        super.layoutSubviews()
        layer.cornerRadius = 12
        layer.shadowOpacity = 0.15
        layer.shadowRadius = 8
        layer.shadowOffset = CGSize(width: 0, height: 2)
        layer.shadowPath = UIBezierPath(roundedRect: bounds, cornerRadius: 12).cgPath
    }
}
```

* `CADisplayLink` calls `tick` once per refresh on the main run loop. If the gap since the last tick is much longer than one interval, the main thread was too busy to run it — a skipped frame.
* The display link retains its target, and the run loop retains the link, so `stop()` must call `invalidate()` or the pacer leaks ([iOS](../ios/README.md#retain-cycles)).
* Without `shadowPath`, Core Animation must render the layer's content offscreen to discover its shape before drawing the shadow — every frame it moves. With a path, the shadow is drawn directly.
* For production data, MetricKit's `MXAnimationMetric` reports scroll hitch time ratios from users' devices, and Instruments' **Animation Hitches** template shows the cause in the lab.

---

## 15. React Native Example

In React Native, animations driven from JavaScript need the JS thread every frame. With `useNativeDriver: true`, the animation is handed to native code and runs on the UI thread.

```tsx
import { useEffect, useRef } from 'react';
import { Animated, Easing, StyleSheet } from 'react-native';

/** A pulsing "Payment successful" badge animated on the UI thread. */
export function SuccessBadge() {
  const scale = useRef(new Animated.Value(0.8)).current;

  useEffect(() => {
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(scale, { toValue: 1, duration: 400, easing: Easing.out(Easing.quad), useNativeDriver: true }),
        Animated.timing(scale, { toValue: 0.95, duration: 400, useNativeDriver: true }),
      ]),
      { iterations: 3 },
    );
    loop.start();
    return () => loop.stop();                       // stop the animation if the screen closes early
  }, [scale]);

  return <Animated.View style={[styles.badge, { transform: [{ scale }] }]} />;
}

const styles = StyleSheet.create({
  badge: { width: 96, height: 96, borderRadius: 48, backgroundColor: '#1a7f37' },
});
```

* The whole animation description is serialized to native code once at `start()`; afterwards, each frame's value is computed on the UI thread, so the badge keeps pulsing even if the JS thread is busy confirming the payment.
* The native driver supports non-layout properties — `transform` and `opacity` — which the compositor can apply without layout. Animating `width` would need layout every frame and can't use it.
* The cleanup stops the loop if the screen unmounts mid-animation. Libraries such as Reanimated extend the same idea to gesture-driven animations ([React Native](../react-native/README.md)).

---

## 16. FinTech Example

### Smooth Confirmations, Secure Surfaces

**Smooth on low-end phones:** PayFlow's payment success screen is the moment users trust the app — or don't. Its animation uses only transform and opacity, runs on the UI thread or render server, and is preloaded (images decoded, layout done) before the result arrives, so the first frame doesn't hitch.

**Secure at the compositor:** card entry must never appear in screenshots, screen recordings or casting.

```kotlin
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity

/** PayFlow's card screen: its surface is excluded from screenshots, recordings and non-secure displays. */
class CardEntryActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
        // setContent { CardForm() } …
    }
}
```

* `FLAG_SECURE` marks the window's surface as secure. SurfaceFlinger then excludes it from screenshots and screen recordings, shows it blank in the Recents thumbnail, and won't display it on non-secure external displays.
* Because the protection happens at composition, it covers every rendering technology in the window — Views, Compose, Flutter or React Native content alike.
* iOS has no direct equivalent for screenshots; apps mask sensitive content when the scene becomes inactive ([iOS §16](../ios/README.md#16-fintech-example)) and can detect screen capture with `UIScreen.isCaptured` (or the scene's `traitCollection.sceneCaptureState` on recent iOS versions).

---

## 17. EdTech Example

### Video in the Feed

EduVerse plays short lesson previews inside feed cards. The surface type matters:

| Android surface | How it's composited | Trade-off |
| --------------- | ------------------- | --------- |
| `SurfaceView` | A separate surface that SurfaceFlinger (often the hardware composer) combines directly | Most efficient for video and power; historically harder to animate and clip |
| `TextureView` | Rendered into a GPU texture inside the app's own window | Behaves like a normal view (alpha, transforms), but costs an extra GPU copy per frame |

* Modern guidance favours `SurfaceView` for video (Media3's `PlayerView` uses it by default); recent Android versions made it animate and clip correctly in scrolling layouts.
* On iOS, `AVPlayerLayer` hands video frames to Core Animation, which can composite them efficiently.
* Only one preview plays at a time; others show a poster image. Decoders are a limited hardware resource, and ten simultaneous videos would drop frames everywhere ([Video Streaming](../../08-system-design/video-streaming/README.md)).
* Video surfaces request a frame rate matching the content (for example, 30 Hz), so the display isn't forced to 120 Hz for a 30 fps clip.

---

## 18. AI Example

### Rendering Text That Grows

The AI tutor's answer grows token by token, often 20–50 tokens per second. Naively, each token triggers:

* A state update and a re-render of the whole answer.
* Re-layout of the entire text: line breaking costs time proportional to the text length, so a long answer re-laid out on every token makes each frame slower than the last.

Better approaches:

* **Batch tokens per frame** — append everything that arrived since the last vsync in one update ([React Native §18](../react-native/README.md#18-ai-example), [Flutter §18](../flutter/README.md#18-ai-example)).
* **Split the answer into paragraphs** as separate list items, so only the last paragraph is re-laid out; finished paragraphs are reused by the list.
* **Render Markdown incrementally** — parse and style completed blocks once, not the whole document per token.
* **Share the GPU wisely** — on-device inference can use the GPU too. Running a model on the GPU while scrolling can starve rendering, so prefer the NPU where available and pause generation work that isn't visible.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing performance guidance for 120 Hz devices, you would measure jank against each frame's actual deadline rather than a fixed 16.7 ms. |
| **PhonePe** | If designing a payment confirmation screen for entry-level phones, you would preload assets and animate only transform and opacity. |
| **Razorpay** | If designing a checkout SDK's card form, you would mark its window secure so card numbers never appear in screenshots or recordings. |
| **Physics Wallah** | If designing a feed with video previews, you would play one preview at a time on an efficient video surface. |
| **Teachmint** | If designing a classroom feed for budget tablets, you would remove overdraw and prefetch images off the main thread. |
| **Paytm** | If designing a home screen with many widgets, you would virtualize sections and track frame-time percentiles per section in production. |

---

## 20. Architecture Insight

A Staff Engineer treats the frame budget like a **real-time deadline**, shared by every team whose code runs in a frame.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Visual richness | Shadows, blurs, masks — beautiful | Flat layers — consistently fast |
| Layers | Few layers — less memory | More layers — cheaper animation and scrolling |
| Work placement | Do it at bind time — simple | Precompute and prefetch off thread — smooth |
| Refresh rate | Always maximum — smoothest motion | Match content — saves battery |
| Metrics | Averages — easy | Percentiles, missed vsyncs, hitch ratio — honest |

How experienced teams apply this:

* **Budget per frame, not per feature:** nothing on the UI thread that can happen elsewhere — no I/O, no decoding, no parsing.
* **Profile on low-end devices and the highest refresh rate you ship to**, in release builds, after the device has warmed up.
* **Automate scroll benchmarks** (Macrobenchmark, XCTest metrics, Flutter integration tests) and fail CI on regressions.
* **Collect production frame data** — Android vitals, JankStats, MetricKit, Flutter `FrameTiming` — and alert on regressions per release. See [Performance](../performance/README.md) and [Observability](../../08-system-design/observability/README.md).

Experienced engineers ask:

> "What runs on the critical path of this frame — and does it have to?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's quiz feed janks on 120 Hz phones: about 20% of frames miss the 8.3 ms deadline while scrolling. A teammate notes that the feed met its budget at 60 Hz.

**Should the team:**

* **Option A** — Request a 60 Hz frame rate on the feed screen (`Surface.setFrameRate` on Android, a 60 Hz preferred range on iOS), so the existing work fits the 16.7 ms budget?
* **Option B** — Profile the scroll, move image decoding and text formatting off the main thread, remove overdraw, and flatten nested layouts until frames fit 8.3 ms?

<!-- diagram: diagrams/13-jank-decision.mmd -->
```mermaid
flowchart TB
    Start["quiz feed janks<br/>at 120 Hz"] --> A
    Start --> B
    subgraph A["Option A — cap at 60 Hz"]
        A1["request 60 Hz<br/>on the feed"] --> A2["fits budget · feels worse<br/>than other apps"]
    end
    subgraph B["Option B — fix the frame work"]
        B1["profile · move decode<br/>off thread · cut overdraw"] --> B2["fits 8.3 ms · helps<br/>60 Hz phones too"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is a one-line change and does reduce missed deadlines. But students compare EduVerse with other apps that scroll at 120 Hz, and the feed would feel noticeably less fluid. It also hides the underlying problem: the occasional 25 ms decode frame still hitches at 60 Hz.

Option B fixes the causes. Prefetching and decoding images on background threads removes the worst frames; removing redundant backgrounds and offscreen shadows cuts GPU time; flatter layouts cut UI-thread time. The improvements help 60 Hz budget phones too. A scroll benchmark in CI keeps the gains from regressing. Requesting lower frame rates remains the right tool for content that genuinely doesn't need high refresh, such as a 30 fps video surface.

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

* The display refreshes at fixed intervals; the frame budget is 1000 ms ÷ refresh rate — 8.3 ms at 120 Hz.
* Double and triple buffering, swapped at vsync, prevent tearing and let rendering overlap display.
* Every frame flows through input, layout, draw recording, GPU rendering and system composition, pipelined across threads and processes.
* Android: Choreographer → UI thread → RenderThread → BufferQueue → SurfaceFlinger. iOS: run loop → Core Animation commit → render server.
* Layers make scrolling and animation cheap; offscreen effects and overdraw make the GPU expensive.
* Virtualized lists make scrolling cost proportional to rows entering the viewport.
* Measure with missed vsyncs, frame-time percentiles and hitch ratios, never averages.

**Next chapters:** [Navigation](../navigation/README.md) · [Performance](../performance/README.md) · [Flutter](../flutter/README.md)

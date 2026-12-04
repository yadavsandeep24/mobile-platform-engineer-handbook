# Rendering — Interview Questions

## Beginner

1. What is a frame, and what is the frame budget?
2. What is jank?
3. What is vsync?
4. Why do lists recycle rows?
5. What is overdraw?

## Intermediate

1. Explain double and triple buffering.
2. Walk through Android's rendering pipeline from vsync to pixels.
3. How does iOS render a frame, and what is the render server?
4. What is offscreen rendering, and which effects cause it?
5. Why are transform and opacity animations cheaper than size animations?

## Senior

1. How would you measure and report scroll smoothness in production?
2. A list stutters only on 120 Hz devices. How do you diagnose and fix it?
3. How do you choose between `SurfaceView` and `TextureView` for video?
4. How do layers help and hurt performance?
5. Why can an app with a low average frame time still feel janky?

## Staff Engineer

1. Define a rendering-performance program for a large app with many teams contributing to the same screens.
2. Design EduVerse's video-preview feed for smoothness and battery life across low-end and 120 Hz devices.
3. How would you make rendering performance part of the release process for Android, iOS and Flutter apps?

---

# Model Interview Answers

## Beginner

### Q1. What is a frame, and what is the frame budget?

**Answer**

A frame is one complete image the app shows on the screen. The display refreshes at a fixed rate, such as 60 or 120 times per second, so the app has a limited time to produce each new image: the frame budget, which is 1000 ms divided by the refresh rate. That's about 16.7 ms at 60 Hz and 8.3 ms at 120 Hz. All the work for a frame — handling input, running app code, layout, drawing and GPU work — must fit in that time to look smooth.

---

### Q2. What is jank?

**Answer**

Jank is visible stutter caused by frames that aren't ready in time. When a frame misses its deadline, the display shows the previous image again, so motion pauses and then jumps. It's usually caused by too much work on the main thread in one frame, such as decoding an image, reading from disk or laying out a complex screen, or by too much GPU work. Users notice it most when scrolling and animating.

---

### Q3. What is vsync?

**Answer**

Vsync (vertical synchronization) is the signal that the display is starting a new refresh. The rendering system aligns its work to it: when vsync arrives, the app starts preparing the next frame, and finished frames are swapped onto the display only at vsync. This prevents tearing, where the screen would show parts of two different frames at once. On Android, the Choreographer delivers vsync to apps; on iOS, `CADisplayLink` lets code run in step with it.

---

### Q4. Why do lists recycle rows?

**Answer**

A list may have thousands of items, but only a few are visible at once. Creating a view for every item would take a long time and a lot of memory. So list components create only the rows near the screen and, as one row scrolls off, reuse it to show the item scrolling on, just changing its content. That makes scrolling cost depend on how many rows appear per frame, not on the length of the list.

---

### Q5. What is overdraw?

**Answer**

Overdraw is drawing the same pixel more than once in a single frame — for example, a white window background, then a white list background, then a white card, then text. Each extra layer costs GPU work for every pixel it covers, even though the user only sees the top one. Android's "Debug GPU overdraw" option colours the screen by how many times each pixel was drawn, and removing redundant backgrounds is an easy fix.

---

## Intermediate

### Q1. Explain double and triple buffering.

**Answer**

With double buffering, the app renders into a back buffer while the display scans out the front buffer; at vsync, they swap. The display always shows a complete frame, which prevents tearing. But if rendering takes slightly too long, the app must wait for the next vsync before it can start the following frame, which can halve the frame rate. Triple buffering adds a third buffer, so the app can keep rendering the next frame while one finished frame waits to be shown. It smooths over occasional slow frames at the cost of one more buffer of memory (about 10 MB at 1080 × 2400) and potentially one frame more latency.

---

### Q2. Walk through Android's rendering pipeline from vsync to pixels.

**Answer**

When vsync arrives, the Choreographer on the UI thread runs input callbacks, then animations, then traversal: measure, layout and draw. The draw phase doesn't touch pixels; it records drawing operations into RenderNodes (display lists). The changed RenderNodes are synced to the RenderThread, which frees the UI thread; the RenderThread replays them with Skia over Vulkan or OpenGL, renders into a buffer and queues it in the BufferQueue. At the next vsync, SurfaceFlinger composites all windows' latest buffers — often with the Hardware Composer doing it in display hardware — and the result is scanned out on the following refresh. Each stage must keep up with the refresh rate, and the pipeline adds a couple of frames of latency between input and pixels.

---

### Q3. How does iOS render a frame, and what is the render server?

**Answer**

UIKit and SwiftUI views are backed by CALayers. During a run loop iteration, the app updates views and layers; at the end of the iteration, Core Animation commits a transaction that sends the changed layer tree and any animations to the render server, a separate system process. The render server renders the layers with Metal and composites them with the rest of the screen for the next vsync. Because the render server runs animations itself, Core Animation animations stay smooth even when the app's main thread is briefly busy, but new content, layout and gesture handling still need the main thread.

---

### Q4. What is offscreen rendering, and which effects cause it?

**Answer**

Offscreen rendering is when the GPU has to render some content into a separate buffer first, apply an effect, and then composite the result into the frame. It costs extra GPU passes, memory and bandwidth every frame the content changes or moves. Common causes are masks and anti-aliased clips, shadows whose shape must be computed from content (iOS shadows without `shadowPath`), group opacity over a subtree, and blur or backdrop filters. Fixes include setting explicit shadow paths, using pre-rounded images, fading individual elements rather than groups, and keeping blurs static and small.

---

### Q5. Why are transform and opacity animations cheaper than size animations?

**Answer**

Transform (translate, scale, rotate) and opacity are layer properties the compositor can apply to already-rendered content: each frame, it just draws the same texture at a different position or alpha. No layout or redrawing is needed, and the work can run on the render thread or render server. Changing size changes layout: the element and possibly its siblings and parents must be measured and positioned again, and content may need re-recording and re-rendering, all on the UI thread every frame. That's why animation systems, including React Native's native driver, support transform and opacity first.

---

## Senior

### Q1. How would you measure and report scroll smoothness in production?

**Answer**

I'd collect per-frame data from platform sources — Android's FrameMetrics or JankStats, iOS MetricKit's scroll hitch metrics, Flutter's `FrameTiming` — tagged with the screen and UI state, app version, device model and refresh rate. From that, I'd report janky-frame percentage against each frame's actual deadline, missed vsyncs, frame-time p90 and p99, frozen frames over 700 ms, and on iOS the hitch time ratio in ms per second. Dashboards break down by device tier and release, and alerts fire on regressions in staged rollouts. Averages hide hitches, so I'd never report mean frame time alone. Android vitals and Xcode Organizer give a second, independent view.

---

### Q2. A list stutters only on 120 Hz devices. How do you diagnose and fix it?

**Answer**

It means frames take between about 8.3 and 16.7 ms: within budget at 60 Hz, over at 120 Hz. I'd capture a system trace (Perfetto on Android, Instruments' Animation Hitches on iOS, DevTools in Flutter) while scrolling on a 120 Hz device, in a release build after warm-up, and find which stage overruns: UI-thread binding and layout, RenderThread or GPU, or composition. Typical fixes are moving image decoding and text formatting off the main thread with prefetching, flattening nested layouts, using fixed item heights, removing overdraw and offscreen effects, and putting frequently repainted parts into their own layers. I'd verify with missed-vsync counts and add a 120 Hz scroll benchmark to CI.

---

### Q3. How do you choose between `SurfaceView` and `TextureView` for video?

**Answer**

`SurfaceView` gives the video its own surface that SurfaceFlinger composites directly, often through the hardware composer, so video frames don't pass through the app's GPU rendering. It's the most power-efficient and supports protected (DRM) content. `TextureView` renders video into a GPU texture inside the app's window, so it behaves like a normal view for alpha and transforms, but every video frame costs an extra GPU copy and it doesn't support secure content the same way. Modern guidance, including Media3's defaults, prefers `SurfaceView`, which now animates and clips correctly in scrolling layouts. I'd use `TextureView` only for effects `SurfaceView` can't do.

---

### Q4. How do layers help and hurt performance?

**Answer**

Layers help because content drawn once into a layer can be moved, faded, scaled or clipped by the compositor every frame without re-recording or re-rendering — ideal for scrolling content and transform or opacity animations. They also isolate repaints: a frequently changing timer in its own layer doesn't force its neighbours to repaint. They hurt because each layer uses GPU memory (width × height × 4 bytes) and adds composition work, and layers that change often are re-rendered anyway. Too many layers, or layers that are huge, can increase memory pressure and slow composition. So I'd add layers deliberately around parts that change at a different rate, and verify with tools like "highlight repaints" and GPU memory profiling.

---

### Q5. Why can an app with a low average frame time still feel janky?

**Answer**

Because users perceive individual late frames, not averages. A scroll with 98 frames at 5 ms and two frames at 60 ms has an average of about 6.1 ms — well within budget — but each 60 ms frame hides several refreshes and is a visible hitch. Averages also mix idle frames with busy ones. That's why we measure percentiles (p90, p99), missed vsyncs, hitch time ratio and frozen frames, and look at frame-time distributions per interaction. The spikes usually come from one-off work: first-time image decode, texture upload, a synchronous disk read, garbage collection or shader compilation.

---

## Staff Engineer

### Q1. Define a rendering-performance program for a large app with many teams contributing to the same screens.

**Answer**

**Shared budget:** treat each key screen's frame time as a shared budget with explicit targets: for example, under 1% janky frames at the device's refresh rate on reference low-end and 120 Hz devices, and p99 frame time under two intervals.

**Attribution:** tag frame data with the UI state and the component on screen (JankStats states, MetricKit signposts, Flutter timeline events), so regressions map to owning teams.

**Prevention:**

* Lint rules ban synchronous I/O and image decoding in UI code.
* Design-system components are pre-optimized (shadows with paths, flat layouts).
* Macrobenchmark, XCTest and Flutter integration scroll tests run in CI on real devices, failing on regressions beyond noise thresholds.

**Production:** dashboards per screen and release, with alerts during staged rollout.

**Governance:** a monthly review of the worst screens, with fix time funded from each owning team's roadmap. Training and a "rendering playbook" make the cheap techniques the default.

---

### Q2. Design EduVerse's video-preview feed for smoothness and battery life across low-end and 120 Hz devices.

**Answer**

**Feed:** a virtualized list with fixed-height cards and prefetching. Card data is precomputed off the main thread, and thumbnails are decoded at display size before they appear.

**Video:** only the most visible card plays, after it settles for a moment. It uses an efficient video surface (`SurfaceView` / `AVPlayerLayer`) with one shared player instance moved between cards, rather than one decoder per card. The surface requests the content's frame rate (for example, 30 Hz), while scrolling still runs at the display's maximum.

**Effects:** cards avoid offscreen effects over video (no rounded masks over playing video; use a static frame overlay instead).

**Adaptation:** on low-end devices or under thermal pressure, previews are disabled or reduced to animated thumbnails, and image quality lowers.

**Measurement:** janky frames and missed vsyncs per device tier, battery drain per minute of feed use, and preview start time. Rollout uses staged percentages, with a remote flag to turn previews off per device class. See [Video Streaming](../../08-system-design/video-streaming/README.md).

---

### Q3. How would you make rendering performance part of the release process for Android, iOS and Flutter apps?

**Answer**

**Pre-merge:** fast checks — lint rules for main-thread I/O, layout depth checks, and screenshot tests that catch overdraw-prone designs.

**Nightly:** device-lab benchmarks — Macrobenchmark `FrameTimingMetric` on Android, XCTest scroll and animation metrics on iOS, Flutter integration tests with `traceAction` — on fixed reference devices (low-end and 120 Hz), comparing against a rolling baseline with statistical thresholds to avoid noise.

**Release candidates:** a sign-off report of key journeys.

**Production:** staged rollouts (Play staged rollout, App Store phased release) gated on frame metrics from Android vitals, MetricKit and in-app `FrameTiming` aggregates, compared with the previous version on the same device mix. Regressions halt rollout automatically or after review, with remote flags to disable the offending feature.

**Ownership and visibility:** each metric has an owner and a weekly dashboard review, so performance is a release criterion like crash rate, not a periodic clean-up.

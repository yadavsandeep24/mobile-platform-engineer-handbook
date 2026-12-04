# Flutter — Homework

## Exercise 1

An attendance screen shows 12 rows at a time in a `ListView.builder`. Each row builds three widgets: `ListTile`, `Text` and `Icon`. Count the widgets whose `build` (or creation) runs on one tap when (a) `setState` is called on the screen's `State`, which rebuilds the `ListView.builder` and all visible rows; (b) each row uses a `ValueListenableBuilder` with the name `Text` passed as `child`, as in the [Flutter example](./README.md#13-flutter-example).

## Exercise 2

Using the reconciliation model from the [Dart example](./README.md#11-dart-example), the list is `[Bilal, Chen]` and Chen is marked present. Then Asha is **inserted at the top**: `[Asha, Bilal, Chen]`. Predict the states with and without keys.

## Exercise 3

A `Column` is 360 px wide. Its children are `ListTile`s wrapped in `Padding(padding: EdgeInsets.symmetric(horizontal: 16))`, each tile 56 px tall. What constraints does a `ListTile` receive? What is the vertical offset of the seventh tile? Which phase computes each of these numbers?

## Exercise 4

Profile mode shows a screen whose frames take 10 ms on the UI thread and 14 ms on the raster thread. Another screen takes 10 ms and 20 ms. Assuming the two threads are pipelined, what frame rate can each reach on a 60 Hz display, and on a 120 Hz display? What would you change for the second screen?

## Exercise 5

Choose an interop mechanism for each, and justify: (a) reading the device's battery level once on the settings screen; (b) wrapping PayFlow's 40-method native SDK; (c) calling a C image-compression library 30 times per second; (d) showing Google Maps inside a Flutter screen; (e) receiving a stream of download-progress events from native code.

---

# Model Homework Answers

### Exercise 1

**(a)** The `ListView.builder` itself (1), plus 12 visible rows × 3 widgets = 36, so **37 widgets** are rebuilt and compared, even though only one icon changed.

**(b)** Only row 7's builder runs: it creates a new `ListTile` and `Icon` — **2 widgets**. The `Text` is the `child` built once earlier and passed through unchanged, so Flutter sees the identical instance and skips it.

That's an 18× reduction in build work for this tap, and the gap grows with the number of visible rows.

---

### Exercise 2

```
without keys [Asha:absent, Bilal:present, Chen:absent]
with keys    [Asha:absent, Bilal:absent, Chen:present]
```

Without keys, matching is by position: slot 0 (Asha's widget) reuses Bilal's old element (absent), slot 1 (Bilal's widget) reuses Chen's old element (**present**), and slot 2 gets a new element. The tick jumps to Bilal. With keys, each student's widget finds its own element, so Chen stays present and Asha gets a fresh element.

---

### Exercise 3

* The `Padding` receives width constraints `0 ≤ w ≤ 360` from the `Column`, with unbounded height (a `Column` doesn't limit its children along its main axis), and passes `0 ≤ w ≤ 360 − 32 = 328` to the `ListTile`.
* The tile picks width 328 and height 56. Each padded child is 56 px tall, so the seventh child (index 6) has offset y = 6 × 56 = **336 px**.
* Constraints and sizes are computed in **layout** (constraints down, sizes up). The `Column` sets each child's offset in the same layout pass; **paint** then uses those offsets.

---

### Exercise 4

With pipelining, throughput is limited by the slower thread: about 1000 / max(UI, raster) frames per second, capped by the display.

| Screen | Slowest thread | Possible fps | 60 Hz display | 120 Hz display (8.3 ms budget) |
| ------ | -------------: | -----------: | ------------- | ------------------------------ |
| 1 | 14 ms raster | ≈ 71 | Smooth 60 fps | Misses frames (≈ 71 of 120) |
| 2 | 20 ms raster | 50 | Misses frames (50 of 60) | Misses frames (50 of 120) |

Screen 2 is **raster-bound**: the Dart code isn't the problem. Look for expensive effects in DevTools: `Opacity` or `ClipRRect` with anti-aliasing over large subtrees, `BackdropFilter` blurs, `saveLayer` calls, and oversized images. Replace them with cheaper equivalents (color alpha, pre-rendered assets, `cacheWidth`), and isolate animations with `RepaintBoundary`.

---

### Exercise 5

| Case | Mechanism | Why |
| ---- | --------- | --- |
| (a) Battery once | `MethodChannel` (or an existing plugin) | One simple async call |
| (b) 40-method SDK | Pigeon | Generated, type-safe Dart, Kotlin and Swift; no stringly typed drift |
| (c) C compression ×30/s | `dart:ffi`, ideally in a background isolate | Synchronous, no message encoding; off the UI isolate |
| (d) Google Maps | Platform view | Native UI that can't be redrawn in Flutter |
| (e) Progress events | `EventChannel` | A native stream mapped to a Dart `Stream`, with cancellation |

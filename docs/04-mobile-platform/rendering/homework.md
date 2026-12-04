# Rendering — Homework

## Exercise 1

Three frames take 12 ms, 20 ms and 35 ms. At 60 Hz, 90 Hz and 120 Hz, which frames are janky, and how many vsyncs does each hide?

## Exercise 2

A tablet's screen is 1440 × 3120 pixels. How much memory does one full-screen buffer take at 4 bytes per pixel? Three buffers? A full-screen blur needs one extra offscreen buffer of the same size. What's the total, and why does it matter on iOS?

## Exercise 3

A 1080 × 2400 screen paints, in order: a window background (full screen), a list background (full screen), card backgrounds covering 60% of the screen, and text covering 25% of the screen. How many pixels are painted per frame, and what's the average overdraw? Which change removes the most work?

## Exercise 4

A feed has 10,000 items. About 8 rows are visible. Binding a row costs 1.5 ms on the UI thread. During a fast fling, 3 new rows enter the viewport per frame. (a) What's the bind cost per frame, and does it fit at 60 Hz and 120 Hz? (b) What would creating every row up front cost without virtualization? (c) Suggest two ways to make the fling fit at 120 Hz.

## Exercise 5

Classify each as cheap (compositor-only) or expensive (layout, redraw or offscreen), and explain: (a) fading a card's opacity; (b) animating a card's height; (c) moving a card with a translation transform; (d) applying a rounded-corner mask to a scrolling video; (e) a drop shadow on iOS without `shadowPath`; (f) changing a label's text every second.

---

# Model Homework Answers

### Exercise 1

Hidden vsyncs = ⌈duration ÷ interval⌉ − 1.

| Frame | 60 Hz (16.7 ms) | 90 Hz (11.1 ms) | 120 Hz (8.3 ms) |
| ----- | --------------- | --------------- | --------------- |
| 12 ms | On time (0) | Janky (1) | Janky (1) |
| 20 ms | Janky (1) | Janky (1) | Janky (2) |
| 35 ms | Janky (2) | Janky (3) | Janky (4) |
| **Total hidden** | **3** | **5** | **7** |

The same work hides more than twice as many refreshes at 120 Hz as at 60 Hz.

---

### Exercise 2

* One buffer: 1440 × 3120 × 4 = 17,971,200 bytes ≈ **18.0 MB**.
* Three buffers ≈ **53.9 MB**.
* Plus a full-screen offscreen blur buffer ≈ **71.9 MB**.

Graphics memory counts toward an iOS app's memory footprint, which jetsam limits ([iOS](../ios/README.md#8-memory-budgets)). Every full-screen effect or layer adds about 18 MB on this device, so a few careless effects can push a memory-heavy app toward termination.

---

### Exercise 3

Screen = 1080 × 2400 = 2,592,000 pixels.

* Window background: 1.00 × screen
* List background: 1.00 × screen
* Cards: 0.60 × screen
* Text: 0.25 × screen

Total = 2.85 × 2,592,000 ≈ **7.39 million pixels** per frame, so average overdraw is **2.85×**.

The biggest single saving is removing one of the two full-screen backgrounds (usually by setting the window background to the list's colour, or removing the list's background): that removes 1.0× — about 35% of all painting.

---

### Exercise 4

(a) 3 × 1.5 ms = **4.5 ms** per frame for binding. At 60 Hz (16.7 ms) it fits with room for layout and drawing. At 120 Hz (8.3 ms) it uses more than half the budget before layout, drawing and the rest — frames will likely miss.

(b) Without virtualization: 10,000 × 1.5 ms = **15 seconds** of UI-thread work, plus memory for 10,000 rows. Virtualization makes the cost proportional to rows entering the viewport, not the list size.

(c) Any two of:

* Move work out of bind: pre-format text and precompute view models off the main thread, and prefetch and decode images before rows appear.
* Use list prefetching (`RecyclerView`'s prefetch, `LazyColumn`'s prefetch, `UICollectionView` prefetching) so binding happens in idle time between frames.
* Simplify the row layout (fewer nested layouts) to cut per-row cost.
* Use fixed row heights so the list skips measuring.

---

### Exercise 5

| Change | Cost | Why |
| ------ | ---- | --- |
| (a) Fade opacity | Cheap | The compositor changes a layer property (unless group opacity forces an offscreen pass over a complex subtree) |
| (b) Animate height | Expensive | Layout every frame; siblings move; content may redraw |
| (c) Translate | Cheap | Compositor moves the layer |
| (d) Rounded mask on video | Expensive | Masking needs an extra pass every video frame, and may prevent hardware-overlay composition |
| (e) Shadow without path | Expensive | Offscreen render to find the shape |
| (f) Label text each second | Moderate | Text layout and redraw of that label once a second; fine if the label is in its own layer or boundary |

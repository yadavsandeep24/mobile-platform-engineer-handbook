# Rendering — Revision Sheet

## Remember These Concepts

* Frame budget = 1000 ms ÷ refresh rate: 16.7 ms (60 Hz), 11.1 ms (90 Hz), 8.3 ms (120 Hz).
* Vsync starts each frame; buffers swap only at vsync (no tearing).
* Double buffering prevents tearing; triple buffering absorbs occasional slow frames.
* Pipeline: input → layout → record draw commands → GPU rendering → system composition → display.
* Android: Choreographer, UI thread (RenderNodes), RenderThread, BufferQueue, SurfaceFlinger + HWC.
* iOS: run loop → CALayer changes → commit → render server (Metal) → display.
* Layers make transform/opacity animation and scrolling cheap; too many cost memory.
* Offscreen rendering (masks, shadows without paths, group opacity, blur) costs extra passes.
* Overdraw wastes fill rate; remove redundant backgrounds.
* Virtualized lists: cost per frame ∝ rows entering the viewport.
* Measure with missed vsyncs, percentiles, frozen frames and hitch ratio — not averages.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Refresh rate | Display redraws per second |
| Vsync | Signal at the start of each refresh |
| Jank / hitch | A frame shown late; previous frame repeated |
| Display list / RenderNode | Recorded draw commands |
| RenderThread | Android thread that issues GPU commands |
| SurfaceFlinger | Android system compositor |
| HWC | Hardware Composer: composites in display hardware |
| Render server | iOS process that renders and composites layers |
| Offscreen pass | Rendering into a temporary buffer to apply an effect |
| Overdraw | Painting a pixel more than once per frame |
| Hitch time ratio | Hitch ms per second of scrolling |

## Key Formulas / Rules

```
budget = 1000 / Hz
janky frame: duration > budget
hidden vsyncs = ceil(duration / budget) − 1
hitch ratio = Σ hitch ms / (Σ occupied intervals in seconds)
buffer bytes = width × height × 4
fill work ∝ pixels painted × overdraw factor
```

## Related Chapters

* [Android](../android/README.md) — the Looper and Choreographer
* [iOS](../ios/README.md) — the run loop and memory footprint
* [Flutter](../flutter/README.md) — Flutter's own frame pipeline
* [Performance](../performance/README.md) — budgets, profiling and regression gates

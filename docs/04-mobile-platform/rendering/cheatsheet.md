# Rendering — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Budget | 1000 ms ÷ refresh rate |
| Sync | Vsync starts frames; buffers swap at vsync |
| Android path | Choreographer → UI thread → RenderThread → SurfaceFlinger |
| iOS path | Run loop → Core Animation commit → render server |
| Cheap animation | Transform, opacity |
| Expensive | Layout changes, offscreen effects, overdraw |

## Budgets and Sizes

| Item | Value |
| ---- | ----: |
| 60 / 90 / 120 Hz budget | 16.7 / 11.1 / 8.3 ms |
| Frozen frame | > 700 ms |
| Hitch ratio guidance (approximate) | < 5 good, > 10 ms/s critical |
| 1080 × 2400 buffer | ≈ 10.4 MB |

## Complexity

| Work | Cost |
| ---- | ---: |
| Virtualized scroll | O(rows entering viewport) |
| Layout | O(changed nodes) |
| Draw recording | O(changed views) |
| GPU fill | O(pixels × overdraw) |
| Offscreen effect | O(effect area) × extra passes |

## Effect Costs

| Effect | Cheaper alternative |
| ------ | ------------------- |
| Shadow without path (iOS) | `shadowPath` |
| Rounded mask on content | Pre-rounded image, simple clip |
| Group opacity | Fade leaves individually |
| Blur | Static, small, pre-blurred |
| Stacked backgrounds | One background |

## Production Checklist

- [ ] No I/O, decoding or parsing on the UI thread
- [ ] Images prefetched and decoded at display size
- [ ] Lists virtualized with fixed heights where possible
- [ ] Overdraw checked; redundant backgrounds removed
- [ ] Offscreen effects avoided on moving content
- [ ] Animations use transform and opacity on the render thread / native driver
- [ ] Frame rate matched to content (video, static screens)
- [ ] Scroll benchmarks in CI at the highest refresh rate shipped
- [ ] Production frame metrics: janky %, missed vsyncs, p99, hitch ratio per screen

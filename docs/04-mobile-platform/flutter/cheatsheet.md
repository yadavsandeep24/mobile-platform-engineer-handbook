# Flutter — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Rendering | Own engine (Impeller) draws every pixel |
| Language | Dart: JIT in debug (hot reload), AOT in release |
| Trees | Widget → Element → RenderObject |
| Reuse rule | Same type + same key |
| Frame | Build → layout → paint (UI) ∥ rasterize (raster thread) |
| Concurrency | Isolates with message passing |

## Complexity

| Operation | Cost |
| --------- | ---: |
| `setState` | O(subtree size) |
| Reconcile a child list | O(n) |
| Layout | O(render objects needing layout) |
| `ListView.builder` per frame | O(visible items) |
| `ListView(children:)` build | O(all items) |
| Channel call | O(message size) + thread hop |

## Defaults and Budgets (approximate)

| Item | Value |
| ---- | ----: |
| Frame budget at 60 / 120 Hz | 16.7 / 8.3 ms per thread |
| `ImageCache` limit | 1,000 images or 100 MB |
| Decoded image | width × height × 4 bytes |

## Native Interop

| Need | Use |
| ---- | --- |
| A few async platform calls | `MethodChannel` |
| Stream of native events | `EventChannel` |
| Large typed API (SDK wrapper) | Pigeon |
| C library, sync or frequent | `dart:ffi` |
| Native UI (maps, video, card field) | Platform view |

## Production Checklist

- [ ] Rebuilds scoped low (`ValueListenableBuilder`, Riverpod `select`, `Selector`)
- [ ] `const` constructors wherever possible
- [ ] `ListView.builder` with `itemExtent` / `prototypeItem` for long lists
- [ ] `ValueKey(id)` on stateful list items
- [ ] Images decoded at display size (`cacheWidth` / `cacheHeight`)
- [ ] Heavy parsing in `Isolate.run`
- [ ] Every controller and subscription disposed
- [ ] Native SDKs wrapped with Pigeon; no secrets or card data in Dart
- [ ] Profiled in profile mode on a low-end device; frame timings tracked in CI and production

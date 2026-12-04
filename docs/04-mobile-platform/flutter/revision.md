# Flutter — Revision Sheet

## Remember These Concepts

* Flutter draws every pixel with its own engine (Impeller; formerly Skia); a platform embedder hosts it.
* Layers: Dart framework → C++ engine → embedder (one Activity / one view controller).
* Three trees: widgets (immutable descriptions), elements (identity + State), render objects (layout + paint).
* Element reuse rule: same `runtimeType` and same `key`; stateful list items need `ValueKey(id)`.
* Frame: vsync → animate → build → layout → paint → layer tree → raster thread → GPU.
* Layout: constraints down, sizes up, parent sets position; one pass.
* `setState` rebuilds the subtree below it; scope rebuilds low.
* Dart: JIT + hot reload in debug, AOT in release; generational GC; isolates share no memory.
* Interop: MethodChannel / EventChannel, Pigeon, `dart:ffi`, platform views.
* Profile in profile mode on low-end devices; read UI vs raster time.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Widget | Immutable UI description |
| Element | Long-lived node holding identity and State |
| RenderObject | Node that lays out and paints |
| `canUpdate` | Same runtimeType and key → reuse element |
| Key | Identity for an element across rebuilds |
| Constraints | Min/max size passed from parent to child |
| Relayout boundary | Subtree whose changes don't re-lay-out the parent |
| `RepaintBoundary` | Separate layer so a subtree repaints alone |
| Isolate | Dart worker with its own heap |
| Platform channel | Async, encoded messages between Dart and native code |
| Impeller | Flutter's renderer with pre-compiled shaders |

## Key Formulas / Rules

```
rebuild cost ≈ size of the subtree under setState
reuse element  ⇔  old.runtimeType == new.runtimeType && old.key == new.key
pipelined fps ≈ min(display rate, 1000 / max(UI ms, raster ms))
child max width = parent max width − horizontal padding
decoded image bytes ≈ width × height × 4
```

## Related Chapters

* [Android](../android/README.md) and [iOS](../ios/README.md) — the hosts Flutter runs inside
* [React Native](../react-native/README.md) — the native-views alternative
* [Rendering](../rendering/README.md) — vsync, GPU and composition across platforms
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — event loops and isolates

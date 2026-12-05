# Dart — Cheat Sheet

## At a Glance

| Concept | Syntax | Note |
| ------- | ------ | ---- |
| Inferred variable | `var n = 3;` | Type fixed as `int` |
| Single assignment | `final name = load();` | Runtime value |
| Compile-time constant | `const max = 3;` | Canonicalized |
| Nullable | `String? email` | Default for absent data |
| Null-aware | `a?.b`, `a ?? b`, `a ??= b` | Safe |
| Assert non-null | `a!` | Throws if null |
| Late | `late final x = compute();` | Lazy; throws if read unset |
| Named params | `f({required int id, int page = 1})` | Flutter style |
| Record | `(int, String)`, `({int fee, int total})` | Value equality |
| Sealed + switch | `switch (s) { A() => …, B(:final x) => … }` | Exhaustive |
| If-case | `if (json case {'id': int id}) …` | Match + bind |
| Mixin | `class C extends B with M1, M2` | Last mixin runs first |
| Extension | `extension on int { … }` | Static dispatch |
| Collection `if`/`for` | `[a, if (x) b, for (i in l) i, ...more]` | One expression |
| Async | `Future<T> f() async { await g(); }` | Same isolate |
| Stream | `async*`, `yield`, `await for`, `listen` | Cancel subscriptions |
| CPU work | `await Isolate.run(() => heavy(data));` | Copies data |

## Complexity Quick Reference

| Operation | Complexity |
| --------- | ---------: |
| `list[i]`, `list.add` (amortized) | O(1) |
| `list.insert(0, x)`, `removeAt(0)` | O(n) |
| `list.contains` | O(n) |
| `set.contains`, `map[key]` (average) | O(1) |
| Spread `[...a, ...b]` | O(n + m) |
| String `+` in a loop of k steps | O(k²) |
| `StringBuffer` writes | O(total length) |
| `jsonDecode(s)` | O(len(s)) |
| Isolate message | O(graph size) |
| FFI call overhead | O(1) |

## Dart vs Other Mobile Languages

| Feature | Dart | Kotlin | Swift | TypeScript |
| ------- | ---- | ------ | ----- | ---------- |
| Null safety | Sound, `T?` | `T?` | `Optional` | `strictNullChecks`, unsound |
| Closed hierarchy | `sealed class` | `sealed class` | `enum` + associated values | Discriminated union |
| Generics at runtime | Reified | Erased (JVM) | Specialized/reified | Erased |
| Memory | Tracing GC per isolate | Tracing GC (ART) | ARC | Tracing GC (Hermes) |
| Parallelism | Isolates, no shared memory | Threads + coroutines | Actors + tasks | Workers/worklets |
| Typing | Nominal | Nominal | Nominal | Structural |

## Version Notes

| Feature | Needs |
| ------- | ----- |
| Sound null safety mandatory, records, patterns, sealed, class modifiers | Dart 3.0 |
| `Isolate.run` | Dart 2.19 |
| Private final field promotion | Dart 3.2 |
| Extension types | Dart 3.3 |
| Null-aware collection elements `?x` | Dart 3.8 |

## Production Checklist

- [ ] `analysis_options.yaml` with `strict-casts`, `strict-inference`, `strict-raw-types`
- [ ] Lints: `unawaited_futures`, `discarded_futures`, `avoid_dynamic_calls`, `cancel_subscriptions`, `close_sinks`
- [ ] No `!` or `late` without a written reason
- [ ] UI and payment states modelled as sealed classes, switched exhaustively
- [ ] CPU work over ~1 frame in an isolate; isolate closures built in small helpers
- [ ] Every `listen`, `Timer` and controller has a matching cancel/dispose
- [ ] `const` constructors and widgets wherever possible
- [ ] Interop generated (Pigeon / ffigen); native memory from FFI freed
- [ ] Performance measured in profile/release, never debug
- [ ] `pubspec.lock` committed for apps; SDK constraint chosen deliberately for packages

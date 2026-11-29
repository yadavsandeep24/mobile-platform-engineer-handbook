# Sliding Window — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Update a window's summary incrementally instead of recomputing |
| Fixed window | Last k items: add the newest, remove the oldest |
| Variable window | Grow on the right, shrink on the left while a condition holds |
| Time window | Queue of timestamps; drop those older than T |
| Window max/min | Monotonic deque |
| Requirement | Summary must support cheap add and remove |
| Trap | Negative values break sum-based variable windows |

## Templates

```kotlin
// Fixed window of size k
var sum = 0L
for (r in a.indices) {
    sum += a[r]
    if (r >= k) sum -= a[r - k]
    if (r >= k - 1) record(sum)
}

// Shortest window with sum >= target (positive values only)
var l = 0; var s = 0L
for (r in a.indices) {
    s += a[r]
    while (s >= target) { record(r - l + 1); s -= a[l++] }
}
```

## Complexity Quick Reference

| Problem | Time | Space |
| ------- | ---: | ----: |
| Rolling sum / average | O(n) | O(1) array, O(k) stream |
| Shortest/longest window by sum (positive values) | O(n) | O(1) |
| Longest run without repeats | O(n) average | O(d) |
| Sliding window maximum | O(n) | O(k) |
| Sliding log, per event | O(1) amortized | O(limit) |
| Brute force, fixed window | O(n·k) | O(1) |
| Brute force, best stretch | O(n²) | O(1) |

## Rate Limiters

| Limiter | Memory per key | Exact? | Weakness |
| ------- | -------------: | ------ | -------- |
| Fixed window counter | 2 numbers | No | 2× burst at boundaries |
| Sliding log | ≤ limit timestamps | Yes | Memory grows with the limit |
| Sliding window counter | 3 numbers | Approximate | Assumes even spread |

## Clocks

| Platform | Monotonic clock |
| -------- | --------------- |
| Android | `SystemClock.elapsedRealtime()` |
| iOS | `ContinuousClock`, `DispatchTime.now()` |
| Dart | `Stopwatch` |
| JavaScript | `performance.now()` |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| Negative values in a sum window | Prefix sums + monotonic deque |
| `Double` running sums | Integer units, or periodic recompute |
| Wall-clock time windows | Monotonic clock |
| Fixed-window limiter bursts | Sliding log or sliding counter |
| Storing blocked attempts | Store only allowed events |
| `windowed(k) { … }` on big data | Running summary loop |
| `Array.shift()` on a big JS window | Head index or ring buffer |
| Unregistered frame/timer callbacks | Remove in `dispose` / cleanup |

## Production Checklist

- [ ] Window boundaries (inclusive or exclusive) defined and tested
- [ ] Monotonic clock for every time window
- [ ] Integer units in running sums
- [ ] Locks around limiters shared between threads
- [ ] Server enforces limits; client limits are for UX and load
- [ ] Callbacks and timers removed on dispose/unmount
- [ ] Window length chosen to match the decision it drives

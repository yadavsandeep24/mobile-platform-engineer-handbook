# Space Complexity — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Space complexity | How memory grows with n |
| Auxiliary space | Extra memory beyond the input |
| Peak vs churn | Most alive at once vs total allocated |
| Phases | Time adds; space takes the max |
| Recursion | O(depth) stack |
| Streaming | O(n) → O(1) memory, same O(n) time |
| Trade-off | Memory ↔ time: sets, indexes, caches vs scans, recompute, streams |

## Approximate Sizes (64-bit Android, ART)

| Item | Bytes |
| ---- | ----: |
| `Int` / `Float` | 4 |
| `Long` / `Double` | 8 |
| Reference | 4 |
| Object header | 8 (objects rounded to 8) |
| Boxed `Integer` | ~16 + 4-byte reference |
| `HashMap` entry | ~32+ plus key and value objects |
| Pixel (`ARGB_8888`) | 4 |

## Key Formulas

```
Bloom filter: ≈ 9.6 bits per key at 1% false positives
KV cache:     2 × layers × KV heads × head size × tokens × bytes
Bitmap:       width × height × 4
```

## Complexity Quick Reference

| Algorithm / operation | Auxiliary space |
| --------------------- | --------------: |
| One-pass sum / max / count | O(1) |
| Reverse in place, two pointers | O(1) |
| Binary search (iterative / recursive) | O(1) / O(log n) |
| Heap sort / quicksort / merge sort | O(1) / O(log n) avg / O(n) |
| `toList()`, `sorted()`, `filter`, `map` on a list | O(n) each |
| Sequence pipeline (`asSequence()`) | O(1) intermediate |
| Hash set dedupe | O(n) |
| BFS / DFS | O(width) / O(depth) |
| DP table → rolling rows | O(n × m) → O(m) |

## Load-All vs Stream

| Platform | Loads everything | Streams |
| -------- | ---------------- | ------- |
| Kotlin / Android | `readText()`, `readLines()`, OkHttp `string()` / `bytes()` | `useLines`, `bufferedReader`, OkHttp `source()` |
| Dart / Flutter | `readAsString()`, `readAsLines()` | `openRead()` + `LineSplitter` |
| Swift / iOS | `Data(contentsOf:)`, `String(contentsOf:)` | `URL.lines`, `FileHandle`, `InputStream` |
| React Native | `fetch().text()` on huge bodies | Paged APIs; native download-to-file |

## Production Checklist

- [ ] Data that grows with time or customer size is streamed or paged, never loaded whole
- [ ] No chains of eager list operations over large data; use sequences / lazy iterables
- [ ] Every growing collection or cache has a size limit or time window
- [ ] Caches shrink on `onTrimMemory` / memory warnings
- [ ] Images decoded at display size
- [ ] Large boolean or numeric data uses primitive arrays or bitsets
- [ ] Peak memory tested at two data sizes and on the lowest-RAM device
- [ ] AI features: KV cache sized for the context cap; weights memory-mapped

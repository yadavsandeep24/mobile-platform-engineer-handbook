# CPU Cache — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| CPU cache | Small, fast SRAM next to the cores holding recently used lines |
| Cache line | 64 bytes (128 on recent Apple cores); the unit of transfer |
| Hit / miss | Found in cache (few cycles) / fetched from below (up to hundreds) |
| Locality | Temporal = reuse soon; spatial = neighbors next |
| Prefetcher | Fetches ahead for sequential or strided access |
| Set-associative | Address → one set; any way within it |
| Write-back | Writes stay in cache (dirty) until eviction |
| Coherence | Cores invalidate each other's copies before writing |
| False sharing | Different variables, same line, different cores → line ping-pong |

## Hierarchy (approximate)

| Level | Size | Latency |
| ----- | ---- | ------: |
| L1 (per core) | 32–128 KB | ~4 cycles |
| L2 (core / cluster) | 256 KB–16 MB | ~12–20 cycles |
| L3 / SLC (shared) | several MB | ~30–80 cycles |
| RAM | GBs | ~200–300 cycles |

## Key Formulas

```
AMAT        = hit time + miss rate × miss penalty
Sets        = size ÷ (line size × ways)
Offset bits = log2(line size)     Index bits = log2(sets)     Tag = the rest
```

## Complexity Quick Reference

| Operation | Big-O | Cache behavior |
| --------- | ----: | -------------- |
| Sum `IntArray` / typed list | O(n) | Excellent — sequential, prefetched |
| Sum `List<Int>` / `[Class]` | O(n) | Poor — pointer chasing |
| Linked list traversal | O(n) | Poor — one miss per node |
| Binary search on sorted array | O(log n) | Fair |
| `HashMap` lookup | O(1) avg | One or more misses |
| Row-order 2D loop | O(r × c) | Excellent |
| Column-order 2D loop | O(r × c) | Poor |

## Contiguous Types by Platform

| Platform | Contiguous (cache-friendly) | Pointer-heavy |
| -------- | --------------------------- | ------------- |
| Kotlin / Android | `IntArray`, `FloatArray`, `LongArray` | `List<Int>`, `List<Student>`, `LinkedList` |
| Dart / Flutter | `Int32List`, `Float32List`, `Uint8List` | `List<double>`, `List<Object>` |
| Swift / iOS | `[Struct]`, `ContiguousArray`, SIMD types | `[Class]` |
| JS / React Native | `Float32Array`, `Int32Array`, `ArrayBuffer` | arrays of objects |

## Production Checklist

- [ ] Profile on a low-end device before changing data layouts
- [ ] Hot loops read compact, contiguous data (primitive arrays, typed lists, structs)
- [ ] Loops follow memory order (row-major for `Array<IntArray>`)
- [ ] Heavy aggregation runs off the main thread, once — not per frame
- [ ] Hot and cold fields are split where a loop reads only a few fields
- [ ] No shared counters written from many threads — use `LongAdder` or per-thread counts
- [ ] Benchmarks use realistic data sizes, release builds, and real devices
- [ ] On-device AI: quantized weights, bounded context, a runtime that tiles and fuses

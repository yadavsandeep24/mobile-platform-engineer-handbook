# React Native — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Rendering | Real native views via Fabric |
| Engine | Hermes, bytecode compiled at build time |
| Boundary | JSI (direct C++ calls), TurboModules, Codegen |
| Pipeline | Render (JS) → commit (Yoga) → mount (UI thread) |
| Threads | JS thread, UI thread, native background threads |
| Memory | Hermes heap + native heap |

## Complexity

| Operation | Cost |
| --------- | ---: |
| Re-render | O(components re-rendered) |
| Commit layout | O(dirty nodes) |
| Mount | O(mutations) |
| JSI call | O(1) + argument conversion |
| Old bridge call | O(message size) × 2 + queueing |
| `FlatList` | O(rendered window) |

## Sync or Async?

| Native operation | Spec return type |
| ---------------- | ---------------- |
| Cached value, constant, locale | `number` / `string` / `boolean` (sync) |
| Disk, network, IPC | `Promise<T>` |
| Secure hardware, biometrics | `Promise<T>` |
| Large data | `Promise<T>`, or a file path instead of the data |

## List Performance

| Technique | Effect |
| --------- | ------ |
| `keyExtractor` with stable IDs | Correct reuse, fewer mutations |
| `memo` rows + `useCallback` handlers | Unchanged rows skip rendering |
| `getItemLayout` for fixed heights | No measuring; fast scroll-to-index |
| FlashList | View recycling for very long lists |
| Native-driven animations | Smooth while JS is busy |

## Production Checklist

- [ ] New Architecture enabled; all native dependencies compatible
- [ ] Every native module has a typed Codegen spec
- [ ] Sync methods only for cheap in-memory reads
- [ ] 64-bit IDs sent as strings
- [ ] Every listener, timer and socket cleaned up in `useEffect`
- [ ] Lists virtualized with stable keys and memoized rows
- [ ] Secrets, keys and card data only in native code
- [ ] OTA bundles targeted by runtime version, staged, with auto-rollback
- [ ] Release builds profiled on mid-range Android; JS errors, crashes, ANRs and hangs monitored

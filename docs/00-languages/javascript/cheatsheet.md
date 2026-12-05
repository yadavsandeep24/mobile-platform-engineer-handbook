# JavaScript — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Declarations | `const` default, `let` to reassign, no `var` |
| Equality | `===` / `!==`; `Object.is` for `NaN` and `-0` |
| Defaults | `??` (null/undefined) not `||` (any falsy) |
| Safe access | `obj?.a?.b`, `fn?.()` |
| Copy | `{...o}` / `[...a]` shallow; `structuredClone` deep |
| `this` | Decided by the call; arrows inherit it |
| Async | `async`/`await`, `Promise.all` / `allSettled`, `AbortController` |
| Event loop | Task → all microtasks → one macrotask |
| Modules | ESM `import`/`export`; `import()` to lazy-load |
| Money | Integer minor units; `Intl.NumberFormat` for display |

## Operation Costs

| Operation | Cost |
| --------- | ---: |
| `arr[i]`, `push`, `pop` | O(1) |
| `shift`, `unshift`, `splice` | O(n) |
| `includes`, `indexOf`, `find` | O(n) |
| `sort` | O(n log n) |
| `[...arr]`, `{...obj}` | O(n) |
| `Map.get`, `Set.has` | O(1) average |
| `JSON.parse` | O(n) |

## Mutating vs Copying Array Methods

| Mutates | Returns a new array |
| ------- | ------------------- |
| `sort`, `reverse`, `splice` | `toSorted`, `toReversed`, `toSpliced` |
| `push`, `pop`, `shift`, `unshift` | `concat`, `[...a, x]`, `slice` |
| `fill`, `copyWithin` | `map`, `filter`, `with(i, v)` |

## Classic Traps

| Expression | Result |
| ---------- | ------ |
| `typeof null` | `"object"` |
| `'500' + 20` | `"50020"` |
| `0.1 + 0.2` | `0.30000000000000004` |
| `[10, 9, 1].sort()` | `[1, 10, 9]` |
| `NaN === NaN` | `false` |
| `0 \|\| 10` / `0 ?? 10` | `10` / `0` |
| `[] + {}` | `"[object Object]"` |
| `'👍'.length` | `2` |

## Production Checklist

- [ ] TypeScript `strict` (or at least `// @ts-check`) on all new files
- [ ] ESLint: `eqeqeq`, `no-var`, `no-floating-promises`, `react-hooks/exhaustive-deps`
- [ ] Every subscription, timer and request has a cleanup tied to a lifecycle
- [ ] External input (JSON, native results, text fields) converted and validated at the boundary
- [ ] Money stored as integer minor units; no floats in payment logic
- [ ] No long tasks on the JS thread during interaction; profiled with React Native DevTools
- [ ] Heap snapshots compared after repeated screen open/close before release
- [ ] Language features checked against the shipped Hermes version

# TypeScript — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Checking | `tsc --noEmit`; Babel/Metro never type-checks |
| Typing | Structural, erased at runtime |
| State | Discriminated unions + `never` exhaustiveness |
| Unknown data | `unknown` → validate → typed |
| Escape hatches | `any`, `as`, `!`, `@ts-ignore` — avoid |
| Enumerations | Union literals + `as const` arrays |
| Objects | `type` for props/state, `interface` for public contracts |

## Narrowing Quick Reference

| Check | Narrows |
| ----- | ------- |
| `x === null` / `x != null` | Removes or isolates `null` / `undefined` |
| `typeof x === 'string'` | Primitives |
| `x instanceof Err` | Class instances |
| `'field' in x` | Members with that property |
| `x.kind === 'a'` | Discriminated union member |
| `isX(x)` with `x is X` | Custom guard |

## Utility Types

| Utility | Result |
| ------- | ------ |
| `Partial<T>` / `Required<T>` | All optional / all required |
| `Readonly<T>` | Shallow, compile-time `readonly` |
| `Pick<T, K>` / `Omit<T, K>` | Keep / drop keys |
| `Record<K, V>` | Object from keys to values |
| `ReturnType<F>` / `Parameters<F>` | Function result / argument tuple |
| `Awaited<T>` | Value inside a Promise |
| `NonNullable<T>` | Remove `null` / `undefined` |
| `Exclude<U, X>` / `Extract<U, X>` | Remove / keep union members |

## Compile-Time Cost

| Work | Cost |
| ---- | ---: |
| Ordinary code | ~O(n) |
| Assign to union of m members | O(m) |
| Compare two large unions | up to O(m × n) |
| Deep conditional / recursive types | can be exponential |
| Incremental rebuild | ~O(changed files) |
| Runtime cost of types | 0 |

## Recommended `tsconfig` Flags

| Flag | Why |
| ---- | --- |
| `strict` | Null checks, no implicit `any`, and more |
| `noUncheckedIndexedAccess` | `arr[i]` may be `undefined` |
| `exactOptionalPropertyTypes` | Optional ≠ explicitly `undefined` |
| `skipLibCheck` | Faster builds |
| `incremental` / project references | Faster monorepo checks |

## Production Checklist

- [ ] `strict` plus `noUncheckedIndexedAccess` enabled; CI runs `tsc --noEmit`
- [ ] Lint bans `any`, non-null `!` and undocumented `@ts-` comments
- [ ] Every network, storage, native and AI boundary validated from `unknown`
- [ ] State modelled as discriminated unions with exhaustive switches
- [ ] Native modules typed through Codegen specs, not hand-written declarations
- [ ] Third-party types pinned to library versions
- [ ] Public SDK types covered by type-level tests and API-surface diffs
- [ ] Type-check time tracked as a build metric

# TypeScript — Revision Sheet

## Remember These Concepts

* TypeScript = JavaScript + static types, checked at compile time and **erased** before running.
* Metro's Babel strips types without checking; run `tsc --noEmit` in the editor and CI.
* Typing is **structural**: shape, not name. Object literals get excess property checks.
* Inference: `const` keeps literals, `let` widens; annotate parameters and public return types.
* Unions (`A | B`) are narrowed by `===`, `typeof`, `instanceof`, `in`, discriminants and type guards.
* Discriminated unions + `never` in `default` = exhaustive, impossible states unrepresentable.
* `interface` for extendable object contracts; `type` for unions, tuples and composition.
* Generics with constraints (`T extends X`, `K extends keyof T`) keep code reusable and precise.
* Utility types derive related shapes: `Partial`, `Pick`, `Omit`, `Record`, `ReturnType` …
* `unknown` over `any`; `strict` on; avoid `as` and `!` in production code.
* Prefer union literals (plus `as const` arrays) over enums.
* `.d.ts` files and Codegen specs type what TypeScript can't see — and are trusted blindly.
* Types check your code, not your data: validate external data at runtime.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Type erasure | Types are removed from the emitted JavaScript |
| Structural typing | Compatibility by shape rather than declared name |
| Narrowing | Refining a union inside a branch after a runtime check |
| Discriminant | Shared literal field identifying a union member |
| Exhaustiveness check | `const x: never = value` fails if a case is missing |
| Type guard | `function isX(v): v is X` that proves a type |
| Literal type | A type with exactly one value, e.g. `'idle'` |
| `unknown` | Safe top type; must be narrowed before use |
| `never` | Empty type; impossible branches and throwing functions |
| Declaration file | `.d.ts` describing types of external code |
| Branded type | `number & { __brand: 'Paise' }` — compile-time-only tag |
| `satisfies` | Checks a value against a type without widening it |

## Key Formulas / Rules

```
at runtime:   interfaces, types, generics, as, !, private  → gone
              enum, class, #private                        → real code
narrowing:    if / switch / return / throw split the flow; each branch has its own type
exhaustive:   default: { const x: never = value; }
boundaries:   unknown → validate (schema / guard) → typed value
derive:       Omit<T, 'id'>, Pick<T, K>, Partial<T>, Record<K, V>, T['field']
```

## Related Chapters

* [JavaScript](../javascript/README.md) — the runtime TypeScript compiles to
* [React Native](../../04-mobile-platform/react-native/README.md) — Codegen, TurboModules and typed native modules
* [References](../../01-computer-science-foundations/06-references/README.md) — why `Readonly` doesn't make values immutable
* [Idempotency](../../05-fintech/idempotency/README.md) — the payment retries modelled in §16

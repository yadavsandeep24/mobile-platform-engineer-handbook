# JavaScript — Revision Sheet

## Remember These Concepts

* JavaScript is dynamically typed, garbage-collected and single-threaded; React Native runs it on Hermes and talks to native code through JSI.
* `const` by default, `let` to reassign, never `var`; `let`/`const` are block-scoped with a temporal dead zone.
* Coercion is silent: `'500' + 20` is `'50020'`. Use `===`, explicit `Number()`, and `??` for defaults.
* Falsy: `false`, `0`, `-0`, `0n`, `''`, `null`, `undefined`, `NaN`. Everything else is truthy.
* Objects inherit through the prototype chain; `class` methods live once on the prototype; `#fields` are truly private.
* Closures keep captured variables alive; `this` depends on how a function is called; arrows inherit `this`.
* Event loop: run a task to completion → drain **all** microtasks → take **one** macrotask.
* Promises settle once; `await` resumes as a microtask; always `await` or `.catch()`.
* Spread and destructuring copy one level only; `structuredClone` copies deeply.
* ESM is static and tree-shakable; CommonJS `require` runs at runtime.
* GC frees unreachable objects; leaks are forgotten listeners, timers, caches and closures.
* Numbers are 64-bit doubles: exact integers up to 2⁵³ − 1; money in integer minor units.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Hoisting | Declarations are processed before the code in their scope runs |
| Temporal dead zone | The span before a `let`/`const` declaration where using it throws |
| Coercion | Automatic type conversion by operators such as `+` and `==` |
| Closure | A function plus the variables it captured |
| Prototype chain | Links followed to find inherited properties |
| Microtask | Promise callback / `await` continuation, run before the next macrotask |
| Macrotask | Timer, I/O or native event callback, one per loop turn |
| Run to completion | A task is never interrupted by other JavaScript |
| Hidden class (shape) | Engine-internal layout shared by objects with the same keys |
| Hermes | React Native's default engine; bytecode compiled at build time |
| JSI | C++ interface letting JS call native objects directly |

## Key Formulas / Rules

```
x == null           → true only for null and undefined (the one accepted use of ==)
a ?? b              → b only if a is null/undefined;  a || b → b if a is any falsy value
event loop          → task → all microtasks → one macrotask → repeat
safe integers       → |n| ≤ Number.MAX_SAFE_INTEGER = 2^53 − 1 = 9007199254740991
money               → integer minor units; parse strings, format only for display
cleanup             → every subscribe / setInterval / request has an unsubscribe / clear / abort
```

## Related Chapters

* [TypeScript](../typescript/README.md) — static types on top of JavaScript
* [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) — stack, heap and allocation
* [References](../../01-computer-science-foundations/06-references/README.md) — sharing, identity and shallow copies
* [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) — threads and event loops
* [React Native](../../04-mobile-platform/react-native/README.md) — Hermes, JSI, Fabric and TurboModules

# JavaScript — Interview Questions

## Beginner

1. What is the difference between `var`, `let` and `const`?
2. What is the difference between `==` and `===`?
3. What is a closure?
4. What is the difference between `null` and `undefined`?
5. What does `async`/`await` do?

## Intermediate

1. Explain the event loop, and the difference between macrotasks and microtasks.
2. How is `this` determined in JavaScript, and how do arrow functions change it?
3. Explain prototypal inheritance and how `class` relates to it.
4. Why does `0.1 + 0.2 !== 0.3`, and how should a payments app represent money?
5. Compare ES modules and CommonJS.

## Senior

1. How do memory leaks happen in a garbage-collected React Native app, and how do you find them?
2. What happens to an unhandled promise rejection, and how do you design error handling for async code?
3. A screen freezes for 300 ms when a large API response arrives. What is happening on the JS thread, and how do you fix it?
4. What is a stale closure in React hooks, and how do you avoid it?
5. Compare `Promise.all`, `Promise.allSettled`, `Promise.race` and `Promise.any`, and give a mobile use case for each.

## Staff Engineer

1. Define JavaScript coding standards and tooling for a 40-engineer React Native organisation.
2. Design how a JavaScript payments SDK handles amounts, retries and errors so merchants can't misuse it.
3. How would you decide which work stays in JavaScript and which moves to native code or a separate runtime in a React Native app?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between `var`, `let` and `const`?

`var` is scoped to the whole function and is hoisted with the value `undefined`, so it can be read before its declaration line and leaks out of blocks. `let` and `const` are scoped to the nearest block, and reading them before their declaration throws a `ReferenceError` (the temporal dead zone). `const` can't be reassigned, though an object it refers to can still be changed. In a `for` loop, `let` creates a new binding per iteration, which fixes the classic bug where every callback sees the last value. Use `const` by default, `let` when you need to reassign, and never `var`.

### Q2. What is the difference between `==` and `===`?

`===` (strict equality) is true only when both values have the same type and value, or are the same object. `==` (loose equality) first converts the operands to a common type, which gives surprising results such as `0 == ''` and `'1' == true` both being true. `===` is predictable, so teams use it everywhere, usually enforced by a lint rule. The one common exception is `x == null`, which is a short way of checking for both `null` and `undefined`.

### Q3. What is a closure?

A closure is a function bundled with the variables from the scope where it was created. The function can keep reading and updating those variables even after the outer function has returned, because the closure keeps them alive on the heap. Closures give JavaScript private state, power callbacks and are how React hooks remember values. They can also keep large objects in memory longer than expected if the function is stored somewhere long-lived.

### Q4. What is the difference between `null` and `undefined`?

`undefined` means a value was never set: a declared variable with no assignment, a missing object property, or a function with no `return`. `null` is a value a programmer assigns on purpose to mean "no value". `null == undefined` is true but `null === undefined` is false, and `typeof null` is `"object"` because of an old bug that can't be fixed. The `??` and `?.` operators treat both the same way, which is usually what you want.

### Q5. What does `async`/`await` do?

An `async` function always returns a Promise. Inside it, `await` pauses that function until the awaited promise settles, then resumes with its value — or throws its error, which `try/catch` can handle. While the function is paused, the single JavaScript thread is free to run other work, so the app stays responsive. It's syntax over Promises, so it makes asynchronous code read top to bottom like synchronous code.

## Intermediate

### Q1. Explain the event loop, and the difference between macrotasks and microtasks.

JavaScript runs on one thread with one call stack; each task runs to completion without interruption. Slow operations such as timers, network and native calls are handled by the host, which queues callbacks when results are ready. After each task the loop drains the **entire microtask queue** — promise callbacks, `await` continuations and `queueMicrotask` — including any microtasks those add, and only then takes **one macrotask** (a timer, I/O completion or native event). So `setTimeout(f, 0)` always runs after `Promise.resolve().then(g)` queued in the same task. On mobile this matters because a long task or an endless chain of microtasks blocks every timer, event handler and React update on the JS thread.

### Q2. How is `this` determined in JavaScript, and how do arrow functions change it?

For a regular function, `this` is decided at **call time**: with `new` it's the new object; with `call`, `apply` or `bind` it's the object passed; as `obj.method()` it's `obj`; as a plain call it's `undefined` in strict mode (the global object in sloppy mode). Arrow functions have no `this` of their own — they use the `this` of the code around them, fixed when they're created. The classic bug is passing `obj.method` as a callback, which loses `obj`; arrow functions or `bind` fix it. Lookup is O(1): the engine passes `this` as a hidden argument in every call.

### Q3. Explain prototypal inheritance and how `class` relates to it.

Every object has a hidden `[[Prototype]]` link to another object. Reading a missing property walks that chain until it finds the key or reaches `null`, so lookup cost grows with chain depth — engines cache the result, so in practice it's fast. `class` is syntax over this model: the class is a constructor function, methods are stored once on `Class.prototype` and shared by all instances, and `extends` links one prototype to another. Classes add real private `#fields`, which are enforced by the engine rather than by convention. In memory, instance fields live on each object while methods exist once, which keeps per-instance size small.

### Q4. Why does `0.1 + 0.2 !== 0.3`, and how should a payments app represent money?

Every JavaScript `number` is a 64-bit binary floating-point value, and fractions such as 0.1 have no exact binary representation, so the stored values are tiny approximations whose sum is `0.30000000000000004`. Integers, by contrast, are exact up to `Number.MAX_SAFE_INTEGER` (2⁵³ − 1). A payments app therefore stores **integer minor units** (paise, cents), parses decimal strings from the API without creating floats, and formats with `Intl.NumberFormat` only for display. Values that might exceed the safe range use `BigInt` or stay as decimal strings handled by the server. This keeps addition and comparison exact and makes reconciliation with the backend reliable.

### Q5. Compare ES modules and CommonJS.

ES modules use `import`/`export`, which are **static**: the dependency graph is known before code runs, so bundlers can tree-shake unused exports and engines can load modules in parallel. Imported names are live bindings to the exporter's variables, and ESM supports top-level `await` and dynamic `import()` for lazy loading. CommonJS uses `require()`, a normal function that runs synchronously at runtime and returns a snapshot of `module.exports`; it allows dynamic paths but defeats most static analysis. React Native's Metro bundler accepts both, but new code should be ESM, with `import()` or `React.lazy` deferring rarely used screens to cut startup work.

## Senior

### Q1. How do memory leaks happen in a garbage-collected React Native app, and how do you find them?

The garbage collector frees only **unreachable** objects, so a leak is anything still reachable but never used again. Common causes are listeners and subscriptions never removed, `setInterval` never cleared, unbounded module-level caches, closures stored in long-lived places that capture large data, and promise callbacks that update unmounted screens. In React Native, every `useEffect` that subscribes must return a cleanup, requests should be cancellable with `AbortController`, and caches should be bounded or keyed with `WeakMap`. To find leaks, open and close the suspect screen several times and compare **Hermes heap snapshots** in React Native DevTools; retained objects that grow with each cycle, and their retainer paths, point to the cause. Also watch native memory in Android Studio Profiler or Instruments, because images and views live outside the JS heap.

### Q2. What happens to an unhandled promise rejection, and how do you design error handling for async code?

If a promise rejects and no handler is ever attached, the error bypasses every `try/catch` around the code that created it. Node terminates the process by default; React Native shows a warning in development, and in release the error may only be logged or silently lost — leaving a spinner forever. Good design means every promise is awaited or has a `.catch()`, enforced with lint rules such as `no-floating-promises`; errors are typed (`class PaymentError extends Error` with a `code`, `retryable` flag and `cause`); and a global rejection handler reports anything that slips through to crash reporting. At boundaries — screens, SDK entry points — errors are converted into states the UI can show, and only retryable errors are retried, with backoff and the same idempotency key.

### Q3. A screen freezes for 300 ms when a large API response arrives. What is happening on the JS thread, and how do you fix it?

The JS thread is running one long task: typically `JSON.parse` on a multi-megabyte body, followed by transforming thousands of items and a big React render, all before the event loop can handle the next input event or frame. Confirm with the React Native DevTools profiler or a Hermes sampling profile, which shows the long task and its call stack. Fixes, in order: ask the server for less (pagination, field selection); avoid repeated O(n²) work such as `includes` inside loops; virtualise the list so only visible rows render; split remaining work into chunks across macrotasks; and move genuinely heavy parsing or computation to native code. Measure the result as long-task duration and dropped frames, not just average time.

### Q4. What is a stale closure in React hooks, and how do you avoid it?

Each render of a function component creates new closures that capture that render's props and state. If an effect, timer or callback created in an early render keeps running, it keeps reading the **old** values — for example a `setInterval` that always computes `count + 1` from the first render's `count`. Avoid it with functional updates (`setCount(c => c + 1)`), correct and complete dependency arrays (enforced by the `react-hooks/exhaustive-deps` lint rule), and refs (`useRef`) for values that must be read fresh without restarting an effect. Cleanup functions then tear down the old timer or listener when dependencies change, which also prevents leaks.

### Q5. Compare `Promise.all`, `Promise.allSettled`, `Promise.race` and `Promise.any`, and give a mobile use case for each.

`Promise.all` fulfils with every value in order and rejects as soon as any input rejects — use it when a screen needs all of its data, such as profile plus balance before showing checkout. `Promise.allSettled` waits for every input and reports each status — use it for best-effort work such as uploading a batch of offline attendance records and retrying only the failures. `Promise.race` settles with the first input to settle, fulfil or reject — the classic use is a timeout racing a request (though `AbortSignal.timeout` is cleaner because it also cancels). `Promise.any` fulfils with the first success and rejects only if all fail — use it to query several CDN mirrors and take whichever answers first. None of them cancel the losers, so pair them with `AbortController` to avoid wasted network and battery.

## Staff Engineer

### Q1. Define JavaScript coding standards and tooling for a 40-engineer React Native organisation.

Start with TypeScript in `strict` mode for all new code, because most JavaScript runtime surprises become compile errors. Encode the rules in tooling rather than documents: ESLint with `eqeqeq`, `no-var`, `no-floating-promises`, `react-hooks/rules-of-hooks` and `exhaustive-deps`, Prettier for formatting, and CI that blocks merges on violations. Publish a supported-language-features list tied to the shipped Hermes version, and test against that engine in CI rather than Node alone. Set performance budgets — bundle size, startup time, JS long tasks — and track them per release with dashboards and alerts. Roll out new rules as warnings first, fix existing violations with codemods, then flip them to errors, so the standard lands without freezing feature work.

### Q2. Design how a JavaScript payments SDK handles amounts, retries and errors so merchants can't misuse it.

The public API accepts amounts only as integer minor units or decimal strings, validated with `Number.isSafeInteger` and a currency code, and rejects floats outright so `499.99` can't silently drift. Every payment call generates one idempotency key and reuses it across automatic retries, which apply only to errors explicitly marked retryable, with exponential backoff, jitter and an overall deadline enforced by `AbortSignal`. Errors are a small, documented set of typed classes with stable codes and a `cause` chain, so merchants can branch on `code` rather than parsing messages. The SDK exposes observability hooks — attempt counts, latencies, error codes, no personal data — so merchants and the SDK team can build SLOs such as payment success rate and p95 confirmation latency. Changes ship behind versioned APIs and staged rollouts, with deprecation warnings for at least one major version.

### Q3. How would you decide which work stays in JavaScript and which moves to native code or a separate runtime in a React Native app?

Start with a budget: at 60 frames per second a frame is about 16 ms, so any JS task that regularly exceeds a few milliseconds during interaction competes with input handling and React updates. Keep in JavaScript the product logic, state and UI composition that change often and benefit from over-the-air updates. Move to native code anything CPU-heavy (image processing, cryptography, large parsing), anything needing platform security (key storage, payment signing), and anything that must run when the JS runtime isn't active (background sync). Gesture-driven animations go to UI-thread worklets so they don't depend on JS-thread availability. Decide with data — profiler traces, long-task counts, frame-drop metrics per screen — and revisit when the metrics regress, rather than moving code to native on intuition.

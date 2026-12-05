# JavaScript

> **Volume 0 – Languages**
>
> *"JavaScript does exactly what you wrote — which is not always what you meant."*

---

## 1. Introduction

PayFlow's React Native checkout had a strange bug report: a customer typed a ₹500 tip, the app added a ₹20 convenience fee, and the confirmation screen asked them to approve **₹50,020**.

Nothing crashed. No error was logged. The text field returned the string `"500"`, the fee was the number `20`, and in JavaScript `"500" + 20` is the string `"50020"`. The `+` operator saw a string and quietly switched from addition to concatenation.

A week later the same team saw duplicate payments. A "Pay" handler called an `async` function without `await`, the button re-enabled before the request finished, and an impatient double-tap sent two charges.

Both bugs come from the language, not from React Native. **JavaScript** is the language that runs every React Native app, every web page, and a large share of backend services (through Node.js). Its rules are small enough to learn in a week — and subtle enough that experienced engineers still trip over them in interviews and in production.

This chapter is a language primer for mobile platform engineers. It covers the parts of JavaScript you need to read and write React Native code confidently, explains *why* each rule exists, and compares each idea with Kotlin, Swift and Dart.

<!-- diagram: diagrams/01-where-js-runs.mmd -->
```mermaid
flowchart TB
    S["JS / TS source files"] --> M["Metro bundler + Babel<br/>one bundle"]
    M --> H["Hermes compiler<br/>bytecode at build time"]
    H --> R["Hermes runtime<br/>inside the app process"]
    R --> J["JS thread<br/>call stack · heap · event loop"]
    J --> I["JSI · C++"]
    I --> N["native modules + views<br/>Kotlin · Swift"]
```

> **Note:** Most React Native code is written in **TypeScript**, which adds static types on top of JavaScript and is then compiled back to JavaScript. Everything in this chapter still applies at runtime. The [TypeScript chapter](../typescript/README.md) builds on it.

### Learning Objectives

After completing this chapter, you will be able to:

* Read and write modern JavaScript syntax: `let`/`const`, arrow functions, classes, destructuring, spread and modules.
* Predict coercion results and explain why `===` is the default.
* Explain prototypes, closures and how `this` is chosen.
* Trace the event loop, including the difference between macrotasks and microtasks.
* Use Promises and `async`/`await` safely, including error handling and cancellation.
* Explain how garbage collection works in JavaScript engines, and how React Native apps leak memory.
* Describe what Hermes and JSI do in a React Native app.
* Avoid the classic JavaScript interview pitfalls.

---

## 2. Why Was JavaScript Invented?

### The Problem: Static Web Pages

In 1995 web pages were static documents. Any interaction — checking that a form field wasn't empty — needed a round trip to the server. Netscape wanted a small scripting language that ran **inside the browser**, so pages could react to the user instantly.

### Ten Days and a Long Tail

Brendan Eich wrote the first version at Netscape in about ten days. It borrowed syntax from Java (so it looked familiar), first-class functions from Scheme, and prototypes from Self. The name "JavaScript" was a marketing decision: the language has almost nothing to do with Java.

Because it shipped so fast and had to stay **backwards compatible** with every page ever written, early design mistakes (such as `typeof null === "object"` and loose `==` coercion) can never be removed. They can only be avoided.

### Standardisation and Modernisation

| Year | Milestone | Why it matters |
| ---- | --------- | -------------- |
| 1997 | ECMAScript 1 standard | One specification for every browser engine |
| 2009 | ES5, `"use strict"`, Node.js | Strict mode fixes silent errors; JavaScript runs on servers |
| 2015 | ES2015 (ES6) | `let`/`const`, classes, arrow functions, modules, Promises — modern JavaScript |
| 2015 | React Native released | JavaScript drives native mobile UI |
| 2017+ | Yearly releases | `async`/`await`, optional chaining `?.`, nullish coalescing `??` |
| 2019+ | Hermes engine | A JavaScript engine built for mobile startup and memory |

> **Clarification:** **ECMAScript** is the name of the standard; **JavaScript** is the language people use; **engines** (V8, JavaScriptCore, Hermes) implement the standard. New syntax only works when the engine — or a compiler such as Babel — supports it.

### Why Mobile Engineers Care

React Native chose JavaScript so web and React developers could build native apps, and so code could be updated without a store release. That decision means a mobile platform engineer must understand a single-threaded, garbage-collected, dynamically typed language running inside a native process.

---

## 3. Problem Statement

> **How can a single-threaded, dynamically typed language run responsive, correct mobile apps — and what rules must engineers follow to avoid its silent failures?**

### EduVerse

EduVerse's React Native app renders quizzes, schedules reminders, streams AI tutor answers and syncs attendance offline. All of that logic runs on **one JavaScript thread**. A slow loop freezes the quiz timer; a leaked listener keeps old lesson data in memory.

### PayFlow

PayFlow's SDK handles amounts, retries and idempotency keys in JavaScript. A coercion bug turns ₹500 into ₹50,020; a floating-point bug makes ₹0.10 + ₹0.20 fail an equality check; a missing `await` sends a payment twice.

### Engineering Challenge

| Application | JavaScript risk | Consequence |
| ----------- | --------------- | ----------- |
| Messaging App | Unremoved socket listener | Memory grows each time a chat opens |
| Video Streaming | Heavy work on the JS thread | Dropped frames, frozen controls |
| FinTech App | `+` on a string amount | Wrong charge shown to the user |
| EdTech App | `var` in a loop with callbacks | Every reminder fires for the last lesson |
| AI Assistant | Unhandled promise rejection | Stream fails silently, spinner forever |

Engineers must decide:

* Which values can be strings, `null` or `undefined` at runtime?
* What runs synchronously, and what runs later on the event loop?
* Which objects stay reachable, and who cleans them up?
* Where does validation happen, since nothing is checked at compile time?

---

## 4. Internal Working

This section walks through the language core, from syntax to the event loop. Each part ends with what to remember.

### How an Engine Runs Your Code

1. The engine **parses** source text into a syntax tree.
2. It compiles the tree to **bytecode**, a compact instruction format.
3. An **interpreter** executes the bytecode. Engines such as V8 also have a **JIT** (just-in-time) compiler that turns hot functions into machine code while the program runs.
4. Values live on the **call stack** (local variables, function frames) and the **heap** (objects, closures, strings).
5. When the stack is empty, the **event loop** picks the next queued task.

> **Real hardware caveat:** Hermes does steps 1–2 **at build time**, shipping bytecode inside the app, so startup skips parsing. It focuses on a fast interpreter rather than a JIT, trading peak speed for startup time and memory — a good trade on phones.

### Syntax Essentials

```js
// Statements end with optional semicolons; use them (or a formatter) consistently.
const appName = 'EduVerse';            // string: '...', "..." or `...`
const lessons = 12;                    // number (always a 64-bit float)
const isOffline = false;               // boolean
const greeting = `Welcome to ${appName}, ${lessons} lessons today`;   // template literal

function add(a, b) {                   // function declaration
  return a + b;
}
const double = (n) => n * 2;           // arrow function, implicit return

if (lessons > 10 && !isOffline) {
  console.log(greeting);               // → Welcome to EduVerse, 12 lessons today
}
console.log(add(2, 3), double(4));     // → 5 8
console.log(typeof appName, typeof lessons, typeof add);   // → string number function
```

What happens internally:

* `const` creates a binding that can't be reassigned; it doesn't make the value immutable.
* The template literal is evaluated into a new string at runtime by converting each `${}` expression to a string.
* Functions are objects; `typeof` reports `"function"` as a special case.

### Variables and Scope: `var`, `let`, `const`

**Scope** is the region of code where a name is visible.

* `var` is **function-scoped**. Its declaration is **hoisted** (moved to the top of the function) and initialised to `undefined`.
* `let` and `const` are **block-scoped** (`{ ... }`). They're also hoisted, but using them before the declaration line throws a `ReferenceError`. The gap is called the **temporal dead zone (TDZ)**.

<!-- diagram: diagrams/02-scope.mmd -->
```mermaid
flowchart TB
    F["function checkout()"] --> V["var total<br/>visible in whole function<br/>hoisted as undefined"]
    F --> B["block { ... }"]
    B --> L["let / const fee<br/>visible only in this block"]
    L --> T["before the declaration line:<br/>temporal dead zone<br/>ReferenceError"]
    V ~~~ T
```

```js
function scopeDemo() {
  console.log(total);           // → undefined   (var is hoisted)
  var total = 100;
  if (true) {
    var leaked = 'var ignores blocks';
    let fee = 20;
  }
  console.log(leaked);          // → var ignores blocks
  console.log(typeof fee);      // → undefined   (fee doesn't exist out here)
  try {
    console.log(tax);           // TDZ
    let tax = 5;
  } catch (e) {
    console.log(e.name);        // → ReferenceError
  }
}
scopeDemo();
```

The classic consequence is the **loop closure bug**:

```js
const viaVar = [];
for (var i = 0; i < 3; i++) viaVar.push(() => i);
console.log(viaVar.map((f) => f()));   // → [ 3, 3, 3 ]

const viaLet = [];
for (let j = 0; j < 3; j++) viaLet.push(() => j);
console.log(viaLet.map((f) => f()));   // → [ 0, 1, 2 ]
```

* With `var`, there is one `i` for the whole function; every arrow function reads it after the loop ends, when it is `3`.
* With `let`, the loop creates a **fresh binding per iteration**, so each function captures its own `j`.

> **Rule:** use `const` by default, `let` when you must reassign, and never `var` in new code.

### Types and Coercion

JavaScript has seven **primitive** types and one structural type:

| Type | Example | `typeof` |
| ---- | ------- | -------- |
| `undefined` | a declared but unset variable | `"undefined"` |
| `null` | an intentional "no value" | `"object"` (a historical bug) |
| `boolean` | `true` | `"boolean"` |
| `number` | `42`, `3.14`, `NaN` | `"number"` |
| `bigint` | `9007199254740993n` | `"bigint"` |
| `string` | `'₹500'` | `"string"` |
| `symbol` | `Symbol('id')` | `"symbol"` |
| `object` | `{}`, `[]`, functions, dates | `"object"` / `"function"` |

**Coercion** is automatic conversion from one type to another. It happens with `+`, `==`, `if (...)` and comparisons.

```js
console.log('500' + 20);        // → 50020   (string wins: concatenation)
console.log('500' - 20);        // → 480     (- only works on numbers)
console.log(Number('500') + 20);// → 520     (explicit conversion)
console.log(0 == '');           // → true
console.log(0 === '');          // → false
console.log(null == undefined); // → true
console.log(null === undefined);// → false
console.log(NaN === NaN);       // → false
console.log(Object.is(NaN, NaN));// → true
console.log([] + {});           // → [object Object]
```

<!-- diagram: diagrams/03-coercion.mmd -->
```mermaid
flowchart TB
    Q["a == b"] --> S{"same type?"}
    S -->|"yes"| E["compare like ==="]
    S -->|"no"| N{"null vs undefined?"}
    N -->|"yes"| T["true"]
    N -->|"no"| C["convert: boolean → number<br/>string → number<br/>object → primitive"]
    C --> R["compare again"]
    Q2["a === b"] --> X["different type → false<br/>no conversion ever"]
```

**Truthiness.** In a condition, these values are **falsy**: `false`, `0`, `-0`, `0n`, `''`, `null`, `undefined`, `NaN`. Everything else is **truthy** — including `'0'`, `[]` and `{}`.

```js
const tip = 0;
console.log(tip || 10);   // → 10   (|| treats 0 as missing — a bug for a real ₹0 tip)
console.log(tip ?? 10);   // → 0    (?? only replaces null or undefined)

const user = { profile: null };
console.log(user.profile?.name ?? 'Guest');   // → Guest   (optional chaining stops at null)
```

> **Rule:** use `===` and `!==` everywhere. The single accepted exception is `x == null`, which checks for both `null` and `undefined`. Convert input explicitly with `Number()`, `String()` or `Boolean()`, and use `??` instead of `||` for defaults when `0` or `''` are valid values.

### Functions, Closures and `this`

Functions are **first-class values**: you can store them in variables, pass them as arguments and return them.

A **closure** is a function together with the variables it captured from where it was created. Those variables stay alive as long as the function does.

<!-- diagram: diagrams/05-closure.mmd -->
```mermaid
flowchart TB
    C["makeCounter() runs"] --> E["environment record<br/>count = 0"]
    C --> F["returns inner function"]
    F -->|"captures"| E
    F --> R["outer call is finished<br/>its stack frame is gone"]
    R --> K["count still alive on the heap<br/>because the function references it"]
```

```js
function makeRetryCounter(limit) {
  let attempts = 0;                       // private: only the returned functions can see it
  return {
    next: () => ++attempts <= limit,
    count: () => attempts,
  };
}

const retry = makeRetryCounter(2);
console.log(retry.next(), retry.next(), retry.next());   // → true true false
console.log(retry.count());                              // → 3
```

* `makeRetryCounter` returns, but `attempts` doesn't disappear: both arrow functions reference its environment, so it stays on the heap.
* This is how JavaScript gets private state without classes, and how React hooks remember values between renders.

**`this`** is a hidden parameter whose value depends on **how a function is called**, not where it is defined. Arrow functions don't have their own `this`; they use the one from the surrounding code.

<!-- diagram: diagrams/06-this-binding.mmd -->
```mermaid
flowchart TB
    Q["what is this?"] --> A{"arrow function?"}
    A -->|"yes"| A1["this of the enclosing scope"]
    A -->|"no"| N{"called with new?"}
    N -->|"yes"| N1["the new object"]
    N -->|"no"| B{"call · apply · bind?"}
    B -->|"yes"| B1["the given object"]
    B -->|"no"| M{"obj.method()?"}
    M -->|"yes"| M1["obj"]
    M -->|"no"| U["undefined in strict mode<br/>global object otherwise"]
```

```js
'use strict';
const timer = {
  seconds: 30,
  regular() { return this?.seconds; },
  arrowInside() {
    return [1].map(() => this.seconds)[0];   // arrow uses arrowInside's this
  },
};

console.log(timer.regular());                 // → 30         (called as obj.method())
const detached = timer.regular;
console.log(detached());                      // → undefined   (plain call: this is undefined)
console.log(timer.arrowInside());             // → 30
console.log(detached.call({ seconds: 5 }));   // → 5          (explicit this)
const bound = timer.regular.bind(timer);
console.log(bound());                         // → 30         (permanently bound)
```

> **Note:** "Losing `this`" is the classic bug when a method is passed as a callback (`button.onPress = obj.method`). Modern React code avoids it by using function components and arrow functions, so `this` rarely appears.

### Objects, Prototypes and Classes

An **object** is a collection of key–value **properties**. Every object also has a hidden link, `[[Prototype]]`, to another object. When you read a property the object doesn't have, the engine follows the link and keeps looking. This **prototype chain** is how JavaScript does inheritance.

<!-- diagram: diagrams/04-prototype-chain.mmd -->
```mermaid
flowchart TB
    O["payment object<br/>amount: 500 · own fields"] -->|"[[Prototype]]"| P["Payment.prototype<br/>refund · toString"]
    P -->|"[[Prototype]]"| OP["Object.prototype<br/>hasOwnProperty · toString"]
    OP -->|"[[Prototype]]"| NUL["null · lookup stops<br/>result: undefined"]
    L["payment.refund()"] -.->|"not own → walk up"| P
```

```js
class Payment {
  #status = 'created';                     // private field (# is enforced by the engine)
  static count = 0;

  constructor(amountPaise, currency = 'INR') {
    this.amountPaise = amountPaise;
    this.currency = currency;
    Payment.count++;
  }

  get status() { return this.#status; }

  capture() {
    if (this.#status !== 'created') throw new Error(`cannot capture: ${this.#status}`);
    this.#status = 'captured';
    return this;
  }
}

class UpiPayment extends Payment {
  constructor(amountPaise, vpa) {
    super(amountPaise);                    // must run before using this
    this.vpa = vpa;
  }
}

const p = new UpiPayment(49_999, 'riya@upi');
p.capture();
console.log(p.status, p.amountPaise, Payment.count);           // → captured 49999 1
console.log(Object.keys(p));                                   // → [ 'amountPaise', 'currency', 'vpa' ]
console.log(Object.getPrototypeOf(p) === UpiPayment.prototype);// → true
console.log(typeof Payment);                                   // → function
console.log(Object.hasOwn(p, 'capture'));                      // → false   (it lives on the prototype)
```

What happens internally:

* `class` is mostly syntax over prototypes: `Payment` is a function, and `capture` is stored once on `Payment.prototype`, shared by every instance.
* `p.capture()` isn't found on `p`, so the engine walks to `UpiPayment.prototype`, then `Payment.prototype`, where it finds it.
* `#status` is a true private field: code outside the class body can't read it, and it doesn't appear in `Object.keys`.

### Arrays and Iteration

Arrays are ordered, growable lists. They're objects with numeric keys and a `length`, and they come with functional methods that return new arrays.

```js
const scores = [72, 95, 40, 88];

console.log(scores.map((s) => s + 5));                 // → [ 77, 100, 45, 93 ]
console.log(scores.filter((s) => s >= 50));            // → [ 72, 95, 88 ]
console.log(scores.reduce((sum, s) => sum + s, 0));    // → 295
console.log(scores.find((s) => s > 90));               // → 95
console.log(scores.some((s) => s < 50), scores.every((s) => s > 0));   // → true true

for (const s of scores.slice(0, 2)) console.log(s);    // values: for...of
// → 72
// → 95
for (const i in ['a', 'b']) console.log(typeof i);     // keys as strings: for...in
// → string
// → string

console.log([10, 9, 1].sort());                        // → [ 1, 10, 9 ]   (sorts as strings!)
console.log([10, 9, 1].sort((a, b) => a - b));         // → [ 1, 9, 10 ]
console.log(scores.toSorted((a, b) => b - a), scores); // → [ 95, 88, 72, 40 ] [ 72, 95, 40, 88 ]
```

* `map`, `filter`, `slice` and `toSorted` return **new** arrays; `sort`, `push`, `splice` and `reverse` **mutate** the original. React state must never be mutated in place, so the difference matters.
* Use `for...of` for values; `for...in` iterates property **keys** (as strings), including inherited ones, and is meant for objects.
* `sort()` without a comparator converts elements to strings — a classic interview trap.

> **Note:** `toSorted` is ES2023. Check that your engine version supports newer methods (recent Hermes versions do), or copy first: `[...scores].sort(...)`.

### Destructuring and Spread

**Destructuring** unpacks values from arrays or objects into variables. **Spread** (`...`) expands them; **rest** (also `...`) collects the remainder.

```js
const payment = { id: 'pay_1', amountPaise: 50_000, meta: { source: 'upi' } };

const { id, amountPaise: amount, currency = 'INR' } = payment;    // rename + default
console.log(id, amount, currency);                    // → pay_1 50000 INR

const [first, , third = 'none', ...others] = ['a', 'b'];
console.log(first, third, others);                    // → a none []

const updated = { ...payment, amountPaise: 60_000 };  // shallow copy + override
updated.meta.source = 'card';
console.log(payment.meta.source);                     // → card   (shallow: meta is shared!)

const deep = structuredClone(payment);                // real deep copy
deep.meta.source = 'netbanking';
console.log(payment.meta.source);                     // → card

function logAll(label, ...values) { return `${label}: ${values.join(',')}`; }
console.log(logAll('ids', ...[1, 2, 3]));             // → ids: 1,2,3
```

> **Clarification:** spread copies only **one level**. Nested objects are still shared references — see [References](../../01-computer-science-foundations/06-references/README.md). That's why updating nested React state needs a spread at every level you change.

### Modules: ES Modules vs CommonJS

A **module** is a file with its own scope that chooses what to export.

* **ES modules (ESM)** — `import` / `export` — are the standard. Imports are **static**: the engine or bundler knows the dependency graph before running anything, which enables **tree-shaking** (dropping unused exports). Imports are **live bindings**: if the exporting module changes the value, importers see the change.
* **CommonJS (CJS)** — `require()` / `module.exports` — is Node's original system. `require` is an ordinary function call that runs at runtime and returns whatever `module.exports` was at that moment.

<!-- diagram: diagrams/07-modules.mmd -->
```mermaid
flowchart TB
    subgraph E["ES modules · import / export"]
        E1["static · parsed before running"] --> E2["live bindings"]
        E2 --> E3["tree-shaking · top-level await"]
    end
    subgraph C["CommonJS · require / module.exports"]
        C1["runtime function call"] --> C2["copy of exports value"]
        C2 --> C3["synchronous · dynamic paths"]
    end
    E ~~~ C
```

```js
// money.js — ES module
export const CURRENCY = 'INR';
export function formatPaise(paise) {
  return `₹${(paise / 100).toFixed(2)}`;
}
export default function toPaise(rupeesText) { /* ... */ }

// checkout.js
import toPaise, { formatPaise, CURRENCY } from './money.js';
const { lazyHeavyModule } = await import('./heavy.js');   // dynamic import: loaded on demand

// CommonJS equivalent (Node, older libraries)
const { formatPaise: fmt } = require('./money.cjs');
module.exports = { fmt };
```

> **Note:** Metro (React Native's bundler) accepts both styles and turns them into one bundle. Write ESM. Use `import()` or React's `lazy` to defer rarely used screens, so they aren't evaluated at startup.

### Error Handling

```js
class PaymentError extends Error {
  constructor(message, { code, retryable = false, cause } = {}) {
    super(message, { cause });        // cause chains the original error
    this.name = 'PaymentError';
    this.code = code;
    this.retryable = retryable;
  }
}

function parseAmount(text) {
  const n = Number(text);
  if (!Number.isFinite(n) || n <= 0) {
    throw new PaymentError(`invalid amount: "${text}"`, { code: 'INVALID_AMOUNT' });
  }
  return n;
}

try {
  parseAmount('5OO');                 // letter O, not zero
} catch (e) {
  if (e instanceof PaymentError) console.log(e.code, e.message);   // → INVALID_AMOUNT invalid amount: "5OO"
  else throw e;                       // don't swallow errors you didn't expect
} finally {
  console.log('always runs');         // → always runs
}

try {
  JSON.parse('{bad json');
} catch (e) {
  const wrapped = new PaymentError('config unreadable', { code: 'CONFIG', cause: e });
  console.log(wrapped.cause.name);    // → SyntaxError
}
```

* `throw` accepts any value, but always throw `Error` objects: they carry a `stack` trace.
* `try/catch` only catches errors thrown **synchronously** inside it — or inside an `await` in an `async` function. A rejected promise that nobody awaits escapes it (see below).

### The Event Loop

JavaScript runs on **one thread** with **one call stack**. It can't run two functions at the same time. Long operations (timers, network, file and native calls) are handed to the **host** — the browser, Node.js or React Native's native side — which queues a callback when the result is ready.

The **event loop** repeats one cycle:

1. Run the current task until the call stack is empty (**run to completion** — nothing interrupts it).
2. Run **every** queued **microtask** (promise callbacks, `await` continuations, `queueMicrotask`), including microtasks queued by other microtasks.
3. Take **one** **macrotask** (a timer callback, an I/O completion, a message from native) and go back to step 1.

<!-- diagram: diagrams/08-event-loop.mmd -->
```mermaid
flowchart TB
    ST["call stack<br/>runs one task to completion"] --> EMP{"stack empty?"}
    EMP -->|"yes"| MI["drain ALL microtasks<br/>promise callbacks · queueMicrotask"]
    MI --> MA["take ONE macrotask<br/>timer · I/O · message"]
    MA --> ST
    API["host APIs<br/>timers · network · native"] -->|"callback when ready"| Q["macrotask queue"]
    Q --> MA
```

| Queue | Filled by | When it runs |
| ----- | --------- | ------------ |
| Microtask | `promise.then`, `await`, `queueMicrotask` | Right after the current task, all of them |
| Macrotask | `setTimeout`, `setInterval`, I/O, native events | One per loop turn, after microtasks drain |

> **Simplified model:** real hosts have several macrotask queues with priorities (Node has phases; React Native has its own scheduler for rendering work). The rule that matters is universal: **microtasks always drain before the next macrotask**. Full threading background is in [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md).

Because there is one thread, a slow synchronous function blocks **everything**: touch handling in JS, timers, promise callbacks and React updates. In React Native that shows up as a frozen screen.

### Promises and `async`/`await`

A **Promise** is an object representing a value that will be available later. It's **pending** until it settles once — **fulfilled** with a value or **rejected** with an error.

<!-- diagram: diagrams/10-promise-states.mmd -->
```mermaid
flowchart TB
    P["pending"] -->|"resolve(value)"| F["fulfilled<br/>.then · await gets value"]
    P -->|"reject(error)<br/>or throw"| R["rejected<br/>.catch · try/catch around await"]
    F ~~~ X["settled once<br/>later resolve/reject ignored"]
    R ~~~ X
```

```js
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function fetchBalance(userId) {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (userId) resolve(125_000);
      else reject(new Error('no user'));
    }, 10);
  });
}

async function showBalance() {
  try {
    const paise = await fetchBalance('u1');          // pauses this function, not the thread
    console.log('balance', paise);
    await fetchBalance(null);
  } catch (e) {
    console.log('caught', e.message);
  }
}

async function parallel() {
  const [a, b] = await Promise.all([sleep(20).then(() => 'rates'), sleep(10).then(() => 'banks')]);
  console.log(a, b);
  const results = await Promise.allSettled([Promise.reject(new Error('x')), Promise.resolve(1)]);
  console.log(results.map((r) => r.status).join(','));
}

await showBalance();
await parallel();
// Output:
// balance 125000
// caught no user
// rates banks
// rejected,fulfilled
```

What happens internally:

* `await` splits the function in two. The part after `await` is scheduled as a **microtask** when the promise settles; meanwhile the thread is free to run other work.
* `Promise.all` starts nothing by itself — the promises were already running. It waits for all of them and **rejects as soon as one rejects**. `Promise.allSettled` waits for every result.
* `Promise.race` settles with the first promise to settle; `Promise.any` with the first to fulfil.

The `await` ordering rule in one example:

```js
async function pay() {
  console.log('1 start');
  await null;                     // even an already-available value yields to the queue
  console.log('3 after await');
}
pay();
console.log('2 sync code continues');
// Output:
// 1 start
// 2 sync code continues
// 3 after await
```

**Unhandled rejections.** If a promise rejects and nothing is attached to handle it, the error escapes every `try/catch`. Node crashes the process by default; React Native shows a warning in development and may only log it in release. Always `await` or `.catch()` a promise you create.

**Cancellation** uses `AbortController`: you pass its `signal` to `fetch` (or your own function) and call `abort()` when the screen unmounts or the user cancels.

---

## 5. Value Representation

### Primitives vs Objects

* **Primitives** are immutable values. Assigning or passing one copies the value.
* **Objects** (including arrays and functions) live on the heap. Variables hold **references** to them, so assigning or passing an object shares it.

```js
let a = 5;
let b = a;
b++;
console.log(a, b);              // → 5 6

const cart = { items: 1 };
const sameCart = cart;
sameCart.items = 2;
console.log(cart.items);        // → 2   (one object, two references)
console.log({ x: 1 } === { x: 1 });   // → false   (=== compares identity for objects)
```

This is the same reference model as Kotlin, Java and Dart objects, explained in [References](../../01-computer-science-foundations/06-references/README.md). JavaScript has no user-defined value types like Swift structs.

### Numbers Are 64-bit Floats

Every `number` is an IEEE 754 **double**. Integers are exact only up to `Number.MAX_SAFE_INTEGER` (2⁵³ − 1). Most decimal fractions can't be stored exactly.

```js
console.log(0.1 + 0.2);                          // → 0.30000000000000004
console.log(0.1 + 0.2 === 0.3);                  // → false
console.log(Number.MAX_SAFE_INTEGER);            // → 9007199254740991
console.log(9007199254740992 === 9007199254740993);   // → true   (precision lost)
console.log(9007199254740992n + 1n);             // → 9007199254740993n   (BigInt is exact)
console.log((1.005).toFixed(2));                 // → 1.00   (1.005 is really 1.00499999…)
console.log(parseInt('08'), parseInt('12px'), Number('12px'));   // → 8 12 NaN
```

* For money, store **integer minor units** (paise, cents) or use decimal strings from the server. §21 makes that decision.
* `BigInt` is exact for any integer size but can't mix with `number` in arithmetic (`1n + 1` throws a `TypeError`).

### Strings Are UTF-16

Strings are immutable sequences of 16-bit code units. Characters outside the Basic Multilingual Plane, such as most emoji, take **two** units, so `length` can surprise you.

```js
console.log('₹'.length, '👍'.length, [...'👍'].length);   // → 1 2 1
```

### Objects Inside the Engine

> **Simplified model:** conceptually an object is a hash map from keys to values. In practice, engines give objects with the same keys in the same order a shared **hidden class** (also called a *shape*), store property values in a compact array, and cache property lookups. Creating objects with a consistent shape — same keys, same order, set in the constructor — keeps those caches fast. Adding and deleting keys at random makes objects fall back to slower dictionary storage.

### Runtime Caveats

| Engine | Where | Notes |
| ------ | ----- | ----- |
| **Hermes** | React Native default | Bytecode compiled at build time; tuned for startup and low memory; generational garbage collector |
| **V8** | Chrome, Node.js | Interpreter plus optimising JIT compilers; excellent peak speed |
| **JavaScriptCore** | Safari, iOS `JSContext` | Apple's engine; JIT is generally not available to third-party apps' own JS on iOS |

The language behaves the same on all three; performance, memory use and support for the newest features differ.

---

## 6. Step-by-Step Execution

Predict the output of this snippet — one of the most common JavaScript interview questions:

```js
console.log('A');
setTimeout(() => console.log('B'), 0);
Promise.resolve().then(() => {
  console.log('C');
  queueMicrotask(() => console.log('E'));
});
console.log('D');
// Output:
// A
// D
// C
// E
// B
```

<!-- diagram: diagrams/09-event-loop-trace.mmd -->
```mermaid
flowchart TB
    S1["sync: log A<br/>schedule timer · schedule promise"] --> S2["sync: log D<br/>stack now empty"]
    S2 --> M1["microtask: log C"]
    M1 --> M2["microtask queued by C: log E"]
    M2 --> T1["macrotask: timer · log B"]
    T1 --> OUT["output: A D C E B"]
```

**Step 1:** The script itself is the first task. `console.log('A')` runs immediately. Output: `A`.

**Step 2:** `setTimeout(..., 0)` hands the callback to the host's timer. Even with 0 ms, the callback can only run as a **macrotask**, in a later loop turn. Macrotask queue: `[B]`.

**Step 3:** `Promise.resolve()` is already fulfilled, so `.then(...)` queues its callback as a **microtask** right away. Microtask queue: `[C]`.

**Step 4:** `console.log('D')` runs. Output: `A D`. The script finishes; the call stack is empty.

**Step 5:** The loop drains microtasks. `C` runs and prints, then queues another microtask. Microtask queue: `[E]`.

**Step 6:** The microtask queue isn't empty yet, so `E` runs before any macrotask. Output: `A D C E`.

**Step 7:** Microtasks are empty. The loop takes one macrotask: the timer. Output: `A D C E B`.

> **Note:** because microtasks drain completely, a microtask that keeps queueing more microtasks **starves** timers and rendering forever. A loop of `setTimeout(work, 0)` lets other work in between; a loop of `queueMicrotask(work)` doesn't.

---

## 7. Performance of Common Operations

JavaScript hides data-structure costs behind friendly methods. Knowing what work grows with *n* (see [Big O](../../01-computer-science-foundations/04-big-o/README.md)) prevents slow lists and janky screens.

| Operation | Typical cost | Why |
| --------- | -----------: | --- |
| `arr[i]`, `arr.length` | O(1) | Dense arrays are stored contiguously; index is direct |
| `arr.push(x)`, `arr.pop()` | O(1) amortised | Occasional reallocation is spread across many pushes |
| `arr.shift()`, `arr.unshift(x)` | O(n) | Every remaining element moves one slot |
| `arr.includes(x)`, `indexOf`, `find` | O(n) | Linear scan from the start |
| `arr.sort(cmp)` | O(n log n) | Comparison sort (engines typically use TimSort) |
| `[...arr]`, `{...obj}`, `slice` | O(n) | Copies every element or key |
| `map.get(k)`, `set.has(k)` | O(1) average | Hash table lookup |
| `obj[key]` with stable shape | O(1) | Inline caches skip the hash lookup |
| `str + str` in a loop | O(n²) worst case | Each new string may copy the old one; prefer `array.join` |
| `JSON.parse(text)` | O(n) | Must read every character; large payloads block the JS thread |

**Best and worst case.** `find` returns at index 0 in the best case (O(1)) and scans everything in the worst (O(n)). Hash lookups are O(1) on average but O(n) if many keys collide — engines defend against this, so treat it as O(1).

**What this means on mobile:**

* Replacing `items.filter(...).includes(id)` inside a render loop with a prebuilt `Set` turns O(n·m) into O(n + m).
* Spreading a 5,000-item array on every keystroke copies 5,000 references each time.
* Parsing a multi-megabyte JSON response blocks the JS thread for tens of milliseconds (approximate, device-dependent) — long enough to drop frames.

---

## 8. Memory and Garbage Collection

JavaScript has **automatic memory management**: you never free objects yourself. A **garbage collector (GC)** periodically finds objects that can no longer be reached and reclaims their memory. The underlying ideas — stack, heap, allocation — are covered in [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) and [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md); this section covers what's specific to JavaScript.

### Reachability

An object stays alive if it's **reachable** from a **root**: a global variable, the current call stack, module-level variables, or an active closure. Everything else is garbage.

<!-- diagram: diagrams/11-gc-reachability.mmd -->
```mermaid
flowchart TB
    R["roots<br/>globals · stack · module scope"] --> A["screen state"]
    A --> B["cached lesson list"]
    R --> L["listener registered on emitter<br/>never removed"]
    L --> BIG["closure → 5 MB transcript"]
    U["old quiz object<br/>no references"] -.-> G["freed on next GC"]
    BIG -.-> K["kept forever: a leak"]
```

> **Simplified model:** modern engines use **generational** collection: most objects die young, so new objects are collected often and cheaply, and survivors are promoted to an old generation collected less often. Hermes's default collector and V8's both do much of their work concurrently to keep pauses short. You can't control when GC runs.

### How JavaScript Apps Leak

A **leak** in a garbage-collected language is memory that's still reachable but will never be used again.

| Leak | Why it stays reachable | Fix |
| ---- | ---------------------- | --- |
| Event listener never removed | Emitter → listener → closure → captured data | Remove in cleanup (`useEffect` return) |
| `setInterval` never cleared | Timer queue → callback → closure | `clearInterval` on unmount |
| Unbounded module-level cache | Module scope is a root, lives forever | Bound it (LRU) or use `WeakMap` |
| Closures over large objects | The closure keeps its whole environment | Capture only the fields you need |
| Promise callback after unmount | Pending promise → callback → component state | `AbortController`, ignore late results |

```js
// A tiny emitter to show the leak and the fix
const listeners = new Set();
const subscribe = (fn) => { listeners.add(fn); return () => listeners.delete(fn); };

function openLessonScreen() {
  const transcript = 'x'.repeat(1_000_000);           // ~1 M characters
  const unsubscribe = subscribe(() => transcript.length);
  return unsubscribe;                                  // caller must call this on close
}

const close = openLessonScreen();
console.log(listeners.size);   // → 1   (transcript is reachable through the listener)
close();
console.log(listeners.size);   // → 0   (now the transcript can be collected)

// WeakMap: keys don't keep objects alive
const metadata = new WeakMap();
let lesson = { id: 'l1' };
metadata.set(lesson, { views: 3 });
lesson = null;                 // the entry becomes collectable with the key object
```

### Measuring

* **Hermes / React Native DevTools:** take heap snapshots before and after opening and closing a screen several times; objects that keep growing are leaks.
* **Chrome DevTools / Node `--inspect`:** the same snapshot comparison for V8.
* Watch native memory too: in React Native, images and native views live outside the JS heap ([React Native](../../04-mobile-platform/react-native/README.md)).

---

## 9. Advantages, Risks and Interview Pitfalls

**Advantages:**

* One language for web, server and mobile, with the largest package ecosystem in software.
* First-class functions and closures make callbacks, hooks and composition natural.
* Single-threaded execution removes most data races: no two pieces of JS touch an object at once.
* `async`/`await` makes asynchronous code read like synchronous code.
* Over-the-air updates in React Native are possible because the app logic is a JS bundle.

**Risks:**

* **Silent coercion** — wrong values instead of errors.
* **No static types** — typos and wrong shapes surface at runtime (TypeScript fixes most of this).
* **One thread** — heavy work blocks everything, including touch handling in JS.
* **Floating-point numbers only** — money and large IDs need care.
* **Unhandled rejections and leaks** — errors and memory issues that don't crash immediately.

### Interview Pitfalls Checklist

| Pitfall | Example | Correct reasoning |
| ------- | ------- | ----------------- |
| `typeof null` | `"object"` | A historical bug; check `x === null` |
| `==` coercion | `0 == ''` is `true` | Use `===` |
| `var` in loops | Callbacks all see the last value | `let` creates a binding per iteration |
| Losing `this` | `const f = obj.m; f()` | `this` is decided by the call; use arrows or `bind` |
| Default `sort` | `[10, 9, 1].sort()` → `[1, 10, 9]` | Pass a comparator |
| `0.1 + 0.2` | `0.30000000000000004` | Binary floating point; use integer minor units |
| Event loop order | `setTimeout(0)` vs `.then` | Microtasks drain first |
| Shallow copy | `{...obj}` shares nested objects | `structuredClone` or copy each level |
| `||` defaults | `0 || 10` → `10` | Use `??` |
| Arrow vs function | Arrows have no `this`, `arguments` or `new` | Use regular methods when you need them |
| `forEach` + `async` | Doesn't wait for the callbacks | Use `for...of` with `await`, or `Promise.all` |

---

## Part II — Platform Examples

Sections 10–15 compare JavaScript with the other languages and platforms in this book, and show where they meet.

---

## 10. JavaScript vs Kotlin

| Idea | JavaScript | Kotlin |
| ---- | ---------- | ------ |
| Typing | Dynamic | Static, inferred |
| Immutable binding | `const` | `val` |
| Value equality | `===` for primitives; no built-in for objects | `==` calls `equals()` |
| Identity | `===` for objects | `===` |
| Null handling | `?.`, `??` at runtime, no checks | `?.`, `?:`, enforced by the compiler |
| Async | Promises, `async`/`await` on one thread | Coroutines, `suspend`, any dispatcher |
| Immutable copy | `{ ...obj, field: v }` | `data class` `copy(field = v)` |

```kotlin
data class Payment(val id: String, val amountPaise: Long, val vpa: String? = null)

fun main() {
    val a = Payment("pay_1", 50_000)
    val b = a.copy()
    println(a == b)            // true  — structural equality (data class equals)
    println(a === b)           // false — different objects
    val updated = a.copy(amountPaise = 60_000)   // like { ...a, amountPaise: 60000 }
    println(updated.amountPaise)                 // 60000

    val handle = a.vpa?.substringBefore('@') ?: "unknown"   // like a.vpa?.split('@')[0] ?? 'unknown'
    println(handle)            // unknown

    val callbacks = mutableListOf<() -> Int>()
    for (i in 0 until 3) callbacks.add { i }    // each lambda captures its own i, like JS let
    println(callbacks.map { it() })             // [0, 1, 2]
}
```

What this shows:

* **Equality is flipped.** In Kotlin `==` means structural equality and `===` means identity. In JavaScript `===` means "same primitive value or same object" and there is no built-in structural equality for objects. Engineers switching languages get this wrong often.
* Kotlin's compiler refuses `a.vpa.length` because `vpa` might be null. JavaScript would throw a `TypeError` at runtime instead.
* `copy` and spread solve the same problem — immutable updates — which is exactly what both Compose state and React state need.

---

## 11. JavaScript vs Dart

Dart and JavaScript are close relatives: both are single-threaded per isolate/runtime, garbage-collected and event-loop driven, and both use `async`/`await`. The big difference is that Dart is **statically typed with sound null safety**.

```dart
class Payment {
  Payment(this.id, this.amountPaise, {this.vpa});
  final String id;
  final int amountPaise;
  final String? vpa;
}

Future<int> fetchBalance() async => 125000;

Future<void> main() async {
  final p = Payment('pay_1', 50000);
  print(p.vpa?.split('@').first ?? 'unknown');   // unknown — same ?. and ?? as JavaScript

  // print('500' + 20);  // compile error in Dart: no implicit coercion
  print('500' + 20.toString());                  // 50020 — only if you ask for it
  print(int.parse('500') + 20);                  // 520

  final balance = await fetchBalance();          // Future ≈ Promise
  print(balance);                                // 125000

  final callbacks = <int Function()>[];
  for (var i = 0; i < 3; i++) {
    callbacks.add(() => i);                      // Dart for-loops bind i per iteration
  }
  print(callbacks.map((f) => f()).toList());     // [0, 1, 2]
}
```

| Idea | JavaScript | Dart |
| ---- | ---------- | ---- |
| Deferred value | `Promise<T>` | `Future<T>` |
| Many values over time | async iterator / observable | `Stream<T>` |
| Parallel CPU work | Worker (web) / native module (RN) | `Isolate`, `compute()` |
| `'500' + 20` | `"50020"` | Compile error |
| Integers | `number` (double) or `BigInt` | `int` (64-bit on native) |

---

## 12. Android: The Event Loop vs the Main Looper

Android's main thread runs its own event loop: a **`Looper`** pulls messages from a **`MessageQueue`**, and a **`Handler`** posts work to it. `handler.postDelayed` is Android's `setTimeout`; `removeCallbacks` is `clearTimeout`.

```kotlin
import android.os.Handler
import android.os.Looper

/** Polls a payment's status every second on the main thread until stopped. */
class StatusPoller(private val check: () -> Boolean) {
    private val main = Handler(Looper.getMainLooper())
    private val tick = object : Runnable {
        override fun run() {
            if (!check()) main.postDelayed(this, 1_000)   // like setTimeout(tick, 1000)
        }
    }

    fun start() = main.post(tick)
    fun stop() = main.removeCallbacks(tick)               // like clearTimeout — call on destroy
}
```

```js
// The same poller in JavaScript
function startStatusPoller(check) {
  let id;
  const tick = () => { if (!check()) id = setTimeout(tick, 1000); };
  tick();
  return () => clearTimeout(id);           // cleanup, like removeCallbacks
}
```

How React Native uses Android's threads:

* The Android **main thread** runs native UI and touch input.
* A separate **JS thread** runs Hermes and its own event loop — so a slow JavaScript function freezes JS-driven updates while native scrolling may keep going.
* Native modules may run on background threads and resolve promises back on the JS thread.

> **Note:** both loops share the same lesson — never block the loop. On Android that produces an ANR dialog; on the JS thread it produces a frozen React UI.

---

## 13. Flutter: The Same Event Loop in Dart

Flutter's UI isolate runs a Dart event loop with the **same two-queue design** as JavaScript: a **microtask queue** that drains first, and an **event queue** for timers, I/O and input. The JavaScript puzzle from §6 behaves identically in Dart:

```dart
import 'dart:async';

void main() {
  print('A');
  Timer.run(() => print('B'));                 // event queue ≈ setTimeout(0)
  Future.value().then((_) {                    // microtask ≈ Promise.then
    print('C');
    scheduleMicrotask(() => print('E'));       // ≈ queueMicrotask
  });
  print('D');
}
// Output: A D C E B (one per line)
```

* Flutter engineers moving to React Native already know the model: `await` yields, microtasks starve the event queue, and heavy work belongs elsewhere.
* The difference is where heavy work goes: Flutter spawns an **isolate** (`compute()`), while React Native moves it to a **native module** or a worklet runtime, because the JS thread has no built-in parallel threads.

---

## 14. iOS: Running JavaScript from Swift

iOS ships **JavaScriptCore**, so Swift can run JavaScript directly with `JSContext`. React Native on iOS used JavaScriptCore before Hermes became the default, and the API is a clear way to see the language boundary.

```swift
import JavaScriptCore

guard let context = JSContext() else { fatalError("JavaScriptCore unavailable") }

context.exceptionHandler = { _, exception in
    print("JS error:", exception?.toString() ?? "unknown")
}

// Expose a Swift closure to JavaScript.
let nativeLog: @convention(block) (String) -> Void = { message in print("native log:", message) }
context.setObject(nativeLog, forKeyedSubscript: "nativeLog" as NSString)

context.evaluateScript("""
  function formatPaise(paise) { return '₹' + (paise / 100).toFixed(2); }
  nativeLog('loaded, typeof null is ' + typeof null);
""")

if let format = context.objectForKeyedSubscript("formatPaise"),
   let text = format.call(withArguments: [49_999])?.toString() {
    print(text)
}

context.evaluateScript("undefinedFunction()")
// Output:
// native log: loaded, typeof null is object
// ₹499.99
// JS error: ReferenceError: Can't find variable: undefinedFunction
```

What happens internally:

* JavaScript values cross into Swift as `JSValue` wrappers; numbers, strings and arrays are converted at the boundary.
* Swift objects are freed by **ARC** (reference counting), JavaScript objects by JavaScriptCore's **GC**. A Swift object captured strongly by JavaScript and holding the `JSContext` strongly creates a cycle neither side can break — the same kind of retain cycle described in [References](../../01-computer-science-foundations/06-references/README.md).
* JavaScript has no structs or value types; every object crossing into JS is shared by reference.

---

## 15. React Native: JavaScript on Hermes

In React Native, all of this chapter's rules run inside **Hermes** on the JS thread, and reach native code through **JSI** (the JavaScript Interface), a C++ API that lets JavaScript hold references to native objects and call them directly. The full architecture — Fabric, TurboModules, Codegen — is in [React Native](../../04-mobile-platform/react-native/README.md).

<!-- diagram: diagrams/12-hermes-jsi.mmd -->
```mermaid
flowchart TB
    subgraph JS["JS thread · Hermes heap"]
        C["components · state<br/>closures · promises"]
    end
    subgraph NA["native · Kotlin / Swift / C++ heap"]
        HO["host objects<br/>TurboModules · views"]
    end
    JS --> JSI["JSI<br/>direct C++ calls · no JSON"]
    JSI --> NA
    JS ~~~ NA
    GC["Hermes GC frees JS objects<br/>native side freed by ARC / JVM GC / C++"] ~~~ JSI
```

```jsx
import { useEffect, useState } from 'react';
import { AppState, Text } from 'react-native';

/**
 * Counts down a quiz timer, pausing while the app is in the background.
 * JSDoc types: checked by editors and `tsc --checkJs`, ignored at runtime.
 * @param {object} props
 * @param {number} props.seconds
 * @param {() => void} props.onDone
 */
export function QuizTimer({ seconds, onDone }) {
  const [left, setLeft] = useState(seconds);
  const [active, setActive] = useState(AppState.currentState === 'active');

  useEffect(() => {
    const sub = AppState.addEventListener('change', (state) => setActive(state === 'active'));
    return () => sub.remove();                      // cleanup: no leaked listener
  }, []);

  const finished = left <= 0;
  useEffect(() => {
    if (!active || finished) return undefined;
    const id = setInterval(() => setLeft((s) => s - 1), 1000);   // functional update: no stale closure
    return () => clearInterval(id);                 // cleanup on pause, unmount or re-run
  }, [active, finished]);

  useEffect(() => {
    if (left <= 0) onDone();
  }, [left, onDone]);

  return <Text accessibilityRole="timer">{left}s left</Text>;
}
```

What happens internally:

* The JSDoc comment gives editors (and `tsc --checkJs`) types without converting the file to TypeScript.
* `setInterval` asks the native side for a timer; each tick arrives as a macrotask on the JS thread.
* `setLeft((s) => s - 1)` uses a function so it never reads a **stale closure** — a `left` value captured by an older render.
* Each `useEffect` cleanup removes the listener or timer; without it, every mount adds another one that keeps the old component's closure reachable.
* `QuizTimer`, its state and closures live in the **Hermes heap**. The `<Text>` becomes a native view whose memory lives in the **native heap**, freed by the native platform, not by Hermes's GC.

---

## 16. FinTech Example

### PayFlow: Exact Amounts and Safe Retries

```js
/** Parses a rupee string like "499.99" into integer paise without floating point. */
function toPaise(text) {
  const match = /^(\d+)(?:\.(\d{1,2}))?$/.exec(text.trim());
  if (!match) throw new RangeError(`invalid amount: ${text}`);
  const [, rupees, fraction = ''] = match;
  const paise = Number(rupees) * 100 + Number(fraction.padEnd(2, '0'));
  if (!Number.isSafeInteger(paise)) throw new RangeError('amount too large');
  return paise;
}

const formatINR = (paise) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(paise / 100);

/** Retries a payment with the SAME idempotency key, so the server charges at most once. */
async function payWithRetry(send, { attempts = 3, baseDelayMs = 10 } = {}) {
  const idempotencyKey = crypto.randomUUID();
  for (let attempt = 1; ; attempt++) {
    try {
      return await send(idempotencyKey);
    } catch (e) {
      if (!e.retryable || attempt >= attempts) throw e;
      await new Promise((r) => setTimeout(r, baseDelayMs * 2 ** (attempt - 1)));
    }
  }
}

const tip = toPaise('500');
const fee = toPaise('20');
console.log(tip + fee, formatINR(tip + fee));          // → 52000 ₹520.00
console.log(toPaise('0.10') + toPaise('0.20') === toPaise('0.30'));   // → true

const keysSeen = new Set();
let calls = 0;
const flakyGateway = async (key) => {
  keysSeen.add(key);
  if (++calls < 3) throw Object.assign(new Error('timeout'), { retryable: true });
  return { status: 'captured' };
};
const result = await payWithRetry(flakyGateway);
console.log(result.status, calls, keysSeen.size);      // → captured 3 1
```

* Amounts are parsed from the **string** with a regular expression, so no floating-point value ever represents money; arithmetic happens on integers that are exact up to 2⁵³ − 1 paise.
* The retry loop reuses **one idempotency key** across attempts, so a request that reached the server before timing out isn't charged twice ([Idempotency](../../05-fintech/idempotency/README.md)).
* `await` inside `for` makes retries sequential; the exponential delay waits as a macrotask, so the UI stays responsive.

---

## 17. EdTech Example

### EduVerse: Quiz Results with Array Methods

```js
const answers = [
  { student: 'asha', question: 1, correct: true, ms: 4200 },
  { student: 'asha', question: 2, correct: false, ms: 9100 },
  { student: 'ravi', question: 1, correct: true, ms: 3000 },
  { student: 'ravi', question: 2, correct: true, ms: 5000 },
  { student: 'ravi', question: 2, correct: true, ms: 5000 },   // duplicate from an offline retry
];

// Deduplicate by a stable key (offline sync can resend the same answer).
const unique = [...new Map(answers.map((a) => [`${a.student}:${a.question}`, a])).values()];

const byStudent = unique.reduce((acc, { student, correct, ms }) => {
  const s = (acc[student] ??= { score: 0, totalMs: 0, attempted: 0 });
  s.score += correct ? 1 : 0;
  s.totalMs += ms;
  s.attempted++;
  return acc;
}, {});

const leaderboard = Object.entries(byStudent)
  .map(([name, { score, totalMs, attempted }]) => ({ name, score, avgSec: totalMs / attempted / 1000 }))
  .toSorted((a, b) => b.score - a.score || a.avgSec - b.avgSec);

console.log(unique.length);                      // → 4
console.log(leaderboard);
// → [ { name: 'ravi', score: 2, avgSec: 4 }, { name: 'asha', score: 1, avgSec: 6.65 } ]
```

* A `Map` keyed by `student:question` keeps the last answer per key, removing duplicates in O(n).
* `??=` (logical nullish assignment) creates each student's record only the first time.
* `toSorted` returns a new array, so the input data stays untouched — the same rule React state follows.

---

## 18. AI Example

### EduVerse AI Tutor: Streaming Tokens Without Flooding the UI

```js
/** Fake model stream: yields tokens over time, stops early when aborted. */
async function* tutorStream(tokens, signal) {
  for (const t of tokens) {
    if (signal.aborted) return;
    await new Promise((r) => setTimeout(r, 5));
    yield t;
  }
}

/** Batches tokens so the UI updates every `batchSize` tokens instead of on every token. */
async function renderStream(stream, onUpdate, batchSize = 3) {
  let text = '';
  let pending = 0;
  for await (const token of stream) {
    text += token;
    if (++pending === batchSize) { onUpdate(text); pending = 0; }
  }
  if (pending > 0) onUpdate(text);
  return text;
}

const controller = new AbortController();
const tokens = ['Photo', 'synthesis ', 'turns ', 'light ', 'into ', 'chemical ', 'energy.'];
let renders = 0;
const final = await renderStream(tutorStream(tokens, controller.signal), () => renders++);
console.log(final);            // → Photosynthesis turns light into chemical energy.
console.log(renders);          // → 3

const cancelled = new AbortController();
cancelled.abort();             // user closed the tutor sheet
console.log(await renderStream(tutorStream(tokens, cancelled.signal), () => {}));   // → (empty line)
```

* An **async generator** (`async function*`) produces values over time; `for await...of` consumes them, pausing at each `await` without blocking the thread.
* Batching cuts seven state updates to three. In React Native each update can trigger a re-render, so batching keeps the JS thread free for touch handling.
* The `AbortSignal` stops the stream when the user leaves, so no work or memory is spent on an answer nobody will read.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a JavaScript style guide for a large mobile codebase, you would ban `var` and `==` with lint rules, and require explicit conversions at every input boundary. |
| **Stripe** | If designing a JavaScript payments SDK, you would represent amounts as integers in the smallest currency unit and reuse one idempotency key across retries. |
| **Razorpay** | If designing a React Native checkout, you would keep the JS thread free during payment by moving cryptography and network work to native modules and awaiting their promises. |
| **PhonePe** | If designing a high-traffic React Native screen, you would audit `useEffect` cleanups and take Hermes heap snapshots before release to catch leaked listeners. |
| **Physics Wallah** | If designing a live-class chat, you would batch incoming socket messages into periodic state updates instead of re-rendering on every message. |
| **Teachmint** | If designing offline attendance sync, you would deduplicate queued records with a `Map` keyed by student and class, and await each upload sequentially with retries. |

---

## 20. Architecture Insight

A Staff Engineer treats JavaScript's flexibility as a risk to be fenced in by **conventions, tooling and boundaries**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Typing | Plain JavaScript — fast to start | TypeScript — safer refactors, compile-time checks |
| Equality | `==` — shorter | `===` — predictable (always choose this) |
| Async style | Callbacks — simple for one event | Promises / `async` — composable, catchable errors |
| Heavy work | On the JS thread — simple | Native module / worklet — keeps UI responsive |
| Numbers | `number` — fast, native | Integer minor units / `BigInt` / decimal strings — exact |
| Modules | CommonJS — dynamic | ESM — static, tree-shakable |

How experienced teams apply this:

* **Lint the dangerous parts away**: ESLint rules for `eqeqeq`, `no-var`, `no-floating-promises` (with TypeScript), and exhaustive hook dependencies.
* **Validate at the edges**: JSON from the network, native module results and user input are converted and checked once, at the boundary.
* **Budget the JS thread**: keep each task short; measure with the React Native DevTools profiler and treat long tasks as bugs.
* **Own cleanup**: every subscription, timer and request has a cancellation path tied to a lifecycle.
* **Track engine support**: know which ECMAScript features the shipped Hermes version supports before using them.

Experienced engineers ask:

> "When this function runs, what else is waiting for the thread — and what happens if this value is a string?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's JavaScript SDK receives amounts from merchants, adds fees and taxes, splits payments between parties and shows totals. The team must pick one representation for money used everywhere in the SDK.

**Should the team:**

* **Option A** — Use JavaScript `number` values in rupees (`499.99`), rounding with `toFixed(2)` for display?
* **Option B** — Use integer **minor units** (`49999` paise) everywhere, accept decimal **strings** at the API boundary, and format only for display?

<!-- diagram: diagrams/13-money-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow SDK<br/>amounts in JavaScript"] --> A
    Start --> B
    subgraph A["Option A — decimal number"]
        A1["499.99 as a double"] --> A2["0.1 + 0.2 ≠ 0.3<br/>rounding drift"]
    end
    subgraph B["Option B — integer minor units"]
        B1["49999 paise · safe integer"] --> B2["exact add · compare<br/>format only for display"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A looks natural, but `number` is a binary double. `0.1 + 0.2` isn't `0.3`, `(1.005).toFixed(2)` returns `"1.00"`, and splitting ₹100 three ways and adding the parts back can drift by a paisa. Each error is tiny, but in payments a one-paisa mismatch fails reconciliation, and equality checks between computed and server amounts fail unpredictably.

Option B makes every addition, subtraction and comparison exact, because integers up to 2⁵³ − 1 are exact in a double — enough for any realistic payment in paise. Parsing decimal strings into paise without ever creating a float (as in §16) closes the input gap. Formatting with `Intl.NumberFormat` happens only at the edge, for humans. Division (splits, percentages) needs an explicit rounding rule, which forces the team to decide who receives the leftover paisa.

Production payment SDKs choose **Option B**. Values that may exceed the safe-integer range — rare currencies with large units, aggregated ledgers — use `BigInt` or decimal strings handled by the server.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* JavaScript is a dynamically typed, garbage-collected, single-threaded language; in React Native it runs on Hermes and reaches native code through JSI.
* Use `const` and `let`, never `var`; block scope and per-iteration bindings prevent the loop-closure bug.
* Coercion is silent: use `===`, convert input explicitly, and prefer `??` over `||` for defaults.
* Objects inherit through the prototype chain; `class` is syntax over it, with real private `#fields`.
* Closures keep captured variables alive; `this` depends on how a function is called, and arrows inherit it.
* The event loop runs one task to completion, drains all microtasks, then takes one macrotask.
* Promises settle once; always `await` or `.catch()` them, and cancel with `AbortController`.
* Memory is freed by reachability; leaks come from forgotten listeners, timers, caches and closures.
* Numbers are doubles: store money as integer minor units.

**Next chapters:** [TypeScript](../typescript/README.md) · [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) · [React Native](../../04-mobile-platform/react-native/README.md)

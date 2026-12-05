# TypeScript

> **Volume 0 – Languages**
>
> *"Types are a conversation with your future self — and with every teammate who calls your code."*

---

## 1. Introduction

PayFlow's React Native SDK started as plain JavaScript. Its crash dashboard told a familiar story: the top errors were `undefined is not an object`, `x.map is not a function` and amounts that showed up as `NaN`. Each fix was small. The next one was always waiting.

The team migrated the SDK to **TypeScript** with `strict` mode on. The first compile reported hundreds of errors — every one a place where a value might be `undefined`, a string might be passed where a number was expected, or a payment status was misspelled. Fixing them removed most of those crash categories before the next release.

One crash survived. The backend renamed a response field from `amount` to `amountPaise`. The app's code said `const payment = (await res.json()) as Payment`, so the compiler trusted it, and at runtime `payment.amountPaise` was `undefined`. The checkout screen showed ₹NaN.

That last bug explains TypeScript in one sentence: **TypeScript checks your code, not your data.** Its types exist only at compile time and are erased before the app runs. Anything that enters from outside — network, storage, native modules, AI models — must still be checked at runtime.

This chapter builds on [JavaScript](../javascript/README.md). It explains how TypeScript's type system works, how to model mobile app state with it, how to type React Native components and native modules, and where types stop protecting you.

<!-- diagram: diagrams/01-pipeline.mmd -->
```mermaid
flowchart TB
    S[".ts / .tsx source"] --> C["tsc --noEmit<br/>type check only · CI + editor"]
    S --> B["Metro + Babel<br/>strip types · no checking"]
    C --> E["errors block the merge"]
    B --> J["plain JavaScript bundle"]
    J --> H["Hermes runs it<br/>zero types at runtime"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what static types catch, and why TypeScript types are erased at runtime.
* Use structural typing, inference, unions and narrowing confidently.
* Model state with literal and discriminated unions, with exhaustive checks.
* Choose between interfaces and type aliases, and between enums and union literals.
* Write generics with constraints and use utility types such as `Partial`, `Pick` and `Record`.
* Prefer `unknown` over `any`, enable `strict` mode, and handle `null` safely.
* Write declaration files and type third-party and native modules.
* Type React Native components and hooks.
* Validate external data instead of casting it.

---

## 2. Why Was TypeScript Invented?

### The Problem: JavaScript at Scale

By 2010 teams were writing JavaScript applications with hundreds of thousands of lines. JavaScript's dynamic typing made small scripts quick to write, but large codebases painful to change: renaming a field meant searching text and hoping, editors couldn't autocomplete reliably, and many bugs appeared only when a user hit a specific path.

### Microsoft's Answer: A Typed Superset

Microsoft released TypeScript in 2012, designed by Anders Hejlsberg (who also designed C#). Its key decisions:

* **Superset of JavaScript.** Every JavaScript program is (almost) a valid TypeScript program, so teams can migrate one file at a time.
* **Types are erased.** The compiler removes types and emits ordinary JavaScript, so there is no runtime library and no runtime cost.
* **Structural, gradual typing.** Types describe the shapes JavaScript programs already use, and `any` lets untyped code coexist with typed code.
* **Tooling first.** The same compiler powers editor autocomplete, go-to-definition and safe renames.

### Adoption in Mobile

| Year | Milestone | Why it matters |
| ---- | --------- | -------------- |
| 2012 | TypeScript 0.8 | Typed JavaScript with no runtime |
| 2014 | Flow (Meta) | A competing type checker; React Native code used Flow for years |
| 2016 | TypeScript 2.0, `strictNullChecks`, `@types` | `null` safety and community type definitions (DefinitelyTyped) |
| 2020s | Most React and React Native libraries ship types | Typed APIs become the default expectation |
| 2023 | React Native 0.71 | New projects are TypeScript by default |

> **Clarification:** TypeScript doesn't make JavaScript faster or change how it runs. A TypeScript app and the equivalent JavaScript app execute identical code on Hermes. The benefit is entirely at development time.

---

## 3. Problem Statement

> **How can engineers catch type errors in a dynamically typed language before users do — without a runtime cost — and what must still be checked at runtime?**

### EduVerse

EduVerse's quiz engine has multiple-choice, true/false and numeric questions, each with different fields. Its AI tutor returns JSON that may not match the expected shape. Its offline queue stores records written by older app versions.

### PayFlow

PayFlow's SDK exposes a public API to merchants, wraps a native module for secure key storage, and models a payment as a state machine: idle, processing, succeeded, failed. A missed state or a mistyped amount is a financial bug.

### Engineering Challenge

| Application | Without types | With TypeScript |
| ----------- | ------------- | --------------- |
| Messaging App | `message.sender.name` crashes when `sender` is null | Compile error until `null` is handled |
| Video Streaming | Player states misspelled (`'buffring'`) | Literal union rejects unknown states |
| FinTech App | New payment status not handled in UI | Exhaustive switch fails to compile |
| EdTech App | Question renderer reads a field another kind lacks | Discriminated union narrows each kind |
| AI Assistant | Model returns malformed JSON | Still a runtime problem — must validate |

Engineers must decide:

* How strict should the compiler be, and how do we migrate existing code?
* How do we model state so impossible combinations can't be represented?
* Where are the boundaries where data enters, and how is it validated there?
* How are JavaScript libraries and native modules typed?

---

## 4. Internal Working

### The Compiler Pipeline

1. The TypeScript compiler (`tsc`) **parses** `.ts` and `.tsx` files into syntax trees.
2. The **binder** connects each name to its declaration.
3. The **checker** computes the type of every expression and reports errors.
4. The **emitter** removes type syntax and writes JavaScript (and optionally `.d.ts` declaration files).

In React Native, **Babel** (inside Metro) strips types file by file **without checking them** — that's why a type error doesn't stop the app from running in development. Type checking runs separately: in the editor, and with `tsc --noEmit` in CI.

### Basic Annotations

```ts
let lessonCount: number = 12;
const title: string = 'Algebra';
const tags: string[] = ['math', 'grade-8'];
const best: [string, number] = ['quiz-3', 95];          // tuple: fixed length and types

function fee(amountPaise: number, ratePercent = 2): number {
  return Math.round((amountPaise * ratePercent) / 100);
}

const onDone: (score: number) => void = (score) => console.log('score', score);

console.log(fee(50_000), title, tags.length, best[0], lessonCount);   // → 1000 Algebra 2 quiz-3 12
onDone(95);                                                           // → score 95
// @ts-expect-error — Argument of type 'string' is not assignable to parameter of type 'number'.
fee('500');
```

* Annotations come after the name: `name: Type`. Parameters with defaults get their type from the default.
* `// @ts-expect-error` marks a line that **must** produce a type error. This book uses it to show errors; real code uses it sparingly, because it also hides the error message.

### Structural Typing

TypeScript compares types by **structure** (their properties), not by name. If a value has every property a type requires, it's compatible — no `implements` needed. Kotlin, Swift and Dart classes are **nominal**: compatibility requires declaring the type by name.

<!-- diagram: diagrams/02-structural.mmd -->
```mermaid
flowchart TB
    T["interface Refundable<br/>id · amountPaise"] --> Q{"does the value have<br/>id and amountPaise?"}
    Q -->|"yes"| OK["assignable<br/>no implements needed"]
    Q -->|"no"| ERR["compile error"]
    K["Kotlin · Swift · Dart classes"] --> N["nominal: must declare<br/>the type by name"]
```

```ts
interface Refundable {
  id: string;
  amountPaise: number;
}

class CardPayment {
  constructor(public id: string, public amountPaise: number, public last4: string) {}
}

function refund(p: Refundable): string {
  return `refund ${p.id} ${p.amountPaise}`;
}

console.log(refund(new CardPayment('pay_1', 5_000, '4242')));   // → refund pay_1 5000

const fromJson = { id: 'pay_2', amountPaise: 700, source: 'upi' };
console.log(refund(fromJson));                                  // → refund pay_2 700

// @ts-expect-error — Object literal may only specify known properties ('source').
refund({ id: 'pay_3', amountPaise: 1, source: 'upi' });
```

* `CardPayment` never mentions `Refundable`, yet it's accepted: it has the right shape.
* Extra properties are fine when passing an existing variable, but an **object literal** written directly at the call gets an **excess property check**, because an unknown key there is usually a typo.

### Type Inference

You rarely need to annotate everything. The compiler **infers** types from initial values, return statements and context.

<!-- diagram: diagrams/03-inference.mmd -->
```mermaid
flowchart TB
    I["type inference"] --> V["from initialisers<br/>let n = 5 → number"]
    I --> R["from return statements<br/>function result"]
    V ~~~ C["const s = 'upi' → 'upi'<br/>let s = 'upi' → string"]
    R ~~~ X["from context<br/>callback params in .map"]
    I --> C
    I --> X
```

```ts
let method = 'upi';                                   // string (let can change, so it widens)
const fixed = 'upi';                                  // 'upi'  (const can't, so it keeps the literal)
const config = { retries: 3, mode: 'live' };          // { retries: number; mode: string }
const frozen = { retries: 3, mode: 'live' } as const; // { readonly retries: 3; readonly mode: 'live' }
const doubled = [100, 250].map((n) => n * 2);         // n: number from context → number[]

function total(items: { pricePaise: number }[]) {     // return type inferred as number
  return items.reduce((sum, i) => sum + i.pricePaise, 0);
}

console.log(typeof method, fixed, doubled, total([{ pricePaise: 300 }]), config.mode, frozen.mode);
// → string upi [ 200, 500 ] 300 live live

// @ts-expect-error — Cannot assign to 'retries' because it is a read-only property.
frozen.retries = 5;
```

> **Note:** `as const` is compile-time only. It doesn't call `Object.freeze`, so the assignment above would still succeed at runtime if the error were ignored. Annotate function **parameters** and **public return types**; let inference handle local variables.

### Unions and Narrowing

A **union type** (`A | B`) means "one of these". You can only use what all members share until you **narrow** the type with a runtime check. The compiler follows `if`, `switch`, `return` and `throw` to know the type in each branch — this is **control-flow analysis**.

```ts
class PaymentError extends Error {
  constructor(message: string, public readonly code: string) {
    super(message);
  }
}

function describe(value: string | number | null): string {
  if (value === null) return 'missing';               // value: null
  if (typeof value === 'string') return value.trim(); // value: string
  return value.toFixed(2);                            // value: number
}

type Card = { kind: 'card'; last4: string };
type Upi = { kind: 'upi'; vpa: string };

function display(m: Card | Upi): string {
  return 'last4' in m ? `•••• ${m.last4}` : m.vpa;    // 'in' narrows by property
}

function isPaymentError(e: unknown): e is PaymentError {   // custom type guard
  return e instanceof PaymentError;
}

console.log(describe(null), describe('  ok '), describe(4.5));   // → missing ok 4.50
console.log(display({ kind: 'upi', vpa: 'riya@upi' }));           // → riya@upi
try {
  throw new PaymentError('declined', 'CARD_DECLINED');
} catch (e) {
  if (isPaymentError(e)) console.log(e.code);                     // → CARD_DECLINED
}
```

| Narrowing check | Narrows to |
| --------------- | ---------- |
| `x === null`, `x !== undefined` | Removes or keeps `null` / `undefined` |
| `typeof x === 'string'` | Primitive types |
| `x instanceof PaymentError` | Class instances |
| `'last4' in x` | Members that have the property |
| `x.kind === 'card'` | The member with that literal (discriminant) |
| `function isX(v): v is X` | Whatever your guard function proves |

### Literal and Discriminated Unions

A **literal type** is a single exact value: `'idle'`, `404`, `true`. A union of literals is a closed set of allowed values — TypeScript's lightweight enum.

A **discriminated union** (also called a tagged union) is a union of object types that share one literal property, the **discriminant**. Checking it tells the compiler exactly which member you have. It's the TypeScript equivalent of Kotlin sealed classes and Swift enums with associated values.

<!-- diagram: diagrams/05-discriminated-union.mmd -->
```mermaid
flowchart TB
    P["PaymentState"] --> I["status: 'idle'"]
    P --> L["status: 'processing'<br/>attempt"]
    I ~~~ S["status: 'succeeded'<br/>receiptId"]
    L ~~~ F["status: 'failed'<br/>error · retryable"]
    P --> S
    P --> F
    S --> W["switch on state.status"]
    F --> W
    W --> D["default: const x: never = state<br/>new member → compile error"]
```

```ts
type PaymentState =
  | { status: 'idle' }
  | { status: 'processing'; attempt: number }
  | { status: 'succeeded'; receiptId: string }
  | { status: 'failed'; error: string; retryable: boolean };

function buttonLabel(state: PaymentState): string {
  switch (state.status) {
    case 'idle':
      return 'Pay now';
    case 'processing':
      return `Processing (attempt ${state.attempt})…`;     // attempt exists only here
    case 'succeeded':
      return `Paid · ${state.receiptId}`;
    case 'failed':
      return state.retryable ? `Retry · ${state.error}` : state.error;
    default: {
      const unreachable: never = state;                     // compile error if a case is missing
      return unreachable;
    }
  }
}

console.log(buttonLabel({ status: 'processing', attempt: 2 }));                    // → Processing (attempt 2)…
console.log(buttonLabel({ status: 'failed', error: 'timeout', retryable: true }));  // → Retry · timeout

// @ts-expect-error — Object literal may only specify known properties ('receiptId' isn't in the 'processing' member).
const bad: PaymentState = { status: 'processing', receiptId: 'r1' };
```

* Impossible states can't be built: a `processing` payment can't carry a `receiptId`, and a `failed` one must carry an `error`. Compare that with one object full of optional fields, where every combination is allowed.
* The `never` assignment is an **exhaustiveness check**. When someone adds `{ status: 'refunded' }`, every switch that forgot it stops compiling:

```ts
type State = { status: 'idle' } | { status: 'refunded'; refundId: string };

function label(state: State): string {
  switch (state.status) {
    case 'idle':
      return 'Pay now';
    default: {
      // @ts-expect-error — Type '{ status: "refunded"; refundId: string; }' is not assignable to type 'never'.
      const unreachable: never = state;
      return unreachable;
    }
  }
}
console.log(label({ status: 'idle' }));   // → Pay now
```

### Interfaces vs Type Aliases

Both name a type. They overlap for object shapes and differ at the edges.

<!-- diagram: diagrams/06-interface-vs-type.mmd -->
```mermaid
flowchart TB
    subgraph IF["interface"]
        I1["object shapes"] --> I2["extends · declaration merging"]
        I2 --> I3["good for public APIs<br/>and library augmentation"]
    end
    subgraph TA["type alias"]
        T1["any type"] --> T2["unions · tuples · mapped<br/>conditional types"]
        T2 --> T3["good for state, results<br/>and composition"]
    end
    IF ~~~ TA
```

```ts
interface Lesson {
  id: string;
  title: string;
}
interface VideoLesson extends Lesson {               // extension
  durationSec: number;
}
interface Lesson {                                   // declaration merging: adds a field
  locale?: string;
}

type Quiz = { id: string; questions: number };
type TimedQuiz = Quiz & { limitSec: number };        // intersection
type Content = VideoLesson | TimedQuiz;              // unions need a type alias
type Point = [x: number, y: number];                 // so do tuples

const v: VideoLesson = { id: 'l1', title: 'Fractions', durationSec: 600, locale: 'hi-IN' };
const items: Content[] = [v, { id: 'q1', questions: 10, limitSec: 300 }];
const p: Point = [3, 4];
console.log(items.length, v.locale, p[0] + p[1]);    // → 2 hi-IN 7
```

| Use | Prefer |
| --- | ------ |
| Public object shapes, class contracts, library types others may extend | `interface` |
| Unions, tuples, function types, mapped and conditional types | `type` |
| Augmenting a library's types (for example a theme) | `interface` (merging) |

> **Rule of thumb:** pick one style for object shapes and be consistent. Many React Native codebases use `type` for props and state, and `interface` for public SDK contracts.

### Generics and Constraints

A **generic** is a type parameter — a placeholder filled in at each use, like `List<T>` in Kotlin. A **constraint** (`T extends X`) limits which types may be used and lets the function rely on `X`'s properties.

<!-- diagram: diagrams/07-generics.mmd -->
```mermaid
flowchart TB
    G["function latest&lt;T extends { updatedAt: number }&gt;"] --> C1["call with Lesson[]<br/>T = Lesson"]
    G --> C2["call with Payment[]<br/>T = Payment"]
    C1 --> R1["returns Lesson"]
    C2 --> R2["returns Payment"]
    G --> X["call with string[]<br/>compile error: no updatedAt"]
```

```ts
/** Returns the most recently updated item, or undefined for an empty list. */
function latest<T extends { updatedAt: number }>(items: readonly T[]): T | undefined {
  let best: T | undefined;
  for (const item of items) if (!best || item.updatedAt > best.updatedAt) best = item;
  return best;
}

/** Reads one property with its exact type. */
function prop<T, K extends keyof T>(obj: T, key: K): T[K] {
  return obj[key];
}

type Result<T, E = Error> = { ok: true; value: T } | { ok: false; error: E };

async function attempt<T>(fn: () => Promise<T>): Promise<Result<T>> {
  try {
    return { ok: true, value: await fn() };
  } catch (e) {
    return { ok: false, error: e instanceof Error ? e : new Error(String(e)) };
  }
}

const lessons = [{ id: 'a', updatedAt: 5 }, { id: 'b', updatedAt: 9 }];
const newest = latest(lessons);                        // T inferred as { id: string; updatedAt: number }
console.log(newest?.id, prop({ amountPaise: 500 }, 'amountPaise'));   // → b 500

const r = await attempt(async () => { throw new Error('offline'); });
console.log(r.ok ? r.value : r.error.message);         // → offline

// @ts-expect-error — Type 'string' is not assignable to type '{ updatedAt: number; }'.
latest(['x']);
```

* `keyof T` is the union of `T`'s keys; `T[K]` is the type of that property. Together they make `prop(payment, 'amountPaise')` return `number`, and `prop(payment, 'amont')` a compile error.
* Generics are erased like all types: at runtime `latest` is one ordinary function.

### Utility Types

TypeScript ships **utility types** that derive new types from existing ones. Deriving instead of copying keeps related types in sync when the model changes.

<!-- diagram: diagrams/08-utility-types.mmd -->
```mermaid
flowchart TB
    M["Payment<br/>id · amountPaise · status · vpa"] --> P["Partial&lt;Payment&gt;<br/>all optional · patch body"]
    M --> K["Pick&lt;Payment, 'id' | 'status'&gt;<br/>list row"]
    P ~~~ O["Omit&lt;Payment, 'id'&gt;<br/>create request"]
    K ~~~ R["Readonly&lt;Payment&gt;<br/>no reassignment"]
    M --> O
    M --> R
```

```ts
type Payment = {
  id: string;
  amountPaise: number;
  status: 'pending' | 'captured' | 'refunded';
  vpa?: string;
};

type PaymentPatch = Partial<Payment>;                      // every field optional
type CreatePayment = Omit<Payment, 'id' | 'status'>;       // request body
type PaymentRow = Pick<Payment, 'id' | 'status'>;          // list item
type FrozenPayment = Readonly<Payment>;                    // no reassignment
type Complete = Required<Payment>;                         // vpa no longer optional
type CountByStatus = Record<Payment['status'], number>;    // { pending: number; captured: number; refunded: number }

function createPayment(body: CreatePayment): Payment {
  return { ...body, id: 'pay_9', status: 'pending' };
}
type Created = ReturnType<typeof createPayment>;           // Payment
type CreateArgs = Parameters<typeof createPayment>;        // [body: CreatePayment]
type Loaded = Awaited<Promise<Payment[]>>;                 // Payment[]
type Present = NonNullable<string | null | undefined>;     // string

const counts: CountByStatus = { pending: 2, captured: 5, refunded: 0 };
const patch: PaymentPatch = { status: 'refunded' };
const row: PaymentRow = { id: 'pay_1', status: 'captured' };
const created: Created = createPayment({ amountPaise: 900 });
console.log(created.status, counts.captured, patch.status, row.id);   // → pending 5 refunded pay_1
```

| Utility | Produces |
| ------- | -------- |
| `Partial<T>` / `Required<T>` | All properties optional / required |
| `Readonly<T>` | All properties `readonly` (shallow, compile-time only) |
| `Pick<T, K>` / `Omit<T, K>` | Keep / drop the listed keys |
| `Record<K, V>` | An object with keys `K` and values `V` |
| `ReturnType<F>` / `Parameters<F>` | A function's return type / parameter tuple |
| `Awaited<T>` | The value inside a Promise |
| `NonNullable<T>` | `T` without `null` and `undefined` |
| `Exclude<U, X>` / `Extract<U, X>` | Union members removed / kept |

### `unknown` vs `any` vs `never`

* **`any`** turns type checking off for that value. It can be assigned to and from anything, and every operation on it compiles. One `any` spreads silently through everything it touches.
* **`unknown`** also accepts any value, but you can't use it until you narrow it. It's the safe type for data whose shape you don't know yet.
* **`never`** has no values. It's the type of a function that always throws, and of a branch that can't happen.

<!-- diagram: diagrams/09-any-unknown-never.mmd -->
```mermaid
flowchart TB
    U["unknown · top type<br/>holds anything · must narrow first"] --> T["string · number · Payment · ..."]
    T --> N["never · bottom type<br/>no values · impossible branch"]
    A["any · escape hatch<br/>assignable both ways · no checks"] -.->|"disables checking"| T
```

```ts
const loose: any = JSON.parse('{"amount": "500"}');
const wrongTotal: number = loose.amountPaise + 20;      // compiles — any checks nothing
console.log(wrongTotal);                                 // → NaN

const safe: unknown = JSON.parse('{"amountPaise": 500}');
// @ts-expect-error — 'safe' is of type 'unknown'.
safe.amountPaise;

if (typeof safe === 'object' && safe !== null && 'amountPaise' in safe && typeof safe.amountPaise === 'number') {
  console.log(safe.amountPaise + 20);                    // → 520
}

function fail(message: string): never {
  throw new Error(message);
}
```

> **Rule:** treat `any` as a bug to be removed. Use `unknown` at boundaries, then narrow or validate. Enable the ESLint rule `@typescript-eslint/no-explicit-any` so new `any`s need a justification.

### `strict` Mode and Null Checks

`"strict": true` in `tsconfig.json` turns on a family of checks. The most important is **`strictNullChecks`**: `null` and `undefined` become their own types, so `string` no longer silently includes them.

<!-- diagram: diagrams/10-strict-null.mmd -->
```mermaid
flowchart TB
    F["users.find(...)<br/>User | undefined"] --> Q{"handled?"}
    Q -->|"if (user) / ?. / ??"| OK["User · safe to use"]
    Q -->|"user.name directly"| E["compile error<br/>possibly undefined"]
    Q -->|"user!.name"| B["compiles · may crash<br/>you promised it exists"]
```

```ts
interface User {
  id: string;
  name: string;
  nickname?: string;                                     // string | undefined
}

const users: User[] = [{ id: 'u1', name: 'Asha' }];
const found = users.find((u) => u.id === 'u2');         // User | undefined

function badGreeting(): string {
  // @ts-expect-error — 'found' is possibly 'undefined'.
  return found.name;
}

const greeting = found ? `Hi ${found.name}` : 'Hi guest';   // narrowed by the check
const nick = users[0]?.nickname ?? users[0]?.name ?? 'friend';
console.log(greeting, nick);                                // → Hi guest Asha
```

| `strict` flag | What it catches |
| ------------- | --------------- |
| `strictNullChecks` | Using a value that may be `null` / `undefined` |
| `noImplicitAny` | Parameters and variables silently typed `any` |
| `strictFunctionTypes` | Unsafe function parameter assignments |
| `strictPropertyInitialization` | Class fields never assigned in the constructor |
| `useUnknownInCatchVariables` | `catch (e)` gives `unknown`, not `any` |
| `alwaysStrict` | Emits `"use strict"` in every file |

Worth enabling beyond `strict`: **`noUncheckedIndexedAccess`** (makes `arr[i]` and `record[key]` include `undefined`, because the index may be missing) and **`exactOptionalPropertyTypes`**.

> **Note:** the **non-null assertion** `value!` tells the compiler "trust me, this isn't null". If you're wrong, the app crashes exactly as in JavaScript. Treat it like Kotlin's `!!`: avoid it in production code.

### Enums vs Union Literals

```ts
enum Status { Pending, Captured }                       // numeric enum
enum Method { Upi = 'UPI', Card = 'CARD' }              // string enum

type MethodLiteral = 'UPI' | 'CARD';                    // union literal: no runtime code
const METHODS = ['UPI', 'CARD'] as const;               // runtime list + type from one source
type MethodFromList = (typeof METHODS)[number];         // 'UPI' | 'CARD'

console.log(Status.Captured, Status[1], Method.Upi);    // → 1 Captured UPI
console.log(Object.keys(Status));                       // → [ '0', '1', 'Pending', 'Captured' ]

const m: MethodFromList = 'CARD';
const isMethod = (s: string): s is MethodLiteral => (METHODS as readonly string[]).includes(s);
console.log(m, isMethod('UPI'), isMethod('CASH'));       // → CARD true false

// @ts-expect-error — Type '"UPI"' is not assignable to type 'Method' (string enums are nominal).
const fromString: Method = 'UPI';
```

| | `enum` | Union of literals |
| - | ------ | ----------------- |
| Runtime code | Emits an object (numeric enums also emit a reverse mapping) | None |
| Assign a raw string | Not allowed for string enums | Allowed if the value matches |
| JSON from the API | Needs mapping or casting | Matches directly |
| Iterate values | `Object.values` (numeric enums mix in names) | Derive from an `as const` array |
| Erasable syntax | No — needs a transform | Yes |

Most React Native codebases prefer **union literals** (with an `as const` array when a runtime list is needed): they match JSON directly and emit no code. Enums are fine when a team prefers named members, but string enums are safer than numeric ones.

> **Note:** because enums generate code, tools that only *strip* types — such as Node.js's built-in type stripping, or the `erasableSyntaxOnly` compiler option — reject them. Babel in React Native transforms them, so they do work in apps.

### Declaration Files

A **declaration file** (`.d.ts`) describes the types of code TypeScript can't see: JavaScript libraries, globals and native modules. It contains only types, no implementations, and the compiler **trusts** it.

<!-- diagram: diagrams/11-declaration-files.mmd -->
```mermaid
flowchart TB
    APP["app .tsx code"] --> DT["@types/x or bundled .d.ts<br/>JavaScript libraries"]
    APP --> LD["your own .d.ts<br/>declare module 'legacy-sdk'"]
    DT ~~~ SP["Codegen spec .ts<br/>TurboModule interface"]
    LD ~~~ NAT["generated Kotlin / ObjC++<br/>native glue"]
    APP --> SP
    SP --> NAT
```

* Libraries written in TypeScript bundle their own `.d.ts` files.
* Libraries written in JavaScript get community types from **DefinitelyTyped**, installed as `@types/<name>`.
* For anything else, write your own:

```ts
// types/legacy-analytics.d.ts — types for an untyped JavaScript SDK
declare module 'legacy-analytics' {
  export interface TrackOptions {
    userId?: string;
    immediate?: boolean;
  }
  export function track(event: string, props?: Record<string, string | number>, options?: TrackOptions): void;
}

// types/globals.d.ts — a global injected by a debug build
export {};
declare global {
  var __PAYFLOW_SANDBOX__: boolean | undefined;
}
```

```ts
// usage in app code
import { track } from 'legacy-analytics';

track('checkout_opened', { amountPaise: 52_000 }, { immediate: true });
if (globalThis.__PAYFLOW_SANDBOX__) track('sandbox_mode');
```

> **Clarification:** a wrong declaration file is worse than none — it makes the compiler confidently wrong. Keep hand-written declarations small, and test them against the real library. For React Native **native modules**, the New Architecture's **Codegen** reads a TypeScript spec and generates the native glue, so the TypeScript types and the Kotlin/Objective-C++ signatures can't drift apart (§12).

---

## 5. Type Representation: What Exists at Runtime

TypeScript types are **erased**. The emitted JavaScript contains no interfaces, type aliases, annotations or generics. This input:

```ts
interface Lesson {
  id: string;
  minutes: number;
}
type Level = 'easy' | 'hard';
enum Status { Draft, Live }

class Course {
  constructor(public readonly id: string, private lessons: Lesson[] = []) {}
  add(lesson: Lesson): number {
    return this.lessons.push(lesson);
  }
}

function pick<T>(items: T[], level: Level): T | undefined {
  return level === 'easy' ? items[0] : items.at(-1);
}

const course = new Course('c1');
console.log(course.add({ id: 'l1', minutes: 9 }), pick([1, 2, 3], 'hard'), Status.Live);   // → 1 3 1
```

compiles (with `tsc --target es2022`) to:

```js
var Status;
(function (Status) {
    Status[Status["Draft"] = 0] = "Draft";
    Status[Status["Live"] = 1] = "Live";
})(Status || (Status = {}));
class Course {
    id;
    lessons;
    constructor(id, lessons = []) {
        this.id = id;
        this.lessons = lessons;
    }
    add(lesson) {
        return this.lessons.push(lesson);
    }
}
function pick(items, level) {
    return level === 'easy' ? items[0] : items.at(-1);
}
const course = new Course('c1');
console.log(course.add({ id: 'l1', minutes: 9 }), pick([1, 2, 3], 'hard'), Status.Live); // → 1 3 1
```

| TypeScript construct | At runtime |
| -------------------- | ---------- |
| `interface`, `type`, annotations, generics | Gone |
| `as`, `!`, `satisfies`, `as const` | Gone (no check, no conversion) |
| `private` / `readonly` / `public` modifiers | Gone — only `#private` fields are enforced |
| Parameter properties (`constructor(public id)`) | Become assignments |
| `enum` | An object (with reverse mapping for numeric members) |
| `class` | A real JavaScript class |

**Consequences:**

* You can't ask "is this value a `Lesson`?" at runtime (`value instanceof Lesson` doesn't compile for an interface). You check its properties, or use a validator.
* `private` fields are readable at runtime and in the debugger; use `#field` for real privacy.
* Generic type arguments don't exist at runtime: `parse<Payment>(json)` can't validate anything unless you also pass a runtime schema.

> **Runtime caveat:** compare this with the platform languages. Kotlin/JVM also erases generic arguments (`List<String>` is `List` at runtime) but keeps classes nominal and checks casts. Dart keeps generic types at runtime (`list is List<int>` works). Swift keeps full type information. TypeScript keeps **nothing**.

---

## 6. Step-by-Step Execution: How the Checker Narrows

Follow the compiler through one function. Narrowing is the core skill for reading TypeScript errors.

```ts
type Amount = string | number | null;

function toPaise(amount: Amount): number {
  if (amount === null) {
    return 0;
  }
  if (typeof amount === 'string') {
    const n = Number(amount);
    return Math.round(n * 100);
  }
  return Math.round(amount * 100);
}

console.log(toPaise(null), toPaise('4.5'), toPaise(12));   // → 0 450 1200
```

<!-- diagram: diagrams/04-narrowing.mmd -->
```mermaid
flowchart TB
    U["value: string | number | null"] --> N{"value === null?"}
    N -->|"yes"| A["branch type: null"]
    N -->|"no"| T{"typeof value === 'string'?"}
    T -->|"yes"| S["branch type: string"]
    T -->|"no"| M["branch type: number"]
```

**Step 1:** At the start of the body, `amount` has its declared type: `string | number | null`. Calling `amount.toFixed()` here would be an error, because `null` and `string` lack it.

**Step 2:** `if (amount === null)` splits the flow. Inside the `true` branch, `amount` is `null`. The branch ends with `return`, so that path is finished.

**Step 3:** After the `if`, the compiler knows the `null` path returned. `amount` is now `string | number`.

**Step 4:** `typeof amount === 'string'` splits again. Inside, `amount` is `string`, so `Number(amount)` is the explicit conversion the compiler expects. That branch also returns.

**Step 5:** On the last line, only `number` remains. `amount * 100` type-checks.

**Step 6:** The compiler also checks that every path returns a `number`. If you deleted the final `return`, it would report that the function lacks an ending return statement, because the `number` case would return `undefined`.

**Step 7:** Babel strips the annotations and the emitted function is the same JavaScript you would have written by hand. All the safety happened before the app ran.

> **Note:** the multiply-and-round here is for illustration. Real money parsing should avoid floating point entirely — see [JavaScript §16](../javascript/README.md#16-fintech-example).

---

## 7. Compile-Time Cost

TypeScript has **zero runtime cost** for types, but type checking takes time on developer machines and in CI. Knowing what makes it slow keeps a large React Native monorepo fast to build.

| Work | Typical cost | Why it grows |
| ---- | -----------: | ------------ |
| Checking ordinary code | ~O(n) in code size | Each expression is checked roughly once |
| Assigning to a large union | O(members) | Each member may be compared |
| Comparing two large unions | Up to O(m × n) | Pairwise compatibility checks |
| Deep recursive / conditional types | Can be exponential | Each level expands more types; the compiler has depth limits |
| `--incremental` rebuild | ~O(changed files and their dependents) | Reuses saved results in `.tsbuildinfo` |
| Babel type stripping | O(n), no checking | Removes syntax only |

**Best and worst case.** A typical app file checks in milliseconds (approximate). The worst cases come from clever types — deeply nested mapped and conditional types, or unions of thousands of string literals — which can make the editor lag and CI take minutes.

**Keeping it fast:**

* Run `tsc --noEmit --incremental` in CI, and use **project references** to split a monorepo into packages checked separately.
* Annotate exported function return types: the checker and editors don't have to re-infer them for every caller.
* Use `tsc --extendedDiagnostics` or `--generateTrace` to find slow files.
* Set `skipLibCheck: true` to skip re-checking every `.d.ts` in `node_modules`.

---

## 8. Runtime Footprint and Memory

Because types are erased, TypeScript adds **no bytes and no work** to the shipped bundle for interfaces, aliases and generics. A few things do have a runtime footprint:

| Item | Runtime cost |
| ---- | ------------ |
| Interfaces, types, annotations | None |
| `enum` | A small object per enum, created at module load |
| Classes with parameter properties | Same as the equivalent hand-written JS |
| Downlevelled syntax (old `target`) | Helper code; in React Native, Babel and Hermes decide this |
| Runtime validation libraries (zod, valibot, …) | Bundle size plus parse time per validated value |
| `tsc` itself | Memory on developer machines and CI, not on the device |

Runtime memory behaviour — heap, garbage collection, leaks — is exactly the same as JavaScript; see [JavaScript §8](../javascript/README.md#8-memory-and-garbage-collection) and [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md).

> **Note:** validation is the one place you deliberately pay at runtime for type safety. Validate once, at the boundary, and pass the typed result inward — not on every render.

---

## 9. Advantages, Risks and Pitfalls

**Advantages:**

* Whole categories of runtime errors — `undefined` access, wrong argument types, misspelled fields — become compile errors.
* Safe refactoring: renaming a field updates or flags every use.
* Editors offer accurate autocomplete and inline documentation.
* Discriminated unions model state machines so impossible states can't be built.
* Types document APIs, especially SDKs used by other teams.
* Zero runtime cost, and gradual adoption one file at a time.

**Risks:**

* **False confidence** — types describe intent, not reality; external data can still be wrong.
* **Escape hatches** — `any`, `as`, `!` and `@ts-ignore` silently disable checking.
* **Unsound corners** — the type system is deliberately not fully sound (for example method parameter bivariance and array covariance), so some wrong programs compile.
* **Build complexity** — `tsconfig`, declaration files and library type versions must be maintained.
* **Over-engineering** — clever generic types that nobody can read or debug.

### Pitfalls Checklist

| Pitfall | Example | Safer approach |
| ------- | ------- | -------------- |
| Type erasure | Expecting `parse<Payment>()` to validate | Pass a runtime schema |
| `as` casts | `(await res.json()) as Payment` | Validate `unknown` with a schema |
| `any` spreading | `JSON.parse` returns `any` | Annotate as `unknown` immediately |
| Non-null `!` | `user!.name` | Narrow with `if`, `?.`, `??` |
| Unchecked index | `arr[5].id` typed as defined | `noUncheckedIndexedAccess` |
| Numeric enums | Reverse mappings, loose number values | Union literals or string enums |
| `private` assumed secure | Field visible at runtime | `#private` fields |
| Types ≠ runtime checks | `Readonly<T>` doesn't freeze | `Object.freeze` when it matters |
| Babel doesn't type-check | App runs with type errors | `tsc --noEmit` in CI |
| Stale `@types` | Types don't match library version | Pin versions; prefer bundled types |

---

## Part II — Platform Examples

Sections 10–15 compare TypeScript's type system with the other languages in this book and show where TypeScript meets each platform.

---

## 10. TypeScript vs Kotlin

The same payment state, modelled with a **TypeScript discriminated union** and a **Kotlin sealed interface**:

```ts
type PaymentState =
  | { status: 'idle' }
  | { status: 'succeeded'; receiptId: string }
  | { status: 'failed'; error: string };

const render = (s: PaymentState): string => {
  switch (s.status) {
    case 'idle': return 'Pay now';
    case 'succeeded': return `Paid ${s.receiptId}`;
    case 'failed': return `Failed: ${s.error}`;
  }
};
console.log(render({ status: 'succeeded', receiptId: 'r_42' }));   // → Paid r_42
```

```kotlin
sealed interface PaymentState {
    data object Idle : PaymentState
    data class Succeeded(val receiptId: String) : PaymentState
    data class Failed(val error: String) : PaymentState
}

fun render(s: PaymentState): String = when (s) {      // exhaustive: no else needed
    PaymentState.Idle -> "Pay now"
    is PaymentState.Succeeded -> "Paid ${s.receiptId}"   // smart cast, like narrowing
    is PaymentState.Failed -> "Failed: ${s.error}"
}

fun main() {
    println(render(PaymentState.Succeeded("r_42")))     // Paid r_42
    val s: PaymentState = PaymentState.Failed("timeout")
    println(s is PaymentState.Failed)                    // true — a real runtime type check
}
```

| Idea | TypeScript | Kotlin |
| ---- | ---------- | ------ |
| Closed set of variants | Discriminated union | `sealed interface` / `sealed class` |
| Which variant? | Compare the discriminant field | `is` check on the runtime class |
| Narrowing | Control-flow narrowing | Smart casts |
| Exhaustiveness | `never` check or `switch` return analysis | `when` expression, enforced |
| Compatibility | Structural | Nominal |
| Null safety | `strictNullChecks`, `?.`, `??`, `!` | Built in, `?.`, `?:`, `!!` |
| Types at runtime | Erased completely | Classes kept; generic arguments erased |

* With `strict`, TypeScript accepts `render` without a `default` because every path returns; if a variant is missing, it reports "Function lacks ending return statement".
* Kotlin's variants are real classes, so `is` works at runtime. TypeScript's are plain objects; the `status` field **is** the runtime type information.

---

## 11. TypeScript vs Dart

Dart 3's **sealed classes** and **switch expressions** give Dart the same modelling power as discriminated unions, with one big difference: Dart's types are **reified** — they exist at runtime.

```dart
sealed class PaymentState {}

class Idle extends PaymentState {}

class Succeeded extends PaymentState {
  Succeeded(this.receiptId);
  final String receiptId;
}

class Failed extends PaymentState {
  Failed(this.error);
  final String error;
}

String render(PaymentState s) => switch (s) {
      Idle() => 'Pay now',
      Succeeded(:final receiptId) => 'Paid $receiptId',   // destructuring pattern
      Failed(:final error) => 'Failed: $error',
    };

void main() {
  print(render(Succeeded('r_42')));          // Paid r_42

  final Object scores = <int>[90, 75];
  print(scores is List<int>);                 // true  — generic type kept at runtime
  print(scores is List<String>);              // false — impossible to check in TypeScript
}
```

| Idea | TypeScript | Dart |
| ---- | ---------- | ---- |
| Closed variants | Discriminated union | `sealed class` + subclasses |
| Exhaustive matching | `switch` + `never` | `switch` expression, enforced |
| Null safety | `strictNullChecks` (opt-in flag) | Sound null safety, always on |
| Generic types at runtime | Erased | Reified (`is List<int>`) |
| `dynamic` / `any` | `any` disables checks | `dynamic` disables checks |
| Typing style | Structural | Nominal |
| Soundness | Deliberately unsound in corners | Sound |

> **Note:** "sound" means that if the program compiles, a variable of type `int` really holds an `int` at runtime. Dart guarantees that (with runtime checks where needed). TypeScript doesn't — a cast or bad JSON can put a string in a `number` variable.

---

## 12. Android: Typing a Native Module

React Native's New Architecture uses **Codegen**: you write a TypeScript **spec** for a native module, and Codegen generates the Kotlin (and Objective-C++) base classes from it. The TypeScript types become the contract between JavaScript and Android.

```ts
// NativePayFlowSecure.ts — the spec Codegen reads
import type { TurboModule } from 'react-native';
import { TurboModuleRegistry } from 'react-native';

export interface Spec extends TurboModule {
  /** Signs a payload with a key held in Android Keystore / iOS Keychain. */
  sign(payload: string, keyAlias: string): Promise<string>;
  hasKey(keyAlias: string): boolean;                  // synchronous call through JSI
  getConstants(): { sdkVersion: string; hardwareBacked: boolean };
}

export default TurboModuleRegistry.getEnforcing<Spec>('PayFlowSecure');
```

How TypeScript types map to the generated Kotlin signatures:

| TypeScript in the spec | Kotlin parameter / return |
| ---------------------- | ------------------------- |
| `string` | `String` |
| `number` | `Double` |
| `boolean` | `Boolean` |
| `Promise<T>` | Extra `promise: Promise` parameter, resolved later |
| Object literal type | `ReadableMap` (or a generated type) |
| `Array<T>` | `ReadableArray` |
| `T \| null` | Nullable parameter (`String?`) |

The Android implementation extends the generated `NativePayFlowSecureSpec` class (full example in [React Native §12](../../04-mobile-platform/react-native/README.md#12-android-example)). Its core logic is ordinary Kotlin, and Kotlin's type system enforces the native side of the contract:

```kotlin
/** Native-side logic behind the spec; the generated base class adapts it to JSI. */
class SecureSigner(private val keys: Map<String, ByteArray>) {
    fun hasKey(keyAlias: String): Boolean = keyAlias in keys

    fun sign(payload: String, keyAlias: String): Result<String> {
        val key = keys[keyAlias] ?: return Result.failure(IllegalArgumentException("no key $keyAlias"))
        val mac = javax.crypto.Mac.getInstance("HmacSHA256")
        mac.init(javax.crypto.spec.SecretKeySpec(key, "HmacSHA256"))
        val bytes = mac.doFinal(payload.toByteArray())
        return Result.success(bytes.joinToString("") { "%02x".format(it) }.take(16))
    }
}

fun main() {
    val signer = SecureSigner(mapOf("merchant" to "k3y".toByteArray()))
    println(signer.hasKey("merchant"))                      // true
    println(signer.sign("amt=52000", "missing").isFailure)  // true
}
```

* Because both sides come from one spec, changing `sign`'s parameters in TypeScript regenerates the Kotlin base class, and the Android build fails until the implementation matches — drift becomes a compile error on **both** sides.
* Values crossing JSI are still converted at runtime. A JavaScript caller using `any` can pass a number where the spec says `string`, so native code validates inputs it can't trust.

---

## 13. Flutter: Typed Props vs Typed Widget Parameters

A React Native component's **props type** plays the same role as a Flutter widget's **constructor parameters**: both define a typed contract for building UI.

```tsx
import { Pressable, Text } from 'react-native';

type LessonCardProps = {
  title: string;
  minutes: number;
  completed?: boolean;                   // optional, like a Dart parameter with a default
  onOpen: () => void;
};

export function LessonCard({ title, minutes, completed = false, onOpen }: LessonCardProps) {
  return (
    <Pressable onPress={onOpen} accessibilityRole="button">
      <Text>{completed ? '✓ ' : ''}{title} · {minutes} min</Text>
    </Pressable>
  );
}

// @ts-expect-error — Property 'onOpen' is missing.
export const broken = <LessonCard title="Fractions" minutes={12} />;
```

```dart
import 'package:flutter/material.dart';

class LessonCard extends StatelessWidget {
  const LessonCard({
    super.key,
    required this.title,
    required this.minutes,
    this.completed = false,
    required this.onOpen,
  });

  final String title;
  final int minutes;
  final bool completed;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    return ListTile(
      onTap: onOpen,
      title: Text('${completed ? '✓ ' : ''}$title · $minutes min'),
    );
  }
}
```

| Idea | React Native + TypeScript | Flutter + Dart |
| ---- | ------------------------- | -------------- |
| Contract | `Props` type | Constructor parameters |
| Required input | Non-optional property | `required` named parameter |
| Default | Default in destructuring | Default parameter value |
| Callback type | `() => void` | `VoidCallback` |
| Platform channel typing | Codegen spec (TypeScript) | Pigeon (Dart definitions) |
| Checked when | `tsc` / editor, erased at runtime | Dart analyzer + compiler, kept at runtime |

---

## 14. iOS: Swift Enums and Codable vs TypeScript

Swift **enums with associated values** are the closest match to discriminated unions. And Swift's **`Codable`** shows what TypeScript lacks: decoding JSON **validates** it.

```swift
import Foundation

enum PaymentState {
    case idle
    case succeeded(receiptId: String)
    case failed(error: String, retryable: Bool)
}

func render(_ s: PaymentState) -> String {
    switch s {                                          // exhaustive, enforced
    case .idle: return "Pay now"
    case .succeeded(let receiptId): return "Paid \(receiptId)"
    case .failed(let error, let retryable): return retryable ? "Retry · \(error)" : error
    }
}

struct Payment: Decodable {
    let id: String
    let amountPaise: Int
}

print(render(.succeeded(receiptId: "r_42")))                      // Paid r_42

let renamed = Data(#"{"id": "pay_1", "amount": 52000}"#.utf8)     // server renamed the field
do {
    let p = try JSONDecoder().decode(Payment.self, from: renamed)
    print(p.amountPaise)
} catch DecodingError.keyNotFound(let key, _) {
    print("missing key:", key.stringValue)                        // missing key: amountPaise
} catch {
    print("other error:", error)
}
```

```ts
type Payment = { id: string; amountPaise: number };

const renamed = '{"id": "pay_1", "amount": 52000}';
const p = JSON.parse(renamed) as Payment;     // no check at all
console.log(p.amountPaise);                   // → undefined
console.log(`₹${p.amountPaise / 100}`);       // → ₹NaN
```

* Swift's decoder fails at the boundary with a precise error; TypeScript's cast succeeds and the bad value travels until it appears as ₹NaN on screen. §21 covers the TypeScript fix: runtime validation.
* Swift enums and structs are **value types**; TypeScript objects are always shared references, so `Readonly<T>` is the closest (compile-time-only) equivalent of an immutable struct.

---

## 15. React Native: Typing Components and Hooks

```tsx
import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { FlatList, Pressable, Text, type ListRenderItem, type StyleProp, type ViewStyle } from 'react-native';

type Lesson = { id: string; title: string; minutes: number };

type LessonListProps = {
  lessons: readonly Lesson[];
  onOpen: (lesson: Lesson) => void;
  header?: ReactNode;                                  // anything React can render
  style?: StyleProp<ViewStyle>;
};

export function LessonList({ lessons, onOpen, header, style }: LessonListProps) {
  const renderItem: ListRenderItem<Lesson> = ({ item }) => (   // item: Lesson
    <Pressable onPress={() => onOpen(item)} accessibilityRole="button">
      <Text>{item.title} · {item.minutes} min</Text>
    </Pressable>
  );
  return (
    <FlatList
      data={lessons}
      keyExtractor={(l) => l.id}
      renderItem={renderItem}
      ListHeaderComponent={<>{header}</>}
      style={style}
    />
  );
}

type FetchState<T> =
  | { status: 'loading' }
  | { status: 'error'; error: Error }
  | { status: 'success'; data: T };

/** Fetches JSON, validates it with `parse`, and cancels on unmount or URL change. */
export function useFetch<T>(url: string, parse: (json: unknown) => T): FetchState<T> {
  const [state, setState] = useState<FetchState<T>>({ status: 'loading' });

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: 'loading' });
    fetch(url, { signal: controller.signal })
      .then((res) => res.json())
      .then((json: unknown) => setState({ status: 'success', data: parse(json) }))
      .catch((e: unknown) => {
        if (!controller.signal.aborted) {
          setState({ status: 'error', error: e instanceof Error ? e : new Error(String(e)) });
        }
      });
    return () => controller.abort();                   // cleanup: cancel the request
  }, [url, parse]);

  return state;
}

/** A countdown hook returning a typed tuple. */
export function useCountdown(seconds: number) {
  const [left, setLeft] = useState(seconds);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  const stop = useCallback(() => {
    if (timer.current !== null) clearInterval(timer.current);
    timer.current = null;
  }, []);

  useEffect(() => {
    timer.current = setInterval(() => setLeft((s) => Math.max(0, s - 1)), 1000);
    return stop;                                       // cleanup on unmount
  }, [stop]);

  return [left, stop] as const;                        // readonly [number, () => void]
}
```

What the types do here:

* `ListRenderItem<Lesson>` makes `item` a `Lesson`, so `item.titel` is a compile error.
* `useState<FetchState<T>>` needs the explicit type argument: inferring from `{ status: 'loading' }` alone would forbid the other states.
* `parse: (json: unknown) => T` forces the caller to validate the response instead of casting it — the hook can't produce a `T` any other way.
* `ReturnType<typeof setInterval>` is correct whatever the environment's timer ID type is (a number in React Native, an object in Node).
* `as const` on the return gives a **tuple** type, so callers can destructure `[left, stop]` with the right type for each position.

> **Note:** types don't change runtime memory. The `useEffect` cleanups still matter for exactly the reasons in [JavaScript §15](../javascript/README.md#15-react-native-javascript-on-hermes): the component state lives in the Hermes heap, and leaked timers keep it reachable.

---

## 16. FinTech Example

### PayFlow: Branded Money Types and a Typed State Machine

Structural typing means a plain `number` can be passed where "paise" is expected. A **branded type** adds a compile-time-only tag so different meanings of the same primitive can't be mixed.

```ts
type Brand<T, B extends string> = T & { readonly __brand: B };
type Paise = Brand<number, 'Paise'>;
type IdempotencyKey = Brand<string, 'IdempotencyKey'>;

function paise(n: number): Paise {
  if (!Number.isSafeInteger(n) || n < 0) throw new RangeError(`invalid paise: ${n}`);
  return n as Paise;                               // the only place a cast is allowed
}
const addPaise = (a: Paise, b: Paise): Paise => paise(a + b);

type PaymentState =
  | { status: 'idle' }
  | { status: 'processing'; key: IdempotencyKey; attempt: number }
  | { status: 'succeeded'; receiptId: string }
  | { status: 'failed'; reason: string };

type PaymentEvent =
  | { type: 'submit'; key: IdempotencyKey }
  | { type: 'retry' }
  | { type: 'gatewayOk'; receiptId: string }
  | { type: 'gatewayError'; reason: string; retryable: boolean };

function reduce(state: PaymentState, event: PaymentEvent): PaymentState {
  switch (event.type) {
    case 'submit':
      return state.status === 'idle' ? { status: 'processing', key: event.key, attempt: 1 } : state;
    case 'retry':
      return state.status === 'processing' ? { ...state, attempt: state.attempt + 1 } : state;
    case 'gatewayOk':
      return state.status === 'processing' ? { status: 'succeeded', receiptId: event.receiptId } : state;
    case 'gatewayError':
      if (state.status !== 'processing') return state;
      return event.retryable && state.attempt < 3 ? state : { status: 'failed', reason: event.reason };
  }
}

const total = addPaise(paise(50_000), paise(2_000));
console.log(total);                                       // → 52000

const key = 'idem_7f3a' as IdempotencyKey;
const events: PaymentEvent[] = [
  { type: 'submit', key },
  { type: 'gatewayError', reason: 'timeout', retryable: true },
  { type: 'retry' },
  { type: 'gatewayOk', receiptId: 'rcpt_91' },
];
const final = events.reduce(reduce, { status: 'idle' } as PaymentState);
console.log(final);                                       // → { status: 'succeeded', receiptId: 'rcpt_91' }

// @ts-expect-error — Argument of type 'number' is not assignable to parameter of type 'Paise'.
addPaise(500, total);
```

* `Paise` is just a `number` at runtime — the brand exists only for the compiler. The only way to get one is through `paise()`, which validates.
* The reducer can only produce valid states, and a `processing` state always carries its idempotency key, so retries can't accidentally generate a new one ([Idempotency](../../05-fintech/idempotency/README.md)).
* `switch (event.type)` with every case returning lets the compiler prove `reduce` always returns a `PaymentState`.

---

## 17. EdTech Example

### EduVerse: Typed Question Kinds with `satisfies`

```ts
type Question =
  | { kind: 'mcq'; id: string; options: string[]; answerIndex: number }
  | { kind: 'trueFalse'; id: string; answer: boolean }
  | { kind: 'numeric'; id: string; answer: number; tolerance: number };

type AnswerFor<K extends Question['kind']> =
  K extends 'mcq' ? number : K extends 'trueFalse' ? boolean : number;

type Graders = { [K in Question['kind']]: (q: Extract<Question, { kind: K }>, a: AnswerFor<K>) => boolean };

const graders = {
  mcq: (q, a) => q.answerIndex === a,
  trueFalse: (q, a) => q.answer === a,
  numeric: (q, a) => Math.abs(q.answer - a) <= q.tolerance,
} satisfies Graders;

function grade(q: Question, answer: number | boolean): boolean {
  switch (q.kind) {
    case 'mcq':
      return typeof answer === 'number' && graders.mcq(q, answer);
    case 'trueFalse':
      return typeof answer === 'boolean' && graders.trueFalse(q, answer);
    case 'numeric':
      return typeof answer === 'number' && graders.numeric(q, answer);
  }
}

const quiz: Question[] = [
  { kind: 'mcq', id: 'q1', options: ['2', '4', '8'], answerIndex: 1 },
  { kind: 'trueFalse', id: 'q2', answer: false },
  { kind: 'numeric', id: 'q3', answer: 3.14, tolerance: 0.01 },
];
const answers: Record<string, number | boolean> = { q1: 1, q2: true, q3: 3.141 };

const score = quiz.filter((q) => grade(q, answers[q.id] ?? false)).length;
console.log(`${score}/${quiz.length}`);                    // → 2/3
```

* A **mapped type** (`[K in Question['kind']]`) builds one grader per kind; adding a fourth question kind makes `graders` fail to compile until it has a grader.
* `Extract<Question, { kind: K }>` gives each grader the exact question type, so `q.tolerance` is only available for numeric questions.
* `satisfies` checks that `graders` matches `Graders` **without** widening its own type — the editor still knows each property's precise function type.

---

## 18. AI Example

### EduVerse AI Tutor: Validating Model Output

AI models return text that is *supposed* to be JSON in a given shape. TypeScript can't check it, so validate it. This example uses **zod**, a popular schema library whose schemas produce both a runtime validator and a static type.

<!-- diagram: diagrams/12-validate-boundary.mmd -->
```mermaid
flowchart TB
    N["network · storage · native · LLM"] --> U["unknown"]
    U --> V["runtime validator<br/>schema.safeParse"]
    V -->|"valid"| T["typed value<br/>trusted everywhere after"]
    V -->|"invalid"| E["error state + telemetry"]
    U -.->|"as Payment"| L["compiles · lies at runtime"]
```

```ts
import { z } from 'zod';

const TutorReply = z.object({
  answer: z.string().min(1),
  confidence: z.number().min(0).max(1),
  citations: z.array(z.object({ lessonId: z.string(), quote: z.string() })).max(3),
  followUp: z.string().optional(),
});
type TutorReply = z.infer<typeof TutorReply>;          // the static type, derived from the schema

function parseReply(raw: string): { ok: true; reply: TutorReply } | { ok: false; issues: string[] } {
  let json: unknown;
  try {
    json = JSON.parse(raw);
  } catch {
    return { ok: false, issues: ['not JSON'] };
  }
  const result = TutorReply.safeParse(json);
  return result.success
    ? { ok: true, reply: result.data }
    : { ok: false, issues: result.error.issues.map((i) => `${i.path.join('.')}: ${i.code}`) };
}

const good = '{"answer":"Light energy becomes chemical energy.","confidence":0.92,"citations":[{"lessonId":"bio-4","quote":"chlorophyll absorbs light"}]}';
const drifted = '{"answer":"","confidence":"high","citations":[]}';

const a = parseReply(good);
if (a.ok) console.log(a.reply.confidence, a.reply.citations[0]?.lessonId);   // → 0.92 bio-4
const b = parseReply(drifted);
if (!b.ok) console.log(b.issues);                       // → [ 'answer: too_small', 'confidence: invalid_type' ]
console.log(parseReply('Sure! Here is the JSON:'));     // → { ok: false, issues: [ 'not JSON' ] }
```

* One schema is the single source of truth: `z.infer` produces the TypeScript type, so the type and the runtime check can't drift.
* `safeParse` returns a result instead of throwing, which fits a UI that must show a fallback ("Let me try again") rather than crash.
* Issue paths (`confidence: invalid_type`) go to telemetry, so the team sees when a model or prompt change starts producing bad output.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a large TypeScript monorepo, you would split it with project references and incremental builds so type checking stays fast as teams grow. |
| **Stripe** | If designing a TypeScript payments SDK, you would publish precise declaration files, model payment results as discriminated unions, and keep amounts as integers in minor units. |
| **Juspay** | If designing a cross-platform payment SDK, you would generate native module glue from a TypeScript spec so the JavaScript and native contracts can't drift. |
| **Razorpay** | If designing checkout state, you would use a discriminated-union reducer with an exhaustive switch so a new payment status can't ship without UI handling. |
| **Physics Wallah** | If designing an AI doubt-solver, you would validate every model response against a schema and record validation failures as a quality signal. |
| **Teachmint** | If designing an offline-first app, you would validate records read from local storage, since older app versions may have written different shapes. |

---

## 20. Architecture Insight

A Staff Engineer uses TypeScript to make **wrong code hard to write**, and runtime validation to make **wrong data impossible to trust**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Strictness | Loose config — easy migration | `strict` + extra flags — more errors caught |
| External data | `as` casts — zero cost | Schema validation — small cost, real safety |
| State modelling | Optional fields — quick | Discriminated unions — impossible states unrepresentable |
| Enumerations | `enum` — named members | Union literals — no runtime code, JSON-friendly |
| Type cleverness | Advanced generics — precise | Simple types — readable, fast to check |
| Native contracts | Hand-written `.d.ts` | Codegen spec — one source for both sides |

How experienced teams apply this:

* **Turn on `strict` from day one** for new code; migrate old code with a ratchet (error counts may only go down).
* **Ban unchecked escape hatches** with lint rules: `no-explicit-any`, `no-non-null-assertion`, and `ban-ts-comment` requiring a reason.
* **Validate every boundary** — network, storage, deep links, native results, AI output — once, and pass typed data inward.
* **Model state as unions** with exhaustive switches, so new states fail the build until handled.
* **Run `tsc --noEmit` in CI**, because Metro's Babel transform never type-checks.
* **Watch type-check time** as a build metric, like bundle size.

Experienced engineers ask:

> "Where does this value come from — and who checked it before the compiler started trusting it?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's app calls 40 backend endpoints. The backend team ships weekly and occasionally renames or removes fields. Today, responses are typed with `(await res.json()) as T`. Crash reports show `NaN` amounts and `undefined` errors deep inside screens, hours after the API change.

**Should the team:**

* **Option A** — Keep casting with `as`, and rely on contract tests and code review to catch backend changes?
* **Option B** — Treat every response as `unknown` and validate it with a schema at the API client, producing a typed value or a typed error?

<!-- diagram: diagrams/13-cast-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow API response<br/>JSON from the network"] --> A
    Start --> B
    subgraph A["Option A — cast with as"]
        A1["zero runtime cost"] --> A2["drift → NaN or crash<br/>far from the cause"]
    end
    subgraph B["Option B — validate with a schema"]
        B1["small parse cost"] --> B2["typed data or clear error<br/>at the boundary"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A costs nothing at runtime and needs no new code, but a cast is a promise the compiler can't check. When the backend renames `amount` to `amountPaise`, every screen compiles and the failure surfaces far from its cause — as ₹NaN on a receipt, or a crash in a list row. Contract tests help, but they don't cover old app versions in users' hands, staged backend rollouts or proxies returning error pages.

Option B adds a schema per endpoint and a small parse cost per response (typically far smaller than the network time). In return, bad data is caught **at the boundary** with a precise error (`amountPaise: Required`), the app can show a controlled fallback, and telemetry pinpoints the endpoint and field. With schema libraries, the TypeScript type is derived from the schema, so there is still only one definition to maintain.

Production teams choose **Option B** for anything that crosses a trust boundary, and keep casts only for values the program itself created. A common refinement is generating schemas from the backend's OpenAPI specification so both sides share a source of truth.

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

* TypeScript adds static types to JavaScript; they're checked at compile time and erased before the code runs.
* Typing is structural: a value fits a type if it has the right shape.
* Inference handles most local types; annotate parameters and public return types.
* Unions plus narrowing, and discriminated unions with `never` checks, model state safely and exhaustively.
* Use interfaces for extendable object contracts and type aliases for unions and composition; prefer union literals over enums.
* Generics with constraints and utility types derive precise types without duplication.
* Prefer `unknown` to `any`, enable `strict`, and avoid `as` and `!` in production code.
* Declaration files and Codegen specs type code TypeScript can't see; they're trusted, so keep them accurate.
* External data must be validated at runtime — types check your code, not your data.

**Next chapters:** [JavaScript](../javascript/README.md) · [React Native](../../04-mobile-platform/react-native/README.md) · [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md)

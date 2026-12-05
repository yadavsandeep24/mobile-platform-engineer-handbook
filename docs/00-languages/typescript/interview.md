# TypeScript — Interview Questions

## Beginner

1. What is TypeScript, and how does it relate to JavaScript?
2. What is type inference?
3. What is a union type?
4. What is the difference between `any` and `unknown`?
5. What does `strictNullChecks` do?

## Intermediate

1. What is structural typing, and how does it differ from nominal typing in Kotlin or Swift?
2. What is a discriminated union, and how do you make a `switch` over it exhaustive?
3. When would you use an interface, and when a type alias?
4. Explain generics with constraints, using `keyof` as an example.
5. Compare enums with union literal types. Which would you use in a React Native app?

## Senior

1. "TypeScript types are erased." What does that mean, and what are the consequences for an app?
2. Why are `as` casts dangerous for API responses, and what should you do instead?
3. How do you type a third-party JavaScript library or a React Native native module?
4. How do you type React Native components and custom hooks well?
5. How do you migrate a large JavaScript React Native codebase to strict TypeScript?

## Staff Engineer

1. Design the TypeScript standards, configuration and CI checks for a multi-team React Native monorepo.
2. Design the public TypeScript API of a payments SDK used by thousands of merchants.
3. How do you keep types, runtime validation and backend contracts in sync across a mobile app and its services?

---

# Model Interview Answers

## Beginner

### Q1. What is TypeScript, and how does it relate to JavaScript?

TypeScript is JavaScript with static types added. You write `.ts` or `.tsx` files with type annotations, and the compiler checks them before the code runs, catching mistakes such as passing a string where a number is expected. The types are then removed, leaving ordinary JavaScript, so the app runs exactly the same JavaScript on Hermes or in a browser. Because every JavaScript program is almost a valid TypeScript program, teams can adopt it one file at a time.

### Q2. What is type inference?

Type inference means the compiler works out types you didn't write. `let count = 5` is inferred as `number`, a function's return type is inferred from its `return` statements, and callback parameters in `array.map(n => ...)` are inferred from the array. You still annotate function parameters and public APIs, but local variables usually don't need annotations. `const` keeps literal types (`'upi'`) while `let` widens them (`string`), because a `let` might change.

### Q3. What is a union type?

A union type, written `A | B`, means a value can be any one of several types — for example `string | null`, or `'idle' | 'loading' | 'done'`. Until you check which one you have, you can only use what all members share. A runtime check such as `typeof x === 'string'` or `x === null` **narrows** the union, and the compiler knows the exact type inside that branch. Unions are how TypeScript models values that can legitimately vary.

### Q4. What is the difference between `any` and `unknown`?

Both can hold any value, but `any` turns type checking off: you can call methods, read properties and assign it anywhere, and the compiler never complains — so mistakes reach runtime. `unknown` is the safe version: you must narrow it with a check, or validate it, before using it. `JSON.parse` returns `any`, so good code immediately stores its result as `unknown` and validates it. Treat `any` as a bug to remove.

### Q5. What does `strictNullChecks` do?

Without it, `null` and `undefined` are silently allowed in every type, so `user.name` compiles even when `user` might be missing — the classic "undefined is not an object" crash. With `strictNullChecks` (part of `strict`), `null` and `undefined` are separate types; a function like `array.find` returns `User | undefined`, and you must handle the missing case with `if`, `?.` or `??` before using it. It's the single check that prevents the most mobile crashes.

## Intermediate

### Q1. What is structural typing, and how does it differ from nominal typing in Kotlin or Swift?

In structural typing, a value is compatible with a type if it has the required properties with compatible types — the type's name doesn't matter, and no `implements` declaration is needed. Kotlin, Swift and Dart classes are nominal: a value is a `Refundable` only if its class declares it. Structural typing fits JavaScript, where objects are often created as literals or parsed from JSON. The trade-off is that two types with the same shape but different meanings — paise and rupees, both `number` — are interchangeable, which teams fix with branded types. Checking is compile-time only, so there is no memory or runtime cost either way.

### Q2. What is a discriminated union, and how do you make a `switch` over it exhaustive?

It's a union of object types that share one literal property — the discriminant, such as `status: 'idle' | 'processing' | 'failed'` — with each member carrying only the fields valid for that state. Switching on the discriminant narrows each `case` to the exact member, so `state.receiptId` is only available in the `succeeded` case. For exhaustiveness, add `default: const x: never = state;` — if a new member is added and not handled, the leftover type isn't `never` and compilation fails. At runtime it's just a string comparison per case, O(1), and in mobile apps it's the standard way to model screen and payment state machines, like Kotlin sealed classes.

### Q3. When would you use an interface, and when a type alias?

Both can describe object shapes. Interfaces support `extends` and **declaration merging** (redeclaring adds fields), which suits public contracts and augmenting library types such as a theme. Type aliases can name any type — unions, tuples, function types, mapped and conditional types — which suits state, results and composition with `&`. Many React Native codebases use `type` for props and state and `interface` for public SDK contracts. Neither has any runtime cost, so the choice is about consistency and capability.

### Q4. Explain generics with constraints, using `keyof` as an example.

A generic is a type parameter filled in at each use, so one function works for many types while keeping them precise. A constraint (`T extends X`) limits which types are allowed and lets the body use `X`'s members. `function prop<T, K extends keyof T>(obj: T, key: K): T[K]` constrains `K` to the keys of `T`, and returns the type of that property: `prop(payment, 'amountPaise')` is a `number`, and a misspelled key is a compile error. Generics are erased, so at runtime it's one ordinary function with no extra memory or cost — which also means a generic can't validate data by itself.

### Q5. Compare enums with union literal types. Which would you use in a React Native app?

An `enum` generates a runtime object; numeric enums also generate reverse mappings and historically accepted loose numbers, and string enums can't be assigned plain strings, so JSON values need mapping. A union of literals (`'UPI' | 'CARD'`) emits no code, accepts matching JSON directly and narrows naturally; when you need a runtime list, derive the type from an `as const` array. Enums are also not "erasable" syntax, so pure type-stripping tools reject them, although Babel in React Native handles them. Most React Native teams prefer union literals; if a team likes named members, string enums are the safer kind.

## Senior

### Q1. "TypeScript types are erased." What does that mean, and what are the consequences for an app?

The compiler removes every interface, alias, annotation, generic argument and cast when it emits JavaScript — and Babel in Metro does the same without even checking. Consequences: you can't test "is this a `Payment`?" at runtime; `as`, `!` and `Readonly` provide no runtime protection; `private` fields are visible in the debugger unless you use `#private`; and a generic `parse<T>()` can't validate anything without a runtime schema. Because Metro never type-checks, a broken build can still run in development, so `tsc --noEmit` must gate CI. The positive side is zero runtime cost: types add no bundle size or work on Hermes, which you can confirm by inspecting the emitted bundle.

### Q2. Why are `as` casts dangerous for API responses, and what should you do instead?

`(await res.json()) as Payment` tells the compiler to trust the data with no check, so when the backend renames or removes a field, every screen still compiles and the failure appears far away — `₹NaN` in a receipt or a crash in a list row — often only for some users during a staged rollout. Instead, type the body as `unknown` and validate it with a schema (zod, valibot or generated validators) at the API client, returning a typed value or a typed error. Derive the static type from the schema so there is one definition. Send validation failures to telemetry with the endpoint and field path, and alert on spikes: that turns contract drift into a monitored signal rather than a stream of unrelated crashes.

### Q3. How do you type a third-party JavaScript library or a React Native native module?

First prefer libraries that bundle their own types, then community types from DefinitelyTyped (`@types/<name>`), pinned to match the library version. For anything untyped, write a minimal `.d.ts` with `declare module 'name'` covering only the API you use, and test it against the real library, because the compiler trusts declarations blindly. For native modules in the New Architecture, write a TypeScript Codegen spec extending `TurboModule`; Codegen generates the Kotlin and Objective-C++ base classes, so changing the spec breaks the native build until both sides match. Native code should still validate inputs, because JavaScript callers using `any` can bypass the types.

### Q4. How do you type React Native components and custom hooks well?

Define a `Props` type with required and optional fields, use `ReactNode` for renderable children, `StyleProp<ViewStyle>` for styles, and React Native's generic types such as `ListRenderItem<T>` so list items are typed. For state that can take several shapes, pass an explicit type argument with a discriminated union — `useState<FetchState<T>>` — rather than letting inference lock in the initial shape. Hooks returning multiple values should return `as const` tuples or named objects. Make hooks force correctness: a `parse: (json: unknown) => T` parameter means callers must validate. Types don't replace runtime discipline — effects still need cleanups, which you verify with React Native DevTools and Hermes heap snapshots.

### Q5. How do you migrate a large JavaScript React Native codebase to strict TypeScript?

Start with `allowJs` and `checkJs` off, add a `tsconfig` with `strict: true` for new `.ts` files, and convert leaf modules first (utilities, API clients, models), then screens. Type the boundaries early — API responses with schemas, native modules with specs — because that's where most runtime errors originate. Track progress with a ratchet: count TypeScript errors and remaining `.js` files in CI and only allow the numbers to go down, with `@ts-expect-error` plus a reason as a temporary escape. Run `tsc --noEmit` in CI from day one. Measure success with crash-free sessions and the share of crashes that are type errors (such as `undefined is not an object`), which should fall as coverage rises.

## Staff Engineer

### Q1. Design the TypeScript standards, configuration and CI checks for a multi-team React Native monorepo.

Use one shared base `tsconfig` with `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes` and `useUnknownInCatchVariables`, extended per package, with project references and `--incremental` so each package type-checks independently and fast. ESLint with typed rules — `no-explicit-any`, `no-floating-promises`, `no-non-null-assertion`, `ban-ts-comment` requiring descriptions, `switch-exhaustiveness-check` — runs in CI and pre-commit. Boundaries are policy: every network, storage and native interface goes through validated clients, and packages expose explicit return types. Track type-check time, `any` count and suppression count per package on a dashboard, with budgets that fail CI on regressions. Roll out new flags package by package: enable as warnings, fix with codemods, then enforce.

### Q2. Design the public TypeScript API of a payments SDK used by thousands of merchants.

Make wrong usage unrepresentable: amounts as a branded integer `Paise` (constructed through a validating function) plus a currency literal union, and results as a discriminated union (`succeeded` / `failed` / `requiresAction`) so merchants must handle every outcome. Errors are a closed union of typed codes with a `retryable` flag, never strings to parse. Publish accurate `.d.ts` files with TSDoc, test them with type-level tests (for example `expectTypeOf` and `@ts-expect-error` cases) so public types don't regress, and run an API-surface diff in CI that flags breaking type changes. Version with semver: adding a union member is breaking for exhaustive switches, so it needs a major version or an explicit `unknown` catch-all member. Observability hooks emit typed events (attempts, latency, error codes, no personal data) to support SLOs such as payment success rate.

### Q3. How do you keep types, runtime validation and backend contracts in sync across a mobile app and its services?

Choose one source of truth — usually an OpenAPI or protobuf schema owned with the backend — and generate both TypeScript types and runtime validators from it, so neither is hand-written. The mobile API client validates every response against the generated schema and reports failures (endpoint, field, app version) to telemetry, with alerts when the failure rate rises. Backend changes follow expand-and-contract: add new fields, ship app versions that read them, and only remove old fields when the share of old app versions in use drops below an agreed threshold. CI runs contract tests from consumer expectations against the backend, and a schema diff check blocks breaking changes. Rollouts are staged behind flags so a contract mistake hits a small percentage of users first.

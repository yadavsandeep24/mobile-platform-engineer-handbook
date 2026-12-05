# TypeScript — Homework

## Exercise 1

EduVerse's video player can be `idle`, `loading` (with a `lessonId`), `playing` (with `lessonId` and `positionSec`), `paused` (same fields) or `error` (with a `message` and a `retryable` flag). Model it as a discriminated union and write `statusText(state)` with an exhaustive `switch`. Then explain what happens when someone adds a `buffering` state.

## Exercise 2

Which lines produce compile errors under `strict`, and why?

```ts
type Lesson = { id: string; title: string; minutes?: number };

const lessons: Lesson[] = [{ id: 'l1', title: 'Fractions' }];
const first = lessons.find((l) => l.id === 'l1');
const a = first.title;                                  // (a)
const b: number = lessons[0].minutes;                   // (b)
const c = lessons.map((l) => l.minutes ?? 0);           // (c)
const d: Lesson = { id: 'l2', title: 'Ratios', level: 'easy' };   // (d)
const e = JSON.parse('{}') as Lesson;                   // (e)
```

## Exercise 3

Write a generic `groupBy` that takes an array and a function returning a key, and returns a `Record` from key to items. Use it to group EduVerse quiz attempts by student, with the key type inferred from the function.

## Exercise 4

PayFlow's client does `const p = (await res.json()) as Payment`. Without any library, write a type guard `isPayment(value: unknown): value is Payment` for `{ id: string; amountPaise: number; status: 'pending' | 'captured' }`, and use it so invalid responses produce a clear error instead of `NaN`.

## Exercise 5

Starting from this model, derive (without repeating any field): (a) `LessonDraft` — no `id`, everything optional except `title`; (b) `LessonSummary` — only `id` and `title`; (c) `ProgressByLesson` — an object mapping lesson IDs to a completion percentage; (d) `LessonUpdate` — `id` required, every other field optional.

```ts
type Lesson = {
  id: string;
  title: string;
  minutes: number;
  videoUrl: string;
  locale: 'en-IN' | 'hi-IN';
};
```

---

# Model Homework Answers

### Exercise 1

```ts
type PlayerState =
  | { kind: 'idle' }
  | { kind: 'loading'; lessonId: string }
  | { kind: 'playing'; lessonId: string; positionSec: number }
  | { kind: 'paused'; lessonId: string; positionSec: number }
  | { kind: 'error'; message: string; retryable: boolean };

function statusText(state: PlayerState): string {
  switch (state.kind) {
    case 'idle':
      return 'Choose a lesson';
    case 'loading':
      return `Loading ${state.lessonId}…`;
    case 'playing':
    case 'paused': {
      const mm = Math.floor(state.positionSec / 60);
      const ss = String(state.positionSec % 60).padStart(2, '0');
      return `${state.kind === 'playing' ? '▶' : '⏸'} ${mm}:${ss}`;
    }
    case 'error':
      return state.retryable ? `${state.message} · tap to retry` : state.message;
    default: {
      const unreachable: never = state;
      return unreachable;
    }
  }
}

console.log(statusText({ kind: 'paused', lessonId: 'l1', positionSec: 75 }));         // → ⏸ 1:15
console.log(statusText({ kind: 'error', message: 'Offline', retryable: true }));      // → Offline · tap to retry
```

Adding `{ kind: 'buffering'; lessonId: string }` makes `state` in the `default` branch have type `{ kind: 'buffering'; ... }` instead of `never`, so the assignment fails to compile. Every switch that forgot the new state is reported, and the feature can't ship until each one handles buffering.

### Exercise 2

```ts
type Lesson = { id: string; title: string; minutes?: number };

const lessons: Lesson[] = [{ id: 'l1', title: 'Fractions' }];
const first = lessons.find((l) => l.id === 'l1');
// @ts-expect-error — (a) 'first' is possibly 'undefined'.
const a = first.title;
// @ts-expect-error — (b) Type 'number | undefined' is not assignable to type 'number'.
const b: number = lessons[0].minutes;
const c = lessons.map((l) => l.minutes ?? 0);           // (c) fine: number[]
// @ts-expect-error — (d) Object literal may only specify known properties ('level').
const d: Lesson = { id: 'l2', title: 'Ratios', level: 'easy' };
const e = JSON.parse('{}') as Lesson;                   // (e) compiles — and lies
console.log(c, e.title);                                // → [ 0 ] undefined
```

| Line | Result | Why |
| ---- | ------ | --- |
| (a) | Error | `find` returns `Lesson \| undefined` |
| (b) | Error | `minutes` is optional, so it's `number \| undefined` |
| (c) | OK | `??` supplies a number for the missing case |
| (d) | Error | Excess property check on an object literal |
| (e) | **No error** | `JSON.parse` returns `any`, and `as` silences the compiler; `e.title` is `undefined` at runtime |

(e) is the most dangerous line precisely because the compiler accepts it. Also note that `lessons[0]` in (b) is typed as definitely present; with `noUncheckedIndexedAccess` it would be `Lesson | undefined` too.

### Exercise 3

```ts
/** Groups items by the key `keyOf` returns. */
function groupBy<T, K extends PropertyKey>(items: readonly T[], keyOf: (item: T) => K): Partial<Record<K, T[]>> {
  const groups: Partial<Record<K, T[]>> = {};
  for (const item of items) {
    const key = keyOf(item);
    (groups[key] ??= []).push(item);
  }
  return groups;
}

type Attempt = { student: 'asha' | 'ravi'; quiz: string; score: number };
const attempts: Attempt[] = [
  { student: 'asha', quiz: 'q1', score: 8 },
  { student: 'ravi', quiz: 'q1', score: 6 },
  { student: 'asha', quiz: 'q2', score: 9 },
];

const byStudent = groupBy(attempts, (a) => a.student);   // K inferred as 'asha' | 'ravi'
console.log(byStudent.asha?.map((a) => a.score));        // → [ 8, 9 ]
console.log(Object.keys(byStudent));                     // → [ 'asha', 'ravi' ]
```

* `K extends PropertyKey` (`string | number | symbol`) allows only types that can be object keys.
* The return type is `Partial<Record<K, T[]>>` because a key from the union may have no items; a plain `Record` would claim every key always exists.
* Grouping is O(n): one pass, with an O(1) average object lookup per item.

### Exercise 4

```ts
type Payment = { id: string; amountPaise: number; status: 'pending' | 'captured' };

const STATUSES = ['pending', 'captured'] as const;

function isPayment(value: unknown): value is Payment {
  if (typeof value !== 'object' || value === null) return false;
  const v = value as Record<string, unknown>;          // safe: we only read and check
  return (
    typeof v.id === 'string' &&
    typeof v.amountPaise === 'number' &&
    Number.isSafeInteger(v.amountPaise) &&
    typeof v.status === 'string' &&
    (STATUSES as readonly string[]).includes(v.status)
  );
}

function parsePayment(json: unknown): Payment {
  if (!isPayment(json)) throw new TypeError(`invalid payment response: ${JSON.stringify(json)}`);
  return json;                                         // narrowed to Payment
}

console.log(parsePayment(JSON.parse('{"id":"pay_1","amountPaise":52000,"status":"captured"}')).amountPaise);
// → 52000
try {
  parsePayment(JSON.parse('{"id":"pay_1","amount":52000,"status":"captured"}'));
} catch (e) {
  console.log((e as Error).message);
}
// → invalid payment response: {"id":"pay_1","amount":52000,"status":"captured"}
```

The guard checks every field the app relies on, so a renamed field fails at the API client with a message that names the payload, instead of surfacing later as ₹NaN. The one `as Record<string, unknown>` is safe because it only enables reading properties that are then checked. For many endpoints, a schema library removes the hand-written repetition (see [§18](./README.md#18-ai-example)).

### Exercise 5

```ts
type Lesson = {
  id: string;
  title: string;
  minutes: number;
  videoUrl: string;
  locale: 'en-IN' | 'hi-IN';
};

type LessonDraft = Partial<Omit<Lesson, 'id' | 'title'>> & Pick<Lesson, 'title'>;   // (a)
type LessonSummary = Pick<Lesson, 'id' | 'title'>;                                 // (b)
type ProgressByLesson = Record<Lesson['id'], number>;                              // (c)
type LessonUpdate = Pick<Lesson, 'id'> & Partial<Omit<Lesson, 'id'>>;              // (d)

const draft: LessonDraft = { title: 'Ratios', locale: 'hi-IN' };
const summary: LessonSummary = { id: 'l1', title: 'Fractions' };
const progress: ProgressByLesson = { l1: 100, l2: 40 };
const update: LessonUpdate = { id: 'l1', minutes: 14 };

// @ts-expect-error — (a) 'title' is required in a draft.
const noTitle: LessonDraft = { minutes: 10 };
// @ts-expect-error — (d) 'id' is required in an update.
const noId: LessonUpdate = { title: 'x' };

console.log(draft.title, summary.id, progress.l2, update.minutes);   // → Ratios l1 40 14
```

Because every type is derived from `Lesson`, renaming `videoUrl` or adding a `level` field updates all four automatically, and any code using an old name stops compiling.

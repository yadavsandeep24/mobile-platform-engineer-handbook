# JavaScript — Homework

## Exercise 1

Predict the exact output, then explain each line using the event loop rules.

```js
async function load() {
  console.log('2');
  await null;
  console.log('5');
}
console.log('1');
setTimeout(() => console.log('7'), 0);
load();
Promise.resolve().then(() => console.log('6'));
queueMicrotask(() => console.log('4?'));
console.log('3');
```

## Exercise 2

Without running it, give the result of each expression: (a) `'7' * '3'`; (b) `'7' + 3 - 1`; (c) `[] == false`; (d) `[0 ?? 5, 0 || 5]`; (e) `typeof NaN`; (f) `[1, 2, 10].sort()`; (g) `Boolean('false')`.

## Exercise 3

This EduVerse reminder scheduler should print `Reminder: Algebra` and `Reminder: Biology`. In Node it prints `undefined undefined` twice instead. Find both bugs and fix them.

```js
const scheduler = {
  prefix: 'Reminder:',
  schedule(lessons) {
    for (var i = 0; i < lessons.length; i++) {
      setTimeout(function () {
        console.log(this.prefix, lessons[i]);
      }, 0);
    }
  },
};
scheduler.schedule(['Algebra', 'Biology']);
```

## Exercise 4

Write `splitPaise(totalPaise, parts)` for PayFlow that splits an integer amount into `parts` integer shares that add back to exactly `totalPaise`, giving any leftover paise to the first shares. Show `splitPaise(10000, 3)`, and explain why `(100 / 3).toFixed(2)` three times is wrong.

## Exercise 5

This React Native screen leaks memory each time it's opened. Identify every leak and rewrite the effect.

```jsx
function LiveClass({ socket, classId }) {
  const [messages, setMessages] = useState([]);
  useEffect(() => {
    socket.on('message', (m) => setMessages([...messages, m]));
    setInterval(() => socket.emit('ping', classId), 5000);
  }, []);
  return <MessageList data={messages} />;
}
```

---

# Model Homework Answers

### Exercise 1

```js
async function load() {
  console.log('2');
  await null;
  console.log('5');
}
console.log('1');
setTimeout(() => console.log('7'), 0);
load();
Promise.resolve().then(() => console.log('6'));
queueMicrotask(() => console.log('4?'));
console.log('3');
// Output:
// 1
// 2
// 3
// 5
// 6
// 4?
// 7
```

* `1` is synchronous. The timer queues `7` as a macrotask.
* Calling `load()` runs its body synchronously up to the first `await`, so `2` prints next. `await null` queues the rest of `load` as microtask #1.
* `.then` queues `6` as microtask #2; `queueMicrotask` queues `4?` as microtask #3. `3` prints synchronously.
* Microtasks run in the order they were queued: `5`, `6`, `4?`. The label `4?` was a trap — position in the source doesn't decide order, queue order does.
* Only then does the timer macrotask print `7`.

### Exercise 2

```js
console.log('7' * '3');          // → 21
console.log('7' + 3 - 1);        // → 72
console.log([] == false);        // → true
console.log([0 ?? 5, 0 || 5]);   // → [ 0, 5 ]
console.log(typeof NaN);         // → number
console.log([1, 2, 10].sort());  // → [ 1, 10, 2 ]
console.log(Boolean('false'));   // → true
```

| | Why |
| - | --- |
| (a) | `*` only works on numbers, so both strings convert: 7 × 3 = 21 |
| (b) | Left to right: `'7' + 3` is `'73'` (concatenation), then `'73' - 1` is 72 |
| (c) | `false` → 0; `[]` → `''` → 0; `0 == 0` |
| (d) | `??` replaces only `null`/`undefined`, so `0 ?? 5` is 0; `||` replaces any falsy value, so `0 || 5` is 5 |
| (e) | NaN ("not a number") is still of type number |
| (f) | Default sort compares strings: `'10'` comes before `'2'` |
| (g) | Any non-empty string is truthy |

> **Note:** mixing `??` with `||` or `&&` without parentheses, as in `null ?? 0 || 5`, is a `SyntaxError`. Write `(null ?? 0) || 5`.

### Exercise 3

**Bug 1 — `var` in the loop.** There is one `i`. The callbacks run after the loop, when `i === 2`, so `lessons[i]` is `undefined` for both.

**Bug 2 — `this` inside a regular `function`.** The timer, not `scheduler`, calls the callback, so `this` isn't `scheduler`. What it is depends on the host: Node passes its `Timeout` object (so `this.prefix` is `undefined`), browsers pass the global object in sloppy mode, and a plain strict-mode call gives `undefined`, where `this.prefix` throws a `TypeError`. Code must never depend on any of these.

```js
const scheduler = {
  prefix: 'Reminder:',
  schedule(lessons) {
    for (const lesson of lessons) {          // fresh binding per iteration
      setTimeout(() => {                     // arrow keeps schedule()'s this
        console.log(this.prefix, lesson);
      }, 0);
    }
  },
};
scheduler.schedule(['Algebra', 'Biology']);
// Output:
// Reminder: Algebra
// Reminder: Biology
```

### Exercise 4

```js
/** Splits integer paise into `parts` shares that sum exactly to `totalPaise`. */
function splitPaise(totalPaise, parts) {
  if (!Number.isSafeInteger(totalPaise) || !Number.isInteger(parts) || parts <= 0) {
    throw new RangeError('integer amount and positive part count required');
  }
  const base = Math.floor(totalPaise / parts);
  const remainder = totalPaise - base * parts;
  return Array.from({ length: parts }, (_, i) => base + (i < remainder ? 1 : 0));
}

const shares = splitPaise(10000, 3);
console.log(shares);                                   // → [ 3334, 3333, 3333 ]
console.log(shares.reduce((a, b) => a + b, 0));        // → 10000
console.log((100 / 3).toFixed(2));                     // → 33.33
console.log(Number((100 / 3).toFixed(2)) * 3);         // → 99.99
```

Rounding each share separately loses a paisa: three shares of ₹33.33 add to ₹99.99, so ₹0.01 vanishes and reconciliation fails. Working in integers and distributing the remainder explicitly guarantees the shares add back to the total; the rule for who gets the extra paisa is a business decision written into the code.

### Exercise 5

**Leaks and bugs:**

1. The `message` listener is never removed. Each visit adds another listener that keeps the old screen's closure — and its `messages` array — reachable.
2. The interval is never cleared, so pings continue forever after the screen closes, keeping `socket` and `classId` reachable and wasting battery.
3. **Stale closure:** `[...messages, m]` always reads the empty `messages` from the first render, so only the latest message survives.
4. The empty dependency array ignores `socket` and `classId` changes.

```jsx
function LiveClass({ socket, classId }) {
  const [messages, setMessages] = useState([]);

  useEffect(() => {
    const onMessage = (m) => setMessages((prev) => [...prev, m]);   // functional update
    socket.on('message', onMessage);
    const id = setInterval(() => socket.emit('ping', classId), 5000);

    return () => {                       // runs on unmount and before re-running
      socket.off('message', onMessage);
      clearInterval(id);
    };
  }, [socket, classId]);

  return <MessageList data={messages} />;
}
```

Verify the fix by opening and closing the screen several times and comparing Hermes heap snapshots in React Native DevTools: the number of listener closures and `messages` arrays should stay flat.

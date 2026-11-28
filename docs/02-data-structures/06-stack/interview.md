# Stack — Interview Questions

## Beginner

1. What is a stack, and what does LIFO mean?
2. What are the core stack operations and their costs?
3. What is stack underflow, and how do you prevent it?
4. Why is the end of an array, not the front, used as the top of an array-backed stack?
5. Name three places a mobile app uses a stack.

## Intermediate

1. How do you check whether a string of brackets is balanced?
2. How do you implement undo and redo?
3. Compare an array-backed stack with a linked stack.
4. Why shouldn't you use `java.util.Stack` in Kotlin or Java code?
5. How do you evaluate a postfix expression such as `3 4 + 2 *`?

## Senior

1. Explain the monotonic stack pattern and why "next greater element" is O(n).
2. How do you convert a recursive tree traversal into an iterative one, and why would you?
3. What is a loitering reference in an array-backed stack, and how do you avoid it?
4. How should the back stack behave after a payment completes, and how do you implement that on Android and Flutter?
5. How would you detect when a streamed JSON response is complete?

## Staff Engineer

1. Design undo/redo for a collaborative whiteboard used by a class of 40 students.
2. How would you protect a parser of untrusted nested input (JSON, templates) from abuse?
3. An AI agent decomposes goals into sub-goals. How would you design its task stack to stay bounded and observable?

---

# Model Interview Answers

## Beginner

### Q1. What is a stack, and what does LIFO mean?

**Answer**

A stack is a collection where items are added and removed at only one end, the top. LIFO — last in, first out — means the most recently added item is always the first removed, like a pile of plates. It models nested work, where the most recently started task must finish first: function calls, open brackets, navigation screens, and undoable edits.

---

### Q2. What are the core stack operations and their costs?

**Answer**

`push(x)` adds x on top, `pop()` removes and returns the top, `peek()` returns the top without removing it, and `isEmpty()`/`size` report the contents. All are O(1); push on an array-backed stack is O(1) amortized because the array occasionally resizes. Searching for an arbitrary item is O(n), and most stack APIs don't offer it.

---

### Q3. What is stack underflow, and how do you prevent it?

**Answer**

Underflow is popping or peeking an empty stack. Prevent it by checking `isEmpty()` first, or by using APIs that return an optional instead of throwing — Kotlin's `removeLastOrNull()`, Swift's `popLast()`, or JavaScript's `pop()` (which returns `undefined`). In algorithms such as bracket matching, an empty stack when a closer arrives is itself the answer: the input is unbalanced.

---

### Q4. Why is the end of an array, not the front, used as the top of an array-backed stack?

**Answer**

Appending to and removing from the end of a dynamic array are O(1) (amortized for appends) because no other element moves. Inserting or removing at the front shifts every element by one position — O(n) per operation. Using the end as the top keeps every stack operation O(1).

---

### Q5. Name three places a mobile app uses a stack.

**Answer**

Navigation back stacks (Android Navigation, Flutter's `Navigator`, `UINavigationController`, React Navigation's stack navigator); undo/redo in editors; and the call stack of every thread. Others include iterative traversal of view or data trees, bracket validation in parsers, and tracking nesting in streamed JSON.

---

## Intermediate

### Q1. How do you check whether a string of brackets is balanced?

**Answer**

Scan left to right. Push every opener. For each closer, pop the top and check that it's the matching opener; if the stack is empty or the pair doesn't match, the string is unbalanced. At the end, the string is balanced only if the stack is empty. Each character is pushed or popped at most once, so it's O(n) time and O(n) space in the worst case.

---

### Q2. How do you implement undo and redo?

**Answer**

Use two stacks. Recording an action pushes it on the undo stack and clears the redo stack, because a new edit makes the old redo history invalid. Undo pops from the undo stack, reverses the action, and pushes it on the redo stack; redo does the opposite. Cap the undo stack (for example 100 actions) by dropping the oldest, which is O(1) if the stack is a deque.

---

### Q3. Compare an array-backed stack with a linked stack.

**Answer**

Both give O(1) push and pop. The array-backed stack stores references contiguously, so it uses less memory per item and is cache-friendly, but push occasionally triggers an O(n) resize (amortized O(1)). The linked stack allocates a node per item — more memory and pointer chasing — but every push is O(1) in the worst case. The array-backed stack is the default on every platform.

---

### Q4. Why shouldn't you use `java.util.Stack` in Kotlin or Java code?

**Answer**

`java.util.Stack` extends `Vector`, so every method is `synchronized` — paying for locks even on a single thread — and it inherits methods like `get(index)` and `insertElementAt`, letting code break the stack discipline. Its own documentation recommends the `Deque` interface, implemented by `ArrayDeque`. In Kotlin, use `kotlin.collections.ArrayDeque` with `addLast`/`removeLast`, or a `MutableList`.

---

### Q5. How do you evaluate a postfix expression such as `3 4 + 2 *`?

**Answer**

Scan the tokens. Push numbers. For an operator, pop the top two values — the first pop is the right operand, the second the left — apply the operator, and push the result. At the end, exactly one value should remain. For `3 4 + 2 *`: push 3, push 4, `+` → 7, push 2, `*` → 14. It's O(n) and needs no parentheses or precedence rules.

---

## Senior

### Q1. Explain the monotonic stack pattern and why "next greater element" is O(n).

**Answer**

The stack holds indexes still waiting for their next greater value, with values decreasing from bottom to top. For each new value, pop every waiting index whose value is smaller — the new value is their answer — then push the new index. Although there's a `while` inside the `for`, each index is pushed exactly once and popped at most once, so total work is at most 2n operations: O(n). For `[2, 1, 5, 3, 6]` the result is `[5, 5, 6, 6, -1]`.

---

### Q2. How do you convert a recursive tree traversal into an iterative one, and why would you?

**Answer**

Replace the call stack with an explicit stack: push the root, then loop — pop a node, process it, and push its children (in reverse order if you want left-to-right preorder). The explicit stack lives on the heap, so it can grow far beyond the roughly 1 MB thread stack; recursion on a very deep or user-controlled tree can throw `StackOverflowError` or crash. The cost is O(n) time and O(depth) to O(n) memory either way.

---

### Q3. What is a loitering reference in an array-backed stack, and how do you avoid it?

**Answer**

If `pop()` only decrements `size` without clearing `items[size]`, the array still references the popped object, so the garbage collector can't free it while the stack is alive. With large objects (bitmaps, view models) that's a memory leak. Set the vacated slot to null on pop. Library types such as `ArrayDeque` already do this.

---

### Q4. How should the back stack behave after a payment completes, and how do you implement that on Android and Flutter?

**Answer**

After success, Back must not return to the payment form, where it could be resubmitted or show stale state. Pop the payment flow off the stack and push the receipt: on Android, `navigate(R.id.receipt) { popUpTo(R.id.cart) }`; in Flutter, `Navigator.pushAndRemoveUntil(receiptRoute, ModalRoute.withName('/cart'))`. Back from the receipt then returns to the cart. Idempotency keys on the server remain the real protection against double charges; the back stack prevents the confusing path to them.

---

### Q5. How would you detect when a streamed JSON response is complete?

**Answer**

Keep a stack of open brackets and update it with each new chunk only: push on `{` or `[`, pop on `}` or `]`, and ignore brackets inside strings (tracking quotes and backslash escapes). When the stack becomes empty after at least one opener, the top-level value is complete — then call `JSON.parse` once. This reads each character once (O(n) total), unlike re-parsing the whole buffer after every chunk, which is O(n × chunks). The stack depth also gives a free progress signal.

---

## Staff Engineer

### Q1. Design undo/redo for a collaborative whiteboard used by a class of 40 students.

**Answer**

Keep undo and redo stacks **per user**, not global: a student's undo should reverse their own last stroke, not the teacher's. Record operations as invertible commands with stable object IDs (add stroke, move object, delete) rather than snapshots, so undo sends an inverse operation through the same sync path. Because others may have changed the same object, undo must handle conflicts — skip or transform an inverse that no longer applies. Bound each stack (for example 100 operations) by dropping the oldest, and clear redo on a new edit. Persist recent stacks locally so undo survives a process restart. Measure memory per board and the rate of failed inverses.

---

### Q2. How would you protect a parser of untrusted nested input (JSON, templates) from abuse?

**Answer**

Nesting depth is the attack surface: `[[[[…]]]]` with a million levels overflows a recursive parser's call stack or exhausts memory. Use a parser with an explicit stack or a configured maximum depth, and reject input beyond a sensible limit (for example 64 levels). Also cap total input size and element counts, set time limits, and parse off the main thread. Validate structure against a schema after parsing, and fail closed: a payment config that fails validation keeps the last known good version. Fuzz the parser with deep and malformed input in CI.

---

### Q3. An AI agent decomposes goals into sub-goals. How would you design its task stack to stay bounded and observable?

**Answer**

Model pending work as an explicit stack of task frames — goal, parent, depth, budget spent — and process depth-first so each sub-goal completes before its siblings. Bound it three ways: maximum depth, maximum total tasks, and a token or time budget inherited from the parent, so a runaway decomposition fails fast. When a limit trips, pop back to the parent with a partial result instead of crashing. Make the stack observable: log push/pop events with IDs so a trace shows exactly where time and tokens went, and expose the current path ("Plan week → Day 2 → Find exercises") in the UI. Persist the stack so a long task survives the app being backgrounded.

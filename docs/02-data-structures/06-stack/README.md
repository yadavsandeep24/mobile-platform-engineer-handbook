# Chapter 13 – Stack

> **Volume 2 – Data Structures**
>
> *"A stack only ever answers one question: what did I do last?"*

---

## 1. Introduction

A student opens EduVerse, taps a course, opens a lesson, then taps "Buy certificate" and reaches PayFlow's payment screen. They press **Back** three times and land exactly where they started, in the reverse order they arrived.

The app tracks those screens in a **back stack**: every new screen is placed on top, and Back always removes the top one. The last screen opened is the first one closed.

That rule — **last in, first out (LIFO)** — defines the **stack**, the simplest restricted data structure. A stack allows only three operations: **push** an item on top, **pop** the top item off, and **peek** at the top item. You can't reach into the middle.

That restriction is the point. Because only the top matters, a stack is trivial to implement on a [dynamic array](../02-dynamic-arrays/README.md) or a [linked list](../03-linked-list/README.md), every operation is O(1), and it models a surprising amount of computing: function calls ([Chapter 3](../../01-computer-science-foundations/03-stack-vs-heap/README.md)), undo, bracket matching, expression evaluation, depth-first search, and tracking nesting in streamed AI output.

<!-- diagram: diagrams/01-back-stack.mmd -->
```mermaid
flowchart TB
    Top["Top · Payment screen"] --- M["Review order"] --- B["Course details"] --- Bot["Bottom · Home"]
    Push["Open a screen → push"] -.-> Top
    Pop["Press Back → pop"] -.-> Top
```

### Learning Objectives

After completing this chapter, you will be able to:

* Define a stack and its LIFO rule, and implement push, pop, and peek in O(1).
* Implement a stack on an array and on a linked list, and choose between them.
* Use stacks to match brackets, evaluate expressions, implement undo/redo, and traverse trees iteratively.
* Apply the monotonic stack pattern to "next greater element" problems in O(n).
* Pick the right stack type on each platform (and avoid `java.util.Stack`).
* Recognize stacks in navigation, the call stack, and streaming parsers.

---

## 2. Why Was the Stack Invented?

### The Problem: Nested Work

Much of computing is **nested**: a function calls a function that calls a function; an expression contains a parenthesized expression; a screen opens a screen that opens a screen. Nested work always finishes in the reverse order it started — the innermost part completes first.

### The Idea: Only Track the Most Recent Item

If the most recently started piece of work is always the next to finish, you only ever need access to the most recent item. Alan Turing described a stack-like mechanism for subroutine return addresses in 1945–46, and in 1955 Friedrich Bauer and Klaus Samelson used a stack to translate arithmetic expressions — work that shaped compilers ever since. Hardware followed: today every CPU has a stack pointer register, and every thread has a call stack ([Chapter 3](../../01-computer-science-foundations/03-stack-vs-heap/README.md#4-internal-working)).

### Why Restricting Access Helps

Allowing only push, pop, and peek makes a stack:

* **Fast** — no searching, no shifting; every operation touches only the top.
* **Simple to reason about** — the state at any moment is "what's still open".
* **Hard to misuse** — code can't accidentally depend on the middle of the structure.

> **Clarification:** The **stack data structure** and **the call stack** (the memory region from Chapter 3) are different things with the same name and the same LIFO rule. The call stack is one specific, hardware-supported stack.

---

## 3. Problem Statement

> **How can a program keep track of nested, unfinished work so that it always resumes the most recent piece first?**

### EduVerse

Navigation between course, lesson, and quiz screens; undo and redo in the notes editor and whiteboard; evaluating formulas typed into a math quiz; walking nested course modules without recursion.

### PayFlow

The checkout back stack; validating nested braces in receipt templates and server JSON; tracking nesting depth as an AI assistant streams a JSON payment plan.

### Engineering Challenge

| Application     | Stack use | What's on the stack |
| --------------- | --------- | ------------------- |
| Messaging App | Back navigation through chats and threads | Screens |
| Video Streaming | Undo in a clip editor | Edit actions |
| FinTech App | Checkout back stack; JSON nesting checks | Screens; open brackets |
| EdTech App | Notes undo/redo; formula evaluation | Actions; operators and numbers |
| AI Assistant | Agent sub-tasks; streamed JSON validation | Pending tasks; open brackets |

Engineers must decide:

* Is the work truly nested (LIFO), or first-come-first-served (a [queue](../07-queue/README.md))?
* Array-backed or linked?
* Should the stack be bounded (undo history, recursion depth)?
* Is the stack shared between threads?

---

## 4. Internal Working

### The Operations

| Operation | Meaning | Cost |
| --------- | ------- | ---: |
| `push(x)` | Put x on top | O(1) amortized (array) / O(1) (linked) |
| `pop()` | Remove and return the top | O(1) |
| `peek()` / `top()` | Return the top without removing it | O(1) |
| `isEmpty()` / `size` | Check contents | O(1) |

Popping or peeking an empty stack is an error — **stack underflow** — and code must check `isEmpty()` first or handle a null result.

<!-- diagram: diagrams/02-lifo.mmd -->
```mermaid
flowchart TB
    P1["push A → [A]"] --> P2["push B → [A, B]"]
    P2 --> P3["push C → [A, B, C]"]
    P3 --> O1["pop → C · [A, B]"]
    O1 --> O2["pop → B · [A]"]
```

### Array-Backed Stack

Use the **end** of a dynamic array as the top. Push appends, pop removes the last element — no shifting, so both are O(1) (push is amortized because of occasional resizing, as in [Chapter 9](../02-dynamic-arrays/README.md#7-time-complexity)).

<!-- diagram: diagrams/03-array-stack.mmd -->
```mermaid
flowchart TB
    subgraph Arr["backing array · size 3"]
        direction LR
        A0["[0] A"] --- A1["[1] B"] --- A2["[2] C ← top"] --- A3["[3] ·"]
    end
    Arr --> Ops["push: write at size · pop: read size − 1<br/>O(1) amortized"]
```

> **Note:** Using the *front* of an array as the top would make every push and pop shift all elements — O(n). The end is the only sensible top.

### Linked Stack

Use the **head** of a singly linked list as the top. Push creates a new head; pop moves the head forward. Both are O(1) with no resizing, at the cost of one node object per element.

<!-- diagram: diagrams/04-linked-stack.mmd -->
```mermaid
flowchart TB
    T["top"] --> C["C"] --> B["B"] --> A["A"] --> N["null"]
    T -.- Ops["push: new head · pop: head = head.next · O(1)"]
```

| | Array-backed | Linked |
| --- | --- | --- |
| Push / pop | O(1) amortized / O(1) | O(1) / O(1) |
| Memory per element | One reference (plus spare capacity) | A node (~16 bytes overhead) |
| Cache behavior | Excellent | Pointer chasing |
| Worst-case push | O(n) during a resize | O(1) |

Array-backed stacks are the default on every platform.

### The Call Stack Connection

Every function call pushes a frame; every return pops it. Recursion uses the call stack implicitly — which is why deep recursion can overflow it, and why converting recursion to a loop with an **explicit** stack on the heap removes that risk ([Chapter 3](../../01-computer-science-foundations/03-stack-vs-heap/README.md#8-space-complexity)).

<!-- diagram: diagrams/06-call-stack.mmd -->
```mermaid
flowchart TB
    F3["validate() · top"] --- F2["checkout()"] --- F1["main()"]
    F3 -.- N["Returning pops validate() first<br/>see Chapter 3"]
```

---

## 5. Stack Representation

An array-backed stack is two fields:

| Field | Meaning |
| ----- | ------- |
| `items` | Backing array (dynamic) |
| `size` | Number of items; the top is at `size − 1` |

| State | `items` | `size` | Top |
| ----- | ------- | -----: | --- |
| Empty | `[·, ·, ·, ·]` | 0 | — |
| After push A, B | `[A, B, ·, ·]` | 2 | B |
| After push C | `[A, B, C, ·]` | 3 | C |
| After pop | `[A, B, ·, ·]` | 2 | B |

On the JVM, a correct `pop` also clears the vacated slot (`items[size] = null`) so the popped object can be garbage-collected — otherwise the array keeps a reference to it, a subtle memory leak ([Chapter 6](../../01-computer-science-foundations/06-references/README.md#8-space-complexity)).

---

## 6. Step-by-Step Execution

Let's check whether a string of brackets is balanced — the core of validating JSON, templates, and code.

```kotlin
fun isBalanced(s: String): Boolean {
    val stack = ArrayDeque<Char>()
    val pairs = mapOf(')' to '(', ']' to '[', '}' to '{')
    for (ch in s) {
        when (ch) {
            '(', '[', '{' -> stack.addLast(ch)                       // push opener
            ')', ']', '}' -> if (stack.removeLastOrNull() != pairs[ch]) return false
        }
    }
    return stack.isEmpty()                                           // nothing left open
}
```

Input: `{[()]}`

**Step 1:** `{` is an opener → push. Stack: `{`.

**Step 2:** `[` → push. Stack: `{ [`.

**Step 3:** `(` → push. Stack: `{ [ (`.

**Step 4:** `)` → pop `(`; it matches. Stack: `{ [`.

**Step 5:** `]` → pop `[`; it matches. Stack: `{`.

**Step 6:** `}` → pop `{`; it matches. Stack: empty.

**Step 7:** End of input and the stack is empty → **balanced**.

For `{[(])}`, step 4 sees `]` while `(` is on top — a mismatch, so the function returns false immediately. For `{[`, the input ends with two openers still on the stack — unbalanced.

Each character is pushed or popped at most once: **O(n) time, O(n) space** in the worst case (all openers).

<!-- diagram: diagrams/05-brackets.mmd -->
```mermaid
flowchart TB
    In["Input: { [ ( ) ] }"] --> S1["{ → push"]
    S1 --> S2["[ → push"]
    S2 --> S3["( → push"]
    S3 --> S4[") matches ( → pop"]
    S4 --> S5["] matches [ → pop"]
    S5 --> S6["} matches { → pop"]
    S6 --> R["Stack empty at the end → balanced"]
```

---

## 7. Time Complexity

| Operation | Array-backed | Linked |
| --------- | -----------: | -----: |
| push | O(1) amortized | O(1) |
| pop | O(1) | O(1) |
| peek | O(1) | O(1) |
| search (if allowed) | O(n) | O(n) |
| size / isEmpty | O(1) | O(1) |

| Algorithm built on a stack | Time | Space |
| -------------------------- | ---: | ----: |
| Balanced brackets | O(n) | O(n) |
| Evaluate postfix expression | O(n) | O(n) |
| Iterative DFS on a tree | O(n) | O(depth) to O(n) |
| Next greater element (monotonic stack) | O(n) | O(n) |
| Undo / redo per action | O(1) | O(history) |

### The Monotonic Stack: O(n) for "Next Greater"

"For each value, find the next value to its right that's larger" looks like it needs nested loops — O(n²). A **monotonic stack** keeps the indexes still waiting for an answer in decreasing order of value. When a bigger value arrives, it resolves every smaller waiting index on top.

```kotlin
fun nextGreater(values: IntArray): IntArray {
    val result = IntArray(values.size) { -1 }
    val waiting = ArrayDeque<Int>()                    // indexes, values decreasing from bottom to top
    for (i in values.indices) {
        while (waiting.isNotEmpty() && values[waiting.last()] < values[i]) {
            result[waiting.removeLast()] = values[i]   // values[i] is their next greater
        }
        waiting.addLast(i)
    }
    return result
}
// nextGreater([2, 1, 5, 3, 6]) → [5, 5, 6, 6, -1]
```

Each index is pushed once and popped at most once, so the total work is O(n) despite the nested `while`.

<!-- diagram: diagrams/08-monotonic.mmd -->
```mermaid
flowchart TB
    In["values: 2 · 1 · 5 · 3 · 6"] --> A["5 arrives → resolves 1 and 2"]
    A --> B["6 arrives → resolves 3 and 5"]
    B --> R["next greater: 5 · 5 · 6 · 6 · −1<br/>each index pushed and popped once → O(n)"]
```

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| n items | O(n) — array-backed: n references plus spare capacity; linked: n nodes |
| Each operation | O(1) extra |
| Recursion vs explicit stack | Same O(depth) — but the explicit stack lives on the large heap, not the ~1 MB thread stack |

### Bound Stacks That Grow with Use

An undo stack that keeps every edit forever grows without limit. Cap it — for example the last 100 actions — by dropping from the bottom. A [deque](../08-deque/README.md) or ring buffer makes "drop the oldest" O(1).

---

## 9. Advantages and Risks

**Advantages:**

* Every operation is O(1).
* Natural model for nested work: calls, brackets, navigation, undo.
* Turns recursion into iteration safely.
* Simple to implement correctly.

**Risks:**

* **Underflow** — popping an empty stack.
* **Unbounded growth** — undo histories and explicit DFS stacks on huge inputs.
* **Wrong structure** — using a stack when order should be first-come-first-served (a queue).
* **Legacy types** — `java.util.Stack` synchronizes every call and extends `Vector`, exposing random access.
* **Loitering references** — a pop that doesn't clear the slot keeps the object alive.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Undo/redo for a notes editor with a bounded history. */
class UndoManager<T>(private val maxHistory: Int = 100) {
    private val undo = ArrayDeque<T>()
    private val redo = ArrayDeque<T>()

    fun record(action: T) {
        undo.addLast(action)
        if (undo.size > maxHistory) undo.removeFirst()   // drop the oldest — O(1) on a deque
        redo.clear()                                      // a new edit invalidates redo
    }

    fun undo(): T? = undo.removeLastOrNull()?.also { redo.addLast(it) }
    fun redo(): T? = redo.removeLastOrNull()?.also { undo.addLast(it) }

    val canUndo get() = undo.isNotEmpty()
    val canRedo get() = redo.isNotEmpty()
}
```

What happens internally:

* `ArrayDeque` is a circular array: `addLast` / `removeLast` are O(1) amortized, and `removeFirst` makes the cap O(1) too.
* `removeLastOrNull()` returns null on an empty stack instead of throwing — underflow handled.
* `java.util.Stack` would also work, but every method is `synchronized` and it extends `Vector`; the Java documentation recommends `Deque` implementations such as `ArrayDeque` instead.

<!-- diagram: diagrams/07-undo-redo.mmd -->
```mermaid
flowchart TB
    E["New edit"] --> U["push onto undo stack<br/>clear redo stack"]
    U ~~~ Undo["Undo"]
    Undo --> M1["pop undo → reverse it<br/>push onto redo"]
    M1 ~~~ Redo["Redo"]
    Redo --> M2["pop redo → reapply it<br/>push onto undo"]
```

<!-- diagram: diagrams/11-java-stack-legacy.mmd -->
```mermaid
flowchart TB
    Q["Need a stack in Kotlin / Java"]
    Q --> Old["java.util.Stack<br/>extends Vector · every call synchronized"]
    Q --> New["ArrayDeque<br/>push / pop / peek · no locking"]
    Old --> OR["Legacy · avoid in new code"]
    New --> NR["Recommended by the Deque docs"]
```

---

## 11. Dart Example

```dart
/// Evaluates a postfix (Reverse Polish) expression: "3 4 + 2 *" → 14.
num evaluatePostfix(String expr) {
  final stack = <num>[];                       // List as a stack: add / removeLast
  for (final token in expr.split(' ').where((t) => t.isNotEmpty)) {
    final value = num.tryParse(token);
    if (value != null) {
      stack.add(value);                        // push operand
      continue;
    }
    if (stack.length < 2) throw FormatException('Missing operand before $token');
    final b = stack.removeLast(), a = stack.removeLast();
    stack.add(switch (token) {
      '+' => a + b,
      '-' => a - b,
      '*' => a * b,
      '/' => a / b,
      _ => throw FormatException('Unknown operator $token'),
    });
  }
  if (stack.length != 1) throw const FormatException('Malformed expression');
  return stack.single;
}

void main() {
  print(evaluatePostfix('3 4 + 2 *'));        // 14
}
```

* A Dart `List` is a dynamic array; `add` and `removeLast` make it an O(1) stack.
* Postfix notation removes the need for parentheses: operators always apply to the top two values. Converting infix (`(3 + 4) * 2`) to postfix is itself a stack algorithm (Dijkstra's shunting-yard).

---

## 12. Android Example

**The back stack.** The Navigation component keeps destinations on a back stack: `navigate()` pushes, the system Back action pops, and `popBackStack(destination, inclusive)` pops several entries at once.

```kotlin
// After a successful payment, don't let Back return to the payment form:
navController.navigate(R.id.receiptFragment) {
    popUpTo(R.id.cartFragment) { inclusive = false }   // pop everything above the cart
}
```

* `popUpTo` pops the payment and review destinations off the back stack before pushing the receipt, so Back from the receipt returns to the cart, not to a stale payment form.
* Deep links that open a screen directly can construct a synthetic back stack, so Back still leads somewhere sensible.

**Iterative traversal.** Walking a deep view hierarchy or a nested course tree with an explicit `ArrayDeque` avoids `StackOverflowError` on pathological depth ([Chapter 3](../../01-computer-science-foundations/03-stack-vs-heap/README.md#12-android-example)).

<!-- diagram: diagrams/09-iterative-dfs.mmd -->
```mermaid
flowchart TB
    S["push root"] --> L{"stack empty?"}
    L -->|"no"| P["pop node · visit it"]
    P --> C["push its children"]
    C --> L
    L -->|"yes"| D["done"]
```

---

## 13. Flutter Example

```dart
import 'package:flutter/material.dart';

void openReceipt(BuildContext context) {
  // Push the receipt and remove every route above the cart.
  Navigator.of(context).pushAndRemoveUntil(
    MaterialPageRoute(builder: (_) => const ReceiptPage()),
    ModalRoute.withName('/cart'),
  );
}

class ReceiptPage extends StatelessWidget {
  const ReceiptPage({super.key});
  @override
  Widget build(BuildContext context) => const Scaffold(body: Center(child: Text('Paid')));
}
```

* `Navigator` manages a stack of routes: `push`, `pop`, `pushReplacement`, and `pushAndRemoveUntil`.
* Popping the stack disposes the popped route's widgets — the stack defines what stays alive.

---

## 14. iOS Example

```swift
struct Stack<Element> {
    private var items: [Element] = []
    mutating func push(_ item: Element) { items.append(item) }   // amortized O(1)
    mutating func pop() -> Element? { items.popLast() }           // O(1); nil when empty
    func peek() -> Element? { items.last }
    var isEmpty: Bool { items.isEmpty }
}

var history = Stack<String>()
history.push("Course")
history.push("Lesson")
print(history.pop() ?? "empty")   // Lesson
```

* Swift's `Array` with `append` / `popLast` is the standard stack. `popLast` returns an optional, so underflow is handled by the type system.
* `UINavigationController` is a stack of view controllers (`pushViewController`, `popViewController`, `popToViewController`), and SwiftUI's `NavigationStack` with a path array works the same way.

---

## 15. React Native Example

```ts
// Track open brackets across streamed chunks; report when the JSON object is complete.
class JsonNesting {
  private stack: string[] = [];
  private inString = false;
  private escaped = false;

  /** Feed the next chunk; returns true when every opened bracket has been closed. */
  feed(chunk: string): boolean {
    for (const ch of chunk) {
      if (this.escaped) { this.escaped = false; continue; }
      if (this.inString) {
        if (ch === '\\') this.escaped = true;
        else if (ch === '"') this.inString = false;
        continue;
      }
      if (ch === '"') this.inString = true;
      else if (ch === '{' || ch === '[') this.stack.push(ch);
      else if (ch === '}' || ch === ']') this.stack.pop();
    }
    return this.stack.length === 0;
  }
}
```

* JavaScript arrays are dynamic arrays; `push` / `pop` are amortized O(1).
* React Navigation's stack navigator models screens as a stack too (`navigation.push`, `goBack`, `popToTop`).

---

## 16. FinTech Example

### Checkout Navigation

PayFlow's checkout pushes Cart → Review → Payment → Authentication. After success, it pops back to the cart before showing the receipt, so Back can't resubmit a completed payment. The back stack is part of payment safety, not just navigation.

### Validating Nested Data

Receipt templates use nested sections (an `items` section opened and later closed), and server configuration arrives as nested JSON. A stack verifies that every opened section is closed in the right order, in one pass. For untrusted input, also cap the stack depth — the same protection as the JSON depth guard in [Chapter 3](../../01-computer-science-foundations/03-stack-vs-heap/README.md#16-fintech-example).

---

## 17. EdTech Example

| EduVerse feature | Stack use |
| ---------------- | --------- |
| Course → lesson → quiz navigation | Back stack |
| Notes and whiteboard undo/redo | Two bounded stacks |
| Math quiz formula answers | Shunting-yard to postfix, then postfix evaluation |
| Walking nested modules | Explicit stack instead of recursion |
| Validating teacher-authored rich text | Matching open and close tags |

---

## 18. AI Example

* **Streamed structured output.** Models stream JSON token by token. A bracket stack updated per chunk tells the UI when the object is complete — and how deep it is — without re-reading earlier text ([Design Decision Lab](#21-design-decision-lab)).
* **Agent sub-tasks.** An agent that breaks a goal into sub-goals, and those into sub-sub-goals, works through them depth-first with a stack. Capping the stack depth prevents runaway decomposition.
* **Parsing.** Tokenizers and grammar-constrained decoding track nesting with stacks to ensure generated output stays well-formed.

<!-- diagram: diagrams/10-streaming-json.mmd -->
```mermaid
flowchart TB
    C1["chunk 1: {#quot;plan#quot;:[{"] --> S1["stack: { [ {"]
    S1 --> C2["chunk 2: #quot;step#quot;:1}"] --> S2["stack: { ["]
    S2 --> C3["chunk 3: ]}"] --> S3["stack empty → JSON complete"]
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a document editor, you would implement undo/redo with two bounded stacks and clear redo on every new edit. |
| **Stripe** | If designing a checkout flow, you would pop the payment screens off the back stack after success so Back can't resubmit. |
| **Adyen** | If designing a terminal app's nested menus, you would model navigation as a stack with a "home" action that pops to the root. |
| **Razorpay** | If designing template rendering for receipts, you would validate nested sections with a stack and cap the nesting depth. |
| **PhonePe** | If designing deep links into a payment screen, you would build a synthetic back stack so Back leads to the home screen. |
| **Physics Wallah** | If designing a formula answer checker, you would convert answers to postfix with a stack and evaluate them deterministically. |
| **Teachmint** | If designing a whiteboard, you would keep a bounded undo stack per board to cap memory. |

---

## 20. Architecture Insight

A Staff Engineer reaches for a stack whenever work is **nested** — and makes its bounds and lifetime explicit.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Implicit vs explicit | Recursion — concise, uses the call stack | Explicit stack — survives any depth |
| Unbounded vs bounded | Keep all history | Cap history, drop the oldest |
| Array vs linked | Array — fast, compact | Linked — no resize spikes |
| Navigation simplicity vs safety | Push every screen | Pop finished flows (payments) |

How experienced teams apply this:

* **Model flows as stacks deliberately** — and decide what Back means after irreversible actions.
* **Bound every stack fed by users** — undo history, nesting depth, agent recursion.
* **Prefer `ArrayDeque` / arrays** over legacy synchronized stacks.
* **Use explicit stacks** for traversal of user-controlled trees.

Experienced engineers ask:

> "When this finishes, what should happen next — the most recent thing, or the oldest?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's AI tutor streams a study plan as JSON in about 400 chunks. The UI should render the plan as soon as the JSON is complete, and show "still generating" until then.

**Should the team:**

* **Option A** — After every chunk, try `JSON.parse` on all the text received so far?
* **Option B** — Keep a bracket stack (aware of strings and escapes) and update it with only the new chunk; the JSON is complete when the stack is empty?

<!-- diagram: diagrams/12-json-decision.mmd -->
```mermaid
flowchart TB
    S["AI response streams in 400 chunks<br/>show the plan once the JSON is complete"] --> D{"How to detect completion?"}
    D -->|"Option A"| A["Try JSON.parse on all text<br/>after every chunk"]
    D -->|"Option B"| B["Update a bracket stack<br/>with each new chunk only"]
    A --> AR["Re-reads everything each time<br/>O(n²) total"]
    B --> BR["Reads each character once<br/>O(n) total"]
```

**Discussion:** Option A re-reads the entire accumulated text on every chunk. With n characters arriving in k chunks, that's roughly O(n × k) — quadratic as responses grow — and a failed parse throws an exception each time, which is itself costly.

Option B reads each character exactly once: O(n) total, O(depth) memory. It also knows the current nesting depth, which can drive a progress indicator. Once the stack is empty, a single `JSON.parse` produces the object.

Production apps choose **Option B**. The general pattern: when input arrives incrementally, keep incremental state — and for nested input, that state is a stack.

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

* A stack is last in, first out: push, pop, and peek — all O(1).
* Implement it on the end of a dynamic array (default) or the head of a linked list.
* Stacks model nested work: function calls, brackets, navigation, undo/redo, depth-first traversal.
* Balanced brackets and postfix evaluation are single-pass O(n) stack algorithms.
* A monotonic stack solves "next greater element" in O(n).
* Use `ArrayDeque` (Kotlin), `List` (Dart), `Array` (Swift), and arrays (JS); avoid `java.util.Stack`.
* Handle underflow, clear popped slots, and bound stacks fed by user actions.

**Next chapters:** [Circular Linked List](../05-circular-linked-list/README.md) · [Queue](../07-queue/README.md) · [Deque](../08-deque/README.md)

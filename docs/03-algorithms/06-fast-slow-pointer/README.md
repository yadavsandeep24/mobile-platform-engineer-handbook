# Chapter 30 – Fast & Slow Pointer

> **Volume 3 – Algorithms**
>
> *"If the hare ever laps the tortoise, the track is a loop."*

---

## 1. Introduction

EduVerse lessons have a **Continue** button. Each lesson stores the ID of the lesson that comes next, and the app follows those links: lesson 1 → lesson 2 → lesson 3, and so on, until a lesson has no next lesson.

One day a content editor reorders a course and accidentally points lesson 5 back at lesson 3. Students who reach lesson 5 now loop through lessons 3, 4 and 5 forever. Worse, the offline downloader follows the same links to decide what to fetch, and it never finishes: it spins on the device's CPU, draining the battery.

<!-- diagram: diagrams/01-looping-chain.mmd -->
```mermaid
flowchart TB
    A["Lesson 1"] --> B["Lesson 2"]
    B --> C["Lesson 3"]
    C --> D["Lesson 4"]
    D --> E["Lesson 5"]
    E -->|"bad content edit"| C
```

How can code walking a chain of "next" links tell that it's going in circles?

The obvious answer is to remember every lesson you've visited in a set and stop when you see one again. That works, but it costs memory for every node in the chain, and sometimes you can't afford that, or can't attach anything to the nodes.

There's a beautiful alternative that needs only **two references**. Send two walkers down the chain: a **slow** one that takes one step at a time and a **fast** one that takes two. If the chain ends, the fast walker reaches the end first. If the chain loops, the fast walker can never escape the loop, so it eventually catches up with the slow one from behind. When they land on the same node, you've proven there's a cycle.

This is the **fast and slow pointer** technique, also called the **tortoise and hare** or **Floyd's cycle-finding algorithm**. With a little more work, the same two pointers find where the loop starts and how long it is, and in a different setting they find the middle of a list in one pass.

### Learning Objectives

After completing this chapter, you will be able to:

* Detect a cycle in a linked structure or a repeated-function sequence with O(1) extra memory.
* Prove why the fast and slow pointers must meet, and why they meet within a bounded number of steps.
* Find the cycle's entrance and its length.
* Find the middle of a linked list, and the kth node from the end, in one pass.
* Choose between Floyd's algorithm, a visited set and a coloring pass, including the case where per-walk O(1) memory is the wrong choice.
* Recognize cycle bugs in mobile systems: content links, redirect chains, fallback configs, reply chains, retain cycles and AI agent loops.

---

## 2. Why Was the Fast & Slow Pointer Invented?

### The Problem: Sequences That Might Repeat

Many structures in software have exactly **one successor** per element:

* A singly linked list: each node points to the next.
* A configuration chain: each gateway names its fallback, each URL its redirect target.
* A repeated function: x, f(x), f(f(x)), … such as a pseudo-random number generator, or a state machine with deterministic transitions.

If the set of possible elements is finite, the last case **must** eventually repeat: there are only so many states, so some state comes up twice, and from then on the sequence cycles. The shape is like the Greek letter ρ (rho): a **tail** leading into a **loop**.

<!-- diagram: diagrams/02-rho-shape.mmd -->
```mermaid
flowchart TB
    H["head"] --> T["tail · μ nodes"]
    T --> E["cycle entrance"]
    E --> L["loop · λ nodes"]
    L -->|"back to the entrance"| E
```

The question "does this sequence cycle, and where?" comes up in debugging corrupted data structures, in validating configuration, in measuring the period of random number generators, and in number theory.

### Why the Obvious Approach Wasn't Always Enough

Storing every visited element in a set answers the question immediately, but it needs memory proportional to the number of elements visited. For a random number generator with a period in the billions, that's impossible. For an embedded or low-memory system, it might be too expensive. And for a linked structure owned by someone else, you may not be able to mark the nodes.

### The Solution

Robert W. Floyd's name is attached to the tortoise-and-hare method. Donald Knuth attributes it to Floyd in *The Art of Computer Programming*, although Floyd doesn't seem to have published it himself. Several related algorithms followed:

* **Pollard's rho algorithm** (John Pollard, 1975) uses cycle detection to factor integers, which is where the "rho" name comes from.
* **Brent's algorithm** (Richard Brent, 1980) finds cycles with fewer function evaluations on average, using a "teleporting" tortoise that jumps forward at powers of two.

> **Clarification:** "Pointer" here means any reference to a current position: a node reference, an index into an array, a key into a map, or a state value. The technique works on anything with a single "next" step.

---

## 3. Problem Statement

> **Given a structure where each element has at most one successor, how can we detect a cycle, find where it starts and how long it is, or find positions such as the middle, using O(1) extra memory?**

### EduVerse

* Verify that "next lesson" links always end, before showing the Continue button or starting a download.
* Validate onboarding flows defined by remote config, where each screen names the next one.
* Split a linked playlist in half (find the middle) for a two-column tablet layout.
* Stop an AI study agent that keeps repeating the same steps.

### PayFlow

* Validate payment-gateway fallback chains: A falls back to B, B to C, and C must not lead back to A.
* Resolve chains of redirect URLs in a checkout flow without hanging on a loop.
* Walk "reversal of" links between ledger entries safely.
* Detect a corrupted in-memory linked queue before it hangs a retry worker.

### Engineering Challenge

| Application     | Single-successor chain | Failure if it loops |
| --------------- | ---------------------- | ------------------- |
| Messaging App   | Reply-to chains | Rendering a quote breadcrumb hangs the UI thread |
| Video Streaming | Autoplay "next episode" | Endless loop of the same episodes |
| FinTech App     | Gateway fallback config | Infinite retries; duplicate charge risk |
| EdTech App      | Next-lesson links | Continue loops; downloader never finishes |
| AI Assistant    | Agent state transitions | The agent repeats tool calls forever, burning tokens |

Engineers must decide:

* Is there exactly one successor per element? (If there can be several, it's a graph: use DFS, [Chapter 31](../07-dfs/README.md).)
* Can we afford O(n) memory for a visited set, or attach a flag to each node?
* Do we need just "is there a cycle?", or also the entrance and length?
* Are we checking one chain, or many chains that share nodes?

---

## 4. Internal Working

### Phase 1: Detect the Cycle

```
slow = head
fast = head
while fast != null and fast.next != null:
    slow = slow.next          // 1 step
    fast = fast.next.next     // 2 steps
    if slow === fast: return CYCLE
return NO_CYCLE               // fast fell off the end
```

<!-- diagram: diagrams/03-tortoise-hare.mmd -->
```mermaid
flowchart TB
    S["slow = head · fast = head"] --> M["slow = slow.next<br/>fast = fast.next.next"]
    M --> Q{"fast or fast.next is null?"}
    Q -->|"yes"| N["No cycle"]
    Q -->|"no"| E{"slow === fast?"}
    E -->|"yes"| C["Cycle found"]
    E -->|"no"| M
```

| Component | Role |
| --------- | ---- |
| `slow` | Moves one step per iteration |
| `fast` | Moves two steps per iteration |
| End check | If `fast` or `fast.next` is null, the chain ends: no cycle |
| Meeting check | If `slow` and `fast` are the same node, there's a cycle |

### Why They Must Meet

If the chain has no cycle, `fast` reaches the end and the loop stops. If it has a cycle, both pointers eventually enter the loop (`fast` first). Once both are inside, think of `fast` as chasing `slow` around the loop. Each iteration, `slow` moves 1 and `fast` moves 2, so the distance from `fast` to `slow` (measured forward around the loop) shrinks by exactly **1**. A gap that shrinks by 1 each step must hit 0; it can't skip over 0. So they meet, and they meet within λ iterations of `slow` entering the loop, where λ is the loop length.

<!-- diagram: diagrams/04-gap-closes.mmd -->
```mermaid
flowchart TB
    I["Both pointers inside the loop"] --> G["Fast is g steps behind slow"]
    G --> S["Each step: slow +1, fast +2<br/>gap shrinks by 1"]
    S --> M["Gap reaches 0 within λ steps<br/>fast can't jump over slow"]
```

That's also why the speeds are 1 and 2. With speeds 1 and 3, the gap shrinks by 2 each step and could jump from 1 to −1, skipping the meeting on that lap.

### Phase 2: Find the Entrance

Let μ be the tail length (steps from the head to the cycle entrance) and λ the loop length. Suppose they meet after `slow` has taken μ + a steps (a steps into the loop). `fast` has taken twice as many, 2(μ + a), and is at the same node, so the extra μ + a steps it took must be a whole number of laps:

```
μ + a = k·λ     for some whole number k
so  μ = k·λ − a
```

Now put one pointer back at the head and leave the other at the meeting point, and move **both one step at a time**. After μ steps, the first pointer is at the entrance. The second has moved μ = kλ − a steps from a point a steps into the loop, which lands it at position kλ, also the entrance. They meet exactly there.

<!-- diagram: diagrams/05-find-entrance.mmd -->
```mermaid
flowchart TB
    M["Pointers met inside the loop"] --> R["Reset a to head<br/>leave b at the meeting point"]
    R --> W["Move both one step at a time"]
    W --> E["They meet at the cycle entrance<br/>after μ steps"]
```

### Phase 3: Find the Length

From any node in the loop, walk forward counting steps until you return to it. That count is λ.

### Related Pattern: The Middle of a List

Without a cycle, the same speeds find the **middle**: when `fast` reaches the end, `slow` has gone half as far.

<!-- diagram: diagrams/08-middle.mmd -->
```mermaid
flowchart TB
    L["1 → 2 → 3 → 4 → 5"] --> S["slow: 1, 2, 3<br/>fast: 1, 3, 5"]
    S --> M["fast at the end · slow at 3<br/>the middle in one pass"]
```

| Loop condition | n = 5 (nodes 0–4) | n = 6 (nodes 0–5) |
| -------------- | ----------------- | ----------------- |
| `while fast != null && fast.next != null` | node 2 | node 3 (second middle) |
| `while fast.next != null && fast.next.next != null` | node 2 | node 2 (first middle) |

Merge sort on a linked list uses the first-middle version to split the list into two halves.

### Related Pattern: Fixed Gap ("kth from the End")

Two pointers moving at the **same** speed but k steps apart find the kth node from the end in one pass: move `lead` k steps ahead, then move both until `lead` reaches the end.

<!-- diagram: diagrams/09-gap-pointers.mmd -->
```mermaid
flowchart TB
    A["lead moves k steps first"] --> B["Then lead and trail move together"]
    B --> C["lead reaches the end"]
    C --> D["trail is k nodes from the end"]
```

### How the Pointers Move

<!-- diagram: diagrams/06-sequence.mmd -->
```mermaid
sequenceDiagram
    participant S as Slow
    participant F as Fast
    Note over S,F: both start at node 0
    S->>S: 1
    F->>F: 2
    S->>S: 2
    F->>F: 4
    S->>S: 3
    F->>F: 6
    S->>S: 4
    F->>F: 3
    S->>S: 5
    F->>F: 5
    Note over S,F: met at node 5
```

---

## 5. Chain Representation

The algorithm only needs a way to take one step and a way to tell whether two positions are the same. That fits many representations:

| Representation | One step | "Same position" test |
| -------------- | -------- | -------------------- |
| Linked list nodes (objects) | `node.next` | Reference identity (`===` in Kotlin and Swift, `identical` in Dart) |
| Array of next indexes | `next[i]` | `i == j` |
| Map of next keys (redirects, fallbacks) | `map[key]` | Key equality |
| Repeated function on values | `f(x)` | Value equality |

### Identity vs Equality

For **nodes**, compare **references**, not values. Two different nodes can hold equal data (two lessons both titled "Revision"), and treating them as the same would report a cycle that doesn't exist. Kotlin's `==` calls `equals`, which a `data class` overrides to compare fields, so use `===` for node identity. For keys and values (redirect URLs, state values), equality is exactly what you want.

### Repeated Functions Always Cycle

<!-- diagram: diagrams/11-function-iteration.mmd -->
```mermaid
flowchart TB
    X["x0"] --> F1["f(x0)"]
    F1 --> F2["f(f(x0))"]
    F2 --> F3["… finitely many states …"]
    F3 --> R["A state repeats<br/>the sequence is a rho"]
```

If f maps a finite set of states to itself, the sequence x, f(x), f(f(x)), … must repeat within (number of states + 1) steps, by the pigeonhole principle. Floyd's algorithm then finds the tail and period without storing the sequence. That's how the period of a simple pseudo-random generator can be measured.

### Runtime Caveats

| Runtime | Note |
| ------- | ---- |
| JVM / Android | Use `===` for node identity; a `data class` node's `==` compares contents (and its generated `hashCode`/`toString` may recurse forever on a cyclic list) |
| Dart | `identical(a, b)` for identity; `==` may be overridden |
| Swift | `===` for class instances; a cyclic list of strong references is also a **retain cycle** (memory leak) |
| JavaScript / Hermes | `===` compares object references; `JSON.stringify` on a cyclic object throws a `TypeError` |

---

## 6. Step-by-Step Execution

Eight nodes, numbered 0–7. Each points to the next, and node 7 points back to node 3:

```
0 → 1 → 2 → 3 → 4 → 5 → 6 → 7
                ↑               |
                └───────────────┘
```

So the tail length is μ = 3 (nodes 0, 1, 2) and the loop length is λ = 5 (nodes 3–7).

**Phase 1: detect.** Both pointers start at node 0.

| Step | slow | fast | Same? |
| ---: | ---: | ---: | ----- |
| 1 | 1 | 2 | no |
| 2 | 2 | 4 | no |
| 3 | 3 | 6 | no |
| 4 | 4 | 3 (6 → 7 → 3) | no |
| 5 | 5 | 5 (3 → 4 → 5) | **yes** |

**Step 1–3:** `slow` walks the tail; `fast` is already in the loop.

**Step 4:** `fast` wraps around (7 → 3) and is now behind `slow` in the loop: it's at 3, `slow` is at 4.

**Step 5:** the gap closes. Both are at **node 5**: a cycle exists.

**Phase 2: find the entrance.** Pointer `a` returns to node 0; pointer `b` stays at node 5. Both move one step at a time:

| Step | a | b |
| ---: | -: | -: |
| 1 | 1 | 6 |
| 2 | 2 | 7 |
| 3 | 3 | 3 |

They meet at **node 3**, the entrance, after μ = 3 steps. (Check with the formula: `slow` took μ + a = 5 steps, so a = 2, and μ + a = 5 = 1 × λ.)

**Phase 3: measure the loop.** From node 3: 4, 5, 6, 7, back to 3. **λ = 5.**

<!-- diagram: diagrams/07-trace.mmd -->
```mermaid
flowchart TB
    P1["Phase 1 · meet after 5 steps at node 5"] --> P2["Phase 2 · head and meeting point<br/>meet at node 3 after 3 steps"]
    P2 --> P3["Phase 3 · walk the loop once<br/>length 5"]
    P3 --> R["μ = 3 · λ = 5"]
```

---

## 7. Time Complexity

| Task | Time | Why |
| ---- | ---: | --- |
| Detect a cycle (phase 1) | O(μ + λ) | `slow` enters the loop after μ steps; they meet within λ more |
| Find the entrance (phase 2) | O(μ) | Both pointers walk the tail once |
| Find the loop length (phase 3) | O(λ) | One lap |
| No cycle | O(n) | `fast` reaches the end after n/2 iterations |
| Middle of a list | O(n) | n/2 iterations |
| kth from the end | O(n) | One pass |

Since μ + λ ≤ n for a chain of n distinct nodes, everything is **O(n)**. Each iteration of phase 1 evaluates `next` three times (once for `slow`, twice for `fast`), so Floyd does a small constant factor more steps than a single walk. Brent's algorithm reduces that constant.

### Measured

A chain of 1,000,000 nodes stored as an `Int32Array` of next indexes, with the last node pointing back to the middle (μ = λ = 500,000). Finding the entrance in Node 24 on a laptop:

| Approach | Time | Extra memory |
| -------- | ---: | -----------: |
| Floyd (phases 1 and 2) | ~2.5 ms | Two integers |
| `Set` of visited indexes | ~68 ms | ~20 MB (measured for a `Set` of 1,000,000 numbers) |
| `Uint8Array` "visited" flags | ~2.1 ms | 1 MB |

<!-- diagram: diagrams/10-memory-compare.mmd -->
```mermaid
flowchart TB
    Q["Detect a cycle in a chain<br/>of 1,000,000 nodes"]
    Q --> S["Visited Set<br/>~20 MB in Node · ~68 ms"]
    Q --> F["Floyd<br/>2 indexes · ~2.5 ms"]
    S --> SR["Also gives the entrance directly"]
    F --> FR["Entrance needs phase 2"]
```

The flag array was as fast as Floyd, because the nodes had small integer IDs that could index an array. The general-purpose `Set` was about 27× slower and used about 20 MB. Floyd needs neither integer IDs nor memory proportional to the chain, which is its real advantage.

> **Note:** Approximate single-machine figures. The general lesson holds across runtimes: a hash set of a million entries costs megabytes and hashing time; two references cost nothing.

---

## 8. Space Complexity

| Approach | Extra space | Requirement |
| -------- | ----------: | ----------- |
| Floyd / Brent | O(1) | Only a `next` step and a "same" test |
| Visited hash set | O(n) | Elements must be hashable |
| Visited flag array | O(n) bits or bytes | Elements must have small integer IDs |
| Mark nodes in place | O(1) extra | You must own and be allowed to modify the nodes |

O(1) space per walk sounds strictly better, but there's a catch when you validate **many** chains that share nodes, covered in the [Design Decision Lab](#21-design-decision-lab): a per-walk O(1) algorithm repeats work that an O(n) visited structure does once.

---

## 9. Advantages and Risks

**Advantages:**

* O(1) extra memory; works on huge or implicit sequences (repeated functions).
* Needs nothing from the nodes except a way to step and compare.
* The same idea finds the middle of a list and the kth node from the end in one pass.
* Simple to implement and to test.

**Risks:**

* **Only for single-successor structures.** For graphs with several outgoing edges, use DFS with colors.
* **Equality vs identity mistakes** cause false cycles or missed ones.
* **Null handling:** forgetting to check `fast.next` before `fast.next.next` crashes on even-length lists.
* **Repeated work across many chains** that share tails: walking from every head can be quadratic.
* **Mutating chains:** if another thread changes `next` links during the walk, the result is meaningless.
* **Expensive steps:** if each step is a network or database call, the extra steps Floyd takes (about three per iteration) matter; Brent's algorithm or a visited set may be better.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Outcome of walking start, next(start), next(next(start)), … */
sealed interface CycleResult<out T> {
    data object NoCycle : CycleResult<Nothing>
    data class Cycle<T>(val entrance: T, val tailLength: Int, val cycleLength: Int) : CycleResult<T>
}

/**
 * Floyd's cycle detection for any single-successor chain. [next] returns null at the end.
 * States are compared with ==, so pass keys or values; for node objects, see [hasCycle].
 * O(μ + λ) time, O(1) extra space.
 */
fun <T : Any> findCycle(start: T, next: (T) -> T?): CycleResult<T> {
    fun step(x: T): T = checkNotNull(next(x)) { "chain changed during the walk" }

    var slow = start
    var fast = start
    while (true) {
        val one = next(fast) ?: return CycleResult.NoCycle
        fast = next(one) ?: return CycleResult.NoCycle
        slow = step(slow)                    // slow is behind fast, so it can't hit the end
        if (slow == fast) break
    }
    var a = start
    var b = slow
    var tail = 0
    while (a != b) {                         // phase 2: entrance
        a = step(a)
        b = step(b)
        tail++
    }
    var length = 1
    var c = step(a)
    while (c != a) {                         // phase 3: loop length
        c = step(c)
        length++
    }
    return CycleResult.Cycle(a, tail, length)
}

class ListNode<T>(val value: T, var next: ListNode<T>? = null)

/** True if the list starting at [head] loops. Compares nodes by identity (===). */
fun <T> hasCycle(head: ListNode<T>?): Boolean {
    var slow = head
    var fast = head
    while (fast?.next != null) {
        slow = slow?.next
        fast = fast.next?.next
        if (slow === fast) return true
    }
    return false
}

/** The middle node; for an even length, the second of the two middles. O(n), one pass. */
fun <T> middle(head: ListNode<T>?): ListNode<T>? {
    var slow = head
    var fast = head
    while (fast?.next != null) {
        slow = slow?.next
        fast = fast.next?.next
    }
    return slow
}

fun main() {
    val nextLesson = mapOf(1 to 2, 2 to 3, 3 to 4, 4 to 5, 5 to 3)
    println(findCycle(1) { nextLesson[it] })   // Cycle(entrance=3, tailLength=2, cycleLength=3)
    println(findCycle(1) { mapOf(1 to 2, 2 to 3)[it] })   // NoCycle
}
```

What happens internally:

* `findCycle` works on keys (lesson IDs here), so `==` is the right comparison. The `next` lambda is a map lookup, which makes it easy to validate data before turning it into objects.
* `step` uses `checkNotNull` instead of `!!`: if the chain ends where it previously didn't, the data changed under the walk, and the error message says so.
* `hasCycle` and `middle` work on node objects and use `===`, so two nodes with equal values are never confused. `ListNode` is deliberately a plain class, not a `data class`: a data class's generated `toString` and `hashCode` follow `next` and would recurse forever on a cyclic list.

---

## 11. Dart Example

PayFlow's checkout follows redirects defined in remote config (old payment URLs redirect to new ones). A misconfigured loop would hang the checkout, so the resolver detects it:

```dart
class RedirectLoopException implements Exception {
  RedirectLoopException(this.start);
  final String start;
  @override
  String toString() => 'Redirect loop starting from $start';
}

/// Follows [redirects] from [start] to the final target.
/// Throws [RedirectLoopException] if the chain loops. O(chain length), O(1) extra space.
String resolveRedirect(String start, Map<String, String> redirects) {
  var slow = start;
  var fast = start;
  while (true) {
    final f1 = redirects[fast];
    if (f1 == null) return fast; // fast reached the end of the chain
    final f2 = redirects[f1];
    if (f2 == null) return f1;
    fast = f2;
    slow = redirects[slow]!; // slow is behind fast, so its next always exists
    if (slow == fast) throw RedirectLoopException(start);
  }
}

void main() {
  final redirects = {
    '/pay/v1': '/pay/v2',
    '/pay/v2': '/checkout',
    '/promo': '/offers',
    '/offers': '/promo', // misconfigured loop
  };
  print(resolveRedirect('/pay/v1', redirects)); // /checkout
  print(resolveRedirect('/checkout', redirects)); // /checkout (no redirect)
  try {
    resolveRedirect('/promo', redirects);
  } on RedirectLoopException catch (e) {
    print(e); // Redirect loop starting from /promo
  }
}
```

* `fast` checks for the end of the chain at each of its two steps, so the function returns the final target as soon as one is reached.
* Keys are strings, so `==` compares values, which is exactly right for URLs.
* The `!` on `redirects[slow]` is safe: `slow` only visits keys that `fast` has already stepped through. A comment records why, for the next reader.
* In production, run this validation when the config **loads**, not on every tap, and fall back to the last known good config if it fails.

---

## 12. Android Example

EduVerse imports course content in the background. Before the new content goes live, a `CoroutineWorker` checks that every lesson's `nextLessonId` chain ends. With tens of thousands of lessons whose chains share long tails, it uses a single **coloring pass** rather than Floyd from every lesson (see the [Design Decision Lab](#21-design-decision-lab) for why):

```kotlin
/** Returns the IDs of lessons that sit on a cycle. Each lesson is visited once: O(n). */
fun lessonsOnCycles(nextOf: Map<Long, Long?>): Set<Long> {
    val state = HashMap<Long, Int>(nextOf.size)          // absent = new, 1 = on current path, 2 = done
    val onCycle = HashSet<Long>()
    val path = ArrayList<Long>()
    for (start in nextOf.keys) {
        if (state.containsKey(start)) continue
        path.clear()
        var x: Long? = start
        while (x != null && !state.containsKey(x)) {
            state[x] = 1
            path.add(x)
            x = nextOf[x]
        }
        if (x != null && state[x] == 1) {                // walked back into the current path: a cycle
            val from = path.indexOf(x)
            onCycle.addAll(path.subList(from, path.size))
        }
        for (p in path) state[p] = 2
    }
    return onCycle
}

class ValidateContentWorker(
    context: Context,
    params: WorkerParameters,
    private val dao: LessonDao,
) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val nextOf = dao.stagedNextLinks().associate { it.id to it.nextLessonId }
        val bad = lessonsOnCycles(nextOf)
        return if (bad.isEmpty()) {
            dao.publishStagedContent()
            Result.success()
        } else {
            Result.failure(workDataOf("lessonsOnCycles" to bad.take(20).toLongArray()))
        }
    }
}
```

* State 1 means "on the path being walked right now". Reaching a state-1 lesson means the walk looped back into itself; reaching a state-2 lesson means it joined a chain already proven safe, so the walk stops early.
* Every lesson is marked once and finished once, so the whole check is O(n), however many chains share tails.
* Validation runs on staged content in a background worker, so a bad import never reaches students, and the failure carries a sample of the offending IDs for the content team. (A `CoroutineWorker` with extra constructor parameters needs a custom `WorkerFactory`, or Hilt's worker integration, to be created.)

---

## 13. Flutter Example

EduVerse's onboarding flow comes from remote config: each screen names the next one. Before showing it, the app checks that the flow ends, and falls back to the flow bundled with the app if it doesn't.

```dart
import 'package:flutter/foundation.dart';

class OnboardingController extends ChangeNotifier {
  OnboardingController({required Map<String, String?> remote, required Map<String, String?> bundled})
      : _flow = _terminates('welcome', remote) ? remote : bundled;

  final Map<String, String?> _flow;
  String? _current = 'welcome';

  String? get current => _current;

  void next() {
    _current = _flow[_current];
    notifyListeners();
  }

  /// Floyd's check: true if following next links from [start] reaches the end.
  static bool _terminates(String start, Map<String, String?> flow) {
    String? slow = start;
    String? fast = start;
    while (fast != null && flow[fast] != null) {
      slow = flow[slow];
      fast = flow[flow[fast]];
      if (fast != null && slow == fast) return false; // looped
    }
    return true;
  }
}
```

* The check runs once in the constructor, in O(screens) time and O(1) memory, before any screen is shown.
* `fast` reaching `null` (or a screen with no next) means the flow ends, so it's safe to use.
* The fallback keeps the app usable when config is wrong. A production version would also report the failure to analytics, so the bad config gets fixed instead of silently ignored.

---

## 14. iOS Example

In Swift, a linked list built from classes with **strong** `next` references has a second problem when it loops: it's a **retain cycle**. Each node keeps the next one alive, so when the app drops its reference to the head, ARC can't free any of them.

<!-- diagram: diagrams/12-retain-cycle.mmd -->
```mermaid
flowchart TB
    O["Owner releases head"] --> A["Node A"]
    A -->|"strong next"| B["Node B"]
    B -->|"strong next"| C["Node C"]
    C -->|"strong next"| A
    C --> L["Each node retains the next<br/>counts never reach 0 · leak"]
```

```swift
final class Node {
    let lessonId: Int
    var next: Node?
    init(_ lessonId: Int) { self.lessonId = lessonId }
    deinit { print("freed lesson \(lessonId)") }
}

/// Floyd's check by identity (===). O(n) time, O(1) extra space.
func hasCycle(_ head: Node?) -> Bool {
    var slow = head
    var fast = head
    while let f = fast, let fNext = f.next {
        slow = slow?.next
        fast = fNext.next
        if let s = slow, let f2 = fast, s === f2 { return true }
    }
    return false
}

func makeList(_ ids: [Int], loopBackTo: Int? = nil) -> Node? {
    let nodes = ids.map(Node.init)
    for (a, b) in zip(nodes, nodes.dropFirst()) { a.next = b }
    if let target = loopBackTo { nodes.last?.next = nodes.first { $0.lessonId == target } }
    return nodes.first
}

do {
    let ok = makeList([1, 2, 3])
    print("ok has cycle:", hasCycle(ok))          // false; the three nodes are freed at the end of the scope
}
do {
    let looped = makeList([1, 2, 3], loopBackTo: 2)
    print("looped has cycle:", hasCycle(looped))  // true; lessons 2 and 3 are never freed: a retain cycle
}
```

* Running this prints "freed lesson" for lessons 1–3 of the first list, but for the second list only lesson 1 is freed. Lessons 2 and 3 keep each other alive forever.
* `===` compares object identity. `Node` isn't `Equatable`, so the compiler wouldn't even let you write `==` by mistake.
* Fixes: break the cycle before releasing the list (set `next = nil` on the last node), or keep chains as data (an array of IDs plus a dictionary) instead of a graph of objects. Xcode's Memory Graph Debugger and Instruments' Leaks tool show such cycles in a running app.

---

## 15. React Native Example

A chat message can reply to another message, which can reply to another. To render a quote breadcrumb, the app walks up the `replyToId` chain. Corrupted data (or a bug in an import) could make that chain loop, and a loop on the JS thread freezes the whole UI.

```ts
import { useMemo } from 'react';

export type Message = { id: string; replyToId: string | null; text: string };

/** Ancestors of `id`, nearest first, stopping at a loop. O(chain length), O(1) extra for the check. */
export function replyChain(id: string, byId: ReadonlyMap<string, Message>, max = 50): Message[] {
  const up = (x: string | null): string | null => (x === null ? null : byId.get(x)?.replyToId ?? null);

  // Floyd: does the chain loop?
  let slow: string | null = id;
  let fast: string | null = id;
  let loops = false;
  while (fast !== null && up(fast) !== null) {
    slow = up(slow);
    fast = up(up(fast));
    if (fast !== null && slow === fast) {
      loops = true;
      break;
    }
  }

  const out: Message[] = [];
  const seen = loops ? new Set<string>() : null; // only pay for a set when a loop exists
  let x = up(id);
  while (x !== null && out.length < max && !(seen?.has(x) ?? false)) {
    seen?.add(x);
    const m = byId.get(x);
    if (!m) break;
    out.push(m);
    x = m.replyToId;
  }
  return out;
}

export function useReplyChain(id: string, byId: ReadonlyMap<string, Message>): Message[] {
  return useMemo(() => replyChain(id, byId), [id, byId]);
}
```

* The Floyd check costs nothing in the normal case. Only if it finds a loop does the function allocate a `Set` to stop the breadcrumb at the first repeat.
* `max` caps the breadcrumb for UI reasons too: nobody wants 500 quoted ancestors.
* IDs are strings, so `===` compares values. The messages live in the JS heap; the walk never crosses into native code.
* `useMemo` recomputes the chain only when the message or the map changes.

---

## 16. FinTech Example

### Gateway Fallback Chains

PayFlow routes each payment method through a primary gateway with a configured fallback: if gateway A fails, try B; if B fails, try C. A misconfiguration (C falls back to B) turns a failure into an infinite retry loop, hammering gateways and risking duplicate attempts.

<!-- diagram: diagrams/13-redirect-loop.mmd -->
```mermaid
flowchart TB
    A["Gateway A fails"] --> B["fallback → B"]
    B --> C["fallback → C"]
    C -->|"misconfigured"| B
    B --> D["Validate at load time<br/>reject the config"]
```

Validate the fallback map when it's loaded, not at payment time:

```kotlin
fun validateFallbacks(fallbackOf: Map<String, String?>): List<String> =
    fallbackOf.keys.filter { gateway ->
        findCycle(gateway) { fallbackOf[it] } is CycleResult.Cycle
    }
```

* Each gateway's chain is a few entries long, so running Floyd from every gateway is trivial. (For tens of thousands of entries sharing tails, use the coloring pass from the [Android example](#12-android-example) instead.)
* Even with valid config, the payment path should also cap attempts per payment and reuse one **idempotency key** across fallbacks, so a gateway that receives the same payment twice can recognize it. Validation catches bad config; caps and idempotency protect against everything else.

### Reversal Chains

Ledger entries can reverse earlier entries ("refund of payment 123", "reversal of refund 456"). Walking `reversesEntryId` links to find the original payment is a single-successor walk. Ledger data should never loop, but a defensive walk with Floyd (or a step cap) turns a data corruption bug into an alert instead of a hung reconciliation job.

---

## 17. EdTech Example

| EduVerse situation | Technique |
| ------------------ | --------- |
| "Continue" from one lesson | Floyd on `nextLessonId` before following links |
| Validating all lessons after an import | Coloring pass over every lesson, O(n) total |
| Onboarding flow from remote config | Floyd at load time; fall back if it loops |
| Split a linked playlist into two halves | Middle-of-list with slow and fast pointers |
| Show "3 lessons left in this unit" | kth-from-end / gap pointers, or just count |
| Course **prerequisites** (several per course) | Not a single-successor chain: use topological sort ([Chapter 33](../09-topological-sort/README.md)) |

The last row is the boundary of this technique. A lesson has **one** next lesson, so Floyd applies. A course can have **several** prerequisites, which makes a graph, and cycle detection there needs DFS with colors.

---

## 18. AI Example

### Stopping Agent Loops

EduVerse's AI study assistant works as an agent: it plans, calls a tool (search notes, check the timetable, generate a quiz), observes the result and repeats. A common failure mode is a **loop**: the agent calls the same tools with the same arguments again and again, burning tokens and battery without making progress.

<!-- diagram: diagrams/15-agent-loop.mmd -->
```mermaid
flowchart TB
    S["Agent step: plan → tool → observe"] --> H["Hash the state"]
    H --> Q{"State seen before?"}
    Q -->|"yes"| X["Stop · report a loop"]
    Q -->|"no"| B{"Step budget left?"}
    B -->|"yes"| S
    B -->|"no"| X
```

* If the agent's next action were a pure function of a small state, the whole run would be a single-successor sequence, and Floyd could detect the cycle. In practice, model outputs aren't perfectly deterministic and the full state is large, so production guards are simpler: hash a **compact state** (the last tool name and arguments, plus a summary of the result), keep the recent hashes in a small set, and stop when one repeats.
* Always pair that with a **step budget** (for example, at most 10 tool calls per request). The budget is the safety net that catches loops the detector misses, such as A → B → A with slightly different arguments each time.

### Periods of Pseudo-Random Generators

On-device features sometimes use a simple seeded generator (for shuffling quiz questions reproducibly). A generator of the form xₙ₊₁ = (a·xₙ + c) mod m is a repeated function on m states, so it must cycle. Floyd's algorithm measures its period with O(1) memory, which is how you check that a cheap generator won't repeat a question order too soon.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a URL redirect resolver in an app, you would detect loops with two pointers and cap the number of hops so a misconfigured chain can't hang navigation. |
| **Stripe** | If designing SDK-side fallback between payment endpoints, you would validate the fallback map at load time and reuse one idempotency key across every attempt. |
| **Juspay** | If designing gateway routing rules with fallbacks, you would reject any rule set in which following fallbacks from some gateway returns to a gateway already tried. |
| **Paytm** | If designing a ledger viewer that follows reversal links, you would walk the chain defensively so corrupted data raises an alert instead of freezing the screen. |
| **Razorpay** | If designing remote-config-driven checkout flows, you would verify that every flow terminates before activating a new config version. |
| **Physics Wallah** | If designing "next lesson" navigation across large courses, you would validate all next links in one coloring pass during content import. |
| **Teachmint** | If designing a classroom AI assistant, you would combine repeated-state detection with a hard step budget to stop agent loops. |

---

## 20. Architecture Insight

Cycle detection is less about clever pointers and more about **where you check**. A loop discovered while a student taps Continue is a frozen screen; the same loop discovered during content import is a rejected upload.

<!-- diagram: diagrams/16-validate-at-boundary.mmd -->
```mermaid
flowchart TB
    I["Remote config · content import"] --> V["Validate: every chain ends<br/>no cycles · targets exist"]
    V -->|"valid"| U["Use it"]
    V -->|"invalid"| K["Keep last known good · alert"]
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Memory vs generality | Floyd: O(1), works on anything with `next` | Visited set: O(n), gives the entrance immediately |
| One chain vs many | Floyd per chain | One coloring pass over all nodes, O(n) total |
| Validate vs guard | Validate data when it enters the system | Cap steps at use time as a safety net |
| Objects vs data | Linked objects (risk of retain cycles in Swift) | IDs and maps, validated and then used |

How experienced teams apply this:

* **Validate single-successor data at the boundary**: remote config, content imports and migrations.
* **Keep a step cap anyway** on every loop that follows links at runtime. It's one line, and it turns unknown bugs into errors.
* **Prefer data over object graphs** for chains that come from outside (IDs plus a map), so cycles can't leak memory.
* **Pick the algorithm by shape**: Floyd for one chain or implicit sequences, coloring for many chains sharing nodes, DFS for graphs with multiple successors.

Experienced engineers ask:

> "What happens if this chain points back at itself — and where would we find out?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse imports a content update with 50,000 lessons. Each lesson has at most one `nextLessonId`. The structure has a long main sequence of 25,000 lessons, and 25,000 entry lessons (unit intros, recap lessons) that each lead into it at some point. Before publishing, the app must check that no next-link chain loops. The check runs on a mid-range phone during sync.

**Should the team:**

* **Option A** — Run Floyd's algorithm from every lesson: O(1) memory per walk?
* **Option B** — Run one coloring pass over all lessons, storing a state per lesson (new, on the current path, done)?

<!-- diagram: diagrams/17-validation-decision.mmd -->
```mermaid
flowchart TB
    S["Validate next-lesson links<br/>for 50,000 lessons"] --> D{"Approach?"}
    D -->|"Option A"| A["Floyd from every lesson"]
    D -->|"Option B"| B["One pass with a state<br/>per lesson: new · active · done"]
    A --> AR["O(1) memory per walk<br/>~1 s measured, shared tails re-walked"]
    B --> BR["50,000 bytes of state<br/>~5 ms measured, each lesson once"]
```

**Discussion:** Option A sounds ideal: O(1) memory is this chapter's selling point. But it validates each starting lesson independently, and here the chains share a long tail. Every entry lesson leads into the main sequence, so every walk re-walks thousands of the same lessons. In a Node test reproducing this shape, Option A took about **314 million steps and about 1 second** with no cycle present, and about 2 seconds when a cycle was added near the end of the main sequence. That's O(n²) behaviour hiding behind an O(n)-per-walk algorithm.

<!-- diagram: diagrams/14-shared-tails.mmd -->
```mermaid
flowchart TB
    H1["Head 1"] --> X["Shared main chain<br/>25,000 lessons"]
    H2["Head 2"] --> X
    H3["… 25,000 heads"] --> X
    X --> R["Per-head Floyd: ~314 million steps<br/>Coloring once: 50,000 steps"]
```

Option B visits each lesson exactly once: when a walk reaches a lesson already marked "done", it stops, because that lesson's chain was already proven safe. The same test took **50,000 steps and about 5 ms**. Its memory cost is one small state per lesson: 50,000 bytes in a byte array, or a hash map of the same entries, which is negligible next to the lessons themselves.

Production teams choose **Option B** for bulk validation. Floyd remains the right tool for checking **one** chain (a single redirect, one onboarding flow, one reply chain) and for implicit sequences that can't be stored. The general lesson: an algorithm's per-call cost isn't the whole story. When calls overlap, sharing work across them can matter more than saving memory in each one.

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

* Fast and slow pointers (Floyd's tortoise and hare) detect a cycle in any single-successor chain with O(1) extra memory.
* Inside the loop, the gap between them shrinks by one each step, so they must meet within λ steps; detection is O(μ + λ).
* Resetting one pointer to the head and moving both one step at a time finds the entrance after μ steps; one lap gives λ.
* The same idea finds the middle of a list in one pass, and fixed-gap pointers find the kth node from the end.
* Compare nodes by identity (`===`), keys and values by equality; data-class nodes can recurse forever on cyclic lists.
* Measured on a 1,000,000-node chain: Floyd ~2.5 ms with two integers, a `Set` ~68 ms and ~20 MB.
* For many chains sharing tails, one O(n) coloring pass beat per-chain Floyd by about 200× (~5 ms vs ~1 s).
* Validate chains at the boundary and keep step caps at runtime; in Swift, cyclic strong references also leak memory.

**Next chapters:** [DFS](../07-dfs/README.md) · [Two Pointers](../04-two-pointers/README.md) · [Linked List](../../02-data-structures/03-linked-list/README.md)

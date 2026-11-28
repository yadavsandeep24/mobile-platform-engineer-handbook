# Chapter 10 – Linked List

> **Volume 2 – Data Structures**
>
> *"A linked list gives up the address formula in exchange for a promise: every item knows where the next one is."*

---

## 1. Introduction

Every tap on an Android screen passes through a linked list.

When you touch the screen, the system posts a `Message` to the main thread's `MessageQueue`. Frame callbacks, `Handler.post` calls, and delayed tasks are messages too. The queue doesn't keep them in an array. It keeps them in a **singly linked list**, sorted by the time each message should run:

```
mMessages → [tap · 100 ms] → [frame · 116 ms] → [retry · 500 ms] → null
```

Each `Message` object has a `next` field pointing to the following message. The `Looper` repeatedly takes the head when its time arrives. Posting a message walks the list to find the right spot and links it in — no shifting of other messages, no resizing.

That's the linked list's core trade-off. [Chapter 9](../02-dynamic-arrays/README.md)'s dynamic array keeps elements contiguous, so it can find any index instantly but must shift elements to insert in the middle. A linked list scatters elements across memory and connects them with references, so it can splice in a node by changing two references — but it must walk the chain to find anything.

On a modern phone, that trade-off is less one-sided than textbooks suggest. Summing a million numbers took about **1 ms** in an array and **60–75 ms** in a linked list whose nodes were scattered on the heap. Inserting 50,000 items at the front took about **190 ms** for an array and **0.5 ms** for a linked list. Knowing which cost dominates your workload is the whole skill.

<!-- diagram: diagrams/01-message-queue.mmd -->
```mermaid
flowchart TB
    Q["MessageQueue.mMessages (head)"] --> M1["Message · when = 100 ms<br/>tap handler"]
    M1 -->|"next"| M2["Message · when = 116 ms<br/>frame callback"]
    M2 -->|"next"| M3["Message · when = 500 ms<br/>delayed retry"]
    M3 -->|"next"| N["null"]
    L["Looper takes the head when its time comes"] -.-> Q
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe a singly linked list: nodes, head, tail, and the `next` chain.
* Implement insertion, removal, search, and in-place reversal, including edge cases.
* Explain why "O(1) insertion" requires already holding the right node.
* Compare linked lists with dynamic arrays in Big O, memory, and real-world speed.
* Use sentinel nodes and fast/slow pointers.
* Recognize linked lists inside platform internals: message queues, object pools, React hooks, LRU caches.
* Decide when a linked list genuinely beats an array — and when it doesn't.

---

## 2. Why Was the Linked List Invented?

### The Problem: Memory That Isn't Shaped Like Your Data

Early programs that manipulated symbols — logic proofs, language parsing, game trees — produced structures whose size and shape changed constantly. Arrays required a fixed size up front, and inserting into the middle meant shifting everything after it.

### The Idea: Link Separate Pieces Together

In 1955–56, Allen Newell, Cliff Shaw, and Herbert Simon created the **Information Processing Language (IPL)** for their Logic Theorist program. Its central idea was the **list**: each piece of data stored alongside a reference to the next piece, wherever it happened to be in memory. Lists could grow one cell at a time, and inserting meant changing references, not moving data.

John McCarthy's **LISP** (1958) built an entire language on this idea: every list is a chain of two-part "cons cells" — a value and a reference to the rest of the list.

### Why It Still Matters

Raw linked lists are rarely the best choice for app-level collections today, but they're everywhere *inside* other systems:

| Where | Linked structure |
| ----- | ---------------- |
| Android `MessageQueue` | Singly linked list of `Message`s sorted by time |
| Object pools (`Message.obtain()`) | Free list of recycled objects |
| `LinkedHashMap` / `LruCache` | Doubly linked list threading through a hash map |
| React | Fibers linked by child/sibling/return; hooks stored as a linked list |
| Memory allocators | Free lists of available blocks |
| Undo history, immutable lists | Chains that share their tails |

> **Clarification:** This chapter covers the **singly** linked list, where each node points only forward. [Doubly linked lists](../04-doubly-linked-list/README.md) add a backward pointer, and [circular linked lists](../05-circular-linked-list/README.md) connect the tail back to the head.

---

## 3. Problem Statement

> **How can a sequence support cheap insertion and removal anywhere — without shifting elements or resizing?**

### EduVerse

A lesson playlist where teachers insert "play next" lessons while a student is watching; an undo history in the notes editor; a queue of pending sync operations that are added and dropped constantly.

### PayFlow

A list of in-flight payment requests that can be cancelled individually; a tamper-evident audit trail where each entry references the previous one; pooled request objects reused to avoid allocation.

### Engineering Challenge

| Application     | Where linking helps | Where it hurts |
| --------------- | ------------------- | -------------- |
| Messaging App   | Inserting into a time-ordered event queue | Scrolling a long message list by index |
| Video Streaming | Free lists of reusable frame buffers | Random access to a frame number |
| FinTech App     | Cancelling an arbitrary pending request | Iterating thousands of records for a report |
| EdTech App      | "Play next" insertion into a playlist | Jumping to lesson 37 |
| AI Assistant    | Candidate sequences sharing prefixes | Dense numeric work over token arrays |

Engineers must decide:

* Will the code already be holding the node it wants to insert after or remove?
* Is access mostly sequential (walking the chain) or random (by index)?
* How large is n — large enough for O(n) shifting to matter?
* Can the extra memory and cache misses of separate node objects be afforded?

---

## 4. Internal Working

### Nodes and the Head

A singly linked list is a chain of **nodes**. Each node holds:

| Field | Purpose |
| ----- | ------- |
| `value` | The element |
| `next` | A reference to the following node, or `null` at the end |

The list itself only needs a reference to the first node — the **head** — and often to the last node — the **tail** — so appending is fast.

<!-- diagram: diagrams/02-node.mmd -->
```mermaid
flowchart TB
    subgraph Node["Node"]
        direction LR
        V["value<br/>'Lesson 1'"] --- Nx["next<br/>→ reference"]
    end
    Node --> Next["Next node · or null at the end"]
    H["head · reference to the first node"] --> Node
```

Nodes are separate heap objects. They can be anywhere in memory; the only way from one to the next is the `next` reference.

<!-- diagram: diagrams/03-scattered-vs-contiguous.mmd -->
```mermaid
flowchart TB
    subgraph Arr["Array · one block"]
        direction LR
        A0["A"] --- A1["B"] --- A2["C"] --- A3["D"]
    end
    subgraph Lst["Linked list · separate objects"]
        direction LR
        N0["A @ 0x9A0"] --> N1["B @ 0x210"] --> N2["C @ 0x7F4"] --> N3["D @ 0x3C8"]
    end
    Arr ~~~ Lst
    Lst -.- Note["Reaching D means visiting A, B, C first"]
```

### Traversal

```kotlin
var node = head
while (node != null) {
    visit(node.value)
    node = node.next
}
```

To reach the i-th element, you must follow i references from the head. There's no address formula.

### Insert at the Head

1. Create the new node.
2. Point its `next` at the current head.
3. Make it the new head.

Two reference updates, no matter how long the list is — O(1).

<!-- diagram: diagrams/04-insert-first.mmd -->
```mermaid
flowchart TB
    S1["1 · create node X"] --> S2["2 · X.next = head"]
    S2 --> S3["3 · head = X"]
    S3 --> R["X → A → B → C · O(1)"]
```

### Insert After a Node

Given a node `b`, insert `x` after it:

1. `x.next = b.next` — `x` now points to whatever followed `b`.
2. `b.next = x` — `b` now points to `x`.

**The order matters.** If you set `b.next = x` first, you lose the only reference to the rest of the list.

Relinking is O(1). But if you only know the *value* you want to insert after, finding that node is O(n).

<!-- diagram: diagrams/05-insert-after.mmd -->
```mermaid
flowchart TB
    Before["A → B → C"] --> F["Find B · O(n) if you only know its value"]
    F --> S1["X.next = B.next  (X → C)"]
    S1 --> S2["B.next = X  (B → X)"]
    S2 --> After["A → B → X → C · relink O(1)"]
    S1 -.- W["Order matters: set X.next first,<br/>or C is lost"]
```

### Remove a Node

To remove `b`, point its predecessor past it: `a.next = b.next`. Once nothing references `b`, the garbage collector reclaims it.

In a singly linked list, you need the **predecessor**. If you only have a reference to `b` itself, finding `a` means walking from the head — O(n). (Doubly linked lists solve this with a `prev` pointer.)

<!-- diagram: diagrams/06-remove-after.mmd -->
```mermaid
flowchart TB
    Before["A → B → C"] --> P["Need B's predecessor: A"]
    P --> U["A.next = B.next  (A → C)"]
    U --> After["A → C · B is unreachable → garbage-collected"]
    P -.- Singly["Singly linked: finding the predecessor is O(n)<br/>unless you already hold it"]
```

### The Sentinel Node

Inserting or removing at the head is a special case: there's no predecessor, so the code must update `head` instead. A **sentinel** (or dummy) node — a permanent node with no value before the first real one — gives every real node a predecessor and removes the special case.

<!-- diagram: diagrams/07-sentinel.mmd -->
```mermaid
flowchart TB
    D["dummy (no value)"] --> A["A"] --> B["B"] --> C["C"]
    D -.- Rule["Every real node now has a predecessor<br/>insert and remove use one code path"]
```

### Fast and Slow Pointers

Two pointers moving at different speeds solve several list problems in one pass with O(1) extra memory:

| Problem | Technique |
| ------- | --------- |
| Find the middle | Slow moves 1, fast moves 2; when fast reaches the end, slow is at the middle |
| Detect a cycle | If fast ever meets slow, there's a cycle (Floyd's algorithm) |
| Find the k-th from the end | Start fast k nodes ahead; move both until fast reaches the end |

The [Fast & Slow Pointers](../../03-algorithms/06-fast-slow-pointer/README.md) chapter covers these in depth.

<!-- diagram: diagrams/09-fast-slow.mmd -->
```mermaid
flowchart TB
    S["slow moves 1 · fast moves 2"]
    S --> Mid["fast reaches the end<br/>→ slow is at the middle"]
    S --> Cyc["fast meets slow<br/>→ the list has a cycle"]
    S --> End["fast reaches null<br/>→ no cycle"]
```

---

## 5. Linked List Representation

### Memory per Element

On ART with compressed references, a minimal node object costs:

| Part | Bytes |
| ---- | ----: |
| Object header | 8 |
| `value` reference | 4 |
| `next` reference | 4 |
| **Total per node** | **~16** |

Compare that with an `ArrayList`, where each element costs one 4-byte reference in a shared backing array. `java.util.LinkedList` is **doubly** linked (`item`, `next`, `prev`), so its nodes are about 24 bytes. Either way, the element objects themselves come on top.

| Structure | Bytes per element (references only, approximate) |
| --------- | -----------------------------------------------: |
| `ArrayList` | 4 (plus spare capacity) |
| Singly linked list | ~16 |
| `java.util.LinkedList` | ~24 |

<!-- diagram: diagrams/10-node-overhead.mmd -->
```mermaid
flowchart TB
    E["Bytes of structure per element (references only)"]

    subgraph Costs["Approximate, ART with compressed references"]
        direction TB
        AL["ArrayList · 4 bytes<br/>one reference in a shared backing array"]
        SL["Singly linked node · ~16 bytes<br/>header + value ref + next ref"]
        DL["java.util.LinkedList node · ~24 bytes<br/>header + item + next + prev"]
        AL ~~~ SL ~~~ DL
    end

    E --> Costs
```

### What That Means for Speed

A linked list of n elements is **n separate allocations**. Even when nodes start out close together, garbage collection, sorting, and insertion order scatter them over time. Following `next` then becomes a chain of dependent memory loads: the CPU can't fetch node 3 until it has read node 2's `next` field, so the prefetcher can't help ([Ch. 02](../../01-computer-science-foundations/02-cpu-cache/README.md#4-internal-working)).

Measured in Node.js, summing 1,000,000 numbers took:

| Layout | Time (one machine; ratios are what matter) |
| ------ | -----------------------------------------: |
| Array | ~1 ms |
| Linked list, nodes allocated in order | ~2 ms |
| Linked list, nodes scattered | ~60–75 ms |

The Big O is O(n) in every row. The memory layout is responsible for the 60× difference.

---

## 6. Step-by-Step Execution

Let's reverse a list in place: `A → B → C → null` should become `C → B → A → null`.

```kotlin
fun <T> reverse(head: Node<T>?): Node<T>? {
    var prev: Node<T>? = null
    var curr = head
    while (curr != null) {
        val next = curr.next   // 1. remember the rest of the list
        curr.next = prev       // 2. turn this node's arrow around
        prev = curr            // 3. advance prev
        curr = next            // 4. advance curr
    }
    return prev                // the old tail is the new head
}
```

**Step 0:** `prev = null`, `curr = A`.

**Step 1:** Save `next = B`. Set `A.next = null`. Move: `prev = A`, `curr = B`. The reversed part is `A → null`.

**Step 2:** Save `next = C`. Set `B.next = A`. Move: `prev = B`, `curr = C`. Reversed: `B → A → null`.

**Step 3:** Save `next = null`. Set `C.next = B`. Move: `prev = C`, `curr = null`. Reversed: `C → B → A → null`.

**Step 4:** `curr` is null, so the loop ends. Return `prev`, which is `C` — the new head.

Each node is visited once: **O(n) time, O(1) extra space**. Saving `next` before overwriting `curr.next` is the critical step; skip it and the rest of the list is lost.

<!-- diagram: diagrams/08-reverse.mmd -->
```mermaid
flowchart TB
    Start["prev = null · curr = A<br/>A → B → C → null"] --> St1["save next = B · A.next = null<br/>prev = A · curr = B"]
    St1 --> St2["save next = C · B.next = A<br/>prev = B · curr = C"]
    St2 --> St3["save next = null · C.next = B<br/>prev = C · curr = null"]
    St3 --> Done["head = prev<br/>C → B → A → null · O(n) time, O(1) space"]
```

> **Note:** A recursive reversal is shorter to write but uses one stack frame per node — O(n) stack space — and can overflow on long lists ([Ch. 03](../../01-computer-science-foundations/03-stack-vs-heap/README.md#6-step-by-step-execution)). Prefer the loop.

---

## 7. Time Complexity

| Operation | Singly linked list | Dynamic array | Why the list costs what it does |
| --------- | -----------------: | ------------: | ------------------------------- |
| Access by index | O(n) | O(1) | Walk i nodes from the head |
| Search by value | O(n) | O(n) | Walk until found |
| Insert at head | **O(1)** | O(n) | Two reference updates |
| Insert at tail (with tail pointer) | O(1) | O(1) amortized | Link after the tail |
| Insert after a node you hold | **O(1)** | O(n) | Relink; nothing shifts |
| Insert at index i | O(i) to find + O(1) | O(n − i) | Finding the spot is the cost |
| Remove head | **O(1)** | O(n) | Move head forward |
| Remove a node you hold | O(n) singly, O(1) doubly | O(n) | Singly needs the predecessor |
| Reverse in place | O(n) | O(n) | One pass |
| Iterate | O(n) — slower in practice | O(n) | Pointer chasing vs contiguous memory |

### "O(1) Insert" Has Fine Print

A linked list inserts in O(1) **only if you already hold the node** to insert after — because you just inserted it, because you're iterating and you're at that spot, or because you stored a reference to it earlier. If you need to *find* the position by index or by value, the search is O(n), and the total is O(n), the same as an array.

### Big O vs Reality

Measured in Node.js:

| Workload | Array | Linked list |
| -------- | ----: | ----------: |
| Sum 1,000,000 elements | ~1 ms | ~60–75 ms (scattered nodes) |
| Insert 50,000 elements at the front | ~190 ms (`unshift`) | ~0.5 ms |

Arrays win sequential and random access by a wide margin. Linked lists win repeated insertion at a position you already hold. Most app workloads read far more than they insert, which is why `ArrayList` and `ArrayDeque` are the right defaults — even Java's documentation says `ArrayDeque` is likely faster than `LinkedList` when used as a queue.

---

## 8. Space Complexity

| Aspect | Linked list | Dynamic array |
| ------ | ----------- | ------------- |
| Storage | n nodes, each with ~12–20 bytes of overhead | One backing array, 4 bytes per reference |
| Spare capacity | None — exactly n nodes | Up to ~33–50% unused |
| Growth | One small allocation per insert | Occasional large copy (2.5× peak) |
| Objects for the GC to track | n | 1 |
| Extra space for reversal / fast-slow pointers | O(1) | O(1) |
| Recursive traversal | O(n) stack | — |

The linked list never over-allocates and never needs a large contiguous block, which is why allocators and object pools use linked free lists. But it creates many small objects, and on a phone those mean more GC work and more memory overall than an array of the same length.

---

## 9. Advantages and Risks

**Advantages:**

* O(1) insertion and removal at the head, and after any node you already hold.
* No shifting, no resizing, no large contiguous allocation, no spare capacity.
* Iterators stay valid when other nodes are inserted or removed.
* Natural for queues of objects that link themselves (message queues, free lists).
* Immutable lists can **share tails**: prepending to a list creates a new head without copying the rest.

**Disadvantages and risks:**

* **O(n) access by index** — no random access, no binary search.
* **Cache-unfriendly** — scattered nodes make iteration many times slower than arrays.
* **Memory overhead** — a whole object per element.
* **Fragile relinking** — doing the two reference updates in the wrong order loses the rest of the list.
* **Cycles** — a bug that links a node back into the chain causes infinite loops.
* **Null handling** — every traversal must handle `null` at the end and an empty list.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
class Node<T>(val value: T, var next: Node<T>? = null)

/** Minimal singly linked list with O(1) addFirst, addLast, and removeFirst. */
class SinglyLinkedList<T> : Iterable<T> {
    private var head: Node<T>? = null
    private var tail: Node<T>? = null
    var size = 0
        private set

    fun addFirst(value: T) {
        val node = Node(value, head)
        head = node
        if (tail == null) tail = node
        size++
    }

    fun addLast(value: T) {
        val node = Node(value)
        val t = tail
        if (t == null) { head = node; tail = node } else { t.next = node; tail = node }
        size++
    }

    fun removeFirst(): T {
        val h = head ?: throw NoSuchElementException("List is empty")
        head = h.next
        if (head == null) tail = null
        size--
        return h.value
    }

    fun reverse() {
        var prev: Node<T>? = null
        var curr = head
        tail = head
        while (curr != null) {
            val next = curr.next
            curr.next = prev
            prev = curr
            curr = next
        }
        head = prev
    }

    override fun iterator(): Iterator<T> = object : Iterator<T> {
        private var node = head
        override fun hasNext() = node != null
        override fun next(): T {
            val n = node ?: throw NoSuchElementException()
            node = n.next
            return n.value
        }
    }
}

fun main() {
    val playlist = SinglyLinkedList<String>()
    playlist.addLast("Lesson 2"); playlist.addLast("Lesson 3")
    playlist.addFirst("Lesson 1")
    playlist.reverse()
    println(playlist.joinToString())    // Lesson 3, Lesson 2, Lesson 1
}
```

What happens internally:

* `tail` makes `addLast` O(1); without it, appending would walk the whole list.
* Every method keeps `head`, `tail`, and `size` consistent, including the empty and single-node cases — the most common source of linked-list bugs.
* Implementing `Iterable` lets the list work with `for` loops and `joinToString`.

In production Kotlin code, use `ArrayDeque` for queues and stacks, and `ArrayList` for sequences. `java.util.LinkedList` exists, but it's rarely faster than either.

---

## 11. Dart Example

Dart's `dart:collection` provides an **intrusive** linked list: the elements themselves extend `LinkedListEntry`, so each element knows its neighbors and can remove itself in O(1).

```dart
import 'dart:collection';

final class DownloadTask extends LinkedListEntry<DownloadTask> {
  DownloadTask(this.lessonId);
  final String lessonId;

  void cancel() => unlink();     // O(1): the entry knows its neighbors
}

void main() {
  final queue = LinkedList<DownloadTask>();
  final a = DownloadTask('L1'), b = DownloadTask('L2'), c = DownloadTask('L3');
  queue..add(a)..add(b)..add(c);

  b.cancel();                                   // removed without searching
  print(queue.map((t) => t.lessonId).toList()); // [L1, L3]
  print(queue.first.lessonId);                  // L1
}
```

* An entry can belong to only **one** `LinkedList` at a time.
* `unlink()` removes the entry in O(1) because Dart's `LinkedList` is doubly linked internally.
* For general collections, Dart's growable `List` and `ListQueue` are faster; intrusive lists suit objects that must remove themselves, such as cancellable tasks or active subscriptions.

---

## 12. Android Example

### `MessageQueue`: A Sorted Singly Linked List

The main thread's `MessageQueue` stores pending messages in a singly linked list ordered by `when` (the time each message should run). Enqueuing walks the list to the right position and links the message in. The `Looper` removes from the head. Most messages are due soon and land near the head, so in practice enqueuing is fast.

### `Message.obtain()`: A Linked Free List

Creating a `Message` for every event would generate garbage. Instead, recycled messages are kept on a **free list** — a singly linked list of unused `Message` objects threaded through the same `next` field. `Message.obtain()` pops the head in O(1); recycling pushes it back. The pool is capped (at 50 messages), so it can't grow without limit.

```kotlin
val handler = Handler(Looper.getMainLooper())
val msg = Message.obtain(handler, MSG_REFRESH)   // reuse a pooled Message — no allocation
handler.sendMessageDelayed(msg, 500)
```

<!-- diagram: diagrams/11-message-pool.mmd -->
```mermaid
flowchart TB
    Pool["sPool (head)"] --> F1["free Message"] -->|"next"| F2["free Message"] -->|"next"| F3["free Message"]
    Obtain["Message.obtain()<br/>pop the head"] --> Pool
    Recycle["recycle()<br/>push onto the head (pool capped at 50)"] --> Pool
```

### `LruCache`: A Linked List Inside a Hash Map

`android.util.LruCache` is built on `LinkedHashMap` in access order: a hash map whose entries are also threaded onto a **doubly linked list**. Every access moves an entry to the end of the list, and eviction removes from the front — both O(1). That's the most important practical use of linked lists in app code, and it's covered fully in [Doubly Linked List](../04-doubly-linked-list/README.md).

---

## 13. Flutter Example

```dart
import 'dart:collection';

/// Active countdown timers on a quiz screen; each removes itself in O(1) when done.
final class QuizTimer extends LinkedListEntry<QuizTimer> {
  QuizTimer(this.questionNo, this.secondsLeft);
  final int questionNo;
  int secondsLeft;
}

class TimerBoard {
  final _active = LinkedList<QuizTimer>();

  void start(int questionNo, int seconds) => _active.add(QuizTimer(questionNo, seconds));

  /// Called once per second.
  void tick() {
    for (final timer in _active.toList()) {   // copy: we unlink while iterating
      timer.secondsLeft--;
      if (timer.secondsLeft <= 0) timer.unlink();
    }
  }

  int get activeCount => _active.length;
}
```

* Each finished timer unlinks itself without searching the collection.
* Iterating over `toList()` avoids modifying the linked list while its own iterator is active.
* For a handful of timers, a plain `List` with `removeWhere` would be just as fast; the intrusive list pays off when items come and go frequently and the collection is large.

---

## 14. iOS Example

Swift's standard library has no linked list type. A class-based implementation is straightforward:

```swift
import Foundation

final class Node<T> {
    let value: T
    var next: Node<T>?
    init(_ value: T, next: Node<T>? = nil) { self.value = value; self.next = next }
}

struct LinkedStack<T> {
    private(set) var head: Node<T>?

    mutating func push(_ value: T) { head = Node(value, next: head) }

    mutating func pop() -> T? {
        guard let h = head else { return nil }
        head = h.next
        return h.value
    }

    /// Hands the old nodes to a background queue, so freeing them doesn't block the caller.
    mutating func removeAllInBackground() {
        let old = head
        head = nil
        DispatchQueue.global(qos: .utility).async { _ = old }   // last reference dies here
    }
}
```

<!-- diagram: diagrams/12-swift-deinit-recursion.mmd -->
```mermaid
flowchart TB
    H["head = nil on the main thread"] --> D1["node 1 freed → releases node 2"]
    D1 --> D2["node 2 freed → releases node 3"]
    D2 --> Dots["… every node, right now …"]
    Dots --> Cost["1,000,000 nodes ≈ 40 ms<br/>dropped frames on the main thread"]
    Cost --> Fix["Fix: let a background queue<br/>hold and drop the last reference"]
```

* With ARC, memory is freed **the moment the last strong reference disappears**, on whichever thread dropped it. Setting the head of a long list to `nil` frees every node right then. Measured on a laptop, releasing 1,000,000 nodes took about **40 ms** — two or three dropped frames if it happens on the main thread.
* `removeAllInBackground` moves that work off the caller's thread by letting a background closure hold the last reference.
* In testing with a current Swift toolchain, releasing a million-node list didn't overflow the stack, even on a 512 KB background thread — but the release time is still proportional to the list length.
* Swift's `indirect enum` can express immutable lists (`case node(T, List)`), which share their tails safely.
* For almost every app use, Swift's `Array` (or a ring buffer for queues) is faster and frees its storage in one step.

**Tools:** Instruments' Allocations template shows node counts; the Time Profiler shows time spent in `swift_release`.

---

## 15. React Native Example

React itself runs on linked structures:

* **Fibers.** Each component instance is a fiber node with `child`, `sibling`, and `return` (parent) references. React walks this tree iteratively, which lets it pause and resume rendering.
* **Hooks.** A component's hook state is stored as a **linked list** on its fiber, in call order. Each render walks the list from the start: the first `useState` reads the first node, the next hook reads the next node, and so on.

That's the real reason behind the **Rules of Hooks**: hooks must be called in the same order on every render. A conditional hook would shift every following hook onto the wrong node.

```tsx
function StudentSearch({ enabled }: { enabled: boolean }) {
  const [query, setQuery] = useState('');               // hook node 1
  // ❌ if (enabled) { useEffect(...) }  — would change which node later hooks read
  useEffect(() => {                                      // hook node 2 — always called
    if (!enabled) return;
    // fetch results…
  }, [enabled, query]);
  const results = useMemo(() => filter(query), [query]); // hook node 3
  return <Results query={query} onChange={setQuery} items={results} />;
}
```

<!-- diagram: diagrams/13-react-hooks-list.mmd -->
```mermaid
flowchart TB
    F["Component fiber · memoizedState"] --> H1["hook 1: useState(query)"]
    H1 -->|"next"| H2["hook 2: useEffect(fetch)"]
    H2 -->|"next"| H3["hook 3: useMemo(results)"]
    H3 -.- Rule["Each render walks the list in order<br/>a conditional hook would read the wrong node"]
```

---

## 16. FinTech Example

### Tamper-Evident Audit Trail

PayFlow keeps an on-device audit trail of payment state changes for support and dispute investigation. Linking each entry to the **hash** of the previous entry turns the log into a chain where editing any entry breaks every link after it.

```kotlin
data class AuditEntry(val event: String, val timestamp: Long, val prevHash: String) {
    val hash: String = sha256("$event|$timestamp|$prevHash")
}

class AuditLog {
    private val entries = ArrayList<AuditEntry>()           // stored in an array; linked by hashes

    fun append(event: String, now: Long) {
        val prev = entries.lastOrNull()?.hash ?: "GENESIS"
        entries += AuditEntry(event, now, prev)
    }

    /** True if no entry has been altered or removed from the middle. */
    fun verify(): Boolean = entries.withIndex().all { (i, e) ->
        val expectedPrev = if (i == 0) "GENESIS" else entries[i - 1].hash
        e.prevHash == expectedPrev && e.hash == sha256("${e.event}|${e.timestamp}|${e.prevHash}")
    }
}
```

The **logical** structure is a linked list — each entry points to its predecessor — but the entries are stored in an array for fast iteration. The links are hashes rather than memory references, which is what makes tampering detectable. (On its own, this detects changes; it doesn't stop someone from rewriting the whole chain — that needs the latest hash to be anchored elsewhere, such as on the server.)

<!-- diagram: diagrams/14-hash-chained-log.mmd -->
```mermaid
flowchart TB
    E1["Entry 1 · payment created<br/>prevHash = 0"] --> E2["Entry 2 · authorized<br/>prevHash = hash(E1)"]
    E2 --> E3["Entry 3 · captured<br/>prevHash = hash(E2)"]
    E3 -.- T["Change Entry 1 → hash(E1) changes<br/>→ Entry 2's prevHash no longer matches"]
```

### Cancellable In-Flight Requests

An intrusive list of pending payment requests lets each request remove itself in O(1) when it completes or is cancelled. For an SDK that may have only a few requests in flight, a simple list is equally good; the linked version matters when many requests come and go.

---

## 17. EdTech Example

| EduVerse feature | Linked-list idea | Practical choice |
| ---------------- | ---------------- | ---------------- |
| "Play next" in a lesson playlist | Insert after the current node in O(1) | Linked list *if* the playlist is long and edited constantly; otherwise `ArrayList` |
| Notes editor undo history | Each state points to the previous one; immutable states share structure | Persistent list or stack |
| Offline sync queue | Append at the tail, remove at the head | `ArrayDeque` — same O(1), faster in practice |
| Threaded replies stored with parent references | Each reply points to its parent | Flatten into an array for display ([Ch. 03](../../01-computer-science-foundations/03-stack-vs-heap/README.md#17-edtech-example)) |

Most EduVerse lists hold tens or hundreds of items, where an array's shifting cost is invisible and its cache-friendliness wins. Linked structures earn their place inside caches, queues of self-removing objects, and immutable histories.

---

## 18. AI Example

* **Candidate sequences share prefixes.** When a model explores several continuations at once (beam search), each candidate token stores a **back-pointer** to its parent token instead of copying the whole sequence. Reading a candidate means following parents back to the start — a linked list read backwards — and shared prefixes are stored only once.
* **Tokenizer merges.** Byte-pair-encoding tokenizers repeatedly merge adjacent symbol pairs. Implementations commonly keep the symbols in a doubly linked list (often as `prev`/`next` index arrays) so merging two neighbors is O(1) instead of shifting an array.
* **Linked lists as index arrays.** Performance-sensitive code often stores `next` as an `IntArray` of indexes instead of object references — a linked list laid out in contiguous memory, which avoids allocation and is far more cache-friendly.

<!-- diagram: diagrams/15-beam-backpointers.mmd -->
```mermaid
flowchart BT
    R["'The'"]
    A["'cat'"] -->|"parent"| R
    B["'dog'"] -->|"parent"| R
    C["'sat'"] -->|"parent"| A
    D["'ran'"] -->|"parent"| A
    E["'barked'"] -->|"parent"| B
    D -.- N["Read a candidate by following parents back to the root<br/>shared prefixes stored once"]
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a mobile OS event queue, you would keep pending events in a time-sorted linked list so posting a delayed event never shifts others. |
| **Stripe** | If designing an SDK's request tracking, you would let each in-flight request unlink itself on completion so cancellation needs no search. |
| **Adyen** | If designing a payment terminal's audit trail, you would chain entries by hash so any later edit is detectable. |
| **Razorpay** | If designing a high-frequency event pipeline, you would recycle event objects through a capped linked free list instead of allocating per event. |
| **PhonePe** | If designing a transaction feed, you would still use an array-backed list, because users scroll and jump far more than they insert. |
| **Physics Wallah** | If designing a lecture playlist with "play next" and drag-to-reorder on long playlists, you would consider a linked list with node handles. |
| **Teachmint** | If designing an undo history for whiteboard notes, you would store immutable states that share structure with the previous state. |

---

## 20. Architecture Insight

A Staff Engineer rarely chooses a raw linked list for app data — but recognizes linked structures as essential **building blocks**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Insertion vs access | Linked list — O(1) splice with a handle, O(n) access | Array — O(1) access, O(n) middle splice |
| Allocation pattern | Many small objects — no big copies | One block — occasional large copy |
| Theory vs hardware | Big O favors lists for inserts | Caches favor arrays for nearly everything else |
| General vs embedded | Standalone list collection | Links embedded in objects (intrusive lists, LRU, free lists) |

How experienced teams apply this:

* **Default to arrays and deques.** `ArrayList`, `ArrayDeque`, Swift `Array`, Dart `List` / `ListQueue`.
* **Use linked structures for specific mechanics:** O(1) self-removal, LRU ordering, object pools, immutable sharing, time-ordered queues.
* **Hold node handles.** The O(1) promise only applies if callers keep a reference to their node.
* **Consider index-based links** (`IntArray next`) when you need linked behavior and performance.
* **Benchmark at realistic n.** Below a few thousand elements, arrays usually win even for insert-heavy work.

Experienced engineers ask:

> "Will we already be holding the node when we insert or remove — and is n big enough for shifting to matter?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's offline download manager keeps a queue of lessons to download. Downloads run in order, but students can cancel any queued lesson at any time. Typical queues hold 5–30 lessons; a few power users queue a whole course of about 200.

**Should the team:**

* **Option A** — Keep the queue in an `ArrayList` (or `ArrayDeque`) and cancel by finding and removing the item — O(n)?
* **Option B** — Use a linked list where each queued task holds its node, so cancelling unlinks it in O(1)?

<!-- diagram: diagrams/16-cancel-queue-decision.mmd -->
```mermaid
flowchart TB
    S["Download queue · users cancel any item<br/>usually 5–30 items"] --> D{"Data structure?"}
    D -->|"Option A"| A["ArrayList / ArrayDeque<br/>cancel = find + shift · O(n)"]
    D -->|"Option B"| B["Linked list with node handles<br/>cancel = unlink · O(1)"]
    A --> AR["n ≤ 30: shifting is negligible<br/>simple, cache-friendly, fewer objects"]
    B --> BR["Pays off only at thousands of items<br/>with frequent cancels"]
```

**Discussion:** Option B has the better Big O for cancellation. But with 5–30 items — or even 200 — finding and shifting is a few hundred memory operations on a contiguous array: microseconds, invisible to users. Option A also iterates faster for the progress screen, allocates one array instead of one node per task, and is simpler to make correct.

Option B pays off only when the queue holds thousands of items and cancellations are frequent — or when tasks need to remove themselves from deep inside other code without knowing where the queue is. In that case, an intrusive list such as Dart's `LinkedList` or a `LinkedHashMap` keyed by task ID gives O(1) removal with little extra code.

For EduVerse, production apps choose **Option A**. The lesson generalizes: Big O tells you how costs grow; n tells you whether the growth matters yet.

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

* A singly linked list is a chain of nodes, each holding a value and a reference to the next node.
* Insertion and removal at the head, or after a node you hold, are O(1); access by index and search are O(n).
* "O(1) insert" assumes you already have the node — finding it is O(n).
* Relink in the right order (`x.next = b.next` before `b.next = x`), and handle empty lists and the tail.
* Sentinel nodes remove head special cases; fast/slow pointers find middles and cycles in O(1) space.
* Each node costs ~16–24 bytes of overhead, and scattered nodes make iteration up to 60× slower than an array.
* Linked lists power message queues, free lists, LRU caches, React hooks, and shared-prefix structures.
* In app code, default to arrays and deques; use linked structures for specific mechanics at large n.

**Next chapters:** [Dynamic Arrays](../02-dynamic-arrays/README.md) · [Doubly Linked List](../04-doubly-linked-list/README.md) · [Circular Linked List](../05-circular-linked-list/README.md)

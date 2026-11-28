# Chapter 12 – Circular Linked List

> **Volume 2 – Data Structures**
>
> *"In a circle, there is no last item — only the one before the first."*

---

## 1. Introduction

PayFlow routes payments through three gateways, and to spread load it uses them in turn: payment 1 goes to Gateway A, payment 2 to B, payment 3 to C, payment 4 back to A, and so on forever. When a gateway starts failing health checks, it should drop out of the rotation; when it recovers, it rejoins.

"After the last one, go back to the first" is the defining behavior of a **circular linked list**: a linked list whose last node points back to the first instead of to `null`.

```
A → B → C ─┐
↑          │
└──────────┘
```

From any node, following `next` eventually visits every node and returns to where it started. There's no end to fall off, so round-robin rotation needs no "if at the end, restart" check. Advancing the rotation is one reference update, and removing a failing gateway is a normal unlink.

The same shape shows up in scheduling CPU time between threads, turn-taking in a live class, endlessly looping carousels, and the rolling buffers some AI models use to cap their memory. Often the best *implementation* isn't a linked list at all, but an array with an index that wraps around — and knowing when to use which is the practical skill.

<!-- diagram: diagrams/01-gateway-round-robin.mmd -->
```mermaid
flowchart TB
    subgraph Ring["Payment gateways in a circle"]
        direction LR
        A["Gateway A"] --> B["Gateway B"] --> C["Gateway C"]
    end
    C -->|"next wraps to"| A
    Ring -.- Use["Payment 1 → A · 2 → B · 3 → C · 4 → A …"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe singly and doubly circular linked lists and how they differ from linear lists.
* Implement a circular list with a single `tail` reference, giving O(1) access to both ends.
* Insert, remove, and rotate in O(1), and handle the empty and single-node cases.
* Write traversals that terminate correctly without a `null` at the end.
* Solve round-robin and Josephus-style problems with circular structures.
* Implement circular access over arrays with the modulo operator.
* Avoid the retain cycle that a circular list creates under Swift's ARC.

---

## 2. Why Was the Circular Linked List Invented?

### The Problem: Cycles of Work

Many systems cycle through a set of participants repeatedly:

* A time-sharing operating system gives each runnable process a short time slice, then moves on to the next, and back to the first.
* A network device cycles through output queues.
* A game cycles through players' turns.

With a linear list, every step needs a special case: "if this is the last node, go back to the head." A circular list builds the wraparound into the structure itself.

### The Idea: Link the End to the Beginning

Point the last node's `next` at the first node. Then:

* "Next" is always defined — there's no end of the list.
* Keeping a reference to the **last** node gives O(1) access to both the back (the tail itself) and the front (`tail.next`).
* Rotating the whole list is just moving the `tail` reference one step.

Round-robin scheduling — giving each participant an equal turn in a repeating cycle — became a standard technique in time-sharing systems, and circular lists are its most direct data-structure expression. Today, a circular *doubly* linked list sits at the heart of the Linux kernel's general-purpose `list_head` lists.

> **Clarification:** A **circular** list is intentionally cyclic. An **accidental** cycle in a list that should end in `null` is a bug — the kind [Floyd's algorithm](../03-linked-list/README.md#4-internal-working) detects.

---

## 3. Problem Statement

> **How can a program cycle through a set of items forever, adding and removing items as it goes, without special-casing the end?**

### EduVerse

Live classes where students with raised hands get turns in rotation; a carousel of featured courses that loops endlessly; a revision mode that cycles through flashcards until each is mastered.

### PayFlow

Round-robin routing across payment gateways, rotating retries across regional endpoints, and dropping unhealthy gateways from the rotation until they recover.

### Engineering Challenge

| Application     | Circular need | Typical implementation |
| --------------- | ------------- | ---------------------- |
| Messaging App   | Cycle through connection endpoints on reconnect | Array + wrapping index |
| Video Streaming | Rotate between CDN hosts | Circular list or array + index |
| FinTech App | Round-robin gateways with health removal | Circular list or healthy-array + index |
| EdTech App | Turn-taking among students; looping carousel | Circular list / modulo index |
| AI Assistant | Sliding-window caches that overwrite the oldest entries | Ring buffer (array + modulo) |

Engineers must decide:

* Does the set of items change often (join/leave), or is it fixed?
* Is a linked structure needed, or does an array with `index % size` do the job?
* How should traversal stop, given there's no `null`?
* Who owns the nodes — and how is the cycle broken when the list is discarded?

---

## 4. Internal Working

### Structure

A **singly circular linked list** is a singly linked list whose last node's `next` points to the first node. A **doubly circular linked list** also links the first node's `prev` to the last node.

<!-- diagram: diagrams/02-circular-structure.mmd -->
```mermaid
flowchart TB
    subgraph Linear["Singly linked"]
        direction LR
        L1["A"] --> L2["B"] --> L3["C"] --> Null["null"]
    end
    subgraph Circ["Circular"]
        direction LR
        C1["A"] --> C2["B"] --> C3["C"]
    end
    C3 -->|"next"| C1
    Linear ~~~ Circ
```

### Keep the Tail, Not the Head

If you keep only `head`, reaching the last node (to insert at the back) is O(n). If you keep only `tail`, the head is simply `tail.next`, so **both ends are O(1)** from one reference.

<!-- diagram: diagrams/03-tail-pointer.mmd -->
```mermaid
flowchart TB
    T["tail"] --> C["C (last)"]
    C -->|"next"| A["A = tail.next (first)"]
    A --> B["B"] --> C
    T -.- Why["Front and back both reachable in O(1)<br/>from a single reference"]
```

### Insert

Both front and back insertion splice the new node in right after the tail:

```
x.next = tail.next     // x points to the current first node
tail.next = x          // the tail points to x
```

* **Insert at front:** done — `x` is now `tail.next`, the first node.
* **Insert at back:** additionally set `tail = x`.
* **Empty list:** `x.next = x; tail = x` — a single node points to itself.

<!-- diagram: diagrams/04-insert-via-tail.mmd -->
```mermaid
flowchart TB
    S["new node X"] --> L1["X.next = tail.next"]
    L1 --> L2["tail.next = X"]
    L2 --> F["Insert at front: done<br/>X is the new first node"]
    L2 --> Bk["Insert at back: also tail = X"]
```

### Remove the First Node

```
first = tail.next
if first == tail: tail = null          // removing the only node
else: tail.next = first.next
```

<!-- diagram: diagrams/05-remove-first.mmd -->
```mermaid
flowchart TB
    R["first = tail.next"] --> Q{"first == tail?<br/>only one node"}
    Q -->|"yes"| E["tail = null · list empty"]
    Q -->|"no"| U["tail.next = first.next"]
    U --> D["O(1)"]
```

### Rotate

Moving the front item to the back is one assignment: `tail = tail.next`. No node is unlinked, nothing is allocated. This is exactly the "move on to the next participant" step of round robin.

<!-- diagram: diagrams/06-rotate.mmd -->
```mermaid
flowchart TB
    B["Order A → B → C · tail = C"] --> R["tail = tail.next"]
    R --> A["Order B → C → A · tail = A"]
    A -.- C["O(1) · nothing is unlinked or allocated"]
```

### Traversal Must Stop on Its Own

A circular list has no `null`, so a loop that waits for one never ends. Start at a node and stop when you come back to it:

```kotlin
val start = tail?.next ?: return       // empty list: nothing to visit
var node = start
do {
    visit(node.value)
    node = node.next
} while (node !== start)               // compare identity, not values
```

A `do-while` loop visits the starting node before checking, which handles the single-node list correctly.

<!-- diagram: diagrams/07-traversal-stop.mmd -->
```mermaid
flowchart TB
    Start["start = tail.next · node = start"] --> Visit["visit node"]
    Visit --> Step["node = node.next"]
    Step --> Q{"node == start?"}
    Q -->|"no"| Visit
    Q -->|"yes"| Done["stop · every node visited once"]
    Q -.- Bug["Testing for null instead → infinite loop"]
```

### Edge Cases

| State | Representation |
| ----- | -------------- |
| Empty | `tail == null` |
| One node | `tail.next == tail` (the node points to itself) |
| Two or more | Normal circle |

<!-- diagram: diagrams/08-edge-cases.mmd -->
```mermaid
flowchart TB
    E["Empty · tail = null"]
    One["One node"] --> Self["A.next = A · tail = A"]
    Self -->|"next"| Self
    E ~~~ One
```

### Circular Doubly Linked List with One Sentinel

[Chapter 11](../04-doubly-linked-list/README.md#4-internal-working) used two sentinels, HEAD and TAIL. A circular doubly linked list needs only **one**: the sentinel's `next` is the first node and its `prev` is the last. An empty list is a sentinel pointing to itself both ways. This is how the Linux kernel's `list_head` works.

<!-- diagram: diagrams/09-circular-doubly.mmd -->
```mermaid
flowchart TB
    S["sentinel"] -->|"next"| A["A"]
    A -->|"next"| B["B"]
    B -->|"next"| S
    S -.->|"prev"| B
    S -.- N["Empty list: sentinel.next = sentinel.prev = sentinel"]
```

---

## 5. Circular List Representation

| Field | Purpose |
| ----- | ------- |
| `tail` | The last node; `tail.next` is the first. `null` when empty |
| `size` | Optional count, so `size` is O(1) and traversal limits are easy |
| `node.next` | Next node — never null in a non-empty circular list |
| `node.prev` | (Doubly circular only) Previous node |

Memory per node is the same as for the linear version — about 16 bytes of overhead for a singly linked node and about 24 for a doubly linked node on ART ([Ch. 10](../03-linked-list/README.md#5-linked-list-representation)). The only difference is where the last `next` points.

### Circular Access Without a Linked List

When the set of items is fixed or rarely changes, an **array with a wrapping index** gives the same circular behavior with better memory use and speed:

```kotlin
val gateways = arrayOf("A", "B", "C")
var turn = 0
fun nextGateway(): String = gateways[turn++ % gateways.size]
```

That's the same idea as the ring buffer from [Chapter 8](../01-arrays/README.md#16-fintech-example) and the circular deque from [Chapter 9](../02-dynamic-arrays/README.md#10-kotlin-example).

<!-- diagram: diagrams/12-infinite-carousel.mmd -->
```mermaid
flowchart TB
    P["Carousel position p · 0, 1, 2, 3, 4, …"] --> M["item = courses[p % 3]"]
    M --> Seq["p: 0 1 2 3 4 5 6<br/>item: C0 C1 C2 C0 C1 C2 C0"]
    Seq -.- N["Endless scrolling over 3 real items<br/>no repeated copies in memory"]
```

---

## 6. Step-by-Step Execution

The **Josephus problem** is the classic circular-list exercise: n people stand in a circle, and every k-th person is removed until one remains. With n = 5 and k = 2, who survives?

```kotlin
/** Simulates the circle with a circular list. O(n × k) time. */
fun josephus(n: Int, k: Int): Int {
    class Node(val id: Int) { lateinit var next: Node }
    val first = Node(1)
    var tail = first
    for (id in 2..n) { val node = Node(id); tail.next = node; tail = node }
    tail.next = first                          // close the circle

    var prev = tail                            // node before the current one
    var remaining = n
    while (remaining > 1) {
        repeat(k - 1) { prev = prev.next }     // walk to the node before the k-th
        prev.next = prev.next.next             // remove the k-th
        remaining--
    }
    return prev.id
}
```

**Step 0:** Circle `1 → 2 → 3 → 4 → 5 → 1`. `prev` is 5 (the node before 1).

**Step 1:** Move `prev` one step to 1. Remove `prev.next` — **2**. Circle: `1 → 3 → 4 → 5 → 1`.

**Step 2:** Move `prev` to 3. Remove **4**. Circle: `1 → 3 → 5 → 1`.

**Step 3:** Move `prev` to 5. Remove **1**. Circle: `3 → 5 → 3`.

**Step 4:** Move `prev` to 3. Remove **5**. Circle: `3 → 3`.

**Step 5:** One person remains: **3** survives.

The circle's wraparound did all the work: removing 1 in step 3 required no special handling, even though 1 was the "first" node.

<!-- diagram: diagrams/10-josephus.mmd -->
```mermaid
flowchart TB
    S["Circle 1 · 2 · 3 · 4 · 5 · remove every 2nd"] --> R1["remove 2 → 1 · 3 · 4 · 5"]
    R1 --> R2["remove 4 → 1 · 3 · 5"]
    R2 --> R3["remove 1 → 3 · 5"]
    R3 --> R4["remove 5 → 3"]
    R4 --> W["Survivor: 3"]
```

For large inputs, the survivor has a direct recurrence — `J(1) = 0`, `J(n) = (J(n − 1) + k) mod n` (0-based) — which runs in O(n) time with O(1) memory and no list at all.

---

## 7. Time Complexity

| Operation | Circular list (with `tail`) | Why |
| --------- | --------------------------: | --- |
| Access first / last | O(1) | `tail.next` / `tail` |
| Insert at front / back | O(1) | Splice after the tail |
| Remove first | O(1) | `tail.next = tail.next.next` |
| Remove last | O(n) singly · O(1) doubly | Singly needs the predecessor of the tail |
| Remove a held node | O(n) singly · O(1) doubly | Same reason |
| Rotate by one | O(1) | `tail = tail.next` |
| Access by index | O(n) | Walk from the first node |
| Full traversal | O(n) | Stop on returning to the start |
| Josephus (simulation) | O(n × k) | k steps per removal |

| Circular structure | Next item | Add / remove | Memory |
| ------------------ | --------: | -----------: | ------ |
| Circular linked list | O(1) | O(1) at held positions | ~16–24 B per node |
| Array + `index % size` | O(1) | O(n) to insert/remove in the middle | 4 B per reference |
| Ring buffer (fixed array) | O(1) | O(1) overwrite oldest | Fixed |

> **Real hardware caveat:** As with any linked list, walking a circular list touches scattered nodes ([Ch. 02](../../01-computer-science-foundations/02-cpu-cache/README.md)). For small, fixed sets, an array with a wrapping index is faster and simpler.

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| n nodes | Same as a linear list: ~16 B (singly) or ~24 B (doubly) overhead per node |
| `tail` + `size` | O(1) |
| Insert, remove, rotate | O(1) extra |
| Array-based circular access | n references + one index |
| Ring buffer | Fixed capacity, regardless of how many items pass through |

The ring buffer is the most memory-predictable circular structure: however many items arrive, it never holds more than its capacity. That property is why it appears in logging, audio, sensor streams, and sliding-window AI caches.

---

## 9. Advantages and Risks

**Advantages:**

* Natural model for round robin, rotation, and any "repeat forever" cycle.
* One `tail` reference gives O(1) access to both ends.
* Rotation is a single assignment.
* No end-of-list special case when moving to the next item.

**Risks:**

* **Infinite loops** — a traversal that waits for `null` never stops.
* **Edge cases** — the empty list and the single self-referencing node.
* **Retain cycles under ARC** — a circle of strong references never frees itself in Swift.
* **Overkill** — for fixed sets, an array with `index % size` is simpler and faster.
* **Linked-list costs** — per-node overhead and cache misses.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Round-robin rotation over a changing set of members. Keeps only the tail. */
class RoundRobin<T> {
    private class Node<T>(val value: T) { lateinit var next: Node<T> }

    private var tail: Node<T>? = null
    var size = 0
        private set

    /** Adds at the back of the rotation. O(1). */
    fun add(value: T) {
        val node = Node(value)
        val t = tail
        if (t == null) {
            node.next = node                  // single node points to itself
        } else {
            node.next = t.next
            t.next = node
        }
        tail = node
        size++
    }

    /** Returns the current front member and rotates it to the back. O(1). */
    fun next(): T {
        val t = tail ?: throw NoSuchElementException("Empty rotation")
        tail = t.next                         // rotate: old front becomes the tail
        return tail!!.value
    }

    /** Removes the first member equal to value. O(n). */
    fun remove(value: T): Boolean {
        val t = tail ?: return false
        var prev = t
        repeat(size) {
            val curr = prev.next
            if (curr.value == value) {
                if (curr === prev) { tail = null }                 // removing the only node
                else {
                    prev.next = curr.next
                    if (curr === tail) tail = prev                 // removing the tail
                }
                size--
                return true
            }
            prev = curr
        }
        return false
    }
}

fun main() {
    val gateways = RoundRobin<String>().apply { add("A"); add("B"); add("C") }
    println(List(4) { gateways.next() })   // [A, B, C, A]
    gateways.remove("B")
    println(List(3) { gateways.next() })   // [C, A, C]
}
```

What happens internally:

* `next()` advances the tail and returns the new tail's value — the item that was at the front. Round robin is just rotation.
* `remove` walks at most `size` steps (never forever) and handles removing the only node and removing the tail.
* For a small, fixed list of gateways, `arrayOf(...)` with `index % size` is simpler; this class earns its place when members join and leave often.

---

## 11. Dart Example

```dart
import 'dart:collection';

/// Rotating flashcards: a missed card goes to the back of the circle until mastered.
class FlashcardDeck {
  FlashcardDeck(Iterable<String> cards) : _queue = ListQueue.of(cards);
  final ListQueue<String> _queue;   // circular buffer: O(1) at both ends

  String? get current => _queue.isEmpty ? null : _queue.first;

  void missed() => _queue.addLast(_queue.removeFirst());   // rotate: O(1)
  void mastered() => _queue.removeFirst();                 // leave the circle: O(1)
}

void main() {
  final deck = FlashcardDeck(['Ohm', 'Newton', 'Joule']);
  deck.missed();                     // Ohm → back
  deck.mastered();                   // Newton done
  print(deck.current);               // Joule
  deck.missed();
  print(deck.current);               // Ohm
}
```

* `ListQueue` is a **circular buffer** (an array with wrapping head and tail indexes), so moving the front item to the back is O(1) and allocation-free.
* For a simple fixed rotation, `items[index % items.length]` is enough.

---

## 12. Android Example

**Infinite carousels.** A common technique for an endlessly scrolling banner with `ViewPager2` or a horizontal `RecyclerView` is to report a very large item count, start in the middle, and map each position to a real item with modulo:

```kotlin
class FeaturedAdapter(private val courses: List<Course>) : RecyclerView.Adapter<CourseHolder>() {
    override fun getItemCount() = if (courses.isEmpty()) 0 else Int.MAX_VALUE
    override fun onBindViewHolder(holder: CourseHolder, position: Int) =
        holder.bind(courses[position % courses.size])        // circular access over a small list
    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int) = CourseHolder.create(parent)
}

// Start near the middle so the user can swipe both ways:
// pager.setCurrentItem(Int.MAX_VALUE / 2 - (Int.MAX_VALUE / 2) % courses.size, false)
```

Only the real courses are in memory; the "infinite" list is just circular indexing.

**Round-robin work.** Code that spreads requests across endpoints or worker queues typically keeps an `AtomicInteger` counter and uses `counter.getAndIncrement() % size` — thread-safe circular access without a linked list. (`Math.floorMod` avoids negative indexes if the counter ever overflows.)

---

## 13. Flutter Example

```dart
import 'package:flutter/widgets.dart';

class FeaturedCarousel extends StatelessWidget {
  const FeaturedCarousel({super.key, required this.titles});
  final List<String> titles;

  @override
  Widget build(BuildContext context) {
    if (titles.isEmpty) return const SizedBox.shrink();
    return SizedBox(
      height: 160,
      child: PageView.builder(
        // No itemCount: the page view is unbounded; modulo maps pages onto the real list.
        itemBuilder: (context, page) => Center(child: Text(titles[page % titles.length])),
      ),
    );
  }
}
```

* Leaving out `itemCount` makes `PageView.builder` unbounded in the forward direction; `page % titles.length` turns that into a circle over the real items.
* To allow swiping backwards from the start too, give the `PageController` a large `initialPage` that's a multiple of the list length.

---

## 14. iOS Example

A circular list in Swift is, by construction, a **retain cycle**: if every `next` is strong, each node is kept alive by the node before it, all the way around. Dropping your last reference to the list leaks every node.

```swift
final class RingNode<T> {
    let value: T
    var next: RingNode<T>!
    init(_ value: T) { self.value = value }
}

struct Ring<T> {
    private(set) var tail: RingNode<T>?

    mutating func add(_ value: T) {
        let node = RingNode(value)
        if let t = tail { node.next = t.next; t.next = node } else { node.next = node }
        tail = node
    }

    mutating func next() -> T? {
        tail = tail?.next
        return tail?.value
    }

    /// Breaks the circle so ARC can free the nodes. Call before discarding the ring.
    mutating func removeAll() {
        tail?.next = nil      // the circle becomes a line; nodes now free normally
        tail = nil
    }
}
```

<!-- diagram: diagrams/11-swift-circular-cycle.mmd -->
```mermaid
flowchart TB
    A["A"] -->|"strong next"| B["B"]
    B -->|"strong next"| C["C"]
    C -->|"strong next"| A
    C -.- Fix["Break the circle before releasing:<br/>tail.next = nil, then drop tail"]
```

* Setting `tail.next = nil` turns the circle into a chain that ARC can release from the front.
* Wrapping the ring in a class with a `deinit` that calls `removeAll()` makes cleanup automatic.
* For most rotations in Swift, an `Array` with `index % count` avoids the problem entirely.

---

## 15. React Native Example

```ts
// Rotating through regional API endpoints on reconnect.
class EndpointRotation {
  private index = 0;
  constructor(private endpoints: string[]) {}

  next(): string {
    const endpoint = this.endpoints[this.index % this.endpoints.length];
    this.index = (this.index + 1) % this.endpoints.length;   // keep the counter small
    return endpoint;
  }

  remove(endpoint: string) {
    const i = this.endpoints.indexOf(endpoint);
    if (i < 0) return;
    this.endpoints.splice(i, 1);
    if (i < this.index) this.index--;                        // keep pointing at the same next item
    if (this.endpoints.length) this.index %= this.endpoints.length;
  }
}

const rotation = new EndpointRotation(['in-west', 'in-south', 'sg']);
```

* Taking the counter modulo the length on every step keeps it small, so it never grows large enough to lose integer precision.
* When an endpoint is removed, adjusting `index` keeps the rotation fair instead of skipping the next endpoint.
* Carousels in React Native follow the same modulo idea as Android and Flutter.

---

## 16. FinTech Example

### Round-Robin Gateways with Health Removal

PayFlow spreads payments across gateways and pulls failing ones out of rotation:

<!-- diagram: diagrams/14-gateway-health.mmd -->
```mermaid
flowchart TB
    R["A → B → C → A"] --> F["B fails health checks"]
    F --> U["A.next = C"]
    U --> N["A → C → A · rotation skips B"]
    N --> Back["B recovers → insert after the tail"]
```

| Event | Circular list operation | Cost |
| ----- | ----------------------- | ---: |
| Route a payment | `next()` — rotate | O(1) |
| Gateway fails health checks | Unlink its node | O(n) singly, O(1) with a node handle in a doubly linked list |
| Gateway recovers | Insert after the tail | O(1) |

With three or four gateways, an array of healthy gateways rebuilt on each health change, plus a wrapping index, is just as good. The circular list matters when membership changes often and there are many members.

### Weighted Round Robin

Gateways often have different capacities. **Weighted round robin** gives each gateway turns in proportion to its weight. A naive version repeats each gateway weight times in the circle (A, A, A, B), which sends bursts to one gateway. The **smooth weighted round-robin** algorithm, used by nginx, interleaves them instead — for weights 3:1, the order is A, A, B, A — so load stays even over short windows.

### Retries Across Endpoints

When a request to one regional endpoint fails, the client retries the next endpoint in the rotation, with backoff — so a single failing region doesn't absorb every retry.

---

## 17. EdTech Example

| EduVerse feature | Circular design |
| ---------------- | --------------- |
| Turn-taking among raised hands in a live class | Circular list: a student who lowers their hand leaves; a new hand joins at the back |
| Featured courses carousel | Modulo index over the real list ([Design Decision Lab](#21-design-decision-lab)) |
| Flashcard revision | Missed cards rotate to the back (`ListQueue`) |
| Daily study streak reminders | Cycle through motivational tips with `day % tips.size` |

Turn-taking is a natural circular list: students join and leave constantly, and the teacher always calls on "the next one". With a node handle per student (stored in a map by student ID) and a doubly circular list, leaving is O(1).

---

## 18. AI Example

* **Rolling KV caches.** Some language models use **sliding-window attention**, where each token attends only to the previous W tokens. The Mistral 7B paper describes a **rolling buffer cache**: the keys and values for token i are stored in slot `i mod W`, overwriting the entry from W tokens earlier. Memory stays fixed at W entries no matter how long the conversation runs.
* **Repetition windows.** Samplers that penalize recently generated tokens keep the last N token IDs in a ring buffer.
* **Round-robin scheduling.** A server batching requests from many users can cycle through active requests round robin so no single long request starves the others.

<!-- diagram: diagrams/13-rolling-kv-buffer.mmd -->
```mermaid
flowchart TB
    W["Window W = 4 slots"] --> T0["tokens 0–3 → slots 0–3"]
    T0 --> T4["token 4 → slot 0 · overwrites token 0"]
    T4 --> T5["token 5 → slot 1 · overwrites token 1"]
    T5 --> M["Memory fixed at W entries<br/>however long the conversation"]
```

All three are circular structures implemented as **arrays with modulo indexing** — circular in behavior, contiguous in memory.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a mobile client that talks to several regional servers, you would rotate through endpoints on failure instead of retrying the same one. |
| **Stripe** | If designing an SDK that spreads requests across API hosts, you would use a thread-safe counter modulo the host count. |
| **Juspay** | If designing gateway routing, you would use smooth weighted round robin so traffic follows each gateway's capacity without bursts. |
| **Razorpay** | If designing payment retries, you would remove unhealthy gateways from the rotation and reinsert them after recovery. |
| **Paytm** | If designing a home-screen offers banner, you would loop it with modulo indexing over the real offers. |
| **Physics Wallah** | If designing doubt-solving turns in a live class, you would rotate through raised hands with O(1) join and leave. |
| **Teachmint** | If designing a flashcard revision mode, you would rotate missed cards to the back of a circular buffer. |

---

## 20. Architecture Insight

A Staff Engineer separates the **behavior** (circular, round robin, wraparound) from the **implementation** (linked list, array + modulo, ring buffer).

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Dynamic vs fixed membership | Circular linked list — O(1) join/leave with handles | Array + modulo — simplest, fastest for fixed sets |
| Unbounded vs bounded | Circular list grows with members | Ring buffer overwrites the oldest |
| Fairness vs simplicity | Smooth weighted round robin | Plain round robin |
| Memory safety | Arrays — no cycles to break | Linked circle — must break the cycle under ARC |

How experienced teams apply this:

* **Start with an array and a wrapping index.** Move to a linked structure only when membership changes are frequent and large.
* **Use ring buffers for "last N"** — logs, samples, windows, caches.
* **Make rotation thread-safe** with an atomic counter or a lock when several threads pick "the next" item.
* **Always bound traversals** by returning to the start or by counting, never by waiting for `null`.
* **Break cycles explicitly** when discarding linked circles under reference counting.

Experienced engineers ask:

> "Do we need a circle of nodes — or just an index that wraps around?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's home screen shows a carousel of 8 featured courses. Product wants it to loop forever in both directions — swiping past the last course shows the first again, and swiping back from the first shows the last.

**Should the team:**

* **Option A** — Repeat the 8 courses 1,000 times (8,000 items), start in the middle, and hope nobody swipes to the end?
* **Option B** — Keep the real list of 8, report an effectively unbounded page count, and show `courses[page % 8]` for each page, starting at a large multiple of 8?

<!-- diagram: diagrams/15-carousel-decision.mmd -->
```mermaid
flowchart TB
    S["Featured courses carousel<br/>8 courses · swipe forever"] --> D{"How to loop?"}
    D -->|"Option A"| A["Repeat the list 1,000 times<br/>8,000 items"]
    D -->|"Option B"| B["Real list of 8<br/>item = list[position % 8]"]
    A --> AR["1,000× memory · still ends eventually"]
    B --> BR["Constant memory · truly circular"]
```

**Discussion:** Option A works visually, but it stores 1,000 copies of every course model, makes updates painful (changing one course means updating 1,000 entries), and still ends eventually.

Option B keeps exactly 8 items in memory and turns the page index into a position on a circle. Updating a course updates it everywhere, and the loop never ends. Starting at a large multiple of 8 lets the user swipe backwards just as far as forwards.

Production apps choose **Option B**. The lesson for circular structures: the wraparound behavior lives in the indexing, not in copying data — and often not even in a linked list.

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

* A circular linked list's last node points back to the first; there is no `null` at the end.
* Keep the `tail`: the head is `tail.next`, so both ends are O(1) from one reference.
* Insert after the tail (and move the tail for back insertion); rotate with `tail = tail.next` — all O(1).
* Traversals must stop when they return to the start; handle the empty list and the self-pointing single node.
* A circular doubly linked list needs only one sentinel (as in the Linux kernel's `list_head`).
* Round robin, turn-taking, carousels, and rolling caches are circular behaviors.
* For fixed sets, an array with `index % size` — or a ring buffer — is simpler and faster than a linked circle.
* Under ARC, a circular list is a retain cycle; break it before discarding the list.

**Next chapters:** [Doubly Linked List](../04-doubly-linked-list/README.md) · [Stack](../06-stack/README.md) · [Queue](../07-queue/README.md)

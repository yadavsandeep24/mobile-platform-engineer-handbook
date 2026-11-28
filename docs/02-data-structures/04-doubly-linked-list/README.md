# Chapter 11 – Doubly Linked List

> **Volume 2 – Data Structures**
>
> *"One extra pointer turns 'find it first' into 'it already knows where it is'."*

---

## 1. Introduction

EduVerse keeps thumbnails for recently viewed lessons in memory so the "Continue learning" row scrolls instantly. Memory is limited, so the cache holds at most 50 thumbnails. When it's full and a student opens a new lesson, the thumbnail that was used **least recently** must go.

That's an **LRU (least recently used) cache**, and it needs two things to be fast:

1. **Find** a lesson's thumbnail by ID — a hash map does that in O(1).
2. **Reorder** on every access — move the lesson to the "most recent" end, and drop the one at the "least recent" end.

An array can hold the recency order, but moving an item from the middle to the front shifts everything in between. A [singly linked list](../03-linked-list/README.md) can splice in O(1) — but only if you have the node *before* the one you want to move, and a hash map lookup gives you the node itself.

A **doubly linked list** solves this. Each node knows both its `next` and its `prev`, so a node found through the hash map can unlink itself and move to the front in O(1), with no search. Android's `LruCache`, Java's `LinkedHashMap`, Flutter's `ImageCache`, and countless image loaders are built on exactly this combination.

<!-- diagram: diagrams/01-recent-lessons-lru.mmd -->
```mermaid
flowchart TB
    Open["Student opens Lesson 7"] --> Hit{"Lesson 7 cached?"}
    Hit -->|"yes"| Move["Move it to the front · O(1)"]
    Hit -->|"no"| Load["Load it · insert at the front"]
    Load --> Full{"Cache full?"}
    Full -->|"yes"| Evict["Evict the item at the back<br/>least recently used · O(1)"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe a doubly linked list and its invariant (`node.next.prev == node`).
* Use head and tail sentinels to remove every null check from insertion and removal.
* Insert, remove, and move nodes in O(1), updating all four references in the right order.
* Build an LRU cache from a hash map and a doubly linked list, and explain each operation's cost.
* Use the platform equivalents: `LinkedHashMap`, `LruCache`, Dart's ordered maps, JavaScript's `Map`.
* Avoid retain cycles when implementing doubly linked structures in Swift.
* Decide when the extra pointer and memory are worth it.

---

## 2. Why Was the Doubly Linked List Invented?

### The Singly Linked List's Blind Spot

A singly linked list only knows the way forward. Two everyday operations suffer:

| Operation | Singly linked | Why |
| --------- | ------------- | --- |
| Remove a node you hold | O(n) | Must walk from the head to find its predecessor |
| Move backward | Impossible without starting over | No reference to the previous node |

Many systems hold a direct reference to a node — from a hash map, from an iterator, from the object itself — and need to remove or move it immediately. Walking from the head defeats the purpose.

### The Idea: Point Both Ways

Give each node a second reference, `prev`, pointing to its predecessor. Now a node can be removed using only itself: its neighbors are right there. Traversal works in both directions.

The doubly linked list is one of the classic structures: Donald Knuth's *The Art of Computer Programming*, Volume 1 (1968), already treats it as standard. Today it's built into the Linux kernel (`list_head`, a circular doubly linked list embedded in kernel structures), Java's `LinkedList` and `LinkedHashMap`, and most LRU caches.

### The Cost

One more reference per node — more memory and more pointer updates per insertion or removal. It's worth it whenever you need O(1) removal of a node you already hold, or movement in both directions.

> **Clarification:** `java.util.LinkedList` is a doubly linked list. Most "linked list" types in standard libraries are doubly linked, because O(1) removal by node is so useful.

---

## 3. Problem Statement

> **How can a program remove or move an item it already holds, in O(1), while keeping the items in order?**

### EduVerse

"Continue learning" thumbnails (LRU cache), back/forward navigation through lessons, undo/redo in the notes editor, and a video playlist with previous/next.

### PayFlow

A bounded cache of recent merchant configurations, recently used payment methods shown first at checkout, and an LRU-evicted cache of idempotency results.

### Engineering Challenge

| Application     | Doubly linked use | Why prev matters |
| --------------- | ----------------- | ---------------- |
| Messaging App   | LRU cache of decoded avatars | Move an avatar to "most recent" on each view |
| Video Streaming | Playlist with previous/next | Walk backward |
| FinTech App | Recently used payment methods | Promote the chosen method in O(1) |
| EdTech App | Lesson history back/forward | Move the cursor both ways |
| AI Assistant | Prompt/prefix cache eviction | Evict least recently used entries in O(1) |

Engineers must decide:

* Does the code hold node references (from a map, a handle, or the object itself)?
* Is movement in both directions needed?
* Is the order recency, insertion, or something else?
* Is the cache bounded by item count or by bytes?

---

## 4. Internal Working

### Nodes with Two Links

Each node holds `prev`, `value`, and `next`. The list keeps references to its first and last nodes.

<!-- diagram: diagrams/02-node.mmd -->
```mermaid
flowchart TB
    subgraph Node["Node"]
        direction LR
        P["prev"] --- V["value"] --- N["next"]
    end
    Node --> Next["next node"]
    Prev["previous node"] --> Node
    Node -.->|"prev"| Prev
```

### The Invariant

For every pair of neighbors A and B:

```
A.next == B   ⇔   B.prev == A
```

Every operation must preserve this. If one side is updated and the other isn't, forward and backward traversals disagree, and the list is silently corrupted.

<!-- diagram: diagrams/11-invariant.mmd -->
```mermaid
flowchart TB
    A["A"] -->|"next"| B["B"]
    B -->|"prev"| A
    B -.- Rule["A.next.prev == A · B.prev.next == B<br/>break this and the list corrupts silently"]
```

### Two Sentinels Remove Every Edge Case

With real head and tail nodes, inserting at the front, inserting at the back, and removing the only node are all special cases. Two permanent **sentinel** nodes — `HEAD` before the first element and `TAIL` after the last — fix that:

* Every real node always has a non-null `prev` and `next`.
* An empty list is `HEAD ⇄ TAIL`.
* "Insert at front" is "insert after HEAD"; "insert at back" is "insert before TAIL".
* "Least recently used" is always `TAIL.prev`.

<!-- diagram: diagrams/03-sentinels.mmd -->
```mermaid
flowchart TB
    subgraph L["List with sentinels"]
        direction LR
        H["HEAD (dummy)"] <--> A["A"] <--> B["B"] <--> C["C"] <--> T["TAIL (dummy)"]
    end
    L --> Empty["Empty list: HEAD ⇄ TAIL"]
```

### Insert After a Node

To insert `x` between `a` and `b = a.next`:

```
x.prev = a
x.next = b
b.prev = x
a.next = x
```

Set the new node's links first, then point the neighbors at it. That way, no existing link is overwritten before it's been read.

<!-- diagram: diagrams/04-insert-after.mmd -->
```mermaid
flowchart TB
    B["A ⇄ B · insert X after A"] --> S1["1 · X.prev = A"]
    S1 --> S2["2 · X.next = B"]
    S2 --> S3["3 · B.prev = X"]
    S3 --> S4["4 · A.next = X"]
    S4 --> R["A ⇄ X ⇄ B · O(1)"]
```

### Remove a Node You Hold

```
x.prev.next = x.next
x.next.prev = x.prev
```

Two updates, no search. Optionally clear `x.prev` and `x.next` afterwards so stale references can't be followed by mistake.

<!-- diagram: diagrams/05-remove-node.mmd -->
```mermaid
flowchart TB
    Before["A ⇄ X ⇄ B"] --> S1["X.prev.next = X.next  (A → B)"]
    S1 --> S2["X.next.prev = X.prev  (A ← B)"]
    S2 --> After["A ⇄ B · O(1), no search"]
```

### Move to Front

Remove the node, then insert it after `HEAD`. Both steps are O(1), so the move is O(1). This single operation is what makes an LRU cache fast.

<!-- diagram: diagrams/06-move-to-front.mmd -->
```mermaid
flowchart TB
    Before["HEAD ⇄ A ⇄ B ⇄ C ⇄ TAIL<br/>access C"] --> U["Unlink C · O(1)"]
    U --> I["Insert C after HEAD · O(1)"]
    I --> After["HEAD ⇄ C ⇄ A ⇄ B ⇄ TAIL"]
```

### Traversal in Both Directions

Follow `next` from `HEAD` for front-to-back order, or `prev` from `TAIL` for back-to-front. A "newest first" and an "oldest first" view of the same list need no reversal.

<!-- diagram: diagrams/07-backward-traversal.mmd -->
```mermaid
flowchart TB
    F["Forward: HEAD → A → B → C → TAIL<br/>follow next"]
    Bk["Backward: TAIL → C → B → A → HEAD<br/>follow prev"]
    F --> Use1["Newest-first or oldest-first<br/>without reversing"]
    Bk --> Use1
```

---

## 5. Doubly Linked List Representation

### Memory per Node

| Structure | Overhead per element (approximate, ART) |
| --------- | ---------------------------------------: |
| `ArrayList` | 4 bytes (one reference) |
| Singly linked node | ~16 bytes (header, value, next) |
| Doubly linked node | ~24 bytes (header, value, next, prev — padded) |
| `LinkedHashMap` entry | ~32–40 bytes (hash, key, value, next, before, after) |

<!-- diagram: diagrams/14-memory-per-node.mmd -->
```mermaid
flowchart TB
    E["Overhead per element (approximate, ART)"]
    subgraph C["Costs"]
        direction TB
        S["Singly linked node · ~16 bytes"]
        D["Doubly linked node · ~24 bytes"]
        L["LinkedHashMap entry · ~32–40 bytes<br/>hash, key, value, next, before, after"]
        S ~~~ D ~~~ L
    end
    E --> C
```

### An LRU Cache: Hash Map + Doubly Linked List

| Component | Role | Cost |
| --------- | ---- | ---: |
| `HashMap<K, Node>` | Find a node by key | O(1) average |
| Doubly linked list | Keep nodes in recency order | O(1) move, insert, evict |
| `HEAD.next` | Most recently used | O(1) |
| `TAIL.prev` | Least recently used — the eviction victim | O(1) |

<!-- diagram: diagrams/08-lru-structure.mmd -->
```mermaid
flowchart TB
    subgraph Map["HashMap: key → node"]
        direction LR
        K1["L7"] ~~~ K2["L3"] ~~~ K3["L9"]
    end
    subgraph Order["Doubly linked list: most → least recent"]
        direction LR
        H["HEAD"] <--> N7["L7"] <--> N3["L3"] <--> N9["L9"] <--> T["TAIL"]
    end
    Map -->|"points to nodes"| Order
```

The map stores references to nodes, and each node stores its key, so eviction can remove the victim from the map too.

### `LinkedHashMap`: The Same Thing, Built In

`java.util.LinkedHashMap` is a hash map whose entries are also linked into a doubly linked list. Constructed with `accessOrder = true`, every `get` or `put` moves the entry to the end of that list, and overriding `removeEldestEntry` turns it into an LRU cache. Android's `LruCache` is built on it.

---

## 6. Step-by-Step Execution

An LRU cache with capacity 3 starts empty. Each access below shows the recency order, most recent first.

**Step 1 — `put(L7)`.** Create a node, insert after HEAD, add to the map. Order: **L7**.

**Step 2 — `put(L3)`.** Insert after HEAD. Order: **L3 · L7**.

**Step 3 — `put(L9)`.** Insert after HEAD. Order: **L9 · L3 · L7**. The cache is now full.

**Step 4 — `get(L7)`.** The map finds L7's node in O(1). Unlink it (`L3.next = TAIL`, `TAIL.prev = L3`), then insert it after HEAD. Order: **L7 · L9 · L3**.

**Step 5 — `put(L5)`.** Insert L5 after HEAD. The size is 4, over capacity, so the victim is `TAIL.prev` — **L3**. Unlink it and remove `L3` from the map. Order: **L5 · L7 · L9**.

**Step 6 — `get(L3)`.** Not in the map — a cache miss. The app loads the thumbnail and calls `put(L3)`, which evicts the new least recently used entry, L9.

Every step did a constant amount of work: one map operation and a handful of reference updates.

<!-- diagram: diagrams/09-lru-get.mmd -->
```mermaid
flowchart TB
    G["get(L9)"] --> M["map[L9] → node · O(1)"]
    M --> U["unlink node · O(1)"]
    U --> F["insert after HEAD · O(1)"]
    F --> R["return value<br/>order: L9 · L7 · L3"]
```

<!-- diagram: diagrams/10-lru-put-evict.mmd -->
```mermaid
flowchart TB
    P["put(L5) · capacity 3 · full"] --> Ins["create node · insert after HEAD<br/>map[L5] = node"]
    Ins --> Over{"size > capacity?"}
    Over -->|"yes"| Ev["victim = TAIL.prev (L3)<br/>unlink · remove from map"]
    Ev --> R["order: L5 · L9 · L7 · all O(1)"]
```

---

## 7. Time Complexity

| Operation | Doubly linked | Singly linked | Dynamic array |
| --------- | ------------: | ------------: | ------------: |
| Access by index | O(n) | O(n) | O(1) |
| Insert / remove at head | O(1) | O(1) | O(n) |
| Insert / remove at tail | O(1) | O(1) insert, O(n) remove | O(1) amortized |
| Insert before / after a held node | O(1) | O(1) after, O(n) before | O(n) |
| **Remove a held node** | **O(1)** | O(n) | O(n) |
| **Move a held node to the front** | **O(1)** | O(n) | O(n) |
| Traverse backward | O(n) | Not possible | O(n) |

| LRU cache operation | Hash map + doubly linked list |
| ------------------- | ----------------------------: |
| `get(key)` | O(1) average |
| `put(key, value)` | O(1) average |
| Evict least recently used | O(1) |

### What the Measurement Shows

In Node.js, running 200,000 random cache accesses:

| Capacity | `Map`-based LRU (O(1) move) | Array kept in recency order (O(n) move) |
| -------: | --------------------------: | --------------------------------------: |
| 1,000 | ~31 ms | ~102 ms |
| 10,000 | ~326 ms | ~910 ms |

The O(1) design wins, but by about 3× rather than the 10× and 100× Big O might suggest. Shifting contiguous memory is extremely fast, and hash-map operations at larger sizes suffer cache misses too ([Ch. 02](../../01-computer-science-foundations/02-cpu-cache/README.md)). The O(1) design's real advantage is **predictability**: its cost per access doesn't grow with the cache.

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| n elements | n nodes × ~24 bytes overhead, plus the values |
| Sentinels | 2 extra nodes, constant |
| LRU cache | Map entries + nodes: roughly 50–70 bytes of overhead per cached item, before the values |
| Extra space per operation | O(1) |

The overhead is per **entry**, not per byte cached. For a cache of 50 thumbnails of ~100 KB each, the 50 entries' overhead is negligible next to 5 MB of pixels. For a cache of a million tiny values, the overhead can exceed the data — a primitive-keyed or array-based design is better there.

A cache's real memory risk is its **capacity**, not its structure: size it by **bytes** when values vary in size (as `LruCache.sizeOf` allows), and shrink it under memory pressure ([Ch. 01](../../01-computer-science-foundations/01-memory-fundamentals/README.md#why-memory-is-scarce-on-mobile)).

---

## 9. Advantages and Risks

**Advantages:**

* O(1) removal and movement of any node you hold.
* Traversal in both directions.
* Two sentinels make every operation branch-free and edge-case-free.
* The foundation of LRU caches, ordered maps, back/forward history, and deques.

**Risks:**

* **More pointer updates** — four per insertion, two per removal; missing one corrupts the list silently.
* **More memory** — about 24 bytes per node.
* **Cache-unfriendly iteration**, as with any linked list.
* **Retain cycles under ARC** — strong `next` and strong `prev` keep each other alive in Swift.
* **Stale node references** — using a node after it's been removed (or moved to another list) corrupts both.
* **Thread safety** — an LRU `get` *modifies* the list, so even "reads" need synchronization ([Ch. 07](../../01-computer-science-foundations/07-concurrency-basics/README.md)).

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** LRU cache: HashMap for O(1) lookup + doubly linked list with sentinels for O(1) recency updates. */
class LruCache<K, V>(private val capacity: Int) {

    private class Node<K, V>(val key: K?, var value: V?) {
        var prev: Node<K, V>? = null
        var next: Node<K, V>? = null
    }

    private val map = HashMap<K, Node<K, V>>(capacity * 2)
    private val head = Node<K, V>(null, null)   // sentinel: most recent side
    private val tail = Node<K, V>(null, null)   // sentinel: least recent side

    init { head.next = tail; tail.prev = head }

    val size: Int get() = map.size

    fun get(key: K): V? {
        val node = map[key] ?: return null
        unlink(node)
        insertAfterHead(node)
        return node.value
    }

    fun put(key: K, value: V) {
        map[key]?.let { existing ->
            existing.value = value
            unlink(existing)
            insertAfterHead(existing)
            return
        }
        val node = Node(key, value)
        map[key] = node
        insertAfterHead(node)
        if (map.size > capacity) {
            val victim = tail.prev!!          // never null: sentinels guarantee it
            unlink(victim)
            map.remove(victim.key)
        }
    }

    /** Keys from most to least recently used. */
    fun keys(): List<K> = buildList {
        var n = head.next
        while (n !== tail) { add(n!!.key!!); n = n.next }
    }

    private fun unlink(n: Node<K, V>) {
        n.prev!!.next = n.next
        n.next!!.prev = n.prev
    }

    private fun insertAfterHead(n: Node<K, V>) {
        n.prev = head
        n.next = head.next
        head.next!!.prev = n
        head.next = n
    }
}
```

What happens internally:

* The sentinels mean `unlink` and `insertAfterHead` never check for null neighbors.
* `put` on an existing key updates the value *and* refreshes recency.
* `tail.prev` is always the eviction victim; storing `key` in each node lets eviction remove it from the map.

The standard library gives you the same behavior in a few lines:

```kotlin
fun <K, V> lruMap(capacity: Int): MutableMap<K, V> =
    object : LinkedHashMap<K, V>(16, 0.75f, /* accessOrder = */ true) {
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<K, V>) = size > capacity
    }
```

---

## 11. Dart Example

Dart's default `Map` is a `LinkedHashMap`: it remembers **insertion order**. Removing a key and re-inserting it moves it to the end, which is enough to build an LRU cache.

```dart
class LruCache<K, V> {
  LruCache(this.capacity);
  final int capacity;
  final _map = <K, V>{};                 // insertion-ordered: first key = least recently used

  V? get(K key) {
    final value = _map.remove(key);
    if (value != null) _map[key] = value;   // re-insert → most recent
    return value;
  }

  void put(K key, V value) {
    _map.remove(key);
    _map[key] = value;
    if (_map.length > capacity) {
      _map.remove(_map.keys.first);      // evict least recently used
    }
  }

  List<K> get keysOldestFirst => _map.keys.toList();
}

void main() {
  final cache = LruCache<String, String>(3);
  cache.put('L7', 't7'); cache.put('L3', 't3'); cache.put('L9', 't9');
  cache.get('L7');
  cache.put('L5', 't5');
  print(cache.keysOldestFirst);          // [L9, L7, L5]
}
```

* `remove` and re-insert are O(1) on a `LinkedHashMap`, so `get` and `put` are O(1) average.
* This version can't cache `null` values, because `remove` returning `null` is treated as a miss.
* `dart:collection`'s intrusive `LinkedList` ([Ch. 10](../03-linked-list/README.md#11-dart-example)) is also doubly linked: entries unlink themselves in O(1).

---

## 12. Android Example

```kotlin
/** Thumbnail cache sized in kilobytes, using an eighth of the app's heap. */
class ThumbnailCache(context: Context) {
    private val maxKb = (context.getSystemService(ActivityManager::class.java).memoryClass * 1024) / 8

    private val cache = object : LruCache<String, Bitmap>(maxKb) {
        override fun sizeOf(key: String, value: Bitmap) = value.byteCount / 1024   // size in KB
    }

    fun get(lessonId: String): Bitmap? = cache.get(lessonId)
    fun put(lessonId: String, bitmap: Bitmap) { cache.put(lessonId, bitmap) }

    fun onTrimMemory(level: Int) {
        if (level >= ComponentCallbacks2.TRIM_MEMORY_BACKGROUND) cache.evictAll()
        else cache.trimToSize(cache.size() / 2)
    }
}
```

* `android.util.LruCache` is thread-safe and built on `LinkedHashMap` in access order.
* `sizeOf` makes capacity a **memory budget** rather than an item count — essential for bitmaps of different sizes. Android's documentation uses a fraction of available memory (such as one eighth) as a starting point.
* Responding to `onTrimMemory` shrinks the cache when the system is under pressure ([Ch. 01](../../01-computer-science-foundations/01-memory-fundamentals/README.md#why-memory-is-scarce-on-mobile)).
* Image libraries like Coil and Glide use the same LRU idea for their memory caches.

---

## 13. Flutter Example

Flutter's global `ImageCache` is an LRU cache: when it exceeds its size limits, the least recently used images are evicted. You can tune it and build your own LRU caches for app data on top of Dart's ordered `Map`.

```dart
import 'package:flutter/painting.dart';

void configureImageCache({required bool lowRamDevice}) {
  final cache = PaintingBinding.instance.imageCache;
  cache.maximumSize = lowRamDevice ? 200 : 1000;                  // number of images
  cache.maximumSizeBytes = (lowRamDevice ? 50 : 100) << 20;       // bytes (MB → bytes)
}
```

* Both limits apply; whichever is hit first triggers eviction of the least recently used entries.
* Decoding images at display size (`cacheWidth` / `cacheHeight`) makes each entry smaller, so more fit within the same byte budget ([Ch. 05](../../01-computer-science-foundations/05-space-complexity/README.md#13-flutter-example)).

---

## 14. iOS Example

In Swift, a doubly linked list has a trap: if `next` and `prev` are both strong references, every pair of neighbors forms a **retain cycle**, and ARC never frees the nodes. Make `prev` **weak**.

```swift
final class LRUCache<Key: Hashable, Value> {
    private final class Node {
        let key: Key?
        var value: Value?
        var next: Node?            // strong: owns the rest of the list
        weak var prev: Node?       // weak: avoids a retain cycle with next
        init(key: Key?, value: Value?) { self.key = key; self.value = value }
    }

    private let capacity: Int
    private var map: [Key: Node] = [:]
    private let head = Node(key: nil, value: nil)
    private let tail = Node(key: nil, value: nil)

    init(capacity: Int) {
        self.capacity = capacity
        head.next = tail
        tail.prev = head
    }

    func get(_ key: Key) -> Value? {
        guard let node = map[key] else { return nil }
        unlink(node); insertAfterHead(node)
        return node.value
    }

    func put(_ key: Key, _ value: Value) {
        if let node = map[key] {
            node.value = value
            unlink(node); insertAfterHead(node)
            return
        }
        let node = Node(key: key, value: value)
        map[key] = node
        insertAfterHead(node)
        if map.count > capacity, let victim = tail.prev, victim !== head {
            unlink(victim)
            map[victim.key!] = nil
        }
    }

    private func unlink(_ n: Node) {
        n.prev?.next = n.next
        n.next?.prev = n.prev
    }

    private func insertAfterHead(_ n: Node) {
        n.prev = head
        n.next = head.next
        head.next?.prev = n
        head.next = n
    }
}
```

<!-- diagram: diagrams/12-swift-weak-prev.mmd -->
```mermaid
flowchart TB
    subgraph Leak["Both strong → cycle"]
        direction LR
        A1["A"] -->|"next (strong)"| B1["B"]
        B1 -->|"prev (strong)"| A1
    end
    subgraph Fixed["prev weak → freed normally"]
        direction LR
        A2["A"] -->|"next (strong)"| B2["B"]
        B2 -.->|"prev (weak)"| A2
    end
    Leak ~~~ Fixed
```

* Each node is owned by its predecessor's `next` (and by the map); `prev` only observes.
* Weak references cost a little more than strong ones, because the runtime must zero them when the target is freed; `unowned(unsafe)` avoids that cost but crashes on misuse.
* Foundation's `NSCache` evicts under memory pressure automatically, but doesn't promise LRU order. Use your own LRU when the eviction order matters.

---

## 15. React Native Example

JavaScript's `Map` preserves insertion order, so an LRU cache is a delete-and-reinsert away:

```ts
class LruCache<K, V> {
  private map = new Map<K, V>();
  constructor(private capacity: number) {}

  get(key: K): V | undefined {
    if (!this.map.has(key)) return undefined;
    const value = this.map.get(key)!;
    this.map.delete(key);
    this.map.set(key, value);            // re-insert → most recent
    return value;
  }

  set(key: K, value: V) {
    this.map.delete(key);
    this.map.set(key, value);
    if (this.map.size > this.capacity) {
      this.map.delete(this.map.keys().next().value!);   // first key = least recent
    }
  }
}

const avatars = new LruCache<string, string>(200);   // userId → local file URI
```

* `delete` and `set` are O(1) average, so `get` and `set` are O(1) average.
* In the benchmark above, this design handled 200,000 accesses at capacity 1,000 in about 31 ms, versus about 102 ms for an array kept in recency order.
* For images, rely on your image library's memory cache instead of caching decoded image data in JavaScript.

---

## 16. FinTech Example

### Recently Used Payment Methods

PayFlow shows the customer's most recently used payment methods first. Each time a method is used, it moves to the front; the list keeps at most five. That's a tiny LRU, and with five items an array would be just as fast — but the same code serves the much larger caches below.

### Bounded Caches with Time Limits

The SDK caches merchant configuration and recent idempotency results. Both need two limits:

| Limit | Why |
| ----- | --- |
| Capacity (LRU eviction) | Memory inside the host app must stay bounded ([Ch. 05](../../01-computer-science-foundations/05-space-complexity/README.md#16-fintech-example)) |
| Time to live (TTL) | Config changes and idempotency windows must expire |

```kotlin
class TtlLruCache<K, V>(capacity: Int, private val ttlMillis: Long, private val clock: () -> Long) {
    private data class Entry<V>(val value: V, val storedAt: Long)
    private val lru = lruMap<K, Entry<V>>(capacity)    // LinkedHashMap in access order (Section 10)

    @Synchronized fun get(key: K): V? {
        val e = lru[key] ?: return null
        if (clock() - e.storedAt > ttlMillis) { lru.remove(key); return null }
        return e.value
    }

    @Synchronized fun put(key: K, value: V) { lru[key] = Entry(value, clock()) }
}
```

`@Synchronized` matters: in an access-ordered map, `get` reorders entries, so concurrent "reads" are actually writes.

---

## 17. EdTech Example

| EduVerse feature | Doubly linked design |
| ---------------- | -------------------- |
| "Continue learning" thumbnails | `LruCache` sized in bytes |
| Back / forward through lessons | A cursor in a doubly linked list; opening a new lesson cuts off everything after the cursor |
| Notes editor undo / redo | Same cursor model — or two stacks |
| Video playlist previous / next | `prev` / `next` from the current item |

<!-- diagram: diagrams/13-history-back-forward.mmd -->
```mermaid
flowchart TB
    H["Lesson 1 ⇄ Lesson 2 ⇄ Lesson 3<br/>cursor at Lesson 2"]

    subgraph Ops["Operations"]
        direction TB
        Back["Back → Lesson 1 · cursor.prev"]
        Fwd["Forward → Lesson 3 · cursor.next"]
        New["Open Lesson 8 → cut after cursor<br/>Lesson 1 ⇄ Lesson 2 ⇄ Lesson 8"]
        Back ~~~ Fwd ~~~ New
    end

    H --> Ops
```

Back/forward history is a doubly linked list with a **cursor**: Back moves to `cursor.prev`, Forward to `cursor.next`, and visiting a new page discards the forward part and appends the new page. Browsers and navigation stacks behave this way.

---

## 18. AI Example

* **Prefix and prompt caches.** On-device assistants can cache the processed state of common prompt prefixes (a system prompt, a long document) so repeated questions skip recomputation. Memory is tight, so these caches are bounded and typically evict the least recently used entries.
* **Embedding caches.** Embeddings for recently searched lessons or messages are cached in an LRU keyed by content ID, avoiding repeated model calls.
* **Tokenizer merges.** Byte-pair-encoding tokenizers keep symbols in a doubly linked list (often as `prev`/`next` index arrays) so that merging two adjacent symbols and continuing from either neighbor is O(1) ([Ch. 10](../03-linked-list/README.md#18-ai-example)).

| Cache | Key | Bound by |
| ----- | --- | -------- |
| Prefix/KV cache | Prompt prefix hash | Bytes (it's large) |
| Embedding cache | Content ID | Item count or bytes |
| Response cache | Normalized question | Count + TTL |

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a photo gallery's thumbnail cache, you would use an LRU cache sized in bytes and shrink it on memory warnings. |
| **Stripe** | If designing an SDK's configuration cache, you would combine LRU eviction with a TTL so changes propagate and memory stays bounded. |
| **Razorpay** | If designing "recent payment methods" at checkout, you would promote the selected method to the front in O(1) and cap the list. |
| **PhonePe** | If designing contact avatars in a payments list, you would cache decoded avatars in an LRU keyed by contact ID. |
| **Cashfree** | If designing idempotency checks in a mobile SDK, you would keep recent results in a bounded, synchronized LRU with an expiry. |
| **Physics Wallah** | If designing lecture navigation, you would model back/forward history as a cursor in a doubly linked list. |
| **Teachmint** | If designing an offline notes editor, you would implement undo/redo with a cursor-based history that drops the redo branch on new edits. |

---

## 20. Architecture Insight

A Staff Engineer rarely writes a doubly linked list by hand — but uses the structure constantly through LRU caches and ordered maps, and knows its costs.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| O(1) moves vs memory | Doubly linked nodes (~24 bytes each) | Arrays — compact, O(n) moves |
| Build vs reuse | Custom LRU — full control | `LruCache`, `LinkedHashMap`, ordered `Map` |
| Count vs bytes | Capacity in items | Capacity in bytes (`sizeOf`) |
| Simplicity vs concurrency | Single-threaded cache | Synchronized — every `get` mutates |

How experienced teams apply this:

* **Reuse platform LRUs.** `LruCache`, `LinkedHashMap(accessOrder = true)`, Dart `Map`, JavaScript `Map`.
* **Bound every cache in bytes** when values differ in size, and shrink on memory pressure.
* **Add TTLs** where data goes stale.
* **Synchronize LRU caches** shared across threads — or confine them to one thread.
* **Measure hit rate.** A cache with a low hit rate costs memory without saving work; tune its capacity with real data.

Experienced engineers ask:

> "What does this cache hold, how big can it get in bytes, and how often does it actually hit?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse shows lesson thumbnails throughout the app. Students browse hundreds of lessons per session on phones with 2–4 GB of RAM. Decoding a thumbnail takes about 15 ms, so the team wants to cache decoded bitmaps in memory.

**Should the team:**

* **Option A** — A `HashMap<String, Bitmap>` that keeps every thumbnail ever shown?
* **Option B** — A list ordered by recency, capped at 100 items, moving accessed items to the front?
* **Option C** — An `LruCache` sized in bytes (for example an eighth of the app's heap), with `sizeOf` returning each bitmap's size, trimmed on memory pressure?

<!-- diagram: diagrams/15-cache-decision.mmd -->
```mermaid
flowchart TB
    S["Lesson thumbnails in memory<br/>students browse hundreds of lessons"]

    subgraph Options["Cache designs"]
        direction TB
        A["A · HashMap, never evicted<br/>→ memory grows until OOM"]
        B["B · List ordered by recency, capped at 100<br/>→ bounded count, O(n) per access"]
        C["C · LruCache sized in bytes<br/>→ bounded memory, O(1) get and put"]
        A ~~~ B ~~~ C
    end

    S --> Options
```

**Discussion:** Option A has a perfect hit rate until it crashes: memory grows with every lesson browsed, and on an entry-level phone that ends in an `OutOfMemoryError` or a low-memory kill.

Option B bounds the item count, but each access costs an O(n) search and shift, and a cap of "100 items" isn't a memory budget — 100 large thumbnails can use far more memory than 100 small ones.

Option C bounds **bytes**, so memory use is predictable regardless of thumbnail sizes. Every `get` and `put` is O(1), eviction is automatic, it's thread-safe, and it releases memory when the system asks.

Production apps choose **Option C** — usually through an image library that implements it. The general rule: caches need a bound measured in the resource they consume, and a structure that keeps every operation cheap. For caches, that structure is a hash map plus a doubly linked list.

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

* A doubly linked list gives each node `prev` and `next`, so any node you hold can be removed or moved in O(1).
* The invariant `A.next == B ⇔ B.prev == A` must survive every operation.
* Head and tail sentinels remove all null checks; the least recently used item is always `TAIL.prev`.
* Insert with four updates (new node's links first); remove with two.
* An LRU cache = hash map (find a node in O(1)) + doubly linked list (reorder and evict in O(1)).
* Platform LRUs: `LruCache` and `LinkedHashMap` (Android/JVM), ordered `Map` (Dart, JavaScript), `ImageCache` (Flutter).
* In Swift, make `prev` weak to avoid retain cycles.
* Bound caches in bytes, add TTLs where data goes stale, and synchronize them — an LRU `get` is a write.

**Next chapters:** [Linked List](../03-linked-list/README.md) · [Circular Linked List](../05-circular-linked-list/README.md) · [HashMap](../09-hashmap/README.md)

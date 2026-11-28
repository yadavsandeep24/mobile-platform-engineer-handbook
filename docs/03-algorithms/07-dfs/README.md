# Chapter 31 – DFS

> **Volume 3 – Algorithms**
>
> *"Follow one path all the way down. Only when it ends, step back and try the next."*

---

## 1. Introduction

EduVerse has a **Download course** button. A course contains units, units contain lessons, and lessons contain videos, PDFs and quizzes. Before downloading, the app must show the total size and check that it fits in free storage.

<!-- diagram: diagrams/01-content-tree.mmd -->
```mermaid
flowchart TB
    C["Course · 400 MB"] --> U1["Unit 1 · 200 MB"]
    C --> U2["Unit 2 · 200 MB"]
    U1 --> L1["Lesson 1 · 120 MB"]
    U1 --> L2["Lesson 2 · 80 MB"]
    U2 --> L3["Lesson 3 · 200 MB"]
```

The content is a **tree**: each item has children, and those children have children. To total the size, the app has to visit every item, however deep it is nested. A simple rule does it: to get the size of an item, add its own size to the sizes of all its children, computing each child's size the same way.

That rule is **depth-first search (DFS)**: from the current item, go down into the first child, and keep going down until there are no children left; then step back up and go down into the next child. Every item is visited exactly once, and the sizes add up on the way back up.

The same traversal powers an enormous amount of mobile engineering:

* Walking a **view hierarchy** to find buttons without accessibility labels.
* Detecting **cycles** in course prerequisites, module dependencies or money flows.
* Finding **connected regions** in a grid (flood fill) or groups of linked accounts.
* Producing a valid **order** for tasks with dependencies ([Topological Sort](../09-topological-sort/README.md)).
* Exploring every possibility in **backtracking** ([Backtracking](../10-backtracking/README.md)).

This chapter teaches DFS on trees and graphs, recursive and iterative, and the production issues that come with it, above all the risk of overflowing the call stack on deeply nested data.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how DFS explores a tree or graph, and why it visits each node once with a visited set.
* Write DFS recursively and iteratively, and choose between them based on depth.
* Use pre-order and post-order work (computing totals, building breadcrumbs, finish order).
* Detect cycles in directed graphs with three colors, and recover the cycle.
* Count connected components and flood-fill grids.
* Analyse DFS as O(V + E) time and O(V) space, and explain where the space goes.
* Apply DFS to view trees, content trees, dependency graphs and AI document outlines safely.

---

## 2. Why Was DFS Invented?

### The Problem: Exploring Everything Reachable

Many structures are made of items connected to other items: folders and files, screens and links, courses and prerequisites, accounts and transfers. The questions are about **reachability**: what can I get to from here? Is there a way back to where I started? How many separate groups are there?

A **tree** has one path from the root to each item. A **graph** is more general: items (called **vertices** or **nodes**) connected by **edges**, possibly with several paths between two nodes and possibly with cycles ([Graph](../../02-data-structures/16-graph/README.md)).

### Origins

The idea is older than computers. In the 19th century, the French mathematician Charles Pierre Trémaux described a method for solving mazes by following a passage as far as possible, marking passages as you go, and backing up at dead ends. That's depth-first search.

In computer science, DFS became a cornerstone of graph algorithms in the early 1970s, notably through the work of John Hopcroft and Robert Tarjan. Tarjan's 1972 paper "Depth-first search and linear graph algorithms" showed that DFS could solve problems such as finding strongly connected components in linear time.

### Why Earlier Approaches Failed

Without a systematic order, exploring a graph either misses parts of it or revisits parts forever when there are cycles. DFS fixes both: a **visited** mark guarantees each node is processed once, and the "go deep, then back up" order guarantees nothing reachable is missed. It needs only a stack (the call stack, or an explicit one) to remember the way back.

> **Clarification:** DFS finds **a** path, not necessarily the **shortest** one. For fewest-steps paths, use breadth-first search ([Chapter 32](../08-bfs/README.md)).

---

## 3. Problem Statement

> **How do we visit every node reachable from a starting point, exactly once, in a way that lets us compute totals, detect cycles and find connected groups?**

### EduVerse

* Total download size of a course content tree.
* Breadcrumb path to a lesson ("Biology › Unit 3 › Photosynthesis").
* Detect cycles in course prerequisites before publishing a curriculum.
* Audit every screen's view tree for missing accessibility labels.

### PayFlow

* Detect money flowing in a circle between merchants (round-tripping), a fraud signal.
* Group accounts linked by shared devices or cards into clusters.
* Check that SDK module dependencies have no cycles before initialization.
* Validate nested JSON from partners: no cycles, bounded depth.

### Engineering Challenge

| Application     | Structure | DFS question |
| --------------- | --------- | ------------ |
| Messaging App   | Nested reply threads | Flatten for display, count replies per branch |
| Video Streaming | Category tree | Total items under each category |
| FinTech App     | Money-transfer graph | Is there a cycle back to the sender? |
| EdTech App      | Course content tree | Total size, breadcrumbs, prerequisites |
| AI Assistant    | Document outline | Carry the heading path into each chunk |

Engineers must decide:

* Is the structure a tree (no visited set needed) or a graph (visited set required)?
* How deep can it get, and who controls the depth? (Untrusted data means iterative DFS.)
* Is the work done before children (pre-order) or after them (post-order)?
* Is DFS the right traversal at all, or does the problem need nearest-first (BFS)?

---

## 4. Internal Working

### The Core Idea

<!-- diagram: diagrams/02-deep-first.mmd -->
```mermaid
flowchart TB
    A["Visit A"] --> B["Go down to B"]
    B --> D["Go down to D"]
    D --> E["Down to E · dead end"]
    E --> Back["Back up to D, then B, then A"]
    Back --> C["Try A's next child: C"]
```

| Component | Role |
| --------- | ---- |
| Start node | Where the search begins (a tree's root, or any graph node) |
| Neighbours | The children of a tree node, or the outgoing edges of a graph node |
| Visited set | Marks nodes already processed, so cycles and shared nodes aren't revisited |
| Stack | Remembers where to return to: the call stack (recursion) or an explicit stack |
| Pre-order / post-order work | What to do when entering a node, and after all its neighbours are done |

### Recursive DFS

```
dfs(node):
    if node in visited: return
    visited.add(node)
    preOrderWork(node)
    for each neighbour of node:
        dfs(neighbour)
    postOrderWork(node)
```

Each recursive call pushes a frame onto the **call stack**, which remembers which neighbour to try next when the call returns ([Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md#4-internal-working)). For a tree, the visited set can be dropped: each node has exactly one parent, so it's reached exactly once.

### Iterative DFS

The same traversal with an explicit stack on the heap:

```
stack = [start]
while stack not empty:
    node = stack.pop()
    if node in visited: continue
    visited.add(node)
    work(node)
    for each neighbour of node (in reverse, to keep the same order):
        if neighbour not in visited: stack.push(neighbour)
```

<!-- diagram: diagrams/03-recursive-vs-stack.mmd -->
```mermaid
flowchart TB
    R["Recursive DFS"] --> RS["Call stack frames<br/>one per level of depth"]
    I["Iterative DFS"] --> IS["ArrayDeque or array<br/>on the heap"]
    RS --> RL["Limited by thread stack size"]
    IS --> IL["Limited only by memory"]
```

Both visit every reachable node once. The difference is **where the stack lives**: a thread's call stack is small and fixed, while an explicit `ArrayDeque` lives on the heap and grows with available memory.

> **Note:** This simple iterative version does pre-order work only. Post-order work (summing children before the parent) needs either recursion or an iterative version that pushes each node twice (once to "enter", once to "exit"), or a second pass in reverse pre-order.

### Pre-order and Post-order

<!-- diagram: diagrams/04-pre-post.mmd -->
```mermaid
flowchart TB
    N["Visit node"] --> Pre["Pre-order work<br/>print path, mark visited"]
    Pre --> K["Visit every child"]
    K --> Post["Post-order work<br/>sum sizes, finish time"]
```

| Order | When the work happens | Typical use |
| ----- | --------------------- | ----------- |
| Pre-order | On entering a node, before its children | Breadcrumbs, copying a tree, printing an outline |
| Post-order | After all children are finished | Totals (sizes, counts), deleting a tree, dependency ordering |

For the content tree, the course's size is only known after both units are totalled, which is post-order.

### Cycle Detection with Three Colors

In a **directed** graph (edges have a direction, like "A requires B"), DFS detects cycles by tracking three states:

* **White:** not visited yet.
* **Gray:** entered but not finished: it's on the current path, somewhere above us.
* **Black:** finished: all of its descendants have been explored.

<!-- diagram: diagrams/05-three-colors.mmd -->
```mermaid
flowchart TB
    W["White · not visited yet"] -->|"enter"| G["Gray · on the current path"]
    G -->|"all neighbours done"| B["Black · finished"]
    G --> Q{"Edge to a gray node?"}
    Q -->|"yes"| C["Cycle: it points back<br/>into the current path"]
```

An edge to a **gray** node points back up the current path: a **back edge**, which means a cycle. An edge to a **black** node just reaches something already fully explored, which is safe.

<!-- diagram: diagrams/08-edge-types.mmd -->
```mermaid
flowchart TB
    E["Edge u → v"] --> T["v white · tree edge<br/>DFS goes down it"]
    E --> Bk["v gray · back edge<br/>cycle"]
    E --> F["v black · forward or cross edge<br/>already finished, skip"]
```

> **Clarification:** A plain visited set (two states) isn't enough for directed graphs. In the worked example below, C reaches D after D was already finished, which is not a cycle. Only the gray/black distinction tells the two situations apart. For **undirected** graphs, a visited set plus "ignore the edge back to my parent" is enough.

### Connected Components and Flood Fill

Running DFS from every unvisited node splits a graph into **connected components**: each DFS run marks one group. On a grid, where each cell's neighbours are the cells above, below, left and right, this is **flood fill**, the "paint bucket" tool, and the classic "count the islands" problem.

<!-- diagram: diagrams/09-flood-fill.mmd -->
```mermaid
flowchart TB
    S["Start at a filled cell"] --> M["Mark it visited"]
    M --> N["Push its up, down, left, right<br/>neighbours that are filled"]
    N --> L{"Stack empty?"}
    L -->|"no"| M
    L -->|"yes"| R["One connected region done"]
```

### How DFS Proceeds

<!-- diagram: diagrams/06-sequence.mmd -->
```mermaid
sequenceDiagram
    participant S as Stack
    participant V as Visited
    S->>V: enter A (gray)
    S->>V: enter B (gray)
    S->>V: enter D (gray)
    S->>V: enter E (gray)
    Note over S,V: E → B is gray: cycle
    S->>V: finish E, D, B (black)
    S->>V: enter C (gray)
    Note over S,V: C → D is black: skip
    S->>V: finish C, A
```

---

## 5. Graph Representation

DFS needs one operation from the structure: "give me the neighbours of this node". How that's stored affects speed and memory.

| Representation | Neighbours of a node | Memory | Good for |
| -------------- | -------------------- | -----: | -------- |
| Tree nodes with a `children` list | `node.children` | O(n) | Content trees, view hierarchies, outlines |
| Adjacency list `Map<Node, List<Node>>` | `adj[node]` | O(V + E) | Most real graphs (sparse) |
| Adjacency matrix `Boolean[V][V]` | Scan a row: O(V) | O(V²) | Small, dense graphs |
| Implicit (grid, rule) | Compute: up, down, left, right | O(1) extra | Grids, game boards, state spaces |

Mobile data is almost always **sparse** (each lesson has a few prerequisites, not thousands), so adjacency lists are the default. An adjacency matrix for 10,000 nodes would need 100 million entries.

### The Visited Set

| Node IDs | Visited structure |
| -------- | ----------------- |
| Small integers 0 until n | `BooleanArray` / `Uint8Array`: fast, compact |
| Strings or objects | `HashSet` (by key), or an identity set for object graphs |
| Tree | None needed |

### Stack Depth

Recursive DFS uses one stack frame per level of depth, so its stack use is O(depth), which is O(n) for a chain-shaped structure. Thread stacks are small: about 8 MB on Android's main thread, about 1 MB on threads an app creates, and 1 MB on the iOS main thread ([Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md#4-internal-working)). Measured on a laptop with a tree shaped like a chain of 200,000 nodes:

<!-- diagram: diagrams/10-stack-overflow.mmd -->
```mermaid
flowchart TB
    T["Tree shaped like a chain<br/>200,000 levels deep"]
    subgraph R["Results on a laptop"]
        direction TB
        J["Recursive · JVM thread, 1 MB stack<br/>StackOverflowError near depth 6,700"]
        N["Recursive · Node default stack<br/>RangeError near depth 4,400"]
        I["Iterative, explicit stack<br/>all 200,000 nodes visited"]
        J ~~~ N ~~~ I
    end
    T --> R
```

| Traversal | Result |
| --------- | ------ |
| Recursive, JVM thread with a 1 MB stack | `StackOverflowError` near depth 6,700 |
| Recursive, Node 24 default stack | `RangeError` near depth 4,400 |
| Iterative with `ArrayDeque` / array | All 200,000 nodes visited |

> **Real hardware caveat:** The exact depth depends on frame size, runtime and JIT state, so treat these as orders of magnitude. The point is that a few thousand levels is enough to crash, and data from a server or a user can easily be that deep.

### Runtime Caveats

| Runtime | Note |
| ------- | ---- |
| JVM / Android | `StackOverflowError` on deep recursion; `tailrec` doesn't help because DFS isn't tail-recursive |
| Dart | Deep recursion throws `StackOverflowError`; isolates have their own stacks |
| Swift | Deep recursion crashes the process (no catchable error); prefer iteration for untrusted depth |
| JavaScript / Hermes | `RangeError: Maximum call stack size exceeded`; Hermes stacks are also limited |

---

## 6. Step-by-Step Execution

PayFlow's SDK has five internal modules with dependencies: "A requires B" is an edge A → B. Before initializing, the SDK must check there are no circular dependencies:

<!-- diagram: diagrams/07-trace-graph.mmd -->
```mermaid
flowchart TB
    A["A"] --> B["B"]
    A --> C["C"]
    B --> D["D"]
    C --> D
    D --> E["E"]
    E -->|"back edge"| B
```

Edges: A → B, A → C, B → D, C → D, D → E, E → B. Run DFS from A with three colors, visiting neighbours in the order listed.

**Step 1:** Enter **A** (gray). First neighbour: B, white.

**Step 2:** Enter **B** (gray). Neighbour: D, white.

**Step 3:** Enter **D** (gray). Neighbour: E, white.

**Step 4:** Enter **E** (gray). Neighbour: **B**, which is **gray**: B is on the current path A → B → D → E. That's a back edge: **cycle B → D → E → B**.

**Step 5:** E has no more neighbours: E becomes black. Back in D: no more neighbours, D black. Back in B: B black.

**Step 6:** Back in A. Next neighbour: C, white. Enter **C** (gray). Neighbour: **D**, which is **black**: already finished, so this edge is safe and is skipped. C becomes black.

**Step 7:** A has no more neighbours: A becomes black. Done.

| Step | Event | Colors after |
| ---: | ----- | ------------ |
| 1 | enter A | A gray |
| 2 | enter B | A, B gray |
| 3 | enter D | A, B, D gray |
| 4 | enter E; edge E → B hits gray | A, B, D, E gray · **cycle** |
| 5 | finish E, D, B | A gray; B, D, E black |
| 6 | enter C; edge C → D hits black (skip); finish C | A gray; others black |
| 7 | finish A | all black |

The cycle is recovered by walking the parent links back from E to B: **B → D → E → B**.

Notice step 6: D was reached a second time, through C, but it was **black**, not gray, so it wasn't reported as a cycle. A two-state visited set would have no way to tell this harmless "diamond" (A → B → D and A → C → D) from a real cycle.

If the edge E → B is removed, the graph has no cycle, and the **post-order** (finish order) is E, D, B, C, A. Reversed, A, C, B, D, E, it lists each module before the modules it requires, which is the basis of topological sort ([Chapter 33](../09-topological-sort/README.md)).

---

## 7. Time Complexity

| Structure | Time | Why |
| --------- | ---: | --- |
| Tree with n nodes | O(n) | Each node entered once; each parent → child link followed once |
| Graph, adjacency list | O(V + E) | Each vertex entered once; each edge examined once (twice if undirected) |
| Graph, adjacency matrix | O(V²) | Finding neighbours scans a full row for each vertex |
| Grid R × C (flood fill) | O(R × C) | Each cell visited once, 4 neighbours each |
| Cycle detection (colors) | O(V + E) | Same traversal plus constant work per edge |

### Why O(V + E)

Without the visited set, a graph with cycles could be explored forever. With it, each vertex is **entered** at most once, so all the per-vertex work adds up to O(V). When a vertex is entered, its outgoing edges are examined once, so all the per-edge work adds up to O(E). The total is O(V + E): linear in the size of the graph.

### Recursive vs Iterative Speed

Both are O(V + E). Recursive DFS is often slightly faster for shallow structures (no explicit stack object), while iterative DFS is the safe choice when depth is unknown. On a balanced content tree the difference is negligible; on deep data the recursive version doesn't finish at all.

---

## 8. Space Complexity

| Part | Space | Notes |
| ---- | ----: | ----- |
| Visited set | O(V) | Not needed for trees |
| Recursion stack | O(depth) | O(log n) for balanced trees, O(V) for chain-shaped data |
| Explicit stack | O(V) worst case | On the heap; may hold several entries per node in the simple version |
| Colors + parents (cycle recovery) | O(V) | One color and one parent per node |

The depth term is the one that matters on mobile. A balanced tree of a million nodes is only about 20 levels deep. A discussion thread where each reply answers the previous one, or JSON nested by a buggy client, can be as deep as it is long.

---

## 9. Advantages and Risks

**Advantages:**

* Visits everything reachable in O(V + E), with simple code.
* Natural for trees and recursive data: totals, copies, breadcrumbs.
* Detects cycles in directed graphs with three colors.
* Finds connected components and flood-fills grids.
* Its finish order gives topological order, and its structure is the basis of backtracking.

**Risks:**

* **Stack overflow** with recursion on deep or untrusted data.
* **Infinite loops** if a graph is traversed without a visited set.
* **Wrong cycle detection** with two states instead of three in directed graphs.
* **Not shortest paths**: DFS finds a path, often a long one.
* **Identity vs equality**: object graphs need identity-based visited sets.
* **Main-thread cost**: walking huge trees (a full view hierarchy, a large JSON) on the UI thread drops frames.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Visits nodes reachable from [start] in depth-first pre-order. Iterative: safe for any depth. */
fun <T> dfsOrder(start: T, neighbours: (T) -> List<T>): List<T> {
    val visited = HashSet<T>()
    val order = ArrayList<T>()
    val stack = ArrayDeque<T>()
    stack.addLast(start)
    while (stack.isNotEmpty()) {
        val node = stack.removeLast()
        if (!visited.add(node)) continue        // add returns false if already visited
        order += node
        val next = neighbours(node)
        for (i in next.indices.reversed()) {     // reversed: first neighbour is popped first
            if (next[i] !in visited) stack.addLast(next[i])
        }
    }
    return order
}

/** Returns one cycle in the directed graph [graph] as a list of nodes, or null if there is none. */
fun <T> findCycle(graph: Map<T, List<T>>): List<T>? {
    val color = HashMap<T, Int>()               // absent = white, 1 = gray, 2 = black
    val parent = HashMap<T, T>()

    fun visit(u: T): List<T>? {
        color[u] = 1
        for (v in graph[u].orEmpty()) {
            when (color[v]) {
                null -> { parent[v] = u; visit(v)?.let { return it } }
                1 -> {                                   // back edge: rebuild the cycle
                    val cycle = mutableListOf(u)
                    var x = u
                    while (x != v) { x = parent.getValue(x); cycle += x }
                    return cycle.reversed() + v
                }
            }
        }
        color[u] = 2
        return null
    }

    for (node in graph.keys) {
        if (color[node] == null) visit(node)?.let { return it }
    }
    return null
}

data class ContentNode(val title: String, val bytes: Long, val children: List<ContentNode> = emptyList())

/** Total size of [root] and everything under it. Iterative, so deep trees can't overflow the stack. */
fun totalBytes(root: ContentNode): Long {
    var total = 0L
    val stack = ArrayDeque<ContentNode>()
    stack.addLast(root)
    while (stack.isNotEmpty()) {
        val n = stack.removeLast()
        total += n.bytes
        n.children.forEach(stack::addLast)
    }
    return total
}

fun main() {
    val modules = mapOf(
        "A" to listOf("B", "C"), "B" to listOf("D"), "C" to listOf("D"),
        "D" to listOf("E"), "E" to listOf("B"),
    )
    println(dfsOrder("A") { modules[it].orEmpty() })   // [A, B, D, E, C]
    println(findCycle(modules))                          // [B, D, E, B]
}
```

What happens internally:

* `dfsOrder` pushes neighbours in reverse so that the first neighbour is popped first, giving the same order as the recursive version. `HashSet.add` returning `false` skips nodes that were pushed twice before being visited.
* `findCycle` is recursive because it's validating SDK modules, a small graph the team controls. The `parent` map lets it rebuild the cycle by walking back from the node that found the back edge. `getValue` throws if a parent is missing, which would mean a bug, rather than silently returning null.
* `totalBytes` doesn't need post-order: addition doesn't care about order, so a simple iterative traversal summing every node works. For per-unit subtotals, you'd need a post-order variant.

---

## 11. Dart Example

```dart
class ContentNode {
  const ContentNode(this.title, this.megabytes, [this.children = const []]);
  final String title;
  final int megabytes;
  final List<ContentNode> children;
}

/// Size of every node, computed bottom-up (post-order), returned by title.
Map<String, int> subtreeSizes(ContentNode root) {
  final sizes = <String, int>{};
  int visit(ContentNode n) {
    var total = n.megabytes;
    for (final c in n.children) {
      total += visit(c);
    }
    sizes[n.title] = total; // post-order: children are already summed
    return total;
  }

  visit(root);
  return sizes;
}

/// Breadcrumb titles from [root] to the node titled [target], or null.
List<String>? breadcrumb(ContentNode root, String target) {
  final path = <String>[];
  bool visit(ContentNode n) {
    path.add(n.title); // pre-order: extend the path
    if (n.title == target) return true;
    for (final c in n.children) {
      if (visit(c)) return true;
    }
    path.removeLast(); // backtrack: this branch didn't contain the target
    return false;
  }

  return visit(root) ? path : null;
}

void main() {
  const course = ContentNode('Course', 0, [
    ContentNode('Unit 1', 0, [ContentNode('Lesson 1', 120), ContentNode('Lesson 2', 80)]),
    ContentNode('Unit 2', 0, [ContentNode('Lesson 3', 200)]),
  ]);
  print(subtreeSizes(course)); // {Lesson 1: 120, Lesson 2: 80, Unit 1: 200, Lesson 3: 200, Unit 2: 200, Course: 400}
  print(breadcrumb(course, 'Lesson 3')?.join(' › ')); // Course › Unit 2 › Lesson 3
}
```

* `subtreeSizes` is post-order: each unit's total is recorded only after its lessons are summed, so the map fills in from the leaves up (that's the order the printed map shows).
* `breadcrumb` is pre-order with **backtracking**: it adds a node to the path on the way down and removes it if that branch doesn't contain the target. That pattern is the heart of [Backtracking](../10-backtracking/README.md).
* Both are recursive, which is fine for course trees (a handful of levels). For data whose depth isn't under your control, use an explicit stack as in the Kotlin example.

---

## 12. Android Example

An accessibility audit finds clickable images without a content description, so screen readers like TalkBack have something to announce. The view hierarchy is a tree of `View`s and `ViewGroup`s:

<!-- diagram: diagrams/11-view-tree.mmd -->
```mermaid
flowchart TB
    R["Root ViewGroup"] --> H["Header"]
    R --> L["RecyclerView"]
    L --> Row["Row"]
    Row --> I["ImageButton · no label ✗"]
    Row --> T["TextView ✓"]
```

```kotlin
/** Clickable ImageViews (including ImageButtons) with no content description, under [root]. */
fun findUnlabelledImages(root: View): List<View> {
    val missing = mutableListOf<View>()
    val stack = ArrayDeque<View>()
    stack.addLast(root)
    while (stack.isNotEmpty()) {
        val v = stack.removeLast()
        if (v is ImageView && v.isClickable && v.contentDescription.isNullOrBlank()) missing += v
        if (v is ViewGroup) {
            for (i in v.childCount - 1 downTo 0) stack.addLast(v.getChildAt(i))
        }
    }
    return missing
}

// In a debug build, after a screen is laid out:
// findUnlabelledImages(window.decorView).forEach { Log.w("A11y", "Unlabelled: ${it.resources.getResourceEntryName(it.id)}") }
```

* `ImageButton` extends `ImageView`, so the `is ImageView` check covers both.
* The traversal is iterative: view trees are usually shallow, but deeply nested layouts (and debug tools run on unknown screens) are exactly where you don't want a crash.
* It must run on the main thread, because views aren't thread-safe. A full traversal of a complex screen is cheap, but run it in debug builds or tests, not on every frame. (`getResourceEntryName` throws for views without an ID, so real code should check `id != View.NO_ID`.)
* For Jetpack Compose, the equivalent tree is the **semantics tree**, which UI tests query with finders such as `onAllNodes(…)`; the testing framework does the DFS for you.

---

## 13. Flutter Example

Flutter's UI is a tree of **elements** (the live instances of widgets). In debug tooling, `Element.visitChildElements` walks it, which is DFS:

```dart
import 'package:flutter/material.dart';

/// Debug helper: counts Image widgets in the subtree below [context].
/// Must be called after the frame is built, never during build.
int countImages(BuildContext context) {
  var count = 0;
  final stack = <Element>[context as Element];
  while (stack.isNotEmpty) {
    final element = stack.removeLast();
    if (element.widget is Image) count++;
    element.visitChildElements(stack.add); // push each child
  }
  return count;
}

class ImageAuditButton extends StatelessWidget {
  const ImageAuditButton({super.key});

  @override
  Widget build(BuildContext context) {
    return TextButton(
      onPressed: () => debugPrint('Images on screen: ${countImages(context)}'),
      child: const Text('Audit images'),
    );
  }
}
```

* `visitChildElements` calls the visitor for each direct child, so pushing them onto a list and popping gives an iterative DFS.
* Flutter forbids walking children during `build` (the tree is being changed), so the audit runs from a button tap, after the frame is complete.
* Starting from a button's own `context` only covers the button's subtree; a real audit starts from a higher context, such as a key on the page's root widget. For production accessibility checks, Flutter's `SemanticsNode` tree and the `accessibility` guideline matchers in widget tests (such as `labeledTapTargetGuideline`) are the supported route; this example shows the traversal underneath.

---

## 14. iOS Example

```swift
import UIKit

extension UIView {
    /// All descendants in depth-first pre-order, using an explicit stack.
    func descendantsDepthFirst() -> [UIView] {
        var result: [UIView] = []
        var stack: [UIView] = subviews.reversed()
        while let view = stack.popLast() {
            result.append(view)
            stack.append(contentsOf: view.subviews.reversed())
        }
        return result
    }

    /// Buttons that VoiceOver can reach but has nothing to read for.
    func unlabelledButtons() -> [UIButton] {
        descendantsDepthFirst().compactMap { $0 as? UIButton }.filter { button in
            button.isAccessibilityElement
                && (button.accessibilityLabel ?? "").isEmpty
                && (button.title(for: .normal) ?? "").isEmpty
        }
    }

    /// The deepest view under `point` that accepts touches, searching front-most subviews first.
    func deepestInteractiveView(at point: CGPoint) -> UIView? {
        guard !isHidden, isUserInteractionEnabled, self.point(inside: point, with: nil) else { return nil }
        for sub in subviews.reversed() {                      // last subview is drawn on top
            if let hit = sub.deepestInteractiveView(at: sub.convert(point, from: self)) { return hit }
        }
        return self
    }
}
```

* `descendantsDepthFirst` uses a Swift array as a stack (`popLast` and `append` are O(1)). Pushing subviews in reverse makes the first subview come out first.
* `UIView` is a class, and `subviews` returns references; the traversal retains views only while they're in the local arrays, so it doesn't create retain cycles.
* `deepestInteractiveView` is a recursive DFS that mirrors how UIKit's own hit-testing works: it tries subviews front-to-back and returns the deepest match. View hierarchies are shallow, so recursion is fine here, unlike for server data.
* All of this must run on the main thread (`@MainActor`), because UIKit isn't thread-safe.

---

## 15. React Native Example

`JSON.stringify` throws on cyclic objects, and deeply nested objects can blow the JS stack. Any traversal of data from a server should guard against both: a visited set (or a set of objects on the current path) catches cycles, and an explicit stack avoids recursion. Flattening a reply thread for display shows the pattern:

<!-- diagram: diagrams/12-cycle-safe-json.mmd -->
```mermaid
flowchart TB
    O["Object to serialize"] --> V["DFS into its properties"]
    V --> Q{"Already on the current path?"}
    Q -->|"yes"| X["Cycle · replace or reject"]
    Q -->|"no"| C["Recurse into children"]
```

```ts
import { useMemo } from 'react';

export type Comment = { id: string; text: string; replies: Comment[] };

/** Flattens a reply tree for a FlatList, with depth for indentation. Iterative: any depth is safe. */
export function flattenThread(roots: readonly Comment[], maxDepth = 8): { c: Comment; depth: number }[] {
  const out: { c: Comment; depth: number }[] = [];
  const stack: { c: Comment; depth: number }[] = [];
  const seen = new WeakSet<Comment>();
  for (let i = roots.length - 1; i >= 0; i--) stack.push({ c: roots[i], depth: 0 });
  while (stack.length > 0) {
    const item = stack.pop()!;
    if (seen.has(item.c)) continue; // the same object reached twice: skip (cycle or shared node)
    seen.add(item.c);
    out.push({ c: item.c, depth: Math.min(item.depth, maxDepth) });
    const kids = item.c.replies;
    for (let i = kids.length - 1; i >= 0; i--) stack.push({ c: kids[i], depth: item.depth + 1 });
  }
  return out;
}

export function useFlatThread(roots: readonly Comment[]) {
  return useMemo(() => flattenThread(roots), [roots]);
}
```

* The output is in pre-order, so each reply appears directly under its parent; `depth` drives the indentation, capped at `maxDepth` so a 500-level thread doesn't indent off the screen.
* A `WeakSet` records objects already emitted, by **identity**, without keeping them alive. Here it serves as the visited set: if malformed data makes a comment reachable twice (a shared object, or a cycle), it's emitted once.
* `stack.pop()!` is safe because the loop checks `length > 0` first; it's TypeScript's non-null assertion, not Kotlin's `!!`.
* The flat array lives in the JS heap; `FlatList` renders only the visible rows natively. `useMemo` re-flattens only when the thread data changes.

---

## 16. FinTech Example

### Round-Tripping Detection

Money laundering sometimes moves funds in a circle: merchant A pays B, B pays C, C pays A, each payment slightly smaller, making the money look like legitimate revenue. In a directed graph where an edge means "paid", a round trip is a **cycle**.

<!-- diagram: diagrams/13-round-trip.mmd -->
```mermaid
flowchart TB
    A["Merchant A"] -->|"₹9.5 lakh"| B["Merchant B"]
    B -->|"₹9.3 lakh"| C["Merchant C"]
    C -->|"₹9.1 lakh"| A
    A --> F["DFS finds the back edge C → A<br/>flag for review"]
```

* Build the graph from a time window of transfers above a threshold, run three-color DFS from each unvisited merchant, and flag every back edge. It's O(V + E) for the window.
* Real systems add constraints DFS alone doesn't express: amounts, timing (each hop after the previous one) and minimum cycle value. A common pattern is DFS for candidate cycles, then rules to score them.
* This runs on servers over large graphs, so it uses iterative DFS and processes graphs in partitions.

### Linked Account Clusters

Accounts that share devices, cards or bank accounts are linked. Connected components (run DFS from each unvisited account) group them into clusters, so a risk decision on one account can consider the whole cluster. For constantly changing data, Union-Find maintains the same clusters incrementally ([Union-Find](../../02-data-structures/17-union-find/README.md)).

### SDK Module Dependencies

PayFlow's SDK initializes modules (network, crypto, device fingerprint, analytics) that depend on each other. A three-color DFS at build time or in a unit test fails the build if anyone introduces a circular dependency, long before a customer's app hangs during startup.

---

## 17. EdTech Example

| EduVerse situation | DFS technique |
| ------------------ | ------------- |
| Course download size | Post-order totals over the content tree |
| Breadcrumb to a lesson | Pre-order with backtracking |
| Curriculum prerequisites | Three-color cycle detection before publishing |
| Seating chart: groups of adjacent students | Connected components / flood fill |
| Nested discussion replies | Iterative pre-order flattening with a depth cap |

**Flood fill on a seating grid.** A classroom grid marks occupied seats as 1:

```
1 1 0 0 0
1 1 0 1 0
0 0 0 1 1
0 0 0 0 0
1 0 0 0 1
```

Running flood fill from each unvisited occupied seat finds **4 groups** of adjacent students, with sizes 4, 3, 1 and 1. Each seat is visited once, so the scan is O(rows × columns).

---

## 18. AI Example

### Chunking with the Outline Path

When EduVerse's AI tutor indexes course notes for retrieval, each chunk of text works better with its **context**: which unit, chapter and section it came from. A pre-order DFS over the document's heading outline carries a path stack down the tree, and attaches it to every chunk:

<!-- diagram: diagrams/14-outline-context.mmd -->
```mermaid
flowchart TB
    U["Unit 3: Plants"] --> P["Photosynthesis"]
    P --> L["Light reactions"]
    L --> C["Chunk text +<br/>'Unit 3 › Photosynthesis › Light reactions'"]
```

```kotlin
data class Section(val heading: String, val text: String, val children: List<Section> = emptyList())
data class Chunk(val context: String, val text: String)

fun chunksWithContext(root: Section): List<Chunk> {
    val out = mutableListOf<Chunk>()
    val stack = ArrayDeque<Pair<Section, List<String>>>()
    stack.addLast(root to listOf(root.heading))
    while (stack.isNotEmpty()) {
        val (section, path) = stack.removeLast()
        if (section.text.isNotBlank()) out += Chunk(path.joinToString(" › "), section.text)
        for (child in section.children.asReversed()) stack.addLast(child to path + child.heading)
    }
    return out
}
```

* Each stack entry carries the heading path to its section, so no global state is needed. `path + child.heading` creates a new short list per section, which is fine for outlines of a few hundred headings.
* A question about "light reactions" now retrieves a chunk whose context says it belongs to Photosynthesis in Unit 3, which helps both retrieval and the model's answer.

### Agent Tool Dependencies

An AI agent planning several tool calls ("fetch timetable" before "find free slot" before "book revision session") is building a dependency graph. Checking it for cycles with three-color DFS before execution prevents a plan that can never finish, and the DFS finish order gives an execution order ([Topological Sort](../09-topological-sort/README.md)).

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing an accessibility checker for app screens, you would walk the view or semantics tree depth-first and report interactive elements without labels. |
| **Stripe** | If designing an SDK with internal modules, you would fail the build when a three-color DFS finds a circular dependency between modules. |
| **Adyen** | If designing a risk system, you would group accounts linked by shared cards or devices into connected components before scoring them. |
| **PhonePe** | If designing round-tripping detection, you would look for cycles in a time-windowed transfer graph, then score candidate cycles by amounts and timing. |
| **Cashfree** | If designing a parser for partner webhooks with nested JSON, you would traverse iteratively with a depth cap so hostile payloads can't crash the service. |
| **Physics Wallah** | If designing course downloads, you would total sizes bottom-up over the content tree and show the result before the download starts. |
| **Teachmint** | If designing curriculum tools, you would reject prerequisite graphs containing cycles and show the teacher the exact cycle found. |

---

## 20. Architecture Insight

DFS is the default way to visit everything in a structure. The design decisions are about **depth, ownership and order**.

<!-- diagram: diagrams/15-dfs-vs-bfs.mmd -->
```mermaid
flowchart TB
    Q{"What do you need?"}
    Q -->|"any path, cycles, ordering,<br/>components, all leaves"| D["DFS"]
    Q -->|"fewest steps,<br/>nearest first"| B["BFS"]
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Recursion vs explicit stack | Recursion: shortest code, natural post-order | Explicit stack: safe for any depth |
| DFS vs BFS | DFS: any path, cycles, components, ordering | BFS: shortest paths, nearest first |
| Visited set vs none | Graphs and shared nodes need one | Trees don't |
| Main thread vs background | View trees must be walked on the main thread | Data trees should be walked off it |

<!-- diagram: diagrams/16-untrusted-depth.mmd -->
```mermaid
flowchart TB
    I["Server JSON · user replies · imported files"] --> D["Nesting depth chosen by the data"]
    D --> R["Recursive walk: crash on deep input"]
    D --> S["Explicit stack + depth cap:<br/>bounded and predictable"]
```

How experienced teams apply this:

* **Recursion only for depth you control** (view trees, your own content model). Anything from a server, a file or a user gets an explicit stack and a depth cap.
* **Always use a visited set for graphs**, keyed by identity for object graphs.
* **Three colors for directed cycle checks**, and report the actual cycle, not just "invalid".
* **Validate graphs where they're created**: dependency checks at build time, prerequisite checks when publishing content.

Experienced engineers ask:

> "How deep can this get — and who decides?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's discussion forum shows nested replies. The server returns each thread as a tree of comments. Most threads are a few levels deep, but nothing limits nesting: a long back-and-forth between two students produces a chain where each reply answers the previous one, hundreds or thousands of levels deep. The app flattens the tree into a list for display.

**Should the team:**

* **Option A** — Flatten with a recursive DFS?
* **Option B** — Flatten with an iterative DFS using an explicit stack (plus a cap on displayed indentation)?

<!-- diagram: diagrams/17-replies-decision.mmd -->
```mermaid
flowchart TB
    S["Flatten nested discussion replies<br/>depth unbounded"] --> D{"Traversal?"}
    D -->|"Option A"| A["Recursive DFS"]
    D -->|"Option B"| B["Iterative DFS<br/>explicit stack"]
    A --> AR["Short and clear<br/>overflows on deep threads"]
    B --> BR["A few more lines<br/>depth limited only by memory"]
```

**Discussion:** Option A is the most natural code, and it works for every thread the team tested. Its stack use is proportional to the thread's depth, which is chosen by students, not engineers. A recursive traversal of a chain-shaped tree overflowed at about 6,700 levels on a JVM thread with a 1 MB stack and about 4,400 levels in Node; React Native's JS thread and Android background threads have similarly limited stacks. One long argument in a comment thread would crash the app for everyone who opens it, and because the data is on the server, the crash would repeat on every launch.

Option B produces the same pre-order list with a few extra lines: push children in reverse, pop, emit. Its stack lives on the heap, so a 200,000-level chain flattened without trouble in the same tests. Capping the **indentation** (not the traversal) keeps deep threads readable without hiding replies.

Production teams choose **Option B** for any tree built from user or server data, and keep recursion for structures whose depth is bounded by the app itself. The rule: stack depth is a resource like memory, and data you don't control must not decide how much of it you use.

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

* DFS explores one branch as deep as possible before backtracking, using a stack: the call stack (recursion) or an explicit one.
* It visits every reachable node once in O(V + E) time; graphs need a visited set, trees don't.
* Pre-order work happens on entering a node (breadcrumbs, outlines); post-order work after its children (totals, finish order).
* Three colors detect cycles in directed graphs: an edge to a gray node is a back edge; black nodes are safe.
* Running DFS from every unvisited node finds connected components; on grids it's flood fill.
* Recursive DFS uses O(depth) stack: measured overflows near depth 6,700 (JVM, 1 MB stack) and 4,400 (Node); iterative DFS handled 200,000 levels.
* Use recursion only for depth you control; use explicit stacks and depth caps for server, file and user data.

**Next chapters:** [BFS](../08-bfs/README.md) · [Topological Sort](../09-topological-sort/README.md) · [Graph](../../02-data-structures/16-graph/README.md)

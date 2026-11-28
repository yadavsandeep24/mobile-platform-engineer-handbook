# Chapter 32 – BFS

> **Volume 3 – Algorithms**
>
> *"Explore everything one step away before anything two steps away, and the first time you arrive is the shortest way there."*

---

## 1. Introduction

EduVerse adds an indoor map for a large school campus. A new student at the entrance taps **Room 204**, and the app must show the **shortest walking route** through corridors, around walls and closed areas.

The floor plan is a grid of cells: walkable floor or wall. From any cell, a student can step up, down, left or right. The question is the fewest steps from the entrance to the room.

Depth-first search ([Chapter 31](../07-dfs/README.md)) would find **a** route, by charging down one corridor as far as it goes, but often a long, winding one. What we need is a search that explores outward evenly, like ripples on a pond:

* First, every cell **one** step from the entrance.
* Then every cell **two** steps away.
* Then three, and so on.

The first time a ripple reaches Room 204, it has taken the fewest possible steps, because every shorter distance was fully explored before it.

<!-- diagram: diagrams/01-ripples.mmd -->
```mermaid
flowchart TB
    S["Start: the gate"] --> R1["Ring 1 · cells 1 step away"]
    R1 --> R2["Ring 2 · cells 2 steps away"]
    R2 --> R3["… ring by ring …"]
    R3 --> G["First time the room is reached<br/>= shortest route"]
```

That's **breadth-first search (BFS)**. It uses a **queue** (first in, first out) so that nodes are processed in order of distance, and it finds shortest paths in any graph where every step costs the same.

BFS runs inside tools mobile engineers use every week. LeakCanary reports the shortest chain of references keeping a leaked `Activity` alive. Social apps compute "friends of friends". Games and maps find routes on grids. Recommendation features look for content within two hops. And AI systems expand knowledge graphs nearest-first.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how BFS uses a queue to visit nodes in order of distance from the start.
* Prove why BFS finds shortest paths in unweighted graphs.
* Implement BFS with distances and parent links, and rebuild the shortest path.
* Use multi-source BFS and depth-limited BFS.
* Know when BFS is wrong: weighted edges need Dijkstra's algorithm.
* Implement the queue correctly on each platform, including JavaScript's `shift()` trap.
* Analyse BFS as O(V + E) time and O(V) space, and reason about frontier size.

---

## 2. Why Was BFS Invented?

### The Problem: Fewest Steps

Many questions are about the **minimum number of steps**: the shortest route through a maze, the fewest network hops between two computers, the fewest moves to solve a puzzle, the fewest introductions between two people. DFS can find a path, but nothing about its order guarantees the path is short.

### Origins

BFS was discovered several times. Konrad Zuse described it in the 1940s in work on his Plankalkül programming language, which wasn't published until much later. Edward F. Moore published it in 1959 as a method for finding the shortest path out of a maze. C. Y. Lee independently developed it in 1961 for routing wires on circuit boards, where it's still known as **Lee's algorithm**: finding the shortest path for a wire around obstacles on a grid is exactly the campus-map problem.

### Why Earlier Approaches Failed

Trying every path and keeping the shortest is exponential: the number of paths in a grid explodes with its size. DFS explores in an arbitrary deep-first order, so the first path it finds can be arbitrarily long. BFS avoids both problems by processing nodes **strictly in order of distance**, which only needs a queue and a visited set, and it touches each node and edge once.

> **Clarification:** "Shortest" in BFS means **fewest edges**. If edges have different costs (a staircase takes longer than a corridor), you need a weighted algorithm such as Dijkstra's, covered briefly in [Section 4](#4-internal-working).

---

## 3. Problem Statement

> **Given a graph and a starting point, how do we find the fewest-step distance (and route) to every reachable node, or to a specific goal?**

### EduVerse

* Shortest walking route on the campus map.
* Every seat's distance to the nearest emergency exit.
* "You're 3 lessons away from Calculus": prerequisite distance.
* Study-group suggestions: classmates within two introductions.

### PayFlow

* Accounts within two hops of a device flagged for fraud (a review "blast radius").
* Fewest intermediaries to route a cross-border settlement.
* LeakCanary-style analysis of why a checkout screen leaks memory.
* Degrees of separation between a new merchant and known fraudulent ones.

### Engineering Challenge

| Application     | Graph | BFS question |
| --------------- | ----- | ------------ |
| Messaging App   | Contacts | Friends of friends (exactly two hops) |
| Video Streaming | "Related" links between titles | Titles within two hops of what you watched |
| FinTech App     | Accounts, devices, cards | Everything within k hops of a flagged entity |
| EdTech App      | Campus floor plan | Shortest walking route |
| AI Assistant    | Knowledge graph | Facts nearest to the question's entities, within a budget |

Engineers must decide:

* Do all steps cost the same? If not, BFS gives wrong answers.
* One start or many (multi-source)?
* All distances, or stop at the goal, or stop after k levels?
* How wide can the frontier get, and does it fit in memory?

---

## 4. Internal Working

### The BFS Loop

```
bfs(start):
    visited = {start}
    dist[start] = 0
    queue = [start]
    while queue not empty:
        u = queue.removeFirst()
        for v in neighbours(u):
            if v not in visited:
                visited.add(v)          // mark when ENQUEUED
                dist[v] = dist[u] + 1
                parent[v] = u
                queue.addLast(v)
```

<!-- diagram: diagrams/02-queue-loop.mmd -->
```mermaid
flowchart TB
    I["Mark start visited · enqueue it"] --> D["Dequeue the oldest node"]
    D --> N["For each neighbour not visited:<br/>mark it, record parent and distance, enqueue"]
    N --> Q{"Queue empty?"}
    Q -->|"no"| D
    Q -->|"yes"| E["Every reachable node has its distance"]
```

| Component | Role |
| --------- | ---- |
| Queue | Holds discovered nodes waiting to be expanded, oldest first |
| Visited set | Nodes already discovered; never enqueued again |
| `dist` | Fewest edges from the start to each node |
| `parent` | The node each one was discovered from: the shortest path tree |

### Why BFS Finds Shortest Paths

The queue holds nodes in order of distance. At any moment, it contains nodes from at most two consecutive levels: some at distance d at the front, followed by some at distance d + 1 at the back. A node discovered while expanding a level-d node gets distance d + 1, and it joins the back.

<!-- diagram: diagrams/03-levels.mmd -->
```mermaid
flowchart TB
    subgraph Q["Queue, front to back"]
        direction LR
        A["level d nodes"] --- B["level d + 1 nodes"]
    end
    Q --> R["Front nodes are never farther<br/>than back nodes"]
    R --> S["Nodes leave in order of distance"]
```

So every node at distance d is expanded before any node at distance d + 1. When a node is discovered for the first time, it's discovered from the earliest possible level. If a shorter route to it existed, the node on that route one step before it would have been at an earlier level, and would have been expanded, and discovered it, first.

<!-- diagram: diagrams/04-why-shortest.mmd -->
```mermaid
flowchart TB
    A["All nodes at distance d are dequeued<br/>before any at distance d + 1"]
    A --> B["A node first discovered from level d<br/>gets distance d + 1"]
    B --> C["A shorter route would have discovered it<br/>from an earlier level, which ran first"]
    C --> D["So the first discovery is a shortest path"]
```

### Mark Nodes When You Enqueue Them

It's tempting to mark a node visited when it's **dequeued**. But then a node can be enqueued several times, once from each neighbour that sees it before it's processed. On a 200 × 200 grid, marking on dequeue caused **79,601** enqueues instead of **40,000**, almost double the work and memory. Marking on enqueue keeps every node in the queue at most once.

<!-- diagram: diagrams/08-mark-on-enqueue.mmd -->
```mermaid
flowchart TB
    Q["When to mark visited?"]
    Q --> E["On enqueue<br/>200 × 200 grid: 40,000 enqueues"]
    Q --> D["On dequeue<br/>same grid: 79,601 enqueues"]
    D --> W["Duplicates waste time and memory"]
```

### Rebuilding the Path

`parent` links form a tree rooted at the start. To get the route to the goal, follow `parent` from the goal back to the start, then reverse the list.

### Variations

| Variation | Idea | Use |
| --------- | ---- | --- |
| **Early exit** | Stop when the goal is discovered | Route to one destination |
| **Multi-source BFS** | Enqueue many starts at distance 0 | Distance to the nearest exit, ATM or tutor |
| **Depth-limited BFS** | Stop expanding after level k | Friends of friends, k-hop review |
| **Level-by-level** | Process the queue one whole level at a time | Tree level order, "group by distance" output |
| **Bidirectional BFS** | Search from both ends, stop when they meet | Large graphs with a single known goal |

<!-- diagram: diagrams/09-multi-source.mmd -->
```mermaid
flowchart TB
    E["Enqueue every exit at distance 0"] --> B["Run one BFS"]
    B --> D["Each seat's distance =<br/>steps to its nearest exit"]
    D --> C["One O(V + E) pass<br/>instead of one BFS per exit"]
```

### When Steps Cost Different Amounts

BFS treats every edge as one step. If a staircase costs 30 seconds and a corridor cell 2 seconds, the fewest-steps route isn't the fastest one.

<!-- diagram: diagrams/10-weighted.mmd -->
```mermaid
flowchart TB
    Q{"Do all moves cost the same?"}
    Q -->|"yes"| B["BFS · O(V + E)"]
    Q -->|"costs 0 or 1"| Z["0-1 BFS with a deque"]
    Q -->|"different costs"| D["Dijkstra with a heap<br/>O((V + E) log V)"]
```

* **Dijkstra's algorithm** replaces the queue with a **priority queue** keyed by distance so far ([Priority Queue](../../02-data-structures/14-priority-queue/README.md), usually a binary [Heap](../../02-data-structures/13-heap/README.md); the [Graph](../../02-data-structures/16-graph/README.md) chapter walks through it), and works for any non-negative costs: O((V + E) log V).
* **0-1 BFS**: when every cost is 0 or 1, a deque gives Dijkstra's answer in O(V + E): push cost-0 neighbours to the front, cost-1 neighbours to the back.

### How BFS Proceeds

<!-- diagram: diagrams/05-sequence.mmd -->
```mermaid
sequenceDiagram
    participant Q as Queue
    participant V as Visited
    Q->>V: start A, distance 0
    Q->>V: dequeue A, enqueue B and C at 1
    Q->>V: dequeue B, enqueue D at 2
    Q->>V: dequeue C, D already seen
    Q->>V: dequeue D, enqueue E at 3
    Note over Q,V: E reached in 3 steps
```

---

## 5. Queue and Graph Representation

### The Queue Must Be O(1) at Both Ends

BFS removes from the front and adds to the back. That has to be O(1), or BFS stops being linear.

| Platform | Queue | Note |
| -------- | ----- | ---- |
| Kotlin / Android | `ArrayDeque` | Circular array: O(1) amortized at both ends ([Deque](../../02-data-structures/08-deque/README.md)) |
| Dart | `ListQueue` (`dart:collection`) | Circular buffer |
| Swift | Array plus a head index | No standard `Deque` (it's in `swift-collections`); `removeFirst()` on an `Array` is O(n) |
| JavaScript | Array plus a head index, or a typed array | `shift()` is O(n) in principle |

Measured in Node 24 on a 1,000 × 1,000 grid (1,000,000 cells): BFS with a typed-array queue and a head index took about **13 ms**, and with `Array.prototype.shift()` about **54 ms**. On a 200 × 200 grid they tied, because the frontier stayed small. The gap depends on how long the queue gets, so use a head index whenever the queue can grow large.

### Graph Representation

As with DFS, adjacency lists suit sparse graphs ([Graph](../../02-data-structures/16-graph/README.md#5-graph-representation) compares the representations), and grids are **implicit graphs**: neighbours are computed (up, down, left, right) rather than stored. For a grid, `dist` and `visited` can be flat arrays indexed by `row × columns + column`, which avoids hashing entirely.

### Frontier Memory

The queue holds the current **frontier**: the boundary between explored and unexplored nodes. On a wide graph (a social network, where each person has hundreds of friends), the frontier after two or three levels can include most of the graph. DFS has the opposite problem: deep, narrow graphs make its stack long.

<!-- diagram: diagrams/15-frontier.mmd -->
```mermaid
flowchart TB
    W["Wide, shallow graph"] --> B["BFS frontier can be huge"]
    D["Narrow, deep graph"] --> F["DFS stack can be huge"]
    B --> C["Choose by the shape<br/>and by what you need to find"]
    F --> C
```

### Runtime Caveats

| Runtime | Note |
| ------- | ---- |
| JVM / Android | `ArrayDeque<Int>` boxes; for big grids use an `IntArray` queue with head and tail indexes |
| Dart | `ListQueue<int>` is fine; `Int32List` for very large grids |
| Swift | `Array.removeFirst()` shifts every element: use a head index |
| JavaScript / Hermes | Typed arrays (`Int32Array`) for grid queues and distances |

---

## 6. Step-by-Step Execution

The floor plan from the introduction, 4 rows × 6 columns. `S` is the entrance at (0, 0), `R` is Room 204 at (3, 5), and `X` cells are walls. Steps go up, down, left or right.

<!-- diagram: diagrams/06-floor-plan.mmd -->
```mermaid
flowchart TB
    subgraph G["Floor plan · X is a wall"]
        direction TB
        r0["S . . X . ."]
        r1[". X . X . X"]
        r2[". X . . . ."]
        r3[". . . X X R"]
        r0 ~~~ r1 ~~~ r2 ~~~ r3
    end
    G --> A["BFS distance to R: 8 steps"]
```

```
row 0:  S . . X . .
row 1:  . X . X . X
row 2:  . X . . . .
row 3:  . . . X X R
```

Neighbours are checked in the order right, down, left, up.

**Step 1 (distance 0):** Enqueue S (0,0).

**Step 2 (distance 1):** Expand (0,0). Discover (0,1) and (1,0).

**Step 3 (distance 2):** Expand (0,1) → discover (0,2). Expand (1,0) → discover (2,0).

**Step 4 (distance 3):** (0,2) → discover (1,2). (2,0) → discover (3,0).

**Step 5 (distance 4):** (1,2) → (2,2). (3,0) → (3,1).

**Step 6 (distance 5):** (2,2) → (2,3). (3,1) → (3,2) (its other neighbour (2,1) is a wall).

**Step 7 (distance 6):** (2,3) → (2,4). (3,2) has nothing new.

**Step 8 (distance 7):** (2,4) → (2,5) and (1,4).

**Step 9 (distance 8):** (2,5) → discover **R (3,5)**. Stop: the goal is reached at distance **8**.

| Distance | Cells first reached |
| -------: | ------------------- |
| 0 | (0,0) |
| 1 | (0,1), (1,0) |
| 2 | (0,2), (2,0) |
| 3 | (1,2), (3,0) |
| 4 | (2,2), (3,1) |
| 5 | (2,3), (3,2) |
| 6 | (2,4) |
| 7 | (2,5), (1,4) |
| 8 | (3,5) = R (search stops here) |

**Rebuilding the route:** following parents from R gives (3,5) ← (2,5) ← (2,4) ← (2,3) ← (2,2) ← (1,2) ← (0,2) ← (0,1) ← (0,0). Reversed, that's the 8-step route from the entrance, through the gap in row 1, along row 2, and down into the room.

<!-- diagram: diagrams/07-path-rebuild.mmd -->
```mermaid
flowchart TB
    R["R (3,5)"] --> P1["(2,5)"]
    P1 --> P2["(2,4) · (2,3) · (2,2)"]
    P2 --> P3["(1,2) · (0,2) · (0,1)"]
    P3 --> S["S (0,0)"]
    S --> O["Reverse the list: the route from S to R"]
```

The left-hand corridor (down column 0 and along row 3) is a dead end at the wall in row 3: BFS explored it in parallel, but it never reaches R, so it doesn't affect the answer.

---

## 7. Time Complexity

| Structure | Time | Why |
| --------- | ---: | --- |
| Graph, adjacency list | O(V + E) | Each node enqueued and dequeued once; each edge examined once (twice if undirected) |
| Graph, adjacency matrix | O(V²) | Finding neighbours scans a full row |
| Grid R × C | O(R × C) | Each cell processed once, 4 neighbours each |
| Multi-source BFS | O(V + E) | One traversal, however many sources |
| Depth-limited BFS (k levels) | O(nodes and edges within k hops) | Stops expanding at level k |
| Dijkstra (weighted) | O((V + E) log V) | Priority-queue operations |

### Why O(V + E)

Marking on enqueue guarantees every node enters the queue once and leaves it once: O(V) queue operations. When a node leaves, its edges are examined once: O(E) in total. Nothing else grows with the graph.

### Measured

| Task | Time (Node 24, laptop) |
| ---- | ---: |
| BFS on a 70 × 70 grid (4,900 cells), all distances | ~27 µs |
| BFS on a 1,000 × 1,000 grid, typed-array queue | ~13 ms |
| Same, `Array.shift()` queue | ~54 ms |

At campus-map sizes, BFS is far below a frame's budget, which matters in the [Design Decision Lab](#21-design-decision-lab).

---

## 8. Space Complexity

| Part | Space | Notes |
| ---- | ----: | ----- |
| Visited / distance | O(V) | Flat arrays for grids, hash maps for general graphs |
| Parent links | O(V) | Only if the path is needed |
| Queue | O(width of the widest level), up to O(V) | Can be most of the graph for wide graphs |

Compared with DFS, BFS's worst case is a **wide** graph, where a single level holds most nodes; DFS's worst case is a **deep** one. Both are O(V) in the worst case. On mobile, BFS's queue is on the heap, so the risk is memory, not a stack overflow.

---

## 9. Advantages and Risks

**Advantages:**

* Finds shortest paths (fewest edges) in O(V + E).
* Natural level-by-level structure: distances, "within k hops", level order.
* Multi-source BFS solves nearest-facility problems in one pass.
* Iterative by nature: no recursion, no stack overflow.

**Risks:**

* **Wrong for weighted edges:** fewest steps isn't cheapest cost.
* **O(n) queue operations** (`shift()`, `removeFirst()` on arrays) silently make it quadratic.
* **Marking on dequeue** duplicates queue entries.
* **Frontier explosion** on wide graphs (social networks after 3 hops).
* **No visited set** on a graph with cycles means an infinite loop.
* **Main-thread work** on large graphs; very large searches belong in the background or on a server.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Shortest path (fewest edges) from [start] to [goal], or null if [goal] is unreachable. */
fun <T> shortestPath(start: T, goal: T, neighbours: (T) -> Iterable<T>): List<T>? {
    if (start == goal) return listOf(start)
    val parent = HashMap<T, T>()
    val visited = hashSetOf(start)
    val queue = ArrayDeque<T>().apply { addLast(start) }
    while (queue.isNotEmpty()) {
        val u = queue.removeFirst()
        for (v in neighbours(u)) {
            if (!visited.add(v)) continue               // mark on enqueue
            parent[v] = u
            if (v == goal) {                            // early exit: rebuild the route
                val path = mutableListOf(v)
                var x = v
                while (x != start) {
                    x = parent.getValue(x)
                    path += x
                }
                return path.asReversed()
            }
            queue.addLast(v)
        }
    }
    return null
}

data class Cell(val row: Int, val col: Int)

/** Up/down/left/right neighbours of a cell that aren't walls ('#'). */
fun floorPlan(rows: List<String>): (Cell) -> List<Cell> = { c ->
    listOf(Cell(c.row, c.col + 1), Cell(c.row + 1, c.col), Cell(c.row, c.col - 1), Cell(c.row - 1, c.col))
        .filter { it.row in rows.indices && it.col in rows[it.row].indices && rows[it.row][it.col] != '#' }
}

fun main() {
    val plan = listOf("S..#..", ".#.#.#", ".#....", "...##R")
    val route = shortestPath(Cell(0, 0), Cell(3, 5), floorPlan(plan))
    println("${route?.size?.minus(1)} steps: $route")   // 8 steps
}
```

What happens internally:

* `visited.add(v)` both checks and marks in one hash operation; returning `false` means the cell was already discovered, so it's skipped. Every cell enters the queue once.
* The early exit returns as soon as the goal is **discovered**, not when it's dequeued, which saves expanding the rest of its level. That's safe because the first discovery is already a shortest path.
* `ArrayDeque.removeFirst()` is O(1): it's a circular array, not an `ArrayList`. `Cell` is a data class, so equal coordinates hash equally, which is what a grid's visited set needs. For very large grids, `IntArray`s indexed by `row * cols + col` avoid both hashing and boxing.

---

## 11. Dart Example

Every seat in an exam hall needs its distance to the **nearest** exit, for evacuation planning. Running a BFS from each seat would be wasteful; **multi-source BFS** starts from all exits at once.

```dart
import 'dart:collection';

/// Distance from every cell to its nearest exit ('E'). Walls ('#') get -1.
List<List<int>> distanceToNearestExit(List<String> hall) {
  final rows = hall.length;
  final cols = hall.first.length;
  final dist = List.generate(rows, (_) => List.filled(cols, -1));
  final queue = ListQueue<(int, int)>();
  for (var r = 0; r < rows; r++) {
    for (var c = 0; c < cols; c++) {
      if (hall[r][c] == 'E') {
        dist[r][c] = 0;
        queue.add((r, c)); // every exit starts at distance 0
      }
    }
  }
  const moves = [(0, 1), (1, 0), (0, -1), (-1, 0)];
  while (queue.isNotEmpty) {
    final (r, c) = queue.removeFirst();
    for (final (dr, dc) in moves) {
      final nr = r + dr, nc = c + dc;
      if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) continue;
      if (hall[nr][nc] == '#' || dist[nr][nc] != -1) continue;
      dist[nr][nc] = dist[r][c] + 1;
      queue.add((nr, nc));
    }
  }
  return dist;
}

void main() {
  final d = distanceToNearestExit(['E....', '.....', '..#..', '.....', '....E']);
  for (final row in d) {
    print(row.map((x) => x < 0 ? '#' : '$x').join(' '));
  }
}
```

Output:

```
0 1 2 3 4
1 2 3 4 3
2 3 # 3 2
3 4 3 2 1
4 3 2 1 0
```

* Both exits enter the queue at distance 0, so the two "ripples" spread simultaneously, and each cell is claimed by whichever reaches it first, which is its nearest exit.
* `dist[nr][nc] != -1` doubles as the visited check, so no separate set is needed.
* Dart 3 records `(int, int)` hold coordinates without defining a class, and pattern matching (`final (r, c) = …`) unpacks them. `ListQueue.removeFirst()` is O(1).
* One pass, O(rows × columns), no matter how many exits there are.

---

## 12. Android Example

### How LeakCanary Explains a Leak

When LeakCanary detects that a destroyed `Activity` is still in memory, it dumps the heap and reports a **leak trace**: the chain of references from a garbage-collection root (such as a static field) to the retained object. It reports the **shortest** such chain, found with a breadth-first search over the heap's object graph, because a short chain is the easiest to read and usually points straight at the reference to remove.

<!-- diagram: diagrams/11-leakcanary.mmd -->
```mermaid
flowchart TB
    G["GC root · static field"] --> S["PaymentManager singleton"]
    S --> L["listeners list"]
    L --> A["CheckoutActivity · destroyed but retained"]
    A --> R["BFS from GC roots finds<br/>the shortest chain to fix"]
```

In this trace, a singleton `PaymentManager` (reachable from a static field) holds a `listeners` list that still contains the destroyed `CheckoutActivity`. The fix is to unregister the listener in `onDestroy`, or to scope the listener to the lifecycle. Knowing that the trace is a BFS shortest path explains why it shows one chain, even if several references keep the object alive: fix that one, re-run, and LeakCanary shows the next shortest chain if another remains.

### Related Lessons Within Two Hops

EduVerse suggests lessons related to the current one: directly linked lessons (one hop) and lessons linked to those (two hops), nearest first. A depth-limited BFS over the links stored in Room does it:

```kotlin
@Dao
interface LessonLinkDao {
    @Query("SELECT toId FROM lesson_link WHERE fromId = :id")
    suspend fun linkedFrom(id: Long): List<Long>
}

/** Lessons within [maxHops] links of [startId], nearest first, excluding the start. */
suspend fun relatedLessons(dao: LessonLinkDao, startId: Long, maxHops: Int = 2): List<Long> {
    val seen = hashSetOf(startId)
    val result = mutableListOf<Long>()
    var level = listOf(startId)
    repeat(maxHops) {
        val next = mutableListOf<Long>()
        for (id in level) {
            for (linked in dao.linkedFrom(id)) {
                if (seen.add(linked)) next += linked
            }
        }
        result += next
        level = next
    }
    return result
}
```

* Processing one **level** at a time (instead of a single queue) makes the depth limit trivial and keeps the output grouped nearest-first.
* Each `linkedFrom` call is a database query. Room runs `suspend` DAO queries on a background executor, so the main thread isn't blocked, but a two-hop search can issue many queries; for large graphs, load the adjacency once or query a whole level with `WHERE fromId IN (:ids)`.

---

## 13. Flutter Example

The campus map's route finder, as a `ChangeNotifier` that the map widget listens to:

```dart
import 'dart:collection';

import 'package:flutter/foundation.dart';

class CampusRouter extends ChangeNotifier {
  CampusRouter(this._plan);

  final List<String> _plan; // '#' = wall
  List<(int, int)> _route = const [];

  List<(int, int)> get route => _route;

  void routeTo((int, int) from, (int, int) to) {
    _route = _shortest(from, to);
    notifyListeners();
  }

  List<(int, int)> _shortest((int, int) from, (int, int) to) {
    final rows = _plan.length, cols = _plan.first.length;
    final parent = <(int, int), (int, int)>{};
    final seen = <(int, int)>{from};
    final queue = ListQueue<(int, int)>()..add(from);
    while (queue.isNotEmpty) {
      final cell = queue.removeFirst();
      if (cell == to) break;
      final (r, c) = cell;
      for (final next in [(r, c + 1), (r + 1, c), (r, c - 1), (r - 1, c)]) {
        final (nr, nc) = next;
        if (nr < 0 || nr >= rows || nc < 0 || nc >= cols || _plan[nr][nc] == '#') continue;
        if (seen.add(next)) {
          parent[next] = cell;
          queue.add(next);
        }
      }
    }
    if (from != to && !parent.containsKey(to)) return const []; // unreachable
    final path = <(int, int)>[to];
    while (path.last != from) {
      path.add(parent[path.last]!);
    }
    return path.reversed.toList();
  }
}
```

* Dart records have value equality and hashing built in, so `(2, 3) == (2, 3)` and records work directly as `Set` elements and `Map` keys.
* `Set.add` returns `true` only for new elements, so it checks and marks in one step.
* For a campus-sized grid this takes microseconds, so it runs synchronously on the UI isolate; `notifyListeners()` makes the map redraw the route once.
* The `!` in the rebuild loop is safe: every cell on the path except `from` has a parent, which the unreachable check guarantees.

---

## 14. iOS Example

EduVerse's referral feature shows how many introductions separate two students. Swift has no standard deque, so this queue is an array with a head index:

```swift
/// Fewest-edge distance from `start` to every reachable node.
func bfsDistances<Node: Hashable>(from start: Node, neighbours: (Node) -> [Node]) -> [Node: Int] {
    var dist: [Node: Int] = [start: 0]
    var queue: [Node] = [start]
    var head = 0                          // queue[head...] is the live part
    while head < queue.count {
        let u = queue[head]
        head += 1
        let du = dist[u, default: 0]
        for v in neighbours(u) where dist[v] == nil {
            dist[v] = du + 1              // mark on enqueue
            queue.append(v)
        }
    }
    return dist
}

let referrals: [String: [String]] = [
    "Asha": ["Ben", "Chen"], "Ben": ["Asha", "Dev"], "Chen": ["Asha", "Dev", "Esha"],
    "Dev": ["Ben", "Chen", "Farah"], "Esha": ["Chen"], "Farah": ["Dev"],
]
let degrees = bfsDistances(from: "Asha") { referrals[$0] ?? [] }
print(degrees.sorted { ($0.value, $0.key) < ($1.value, $1.key) })
// Asha 0, Ben 1, Chen 1, Dev 2, Esha 2, Farah 3
```

<!-- diagram: diagrams/12-degrees.mmd -->
```mermaid
flowchart TB
    A["Asha · 0"] --> B["Ben · 1"]
    A --> C["Chen · 1"]
    B --> D["Dev · 2"]
    C --> E["Esha · 2"]
    D --> F["Farah · 3"]
```

* `queue.removeFirst()` on a Swift `Array` would shift every remaining element: O(n) per dequeue and O(n²) overall. Advancing `head` is O(1); the consumed prefix stays in memory until the function returns, which is fine for a search of this size. (For long-running queues, the `Deque` type from Apple's `swift-collections` package is the standard choice.)
* `dist` doubles as the visited set: `dist[v] == nil` means "not discovered yet".
* The generic `Node: Hashable` works with `String`, `Int` or any custom ID type. `Node` values are copied into the dictionary and array; for `String` that's cheap, because strings share their storage until mutated.

---

## 15. React Native Example

"What can I study next?" shows lessons whose prerequisites are within a few steps of what the student has finished. A depth-limited BFS over prerequisite links, memoized per student:

```ts
import { useMemo } from 'react';

export type Graph = ReadonlyMap<string, readonly string[]>;

/** Nodes within `maxHops` of any start node, with their distance. Multi-source, depth-limited. */
export function withinHops(starts: readonly string[], graph: Graph, maxHops: number): Map<string, number> {
  const dist = new Map<string, number>();
  const queue: string[] = [];
  for (const s of starts) {
    if (!dist.has(s)) {
      dist.set(s, 0);
      queue.push(s);
    }
  }
  let head = 0; // a head index instead of queue.shift(), which is O(n)
  while (head < queue.length) {
    const u = queue[head++];
    const du = dist.get(u) ?? 0;
    if (du === maxHops) continue; // don't expand past the limit
    for (const v of graph.get(u) ?? []) {
      if (!dist.has(v)) {
        dist.set(v, du + 1);
        queue.push(v);
      }
    }
  }
  return dist;
}

export function useNextLessons(completed: readonly string[], unlocks: Graph): string[] {
  return useMemo(() => {
    const d = withinHops(completed, unlocks, 1);
    return [...d].filter(([, hops]) => hops === 1).map(([id]) => id);
  }, [completed, unlocks]);
}
```

* Starting from every completed lesson at distance 0 is multi-source BFS; `maxHops = 1` returns exactly the lessons one unlock away.
* Measured in Node, a million-cell BFS ran about 4× slower with `shift()` than with a head index, and the gap grows with queue length. Hermes and V8 differ in details, so the head index is the safe default.
* The search lives entirely in the JS heap. `useMemo` reruns it only when the completed list or the graph changes.

---

## 16. FinTech Example

### Blast Radius

When a device is flagged as compromised, PayFlow's risk team reviews connected entities nearest-first: accounts that used the device (one hop), cards those accounts used (two hops), and so on. A depth-limited BFS over the entity graph (accounts, devices, cards as nodes; "used" as edges) produces the review list, ordered by distance, and stops at the hop limit so the list stays focused.

<!-- diagram: diagrams/13-blast-radius.mmd -->
```mermaid
flowchart TB
    Dv["Flagged device"] --> A1["Account 1 · hop 1"]
    Dv --> A2["Account 2 · hop 1"]
    A1 --> C1["Card X · hop 2"]
    C1 --> A3["Account 3 · hop 3: outside the limit"]
```

* Without the depth limit, BFS on a large, well-connected graph can reach much of it within a few hops; the limit bounds both the work and the size of the review queue.
* Shared infrastructure (a public Wi-Fi IP, a popular device model) creates "hub" nodes connected to huge numbers of accounts. Production systems exclude or down-weight such hubs before expanding, or the frontier explodes.

### Fewest Intermediaries

A cross-border settlement may pass through correspondent banks. "Which route has the fewest intermediaries?" is BFS on the bank network. "Which route is cheapest?" is not: once fees differ per hop, it's Dijkstra's algorithm on fees ([Section 4](#4-internal-working)). Mixing the two up quietly overpays on every settlement.

---

## 17. EdTech Example

| EduVerse situation | BFS variant |
| ------------------ | ----------- |
| Campus walking route | Grid BFS with early exit and parent links |
| Distance from every seat to the nearest exit | Multi-source BFS |
| "You're 3 lessons from Calculus" | BFS distance over prerequisite links |
| Study partners: classmates of classmates | Depth-limited BFS, exactly two hops |
| Route avoiding stairs for a wheelchair user | Weighted or filtered graph: remove stair edges, or Dijkstra with costs |

The last row is a reminder that the **graph**, not just the algorithm, encodes requirements. For an accessible route, remove the stair edges (BFS still works) or give them a high cost (Dijkstra).

---

## 18. AI Example

### Expanding a Knowledge Graph

EduVerse's AI tutor keeps a small knowledge graph of concepts ("photosynthesis" → "chlorophyll", "light reactions" → "ATP"). To answer a question, it finds the concepts mentioned and gathers related facts to put in the prompt. A depth-limited BFS collects them **nearest-first**, so the most relevant facts are added before the token budget runs out:

<!-- diagram: diagrams/14-graph-rag.mmd -->
```mermaid
flowchart TB
    Q["Question mentions 'photosynthesis'"] --> L0["Hop 0: photosynthesis"]
    L0 --> L1["Hop 1: chlorophyll · light reactions"]
    L1 --> L2["Hop 2: thylakoid · ATP"]
    L2 --> S["Stop at the token budget<br/>nearest facts first"]
```

```kotlin
data class Fact(val concept: String, val text: String, val tokens: Int)

fun gatherFacts(seeds: List<String>, edges: Map<String, List<String>>, facts: Map<String, Fact>, budget: Int): List<Fact> {
    val seen = seeds.toHashSet()
    val queue = ArrayDeque(seeds)
    val picked = mutableListOf<Fact>()
    var used = 0
    while (queue.isNotEmpty()) {
        val concept = queue.removeFirst()
        val fact = facts[concept]
        if (fact != null && used + fact.tokens <= budget) {
            picked += fact
            used += fact.tokens
        }
        if (used >= budget) break                    // the prompt is full
        for (next in edges[concept].orEmpty()) if (seen.add(next)) queue.addLast(next)
    }
    return picked
}
```

* BFS order means a fact two hops away is only included if everything one hop away has already been considered. That's a simple, explainable relevance rule.
* The token budget acts as the depth limit: the search stops as soon as the prompt is full.
* Production systems usually combine graph distance with other signals (embedding similarity, edge types) to rank facts, but nearest-first expansion is the backbone.

### Crawling Documentation

Ingesting a help site for retrieval uses BFS over links from the start page, limited by link depth: the most prominent pages (near the start page) are fetched first, and a crash or rate limit midway still leaves the important pages indexed.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing indoor navigation for large buildings, you would run BFS on the walkable grid for step-count routes and switch to Dijkstra when stairs and lifts have different costs. |
| **Stripe** | If designing risk review for a compromised device, you would list linked accounts and cards nearest-first with a depth-limited BFS that skips hub nodes. |
| **Razorpay** | If designing settlement routing, you would distinguish "fewest intermediaries" (BFS) from "lowest total fee" (Dijkstra) so the cheaper route isn't missed. |
| **PhonePe** | If designing contact-based features such as "friends who use this app", you would bound searches to two hops to keep the frontier small. |
| **Paytm** | If designing a memory-leak triage process, you would rely on shortest reference paths from GC roots, as heap analyzers like LeakCanary report, to find the reference to fix first. |
| **Physics Wallah** | If designing exam-hall evacuation planning, you would compute every seat's distance to the nearest exit with one multi-source BFS. |
| **Teachmint** | If designing "what to study next", you would list lessons one unlock away from completed ones using multi-source BFS over prerequisite links. |

---

## 20. Architecture Insight

BFS is the answer whenever the question contains "nearest", "fewest" or "within k". The architecture work is in bounding it.

<!-- diagram: diagrams/16-depth-limit.mmd -->
```mermaid
flowchart TB
    S["Need: items within k hops"] --> L["Process level by level"]
    L --> Q{"Level = k?"}
    Q -->|"no"| L
    Q -->|"yes"| Stop["Stop expanding<br/>work bounded by the k-hop neighbourhood"]
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| BFS vs DFS | BFS: shortest paths, nearest first, wide frontier | DFS: any path, cycles, ordering, deep stack |
| BFS vs Dijkstra | BFS: equal costs, O(V + E) | Dijkstra: real costs, O((V + E) log V) |
| On demand vs precomputed | Run BFS per query | Precompute distances (memory grows as V² for all pairs) |
| Unbounded vs limited | Explore everything reachable | Depth or budget limit; skip hub nodes |

How experienced teams apply this:

* **Ask whether edges really cost the same** before choosing BFS. If they don't, BFS is silently wrong.
* **Bound every BFS over large or user-driven graphs**: depth limits, budgets, hub exclusion.
* **Use O(1) queues** and flat arrays for grids; review any `shift()` or `removeFirst()` on arrays.
* **Precompute only what's queried often and small**: distances to a few landmarks, not all pairs.

Experienced engineers ask:

> "Does every step cost the same — and how far out do we actually need to look?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's campus map covers a building whose floor plan has about 4,900 walkable cells (a 70 × 70 grid). Students request routes between arbitrary points, a few times per session. The map ships inside the app and must work offline on mid-range phones.

**Should the team:**

* **Option A** — Run BFS for each route request?
* **Option B** — Precompute the distance between every pair of cells at build time and ship the table, so each request is a lookup?

<!-- diagram: diagrams/17-routing-decision.mmd -->
```mermaid
flowchart TB
    S["Route between any two points<br/>4,900 walkable cells"] --> D{"Approach?"}
    D -->|"Option A"| A["BFS per request"]
    D -->|"Option B"| B["Precompute all-pairs distances"]
    A --> AR["~27 µs per route measured<br/>no extra storage"]
    B --> BR["O(1) lookups<br/>~46–92 MB table"]
```

**Discussion:** Option B makes each request O(1), and computing the table isn't the problem: 4,900 BFS runs took about 0.13 seconds in a Node test. The problem is its size. All pairs means 4,900 × 4,900 = 24 million distances: about **46 MB** even as 16-bit integers, or **92 MB** as 32-bit. That's added to the app download and to memory, for a feature used a few times per session. A second building doubles it, and any change to the floor plan means regenerating and re-shipping the table.

Option A measured about **27 µs** per BFS on the same grid: roughly 600 routes per frame's worth of time on a laptop, and still comfortably fast on a phone that's several times slower. It needs only the floor plan itself (a few kilobytes) and works unchanged when the plan is edited.

Production teams choose **Option A**. Precomputation earns its place when queries are extremely frequent or the graph is enormous, and even then teams precompute something smaller, such as distances to a few landmarks (lifts, exits) or a coarse graph of corridors and rooms. The lesson: an O(V + E) search that takes microseconds doesn't need to become an O(1) lookup that costs tens of megabytes.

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

* BFS explores level by level with a queue, so nodes are processed in order of distance from the start.
* The first time BFS discovers a node is along a shortest path (fewest edges); parent links rebuild the route.
* Mark nodes when enqueued: marking on dequeue nearly doubled queue entries (79,601 vs 40,000 on a 200 × 200 grid).
* Multi-source BFS gives distance to the nearest of many sources in one pass; depth-limited BFS answers "within k hops".
* BFS is wrong for weighted edges: use Dijkstra (priority queue) or 0-1 BFS (deque).
* O(V + E) time, O(V) space; the queue must be O(1) at both ends (`ArrayDeque`, `ListQueue`, a head index; not `shift()`).
* Measured: ~27 µs per BFS on a 4,900-cell grid, so on-demand search beat a 46–92 MB precomputed table.

**Next chapters:** [Topological Sort](../09-topological-sort/README.md) · [DFS](../07-dfs/README.md) · [Graph](../../02-data-structures/16-graph/README.md) · [Queue](../../02-data-structures/07-queue/README.md)

# Chapter 23 – Graph

> **Volume 2 – Data Structures**
>
> *"When everything connects to everything, model the connections."*

---

## 1. Introduction

A student opens EduVerse and taps "Differential Equations". The app must answer: **What do I need to finish first?** Differential Equations requires Calculus II, which requires Calculus I, which requires Algebra and Trigonometry.

None of the structures so far fits this naturally. A list has one order; a tree has one parent per node. But a course can have **several** prerequisites, and a course can unlock **several** others. The data is a network of relationships.

That network is a **graph**: a set of **vertices** (courses) connected by **edges** (prerequisite relationships). Graphs model anything defined by connections — screens and navigation actions, accounts that share devices, cities and roads, people and friendships, modules and dependencies, tokens and attention, entities in a knowledge graph.

This chapter covers how to **represent** graphs in memory and the core operations on them: breadth-first and depth-first traversal, cycle detection, and shortest paths with Dijkstra's algorithm. Volume 3 goes deeper into [DFS](../../03-algorithms/07-dfs/README.md), [BFS](../../03-algorithms/08-bfs/README.md), and [topological sort](../../03-algorithms/09-topological-sort/README.md).

<!-- diagram: diagrams/01-prerequisites.mmd -->
```mermaid
flowchart TB
    Alg["Algebra"] --> Calc1["Calculus I"]
    Trig["Trigonometry"] --> Calc1
    Calc1 --> Calc2["Calculus II"]
    Calc1 --> Phys["Physics I"]
    Calc2 --> DE["Differential<br/>Equations"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Define vertices, edges, directed and undirected graphs, weights, degree, paths, cycles, and components.
* Represent graphs with adjacency lists, adjacency matrices, and edge lists, and choose between them.
* Traverse graphs with BFS and DFS in O(V + E).
* Detect cycles in directed graphs, such as circular prerequisites or dependencies.
* Find shortest weighted paths with Dijkstra's algorithm and a priority queue.
* Recognize graphs in navigation, dependency injection, fraud detection, and AI systems.

---

## 2. Why Was the Graph Invented?

### The Problem: Königsberg's Bridges

In 1736, the city of Königsberg had seven bridges linking two islands and the river banks. Residents wondered whether they could walk through the city crossing every bridge exactly once. Leonhard Euler showed it was impossible — and, to prove it, threw away the map and kept only **land masses** (vertices) and **bridges** (edges). That abstraction founded **graph theory**.

### The Idea: Only Connections Matter

Many problems don't depend on positions or shapes, only on **what connects to what**. Once a problem is a graph, decades of algorithms apply: shortest paths (Dijkstra, 1959), traversal (BFS, DFS), ordering (topological sort), connectivity ([union-find](../17-union-find/README.md)), and more.

### Trees and Lists Are Graphs Too

A [linked list](../03-linked-list/README.md) is a graph where every vertex has at most one outgoing edge. A tree is a connected graph with no cycles. A graph removes those restrictions: any vertex can connect to any number of others, and cycles are allowed.

> **Clarification:** A "graph" here is a network of vertices and edges, not a chart or plot.

---

## 3. Problem Statement

> **How can a program store a network of relationships and answer questions about reachability, order, cycles, connected groups, and shortest paths efficiently?**

### EduVerse

Course prerequisites (what's needed before a course, in what order); study-buddy suggestions (friends of friends); walking routes between campus buildings.

### PayFlow

Accounts linked by shared devices, cards, or phone numbers (fraud rings); money flowing in cycles (round-tripping); routing a payment through gateways or currency conversions at the lowest cost.

### Engineering Challenge

| Application     | Vertices | Edges | Question |
| --------------- | -------- | ----- | -------- |
| Messaging App | Users | Contacts | People you may know (distance 2) |
| Video Streaming | Videos | "Watched next" | Recommendations by co-viewing |
| FinTech App | Accounts | Shared devices/cards | Fraud rings (components) |
| EdTech App | Courses | Prerequisites | Valid order; circular requirements |
| AI Assistant | Agent steps | Dependencies | Which steps can run now? |

Engineers must decide:

* Directed or undirected? Weighted or unweighted?
* Sparse or dense — which representation fits?
* Does the whole graph fit on the device, or is it queried from a server?
* Can it contain cycles, and must they be detected?

---

## 4. Internal Working

### Vocabulary

| Term | Meaning |
| ---- | ------- |
| Vertex (node) | An entity: a course, an account, a screen |
| Edge | A connection between two vertices |
| Directed edge | One-way: Algebra → Calculus |
| Undirected edge | Two-way: buddies |
| Weight | A number on an edge: minutes, cost, fee |
| Degree | Number of edges at a vertex (in-degree / out-degree when directed) |
| Path | Sequence of vertices joined by edges |
| Cycle | Path that returns to its start |
| Connected component | Maximal group of mutually reachable vertices (undirected) |
| DAG | Directed acyclic graph — directed, with no cycles |

<!-- diagram: diagrams/02-kinds.mmd -->
```mermaid
flowchart TB
    subgraph U["Undirected · study buddies"]
        u1["Asha"] --- u2["Ravi"]
        u2 --- u3["Meera"]
    end
    subgraph D["Directed · prerequisites"]
        d1["Algebra"] --> d2["Calculus"]
    end
    subgraph W["Weighted · walking minutes"]
        w1["Library"] ---|"4"| w2["Lab"]
    end
    U ~~~ D ~~~ W
```

### Representation 1: Adjacency List

Each vertex keeps a list of its neighbors (with weights if needed). Memory is O(V + E), and iterating a vertex's neighbors costs O(degree). This is the default for real-world graphs, which are almost always **sparse** — each vertex connects to a tiny fraction of the others.

<!-- diagram: diagrams/03-adjacency-list.mmd -->
```mermaid
flowchart TB
    subgraph L["adjacency list"]
        direction TB
        a["A → B(4), C(1)"] ~~~ b["B → A(4), C(2), D(1)"]
        b ~~~ c["C → A(1), B(2), D(5)"]
        c ~~~ d["D → B(1), C(5), E(3)"]
        d ~~~ e["E → D(3)"]
    end
    L --> M["memory O(V + E)<br/>neighbors of v: O(deg v)"]
```

### Representation 2: Adjacency Matrix

A V × V grid where cell [u][v] holds the edge weight (or 1/0). Checking whether an edge exists is O(1), but memory is O(V²) whatever the number of edges, and listing a vertex's neighbors scans a whole row: O(V). It suits small or **dense** graphs.

<!-- diagram: diagrams/04-adjacency-matrix.mmd -->
```mermaid
flowchart TB
    subgraph G["matrix · rows = from, columns = to"]
        direction TB
        h["·  A  B  C  D  E"]
        r1["A  0  4  1  0  0"]
        r2["B  4  0  2  1  0"]
        r3["C  1  2  0  5  0"]
    end
    G --> M["edge check O(1)<br/>memory O(V²)"]
```

### Representation 3: Edge List

A plain list of (u, v, weight) entries. Compact and easy to sort — Kruskal's minimum spanning tree algorithm sorts edges by weight — but finding a vertex's neighbors requires scanning every edge.

<!-- diagram: diagrams/05-edge-list.mmd -->
```mermaid
flowchart TB
    E["(A, B, 4) · (A, C, 1) · (B, C, 2)<br/>(B, D, 1) · (C, D, 5) · (D, E, 3)"] --> U1["sort by weight → Kruskal"]
    E --> U2["neighbors of v → scan all · O(E)"]
```

### Traversal: BFS and DFS

* **Breadth-first search** uses a [queue](../07-queue/README.md): visit the start, then all vertices one edge away, then two, and so on. It finds shortest paths by **number of edges**.
* **Depth-first search** uses a [stack](../06-stack/README.md) (or recursion): follow one path as deep as possible, then backtrack. It's the basis for cycle detection, topological sorting, and finding components.

Both mark vertices as **visited** so that cycles don't cause infinite loops, and both run in O(V + E).

<!-- diagram: diagrams/06-bfs.mmd -->
```mermaid
flowchart TB
    S["start: Algebra"] --> L1["distance 1: Calculus I"]
    L1 --> L2["distance 2: Calculus II · Physics I"]
    L2 --> L3["distance 3: Differential Equations"]
    Q["queue drives the order"] ~~~ S
```

<!-- diagram: diagrams/07-dfs.mmd -->
```mermaid
flowchart TB
    A["visit Algebra"] --> B["go deep: Calculus I"]
    B --> C["go deep: Calculus II"]
    C --> D["go deep: Differential Equations<br/>dead end"]
    D --> Back["backtrack to Calculus I"]
    Back --> P["visit Physics I"]
```

### Cycle Detection in Directed Graphs

Color vertices during DFS: **white** (unvisited), **gray** (on the current path), **black** (finished). An edge to a **gray** vertex means the path has looped back on itself — a cycle. Circular prerequisites (A requires B, B requires A) can never be satisfied, so EduVerse rejects them when a teacher edits a course.

<!-- diagram: diagrams/08-cycle-colors.mmd -->
```mermaid
flowchart TB
    W["white · unvisited"] --> G["gray · on current path"]
    G --> B["black · finished"]
    G --> X{"edge to a gray vertex?"}
    X -->|"yes"| C["cycle · prerequisites<br/>can never be satisfied"]
    X -->|"no"| OK["continue"]
```

### Weighted Shortest Paths: Dijkstra's Algorithm

BFS counts edges; when edges have weights (minutes, fees), the fewest edges isn't necessarily the cheapest route. **Dijkstra's algorithm** repeatedly settles the unsettled vertex with the smallest known distance — taken from a min-heap [priority queue](../14-priority-queue/README.md) — and **relaxes** its edges: if going through it gives a neighbor a shorter distance, update the neighbor. It requires non-negative weights.

<!-- diagram: diagrams/09-dijkstra-graph.mmd -->
```mermaid
flowchart TB
    A["A · Gate"] ---|"4"| B["B · Library"]
    A ---|"1"| C["C · Canteen"]
    C ---|"2"| B
    B ---|"1"| D["D · Lab"]
    C ---|"5"| D
    D ---|"3"| E["E · Hostel"]
```

---

## 5. Graph Representation

### In Code

```kotlin
data class Edge(val to: Int, val weight: Int)

class Graph(val vertexCount: Int) {
    val adj: Array<MutableList<Edge>> = Array(vertexCount) { mutableListOf() }

    fun addUndirected(u: Int, v: Int, w: Int = 1) {
        adj[u] += Edge(v, w)
        adj[v] += Edge(u, w)
    }
}
```

Mapping domain IDs (course codes, account IDs) to dense integers 0…V − 1 lets the graph use arrays instead of hash maps — faster and smaller.

### Compact Form: Compressed Sparse Row (CSR)

For large, static graphs, store all neighbor lists back-to-back in one integer array, with an `offsets` array marking where each vertex's neighbors start. Two primitive arrays replace millions of list and edge objects — ideal for shipping a graph with an app or memory-mapping it.

<!-- diagram: diagrams/11-csr.mmd -->
```mermaid
flowchart TB
    O["offsets: 0 · 2 · 5 · 8 · 11 · 12"] --> N["neighbors: B C · A C D · A B D · B C E · D"]
    N --> Q["neighbors of v =<br/>neighbors[offsets[v] ..< offsets[v+1]]"]
    Q --> M["two int arrays<br/>no node objects"]
```

### Choosing a Representation

| Need | Adjacency list | Adjacency matrix | Edge list | CSR |
| ---- | -------------- | ---------------- | --------- | --- |
| Memory | O(V + E) | O(V²) | O(E) | O(V + E), smallest |
| Edge (u, v) exists? | O(deg u) | O(1) | O(E) | O(deg u) or O(log deg) if sorted |
| Neighbors of u | O(deg u) | O(V) | O(E) | O(deg u) |
| Add edge | O(1) | O(1) | O(1) | Rebuild |
| Best for | Most graphs | Small, dense graphs | Sorting edges | Large static graphs |

---

## 6. Step-by-Step Execution

Dijkstra on the campus map: walking minutes between the Gate (A), Library (B), Canteen (C), Lab (D), and Hostel (E). Start at A.

<!-- diagram: diagrams/10-dijkstra-trace.mmd -->
```mermaid
flowchart TB
    S1["settle A · 0 → B 4, C 1"] --> S2["settle C · 1 → B 3, D 6"]
    S2 --> S3["settle B · 3 → D 4"]
    S3 --> S4["skip stale B 4"]
    S4 --> S5["settle D · 4 → E 7"]
    S5 --> S6["skip stale D 6 · settle E · 7"]
    S6 --> R["path A → C → B → D → E = 7"]
```

**Step 1:** Distances: A = 0, everything else ∞. The heap holds (0, A).

**Step 2:** Pop (0, A) and settle A. Relax its edges: B = 4 (via A), C = 1 (via A). Heap: (1, C), (4, B).

**Step 3:** Pop (1, C) and settle C. Relax: B via C = 1 + 2 = 3 < 4 → update B = 3; D via C = 1 + 5 = 6. Heap: (3, B), (4, B), (6, D).

**Step 4:** Pop (3, B) and settle B. Relax: D via B = 3 + 1 = 4 < 6 → update D = 4. Heap: (4, B), (4, D), (6, D).

**Step 5:** Pop (4, B). B is already settled — this entry is **stale** (lazy deletion), so skip it.

**Step 6:** Pop (4, D) and settle D. Relax: E = 4 + 3 = 7.

**Step 7:** Pop (6, D) — stale, skip. Pop (7, E) and settle E.

**Step 8:** Final distances: A 0, C 1, B 3, D 4, E 7. Following the recorded predecessors back from E gives the route **A → C → B → D → E** (7 minutes). The direct-looking route A → B → D → E costs 4 + 1 + 3 = 8.

---

## 7. Time Complexity

| Operation | Adjacency list | Adjacency matrix |
| --------- | -------------: | ---------------: |
| BFS / DFS | O(V + E) | O(V²) |
| Edge check (u, v) | O(deg u) | O(1) |
| Neighbors of u | O(deg u) | O(V) |
| Cycle detection (DFS) | O(V + E) | O(V²) |
| Topological sort | O(V + E) | O(V²) |
| Dijkstra with binary heap | O((V + E) log V) | O(V²) (simple array version) |
| Connected components | O(V + E) | O(V²) |

### Why BFS and DFS Are O(V + E)

Each vertex is marked visited and processed once (O(V)), and each edge is examined once from each endpoint in an undirected graph, or once in a directed graph (O(E)). With a matrix, finding each vertex's neighbors scans V cells, so the total becomes O(V²).

### Why Dijkstra Is O((V + E) log V)

Every edge relaxation may push an entry onto the heap (O(E) pushes, each O(log V) — with lazy deletion the heap can hold up to E entries, and log E ≤ 2 log V), and every vertex is popped and settled once. Dijkstra fails with **negative** edge weights; Bellman–Ford handles them in O(V × E) and detects negative cycles (currency arbitrage).

---

## 8. Space Complexity

| Representation | Memory |
| -------------- | ------ |
| Adjacency list | O(V + E) — list objects and edge objects on the JVM |
| Adjacency matrix | O(V²) — 1,000 vertices = 1 million cells |
| Edge list | O(E) |
| CSR | O(V + E) — two primitive arrays |
| BFS / DFS working memory | O(V) — visited set and queue/stack |

### Sparse Graphs Are the Norm

A social graph of 100,000 students, each with about 50 buddies, has about 5 million adjacency entries — roughly 20 MB as primitive `Int` arrays. A matrix would need 10¹⁰ cells: about 1.25 GB even at one bit per cell ([Design Decision Lab](#21-design-decision-lab)).

---

## 9. Advantages and Risks

**Advantages:**

* Model any relationship network directly.
* A large toolbox of linear-time algorithms: traversal, components, ordering, cycles.
* Shortest paths, flows, and matching for routing and assignment problems.

**Risks:**

* **Wrong representation** — matrices for sparse graphs waste memory quadratically.
* **Missing visited checks** — infinite loops on cycles.
* **Deep recursion** — recursive DFS on long paths overflows the call stack ([Chapter 3](../../01-computer-science-foundations/03-stack-vs-heap/README.md)).
* **Negative weights** — Dijkstra returns wrong answers.
* **Graphs too large for the device** — query a server instead of downloading the network.
* **Hidden cycles** — circular dependencies in modules, DI graphs, or prerequisites.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Shortest prerequisite chain (fewest courses) from [start] to [target], via BFS. */
fun prerequisitePath(
    unlocks: Map<String, List<String>>,    // course → courses it unlocks
    start: String,
    target: String,
): List<String>? {
    val previous = HashMap<String, String>()
    val visited = hashSetOf(start)
    val queue = ArrayDeque(listOf(start))

    while (queue.isNotEmpty()) {
        val course = queue.removeFirst()
        if (course == target) {
            return generateSequence(target) { previous[it] }.toList().reversed()
        }
        for (next in unlocks[course].orEmpty()) {
            if (visited.add(next)) {            // mark when enqueued, not when dequeued
                previous[next] = course
                queue.addLast(next)
            }
        }
    }
    return null                                 // unreachable
}

fun main() {
    val unlocks = mapOf(
        "Algebra" to listOf("Calculus I"),
        "Trigonometry" to listOf("Calculus I"),
        "Calculus I" to listOf("Calculus II", "Physics I"),
        "Calculus II" to listOf("Differential Equations"),
    )
    println(prerequisitePath(unlocks, "Algebra", "Differential Equations"))
    // [Algebra, Calculus I, Calculus II, Differential Equations]
}
```

What happens internally:

* `ArrayDeque` is the BFS queue; `visited` prevents revisiting through cycles or shared paths.
* Marking vertices when they're **enqueued** keeps each vertex in the queue at most once.
* `previous` records how each vertex was reached; walking it backwards reconstructs the path.

---

## 11. Dart Example

```dart
enum Mark { white, gray, black }

/// Returns a cycle in the prerequisite graph if one exists, otherwise null.
List<String>? findCycle(Map<String, List<String>> requires) {
  final mark = <String, Mark>{};
  final path = <String>[];

  List<String>? dfs(String course) {
    mark[course] = Mark.gray;
    path.add(course);
    for (final pre in requires[course] ?? const <String>[]) {
      final m = mark[pre] ?? Mark.white;
      if (m == Mark.gray) return [...path.sublist(path.indexOf(pre)), pre];   // back edge
      if (m == Mark.white) {
        final cycle = dfs(pre);
        if (cycle != null) return cycle;
      }
    }
    path.removeLast();
    mark[course] = Mark.black;
    return null;
  }

  for (final course in requires.keys) {
    if ((mark[course] ?? Mark.white) == Mark.white) {
      final cycle = dfs(course);
      if (cycle != null) return cycle;
    }
  }
  return null;
}

void main() {
  print(findCycle({'A': ['B'], 'B': ['C'], 'C': ['A']}));   // [A, B, C, A]
  print(findCycle({'Calc II': ['Calc I'], 'Calc I': ['Algebra']}));   // null
}
```

* Gray marks the vertices on the current DFS path; meeting a gray vertex again closes a cycle, which the function returns so the teacher sees exactly which courses conflict.
* Recursion depth equals the longest prerequisite chain — fine for courses; use an explicit stack for graphs with very long paths.

---

## 12. Android Example

```kotlin
import androidx.compose.runtime.Composable
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController

@Composable
fun EduVerseNavGraph() {
    val nav = rememberNavController()
    NavHost(navController = nav, startDestination = "home") {      // a graph of destinations
        composable("home") { HomeScreen(onCourse = { id -> nav.navigate("course/$id") }) }
        composable("course/{id}") { CourseScreen(onLesson = { nav.navigate("lesson") }) }
        composable("lesson") { LessonScreen(onQuiz = { nav.navigate("quiz") }) }
        composable("quiz") { QuizScreen(onDone = { nav.popBackStack("course/{id}", inclusive = false) }) }
    }
}
```

* The Navigation component calls this a **navigation graph**: destinations are vertices, and navigation actions are directed edges. The back stack ([Chapter 13](../06-stack/README.md)) records the path taken through it.
* Gradle module dependencies and Hilt/Dagger's dependency-injection graph are DAGs too: Gradle fails on circular project dependencies, and Dagger reports dependency cycles at compile time — cycle detection in production tools.
* (Screen composables are omitted for brevity.)

---

## 13. Flutter Example

```dart
/// Study-buddy suggestions: friends of friends who aren't already friends,
/// ranked by the number of mutual friends.
List<String> suggestBuddies(Map<String, Set<String>> friends, String me, {int limit = 5}) {
  final mine = friends[me] ?? const <String>{};
  final mutualCounts = <String, int>{};
  for (final f in mine) {                                  // distance 1
    for (final ff in friends[f] ?? const <String>{}) {     // distance 2
      if (ff != me && !mine.contains(ff)) {
        mutualCounts.update(ff, (c) => c + 1, ifAbsent: () => 1);
      }
    }
  }
  final ranked = mutualCounts.keys.toList()
    ..sort((a, b) => mutualCounts[b]!.compareTo(mutualCounts[a]!));
  return ranked.take(limit).toList();
}

void main() {
  final g = {
    'Asha': {'Ravi', 'Meera'},
    'Ravi': {'Asha', 'Dev', 'Lina'},
    'Meera': {'Asha', 'Dev'},
    'Dev': {'Ravi', 'Meera'},
    'Lina': {'Ravi'},
  };
  print(suggestBuddies(g, 'Asha'));   // [Dev, Lina] — Dev has 2 mutual friends
}
```

* The graph is an adjacency list of sets: O(1) "already friends?" checks.
* Looking two hops out is a depth-limited BFS; its cost is the sum of friends' degrees, not the size of the whole school.
* On real networks, this runs on the server: the full graph doesn't belong on a phone.

---

## 14. iOS Example

```swift
import HeapModule   // Swift Collections

struct QueueItem: Comparable {
    let distance: Int, vertex: Int
    static func < (a: Self, b: Self) -> Bool { a.distance < b.distance }
}

/// Dijkstra over an adjacency list of (neighbor, weight). Weights must be non-negative.
func shortestDistances(_ adj: [[(Int, Int)]], from source: Int) -> [Int] {
    var dist = Array(repeating: Int.max, count: adj.count)
    var heap = Heap<QueueItem>()
    dist[source] = 0
    heap.insert(QueueItem(distance: 0, vertex: source))
    while let item = heap.popMin() {
        if item.distance > dist[item.vertex] { continue }          // stale entry
        for (next, w) in adj[item.vertex] where item.distance + w < dist[next] {
            dist[next] = item.distance + w
            heap.insert(QueueItem(distance: dist[next], vertex: next))
        }
    }
    return dist
}

// Campus: 0 Gate, 1 Library, 2 Canteen, 3 Lab, 4 Hostel
let campus: [[(Int, Int)]] = [
    [(1, 4), (2, 1)], [(0, 4), (2, 2), (3, 1)], [(0, 1), (1, 2), (3, 5)],
    [(1, 1), (2, 5), (4, 3)], [(3, 3)],
]
print(shortestDistances(campus, from: 0))   // [0, 3, 1, 4, 7]
```

* `Heap.popMin()` gives the closest unsettled vertex; the `continue` implements lazy deletion of stale entries.
* The output matches the trace in Section 6.

---

## 15. React Native Example

```ts
/** Kahn's algorithm: an order in which onboarding steps can run, respecting dependencies. */
export function stepOrder(deps: Record<string, string[]>): string[] {
  // deps[step] = steps that must run before it
  const inDegree = new Map<string, number>();
  const unlocks = new Map<string, string[]>();
  for (const [step, before] of Object.entries(deps)) {
    inDegree.set(step, (inDegree.get(step) ?? 0) + before.length);
    for (const b of before) {
      if (!inDegree.has(b)) inDegree.set(b, 0);
      unlocks.set(b, [...(unlocks.get(b) ?? []), step]);
    }
  }
  const ready = [...inDegree].filter(([, d]) => d === 0).map(([s]) => s);
  const order: string[] = [];
  while (ready.length > 0) {
    const s = ready.shift()!;                          // small graphs: shift is fine
    order.push(s);
    for (const next of unlocks.get(s) ?? []) {
      const d = inDegree.get(next)! - 1;
      inDegree.set(next, d);
      if (d === 0) ready.push(next);
    }
  }
  if (order.length !== inDegree.size) throw new Error('Dependency cycle');
  return order;
}

console.log(stepOrder({ kyc: ['signup'], linkBank: ['kyc'], firstPayment: ['linkBank', 'kyc'], signup: [] }));
// [signup, kyc, linkBank, firstPayment]
```

* Steps with no remaining prerequisites are ready; finishing one lowers its dependents' counts. If some steps never become ready, there's a cycle.
* The same idea orders app-start initializers and database migrations. Volume 3's [topological sort](../../03-algorithms/09-topological-sort/README.md) chapter covers it fully.

---

## 16. FinTech Example

### Fraud Rings

PayFlow links accounts that share a device, a card, a phone number, or a payout bank account. Each connected component is a group of accounts that may belong to the same person or ring. A component of three accounts is normal (a family); one of three hundred, created in a week, is a red flag. Components can be found with BFS/DFS — or incrementally with [union-find](../17-union-find/README.md) as links arrive.

<!-- diagram: diagrams/12-fraud-ring.mmd -->
```mermaid
flowchart TB
    subgraph Ring["one component"]
        a1["acct 1"] ---|"device X"| a2["acct 2"]
        a2 ---|"card Y"| a3["acct 3"]
        a3 ---|"device Z"| a4["acct 4"]
    end
    subgraph Solo["separate component"]
        a5["acct 5"]
    end
    Ring ~~~ Solo
```

### Money Flows and Routing

* **Round-tripping:** money that flows A → B → C → A in a short time forms a cycle in the transfer graph — a classic laundering pattern that cycle detection surfaces.
* **Routing:** choosing the cheapest path through gateways or currency conversions is a shortest-path problem; converting rates to `−log(rate)` turns arbitrage opportunities into negative cycles that Bellman–Ford detects.

---

## 17. EdTech Example

| EduVerse feature | Graph technique |
| ---------------- | --------------- |
| "What do I need first?" | BFS/DFS over prerequisites |
| Valid course order | Topological sort |
| Rejecting circular prerequisites | DFS cycle detection |
| Study-buddy suggestions | Friends of friends (distance 2) |
| Campus walking routes | Dijkstra |
| Knowledge map of concepts | Graph of topics linked by "builds on" |

---

## 18. AI Example

* **Models are graphs.** A neural network is a DAG of operations (convolution → activation → pooling …). TensorFlow Lite and Core ML compile and optimize these graphs — fusing operations and scheduling them on CPU, GPU, or NPU.
* **Knowledge graphs for retrieval.** Graph-based retrieval links entities and relationships so an AI tutor can answer "Which experiments use Newton's second law?" by walking edges instead of matching text alone.
* **Agent workflows.** Multi-step agents plan tasks as DAGs; steps whose dependencies are done can run in parallel (the topological order from the React Native example).
* **Vector search.** HNSW indexes are layered proximity graphs; nearest-neighbor search walks edges greedily toward the query.

<!-- diagram: diagrams/13-ai-graphs.mmd -->
```mermaid
flowchart TB
    AI["AI systems"] --> M["model = DAG of operations<br/>conv → relu → pool"]
    AI --> K["knowledge graph<br/>entities and relations"]
    M ~~~ A["agent workflow<br/>DAG of steps"]
    K ~~~ V["vector index graph<br/>HNSW neighbors"]
    AI --> A
    AI --> V
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing walking directions, you would run a shortest-path search over a weighted road graph. |
| **Stripe** | If designing fraud signals, you would link accounts through shared payment instruments and examine component sizes. |
| **Adyen** | If designing payment routing, you would model gateways and fees as a weighted graph and pick the cheapest route. |
| **Razorpay** | If designing merchant onboarding, you would order verification steps by their dependencies with a topological sort. |
| **PhonePe** | If designing contact-based suggestions, you would look two hops out in the contact graph on the server. |
| **Physics Wallah** | If designing a learning path, you would order topics by a prerequisite DAG and reject cycles. |
| **Teachmint** | If designing course setup tools, you would detect circular prerequisites when teachers edit courses. |

---

## 20. Architecture Insight

A Staff Engineer starts with **where the graph lives**: most interesting graphs are too big, too private, or too fast-changing to ship to a phone.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Representation | Adjacency list — sparse graphs | Matrix — small, dense graphs |
| Location | On device — offline, private | On server — large, shared, fresh |
| Format | Objects — easy to mutate | CSR arrays — compact, fast, static |
| Traversal | Recursive DFS — concise | Explicit stack — no overflow |
| Freshness | Precomputed answers (paths, components) | Query-time traversal |

How experienced teams apply this:

* **Keep small, static graphs on device** (prerequisites, campus maps) in compact form.
* **Push large graph queries to the server** (social graphs, fraud graphs) and cache results.
* **Detect cycles at write time** — when a teacher adds a prerequisite or a developer adds a dependency.
* **Bound traversals** by depth or visited count when graphs come from users.

Experienced engineers ask:

> "How many vertices and edges, and do they belong on the phone at all?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse is adding study-buddy suggestions across a district of 100,000 students. Each student has about 50 buddy connections. The server needs fast "friends of friends" queries.

**Should the team:**

* **Option A** — Store connections in an adjacency matrix (100,000 × 100,000), giving O(1) "are these two buddies?" checks?
* **Option B** — Store connections in adjacency lists (or CSR arrays), giving O(degree) neighbor iteration?

<!-- diagram: diagrams/14-storage-decision.mmd -->
```mermaid
flowchart TB
    Start["100,000 students<br/>~50 buddies each"] --> A
    Start --> B
    subgraph A["Option A — matrix"]
        A1["10¹⁰ cells"] --> A2["≈ 1.25 GB even as bits"]
    end
    subgraph B["Option B — adjacency list"]
        B1["~5 M directed entries"] --> B2["≈ 20 MB as Int arrays"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A needs 10¹⁰ cells. Even packed at one bit per cell, that's about 1.25 GB, and 99.95% of the cells are empty. Worse, the core query — list someone's buddies — scans a full row of 100,000 cells.

Option B stores about 5 million adjacency entries — around 20 MB as primitive integer arrays — and lists a student's buddies in O(50). Friends of friends touches about 50 × 50 = 2,500 entries. "Are A and B buddies?" becomes a check in a 50-entry list or a hash set: effectively constant.

Production systems choose **Option B**. Matrices only make sense for small or genuinely dense graphs, such as distances between a few hundred delivery points.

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

* A graph is a set of vertices connected by edges — directed or undirected, weighted or not.
* Adjacency lists (O(V + E)) suit sparse graphs; matrices (O(V²)) suit small dense ones; CSR arrays suit large static ones.
* BFS (queue) finds fewest-edge paths; DFS (stack) underlies cycle detection and topological order; both are O(V + E).
* Gray vertices in DFS reveal directed cycles, such as circular prerequisites.
* Dijkstra finds weighted shortest paths with a min-heap in O((V + E) log V), for non-negative weights.
* Navigation graphs, DI graphs, fraud rings, model graphs, and agent workflows are all graphs.
* Decide early whether a graph belongs on the device or the server.

**Next chapters:** [Priority Queue](../14-priority-queue/README.md) · [Union-Find](../17-union-find/README.md) · [DFS](../../03-algorithms/07-dfs/README.md)

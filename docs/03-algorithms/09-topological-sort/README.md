# Chapter 33 – Topological Sort

> **Volume 3 – Algorithms**
>
> *"Nothing starts until everything it needs has finished, and nothing waits longer than that."*

---

## 1. Introduction

PayFlow's checkout SDK starts seven components when a merchant's app launches. They depend on each other:

* **Crypto** and **Config** need the **Logger**.
* **Network** needs Crypto (for TLS pinning) and Config (for endpoints).
* **Auth** needs Network.
* **Analytics** needs Config and Network.
* **PaymentSheet** needs Auth and Analytics.

<!-- diagram: diagrams/01-startup-graph.mmd -->
```mermaid
flowchart TB
    L["Logger"] --> Cr["Crypto"]
    L --> Cf["Config"]
    Cr --> N["Network"]
    Cf --> N
    N --> Au["Auth"]
    N --> An["Analytics"]
    Cf --> An
    Au --> P["PaymentSheet"]
    An --> P
```

In what order should they start? For seven components, an engineer can work it out by hand and write the sequence into an `init` function. But components are added every quarter, dependencies change, and one day someone makes Auth depend on a new Device Fingerprint component and forgets to move it earlier in the hand-written list. Auth starts with a missing dependency, and checkout crashes on launch, but only on devices where Device Fingerprint happens to be slow.

The robust approach is to **declare** each component's dependencies and let an algorithm **derive** the order: repeatedly start any component whose dependencies have all finished. That ordering is a **topological sort**: an ordering of the nodes of a directed graph where every node comes after all the nodes it depends on.

The same algorithm tells you three more useful things:

* If the dependencies contain a **cycle** (A needs B, B needs A), no valid order exists, and the algorithm says so instead of hanging.
* Components whose dependencies are satisfied at the same time form a **level**, and the components in a level can start **in parallel**.
* The longest chain of durations through the graph, the **critical path**, is the fastest the SDK can possibly start.

Topological sorting is everywhere in software: build systems (Gradle, Xcode), package managers, database migrations, spreadsheet recalculation, course prerequisites, data pipelines, and the plans AI agents execute.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what a topological order is and why it exists exactly when the graph has no cycles.
* Implement Kahn's algorithm (in-degrees and a queue) and the DFS-based alternative.
* Detect cycles and report which nodes are involved.
* Group nodes into levels for parallel execution, and find the critical path.
* Make orderings deterministic, and explain why that matters.
* Apply topological ordering to app startup, build graphs, migrations, curricula and agent plans.

---

## 2. Why Was Topological Sort Invented?

### The Problem: Ordering Tasks with Dependencies

Large projects are made of tasks that depend on each other: you can't pour the roof before the walls, run integration tests before the build, or study calculus before algebra. Any schedule must respect every "A before B" constraint. Such constraints form a **directed graph**: an edge from A to B means A must come before B.

### Origins

In the late 1950s, project-management methods such as the **Critical Path Method** (developed at DuPont) and **PERT** (developed for the US Navy's Polaris programme) modelled large projects as dependency networks, to find valid schedules and the longest chain of tasks that sets the minimum project duration.

Arthur B. Kahn published an efficient algorithm for ordering such networks in 1962, in a paper titled "Topological sorting of large networks". The DFS-based method, which orders nodes by reverse finishing time, is usually credited to Robert Tarjan (1976), building on his earlier depth-first search work ([DFS](../07-dfs/README.md)).

### Why Earlier Approaches Failed

Hand-maintained orders don't survive change. A naive algorithm, "scan all tasks, start any whose dependencies are done, repeat", works but rescans everything on every pass; on a deep chain of dependencies it's quadratic (measured in [Section 7](#7-time-complexity)). Kahn's algorithm keeps a **count** of unfinished dependencies for each task and a queue of ready tasks, so each task and each dependency is handled exactly once.

> **Clarification:** "Topological" here has nothing to do with topology in geometry. It refers to ordering by the graph's structure (who points to whom), not by any numeric value.

---

## 3. Problem Statement

> **Given tasks and "must come before" constraints, how do we find an order that satisfies them all, detect when none exists, and find which tasks can run in parallel?**

### EduVerse

* Turn course prerequisites into a study plan, term by term.
* Reject a curriculum edit that makes two courses each other's prerequisites.
* Run app startup tasks (database, sync, AI model loading) in dependency order, in parallel where possible.
* Apply offline content updates whose packages depend on each other.

### PayFlow

* Initialize SDK components in a valid order, and fail the build on circular dependencies.
* Run the nightly settlement pipeline: close the ledger, reconcile, compute fees, create payouts, then reports.
* Apply database migrations in dependency order.
* Execute KYC steps, where some checks need the results of others.

### Engineering Challenge

| Application     | Tasks | Constraint |
| --------------- | ----- | ---------- |
| Messaging App   | Startup initializers | Encryption keys before message database |
| Video Streaming | Download pipeline | Manifest before segments before decryption |
| FinTech App     | Settlement jobs | Ledger close before payouts |
| EdTech App      | Courses | Prerequisites before dependent courses |
| AI Assistant    | Agent tool calls | Data-fetching calls before calls that use their results |

Engineers must decide:

* Where do dependencies come from (declared by each component, or a central list)?
* What happens on a cycle: fail the build, refuse the config, or show the user?
* Should ready tasks run in parallel, and how many at once?
* Must the order be deterministic across runs and devices?

---

## 4. Internal Working

### Directed Acyclic Graphs

Model each task as a node and each constraint "A before B" as an edge A → B. A topological order lists the nodes so every edge points forward.

<!-- diagram: diagrams/02-dag.mmd -->
```mermaid
flowchart TB
    G{"Does the graph have a cycle?"}
    G -->|"no · a DAG"| O["At least one order where<br/>every task follows its dependencies"]
    G -->|"yes"| X["No valid order<br/>some task waits on itself"]
```

* If the graph has a **cycle**, no order is possible: every node in the cycle would have to come before itself.
* If it has no cycle (a **DAG**, directed acyclic graph), at least one order exists, and usually many.

### In-Degree

A node's **in-degree** is the number of edges pointing into it: the number of dependencies it's still waiting for. A node with in-degree 0 is **ready**.

<!-- diagram: diagrams/03-indegree.mmd -->
```mermaid
flowchart TB
    N["Network"] --> D["Depends on Crypto and Config<br/>in-degree 2"]
    D --> C1["Crypto finishes → 1"]
    C1 --> C2["Config finishes → 0"]
    C2 --> R["Network is ready"]
```

### Kahn's Algorithm

```
for each node: indegree[node] = number of its dependencies
queue = all nodes with indegree 0
order = []
while queue not empty:
    u = queue.removeFirst()
    order.add(u)
    for each v that depends on u:
        indegree[v] -= 1
        if indegree[v] == 0: queue.add(v)
if order.size < nodeCount: there is a cycle
```

<!-- diagram: diagrams/04-kahn-loop.mmd -->
```mermaid
flowchart TB
    I["Queue every node with in-degree 0"] --> T["Take a ready node · append to the order"]
    T --> Dec["Decrease the in-degree of each dependant"]
    Dec --> Z["Enqueue dependants that reach 0"]
    Z --> Q{"Queue empty?"}
    Q -->|"no"| T
    Q -->|"yes"| C{"All nodes ordered?"}
    C -->|"yes"| OK["Valid order"]
    C -->|"no"| Cy["The rest are in or behind a cycle"]
```

| Component | Role |
| --------- | ---- |
| `dependants[u]` | Nodes that depend on u (edges u → v) |
| `indegree[v]` | How many of v's dependencies haven't been ordered yet |
| Ready queue | Nodes whose dependencies are all ordered |
| `order` | The result |

It's a breadth-first search ([BFS](../08-bfs/README.md)) where a node joins the queue not when it's first seen, but when its **last** dependency is done.

### Why It Detects Cycles

A node in a cycle waits for another node in the cycle, which waits for it. None of them can ever reach in-degree 0, so none is ever ordered, and neither is anything that depends on them. If the final order is shorter than the number of nodes, the leftover nodes are exactly those in a cycle or downstream of one.

### The DFS Alternative

Run DFS along the "is depended on by" edges and record each node when it **finishes**. Reversing the finish list gives a topological order: a node finishes only after everything that depends on it has finished, so in reverse it comes first. Three-color DFS detects cycles along the way ([DFS](../07-dfs/README.md#4-internal-working)).

<!-- diagram: diagrams/05-dfs-order.mmd -->
```mermaid
flowchart TB
    D["DFS over the dependants graph"] --> F["Record each node when it finishes"]
    F --> R["Reverse the finish list"]
    R --> O["Every node appears before<br/>the nodes that depend on it"]
```

| | Kahn's algorithm | DFS-based |
| - | ---------------- | --------- |
| Mechanism | In-degrees and a queue | Reverse finish order |
| Cycle detection | Leftover nodes | Back edge (gray node) |
| Levels for parallelism | Natural | Needs a second pass |
| Recursion | None | Recursive (or explicit stack) |
| Good for | Schedulers, startup, parallel execution | Compilers, when DFS is already running |

### Levels and Parallelism

Assign each node a **level**: 0 if it has no dependencies, otherwise one more than the highest level among its dependencies. Nodes in the same level never depend on each other, so they can run concurrently once the previous levels are done.

<!-- diagram: diagrams/07-levels.mmd -->
```mermaid
flowchart TB
    L0["Level 0 · Logger"] --> L1["Level 1 · Crypto, Config"]
    L1 --> L2["Level 2 · Network"]
    L2 --> L3["Level 3 · Auth, Analytics"]
    L3 --> L4["Level 4 · PaymentSheet"]
```

### The Critical Path

If tasks have durations, each task can finish no earlier than its own duration plus the latest finish among its dependencies. Computing that in topological order gives every task's earliest finish time, and the largest is the minimum total time, even with unlimited parallelism. The chain of tasks that produces it is the **critical path**: speeding up anything else doesn't help.

<!-- diagram: diagrams/08-critical-path.mmd -->
```mermaid
flowchart TB
    A["Logger 10 ms"] --> B["Crypto 40 ms"]
    B --> C["Network 60 ms"]
    C --> D["Auth 50 ms"]
    D --> E["PaymentSheet 30 ms"]
    E --> T["190 ms · no amount of parallelism<br/>can start faster than this"]
```

This is a small piece of **dynamic programming** on a DAG: each task's answer is built from its dependencies' answers ([Dynamic Programming](../12-dynamic-programming/README.md)).

### How Tasks Become Ready

<!-- diagram: diagrams/06-sequence.mmd -->
```mermaid
sequenceDiagram
    participant Q as Ready queue
    participant O as Order
    Q->>O: Logger
    Note over Q: Crypto and Config ready
    Q->>O: Crypto
    Q->>O: Config
    Note over Q: Network ready
    Q->>O: Network
    Note over Q: Auth and Analytics ready
    Q->>O: Auth
    Q->>O: Analytics
    Note over Q: PaymentSheet ready
    Q->>O: PaymentSheet
```

---

## 5. Dependency Graph Representation

### Two Directions

The graph is stored as adjacency lists ([Graph](../../02-data-structures/16-graph/README.md#5-graph-representation)). Components usually **declare** what they depend on ("Network needs Crypto and Config"). Kahn's algorithm needs the reverse direction too: "when Crypto finishes, who should be told?". So build both:

| Structure | Contents | Built from |
| --------- | -------- | ---------- |
| `dependencies[v]` | What v needs | The declarations |
| `dependants[u]` | Who needs u | Reverse every declaration |
| `indegree[v]` | `dependencies[v].size` at the start | Counting |

### Validation Before Sorting

Declarations come from many teams, so validate them:

* Every dependency must name a component that exists (a typo otherwise looks like a permanent wait).
* No component may depend on itself.
* Duplicate declarations must be removed, or the in-degree will be counted twice and never reach 0.

### Determinism

When several nodes are ready at once, Kahn's algorithm can take them in any order. If the queue is filled by iterating a hash map, the order can differ between runs, app versions or platforms. That makes startup bugs hard to reproduce. Use a stable tie-break: declaration order, a priority, or name order (with a priority queue instead of a plain queue).

<!-- diagram: diagrams/15-deterministic.mmd -->
```mermaid
flowchart TB
    R["Several tasks ready"] --> Q{"Tie-break?"}
    Q -->|"insertion order"| A["Depends on map iteration order"]
    Q -->|"priority or name"| B["Same order on every run<br/>reproducible bugs and logs"]
```

### Runtime Caveats

| Runtime | Note |
| ------- | ---- |
| JVM / Android | `LinkedHashMap` keeps declaration order; `HashMap` iteration order isn't a contract |
| Dart | Default `Map` literals are `LinkedHashMap`, so iteration follows insertion order |
| Swift | `Dictionary` iteration order is unspecified and can vary between runs; sort keys or keep an array |
| JavaScript | `Map` iterates in insertion order; plain objects mostly do too, but integer-like keys come first |

---

## 6. Step-by-Step Execution

Order the seven SDK components from the introduction with Kahn's algorithm. Durations (approximate, for the critical path) are Logger 10 ms, Crypto 40, Config 30, Network 60, Auth 50, Analytics 20, PaymentSheet 30.

**Step 1: In-degrees.** Logger 0, Crypto 1, Config 1, Network 2, Auth 1, Analytics 2, PaymentSheet 2. Ready queue: **[Logger]**.

**Step 2:** Take **Logger**. Its dependants Crypto (1 → 0) and Config (1 → 0) become ready. Queue: [Crypto, Config].

**Step 3:** Take **Crypto**. Network drops to 1. Queue: [Config].

**Step 4:** Take **Config**. Network drops to 0 (ready); Analytics drops to 1. Queue: [Network].

**Step 5:** Take **Network**. Auth drops to 0 (ready); Analytics drops to 0 (ready). Queue: [Auth, Analytics].

**Step 6:** Take **Auth**. PaymentSheet drops to 1. Queue: [Analytics].

**Step 7:** Take **Analytics**. PaymentSheet drops to 0 (ready). Queue: [PaymentSheet].

**Step 8:** Take **PaymentSheet**. Queue empty.

**Order:** Logger, Crypto, Config, Network, Auth, Analytics, PaymentSheet. All 7 nodes were ordered, so there's **no cycle**.

| Step | Taken | In-degree changes | Queue after |
| ---: | ----- | ----------------- | ----------- |
| 2 | Logger | Crypto 0, Config 0 | Crypto, Config |
| 3 | Crypto | Network 1 | Config |
| 4 | Config | Network 0, Analytics 1 | Network |
| 5 | Network | Auth 0, Analytics 0 | Auth, Analytics |
| 6 | Auth | PaymentSheet 1 | Analytics |
| 7 | Analytics | PaymentSheet 0 | PaymentSheet |
| 8 | PaymentSheet | — | — |

**Levels:** 0: Logger · 1: Crypto, Config · 2: Network · 3: Auth, Analytics · 4: PaymentSheet.

**Timing.** Starting everything one after another takes 10 + 40 + 30 + 60 + 50 + 20 + 30 = **240 ms**. Running each level in parallel takes the slowest task per level: 10 + 40 + 60 + 50 + 30 = **190 ms**. The earliest-finish calculation gives the same 190 ms, along the critical path **Logger → Crypto → Network → Auth → PaymentSheet**. Config and Analytics have slack: making them faster wouldn't change the total, but making Crypto, Network or Auth faster would.

**With a cycle.** If a change makes Auth also require PaymentSheet, Kahn's algorithm orders Logger, Crypto, Config, Network and Analytics, then stops: Auth and PaymentSheet each still wait for the other (in-degree 1). The order has 5 of 7 nodes, so the leftover two are reported as a cycle.

<!-- diagram: diagrams/09-cycle-detect.mmd -->
```mermaid
flowchart TB
    A["Auth requires PaymentSheet<br/>PaymentSheet requires Auth"] --> K["Kahn orders 5 of 7 tasks"]
    K --> S["Auth and PaymentSheet stay at in-degree 1"]
    S --> R["Report the cycle · fail the build"]
```

---

## 7. Time Complexity

| Task | Time | Why |
| ---- | ---: | --- |
| Build in-degrees and dependants | O(V + E) | One pass over all declarations |
| Kahn's algorithm | O(V + E) | Each node enqueued once; each edge decrements one in-degree once |
| DFS-based order | O(V + E) | One DFS |
| Levels / critical path | O(V + E) | One pass in topological order |
| Deterministic Kahn (priority queue) | O(V log V + E) | Heap operations for ready nodes |
| Naive "rescan until done" | O(V × passes) | Up to O(V²) on a deep chain |

### Why Kahn's Algorithm Is Linear

Every node enters the ready queue exactly once (when its in-degree reaches 0) and leaves once. Every edge u → v is used exactly once: when u is taken, v's in-degree is decremented. Nothing is rescanned.

### Measured

Ordering 20,000 tasks in Node 24 on a laptop:

| Graph | Repeated scanning | Kahn's algorithm |
| ----- | ----------------: | ---------------: |
| Random DAG, 60,000 dependencies (shallow) | ~1.8 ms, 4 passes | ~3.4 ms |
| A single chain of 20,000, in shuffled order (deep) | ~1.1 s, 10,082 passes | ~2.7 ms |

<!-- diagram: diagrams/10-repeated-scan.mmd -->
```mermaid
flowchart TB
    Q["Order 20,000 tasks"] --> N["Rescan all tasks until done"]
    Q --> K["Kahn's algorithm"]
    N --> NR["Shallow graph: ~1.8 ms<br/>deep chain: ~1.1 s, 10,082 passes"]
    K --> KR["~3 ms for both<br/>O(V + E)"]
```

The honest result: on a shallow graph, rescanning was actually a little faster, because it needed only 4 passes. On a deep graph it needed thousands of passes and was about 400× slower. Kahn's algorithm doesn't depend on the graph's shape, which is why it's the safe default.

---

## 8. Space Complexity

| Structure | Space |
| --------- | ----: |
| Dependants lists | O(V + E) |
| In-degree array | O(V) |
| Ready queue | O(V) |
| Order / levels / finish times | O(V) |

All O(V + E): the size of the graph itself. For app startup that's tens of nodes; for build systems, tens of thousands.

---

## 9. Advantages and Risks

**Advantages:**

* Derives a valid order from declarations, so orders don't rot as code changes.
* Detects cycles and identifies the nodes involved.
* Reveals parallelism (levels) and the critical path (where optimization pays off).
* Linear time: fast enough to run on every app start or every build.

**Risks:**

* **Missing or misspelled dependencies** look like valid graphs with a wrong order, or permanent waits.
* **Duplicate edges** inflate in-degrees, which then never reach 0.
* **Non-determinism** from hash-map iteration makes bugs hard to reproduce.
* **Parallelism without thread safety**: tasks in the same level must not share mutable state unsafely.
* **Expecting parallelism to fix everything**: the critical path sets the limit.
* **Hidden dependencies** (a task reads a global another task sets) that aren't declared, so the sort can't respect them.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
sealed interface TopoResult<out T> {
    data class Order<T>(val order: List<T>, val levels: List<List<T>>) : TopoResult<T>
    data class Cycle<T>(val stuck: Set<T>) : TopoResult<T>
}

/**
 * Kahn's algorithm. [dependencies] maps each node to the nodes it needs.
 * Ties are broken by the iteration order of [dependencies] (use a LinkedHashMap for stability).
 * O(V + E) time and space.
 */
fun <T> topologicalSort(dependencies: Map<T, List<T>>): TopoResult<T> {
    val indegree = LinkedHashMap<T, Int>()
    val dependants = HashMap<T, MutableList<T>>()
    for ((node, deps) in dependencies) {
        indegree.putIfAbsent(node, 0)
        for (d in deps.distinct()) {
            require(d in dependencies) { "$node depends on unknown $d" }
            require(d != node) { "$node depends on itself" }
            indegree[node] = indegree.getValue(node) + 1
            dependants.getOrPut(d) { mutableListOf() } += node
        }
    }
    val order = ArrayList<T>(indegree.size)
    val levels = mutableListOf<List<T>>()
    var current = indegree.filterValues { it == 0 }.keys.toList()
    while (current.isNotEmpty()) {
        levels += current
        order += current
        val next = mutableListOf<T>()
        for (u in current) {
            for (v in dependants[u].orEmpty()) {
                val left = indegree.getValue(v) - 1
                indegree[v] = left
                if (left == 0) next += v
            }
        }
        current = next
    }
    return if (order.size == indegree.size) TopoResult.Order(order, levels)
    else TopoResult.Cycle(indegree.filterValues { it > 0 }.keys)
}

fun main() {
    val sdk = linkedMapOf(
        "Logger" to listOf(), "Crypto" to listOf("Logger"), "Config" to listOf("Logger"),
        "Network" to listOf("Crypto", "Config"), "Auth" to listOf("Network"),
        "Analytics" to listOf("Config", "Network"), "PaymentSheet" to listOf("Auth", "Analytics"),
    )
    println(topologicalSort(sdk))
    // Order(order=[Logger, Crypto, Config, Network, Auth, Analytics, PaymentSheet],
    //       levels=[[Logger], [Crypto, Config], [Network], [Auth, Analytics], [PaymentSheet]])
    sdk["Auth"] = listOf("Network", "PaymentSheet")
    println(topologicalSort(sdk))   // Cycle(stuck=[Auth, PaymentSheet])
}
```

What happens internally:

* The function processes the ready nodes **level by level** (all of `current`, then `next`), which is Kahn's algorithm with the queue split into levels, so the same pass produces both the order and the parallel batches.
* `require` turns unknown names and self-dependencies into immediate errors, and `distinct()` removes duplicate declarations that would otherwise inflate in-degrees.
* `LinkedHashMap` keeps declaration order, so ties are broken the same way on every run.
* `Cycle.stuck` contains every node that never became ready: nodes in a cycle plus anything that depends on them. To show the exact cycle, run three-color DFS on the stuck nodes ([DFS](../07-dfs/README.md#10-kotlin-example)).

---

## 11. Dart Example

```dart
/// Groups courses into terms: each course goes in the first term after all its prerequisites.
/// Throws a StateError on a prerequisite cycle.
List<List<String>> studyPlan(Map<String, List<String>> prerequisites) {
  final remaining = {for (final e in prerequisites.entries) e.key: e.value.toSet().length};
  final unlocks = <String, List<String>>{};
  prerequisites.forEach((course, prereqs) {
    for (final p in prereqs.toSet()) {
      (unlocks[p] ??= []).add(course);
    }
  });

  final terms = <List<String>>[];
  var ready = [for (final e in remaining.entries) if (e.value == 0) e.key];
  var placed = 0;
  while (ready.isNotEmpty) {
    terms.add(ready);
    placed += ready.length;
    final next = <String>[];
    for (final course in ready) {
      for (final unlocked in unlocks[course] ?? const <String>[]) {
        remaining[unlocked] = remaining[unlocked]! - 1;
        if (remaining[unlocked] == 0) next.add(unlocked);
      }
    }
    ready = next;
  }
  if (placed != remaining.length) {
    final stuck = [for (final e in remaining.entries) if (e.value > 0) e.key];
    throw StateError('Prerequisite cycle involving $stuck');
  }
  return terms;
}

void main() {
  final plan = studyPlan({
    'Arithmetic': [],
    'Geometry basics': [],
    'Algebra': ['Arithmetic'],
    'Geometry': ['Geometry basics'],
    'Trigonometry': ['Algebra', 'Geometry'],
    'Calculus': ['Trigonometry', 'Algebra'],
  });
  for (var i = 0; i < plan.length; i++) {
    print('Term ${i + 1}: ${plan[i].join(', ')}');
  }
}
```

Output:

```
Term 1: Arithmetic, Geometry basics
Term 2: Algebra, Geometry
Term 3: Trigonometry
Term 4: Calculus
```

* Each term is a level of the prerequisite graph, so the number of terms is the length of the longest prerequisite chain: no plan can finish sooner.
* `toSet()` removes duplicate prerequisites before counting, so a course listed twice doesn't wait forever.
* The `!` in `remaining[unlocked]!` assumes every prerequisite named is itself a course in the map. A production version validates names first, as the Kotlin example does, and reports unknown ones.
* Dart's `Map` literals preserve insertion order, so terms list courses in the order they were declared.

---

## 12. Android Example

### AndroidX App Startup

The AndroidX App Startup library lets each component declare its dependencies; the library initializes dependencies first, recursively, and each initializer only once:

<!-- diagram: diagrams/11-app-startup.mmd -->
```mermaid
flowchart TB
    M["Manifest lists PaymentSheetInitializer"] --> D["dependencies(): Auth, Analytics"]
    D --> R["Library initializes dependencies first<br/>recursively, once each"]
    R --> C["Then create() on PaymentSheet"]
```

```kotlin
class LoggerInitializer : Initializer<PayFlowLogger> {
    override fun create(context: Context): PayFlowLogger = PayFlowLogger.install(context)
    override fun dependencies(): List<Class<out Initializer<*>>> = emptyList()
}

class NetworkInitializer : Initializer<PayFlowNetwork> {
    override fun create(context: Context): PayFlowNetwork = PayFlowNetwork.create(context)
    override fun dependencies(): List<Class<out Initializer<*>>> =
        listOf(CryptoInitializer::class.java, ConfigInitializer::class.java)
}

class PaymentSheetInitializer : Initializer<PaymentSheetEngine> {
    override fun create(context: Context): PaymentSheetEngine = PaymentSheetEngine.warmUp(context)
    override fun dependencies(): List<Class<out Initializer<*>>> =
        listOf(AuthInitializer::class.java, AnalyticsInitializer::class.java)
}
```

* The app lists only the "top" initializer (here `PaymentSheetInitializer`) in the manifest; App Startup walks `dependencies()` and initializes everything it needs first, which is a depth-first topological order.
* App Startup runs initializers **sequentially on the main thread** during app startup. It solves ordering, not parallelism. Slow, non-critical work (Analytics) should be moved off the startup path, for example by initializing it lazily or scheduling it with WorkManager.
* A circular dependency between initializers makes App Startup throw at runtime. Catching that in a unit test that runs the topological sort over all initializer classes means it fails the build instead.

### Builds and Migrations

Gradle runs tasks in a topological order of their dependency graph, executing independent tasks in parallel when parallel execution is enabled. Room database migrations are ordered by version number, a simple chain; teams with modular databases sometimes generate migration order from declared dependencies instead.

---

## 13. Flutter Example

EduVerse's startup loads a few independent things in parallel (the local database and remote config), then things that need them (sync, then the on-device AI model). Running each topological level with `Future.wait` gives the parallel schedule:

```dart
import 'package:flutter/foundation.dart';

typedef StartupTask = Future<void> Function();

class StartupController extends ChangeNotifier {
  StartupController(this._levels);

  /// Tasks grouped into topological levels: tasks in a level don't depend on each other.
  final List<Map<String, StartupTask>> _levels;
  final Set<String> done = {};
  Object? error;

  Future<void> run() async {
    for (final level in _levels) {
      try {
        await Future.wait([
          for (final entry in level.entries)
            entry.value().then((_) {
              done.add(entry.key);
              notifyListeners(); // update a progress indicator
            }),
        ]);
      } catch (e) {
        error = e; // a failed dependency stops later levels
        notifyListeners();
        return;
      }
    }
  }
}

// Levels computed from declared dependencies (for example, with studyPlan-style grouping):
// [{'database': openDb, 'remoteConfig': fetchConfig}, {'sync': syncLessons}, {'aiModel': loadTutorModel}]
```

* `Future.wait` runs every task in a level concurrently and completes when all of them finish (or throws on the first error), which is the "barrier" between levels.
* Dart futures run concurrently on one isolate: overlapping I/O (database, network) genuinely runs in parallel, but CPU-heavy tasks (parsing a large model file) still block the UI isolate, so those belong in `Isolate.run`.
* Level barriers are simple but can wait longer than necessary: a task waits for the whole previous level, not just its own dependencies. A finer scheduler starts each task as soon as its own dependencies complete, which reaches the critical-path time exactly.

---

## 14. iOS Example

```swift
struct StartupTask: Sendable {
    let name: String
    let dependencies: [String]
    let run: @Sendable () async throws -> Void
}

enum StartupError: Error { case cycle([String]), unknownDependency(String) }

/// Starts each task as soon as all its dependencies have finished; independent tasks run concurrently.
func runStartup(_ tasks: [StartupTask]) async throws {
    let byName = Dictionary(uniqueKeysWithValues: tasks.map { ($0.name, $0) })
    var remaining: [String: Int] = [:]
    var dependants: [String: [String]] = [:]
    for t in tasks {
        let deps = Set(t.dependencies)
        remaining[t.name] = deps.count
        for d in deps {
            guard byName[d] != nil else { throw StartupError.unknownDependency(d) }
            dependants[d, default: []].append(t.name)
        }
    }
    var ready = tasks.filter { remaining[$0.name] == 0 }.map(\.name)
    var finished = 0
    try await withThrowingTaskGroup(of: String.self) { group in
        func launch(_ name: String) {
            guard let task = byName[name] else { return }
            group.addTask { try await task.run(); return name }
        }
        ready.forEach(launch)
        ready.removeAll()
        while let name = try await group.next() {          // a task finished
            finished += 1
            for d in dependants[name, default: []] {
                remaining[d, default: 0] -= 1
                if remaining[d] == 0 { launch(d) }       // its last dependency just finished
            }
        }
    }
    if finished != tasks.count {
        throw StartupError.cycle(remaining.filter { $0.value > 0 }.map(\.key).sorted())
    }
}
```

* This is Kahn's algorithm driven by completions: when a task finishes, its dependants' counts drop, and any that reach 0 start immediately. It achieves the critical-path time without level barriers.
* `withThrowingTaskGroup` runs child tasks concurrently and cancels the rest if one throws. `group.next()` returns results in completion order.
* The bookkeeping (`remaining`, `dependants`) is only touched by the parent task, between `await`s, so it needs no locks. `StartupTask` and its closure are `Sendable`, so Swift's concurrency checking confirms they can safely cross into child tasks.
* A cycle shows up as tasks that never launch: when the group drains, fewer tasks finished than exist, and the stuck names are reported, sorted for a deterministic message.

---

## 15. React Native Example

```ts
import { useEffect, useState } from 'react';

export type Task = { id: string; deps: readonly string[]; run: (signal: AbortSignal) => Promise<void> };

/** Groups tasks into topological levels, or throws on a cycle. Kahn's algorithm, O(V + E). */
export function levelsOf(tasks: readonly Task[]): Task[][] {
  const byId = new Map(tasks.map((t) => [t.id, t]));
  const remaining = new Map(tasks.map((t) => [t.id, new Set(t.deps).size]));
  const dependants = new Map<string, string[]>();
  for (const t of tasks) {
    for (const d of new Set(t.deps)) {
      if (!byId.has(d)) throw new Error(`${t.id} depends on unknown ${d}`);
      dependants.set(d, [...(dependants.get(d) ?? []), t.id]);
    }
  }
  const levels: Task[][] = [];
  let ready = tasks.filter((t) => remaining.get(t.id) === 0);
  let placed = 0;
  while (ready.length > 0) {
    levels.push(ready);
    placed += ready.length;
    const next: Task[] = [];
    for (const t of ready) {
      for (const id of dependants.get(t.id) ?? []) {
        const left = (remaining.get(id) ?? 0) - 1;
        remaining.set(id, left);
        if (left === 0) next.push(byId.get(id)!);
      }
    }
    ready = next;
  }
  if (placed !== tasks.length) throw new Error('Startup dependency cycle');
  return levels;
}

export function useBootstrap(tasks: readonly Task[]): 'loading' | 'ready' | 'failed' {
  const [state, setState] = useState<'loading' | 'ready' | 'failed'>('loading');
  useEffect(() => {
    const controller = new AbortController();
    (async () => {
      try {
        for (const level of levelsOf(tasks)) {
          await Promise.all(level.map((t) => t.run(controller.signal)));
          if (controller.signal.aborted) return;
        }
        setState('ready');
      } catch {
        if (!controller.signal.aborted) setState('failed');
      }
    })();
    return () => controller.abort(); // cleanup: cancel in-flight tasks on unmount
  }, [tasks]);
  return state;
}
```

* `levelsOf` is Kahn's algorithm by levels; `Promise.all` runs each level's tasks concurrently on the JS thread, which overlaps their network and native I/O.
* The `AbortController` is the cleanup: if the component unmounts mid-startup, `abort()` signals running tasks to stop, and the `aborted` checks prevent state updates on an unmounted component.
* `byId.get(id)!` is safe because every dependant ID came from a task in `byId`.
* Heavy native initialization (opening a database, loading a model) happens in native modules, in the native heap; the JS side only orchestrates.

---

## 16. FinTech Example

### Nightly Settlement Pipeline

PayFlow's settlement is a pipeline of batch jobs with dependencies:

<!-- diagram: diagrams/13-settlement-dag.mmd -->
```mermaid
flowchart TB
    C["Close ledger"] --> R["Reconcile with bank files"]
    C --> F["Compute fees"]
    R --> P["Create payouts"]
    F --> P
    P --> Rep["Merchant reports"]
```

* "Close ledger" must finish before reconciliation and fee calculation, which can run in parallel (level 1). Payouts need both; reports need payouts.
* A workflow scheduler computes this order from declared dependencies, runs level 1 in parallel, and on failure retries only the failed job and what depends on it, not the whole night.
* The critical path (close → reconcile → payouts → reports, if reconciliation is the slow branch) tells the team which job to optimize to hit the payout deadline.

### KYC Steps

Know-your-customer checks have dependencies too: document upload before OCR, OCR before name matching, name matching and liveness check before the final decision. Declaring them as a graph lets the app run independent checks (liveness and document OCR) in parallel and show accurate progress.

### Migrations

Database schema migrations across modules (payments, ledger, disputes) sometimes depend on each other ("add disputes table" needs "add payments table"). Ordering migrations by declared dependencies, and failing CI on cycles, avoids the classic outage where a migration runs before the table it alters exists.

---

## 17. EdTech Example

| EduVerse situation | Topological technique |
| ------------------ | --------------------- |
| Study plan from prerequisites | Kahn's algorithm by levels: one level per term |
| Teacher edits create a circular prerequisite | Cycle detection; show the stuck courses |
| Minimum number of terms | Number of levels = longest prerequisite chain |
| App startup: database, config, sync, AI model | Parallel levels or completion-driven scheduling |
| Offline content packages that depend on others | Install in topological order; skip packages whose dependencies failed |

<!-- diagram: diagrams/12-semesters.mmd -->
```mermaid
flowchart TB
    T1["Term 1 · Arithmetic, Geometry basics"] --> T2["Term 2 · Algebra, Geometry"]
    T2 --> T3["Term 3 · Trigonometry"]
    T3 --> T4["Term 4 · Calculus"]
    T4 --> M["Minimum terms = length of<br/>the longest prerequisite chain"]
```

The curriculum example from the Dart section takes **4 terms**, because Arithmetic → Algebra → Trigonometry → Calculus is a chain of four courses. Even a student with unlimited time per term can't finish sooner; that's the critical path of the curriculum.

---

## 18. AI Example

### Executing an Agent Plan

EduVerse's AI study assistant turns a request ("plan my revision for Friday's test") into tool calls, some of which need the results of others:

<!-- diagram: diagrams/14-agent-plan.mmd -->
```mermaid
flowchart TB
    A["Fetch timetable"] --> C["Find free slots"]
    B["Fetch weak topics"] --> D["Generate practice quiz"]
    C --> E["Book revision session"]
    D --> E
    A ~~~ B
```

* The planner emits each step with the steps it depends on. The executor validates the plan (unknown steps, cycles), then runs it with Kahn's algorithm: "fetch timetable" and "fetch weak topics" run in parallel, and "book revision session" runs last.
* A cycle in a model-generated plan is a real possibility, since language models can produce inconsistent plans. Detecting it and asking the model to re-plan is far better than hanging.
* Running independent tool calls in parallel cuts latency to the critical path of the plan, which matters for a conversational interface.

### Model Pipelines

On-device AI features also have build-time pipelines: download a model, verify its checksum, load it, warm it up, and build the embedding index for local notes. Expressing these as a dependency graph lets the app start what it can (loading the model while notes are still being indexed) and resume after interruption from the last completed node.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a large app's startup, you would have components declare dependencies, derive the order with a topological sort, and track the critical path in startup traces. |
| **Stripe** | If designing an SDK with many internal services, you would fail the build when the service dependency graph contains a cycle and report the services involved. |
| **Adyen** | If designing end-of-day settlement, you would run batch jobs from a dependency graph so independent jobs run in parallel and failures rerun only downstream jobs. |
| **Juspay** | If designing payment flows with optional steps such as 3-D Secure and risk checks, you would order steps by declared dependencies rather than hard-coded sequences. |
| **Cashfree** | If designing database migrations across services, you would order them by declared dependencies and reject cycles in CI. |
| **Physics Wallah** | If designing study plans, you would group courses into terms by topological levels and show students the minimum number of terms. |
| **Teachmint** | If designing a curriculum editor, you would block edits that create prerequisite cycles and highlight the courses involved. |

---

## 20. Architecture Insight

The architectural lesson of topological sort is: **declare dependencies, derive order**. Hand-written orders encode today's dependencies and silently go wrong tomorrow.

<!-- diagram: diagrams/16-declare-derive.mmd -->
```mermaid
flowchart TB
    D["Each component declares its dependencies"] --> V["Build-time check: no cycles"]
    V --> O["Topological order and levels"]
    O --> S["Startup runner: parallel levels<br/>timing per task"]
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Hand-written vs derived order | Hand-written: obvious, no tooling | Derived: survives change, detects cycles |
| Level barriers vs completion-driven | Barriers: simple, a little slower | Completion-driven: critical-path optimal, more code |
| Parallel vs sequential | Parallel: faster startup | Sequential: simpler, no thread-safety concerns |
| Deterministic vs any order | Deterministic: reproducible bugs | Any order: marginally simpler |

How experienced teams apply this:

* **Make every startup component declare its dependencies**, and generate the order.
* **Check for cycles at build time**, in a unit test or build step, not on users' devices.
* **Measure each task** and watch the critical path; optimize only tasks on it, and move non-critical work off startup entirely.
* **Break ties deterministically**, so startup is reproducible across runs and platforms.

Experienced engineers ask:

> "What does this really depend on — and is it on the critical path?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's checkout SDK initializes the seven components from this chapter on app launch, taking 240 ms if run one after another. New components are added every few months by different teams. A recent incident was caused by a component being moved before one of its dependencies in the hand-written initialization sequence.

**Should the team:**

* **Option A** — Keep the hand-written sequence, with a code-review checklist item to keep it in dependency order?
* **Option B** — Have each component declare its dependencies, derive the order with a topological sort at startup, run independent components concurrently, and check for cycles in a unit test?

<!-- diagram: diagrams/17-startup-decision.mmd -->
```mermaid
flowchart TB
    S["Initialize 7 SDK components"] --> D{"Approach?"}
    D -->|"Option A"| A["Hand-written sequence"]
    D -->|"Option B"| B["Declared dependencies<br/>topological levels in parallel"]
    A --> AR["240 ms sequential<br/>order breaks silently when deps change"]
    B --> BR["190 ms, the critical path<br/>cycles fail the build"]
```

**Discussion:** Option A is readable and has worked so far, but it relies on every reviewer re-deriving the dependency graph in their head for every change. The incident shows the failure mode: a wrong order compiles, passes tests where timing is favourable, and crashes in production. And sequential execution costs the full 240 ms.

Option B moves the knowledge to where it belongs: each component states what it needs, next to its code. The sort produces a valid order every time, a unit test fails the build on any cycle, and running each component as soon as its dependencies finish brings startup down to the critical path, **190 ms** in this example: a 21% saving with no component made faster. The critical path also tells the team where further work pays off (Crypto, Network and Auth) and where it doesn't (Config and Analytics, which have slack). The cost is a small scheduler and the discipline of declaring dependencies, including ones that used to be implicit.

Production teams choose **Option B**. The saving here is modest because the graph is mostly a chain, which is itself useful knowledge: the bigger win comes from shortening the critical path or moving work like Analytics off it. The lasting benefit is correctness: the order can no longer drift out of sync with the dependencies.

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

* A topological order lists a directed graph's nodes so every node comes after its dependencies; it exists exactly when the graph has no cycle (a DAG).
* Kahn's algorithm tracks each node's unfinished dependencies (in-degree) and a queue of ready nodes: O(V + E).
* If the order is shorter than the node count, the leftover nodes are in or behind a cycle; DFS with colors shows the exact cycle.
* Reversing DFS finish order is the alternative algorithm.
* Levels group nodes that can run in parallel; the critical path (longest chain of durations) is the minimum total time: 190 ms versus 240 ms sequential in the SDK example.
* Repeatedly rescanning for ready tasks was fine on a shallow graph but ~400× slower on a deep chain; Kahn's algorithm doesn't depend on shape.
* Declare dependencies and derive order; check cycles at build time; break ties deterministically.

**Next chapters:** [Backtracking](../10-backtracking/README.md) · [DFS](../07-dfs/README.md) · [BFS](../08-bfs/README.md) · [Graph](../../02-data-structures/16-graph/README.md)

# BFS — Interview Questions

## Beginner

1. What is breadth-first search?
2. Why does BFS use a queue?
3. What is the difference between BFS and DFS?
4. How does BFS find the shortest path in a grid or maze?
5. Give two examples of BFS in mobile apps.

## Intermediate

1. Why does BFS find shortest paths, and in which graphs?
2. What is the time and space complexity of BFS?
3. Why should nodes be marked visited when enqueued rather than dequeued?
4. What is multi-source BFS, and when would you use it?
5. How do you rebuild the actual path, not just its length?

## Senior

1. When is BFS the wrong algorithm for "shortest", and what do you use instead?
2. How would you implement an efficient queue for BFS in Kotlin, Swift, Dart and JavaScript?
3. How do you keep BFS bounded on large, highly connected graphs?
4. How does LeakCanary's leak trace relate to BFS, and how do you use it to fix a leak?
5. Design "friends of friends" suggestions for a mobile app.

## Staff Engineer

1. Design offline indoor navigation for a large campus app.
2. Design a fraud investigation tool that expands from a flagged entity through linked accounts, devices and cards.
3. Design knowledge-graph retrieval for an on-device AI tutor with a strict token budget.

---

# Model Interview Answers

## Beginner

### Q1. What is breadth-first search?

**Answer**

Breadth-first search is a way to explore a graph level by level: first every node one step from the start, then every node two steps away, and so on. It keeps the nodes it has discovered in a queue and processes them in the order they were found. Because it explores outward evenly, the first time it reaches a node is along a shortest route in terms of steps. It's used for shortest paths, "nearest" questions and anything "within k steps".

---

### Q2. Why does BFS use a queue?

**Answer**

A queue is first in, first out, so nodes are processed in the order they were discovered. Nodes one step away are discovered first, so they're processed before nodes two steps away, which are discovered while processing them. That ordering is exactly what makes BFS explore level by level. A stack (last in, first out) would make it dive deep instead, which is DFS.

---

### Q3. What is the difference between BFS and DFS?

**Answer**

BFS explores nearest nodes first using a queue; DFS follows one path as deep as it can before backtracking, using a stack or recursion. BFS finds shortest paths by number of steps; DFS finds a path, but not necessarily a short one. DFS is better for cycle detection, ordering tasks and exploring every combination. Both visit every reachable node in O(V + E) time; BFS can use a lot of memory on wide graphs, while DFS can use a lot of stack on deep ones.

---

### Q4. How does BFS find the shortest path in a grid or maze?

**Answer**

Treat each open cell as a node connected to its open neighbours (up, down, left, right). Start BFS from the entrance: give it distance 0, then give each newly discovered cell its parent's distance plus 1, and record which cell it was discovered from. When BFS discovers the exit, its distance is the fewest steps, and following the recorded parents back to the entrance gives the route. Walls are simply never added as neighbours.

---

### Q5. Give two examples of BFS in mobile apps.

**Answer**

LeakCanary on Android shows the shortest chain of references keeping a leaked screen in memory, found by a breadth-first search over the heap. A campus or building map finds the shortest walking route with BFS on a grid. Others include "friends of friends" suggestions, showing lessons one step away from what a student has finished, and listing accounts within two hops of a device flagged for fraud.

---

## Intermediate

### Q1. Why does BFS find shortest paths, and in which graphs?

**Answer**

BFS processes nodes in order of distance: the queue only ever holds nodes from two consecutive levels, d and d + 1, with level d at the front. So all nodes at distance d are expanded before any at distance d + 1. When a node is first discovered from a level-d node, it gets distance d + 1, and there can't be a shorter route, because the node before it on that route would be at an earlier level and would have discovered it first. This holds when every edge counts the same (unweighted graphs, or all weights equal). With different weights, fewest edges isn't cheapest cost, and you need Dijkstra's algorithm.

---

### Q2. What is the time and space complexity of BFS?

**Answer**

Time is O(V + E) with an adjacency list: each node is enqueued and dequeued once (marking on enqueue guarantees it), and each edge is examined once when its node is dequeued, twice for undirected graphs. On a grid that's O(rows × columns). With an adjacency matrix it's O(V²). Space is O(V) for the visited set and distances, plus the queue, which holds the frontier: at most O(V), and in practice the width of the widest level. Wide graphs such as social networks can make the frontier very large after a few hops.

---

### Q3. Why should nodes be marked visited when enqueued rather than dequeued?

**Answer**

If you mark on dequeue, a node can be enqueued once by every neighbour that sees it before it's processed, because it isn't marked yet. Distances stay correct (the first copy dequeued has the right distance), but the duplicates waste time and memory: on a 200 × 200 grid, marking on dequeue produced 79,601 enqueues instead of 40,000. Marking on enqueue means each node enters the queue at most once, so the queue is bounded by V and the total work stays O(V + E). It also lets you record the distance and parent at the moment of discovery.

---

### Q4. What is multi-source BFS, and when would you use it?

**Answer**

Multi-source BFS starts with several nodes in the queue at distance 0 instead of one. It computes, for every node, the distance to the nearest source, in a single O(V + E) pass, because the searches from all sources spread at the same rate and each node is claimed by whichever reaches it first. Use it for nearest-facility questions: each seat's distance to the nearest exit, each user's nearest store, each cell's distance to the nearest obstacle, or lessons within one unlock of any completed lesson. Running one BFS per source would cost k times as much.

---

### Q5. How do you rebuild the actual path, not just its length?

**Answer**

When BFS discovers a node v from node u, record `parent[v] = u`. The parent links form a tree of shortest paths rooted at the start. To get the path to the goal, follow parent links from the goal back to the start, collecting nodes, and reverse the list. It costs O(V) extra memory for the parent map and O(path length) to rebuild. If you only need one destination, stop the search as soon as the goal is discovered.

---

## Senior

### Q1. When is BFS the wrong algorithm for "shortest", and what do you use instead?

**Answer**

BFS minimizes the number of edges, so it's wrong whenever edges have different costs: routes where stairs take longer than corridors, settlement paths with different fees per hop, networks with different latencies. Use Dijkstra's algorithm, which expands the node with the lowest total cost using a priority queue, in O((V + E) log V), for non-negative weights. If weights are only 0 or 1, 0-1 BFS with a deque gives the same answer in O(V + E). With negative weights, you need Bellman-Ford. A common production bug is using BFS because it "finds shortest paths" and then adding weights later; the code keeps returning fewest-hop paths, which look plausible but cost more.

---

### Q2. How would you implement an efficient queue for BFS in Kotlin, Swift, Dart and JavaScript?

**Answer**

The queue needs O(1) removal at the front and insertion at the back. In Kotlin, use `ArrayDeque` (a circular array), or for huge grids an `IntArray` with head and tail indexes to avoid boxing. In Dart, use `ListQueue` from `dart:collection`. Swift's standard library has no deque, and `Array.removeFirst()` is O(n), so use an array with a head index (or `Deque` from `swift-collections`). In JavaScript, `Array.shift()` is O(n) in principle; use an array or typed array with a head index. In a Node test on a million-cell grid, a head-index queue took about 13 ms versus about 54 ms with `shift()`; on small grids they tied, which is why the problem often isn't noticed until data grows.

---

### Q3. How do you keep BFS bounded on large, highly connected graphs?

**Answer**

Bound it explicitly. Use a depth limit (process level by level and stop at k), a budget (stop after N nodes, or when a token or result budget is reached), and early exit when the goal is found. Handle hub nodes, such as a public IP or a celebrity account connected to millions of others, by excluding them or capping how many of their neighbours are expanded, because one hub can pull most of the graph into the frontier. Use bidirectional BFS when there's a single known goal, which explores two smaller frontiers. And move large searches off the main thread or to the server. Measure frontier sizes in production to tune limits.

---

### Q4. How does LeakCanary's leak trace relate to BFS, and how do you use it to fix a leak?

**Answer**

When an object that should have been garbage collected (such as a destroyed `Activity`) is still retained, LeakCanary dumps the heap and looks for paths of strong references from GC roots (static fields, live threads and so on) to that object. It reports the shortest such path, found with a breadth-first search over the object graph, so the trace is as short as possible. To fix it, read the trace from the root down and find the first reference that shouldn't exist at that point in the lifecycle (typically a listener, callback or static field holding the screen), remove or scope it (unregister in `onDestroy`, use lifecycle-aware components, avoid static references to contexts), and re-run. If other paths still retain the object, LeakCanary shows the next shortest one.

---

### Q5. Design "friends of friends" suggestions for a mobile app.

**Answer**

Friends of friends are exactly the nodes at BFS distance 2 that aren't already friends. For a single user, a depth-limited BFS (two levels) over the friendship graph finds them, and ranking by the number of mutual friends (how many distance-1 nodes link to each candidate) gives relevance. The full graph lives on the server, so the computation runs there: on demand for small graphs, or precomputed periodically into a suggestions table for large ones. Hubs need special handling: cap the friends expanded per user, or skip users with huge friend counts, so one popular account doesn't dominate. The app fetches a paged list, shows mutual-friend counts, and records dismissals so dismissed suggestions aren't shown again. Privacy settings (who can be suggested) are filters in the BFS, not an afterthought.

---

## Staff Engineer

### Q1. Design offline indoor navigation for a large campus app.

**Answer**

Ship each building as a compact walkable grid or, better, a graph of rooms, corridors, doors, stairs and lifts with edge costs (walking time, accessibility flags), versioned and downloaded per building. Routing runs on the device: BFS for grid step counts, Dijkstra when costs differ, and filtered graphs for accessibility (no stairs), all in microseconds to milliseconds for building-sized graphs, so nothing is precomputed beyond optional landmark distances. Multi-floor routing treats stairs and lifts as edges between floor graphs. Budgets: route computation under 10 ms on low-end devices, map data a few hundred kilobytes per building. Observability: route requests, unreachable-destination errors (which reveal map data bugs) and user-reported wrong routes. Map updates roll out as new versions with validation (every room reachable from an entrance, checked by BFS in the build pipeline).

---

### Q2. Design a fraud investigation tool that expands from a flagged entity through linked accounts, devices and cards.

**Answer**

Model a typed graph (accounts, devices, cards, bank accounts, IPs) with "used" and "paid" edges, timestamps and amounts, in a graph store. The investigation API runs depth-limited, budgeted BFS from the flagged entity: nearest entities first, up to a configurable number of hops and nodes, with time-window filters and hub exclusion (shared IPs, common device models), returning the subgraph with distances. Each node is annotated with risk signals so analysts can prioritize. The UI renders the subgraph incrementally ("expand this node") rather than everything at once. Budgets: first results in under a second, hard caps on nodes returned. Observability: query latency, truncation rates, and outcomes of investigations, so hop limits and filters can be tuned. Access is audited, since the tool exposes personal data, and changes to expansion rules are rolled out behind flags with analyst feedback.

---

### Q3. Design knowledge-graph retrieval for an on-device AI tutor with a strict token budget.

**Answer**

Ship a compact concept graph per course (concepts, typed edges such as "part of" and "requires", and short facts with precomputed token counts). At question time, find seed concepts by matching the question to concept names and embeddings, then run budgeted BFS from all seeds at once (multi-source), adding facts nearest-first until the token budget is spent, optionally ranking within each level by edge type or similarity. That's O(nodes touched) and fast enough to run per question. Keep the graph and facts versioned with the course content, validate connectivity at build time, and log which facts were included so answer quality can be traced back to retrieval. Measure answer ratings, budget utilization and latency; A/B test hop limits and ranking rules, and roll out graph updates with the content release process.

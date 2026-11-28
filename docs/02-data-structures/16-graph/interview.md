# Graph — Interview Questions

## Beginner

1. What is a graph?
2. What's the difference between a directed and an undirected graph?
3. What is a weighted graph?
4. What is a cycle, and what is a DAG?
5. Give three examples of graphs in mobile apps.

## Intermediate

1. Compare adjacency lists and adjacency matrices.
2. How does BFS work, and what does it find?
3. How does DFS work, and what is it used for?
4. Why must graph traversals track visited vertices?
5. What are BFS and DFS's time complexities, and why?

## Senior

1. How do you detect a cycle in a directed graph?
2. How does Dijkstra's algorithm work, and when does it fail?
3. What is topological sorting, and where does it appear in mobile engineering?
4. How do you store a large static graph compactly on a device?
5. How do you find connected components, and when would you prefer union-find?

## Staff Engineer

1. Design fraud-ring detection for a payments platform using account-linking signals.
2. Design a learning-path recommender over a prerequisite graph of 10,000 topics.
3. How would you decide which parts of a graph-based feature run on device versus on the server?

---

# Model Interview Answers

## Beginner

### Q1. What is a graph?

**Answer**

A graph is a set of vertices (also called nodes) connected by edges. Vertices represent things — courses, accounts, screens — and edges represent relationships between them, such as prerequisites, shared devices, or navigation actions. Unlike a list or tree, a vertex can connect to any number of others and paths can loop back, so graphs can model any network of relationships.

---

### Q2. What's the difference between a directed and an undirected graph?

**Answer**

In a directed graph, each edge has a direction: an edge from Algebra to Calculus means Algebra leads to Calculus, not the reverse. In an undirected graph, edges work both ways, like a friendship between two students. Directed graphs model one-way relationships (prerequisites, follows, navigation), and undirected graphs model symmetric ones (buddies, shared devices).

---

### Q3. What is a weighted graph?

**Answer**

A weighted graph attaches a number to each edge — a distance, time, cost, or fee. For example, edges between campus buildings might carry walking minutes. Weights matter for questions like "what's the cheapest or fastest route?", where the path with the fewest edges isn't necessarily the best one; Dijkstra's algorithm answers it for non-negative weights.

---

### Q4. What is a cycle, and what is a DAG?

**Answer**

A cycle is a path that starts and ends at the same vertex — for example, A requires B, B requires C, and C requires A. A DAG (directed acyclic graph) is a directed graph with no cycles. Prerequisites, build dependencies, and task workflows should be DAGs, because a cycle means some item can never be started; DAGs can always be put into a valid order (a topological order).

---

### Q5. Give three examples of graphs in mobile apps.

**Answer**

The navigation graph, where screens are vertices and navigation actions are edges; the dependency graph of modules or dependency-injection bindings, which must be acyclic; and social or contact graphs used for suggestions. Others include course prerequisites, maps and routes, accounts linked by shared devices in fraud detection, and the computation graph of an on-device ML model.

---

## Intermediate

### Q1. Compare adjacency lists and adjacency matrices.

**Answer**

An adjacency list stores, for each vertex, a list of its neighbors: memory O(V + E), neighbor iteration O(degree), and an edge check O(degree). An adjacency matrix is a V × V grid: memory O(V²) regardless of edge count, edge check O(1), but listing neighbors costs O(V). Real-world graphs are usually sparse, so adjacency lists are the default; matrices suit small or dense graphs where constant-time edge checks matter.

---

### Q2. How does BFS work, and what does it find?

**Answer**

Breadth-first search starts at a vertex, marks it visited, and puts it in a queue. It repeatedly dequeues a vertex and enqueues each unvisited neighbor, marking it visited. Because the queue is first in, first out, vertices are processed in order of their distance in edges from the start. BFS therefore finds the shortest path by number of edges in an unweighted graph, and recording each vertex's predecessor lets you reconstruct it. It runs in O(V + E).

---

### Q3. How does DFS work, and what is it used for?

**Answer**

Depth-first search goes as deep as possible along one path before backtracking: from a vertex, it visits an unvisited neighbor, then that neighbor's unvisited neighbor, and so on, using recursion or an explicit stack. When it reaches a vertex with no unvisited neighbors, it backtracks. DFS is used for cycle detection, topological sorting, finding connected components, maze and puzzle search, and detecting bridges and articulation points. It runs in O(V + E).

---

### Q4. Why must graph traversals track visited vertices?

**Answer**

Graphs can contain cycles and multiple paths to the same vertex. Without a visited set, a traversal would follow a cycle forever, or process the same vertex many times, potentially exponentially many in graphs with many paths. Marking vertices visited — in BFS, when they're enqueued — guarantees each vertex is processed once, which is what makes the traversal O(V + E).

---

### Q5. What are BFS and DFS's time complexities, and why?

**Answer**

Both are O(V + E) with an adjacency list. Each vertex is visited once — O(V) — and when a vertex is processed, its adjacency list is scanned once, so across the whole traversal every edge is examined once (directed) or twice (undirected) — O(E). With an adjacency matrix, finding a vertex's neighbors scans an entire row of V cells, so the total becomes O(V²). Memory is O(V) for the visited set and the queue or stack.

---

## Senior

### Q1. How do you detect a cycle in a directed graph?

**Answer**

Run DFS with three states per vertex: white (unvisited), gray (on the current recursion path), and black (fully explored). When exploring an edge, if the target is gray, the edge points back to an ancestor on the current path — a cycle. If it's white, recurse; if black, it's already been fully explored without finding a cycle through it. Alternatively, run Kahn's topological sort: if some vertices never reach in-degree zero, they're part of a cycle. Both are O(V + E). Use an explicit stack for deep graphs to avoid stack overflow, and report the cycle's vertices to the user.

---

### Q2. How does Dijkstra's algorithm work, and when does it fail?

**Answer**

Dijkstra keeps a tentative distance for every vertex (0 for the source, infinity elsewhere) and a min-heap of (distance, vertex). It repeatedly pops the vertex with the smallest distance, settles it, and relaxes each outgoing edge: if distance[u] + weight < distance[v], it updates v and pushes the new distance. Stale heap entries are skipped when popped. With a binary heap it runs in O((V + E) log V). It relies on the fact that a settled vertex's distance can't improve later, which fails with negative edge weights; for those, use Bellman–Ford (O(V × E)), which also detects negative cycles.

---

### Q3. What is topological sorting, and where does it appear in mobile engineering?

**Answer**

A topological sort orders the vertices of a DAG so that every edge goes from earlier to later — each item comes after all its dependencies. Kahn's algorithm repeatedly removes vertices with no remaining incoming edges; DFS-based sorting outputs vertices in reverse finishing order. Both are O(V + E) and fail if there's a cycle. In mobile engineering, it orders Gradle module builds, dependency-injection initialization, app-startup initializers (such as Jetpack App Startup), database migrations, onboarding steps, and course prerequisites.

---

### Q4. How do you store a large static graph compactly on a device?

**Answer**

Map vertex IDs to dense integers and use compressed sparse row (CSR) format: one integer array holding all neighbor lists back to back, and an offsets array where vertex v's neighbors occupy positions offsets[v] to offsets[v+1]. Add a parallel weights array if needed. This replaces millions of objects with a few primitive arrays, improves cache locality, and can be memory-mapped from a file shipped with the app instead of parsed. Sort each neighbor range to allow binary-search edge checks. Build it on the server and version it; rebuild rather than mutating it on device.

---

### Q5. How do you find connected components, and when would you prefer union-find?

**Answer**

For an undirected graph, loop over all vertices and start a BFS or DFS from each unvisited one; every vertex reached belongs to that component. It's O(V + E) and works well when the whole graph is available. Union-find (disjoint set union) processes edges one at a time, merging sets, with nearly constant time per operation. Prefer it when edges arrive incrementally — such as new account links streaming in — and you need to answer "are these connected?" at any moment without re-traversing. It doesn't support deleting edges.

---

## Staff Engineer

### Q1. Design fraud-ring detection for a payments platform using account-linking signals.

**Answer**

Model accounts and linking attributes (device fingerprints, cards, phone numbers, payout bank accounts, IP ranges) as a graph, either bipartite (accounts to attributes) or account-to-account with typed, timestamped edges. Ingest link events in a stream and maintain components incrementally with union-find for real-time "which ring is this account in?" lookups, while a batch job recomputes components with BFS/DFS or graph analytics to handle edge expiry. Exclude or down-weight very common attributes (shared office Wi-Fi, popular devices) that would merge unrelated users. Compute features per component — size, growth rate, age of accounts, chargeback rate — and feed them to risk models and analysts, who can view the subgraph. Respect privacy by hashing attributes and limiting retention. Measure precision and recall against confirmed fraud, and run new rules in shadow mode first.

---

### Q2. Design a learning-path recommender over a prerequisite graph of 10,000 topics.

**Answer**

Store the prerequisite DAG on the server, validated on every edit (reject edges that create cycles). For a student's target topic, compute the set of required ancestors by reverse BFS, subtract topics already mastered, and order the remainder topologically; among topics whose prerequisites are complete, rank with signals such as difficulty, estimated time, and the student's performance. Precompute ancestor sets or transitive closures for popular targets to keep queries fast. Ship each student's personal subgraph (a few hundred topics) to the device in compact form for offline use, and recompute locally as they complete lessons. Measure completion rates, time to mastery, and how often students get stuck, and A/B test ranking changes.

---

### Q3. How would you decide which parts of a graph-based feature run on device versus on the server?

**Answer**

Consider size, privacy, freshness, and latency. Small, slowly changing graphs that are personal or needed offline — a student's prerequisite subgraph, a campus map, a navigation graph — belong on device in compact, versioned form. Large graphs that span many users — social graphs, fraud graphs, recommendation graphs — stay on the server, both because they don't fit and because they contain other users' data; the device sends queries and caches results. Hybrid designs ship precomputed answers (top suggestions, shortest-path tables) rather than raw graphs. Measure payload size, query latency, and staleness, and keep the server authoritative for anything security- or money-related.

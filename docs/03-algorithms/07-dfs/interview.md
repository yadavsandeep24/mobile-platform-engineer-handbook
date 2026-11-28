# DFS — Interview Questions

## Beginner

1. What is depth-first search?
2. What is the difference between a tree and a graph, and why do graphs need a visited set?
3. How does recursive DFS work?
4. What is the difference between pre-order and post-order traversal?
5. Give two examples of DFS in mobile apps.

## Intermediate

1. What is the time and space complexity of DFS, and why?
2. How do you write DFS iteratively, and when should you?
3. How do you detect a cycle in a directed graph with DFS?
4. How do you count connected components or islands in a grid?
5. When would you use BFS instead of DFS?

## Senior

1. A screen crashes with `StackOverflowError` when rendering some server data. How do you diagnose and fix it?
2. How would you traverse an Android view hierarchy or a Flutter element tree safely, and what are the threading rules?
3. How do you compute post-order results (like subtree totals) without recursion?
4. How would you detect circular dependencies between SDK modules or app startup tasks?
5. How would you find round-tripping (circular money flows) in a payments graph?

## Staff Engineer

1. Design validation for user-generated nested content (comments, documents, JSON) across clients and servers.
2. Design a dependency system for app modules that catches cycles before release.
3. Design graph-based fraud detection on transfer data, from detection to analyst review.

---

# Model Interview Answers

## Beginner

### Q1. What is depth-first search?

**Answer**

Depth-first search is a way to visit every node in a tree or graph by following one path as deep as it goes before backing up to try the next. From a node, it goes into its first neighbour, then that neighbour's first neighbour, and so on; at a dead end, it returns to the most recent node with unexplored neighbours. It remembers the way back with a stack, either the call stack (recursion) or an explicit one. It visits every reachable node once.

---

### Q2. What is the difference between a tree and a graph, and why do graphs need a visited set?

**Answer**

A tree has a root and exactly one path from the root to each node, with no cycles. A graph is more general: nodes connected by edges, with possibly several paths between two nodes and possibly cycles. In a tree, DFS reaches each node exactly once through its parent. In a graph, it can reach the same node by different routes or loop around a cycle forever, so it keeps a visited set and skips nodes it has already processed.

---

### Q3. How does recursive DFS work?

**Answer**

A function visits a node: it marks the node visited, does any work for it, and then calls itself on each neighbour that hasn't been visited yet. Each call waits until the deeper calls return, so the program naturally goes deep first and backs up afterwards. The call stack remembers where each level was, which is why the code is short. The cost is one stack frame per level of depth, which can overflow on very deep data.

---

### Q4. What is the difference between pre-order and post-order traversal?

**Answer**

In pre-order, you process a node when you first reach it, before its children; in post-order, you process it after all its children are done. Pre-order suits building breadcrumbs or printing an outline top-down. Post-order suits anything that depends on the children's results, such as a folder's total size, which is only known after every file inside it has been counted. Both visit the same nodes; only the moment of the work differs.

---

### Q5. Give two examples of DFS in mobile apps.

**Answer**

Walking a screen's view hierarchy to find buttons that have no accessibility label is a DFS over a tree of views. Computing a course's download size is a DFS over its content tree that adds sizes from the lessons up. Others include flattening nested comment threads, detecting circular prerequisites in a curriculum, and checking that app modules don't depend on each other in a circle.

---

## Intermediate

### Q1. What is the time and space complexity of DFS, and why?

**Answer**

Time is O(V + E) with an adjacency list: each vertex is entered once thanks to the visited set, and each edge is examined once when its source vertex is processed (twice for undirected graphs). For a tree that's O(n). With an adjacency matrix it's O(V²), because finding neighbours scans a whole row. Space is O(V) for the visited set plus the stack, which holds up to the current depth: O(log n) for a balanced tree but O(V) for chain-shaped data. That depth term is what causes stack overflows with recursion.

---

### Q2. How do you write DFS iteratively, and when should you?

**Answer**

Replace the call stack with your own: push the start node onto an `ArrayDeque` (or array), then loop: pop a node, skip it if visited, mark and process it, and push its unvisited neighbours (in reverse order if you want the same order as recursion). The stack lives on the heap, so depth is limited by memory rather than the thread's stack size. Use it whenever the depth isn't under your control: server data, files, user-generated trees. In a test, recursive DFS on a 200,000-level chain overflowed near depth 6,700 on a JVM thread with a 1 MB stack and near 4,400 in Node, while the iterative version finished. Recursion is fine for shallow structures you control, such as view hierarchies.

---

### Q3. How do you detect a cycle in a directed graph with DFS?

**Answer**

Use three colors: white (unvisited), gray (entered, on the current DFS path) and black (finished). When exploring an edge u → v, if v is white, recurse; if v is gray, the edge points back to a node on the current path, so it's a back edge and there's a cycle; if v is black, v was fully explored earlier through another route, which is safe. Keeping parent pointers lets you reconstruct the cycle by walking back from u to v. Two states aren't enough: a "diamond" (A → B → D and A → C → D) reaches D twice without any cycle, and only the gray/black distinction tells that apart from a real back edge. It runs in O(V + E).

---

### Q4. How do you count connected components or islands in a grid?

**Answer**

Scan every cell; whenever you find an unvisited land cell, increment the count and run DFS (flood fill) from it, marking every connected land cell visited, where neighbours are the cells above, below, left and right. Each DFS marks exactly one island, so the count at the end is the number of islands. Every cell is visited once, giving O(R × C) time and O(R × C) space for visited marks. Use an explicit stack, because a large solid region would make recursive flood fill as deep as the region is big. The same approach counts connected components in any graph.

---

### Q5. When would you use BFS instead of DFS?

**Answer**

Use BFS when you need the shortest path in terms of number of edges, or want to explore nearest nodes first: the fewest taps between two screens, the closest available tutor, degrees of separation. BFS visits nodes level by level using a queue, so the first time it reaches a node is along a shortest path. DFS finds a path, often a long one, but it's the natural choice for cycle detection, topological ordering, connected components, backtracking and anything needing post-order results. Both are O(V + E). BFS's queue can get wide on broad graphs, and DFS's stack can get deep on long chains.

---

## Senior

### Q1. A screen crashes with `StackOverflowError` when rendering some server data. How do you diagnose and fix it?

**Answer**

Start from the crash report: the stack trace will show the same function repeated thousands of times, which identifies the recursive traversal (a JSON parser, a tree flattener, a comment renderer). Reproduce it with the offending payload and measure its nesting depth. Then remove recursion from the path that handles external data: rewrite the traversal with an explicit stack on the heap, and add a sanity cap on depth or size that degrades gracefully (truncate display indentation, or reject the payload with a non-fatal report). Check other places that walk the same data, including serialization and equality checks. Add a regression test with a deliberately deep payload (for example 100,000 levels), and ask the server team to enforce nesting limits too. Crash rates by app version confirm the fix during rollout.

---

### Q2. How would you traverse an Android view hierarchy or a Flutter element tree safely, and what are the threading rules?

**Answer**

Use DFS with an explicit stack from the root: on Android, `ViewGroup.getChildCount()` and `getChildAt(i)`; in Flutter, `Element.visitChildElements`; on iOS, `UIView.subviews`. UI trees are owned by the main thread, so traversal must run there: Android views and UIKit views aren't thread-safe, and Flutter forbids walking element children while the tree is being built, so run audits after the frame completes. Keep traversals out of per-frame code; they're for debug tools, tests and one-off audits. Prefer the supported higher-level APIs where they exist: Compose's semantics tree in UI tests, Flutter's semantics matchers, and the platform accessibility inspectors. Don't keep references to views after the traversal, to avoid leaking screens.

---

### Q3. How do you compute post-order results (like subtree totals) without recursion?

**Answer**

Simulate the "after children" step explicitly. One approach pushes each node twice: an "enter" entry that pushes an "exit" marker and then the node's children, and an "exit" entry that, when popped, combines the already-computed results of the children. Because the exit marker is pushed before the children, it comes off the stack only after every child subtree is done. Another approach records a pre-order list iteratively and then processes it in reverse, since reverse pre-order (with children pushed in order) guarantees children come before parents. Both are O(n) time with O(n) heap space and work at any depth. Store results in a map keyed by node identity or ID.

---

### Q4. How would you detect circular dependencies between SDK modules or app startup tasks?

**Answer**

Model modules or tasks as a directed graph where an edge means "depends on", generated from the code (DI bindings, Gradle module dependencies, startup initializer declarations) rather than maintained by hand. Run three-color DFS over it and, on a back edge, report the full cycle path. Do this at build time (a Gradle task or unit test that fails the build) and optionally in debug builds at startup, so a cycle never reaches a release. The same DFS finish order gives a valid initialization order (topological sort), which the startup framework can use; AndroidX App Startup's `Initializer.dependencies()` declares exactly this kind of graph. Keep the check fast (O(V + E)) and make the error message name the modules involved so the fix is obvious.

---

### Q5. How would you find round-tripping (circular money flows) in a payments graph?

**Answer**

Build a directed graph for a time window where nodes are merchants or accounts and an edge means "sent money to", filtered by a minimum amount to remove noise. Run iterative three-color DFS from every unvisited node; each back edge gives a candidate cycle, reconstructed from parent links. Then score candidates with business rules that DFS alone doesn't capture: hops in time order, amounts that shrink by small fees, short total duration and significant total value. This is O(V + E) per window, but production graphs are large, so it runs on servers in batch or streaming jobs, partitioned by region or time, with bounded path lengths. Flagged cycles go to analysts with the full path and amounts, and their decisions feed back into the rules. Track precision (confirmed fraud per flag) and coverage over time.

---

## Staff Engineer

### Q1. Design validation for user-generated nested content (comments, documents, JSON) across clients and servers.

**Answer**

Set explicit limits as a contract: maximum nesting depth, maximum number of nodes and maximum payload size, enforced first on the server when content is written, so invalid structures are rejected or flattened before they're stored. Every client still treats content as untrusted, because of old data, other producers and bugs: parse and traverse with iterative algorithms, cap display depth (indentation), and handle overflow gracefully, such as "View more replies" links. Shared test fixtures (deep chains, wide fan-outs, cyclic references where formats allow them) run against every platform's parser and renderer. Observability: rejected writes by reason, client truncation events, and crash rates on content screens by app version. Roll out stricter limits in log-only mode first, measure how much existing content would be affected, migrate it, and then enforce.

---

### Q2. Design a dependency system for app modules that catches cycles before release.

**Answer**

Make dependencies declarative and machine-readable: build modules (Gradle, Swift Package Manager), DI components and startup initializers each declare what they depend on. A build step extracts these into one graph per app and runs three-color DFS; a cycle fails the build with the full path, and the reverse post-order becomes the startup initialization order, so ordering is derived, never hand-maintained. Layering rules (feature modules may not depend on each other, only on core) are checked in the same pass. The startup runner records each initializer's duration, so the graph also drives startup performance work: parallelize independent branches and defer non-critical ones. Budgets: startup time targets per device tier, and zero cycles. Observability: startup traces by initializer in production, and build-time reports of dependency growth. New rules start as warnings and become errors once existing violations are fixed.

---

### Q3. Design graph-based fraud detection on transfer data, from detection to analyst review.

**Answer**

Ingest transfers as a stream into a graph store or partitioned in-memory graphs per time window, with nodes for accounts, devices and cards. Run several graph jobs: connected components to form clusters of linked identities, three-color DFS with bounded depth to find circular money flows, and simple features (fan-in and fan-out, velocity) per node. Combine graph signals with transaction features in a risk score; above thresholds, create cases containing the subgraph (the cycle path or cluster) with amounts and timestamps, rendered visually for analysts. Analyst decisions label the data, and labels feed rule tuning and models. Budgets: near-real-time scoring for payments (milliseconds for precomputed features) and minutes for batch graph jobs. Observability: flag rate, precision from analyst outcomes, time to review and job latency. Roll out new detectors in shadow mode, comparing flags with existing systems before they affect customers.

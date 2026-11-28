# Topological Sort — Interview Questions

## Beginner

1. What is a topological sort?
2. When does a topological order exist?
3. What is the in-degree of a node?
4. Can a graph have more than one topological order?
5. Give two examples of topological sorting in mobile development.

## Intermediate

1. Explain Kahn's algorithm and its complexity.
2. How does Kahn's algorithm detect a cycle?
3. How does the DFS-based topological sort work?
4. How do you find which tasks can run in parallel?
5. What is the critical path, and how do you compute it?

## Senior

1. How would you order and parallelize app startup initializers?
2. Why might startup order differ between runs or platforms, and how do you prevent it?
3. A circular dependency between modules crashes the app on launch. How do you catch it before release?
4. How would you execute an AI agent's multi-step plan with dependencies?
5. What are the pitfalls of running tasks in parallel just because the graph allows it?

## Staff Engineer

1. Design a startup framework for a large app with many teams contributing initializers.
2. Design a workflow scheduler for nightly settlement jobs with retries and deadlines.
3. Design curriculum tooling that keeps prerequisite graphs valid as many teachers edit them.

---

# Model Interview Answers

## Beginner

### Q1. What is a topological sort?

**Answer**

A topological sort is an ordering of tasks (nodes) so that every task comes after all the tasks it depends on. For example, if Network needs Crypto and Config, any valid order puts Crypto and Config before Network. It's used whenever things must happen in dependency order: starting app components, building code, applying migrations or planning courses with prerequisites.

---

### Q2. When does a topological order exist?

**Answer**

Exactly when the dependency graph has no cycles, which is called a directed acyclic graph, or DAG. If A depends on B and B depends on A, neither can go first, so no valid order exists. If there are no cycles, there's always at least one task with no unmet dependencies to start with, and removing it leaves another graph without cycles, so an order can always be built.

---

### Q3. What is the in-degree of a node?

**Answer**

The in-degree of a node is the number of edges pointing into it. In a dependency graph, it's the number of dependencies the task is still waiting for. A task with in-degree 0 is ready to run. Kahn's algorithm works by lowering a task's in-degree each time one of its dependencies finishes, and starting the task when it reaches 0.

---

### Q4. Can a graph have more than one topological order?

**Answer**

Yes, usually. Whenever two tasks don't depend on each other, directly or indirectly, either can come first. For example, if C needs A and B, both "A, B, C" and "B, A, C" are valid. That freedom is what lets independent tasks run in parallel, but it also means the order an algorithm picks can vary unless you add a deterministic tie-break.

---

### Q5. Give two examples of topological sorting in mobile development.

**Answer**

App startup: components such as logging, crypto, networking and authentication must start in dependency order; AndroidX App Startup resolves initializers' declared dependencies this way. Build systems: Gradle and Xcode compile modules and run tasks in an order where each comes after what it depends on. Others include database migrations, installing content packages that depend on each other, and executing multi-step AI agent plans.

---

## Intermediate

### Q1. Explain Kahn's algorithm and its complexity.

**Answer**

Compute every node's in-degree (number of dependencies) and put all nodes with in-degree 0 into a queue. Repeatedly take a node from the queue, append it to the order, and decrement the in-degree of every node that depends on it; any node that reaches 0 joins the queue. When the queue is empty, the order is complete if it contains every node. Each node enters and leaves the queue once, and each edge decrements one in-degree once, so it's O(V + E) time and O(V + E) space for the dependants lists and counts.

---

### Q2. How does Kahn's algorithm detect a cycle?

**Answer**

Nodes in a cycle each wait for another node in the cycle, so their in-degrees never reach 0 and they never enter the queue, and neither do nodes that depend on them. When the queue empties, the order contains fewer nodes than the graph. The nodes left with positive in-degree are the cycle plus anything downstream of it. To report the exact cycle, run three-color DFS over those leftover nodes and reconstruct the back edge's path. In a build or test, that report should fail loudly with the names involved.

---

### Q3. How does the DFS-based topological sort work?

**Answer**

Run DFS following edges from each node to the nodes that depend on it, and append a node to a list when it finishes, meaning after all its dependants are fully explored. Reverse that list: every node now appears before all of its dependants, because it finished after them. Use three colors so an edge to a gray node (one still on the current path) reports a cycle. It's O(V + E). Kahn's algorithm is often preferred for schedulers because it naturally gives levels and doesn't recurse, while the DFS version fits when you're already doing a DFS.

---

### Q4. How do you find which tasks can run in parallel?

**Answer**

Assign levels: a task with no dependencies is level 0, and every other task is one more than the highest level among its dependencies. Tasks in the same level can't depend on each other, so they can run concurrently once earlier levels finish. Kahn's algorithm produces levels naturally if you process the ready queue one batch at a time. Level barriers are simple but conservative; a completion-driven scheduler, which starts each task the moment its own dependencies finish, achieves the theoretical best, the critical-path time. Either way, parallel tasks must be safe to run concurrently (no shared mutable state, thread-safe APIs).

---

### Q5. What is the critical path, and how do you compute it?

**Answer**

With durations on tasks, the critical path is the longest chain of dependent tasks by total duration, and its length is the minimum time to finish everything, even with unlimited parallelism. Compute it in topological order: each task's earliest finish is its duration plus the latest finish among its dependencies; the maximum over all tasks is the total, and following the latest-finishing dependency backwards gives the path. In the SDK example, the critical path Logger → Crypto → Network → Auth → PaymentSheet takes 190 ms, versus 240 ms sequential. Tasks off the path have slack, so optimizing them doesn't help; that's where this calculation saves engineering time.

---

## Senior

### Q1. How would you order and parallelize app startup initializers?

**Answer**

Have each initializer declare its dependencies (AndroidX App Startup's `dependencies()`, or an equivalent registry on iOS and Flutter), build the graph at startup or build time, and validate it: unknown names, self-dependencies and cycles fail a unit test. Run initializers with a completion-driven Kahn's scheduler: start every ready initializer, and when one finishes, start any dependants whose dependencies are now all complete. Keep main-thread-only work on the main thread, run I/O-heavy initializers concurrently on background dispatchers or task groups, and defer anything not needed for the first screen. Instrument each initializer's duration and report the critical path in startup traces, so optimization targets the chain that sets the time. Note that App Startup itself runs initializers sequentially on the main thread, so parallelism needs your own scheduler.

---

### Q2. Why might startup order differ between runs or platforms, and how do you prevent it?

**Answer**

When several tasks are ready at once, Kahn's algorithm can take them in any order, and implementations often fill the queue by iterating a hash map. Swift's `Dictionary` iteration order can change between runs, `HashMap` order isn't a contract on the JVM, and different platforms use different structures, so the order varies. With parallel execution, completion order also varies with timing. Varying order turns hidden dependencies (a task that reads state another task sets but doesn't declare it) into intermittent bugs. Prevent it with a deterministic tie-break (declaration order or a priority queue keyed by priority and name), declare every real dependency, and run tests that randomize the order of independent tasks to flush out undeclared ones.

---

### Q3. A circular dependency between modules crashes the app on launch. How do you catch it before release?

**Answer**

Make dependency declarations machine-readable (DI modules, startup initializers, Gradle or Swift Package modules) and run a topological sort over them in a unit test or a build step on every pull request. On a cycle, fail with the full cycle path, found with three-color DFS, so the author sees exactly which modules to untangle. Also add a startup smoke test on CI devices or emulators, because some dependencies only appear at runtime (lazy service locators), and log cycle detections as non-fatal errors in internal builds. Fixing cycles usually means extracting the shared piece into a lower-level module or inverting a dependency through an interface.

---

### Q4. How would you execute an AI agent's multi-step plan with dependencies?

**Answer**

Have the planner output steps with explicit dependencies and expected inputs, then validate the plan as a graph: every referenced step exists, no cycles (model-generated plans can be inconsistent), and a cap on the number of steps. Execute with a completion-driven Kahn's scheduler: run all ready tool calls concurrently, feed results into dependants, and start them as their inputs arrive, which brings latency down to the plan's critical path. On failure, cancel dependants of the failed step (and only those), and either re-plan or return a partial answer. Enforce budgets on total steps, tokens and time, log the executed graph for debugging, and track plan validity and latency metrics per model version.

---

### Q5. What are the pitfalls of running tasks in parallel just because the graph allows it?

**Answer**

The graph only knows declared dependencies. Undeclared shared state (two initializers writing the same preferences file, or both touching a non-thread-safe SDK) becomes a race when they run concurrently. Some APIs must run on the main thread, so "parallel" tasks still serialize there. Too much concurrency at startup competes for CPU, disk and network on low-end devices, which can make the critical path slower, not faster. And parallelism can't beat the critical path, so a mostly chain-shaped graph gains little. Mitigate by declaring all dependencies, marking thread requirements per task, limiting concurrency, and measuring startup on low-end devices before and after.

---

## Staff Engineer

### Q1. Design a startup framework for a large app with many teams contributing initializers.

**Answer**

Each initializer is a small unit with a name, declared dependencies, a thread requirement (main or background), a priority class (needed for first frame, needed soon, deferrable) and a timeout. A build step collects them into a graph, validates names, rejects cycles with the full path, and enforces layering rules (feature initializers can't be dependencies of core ones). At runtime, a completion-driven scheduler starts ready initializers with bounded concurrency, runs only first-frame work before the first screen, and defers the rest until after it or until idle. Every initializer reports its duration, and startup traces include the critical path. Budgets: startup time per device tier, with per-initializer budgets owned by teams, enforced by CI performance tests. Observability: production startup metrics by version and per-initializer timings. New initializers start in the deferrable class unless justified, and changes roll out with startup regression gates.

---

### Q2. Design a workflow scheduler for nightly settlement jobs with retries and deadlines.

**Answer**

Define jobs and dependencies declaratively, versioned with the code, and validate them as a DAG at deploy time. Each run is keyed by settlement date and is idempotent, so retries are safe. The scheduler starts jobs whose dependencies have succeeded, with concurrency limits per resource (database, bank APIs), retries transient failures with backoff, and on a permanent failure halts only that job's downstream subgraph while independent branches continue. It computes the critical path from historical durations and projects the finish time during the run, alerting early if the payout deadline is at risk. Observability: per-job duration and status, projected versus actual completion, and data quality checks between stages. Changes to the pipeline graph go through review and a dry run against the previous day's inputs before going live.

---

### Q3. Design curriculum tooling that keeps prerequisite graphs valid as many teachers edit them.

**Answer**

Store courses and prerequisite edges with versions, and validate every edit transactionally before it's saved: unknown courses, self-prerequisites and cycles are rejected, and the editor shows the exact cycle found by DFS, so the teacher understands why. For each published curriculum, compute levels (the minimum number of terms) and flag changes that lengthen the critical path, since they affect students' timelines. Students' plans are derived from the graph plus their completed courses, by running Kahn's algorithm from their current state, so edits propagate without manual updates, and courses that become newly locked are surfaced rather than silently changed. Observability: rejected edits, plan changes after edits, and student-reported conflicts. Large curriculum changes go through a draft and review step and are published at term boundaries.

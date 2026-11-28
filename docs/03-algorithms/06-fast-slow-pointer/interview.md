# Fast & Slow Pointer — Interview Questions

## Beginner

1. What is the fast and slow pointer technique?
2. How do you detect a cycle in a linked list?
3. How do you find the middle of a linked list in one pass?
4. What does it mean for a linked list to have a cycle, and why is that a problem?
5. What is the time and space complexity of Floyd's cycle detection?

## Intermediate

1. Why are the fast and slow pointers guaranteed to meet if there is a cycle?
2. How do you find the node where the cycle begins?
3. How do you find the length of the cycle?
4. Compare Floyd's algorithm with using a visited set.
5. How do you find the kth node from the end of a list in one pass?

## Senior

1. Where do single-successor cycles appear in real mobile apps, and how would you guard against them?
2. Why must you compare nodes by identity rather than equality, and what goes wrong with Kotlin data classes on a cyclic list?
3. How does a cyclic linked list relate to retain cycles in Swift?
4. When is running Floyd from every node the wrong choice?
5. How would you stop an AI agent from looping?

## Staff Engineer

1. Design validation for remote-config-driven flows (onboarding, checkout, routing) across platforms.
2. Design runtime safeguards for any code that follows links: redirects, fallbacks, reply chains.
3. How would you build observability to catch cyclic or runaway structures in production?

---

# Model Interview Answers

## Beginner

### Q1. What is the fast and slow pointer technique?

**Answer**

It means walking through a linked structure with two pointers that move at different speeds, usually one step and two steps at a time. If the structure loops, the fast pointer eventually catches up with the slow one from behind; if it ends, the fast pointer reaches the end first. The same idea finds the middle of a list, because when the fast pointer reaches the end, the slow pointer is halfway. It uses only two references, so it needs O(1) extra memory.

---

### Q2. How do you detect a cycle in a linked list?

**Answer**

Start two pointers at the head. In each step, move the slow pointer one node and the fast pointer two nodes. If the fast pointer (or the node after it) becomes null, the list ends, so there's no cycle. If the two pointers ever point to the same node, the list has a cycle. This is Floyd's algorithm; it takes O(n) time and O(1) memory.

---

### Q3. How do you find the middle of a linked list in one pass?

**Answer**

Move a slow pointer one node at a time and a fast pointer two nodes at a time, starting together at the head. When the fast pointer reaches the end, the slow pointer has travelled half as far, so it's at the middle. For an even number of nodes, the exact loop condition decides whether you get the first or second middle. It takes one pass and no extra memory, so you don't need to count the nodes first.

---

### Q4. What does it mean for a linked list to have a cycle, and why is that a problem?

**Answer**

A cycle means some node's `next` points back to an earlier node, so following `next` never reaches the end. Any loop that walks the list "until the end" runs forever, which hangs the thread, drains the battery or crashes when memory runs out. In an app, that can be a frozen screen or a downloader that never finishes. Cycles usually come from bugs or bad data, such as a content edit that points a lesson back to an earlier one.

---

### Q5. What is the time and space complexity of Floyd's cycle detection?

**Answer**

Time is O(n): with a tail of μ nodes and a loop of λ nodes, the pointers meet within about μ + λ steps, and μ + λ is at most the number of nodes. Finding the entrance takes μ more steps and measuring the loop λ more. Space is O(1), because it stores only two pointers. Each step evaluates "next" three times, so it does a few times more work than a single walk, but far less memory than a visited set.

---

## Intermediate

### Q1. Why are the fast and slow pointers guaranteed to meet if there is a cycle?

**Answer**

The fast pointer enters the loop first and can never leave it. Once the slow pointer also enters, consider the distance from the fast pointer forward to the slow pointer around the loop. Each step, slow moves 1 and fast moves 2, so that distance shrinks by exactly 1. A distance that decreases by 1 at a time must reach 0, and it can't skip over 0, so they land on the same node within λ steps of the slow pointer entering the loop. With a speed difference of 2 or more, the gap could jump past 0, which is why the speeds are 1 and 2.

---

### Q2. How do you find the node where the cycle begins?

**Answer**

After the pointers meet, move one pointer back to the head, leave the other at the meeting point, and advance both one step at a time; where they meet is the entrance. The proof: if the tail has μ nodes and they met a steps into the loop, slow took μ + a steps and fast took 2(μ + a), and fast's extra μ + a steps are whole laps, so μ + a = kλ. Then μ = kλ − a, so walking μ steps from the meeting point lands exactly at the entrance, the same place the head pointer reaches after μ steps. This phase takes O(μ) time and O(1) space.

---

### Q3. How do you find the length of the cycle?

**Answer**

Take any node known to be in the cycle, such as the meeting point or the entrance, and walk forward one step at a time, counting, until you return to that node. The count is the loop length λ. This takes O(λ) time and O(1) space. Together with the entrance, it describes the whole "rho" shape: a tail of μ nodes leading into a loop of λ nodes.

---

### Q4. Compare Floyd's algorithm with using a visited set.

**Answer**

A visited set records each node as you walk and stops at the first repeat, which is also the cycle entrance; it's simple and does one step per node, but needs O(n) memory and hashable nodes. Floyd needs O(1) memory and nothing from the nodes beyond `next` and an identity test, but takes a few more steps and needs a second phase for the entrance. In a Node test on a 1,000,000-node chain, Floyd took about 2.5 ms with two integers, while a `Set` took about 68 ms and about 20 MB. If nodes have small integer IDs, a flag array is as fast as Floyd and uses n bytes. Choose Floyd when memory is tight, the sequence is implicit (a function), or you can't store per-node data.

---

### Q5. How do you find the kth node from the end of a list in one pass?

**Answer**

Use two pointers at the same speed with a fixed gap. Move a lead pointer k nodes ahead; if it runs out first, the list is shorter than k. Then move the lead and trail pointers together, one step each, until the lead falls off the end. The trail pointer is then k nodes from the end. It takes one pass and O(1) memory, compared with two passes if you first count the nodes.

---

## Senior

### Q1. Where do single-successor cycles appear in real mobile apps, and how would you guard against them?

**Answer**

Anywhere data names "the next thing": next-lesson links in course content, autoplay next-episode, onboarding or checkout flows defined by remote config, URL redirect maps, payment gateway fallbacks, reply-to chains in chat, ledger reversal links, and hand-written linked queues. Guard in two layers. First, validate when the data enters the system: a content import or config load checks every chain (Floyd for one chain, a coloring pass for many) and rejects bad data, keeping the last known good version. Second, at runtime, any loop that follows links has a step cap and reports a non-fatal error if it's hit, so unknown bugs become alerts instead of hangs. Also make cyclic data impossible to construct where you can, for example by storing an ordered list instead of next pointers.

---

### Q2. Why must you compare nodes by identity rather than equality, and what goes wrong with Kotlin data classes on a cyclic list?

**Answer**

Cycle detection asks whether two pointers refer to the same node. Equality asks whether two nodes have the same contents, and two different nodes can hold equal values (two lessons titled "Revision"), which would report a false cycle. In Kotlin, `==` calls `equals`, so use `===` for nodes; in Swift use `===`; in Dart use `identical`. Data classes make it worse: their generated `equals`, `hashCode` and `toString` include all properties, including `next`, so on a cyclic list calling `toString()` (for example in a log statement or the debugger) or `hashCode()` recurses around the loop until a `StackOverflowError`. Use plain classes for linked nodes, or exclude `next` from generated members by declaring it outside the primary constructor.

---

### Q3. How does a cyclic linked list relate to retain cycles in Swift?

**Answer**

Swift frees a class instance when its reference count drops to zero. In a linked list with strong `next` references, each node is retained by the previous one. If the last node points back to an earlier node, the nodes in the loop retain each other, so even after the app releases the head, their counts never reach zero and they leak. That's the same retain cycle problem as a view controller and a closure capturing `self` strongly. You can detect it with Xcode's Memory Graph Debugger or Instruments' Leaks, and with Floyd's algorithm (using `===`) in code. Fix it by breaking the loop before releasing, using `weak` or `unowned` for back references where the design allows, or representing the chain as value-type data (IDs plus a dictionary) instead of an object graph.

---

### Q4. When is running Floyd from every node the wrong choice?

**Answer**

When you're validating many chains that share nodes. Floyd checks one starting point with O(1) memory, but it remembers nothing between runs, so chains that merge into a long common tail get re-walked from every head. With 50,000 lessons where 25,000 entry points lead into a 25,000-lesson main sequence, per-node Floyd took about 314 million steps and about 1 second in a Node test. A single coloring pass (new, on the current path, done) visits each node once and stops whenever it reaches a node already proven safe: 50,000 steps and about 5 ms. The O(n) state is tiny compared with the data. So use Floyd for a single chain or an implicit sequence, and a coloring pass for bulk validation; for graphs with multiple successors, use DFS with the same three colors.

---

### Q5. How would you stop an AI agent from looping?

**Answer**

An agent that plans, calls tools and observes results can get stuck repeating the same actions. Use two guards. First, repeated-state detection: compute a compact fingerprint of each step (the tool name, normalized arguments and a summary of the result), keep recent fingerprints in a small set, and stop or change strategy when one repeats. Floyd's algorithm applies in principle if transitions are deterministic, but model outputs vary and states are large, so a bounded set of hashes is more practical. Second, a hard budget on steps, tokens and wall-clock time per request, which catches near-loops that never repeat exactly. When either triggers, return a graceful answer, log the trace for analysis, and track loop rates per prompt and model version so regressions show up in dashboards.

---

## Staff Engineer

### Q1. Design validation for remote-config-driven flows (onboarding, checkout, routing) across platforms.

**Answer**

Define flows in a schema where each step names its successors, and validate in three places. In the config pipeline, a server-side validator checks that every referenced step exists, every flow from every entry point terminates (coloring pass), and required steps (consent, payment confirmation) are reachable; invalid configs can't be published. On the device, a shared validation spec (with the same test fixtures run on Android, iOS, Flutter and web) re-checks the config at load, because clients may receive configs from caches or older pipelines; on failure they keep the last known good version or the bundled default and report it. At runtime, the flow engine caps steps per session. Version every config, roll out by percentage with automatic rollback if flow completion drops, and alert on validation failures and on sessions that hit the step cap.

---

### Q2. Design runtime safeguards for any code that follows links: redirects, fallbacks, reply chains.

**Answer**

Provide one small shared utility per platform, for example `followChain(start, next, maxSteps)`, that every link-following loop must use, enforced by code review and a lint rule against hand-written `while (next != null)` loops over external data. It applies a step cap (sized from real data: far above normal chain lengths), optionally runs Floyd so it can report "loop" separately from "too long", and returns a typed result rather than throwing on the UI thread. Each failure emits a non-fatal event with the chain type and start key, and the caller decides the fallback (show the original URL, stop the breadcrumb, use the default gateway). For payments, combine this with a cap on attempts per payment and one idempotency key across fallbacks, so a loop can't create duplicate charges. Track event rates per chain type and app version, and alert on spikes.

---

### Q3. How would you build observability to catch cyclic or runaway structures in production?

**Answer**

Instrument the places where structures are built and walked. Emit counters when validators reject data (config loads, content imports), when runtime chain walks hit their caps, and when agents stop for repeated states, each tagged with the structure type, source version and app version. For memory, track retained-object signals: LeakCanary in debug and internal builds on Android, the Memory Graph Debugger and Leaks in iOS testing, and in production, app memory high-water marks and out-of-memory termination rates by version, which reveal leaks such as retain cycles. Add watchdogs for long main-thread stalls (ANR rates on Android, hang reports on iOS) and sample stack traces, since infinite loops show up there. Dashboards compare new releases against the previous one during staged rollout, with alerts that pause the rollout when loop or hang rates rise.

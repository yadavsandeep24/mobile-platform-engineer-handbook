# Topological Sort — Homework

## Exercise 1

EduVerse's coding course has these lessons and prerequisites:

| Lesson | Requires |
| ------ | -------- |
| Intro | — |
| Variables | Intro |
| Loops | Variables |
| Functions | Variables |
| Lists | Loops |
| Project | Functions, Lists |

Run Kahn's algorithm (taking ready lessons in the order listed). Show the in-degrees, the queue after each step and the final order. Then group the lessons into levels. How many levels are there, and what do they mean?

## Exercise 2

A content editor saves these prerequisites: A requires nothing; B requires A and D; C requires B; D requires C; E requires A. Run Kahn's algorithm. Which lessons get ordered, which are stuck, and what is the actual cycle?

## Exercise 3

Using the graph from Exercise 1, run DFS along "is required by" edges (from each lesson to the lessons that require it), starting from lessons in the listed order. Record the finish order, reverse it, and check that the result is a valid topological order. Is it the same as Kahn's order?

## Exercise 4

PayFlow's nightly pipeline: Close ledger (20 min) → Reconcile (45 min) and Compute fees (15 min), both after Close → Create payouts (25 min), after both → Reports (10 min), after Payouts. Compute every job's earliest finish time, the critical path, the minimum total time, and the time if run one after another.

## Exercise 5

(a) How many valid topological orders does this graph have: C requires A and B; D requires C? (b) PayFlow's SDK wants a **deterministic** order: among ready components, always start the alphabetically smallest. Components: Config (no dependencies), Crash (none), Auth, Analytics and Network (each requires Config). What order results, and what data structure replaces the queue?

---

# Model Homework Answers

### Exercise 1

Initial in-degrees: Intro 0, Variables 1, Loops 1, Functions 1, Lists 1, Project 2. Queue: [Intro].

| Taken | In-degree changes | Queue after |
| ----- | ----------------- | ----------- |
| Intro | Variables 0 | Variables |
| Variables | Loops 0, Functions 0 | Loops, Functions |
| Loops | Lists 0 | Functions, Lists |
| Functions | Project 1 | Lists |
| Lists | Project 0 | Project |
| Project | — | — |

**Order:** Intro, Variables, Loops, Functions, Lists, Project. All 6 ordered: no cycle.

**Levels:** 0 Intro · 1 Variables · 2 Loops, Functions · 3 Lists · 4 Project. **5 levels**: Loops and Functions can be studied in parallel, and no plan can take fewer than 5 sessions, because Intro → Variables → Loops → Lists → Project is a chain of 5.

---

### Exercise 2

In-degrees: A 0, B 2 (A, D), C 1 (B), D 1 (C), E 1 (A). Queue: [A].

* Take **A**: B drops to 1, E drops to 0. Queue: [E].
* Take **E**: no dependants. Queue empty.

Ordered: **A, E** (2 of 5). Stuck: **B, C, D**, each still waiting on one dependency.

The cycle: B requires D, D requires C, C requires B, so **B → C → D → B** in "is required by" terms (B before C before D before B). Kahn's algorithm reports the stuck set; to show the exact loop to the editor, run three-color DFS over the stuck lessons. Here every stuck lesson is in the cycle; in general, the stuck set also includes lessons that merely depend on a cycle.

---

### Exercise 3

"Is required by" edges: Intro → Variables; Variables → Loops, Functions; Loops → Lists; Functions → Project; Lists → Project.

DFS from Intro: Intro → Variables → Loops → Lists → Project. Project has no dependants: **finish Project**, then **Lists**, then **Loops**. Back at Variables, visit Functions: Project is already finished, so **finish Functions**, then **Variables**, then **Intro**.

Finish order: Project, Lists, Loops, Functions, Variables, Intro.
**Reversed:** Intro, Variables, Functions, Loops, Lists, Project.

Check every requirement: Variables after Intro ✓, Loops and Functions after Variables ✓, Lists after Loops ✓, Project after Functions and Lists ✓. It's valid, but **different** from Kahn's order (Functions comes before Loops here). Both are correct: a DAG usually has many topological orders.

---

### Exercise 4

Earliest finish = own duration + latest finish among dependencies, computed in topological order:

| Job | Depends on | Finish (min) |
| --- | ---------- | -----------: |
| Close | — | 20 |
| Reconcile | Close | 20 + 45 = 65 |
| Fees | Close | 20 + 15 = 35 |
| Payouts | Reconcile, Fees | max(65, 35) + 25 = 90 |
| Reports | Payouts | 90 + 10 = **100** |

* **Critical path:** Close → Reconcile → Payouts → Reports, **100 minutes**.
* **One after another:** 20 + 45 + 15 + 25 + 10 = **115 minutes**.

Running Fees in parallel with Reconcile saves 15 minutes. Fees has 30 minutes of slack (it finishes at 35 but isn't needed until 65), so optimizing it gains nothing. To finish sooner, speed up Reconcile, the longest job on the critical path.

---

### Exercise 5

**(a)** A and B have no dependencies and must both come before C, then D. They can appear in either order: **A, B, C, D** and **B, A, C, D**. **2 valid orders.**

**(b)** Replace the queue with a **min-heap** (priority queue) ordered by name:

* Ready: {Config, Crash}. Take **Config** (smallest). Auth, Analytics and Network become ready.
* Ready: {Analytics, Auth, Crash, Network}. Take **Analytics**, then **Auth**, then **Crash**, then **Network**.

Order: **Config, Analytics, Auth, Crash, Network**, the same on every run and every platform. The heap makes each step O(log V), so the whole sort is O(V log V + E) instead of O(V + E), which is negligible for startup-sized graphs.

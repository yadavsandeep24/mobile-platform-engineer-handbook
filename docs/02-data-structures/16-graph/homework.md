# Graph — Homework

## Exercise 1

An undirected graph has edges A–B, A–C, B–D, C–D, D–E. Write its adjacency list and adjacency matrix. What is each vertex's degree?

## Exercise 2

Run BFS on the graph from Exercise 1 starting at A, visiting neighbors in alphabetical order. Give the visit order and each vertex's distance from A. Then run DFS from A (alphabetical order) and give its visit order.

## Exercise 3

A teacher defines these prerequisites (X → Y means X must come before Y): Intro → Arrays, Arrays → Trees, Trees → Graphs, Graphs → Arrays, Intro → Strings. Is there a valid course order? Find the cycle using the white/gray/black method.

## Exercise 4

Run Dijkstra from S on this directed graph and give the final distances and the shortest path to T: S→A (2), S→B (5), A→B (1), A→C (6), B→C (2), C→T (1), B→T (7).

## Exercise 5

PayFlow has 2 million accounts with an average of 3 links each (undirected). Estimate the memory for an adjacency matrix stored as bits, and for CSR arrays using 4-byte integers. Which would you use, and why?

---

# Model Homework Answers

### Exercise 1

Adjacency list:

```
A: B, C
B: A, D
C: A, D
D: B, C, E
E: D
```

Adjacency matrix (1 = edge):

| | A | B | C | D | E |
| --- | - | - | - | - | - |
| A | 0 | 1 | 1 | 0 | 0 |
| B | 1 | 0 | 0 | 1 | 0 |
| C | 1 | 0 | 0 | 1 | 0 |
| D | 0 | 1 | 1 | 0 | 1 |
| E | 0 | 0 | 0 | 1 | 0 |

Degrees: A 2, B 2, C 2, D 3, E 1 (sum 10 = 2 × 5 edges).

---

### Exercise 2

**BFS from A:**

| Dequeued | Enqueued | Queue after |
| -------- | -------- | ----------- |
| A | B, C | B, C |
| B | D | C, D |
| C | — (D already seen) | D |
| D | E | E |
| E | — | empty |

Visit order: **A, B, C, D, E**. Distances: A 0, B 1, C 1, D 2, E 3.

**DFS from A:** A → B → D → C (from D; A already visited) → back to D → E. Visit order: **A, B, D, C, E**.

---

### Exercise 3

DFS from Intro: Intro (gray) → Arrays (gray) → Trees (gray) → Graphs (gray) → edge Graphs → Arrays, and Arrays is **gray** → cycle **Arrays → Trees → Graphs → Arrays**.

There's no valid course order: Arrays requires Graphs (through the cycle), which requires Arrays. The teacher must remove one of the three edges — most likely Graphs → Arrays.

---

### Exercise 4

| Step | Settle | Distances after relaxing |
| ---- | ------ | ------------------------ |
| 1 | S (0) | A 2, B 5 |
| 2 | A (2) | B min(5, 3) = 3, C 8 |
| 3 | B (3) | C min(8, 5) = 5, T 10 |
| 4 | C (5) | T min(10, 6) = 6 |
| 5 | T (6) | — |

Final: S 0, A 2, B 3, C 5, T 6. Shortest path: **S → A → B → C → T** (2 + 1 + 2 + 1 = 6).

---

### Exercise 5

**Matrix:** (2 × 10⁶)² = 4 × 10¹² bits = 5 × 10¹¹ bytes ≈ **500 GB**. Impossible.

**CSR:** each undirected link appears in both endpoints' lists. 2 million accounts × 3 links each = 6 million adjacency entries (3 million distinct links stored in both directions) × 4 bytes = 24 MB, plus an offsets array of 2,000,001 × 4 bytes ≈ 8 MB. Total ≈ **32 MB**.

Use CSR (or adjacency lists) — and on the server, not on phones. The graph is sparse (each account touches 3 of 2 million others), so a matrix is almost entirely empty.

# BFS — Homework

## Exercise 1

EduVerse's referral graph (undirected): Asha–Ben, Asha–Chen, Ben–Dev, Chen–Dev, Chen–Esha, Dev–Farah. Run BFS from Asha, visiting neighbours in alphabetical order. Show the queue after each node is processed, and give every student's distance.

## Exercise 2

Find the shortest route from `S` to `G` on this floor plan (`#` = wall; moves up, down, left, right), checking neighbours in the order right, down, left, up. Give the distance, the route and the distance of every reachable cell.

```
S . . #
# # . #
G . . .
```

## Exercise 3

A developer marks nodes visited when they're **dequeued** instead of when they're enqueued. On the square graph A–B, A–C, B–D, C–D, starting at A, how many times is each node enqueued? Why is this wasteful, and does it still give correct distances?

## Exercise 4

Two tutors sit at positions 0 and 5 on a row of 9 desks: `T . . . . T . . .`. Using multi-source BFS, find each desk's distance to the nearest tutor. Why is one multi-source BFS better than one BFS per tutor?

## Exercise 5

PayFlow can settle through these links, with fees in rupees: A → B (₹10), B → D (₹10), A → C (₹1), C → E (₹1), E → D (₹1). Which route does BFS choose from A to D, and what does it cost? What's the cheapest route, and which algorithm finds it?

---

# Model Homework Answers

### Exercise 1

| Processed | Newly discovered | Queue after |
| --------- | ---------------- | ----------- |
| Asha | Ben, Chen | Ben, Chen |
| Ben | Dev | Chen, Dev |
| Chen | Esha (Dev already discovered) | Dev, Esha |
| Dev | Farah | Esha, Farah |
| Esha | — | Farah |
| Farah | — | (empty) |

Distances: **Asha 0, Ben 1, Chen 1, Dev 2, Esha 2, Farah 3**. Dev is discovered from Ben first; when Chen also links to Dev, Dev is already marked, so it's not enqueued again. Each student is enqueued once and each link examined twice (undirected): O(V + E).

---

### Exercise 2

BFS distances (only reachable cells):

| Distance | Cells |
| -------: | ----- |
| 0 | (0,0) S |
| 1 | (0,1) |
| 2 | (0,2) |
| 3 | (1,2) |
| 4 | (2,2) |
| 5 | (2,3), (2,1) |
| 6 | (2,0) G |

The shortest route has **6 steps**: (0,0) → (0,1) → (0,2) → (1,2) → (2,2) → (2,1) → (2,0). The walls in row 1 force the route right, down through the single gap at (1,2), and back left along row 2. The cell (1,3) and (0,3) are walls, so (2,3) is a dead end.

---

### Exercise 3

With marking on dequeue:

* Process A: enqueue B and C (2 enqueues; queue B, C).
* Process B: enqueue A? No, A is already marked. Enqueue D (queue C, D).
* Process C: D isn't marked yet (it's only in the queue), so **D is enqueued again** (queue D, D).
* Process D: mark it. Then the second D is dequeued and skipped.

Total enqueues: A once, B once, C once, **D twice**: 5 instead of 4. Distances are still correct, because the first copy of D to be dequeued came from the earliest level. But on dense graphs and grids the duplicates add up: on a 200 × 200 grid, marking on dequeue caused 79,601 enqueues instead of 40,000. Marking on enqueue keeps each node in the queue at most once, which bounds the queue at O(V).

---

### Exercise 4

Enqueue both tutors at distance 0, then expand left and right:

| Desk | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| ---- | - | - | - | - | - | - | - | - | - |
| Distance | 0 | 1 | 2 | 2 | 1 | 0 | 1 | 2 | 3 |

Desks 2 and 3 are both 2 away from their nearest tutor (desk 2 from the left tutor, desk 3 from the right one).

One BFS per tutor costs O(k × (V + E)) for k tutors, then a minimum per desk. Multi-source BFS costs a single O(V + E): both "ripples" spread at once, and each desk is claimed by whichever reaches it first, which is the nearest tutor by construction.

---

### Exercise 5

BFS counts **hops**, not rupees. From A, it reaches B and C at hop 1, then D (from B) and E (from C) at hop 2. It stops with **A → B → D: 2 hops, ₹20**.

The cheapest route is **A → C → E → D: 3 hops, ₹3**.

**Dijkstra's algorithm** finds it: it always expands the node with the lowest total cost so far, using a priority queue. Here it settles C (₹1), then E (₹2), then D (₹3), long before the ₹10 edge to B could matter. BFS is only correct when every edge costs the same; with real fees it would overpay on every settlement routed this way.

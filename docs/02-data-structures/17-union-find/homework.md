# Union-Find — Homework

## Exercise 1

Start with 6 elements (0–5), each in its own set. Using union by size (on ties, attach the second root under the first) and no path compression, perform: `union(0, 1)`, `union(2, 3)`, `union(0, 2)`, `union(4, 5)`, `union(3, 5)`. Show the `parent` array after each operation and the final number of groups.

## Exercise 2

Starting from the final state of Exercise 1, call `find(5)` with full path compression. Which parent pointers change?

## Exercise 3

Use union-find to decide whether this undirected graph has a cycle, and identify the edge that closes it: edges (1, 2), (2, 3), (4, 5), (3, 4), (5, 2).

## Exercise 4

Run Kruskal's algorithm on these edges and give the minimum spanning tree and its total weight: (A, B, 3), (A, C, 1), (B, C, 7), (B, D, 5), (C, D, 2), (D, E, 7), (C, E, 6).

## Exercise 5

Explain the bug in this connectivity check, give an example where it fails, and fix it.

```kotlin
fun connected(a: Int, b: Int): Boolean = parent[a] == parent[b]
```

---

# Model Homework Answers

### Exercise 1

| Operation | Roots and sizes | parent |
| --------- | --------------- | ------ |
| start | — | [0, 1, 2, 3, 4, 5] |
| `union(0, 1)` | 1 under 0 (size 2) | [0, 0, 2, 3, 4, 5] |
| `union(2, 3)` | 3 under 2 (size 2) | [0, 0, 2, 2, 4, 5] |
| `union(0, 2)` | roots 0, 2 tie → 2 under 0 (size 4) | [0, 0, 0, 2, 4, 5] |
| `union(4, 5)` | 5 under 4 (size 2) | [0, 0, 0, 2, 4, 4] |
| `union(3, 5)` | roots 0 (size 4), 4 (size 2) → 4 under 0 (size 6) | [0, 0, 0, 2, 0, 4] |

Final: **1 group** containing all six elements.

---

### Exercise 2

`find(5)` follows 5 → 4 → 0 (root). Path compression points every node on the path directly at the root: `parent[5]` changes from 4 to **0**. `parent[4]` is already 0. New array: `[0, 0, 0, 2, 0, 0]`. (Element 3 still points to 2, because it wasn't on this path.)

---

### Exercise 3

| Edge | find(u), find(v) | Action |
| ---- | ---------------- | ------ |
| (1, 2) | 1, 2 | union |
| (2, 3) | 1, 3 | union |
| (4, 5) | 4, 5 | union |
| (3, 4) | 1, 4 | union |
| (5, 2) | 1, 1 | **same set → cycle** |

The edge **(5, 2)** closes the cycle 2 → 3 → 4 → 5 → 2.

---

### Exercise 4

Sorted edges: (A, C, 1), (C, D, 2), (A, B, 3), (B, D, 5), (C, E, 6), (B, C, 7), (D, E, 7).

| Edge | Connected already? | Action |
| ---- | ------------------ | ------ |
| A–C 1 | no | take |
| C–D 2 | no | take |
| A–B 3 | no | take |
| B–D 5 | yes (B–A–C–D) | skip |
| C–E 6 | no | take |
| B–C 7 | yes | skip |
| D–E 7 | yes | skip |

Tree: A–C, C–D, A–B, C–E. Total weight: 1 + 2 + 3 + 6 = **12**.

---

### Exercise 5

It compares **parents**, not **roots**. Two elements in the same group can have different parents when the tree has more than one level, so the check returns false for connected elements.

Example: after `union(0, 1)` and `union(2, 3)` and then `union(0, 2)` (union by size, no compression), `parent = [0, 0, 0, 2]`. Elements 1 and 3 are connected, but `parent[1] = 0` and `parent[3] = 2`, so the check returns false.

```kotlin
fun connected(a: Int, b: Int): Boolean = find(a) == find(b)
```

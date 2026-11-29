# DFS — Homework

## Exercise 1

PayFlow's app has this screen tree (children in order):

```
App → Home, Pay
Home → Banner, Feed
Feed → Row1, Row2
Pay → Keypad
```

List the **pre-order** and **post-order** of a recursive DFS from `App`, and the number of views in each subtree. Which order do you need to compute the subtree counts, and why?

## Exercise 2

EduVerse's prerequisite graph (an edge means "requires") is: Physics → Calculus, Calculus → Algebra, Algebra → Trig, Trig → Calculus, Stats → Algebra. Run three-color DFS starting from Physics. Show when each course turns gray and black, find the cycle, and explain why Stats → Algebra alone would not be a cycle.

## Exercise 3

A seat map marks occupied seats as 1:

```
0 1 1 0
0 1 0 0
0 0 0 1
1 0 1 1
```

Using DFS flood fill with up/down/left/right neighbours, how many groups of adjacent occupied seats are there, and how large is each? What is the time complexity for an R × C grid?

## Exercise 4

The recursive `subtreeSizes` (post-order) can overflow the stack on deep trees. Write an **iterative** version that computes the size of every subtree using an explicit stack, without recursion.

## Exercise 5

PayFlow links accounts that share a device: `u1–u2`, `u2–u3`, `u4–u5`, `u6–u6x`, and account `u7` shares nothing. Use DFS to find the clusters. How does the algorithm differ from Exercise 2, given that these links are undirected?

---

# Model Homework Answers

### Exercise 1

* **Pre-order:** App, Home, Banner, Feed, Row1, Row2, Pay, Keypad.
* **Post-order:** Banner, Row1, Row2, Feed, Home, Keypad, Pay, App.

| View | Subtree size |
| ---- | -----------: |
| Banner, Row1, Row2, Keypad | 1 each |
| Feed | 3 |
| Pay | 2 |
| Home | 5 |
| App | 8 |

Subtree sizes need **post-order**: a view's count is 1 plus its children's counts, so the children must be finished first. Post-order lists every view after all of its descendants, exactly when its total becomes known. O(n) time; the recursion is 4 levels deep here.

---

### Exercise 2

| Event | Colors |
| ----- | ------ |
| Enter Physics | Physics gray |
| Enter Calculus | + Calculus gray |
| Enter Algebra | + Algebra gray |
| Enter Trig | + Trig gray |
| Trig → Calculus: **Calculus is gray** | back edge: cycle |

The cycle, recovered from parent links Trig → Algebra → Calculus, is **Calculus → Algebra → Trig → Calculus**. Physics leads into the cycle but isn't part of it.

If the search continued (for example, to report every problem), Trig, Algebra, Calculus and Physics would turn black, and then DFS from Stats would follow Stats → Algebra and find Algebra **black**: already finished, so not a cycle. Stats merely requires a course that was fully explored. With only "visited / not visited", Stats → Algebra would look exactly like Trig → Calculus, which is why directed cycle detection needs the third color.

---

### Exercise 3

Scan cells row by row; each unvisited occupied cell starts a flood fill:

* Start at (0, 1): fills (0, 1), (0, 2), (1, 1): **size 3**.
* Start at (2, 3): fills (2, 3), (3, 3), (3, 2): **size 3**.
* Start at (3, 0): **size 1**.

**3 groups**, of sizes 3, 3 and 1. Every cell is visited once and checks 4 neighbours: **O(R × C)** time, O(R × C) space for the visited marks (or O(1) extra if you may overwrite the grid). Use an explicit stack: on a large, fully occupied grid, recursive flood fill can go R × C levels deep.

---

### Exercise 4

Push each node twice: once to **enter** (push its children) and once to **exit** (sum its children, which are all finished by then).

```kotlin
fun subtreeSizesIterative(root: ContentNode): Map<ContentNode, Long> {
    val size = HashMap<ContentNode, Long>()
    val stack = ArrayDeque<Pair<ContentNode, Boolean>>()     // (node, exiting?)
    stack.addLast(root to false)
    while (stack.isNotEmpty()) {
        val (node, exiting) = stack.removeLast()
        if (exiting) {
            size[node] = node.bytes + node.children.sumOf { size.getValue(it) }
        } else {
            stack.addLast(node to true)                       // come back after the children
            node.children.forEach { stack.addLast(it to false) }
        }
    }
    return size
}
```

The exit entry is pushed **before** the children, so it's popped only after all of them (and their subtrees) are finished, which is exactly post-order. Each node is pushed twice and each child summed once: O(n) time, O(n) heap space, and no recursion. (Because `ContentNode` is a data class, two identical nodes would share a map key; key by identity or by an ID if that can happen.)

---

### Exercise 5

Build an adjacency list with each link in **both** directions, then run DFS from every unvisited account:

* From u1: u1, u2, u3 → **cluster {u1, u2, u3}**.
* From u4: **{u4, u5}**.
* From u6: **{u6, u6x}**.
* From u7: **{u7}** (alone).

Differences from Exercise 2:

* Links are **undirected**, so each is stored both ways, and the question is "which nodes are connected", not "is there a directed cycle".
* A visited set (two states) is enough. In an undirected graph every link leads back to the node you came from, so cycle detection would have to ignore the parent edge; for clustering, cycles don't matter at all.
* Each DFS run marks one **connected component**. Total time O(V + E). If links arrive continuously, Union-Find maintains the clusters incrementally instead of re-running DFS.

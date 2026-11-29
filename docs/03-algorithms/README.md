# Volume 3 – Algorithms

> *"A data structure is where you keep things. An algorithm is how you avoid looking at most of them."*

Volume 1 explained how memory, the CPU and complexity analysis work. Volume 2 built the data structures a mobile app keeps its data in. This volume teaches the **algorithms** that work on that data: the repeatable patterns behind fast search, sorting, scheduling, dependency resolution, offline sync and on-device AI.

Every chapter follows the same 21-section structure as the rest of the book. It starts from a real EduVerse (EdTech) or PayFlow (FinTech) problem, explains why the technique exists and how it works step by step, verifies its complexity, and then shows it in Kotlin, Dart, Android, Flutter, iOS and React Native code. Worked examples and performance figures were checked by running them.

## Chapters

| Chapter | Pattern | Use it when |
| ------- | ------- | ----------- |
| [25. Binary Search](./01-binary-search/README.md) | Halve a sorted search space every step | Data is sorted, or a yes/no question flips exactly once |
| [26. Sorting](./02-sorting/README.md) | Put data in order, stably and in O(n log n) | Lists must be displayed, merged, deduplicated or searched |
| [27. Sliding Window](./03-sliding-window/README.md) | Maintain a running answer over a moving range | Rate limits, rolling averages, "longest/shortest stretch that…" |
| [28. Two Pointers](./04-two-pointers/README.md) | Move two indexes through data in one pass | Sorted pairs, merging, in-place filtering, palindromes |
| [29. Prefix Sum](./05-prefix-sum/README.md) | Precompute running totals for O(1) range queries | Repeated sums over ranges: balances, usage, scores |
| [30. Fast & Slow Pointer](./06-fast-slow-pointer/README.md) | Two pointers at different speeds | Cycle detection, finding the middle, loops in redirect chains |
| [31. DFS](./07-dfs/README.md) | Go deep first, then backtrack | Trees, view hierarchies, connected components, cycle checks |
| [32. BFS](./08-bfs/README.md) | Explore level by level | Shortest paths in unweighted graphs, nearest-first searches |
| [33. Topological Sort](./09-topological-sort/README.md) | Order tasks so dependencies come first | Startup initialization, build graphs, course prerequisites |
| [34. Backtracking](./10-backtracking/README.md) | Try, check, undo | Generating combinations under constraints: schedules, puzzles |
| [35. Greedy](./11-greedy/README.md) | Take the locally best choice | Interval scheduling, change-making with safe coin systems, batching |
| [36. Dynamic Programming](./12-dynamic-programming/README.md) | Reuse answers to overlapping subproblems | Optimal choices that greedy gets wrong: diffs, budgets, paths |

Each chapter comes with interview questions (18, with model answers), homework (5 exercises with solutions), a revision sheet and a cheat sheet.

## Suggested Order

* **Read in order** if you're new to algorithms: each chapter builds on the ones before it. Binary search and sorting come first because many later patterns assume sorted data.
* **Preparing for coding interviews:** Binary Search → Two Pointers → Sliding Window → Prefix Sum → BFS → DFS → Dynamic Programming, then the rest.
* **Working on app architecture:** Topological Sort (startup and dependency graphs), BFS and DFS (navigation and view trees), and Greedy (scheduling and batching) are the most directly applicable.

## Foundations These Chapters Build On

* [Big O](../01-computer-science-foundations/04-big-o/README.md) and [Space Complexity](../01-computer-science-foundations/05-space-complexity/README.md) — how every algorithm here is measured
* [CPU Cache](../01-computer-science-foundations/02-cpu-cache/README.md) — why measured speed sometimes disagrees with Big O
* [Stack vs Heap](../01-computer-science-foundations/03-stack-vs-heap/README.md) — the call stack that recursion (DFS, backtracking, memoized DP) uses
* [Arrays](../02-data-structures/01-arrays/README.md), [Dynamic Arrays](../02-data-structures/02-dynamic-arrays/README.md) and [Linked List](../02-data-structures/03-linked-list/README.md) — the structures most of these algorithms run on
* [Queue](../02-data-structures/07-queue/README.md), [Heap](../02-data-structures/13-heap/README.md) and [Graph](../02-data-structures/16-graph/README.md) — the structures behind BFS, scheduling and topological sort

# Volume 2 – Data Structures

> *"Choosing a data structure is choosing which operations will be cheap."*

Volume 1 explained memory, caches, and complexity. This volume uses that foundation to build the data structures every mobile app depends on — from arrays and linked lists to hash maps, trees, heaps, tries, graphs, and union-find. Each chapter explains how the structure works inside, what its operations cost and why, and where it appears in Android, iOS, Flutter, and React Native code, with FinTech, EdTech, and AI examples.

## Chapters

| Chapter | Structure | Reach for it when |
| ------- | --------- | ----------------- |
| [8. Arrays](./01-arrays/README.md) | Contiguous, fixed-size storage | You need O(1) indexing and cache-friendly scans |
| [9. Dynamic Arrays](./02-dynamic-arrays/README.md) | Growable arrays with amortized appends | You need a list that grows — the default collection |
| [10. Linked List](./03-linked-list/README.md) | Nodes joined by `next` pointers | You insert or remove at known positions without shifting |
| [11. Doubly Linked List](./04-doubly-linked-list/README.md) | Nodes with `next` and `prev` | You need O(1) removal of a known node (LRU caches) |
| [12. Circular Linked List](./05-circular-linked-list/README.md) | A list whose last node links to the first | Round robin, rotation, and repeating cycles |
| [13. Stack](./06-stack/README.md) | Last in, first out | Undo, navigation back stacks, nested structure, DFS |
| [14. Queue](./07-queue/README.md) | First in, first out | Work in arrival order: outboxes, uploads, BFS |
| [15. Deque](./08-deque/README.md) | Both ends open | Bounded histories and sliding-window calculations |
| [16. HashMap](./09-hashmap/README.md) | Key → value in O(1) average | Lookups by ID, caches, idempotency keys |
| [17. HashSet](./10-hashset/README.md) | Unique elements, O(1) membership | Deduplication, "seen" tracking, set algebra |
| [18. TreeMap](./11-treemap/README.md) | Sorted keys in a balanced tree | Neighbor and range queries: next class, fee tiers |
| [19. TreeSet](./12-treeset/README.md) | Sorted unique elements | Interval conflicts, ordered unique data |
| [20. Heap](./13-heap/README.md) | Min or max always at the root | Top-k, running medians, merging sorted streams |
| [21. Priority Queue](./14-priority-queue/README.md) | Serve the most urgent first | Schedulers, download managers, retry timers |
| [22. Trie](./15-trie/README.md) | Strings as shared character paths | Autocomplete, prefix search, longest-prefix match |
| [23. Graph](./16-graph/README.md) | Vertices and edges | Prerequisites, navigation, fraud rings, routes |
| [24. Union-Find](./17-union-find/README.md) | Disjoint sets that merge | Incremental connectivity, deduplication, clustering |

Each chapter comes with interview questions (18, with model answers), homework (5 exercises with solutions), a revision sheet, and a cheat sheet.

## How to Read This Volume

Read Chapters 8–15 in order: arrays and linked lists are the building blocks for stacks, queues, and deques. The hash-based structures (16–17), the sorted structures (18–19), and heaps (20–21) can then be read in any order. Tries, graphs, and union-find (22–24) draw on everything before them.

When you finish, continue with [Volume 3 – Algorithms](../03-algorithms/README.md), which puts these structures to work.

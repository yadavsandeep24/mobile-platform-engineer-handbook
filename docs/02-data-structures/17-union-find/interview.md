# Union-Find — Interview Questions

## Beginner

1. What is union-find?
2. What do `find` and `union` do?
3. How do you check whether two elements are connected?
4. How is union-find stored in memory?
5. Give two real uses of union-find.

## Intermediate

1. Why can a naive union-find be O(n) per operation?
2. What is union by size (or rank), and what does it guarantee?
3. What is path compression?
4. How do you detect a cycle in an undirected graph with union-find?
5. How does Kruskal's algorithm use union-find?

## Senior

1. What does O(α(n)) mean, and why is it called "effectively constant"?
2. When would you choose union-find over BFS or DFS for connected components?
3. Why can't union-find delete links, and how do production systems cope?
4. How do you attach and maintain metadata for each group?
5. What are super-connectors, and why are they dangerous in account-linking systems?

## Staff Engineer

1. Design a real-time account-linking service for fraud detection.
2. Design contact deduplication for a payments app with hundreds of millions of users.
3. How would you deduplicate a large question bank or retrieval corpus using embeddings and union-find?

---

# Model Interview Answers

## Beginner

### Q1. What is union-find?

**Answer**

Union-find, also called disjoint-set union (DSU), is a data structure that keeps track of elements split into non-overlapping groups. It supports merging two groups and finding which group an element belongs to, both in effectively constant time with standard optimizations. It's used whenever groups only grow by merging, such as accounts linked by shared devices or contacts linked by shared phone numbers.

---

### Q2. What do `find` and `union` do?

**Answer**

`find(x)` returns the representative of x's group — the root of the tree x belongs to — by following parent pointers. `union(a, b)` merges the groups containing a and b by finding both roots and making one the parent of the other; if they already share a root, nothing changes. Every group has exactly one representative at any moment, although which element it is can change after unions.

---

### Q3. How do you check whether two elements are connected?

**Answer**

Call `find` on both and compare the results: they're connected (in the same group) exactly when `find(a) == find(b)`. Comparing parents directly (`parent[a] == parent[b]`) is a common mistake — two elements in the same group can have different parents if the tree has more than one level. With optimizations, the check costs effectively O(1).

---

### Q4. How is union-find stored in memory?

**Answer**

Usually as two integer arrays: `parent[i]` holds the parent of element i (a root is its own parent), and `size[i]` (or `rank[i]`) holds the size of the tree rooted at i, used to keep trees balanced. Elements are numbered 0 to n − 1; non-integer IDs are mapped to indexes with a hash map. There are no node objects, so it's very compact — about 8 bytes per element with 32-bit integers.

---

### Q5. Give two real uses of union-find.

**Answer**

Fraud detection, where accounts sharing devices, cards, or phone numbers are merged into groups, and a payment is checked against its group's risk; and Kruskal's minimum spanning tree algorithm, which uses union-find to skip edges that would create cycles. Others include merging duplicate contacts, clustering near-duplicate documents, tracking connected regions in games, and image segmentation.

---

## Intermediate

### Q1. Why can a naive union-find be O(n) per operation?

**Answer**

If `union` always attaches the first root under the second without considering size, a sequence like union(1, 2), union(2, 3), union(3, 4), … can build a single chain. `find` on the deepest element then follows n − 1 parent pointers, and each union calls find, so operations become O(n) and n operations O(n²). Balancing by size or rank and compressing paths prevent this.

---

### Q2. What is union by size (or rank), and what does it guarantee?

**Answer**

When merging two trees, attach the root of the smaller tree (by element count, or by rank — an upper bound on height) under the root of the larger one. An element's depth increases only when its tree is merged into a tree at least as large, which at least doubles the size of the tree containing it; that can happen at most log₂ n times. So every tree has height O(log n), and `find` is O(log n) even without path compression.

---

### Q3. What is path compression?

**Answer**

During `find(x)`, after locating the root, make every node on the path from x to the root point directly to the root. Future finds on any of those nodes take one step. It can be done with a second pass, recursively, or with one-pass variants such as path halving (point each node to its grandparent). It changes only tree shapes, not group membership. Combined with union by size, it gives O(α(n)) amortized time.

---

### Q4. How do you detect a cycle in an undirected graph with union-find?

**Answer**

Start with every vertex in its own set and process edges one at a time. For edge (u, v), if `find(u) == find(v)`, u and v are already connected by other edges, so this edge closes a cycle. Otherwise, union them. Processing all edges takes O(E α(V)). This only works for undirected graphs; directed cycles need DFS with gray/black coloring or Kahn's algorithm.

---

### Q5. How does Kruskal's algorithm use union-find?

**Answer**

Kruskal builds a minimum spanning tree by sorting all edges by weight and considering them from cheapest to most expensive. For each edge, it checks with union-find whether the endpoints are already connected; if not, it takes the edge and unions the endpoints; if they are, it skips the edge because it would create a cycle. It stops after V − 1 edges. Sorting costs O(E log E), and the union-find work is nearly linear.

---

## Senior

### Q1. What does O(α(n)) mean, and why is it called "effectively constant"?

**Answer**

α(n) is the inverse of the Ackermann function, which grows extraordinarily fast; its inverse therefore grows extraordinarily slowly. With union by size or rank plus path compression, any sequence of m operations on n elements costs O(m α(n)) — Tarjan proved this bound, and that it's tight. α(n) is at most 4 for any n that could exist in practice (far beyond the number of atoms in the universe), so each operation costs a small constant number of array accesses. It's amortized: an individual find can take longer, but the average over a sequence is bounded.

---

### Q2. When would you choose union-find over BFS or DFS for connected components?

**Answer**

Choose union-find when edges arrive incrementally and connectivity is queried between arrivals — re-running BFS or DFS after every new edge would cost O(V + E) each time, while union-find handles each edge and query in near-constant time. It's also simpler and more memory-efficient when you only need group membership, not paths. Choose BFS/DFS when the graph is static and processed once, when you need the actual paths or the order of discovery, or when edges can be deleted.

---

### Q3. Why can't union-find delete links, and how do production systems cope?

**Answer**

A union merges two trees and forgets which edge caused it; path compression further rewires pointers. When a link is removed, there's no record of whether other links still hold the group together, so the structure can't split it correctly. Fully dynamic connectivity algorithms exist but are complex. Production systems keep the durable source of truth as a log or table of links with timestamps, rebuild union-find periodically (for example nightly) from links still valid, and use the incremental structure between rebuilds — accepting that an expired link may keep groups merged until the next rebuild. For short-lived links, time-bucketed structures or rebuilding per time window work too.

---

### Q4. How do you attach and maintain metadata for each group?

**Answer**

Store group-level data in arrays (or maps) indexed by the root: size, count of flagged members, earliest creation date, total transaction volume. During `union`, combine the two roots' values into the surviving root — add counts, OR flags, take minimums — and ignore the absorbed root's slot afterwards. Read metadata only via `find(x)`, never at non-root indexes, which hold stale values. Choose operations that combine associatively and commutatively, because the order of unions isn't controlled.

---

### Q5. What are super-connectors, and why are they dangerous in account-linking systems?

**Answer**

A super-connector is a linking attribute shared by a huge number of unrelated accounts — a carrier-grade NAT IP address, a corporate Wi-Fi network, a default device ID from a buggy SDK, or a popular phone model. Unioning on it merges millions of innocent accounts into one giant group, so one fraudster's flag contaminates everyone and the signal becomes useless. Defend by measuring each attribute's frequency and skipping or down-weighting attributes above a threshold, using only high-precision link types for union, and monitoring the size of the largest group — a sudden jump usually means a new super-connector.

---

## Staff Engineer

### Q1. Design a real-time account-linking service for fraud detection.

**Answer**

Ingest link events (device fingerprint, card hash, phone, payout account, each with a timestamp and type) from a stream into a durable link store. A linking service maps entity IDs to integer indexes and maintains union-find in memory, partitioned or sharded if needed, with root metadata such as group size, flagged count, growth rate, and newest account age. Filter super-connectors by attribute frequency before unioning. Expose a low-latency API — "group features for account X" — used by the payment risk engine at checkout, with a strict timeout and a safe default if the service is unavailable. Rebuild from the link store nightly to apply expiries and corrections, snapshot the structure for fast restarts, and replay events since the snapshot. Keep a graph store for analysts to see how accounts connect. Monitor largest-group size, rebuild duration, API latency, and precision and recall against confirmed fraud.

---

### Q2. Design contact deduplication for a payments app with hundreds of millions of users.

**Answer**

Deduplicate each user's own contacts on device: normalize phone numbers (E.164 via a library such as libphonenumber) and emails, union contacts that share any normalized key, and present merged people in the payee picker — a user's contact list is small enough that this runs in milliseconds and keeps contact data private. On the server, resolve normalized phone numbers to registered accounts (hashed, with the user's consent), and union only within one user's data unless policy allows cross-user linking. Handle shared family numbers by letting users split merged contacts, storing those overrides as "never union" constraints. Measure merge accuracy through user corrections, and track latency on low-end devices with large address books.

---

### Q3. How would you deduplicate a large question bank or retrieval corpus using embeddings and union-find?

**Answer**

Embed every item, then find candidate pairs without comparing all pairs: an approximate nearest-neighbor index (HNSW or IVF) returns each item's top neighbors above a similarity threshold, or MinHash with locality-sensitive hashing catches near-identical text. Union each pair that passes the threshold (optionally verified by a stricter check or a model), then group items by root to form clusters, and pick a canonical representative per cluster by quality, recency, or usage. Because union-find is transitive, chains of similar items can merge things that aren't directly similar, so cap cluster diameter by verifying members against the representative or use a stricter threshold. Run it as a batch job, store cluster IDs with each item, and re-run incrementally for new items by querying neighbors and unioning. Evaluate with labeled duplicate pairs and track retrieval diversity after deduplication.

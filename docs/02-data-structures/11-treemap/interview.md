# TreeMap — Interview Questions

## Beginner

1. What is a sorted map, and how is it different from a hash map?
2. What is the binary search tree property?
3. How do you search for a key in a binary search tree?
4. What are `floorKey` and `ceilingKey`?
5. Give three examples of mobile features that need a sorted map.

## Intermediate

1. Why can a binary search tree become slow, and what's the worst case?
2. What is a rotation, and why do balanced trees use them?
3. Compare `TreeMap`, `HashMap`, and a sorted array for lookups, updates, and range queries.
4. How do you delete a node with two children from a BST?
5. What does a range query cost in a balanced tree, and why?

## Senior

1. What are the red-black tree rules, and what guarantee do they give?
2. What goes wrong if a comparator is inconsistent with `equals`?
3. How do databases like SQLite implement sorted maps, and how does that affect Room or Core Data queries?
4. How would you implement sorted-map queries in Swift or JavaScript, which have no built-in sorted map?
5. How does Dart's `SplayTreeMap` differ from a red-black tree?

## Staff Engineer

1. Design time-versioned configuration (fees, exchange rates) so any past payment can be recomputed exactly.
2. Design offline paging for a chat or transaction history with millions of rows on the device.
3. How would you choose the data structure for a lookup table shared across Android, iOS, Flutter, and React Native clients?

---

# Model Interview Answers

## Beginner

### Q1. What is a sorted map, and how is it different from a hash map?

**Answer**

A sorted map stores key–value pairs with the keys kept in order, so it can answer questions about neighbors and ranges — the next key after x, the largest key before x, or all keys between a and b. A hash map scatters keys across buckets, so it answers only exact lookups, though faster: O(1) on average versus O(log n) for a balanced tree map like `TreeMap`. Iterating a sorted map always visits keys in order.

---

### Q2. What is the binary search tree property?

**Answer**

In a binary search tree, every node's left subtree contains only smaller keys, and its right subtree contains only larger keys. This holds at every node, not just the root. As a result, an in-order traversal — left subtree, node, right subtree — visits all keys in sorted order, and a search can discard one subtree at each step.

---

### Q3. How do you search for a key in a binary search tree?

**Answer**

Start at the root and compare the target with the node's key. If they're equal, you've found it; if the target is smaller, move to the left child; if larger, move to the right child. If you reach an empty child, the key isn't in the tree. The number of steps is at most the tree's height, which is about log₂ n in a balanced tree.

---

### Q4. What are `floorKey` and `ceilingKey`?

**Answer**

`floorKey(x)` returns the largest key less than or equal to x; `ceilingKey(x)` returns the smallest key greater than or equal to x. Either returns null if no such key exists. They work even when x itself isn't in the map. For example, with class start times 9:00, 10:30, and 11:15, at 10:40 the floor is 10:30 (the class in progress) and the ceiling is 11:15 (the next class).

---

### Q5. Give three examples of mobile features that need a sorted map.

**Answer**

A timetable widget showing the current and next class (floor and ceiling on start times); a transaction statement for a date range (range query); and video captions shown at the current playback time (floor on caption start times). Others include fee tiers by amount, exchange rates by timestamp, and paging chat history before a cursor.

---

## Intermediate

### Q1. Why can a binary search tree become slow, and what's the worst case?

**Answer**

Operations cost time proportional to the tree's height. If keys are inserted in sorted order — timestamps, auto-increment IDs — each new key becomes the right child of the previous one, and the tree turns into a linked list of height n. Search, insertion, and deletion then cost O(n). Self-balancing trees (red-black, AVL) restructure the tree as it changes so the height stays O(log n) regardless of insertion order.

---

### Q2. What is a rotation, and why do balanced trees use them?

**Answer**

A rotation relinks a parent and one of its children so the child moves up and the parent moves down, while preserving the BST ordering of all keys. A left rotation on a right-leaning chain 1 → 2 → 3 makes 2 the root with children 1 and 3, reducing the height from 3 to 2. Each rotation changes a constant number of pointers, so it's O(1). Balanced trees apply a few rotations after insertions and deletions to keep the height logarithmic.

---

### Q3. Compare `TreeMap`, `HashMap`, and a sorted array for lookups, updates, and range queries.

**Answer**

`HashMap`: O(1) average lookup and update, but floor, ceiling, and range queries require scanning everything (O(n)). `TreeMap`: O(log n) lookups and updates, and O(log n) neighbor queries and O(log n + k) ranges, with more memory per entry. A sorted array: O(log n) lookups and neighbor queries by binary search and O(log n + k) ranges with the least memory and best cache behavior, but O(n) insertion and deletion. Choose `HashMap` for exact lookups, `TreeMap` for ordered queries on changing data, and a sorted array for ordered queries on static data.

---

### Q4. How do you delete a node with two children from a BST?

**Answer**

Find the node's in-order successor — the smallest key in its right subtree, reached by going right once and then left as far as possible. Copy the successor's key and value into the node, then delete the successor from the right subtree; the successor has no left child, so removing it is the easy case (zero or one child). The in-order predecessor (the largest key in the left subtree) works equally well. A balanced tree then rebalances along the path.

---

### Q5. What does a range query cost in a balanced tree, and why?

**Answer**

O(log n + k), where k is the number of keys returned. Finding the first key in the range is a single root-to-leaf walk: O(log n). Each next key is the in-order successor; although a single successor step can take O(log n), walking k consecutive successors touches each tree edge at most twice, so the walk is O(k) amortized. Keys outside the range are never visited. A hash map needs O(n) for the same query.

---

## Senior

### Q1. What are the red-black tree rules, and what guarantee do they give?

**Answer**

Every node is red or black; the root is black; a red node never has a red child; and every path from a node to its null descendants contains the same number of black nodes. Together these mean the longest root-to-null path is at most twice the shortest, so the height is at most about 2 log₂(n + 1). Insertions and deletions restore the rules with recoloring and at most a few rotations, giving O(log n) worst-case operations. Java's `TreeMap` and many standard library sorted maps use red-black trees.

---

### Q2. What goes wrong if a comparator is inconsistent with `equals`?

**Answer**

A tree map uses only the comparator: if `compare(a, b) == 0`, it treats a and b as the same key. A comparator that compares only part of the key — say, payments by amount — makes two different payments of ₹500 collide, and the second `put` silently replaces the first. A comparator that isn't transitive or consistent (for example, one based on mutable fields or subtraction that overflows) can corrupt the tree's order so lookups fail. Always break ties on a unique field (`compareBy({ it.amount }, { it.id })`), avoid `a - b` comparisons, and keep keys immutable.

---

### Q3. How do databases like SQLite implement sorted maps, and how does that affect Room or Core Data queries?

**Answer**

SQLite stores tables and indexes as B-trees: each node holds many sorted keys and has many children, so the tree is shallow and each node fits a page on disk. An index on a column lets `WHERE col BETWEEN ? AND ?`, `ORDER BY col`, and `col < ? ORDER BY col DESC LIMIT n` run as an index seek plus an in-order scan — O(log n + k). Without an index, SQLite scans the whole table and sorts. In Room, declare indexes with `@Entity(indices = [...])`; check query plans with `EXPLAIN QUERY PLAN`; and use composite indexes that match your `WHERE` and `ORDER BY` columns. The same applies to Core Data's fetch indexes and Drift on Flutter.

---

### Q4. How would you implement sorted-map queries in Swift or JavaScript, which have no built-in sorted map?

**Answer**

For data that changes rarely, keep a sorted array and implement `lowerBound` (first index with value ≥ target) by binary search; ceiling is `a[lowerBound(t)]`, floor is the element before `lowerBound` of the first value greater than the target, and a range is the slice between two bounds. Insertions use `lowerBound` to find the position and are O(n) because of shifting, which is fine for thousands of items. For large, frequently updated data, use a well-tested tree or B-tree library, or push the queries to SQLite. Test binary search carefully — off-by-one errors and empty arrays are common bugs — ideally with property-based tests against a linear scan.

---

### Q5. How does Dart's `SplayTreeMap` differ from a red-black tree?

**Answer**

A splay tree has no balance rules. Instead, every access "splays" the accessed node to the root with a series of rotations. A single operation can take O(n), but any sequence of m operations costs O(m log n) — amortized O(log n) each. Recently and frequently accessed keys stay near the root, which helps workloads with locality. The trade-offs: even reads modify the tree (so it isn't safe to read from multiple threads without synchronization, though Dart isolates avoid shared memory), and worst-case latency for a single operation is higher than a red-black tree's.

---

## Staff Engineer

### Q1. Design time-versioned configuration (fees, exchange rates) so any past payment can be recomputed exactly.

**Answer**

Never update configuration in place. Store every version with an effective-from timestamp — and an effective-until, or derive it from the next version — in an append-only table indexed by (configKey, effectiveFrom). To find the configuration for a payment, run a floor query: the latest version with `effectiveFrom ≤ paymentTime`. Record the version ID on each payment as well, so recomputation doesn't depend on timestamps alone. Clients cache recent versions locally in a sorted structure and apply the same floor rule, but the server re-validates. Use server time, not device time. Schedule future versions in advance so changes take effect at exact times, and audit every version with its author. Monitor for payments priced with stale versions after a change.

---

### Q2. Design offline paging for a chat or transaction history with millions of rows on the device.

**Answer**

Store rows in SQLite (Room, Core Data, Drift) with a composite index on (conversationId, timestamp, id). Page with keyset (cursor) queries — `WHERE conversationId = ? AND (timestamp, id) < (?, ?) ORDER BY timestamp DESC, id DESC LIMIT 50` — which seek directly into the B-tree in O(log n) per page, unlike `OFFSET`, which skips rows one by one and slows down as you scroll. Include `id` as a tiebreaker so rows with the same timestamp aren't skipped or duplicated. Use Paging 3 or an equivalent with a remote mediator for server sync, and prune old rows or move them to cold storage. Measure query time per page and database size, and check plans with `EXPLAIN QUERY PLAN` in CI.

---

### Q3. How would you choose the data structure for a lookup table shared across Android, iOS, Flutter, and React Native clients?

**Answer**

Start from the queries: exact lookup only → a hash map; neighbor or range queries → sorted. Because Swift and JavaScript lack sorted maps, a sorted array plus binary search is the portable choice for ordered static data, and it's also the most compact and cache-friendly. Ship the table as versioned data (JSON or a compact binary format) sorted on the server, so clients don't sort at runtime, and write a shared specification of the lookup semantics (inclusive or exclusive bounds, tie-breaking) with a cross-platform test suite of golden inputs and outputs that every client runs. If the table is large or needs updates on device, use SQLite on all platforms instead. Monitor table version adoption and lookup failures.

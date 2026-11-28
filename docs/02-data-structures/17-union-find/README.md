# Chapter 24 – Union-Find

> **Volume 2 – Data Structures**
>
> *"Two questions, asked millions of times: are these together, and can we put them together?"*

---

## 1. Introduction

PayFlow's risk system watches link events stream in: account 0 and account 1 logged in from the same device; accounts 2 and 3 used the same card; account 1 and account 3 share a phone number. Each event connects two accounts — and, through them, everyone they were already connected to.

At checkout, the risk check asks one question: **is the paying account in the same group as an account already flagged for fraud?**

The [Graph](../16-graph/README.md) chapter could answer with BFS: traverse the component containing the account. But components here can hold thousands of accounts, and the question is asked on every payment while new links keep arriving. Re-traversing each time wastes nearly all the work.

**Union-find** — also called a **disjoint-set union (DSU)** — maintains a collection of non-overlapping groups under exactly two operations: **union** (merge the groups of two elements) and **find** (return a group's representative, so two elements are connected if their representatives match). With two simple optimizations, both run in effectively constant time. It's tiny — two integer arrays — and powers incremental connectivity, Kruskal's minimum spanning tree, contact deduplication, clustering, and image segmentation.

<!-- diagram: diagrams/01-linking.mmd -->
```mermaid
flowchart TB
    E1["link 0–1 · same device"] --> G
    E2["link 2–3 · same card"] --> G
    E3["link 1–3 · same phone"] --> G
    G["groups so far<br/>{0, 1, 2, 3}"] --> Q{"are 0 and 2<br/>connected?"}
    Q --> Y["yes · same group"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain the union-find operations and the forest-of-trees representation.
* Implement find and union with union by size (or rank) and path compression.
* Explain why the operations take nearly constant amortized time.
* Use union-find for incremental connectivity, cycle detection in undirected graphs, and Kruskal's algorithm.
* Apply it to fraud rings, contact merging, and clustering.
* Recognize its limits: no deletions and no listing of paths.

---

## 2. Why Was Union-Find Invented?

### The Problem: Dynamic Equivalence

Many problems maintain **equivalence classes** that only ever merge: "these two wires are electrically connected", "these two variables must have the same type", "these two accounts belong to the same person". Each new fact merges two classes, and the program frequently asks whether two items are in the same class.

### The Idea: A Forest of Parent Pointers

In 1964, Bernard Galler and Michael Fischer described representing each class as a tree in which every element points to a parent, and the root names the class. Finding the class means following parent pointers to the root; merging means pointing one root at the other.

### Making It Fast

Two refinements make the trees almost flat: **union by size/rank** (attach the smaller tree under the larger) and **path compression** (during find, point every visited node directly at the root). In 1975, Robert Tarjan proved that together they give an amortized cost of O(α(n)) per operation, where α is the inverse Ackermann function — a number no larger than 4 for any input that could ever exist.

> **Clarification:** Union-find only **merges** groups. It can't split them or remove a link once added; problems with deletions need other techniques.

---

## 3. Problem Statement

> **How can a program maintain groups that merge over time and answer "are these two in the same group?" in nearly constant time?**

### EduVerse

Merging duplicate student records that share a phone number or email; grouping students into study circles as they accept invites; clustering near-duplicate questions in the question bank.

### PayFlow

Linking accounts by shared devices, cards, and phone numbers; checking whether a payer is connected to a flagged account; merging the user's duplicate contacts before showing payees.

### Engineering Challenge

| Application     | Elements | Union when | Find answers |
| --------------- | -------- | ---------- | ------------ |
| Messaging App | Contacts | They share a phone or email | Same person? |
| Video Streaming | Accounts | Same household signals | Same household? |
| FinTech App | Accounts | Shared device, card, or phone | Connected to fraud? |
| EdTech App | Questions | Embeddings are near-identical | Duplicate question? |
| AI Assistant | Document chunks | High similarity | Same cluster? |

Engineers must decide:

* Do groups only merge, or can links be removed (union-find can't remove)?
* How are elements mapped to integer IDs?
* What metadata (size, flags) should each group carry?
* Is the structure in memory, persisted, or rebuilt periodically?

---

## 4. Internal Working

### The Operations

| Operation | Meaning |
| --------- | ------- |
| `makeSet(x)` | x starts in its own group |
| `find(x)` | Return the representative (root) of x's group |
| `union(a, b)` | Merge the groups of a and b |
| `connected(a, b)` | `find(a) == find(b)` |

<!-- diagram: diagrams/02-operations.mmd -->
```mermaid
flowchart TB
    F["find(x)"] --> R["representative (root)<br/>of x's set"]
    U["union(a, b)"] --> M["merge the two sets"]
    C["connected(a, b)"] --> Eq["find(a) == find(b)"]
```

### A Forest of Parent Pointers

Each element stores its **parent**; a root is its own parent. Each tree is one group, named by its root.

<!-- diagram: diagrams/03-forest.mmd -->
```mermaid
flowchart TB
    subgraph S1["set rooted at 0"]
        r0["0 · root"]
        n1["1"] --> r0
        n2["2"] --> r0
        n3["3"] --> n2
    end
    subgraph S2["set rooted at 4"]
        r4["4 · root"]
        n5["5"] --> r4
        n6["6"] --> r4
        n7["7"] --> n6
    end
    S1 ~~~ S2
```

### The Naive Version Can Be O(n)

If `union` always attaches the first root under the second, an unlucky order builds a chain, and `find` on the bottom element walks n − 1 links.

<!-- diagram: diagrams/04-naive-chain.mmd -->
```mermaid
flowchart TB
    a["1"] --> b["2"]
    b --> c["3"]
    c --> d["4"]
    d --> e["5 · root"]
    e ~~~ N["find(1) walks n − 1 links"]
```

### Optimization 1: Union by Size (or Rank)

Track each root's tree size and attach the **smaller** tree's root under the **larger** tree's root. An element's depth increases only when its tree is merged into one at least as large — so its tree at least doubles each time — which can happen at most log₂ n times. Tree height stays O(log n). Union by **rank** (an upper bound on height) works the same way.

<!-- diagram: diagrams/05-union-by-size.mmd -->
```mermaid
flowchart TB
    A["tree A · size 4"] --> U{"union"}
    B["tree B · size 2"] --> U
    U --> R["B's root under A's root<br/>size 6"]
    R --> H["a node's depth grows only when<br/>its tree at least doubles"]
```

### Optimization 2: Path Compression

During `find(x)`, after locating the root, point every node on the path from x directly at the root. Later finds on any of those nodes take one step. Path compression doesn't change which elements are in which group, only the shape of the trees.

<!-- diagram: diagrams/06-path-compression.mmd -->
```mermaid
flowchart TB
    subgraph Before["before find(3)"]
        b3["3"] --> b2["2"] --> b0["0 · root"]
    end
    subgraph After["after find(3)"]
        a3["3"] --> a0["0 · root"]
        a2["2"] --> a0
    end
    Before --> After
```

---

## 5. Union-Find Representation

```kotlin
class UnionFind(n: Int) {
    private val parent = IntArray(n) { it }      // each element starts as its own root
    private val size = IntArray(n) { 1 }          // valid only at roots
    var groups = n
        private set
}
```

| Field | Meaning |
| ----- | ------- |
| `parent[i]` | Parent of element i; `parent[i] == i` for roots |
| `size[r]` | Number of elements in the group rooted at r |
| `groups` | Number of distinct groups |

Two primitive arrays: 8 bytes per element with `Int` arrays, no objects. A million elements fit in about 8 MB.

### Mapping IDs to Indexes

Real elements are account IDs, phone numbers, or document hashes. Map each to a dense index the first time it appears (a `HashMap<String, Int>` plus a growing counter) and store per-group metadata — "contains a flagged account", "earliest signup date" — in arrays indexed by root, merged during union.

---

## 6. Step-by-Step Execution

Eight accounts (0–7) and seven link events, with union by size (ties: the second root goes under the first) and path compression.

```kotlin
fun find(x: Int): Int {
    var root = x
    while (parent[root] != root) root = parent[root]          // locate the root
    var node = x
    while (parent[node] != root) {                             // compress the path
        val next = parent[node]; parent[node] = root; node = next
    }
    return root
}

fun union(a: Int, b: Int): Boolean {
    var ra = find(a); var rb = find(b)
    if (ra == rb) return false                                 // already connected
    if (size[ra] < size[rb]) { val t = ra; ra = rb; rb = t }   // ra is the larger tree
    parent[rb] = ra
    size[ra] += size[rb]
    groups--
    return true
}
```

<!-- diagram: diagrams/07-trace.mmd -->
```mermaid
flowchart TB
    T1["union 0,1 → 1 under 0"] --> T2["union 2,3 → 3 under 2"]
    T2 --> T3["union 1,3 → roots 0, 2 · 2 under 0 · size 4"]
    T3 --> T4["union 4,5 → 5 under 4"]
    T4 --> T5["union 3,0 → same root · redundant link"]
    T5 --> T6["union 6,7 → 7 under 6"]
    T6 --> T7["union 5,7 → 6 under 4 · size 4"]
    T7 --> R["two groups: {0,1,2,3} · {4,5,6,7}"]
```

**Step 1:** `union(0, 1)`. Roots 0 and 1, sizes equal → attach 1 under 0. `parent = [0, 0, 2, 3, 4, 5, 6, 7]`.

**Step 2:** `union(2, 3)` → attach 3 under 2. `parent = [0, 0, 2, 2, 4, 5, 6, 7]`.

**Step 3:** `union(1, 3)`. `find(1)` = 0, `find(3)` = 2. Both trees have size 2 → attach 2 under 0; group {0, 1, 2, 3} has size 4. `parent = [0, 0, 0, 2, …]` — element 3 now sits two levels below the root.

**Step 4:** `union(4, 5)` → attach 5 under 4.

**Step 5:** `union(3, 0)`. `find(3)` walks 3 → 2 → 0 and **compresses**: `parent[3] = 0`. `find(0)` = 0. Same root → return false: this link is **redundant** — it would close a cycle.

**Step 6:** `union(6, 7)` → attach 7 under 6.

**Step 7:** `union(5, 7)`. `find(5)` = 4, `find(7)` = 6, sizes 2 and 2 → attach 6 under 4. Group {4, 5, 6, 7}.

**Step 8:** Two groups remain (`groups = 2`): {0, 1, 2, 3} and {4, 5, 6, 7}. `connected(1, 2)` → `find(1) = 0 == find(2) = 0` → true. `connected(3, 6)` → 0 ≠ 4 → false.

---

## 7. Time Complexity

| Version | find | union |
| ------- | ---: | ----: |
| Naive (no optimizations) | O(n) worst | O(n) worst |
| Union by size/rank only | O(log n) | O(log n) |
| Path compression only | O(log n) amortized | O(log n) amortized |
| Both | O(α(n)) amortized | O(α(n)) amortized |

### What α(n) Means

α(n), the inverse Ackermann function, grows so slowly that α(n) ≤ 4 for every n smaller than a number with far more digits than there are atoms in the universe. In practice, each operation costs a small constant number of array reads and writes.

<!-- diagram: diagrams/08-complexity.mmd -->
```mermaid
flowchart TB
    N["no optimization · O(n)"] --> S["union by size · O(log n)"]
    S --> P["+ path compression"]
    P --> A["O(α(n)) amortized<br/>α(n) ≤ 4 for n below 10^80"]
```

### Compared with Re-Traversing

| Task | Union-find | BFS/DFS each time |
| ---- | ---------: | ----------------: |
| Add a link | ≈ O(1) | O(1) to add, but answers go stale |
| Ask "connected?" | ≈ O(1) | O(V + E) |
| m links + q queries | ≈ O(m + q) | O(q × (V + E)) |

### Kruskal's Minimum Spanning Tree

Kruskal's algorithm connects all vertices at minimum total edge weight: sort edges by weight, then take each edge whose endpoints are in different sets (union them) and skip edges whose endpoints are already connected (they'd form a cycle). Sorting dominates: O(E log E).

<!-- diagram: diagrams/09-kruskal.mmd -->
```mermaid
flowchart TB
    S["sort edges by weight"] --> E1["A–C 1 · take"]
    E1 --> E2["B–D 1 · take"]
    E2 --> E3["B–C 2 · take"]
    E3 --> E4["D–E 3 · take"]
    E4 --> E5["A–B 4 · same set · skip"]
    E5 --> E6["C–D 5 · same set · skip"]
    E6 --> T["spanning tree cost 7"]
```

---

## 8. Space Complexity

| Aspect | Cost |
| ------ | ---- |
| n elements | O(n): `parent` + `size` arrays |
| ID → index map | O(n) when elements aren't already integers |
| Per-group metadata | O(n) arrays indexed by root |
| find (iterative) | O(1) extra |

A recursive `find` with path compression uses O(depth) stack — fine with union by size (depth ≤ log₂ n), but the iterative two-pass version above avoids recursion entirely.

---

## 9. Advantages and Risks

**Advantages:**

* Near-constant-time union and connectivity queries.
* Tiny memory footprint: two integer arrays.
* Handles links arriving incrementally, in any order.
* Simple to implement correctly in about 20 lines.

**Risks:**

* **No deletion** — removing a link (an expired device association) can't be undone; rebuild periodically.
* **No paths** — it says two elements are connected, not how.
* **Super-connectors** — a very common attribute (shared public Wi-Fi) merges unrelated groups.
* **Forgetting to call `find`** — comparing `parent[a] == parent[b]` instead of roots gives wrong answers.
* **Metadata at non-roots** — group data is valid only at the root.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Groups accounts linked by shared attributes and tracks whether a group contains a flagged account. */
class AccountLinker {
    private val index = HashMap<String, Int>()
    private val parent = ArrayList<Int>()
    private val size = ArrayList<Int>()
    private val flagged = ArrayList<Boolean>()

    private fun id(account: String): Int = index.getOrPut(account) {
        parent += parent.size; size += 1; flagged += false
        parent.size - 1
    }

    private fun find(x: Int): Int {
        var r = x
        while (parent[r] != r) r = parent[r]
        var n = x
        while (parent[n] != r) { val next = parent[n]; parent[n] = r; n = next }
        return r
    }

    fun link(a: String, b: String) {
        var ra = find(id(a)); var rb = find(id(b))
        if (ra == rb) return
        if (size[ra] < size[rb]) ra = rb.also { rb = ra }
        parent[rb] = ra
        size[ra] += size[rb]
        flagged[ra] = flagged[ra] || flagged[rb]          // merge metadata at the root
    }

    fun flag(account: String) { flagged[find(id(account))] = true }

    fun isRisky(account: String): Boolean = flagged[find(id(account))]
}

fun main() {
    val linker = AccountLinker()
    linker.link("acct-0", "acct-1")      // same device
    linker.link("acct-2", "acct-3")      // same card
    linker.flag("acct-3")
    println(linker.isRisky("acct-0"))    // false
    linker.link("acct-1", "acct-3")      // same phone
    println(linker.isRisky("acct-0"))    // true — now in a group with a flagged account
}
```

What happens internally:

* `id` maps account strings to dense indexes the first time they appear, growing the arrays.
* Each group's "contains a flagged account" bit lives at its root and is merged on union with a logical OR.
* `isRisky` is a find plus an array read — effectively O(1) per payment.

---

## 11. Dart Example

```dart
class UnionFind {
  UnionFind(int n)
      : _parent = List<int>.generate(n, (i) => i),
        _size = List<int>.filled(n, 1);
  final List<int> _parent;
  final List<int> _size;

  int find(int x) {
    while (_parent[x] != x) {
      _parent[x] = _parent[_parent[x]];   // path halving: point to grandparent
      x = _parent[x];
    }
    return x;
  }

  bool union(int a, int b) {
    var ra = find(a), rb = find(b);
    if (ra == rb) return false;
    if (_size[ra] < _size[rb]) (ra, rb) = (rb, ra);
    _parent[rb] = ra;
    _size[ra] += _size[rb];
    return true;
  }
}

void main() {
  // Study circles: invites accepted between students 0..5.
  final uf = UnionFind(6);
  for (final (a, b) in [(0, 1), (1, 2), (3, 4)]) {
    uf.union(a, b);
  }
  final circles = <int, List<int>>{};
  for (var s = 0; s < 6; s++) {
    circles.putIfAbsent(uf.find(s), () => []).add(s);
  }
  print(circles.values.toList());   // [[0, 1, 2], [3, 4], [5]]
}
```

* **Path halving** — pointing each visited node at its grandparent — is a one-pass variant of path compression with the same asymptotic guarantee.
* Grouping elements by `find` lists the final circles in O(n α(n)).

---

## 12. Android Example

```kotlin
data class Contact(val id: Int, val name: String, val phones: Set<String>, val emails: Set<String>)

/** Merges device contacts that share a phone number or email into people. */
fun mergeContacts(contacts: List<Contact>): List<List<Contact>> {
    val parent = IntArray(contacts.size) { it }
    fun find(x: Int): Int { var r = x; while (parent[r] != r) { parent[r] = parent[parent[r]]; r = parent[r] }; return r }
    fun union(a: Int, b: Int) { val ra = find(a); val rb = find(b); if (ra != rb) parent[rb] = ra }

    val firstOwner = HashMap<String, Int>()            // normalized phone/email → first contact index
    contacts.forEachIndexed { i, c ->
        val keys = c.phones.map { "p:" + it.filter(Char::isDigit).takeLast(10) } +
                   c.emails.map { "e:" + it.trim().lowercase() }
        for (key in keys) {
            val owner = firstOwner.putIfAbsent(key, i)
            if (owner != null) union(owner, i)
        }
    }
    return contacts.indices.groupBy(::find).values.map { idx -> idx.map(contacts::get) }
}
```

* Each normalized phone number or email maps to the first contact that had it; any later contact with the same key is unioned with that one, so transitive matches (A shares an email with B, B shares a phone with C) end up together.
* Normalization (digits only, last 10 digits, lowercase emails) matters as much as the algorithm. The contacts themselves come from `ContactsContract` after the user grants permission.
* This example uses path halving without union by size for brevity; the trees stay shallow enough for contact lists.

<!-- diagram: diagrams/11-contact-merge.mmd -->
```mermaid
flowchart TB
    c1["contact 1<br/>ravi@x.com"] ---|"email"| c2["contact 2<br/>ravi@x.com · +91 98…"]
    c2 ---|"phone"| c3["contact 3<br/>+91 98…"]
    c4["contact 4<br/>meera@y.com"]
    c3 ~~~ R["people: {1, 2, 3} · {4}"]
```

---

## 13. Flutter Example

```dart
import 'package:flutter/foundation.dart';

/// Tracks connected regions in a grid puzzle as tiles are placed (e.g., a learning game).
class RegionTracker extends ChangeNotifier {
  RegionTracker(this.rows, this.cols)
      : _parent = List<int>.generate(rows * cols, (i) => i),
        _placed = List<bool>.filled(rows * cols, false);
  final int rows, cols;
  final List<int> _parent;
  final List<bool> _placed;
  int regions = 0;

  int _find(int x) {
    while (_parent[x] != x) { _parent[x] = _parent[_parent[x]]; x = _parent[x]; }
    return x;
  }

  void place(int r, int c) {
    final i = r * cols + c;
    if (_placed[i]) return;
    _placed[i] = true;
    regions++;
    for (final (dr, dc) in const [(1, 0), (-1, 0), (0, 1), (0, -1)]) {
      final nr = r + dr, nc = c + dc;
      if (nr < 0 || nc < 0 || nr >= rows || nc >= cols || !_placed[nr * cols + nc]) continue;
      final a = _find(i), b = _find(nr * cols + nc);
      if (a != b) { _parent[b] = a; regions--; }      // two regions became one
    }
    notifyListeners();
  }
}
```

* Each tile placement checks four neighbors and merges regions in near-constant time, so the region count updates instantly however large the board is.
* Re-running a flood fill (BFS) after every placement would cost O(rows × cols) per move.

---

## 14. iOS Example

```swift
struct UnionFind {
    private var parent: [Int]
    private var size: [Int]
    private(set) var groups: Int

    init(_ n: Int) { parent = Array(0..<n); size = Array(repeating: 1, count: n); groups = n }

    mutating func find(_ x: Int) -> Int {
        var x = x
        while parent[x] != x { parent[x] = parent[parent[x]]; x = parent[x] }
        return x
    }

    @discardableResult
    mutating func union(_ a: Int, _ b: Int) -> Bool {
        var ra = find(a), rb = find(b)
        if ra == rb { return false }
        if size[ra] < size[rb] { swap(&ra, &rb) }
        parent[rb] = ra; size[ra] += size[rb]; groups -= 1
        return true
    }
}

// Kruskal: campus paths to lay with minimum total cost (A=0 … E=4).
let edges = [(0, 1, 4), (0, 2, 1), (1, 2, 2), (1, 3, 1), (2, 3, 5), (3, 4, 3)]
var uf = UnionFind(5)
var cost = 0
for (u, v, w) in edges.sorted(by: { $0.2 < $1.2 }) where uf.union(u, v) { cost += w }
print(cost, uf.groups)   // 7 1
```

* `find` is `mutating` because path halving rewrites `parent`; the struct's arrays are copy-on-write values.
* Kruskal takes A–C, B–D, B–C, and D–E (total 7) and skips A–B and C–D, whose endpoints are already connected.

---

## 15. React Native Example

```ts
/** Clusters near-duplicate questions given similar pairs (e.g., from embedding search). */
export function cluster(ids: string[], similarPairs: [string, string][]): string[][] {
  const index = new Map(ids.map((id, i) => [id, i] as const));
  const parent = Int32Array.from(ids, (_, i) => i);

  const find = (x: number): number => {
    while (parent[x] !== x) { parent[x] = parent[parent[x]]; x = parent[x]; }
    return x;
  };

  for (const [a, b] of similarPairs) {
    const ia = index.get(a), ib = index.get(b);
    if (ia === undefined || ib === undefined) continue;
    const ra = find(ia), rb = find(ib);
    if (ra !== rb) parent[rb] = ra;
  }

  const groups = new Map<number, string[]>();
  ids.forEach((id, i) => {
    const r = find(i);
    groups.set(r, [...(groups.get(r) ?? []), id]);
  });
  return [...groups.values()];
}

console.log(cluster(['q1', 'q2', 'q3', 'q4'], [['q1', 'q2'], ['q2', 'q3']]));
// [['q1', 'q2', 'q3'], ['q4']]
```

* `Int32Array` stores parents as packed 32-bit integers in one buffer, which is more compact than a regular array of numbers for large inputs.
* Transitivity is automatic: q1 ~ q2 and q2 ~ q3 put all three in one cluster, even though q1 and q3 were never compared.

<!-- diagram: diagrams/12-near-duplicates.mmd -->
```mermaid
flowchart TB
    P["similar pairs from<br/>embedding search"] --> U["union each pair"]
    U --> C["clusters = sets"]
    C --> K["keep one representative<br/>per cluster"]
```

---

## 16. FinTech Example

### Real-Time Ring Membership

PayFlow ingests link events (shared device, card, phone, payout account) and unions accounts as they arrive. Each root carries metadata: group size, whether it contains a flagged account, and the newest signup date. A payment from an account whose group contains a flagged account, or whose group grew by hundreds in a week, triggers step-up verification — at the cost of one `find` ([Design Decision Lab](#21-design-decision-lab)).

### Handling Expiry and Super-Connectors

* Links age out (a device is resold), but union-find can't delete. Rebuild the structure periodically — for example nightly — from links still valid, and use the incremental structure between rebuilds.
* Attributes shared by huge numbers of accounts (a carrier-grade NAT IP, a popular phone model) would merge unrelated people. Skip attributes whose frequency exceeds a threshold before unioning.

<!-- diagram: diagrams/10-redundant-edge.mmd -->
```mermaid
flowchart TB
    L["new link 3–0"] --> F{"find(3) == find(0)?"}
    F -->|"yes"| C["cycle · link adds<br/>no new connectivity"]
    F -->|"no"| M["union · groups merge"]
```

---

## 17. EdTech Example

| EduVerse feature | Union-find use |
| ---------------- | -------------- |
| Duplicate student records | Union records sharing phone or email |
| Study circles | Union on accepted invites; count groups |
| Duplicate questions | Union similar pairs into clusters |
| Puzzle and grid games | Track connected regions as tiles are placed |
| Campus cabling or paths plan | Kruskal's minimum spanning tree |

---

## 18. AI Example

* **Deduplicating training and retrieval data.** Embedding search or MinHash finds similar pairs; union-find turns pairs into clusters so each cluster keeps one representative — preventing the same passage from dominating retrieval results.
* **Entity resolution.** Knowledge-graph pipelines merge mentions that refer to the same entity ("Newton", "Isaac Newton", "Sir Isaac Newton") by unioning matched pairs.
* **Image segmentation.** Classic connected-component labeling and graph-based segmentation union neighboring pixels with similar values.
* **Hierarchical clustering.** Single-linkage clustering is Kruskal's algorithm stopped early: union the closest pairs until the desired number of clusters remains.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing contact sync, you would merge duplicate contacts that share a phone number or email with union-find. |
| **Stripe** | If designing fraud signals, you would maintain account groups linked by shared cards and check group flags at payment time. |
| **Razorpay** | If designing merchant risk, you would group merchants that share bank accounts or directors. |
| **Cashfree** | If designing payout checks, you would flag beneficiaries in the same group as known mule accounts. |
| **PhonePe** | If designing payee lists, you would collapse duplicate payees linked by UPI handle or phone number. |
| **Physics Wallah** | If designing a question bank, you would cluster near-duplicate questions from similar pairs. |
| **Teachmint** | If designing student import, you would merge duplicate records across classes by shared contact details. |

---

## 20. Architecture Insight

A Staff Engineer reaches for union-find when connectivity questions vastly outnumber structural changes, and **links only accumulate**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Incremental vs batch | Union-find — live answers | BFS/DFS batch — supports deletions |
| Deletions | Periodic rebuild | Fully dynamic connectivity (complex) |
| Paths | Not available | Graph traversal for explanations |
| Merge policy | Union everything | Skip super-connectors, weight link types |
| Location | In-memory service | Rebuilt from durable link log |

How experienced teams apply this:

* **Keep the durable truth as a log of links**, and rebuild union-find from it.
* **Store group metadata at roots** and merge it on union.
* **Filter low-signal links** before they merge everything into one giant group.
* **Use graph traversal separately** when analysts need to see *why* accounts are connected.

Experienced engineers ask:

> "Do links ever need to be removed — and if so, how often can we rebuild?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow processes millions of link events per day and runs a risk check on every payment: is the payer's account connected to any flagged account?

**Should the team:**

* **Option A** — Store links as a graph and run BFS from the payer's account on every payment to look for flagged accounts?
* **Option B** — Maintain union-find incrementally as links arrive, with a "contains flagged account" bit at each root, and answer each check with one `find`?

<!-- diagram: diagrams/13-incremental-decision.mmd -->
```mermaid
flowchart TB
    Start["millions of link events<br/>risk check per payment"] --> A
    Start --> B
    subgraph A["Option A — BFS per check"]
        A1["traverse the component<br/>every time"] --> A2["O(V + E) per check"]
    end
    subgraph B["Option B — union-find"]
        B1["union per link<br/>find per check"] --> B2["≈ O(1) each"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A gives exact, explainable answers, but every payment traverses the payer's entire component — thousands of accounts for a large ring — adding latency to checkout and load to the risk service, all to recompute an answer that rarely changes.

Option B pays a near-constant cost per link event and per payment. The flagged bit is merged on union, so the check is a `find` and an array read. Its limits are real — links can't be deleted, and it can't explain *how* two accounts connect — so the team rebuilds it nightly from currently valid links and keeps the graph for analysts who investigate flagged payments.

Production systems choose **Option B** for the real-time decision, alongside the graph for investigation.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* Union-find maintains disjoint groups with two operations: `find` (representative) and `union` (merge).
* Each group is a tree of parent pointers stored in an integer array; the root names the group.
* Union by size/rank keeps trees O(log n) tall; path compression flattens them during finds.
* Together they give O(α(n)) amortized time per operation — effectively constant.
* It answers incremental connectivity, detects cycles in undirected graphs, and drives Kruskal's algorithm.
* Group metadata lives at roots and merges on union.
* It can't delete links or report paths — rebuild periodically and keep a graph for explanations.

**Next chapters:** [Graph](../16-graph/README.md) · [HashMap](../09-hashmap/README.md) · [Binary Search](../../03-algorithms/01-binary-search/README.md)

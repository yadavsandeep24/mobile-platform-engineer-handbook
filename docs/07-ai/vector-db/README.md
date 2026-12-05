# Vector Databases

> **Volume 7 – AI**
>
> *"A vector database answers one question very fast: what is nearest to this?"*

---

## 1. Introduction

EduVerse's semantic search works beautifully in the prototype. It holds 20,000 lesson chunks, scores every one for each query, and returns results in a few milliseconds.

Then the content team imports every board's syllabus, in English and Hindi, plus teacher-uploaded notes. The index grows to **5 million chunks**. Each query now scores 5 million vectors of 768 numbers — billions of multiply-adds — and search takes seconds. On exam night, with thousands of students searching at once, the search servers fall over.

There's a second problem. Each school must only see its own teacher notes, and a grade 8 student shouldn't get grade 12 results. Filtering after scoring returns too few results; scoring everything before filtering is wasteful.

A **vector database** is a system built for this job. It stores vectors with their IDs and **metadata**, builds an **approximate nearest neighbour (ANN)** index so a query only examines a small fraction of the vectors, and supports filters, updates, deletes, persistence, and replication.

<!-- diagram: diagrams/01-why-index.mmd -->
```mermaid
flowchart TB
    Q["query vector"] --> B["brute force<br/>score all 5 M vectors"]
    Q --> I["ANN index<br/>visit a few thousand"]
    B --> B2["exact · too slow per query"]
    I --> I2["approximate · milliseconds<br/>recall slightly below 100%"]
```

This chapter builds on [Embeddings](../embeddings/README.md), which explains what the vectors mean and why exact search costs O(N·d).

### Learning Objectives

After completing this chapter, you will be able to:

* Explain why exact nearest-neighbour search doesn't scale, and what "approximate" gives up.
* Describe how HNSW, IVF, and product quantization work.
* Tune the recall-versus-latency trade-off with parameters such as `ef` and `nprobe`.
* Design metadata filtering and multi-tenant isolation correctly.
* Estimate index memory and handle updates, deletes, and rebuilds.
* Decide when you need a dedicated vector database — and when you don't.
* Search vector packs on Android and iOS without loading them into the heap.

---

## 2. Why Were Vector Databases Invented?

### The Problem: Nearest Neighbours in High Dimensions

Finding the closest point to a query is easy in two dimensions: tree structures such as **k-d trees** split space into regions and skip most of them. In hundreds of dimensions, these tricks stop working. Almost every region could contain the nearest point, so the tree ends up visiting nearly everything. This is one face of the **curse of dimensionality**.

The breakthrough was to accept an **approximate** answer: return the true nearest neighbours *most* of the time, in a tiny fraction of the time.

### How Vector Search Evolved

| Stage | Idea | Limitation |
| ----- | ---- | ---------- |
| **Exact scan, k-d trees** | Score everything, or partition space | Exact scans are O(N·d); trees degrade in high dimensions |
| **Locality-sensitive hashing (LSH)** | Hash functions that put similar vectors in the same bucket | Needs many hash tables for good recall; memory-hungry |
| **Quantization and IVF** (for example, product quantization, Jégou et al., 2011) | Cluster vectors; compress them into short codes | Recall depends on clustering quality and how many clusters are scanned |
| **Graph indexes: HNSW** (Malkov and Yashunin, 2016) | A layered graph where greedy hops reach the neighbourhood of the query fast | High memory; inserts are costlier than appends |
| **Vector databases** | ANN libraries plus CRUD, metadata filters, persistence, replication, and access control | Another system to operate |

<!-- diagram: diagrams/02-history.mmd -->
```mermaid
flowchart TB
    A["exact scan<br/>and k-d trees"] --> B["hashing: LSH<br/>buckets of similar vectors"]
    B --> C["quantization and IVF<br/>clusters + compressed codes"]
    C --> D["graph indexes: HNSW<br/>navigable small worlds"]
    D --> E["vector databases<br/>CRUD, filters, replicas"]
```

> **Clarification:** "Vector database" covers a spectrum: ANN libraries embedded in an app or service, extensions that add vector types and indexes to an existing database (for example, `pgvector` for PostgreSQL), search engines with vector fields, and dedicated vector database services. They share the same index ideas.

---

## 3. Problem Statement

> **How can a system find the nearest vectors among millions — in milliseconds, with filters, under constant updates — while making the accuracy it gives up visible and controllable?**

### EduVerse

Five million lesson chunks across boards, grades, and languages. Queries must be filtered by grade, language, and school (teacher notes are private to a school), return results within about 100 ms on the server, and include new lessons within minutes of publishing.

### PayFlow

PayFlow indexes help articles and resolved support tickets so agents can find similar past cases. Each merchant's tickets must be strictly isolated; deleted tickets (for example, after a data-erasure request) must disappear from search promptly.

### Engineering Challenge

| Application | Vectors | Hard requirement |
| ----------- | ------: | ---------------- |
| Messaging App | Per-user message history | Strict per-user isolation |
| Video Streaming | Lesson and video embeddings | Low latency "more like this" |
| FinTech App | Tickets and help articles | Tenant isolation, prompt deletes |
| EdTech App | Lesson chunks | Filters by grade and language |
| AI Assistant | RAG knowledge base | Freshness after updates |

Engineers must decide:

* Which index type, and with which parameters?
* How are filters and tenants enforced?
* How much memory does the index need, and where does it live?
* How are updates and deletes handled, and how is recall monitored?

---

## 4. Internal Working

### What a Vector Database Does

<!-- diagram: diagrams/03-architecture.mmd -->
```mermaid
flowchart TB
    W["new lesson chunk"] --> E1["embed"]
    E1 --> S["store: id, vector,<br/>metadata, namespace"]
    S --> X["ANN index"]
    Q["search query"] --> E2["embed"]
    E2 --> F["apply filters<br/>grade, language, tenant"]
    F --> X
    X --> R["top-k ids + scores<br/>+ metadata"]
```

| Component | Job |
| --------- | --- |
| Storage | Durable records: ID, vector, metadata, namespace |
| ANN index | Finds candidate nearest neighbours fast |
| Filter engine | Restricts search to records matching metadata conditions |
| Write path | Inserts, updates (re-insert), deletes (tombstones), compaction |
| Distribution | Sharding across machines; replicas for read throughput and availability |
| Access control | Namespaces or tenants; authentication |

### HNSW: Hierarchical Navigable Small World Graphs

**HNSW** connects each vector to a handful of nearby vectors, forming a graph. Searching means hopping from node to node, always moving closer to the query.

To make long trips fast, HNSW stacks several graphs:

<!-- diagram: diagrams/04-hnsw-layers.mmd -->
```mermaid
flowchart TB
    L2["layer 2 · few nodes<br/>long-range links"] --> L1["layer 1 · more nodes"]
    L1 --> L0["layer 0 · every node<br/>short-range links"]
    L2 ~~~ N["each node's top layer<br/>is chosen at random"]
```

* **Layer 0** contains every node, each linked to nearby nodes.
* Each higher layer contains a random, exponentially smaller subset of nodes, with longer links.
* A search starts at an entry point in the top layer, **greedily** moves to the closest neighbour until no neighbour is closer, then drops a layer and repeats.
* On layer 0 it runs a **beam search**: it keeps a list of the best `ef` candidates found so far and keeps expanding the closest unexplored one until nothing can improve the list.

<!-- diagram: diagrams/05-hnsw-search.mmd -->
```mermaid
flowchart TB
    E["entry point<br/>top layer"] --> G["greedy: hop to the<br/>closest neighbour"]
    G --> D{"lower layer?"}
    D -->|"yes"| G
    D -->|"no, layer 0"| B["beam search<br/>keep ef best"]
    B --> K["return top k"]
```

| Parameter | Meaning | Effect |
| --------- | ------- | ------ |
| `M` | Links per node | More links → better recall, more memory |
| `efConstruction` | Beam width while building | Higher → better graph, slower build |
| `efSearch` (`ef`) | Beam width while searching | Higher → better recall, slower queries |

### IVF: Inverted File Index

**IVF** clusters the vectors with **k-means** into `nlist` groups, each represented by a **centroid** (the average vector of the group). Each vector goes into its nearest centroid's list.

<!-- diagram: diagrams/06-ivf.mmd -->
```mermaid
flowchart TB
    T["training: k-means<br/>nlist centroids"] --> L["each vector goes into<br/>its centroid's list"]
    Q["query"] --> C["find nprobe<br/>closest centroids"]
    L ~~~ C
    C --> S["scan only those lists"]
    S --> R["top k"]
```

A query finds its `nprobe` nearest centroids and scans only those lists. If a true neighbour sits in a list that wasn't probed, it's missed — that's where recall is lost.

### Product Quantization (PQ)

**Product quantization** compresses vectors. It splits each vector into *m* sub-vectors, learns a **codebook** of 256 representative values for each sub-space, and stores each sub-vector as a one-byte code.

<!-- diagram: diagrams/07-pq.mmd -->
```mermaid
flowchart TB
    V["768-dim float32<br/>3,072 bytes"] --> S["split into 96 parts<br/>of 8 dims"]
    S --> C["each part → nearest of<br/>256 codebook entries"]
    C --> P["96 one-byte codes<br/>96 bytes, 32× smaller"]
```

Distances are then estimated from the codes using small lookup tables. Indexes often combine techniques: **IVF-PQ** clusters with IVF and stores PQ codes in the lists, then **rescoring** recomputes exact distances for the top candidates using full vectors.

### Recall vs Latency

**Recall@k** is the fraction of the true top *k* (from exact search) that the ANN index returns. Every ANN index has knobs that trade recall for speed.

<!-- diagram: diagrams/08-recall-latency.mmd -->
```mermaid
flowchart TB
    K["knob: ef or nprobe"] --> L["low<br/>fast, lower recall"]
    K --> H["high<br/>slower, recall → 100%"]
    L --> M["measure recall@k against<br/>exact search on real queries"]
    H --> M
```

> **Note:** Recall loss is **silent**. The index always returns *k* results; they're just not always the best *k*. Measure recall regularly by running a sample of real queries through exact search offline and comparing.

### Filtering

Filters (grade = 8, language = "hi", tenant = school-17) interact badly with ANN search if done naively.

<!-- diagram: diagrams/09-filtering.mmd -->
```mermaid
flowchart TB
    Q["top 10, grade 8 only"] --> P["post-filter<br/>search 10, then drop non-grade-8"]
    Q --> F["filter during search<br/>only grade-8 candidates"]
    P --> P2["may return 3 results"]
    F --> F2["returns 10 results"]
```

| Strategy | How | Problem |
| -------- | --- | ------- |
| **Post-filter** | Search top *k*, then drop non-matching results | Restrictive filters return far fewer than *k* results |
| **Pre-filter + exact** | Select matching IDs, then score them exactly | Fine when the filter matches few records; slow when it matches millions |
| **Filter during search** | The index skips non-matching nodes while traversing | Best general approach; quality drops with very restrictive filters in graph indexes |
| **Partition by key** | Separate index or namespace per tenant or language | Strong isolation; many small indexes to manage |

> **Note:** For **security** boundaries (tenants, users), never rely on a filter the client supplies. The server derives the tenant from the authenticated session, and a separate namespace or index per tenant is the safest design for strict isolation.

### Updates and Deletes

<!-- diagram: diagrams/12-updates.mmd -->
```mermaid
flowchart TB
    U["update chunk text"] --> R["re-embed and<br/>re-insert vector"]
    X["delete chunk"] --> T["tombstone<br/>skip in results"]
    R --> C["compaction or rebuild<br/>reclaims space, restores quality"]
    T --> C
```

* **Insert:** add a node to the graph (HNSW) or to a list (IVF).
* **Update:** re-embed the changed text and re-insert; the old vector is deleted.
* **Delete:** most indexes mark a **tombstone** and skip it at query time. Space is reclaimed, and graph quality restored, by periodic **compaction** or rebuilds.
* IVF centroids are trained on the data at build time. If the data distribution shifts a lot (a whole new subject or language), retrain.

---

## 5. Vector Record Representation

<!-- diagram: diagrams/10-record.mmd -->
```mermaid
flowchart TB
    R["record"] --> I["id: chunk-42"]
    R --> V["vector: 768 floats"]
    I ~~~ M["metadata: grade, lang,<br/>lessonId, updatedAt"]
    V ~~~ N["namespace: school-17"]
    R --> M
    R --> N
```

| Field | Example | Notes |
| ----- | ------- | ----- |
| `id` | `chunk-42` | Stable; links back to the source text in the main database |
| `vector` | 768 float32 values | Same model for the whole index ([Embeddings §4](../embeddings/README.md#4-internal-working)) |
| `metadata` | `{grade: 8, lang: "hi", lessonId: "photo-01", updatedAt: …}` | Only fields you filter or display on; index the filter fields |
| `namespace` | `school-17` | Tenant isolation |

The vector database is usually **not the source of truth**. The main database holds the lesson text and metadata; the vector store holds an index derived from it, which can be rebuilt.

### Memory Layout of Index Types

| Index | Per-vector memory | Notes |
| ----- | ----------------- | ----- |
| Flat (exact) | d × 4 bytes | Vectors only |
| HNSW | d × 4 bytes + links | Layer 0 has about 2M links per node, 4 bytes each |
| IVF-Flat | d × 4 bytes + list ID | Plus `nlist` centroids |
| IVF-PQ | *m* bytes (+ optional full vectors on disk for rescoring) | Codes in memory, originals elsewhere |

### Runtime Caveats

* **On servers**, HNSW indexes are typically kept in RAM for speed; disk-based ANN designs exist for indexes that don't fit.
* **On phones**, Java heap and Dart/JS heaps are small. Memory-map vector files (§12, §14) so the OS pages data in on demand, outside the managed heap.
* **Endianness:** vector files should declare their byte order. Apple and Android ARM devices are little-endian; write files little-endian and say so.

---

## 6. Step-by-Step Execution

A tiny HNSW-style index over eight **2-D** points shows the search mechanics. (Real indexes have hundreds of dimensions and millions of nodes; distances here are Euclidean.)

| Node | Point | Distance to query (7, 6) |
| ---- | ----- | -----------------------: |
| A | (1, 1) | 7.81 |
| B | (2, 4) | 5.39 |
| C | (4, 2) | 5.00 |
| D | (5, 5) | 2.24 |
| E | (7, 3) | 3.00 |
| F | (8, 7) | 1.41 |
| G | (6, 8) | 2.24 |
| H | (3, 7) | 4.12 |

The **top layer** contains A, D, F with links A–D and D–F. **Layer 0** links: A–B, A–C, B–H, B–D, C–D, C–E, D–E, D–G, D–H, E–F, F–G, G–H.

<!-- diagram: diagrams/11-worked-example.mmd -->
```mermaid
flowchart TB
    A["top layer: start at A<br/>dist 7.81"] --> D["hop to D · 2.24"]
    D --> F["hop to F · 1.41<br/>no closer neighbour"]
    F --> B["layer 0 beam, ef = 3<br/>visits 7 of 8 nodes"]
    B --> R["result: F 1.41,<br/>D 2.24, G 2.24"]
```

**Step 1: Enter at the top layer.** Start at entry point A (distance 7.81).

**Step 2: Greedy hop.** A's top-layer neighbour D is at 2.24 — closer. Move to D.

**Step 3: Greedy hop.** D's neighbours are A (7.81) and F (1.41). F is closer. Move to F. F's only top-layer neighbour, D, is farther, so the top-layer walk stops at F.

**Step 4: Drop to layer 0 and start a beam search with `ef = 3`.** Candidates: {F 1.41}. Results: {F}.

**Step 5: Expand F.** Its neighbours E (3.00) and G (2.24) are new. Results: {F 1.41, G 2.24, E 3.00}.

**Step 6: Expand G.** Neighbour D (2.24) beats the worst result, E (3.00), so E is dropped from the results: {F, G, D}. H (4.12) doesn't qualify.

**Step 7: Expand D.** Neighbours B (5.39) and C (5.00) are visited but don't qualify.

**Step 8: Stop.** The next candidate is E (3.00), farther than the worst result (2.24), so nothing can improve the list. Result: **F 1.41, D 2.24, G 2.24** — the true top 3. The search visited 7 of 8 nodes; A was never touched at layer 0.

> **Simplified model:** On 8 nodes, the search visits almost everything. The benefit appears at scale: on millions of nodes, a well-built HNSW graph typically visits only thousands. The Kotlin example in §10 runs exactly this trace.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Exact search | O(N · d) | Every vector scored |
| HNSW search | Roughly O(log N · M · d), typically | A few hops per layer across about log N layers, each hop scoring up to M neighbours |
| HNSW insert | Roughly O(log N · efConstruction · d) | A search to find neighbours, then link updates |
| IVF search | O(nlist · d + (nprobe / nlist) · N · d) | Compare to centroids, then scan the probed lists |
| IVF build | O(iterations · N · nlist · d) | k-means training |
| PQ distance | O(m) per vector after O(256 · d) table setup | Table lookups instead of full dot products |

> **Clarification:** HNSW's logarithmic behaviour is an empirical observation for well-behaved data, not a worst-case guarantee. The worst case can be much worse; parameters and data shape matter.

### Measured Example: IVF Recall vs Work

The Dart example in §11 builds an IVF index with 32 lists over 5,000 random 16-dimension vectors and measures recall@10 on 50 queries:

| `nprobe` | Recall@10 | Vectors scanned |
| -------: | --------: | --------------: |
| 1 | 0.31 | 3% |
| 2 | 0.45 | 6% |
| 4 | 0.63 | 12% |
| 8 | 0.89 | 25% |
| 32 | 1.00 | 100% |

Uniformly random data has no natural clusters, which is close to the worst case for IVF; real embeddings cluster better and reach high recall while scanning less. The shape is what matters: **recall rises as you scan more**, and the last few percent cost the most.

**Best case:** well-clustered data, generous memory, moderate filters — single-digit milliseconds at high recall.
**Worst case:** restrictive filters on a graph index, heavy churn without compaction, or an index that doesn't fit in RAM — latency spikes or recall drops.

---

## 8. Space Complexity

For 1 million vectors of 768 dimensions:

| Index | Calculation | Memory |
| ----- | ----------- | -----: |
| Flat float32 | 1 M × 768 × 4 B | 3.07 GB |
| HNSW (M = 16) | vectors + 1 M × 32 links × 4 B | 3.07 GB + 0.13 GB ≈ 3.2 GB |
| IVF-PQ (96 one-byte codes) | 1 M × 96 B | 96 MB (+ centroids and codebooks) |

> **Note:** These are approximate raw sizes. Real systems add metadata, ID mappings, upper HNSW layers, write buffers, and replicas. Plan capacity with headroom, and remember each replica holds a full copy.

### Sharding and Replication

When one machine's RAM isn't enough, the index is **sharded**: each shard holds part of the vectors, a query goes to every shard, and results are merged. Replicas copy shards to handle more queries and survive failures ([Scalability](../../08-system-design/scalability/README.md)).

---

## 9. Advantages and Risks

**Advantages:**

* Millisecond nearest-neighbour search over millions of vectors.
* Metadata filters, namespaces, and CRUD in one place.
* Tunable recall-versus-latency trade-off.
* Compression (PQ, int8) fits large collections into affordable memory.

**Risks:**

* **Silent recall loss:** wrong-but-plausible results with no error.
* **Filter pitfalls:** post-filtering returns too few results; client-supplied filters leak tenant data.
* **Memory cost:** HNSW wants RAM; replicas multiply it.
* **Churn:** deletes and updates degrade graph quality until compaction.
* **Consistency:** the index lags the source database; deleted content may linger briefly.
* **Operational burden:** another stateful system to scale, back up, and monitor.
* **Over-engineering:** for thousands of vectors, brute force is simpler and exact.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

A tiny two-layer HNSW-style search: greedy hops on the top layer, then a beam search on the bottom layer. It reproduces the trace from §6.

```kotlin
import java.util.PriorityQueue
import kotlin.math.sqrt

/** A tiny two-layer navigable graph over 2-D points (real indexes use hundreds of dims). */
class TinyHnsw(
    private val points: Map<String, DoubleArray>,
    private val upper: Map<String, List<String>>,     // sparse top layer
    private val base: Map<String, List<String>>,      // every node, more links
    private val entry: String,
) {
    private fun dist(a: DoubleArray, b: DoubleArray): Double {
        var s = 0.0
        for (i in a.indices) s += (a[i] - b[i]) * (a[i] - b[i])
        return sqrt(s)
    }

    private fun d(id: String, q: DoubleArray) = dist(points.getValue(id), q)

    /** Greedy walk: move to any closer neighbour until none is closer. */
    private fun greedy(start: String, q: DoubleArray, layer: Map<String, List<String>>, path: MutableList<String>): String {
        var current = start
        path += current
        while (true) {
            val next = layer[current].orEmpty().minByOrNull { d(it, q) } ?: return current
            if (d(next, q) >= d(current, q)) return current
            current = next
            path += current
        }
    }

    /** Best-first beam search on the base layer, keeping the [ef] closest nodes seen. */
    private fun beam(start: String, q: DoubleArray, ef: Int): List<Pair<String, Double>> {
        val visited = mutableSetOf(start)
        val candidates = PriorityQueue<Pair<String, Double>>(compareBy { it.second })        // closest first
        val results = PriorityQueue<Pair<String, Double>>(compareByDescending { it.second }) // farthest first
        candidates += start to d(start, q)
        results += start to d(start, q)
        while (candidates.isNotEmpty()) {
            val (node, nodeDist) = candidates.poll()
            if (results.size >= ef && nodeDist > results.peek().second) break   // can't improve
            for (n in base[node].orEmpty()) {
                if (!visited.add(n)) continue
                val nd = d(n, q)
                if (results.size < ef || nd < results.peek().second) {
                    candidates += n to nd
                    results += n to nd
                    if (results.size > ef) results.poll()
                }
            }
        }
        println("visited ${visited.size} of ${points.size} nodes")
        return results.sortedBy { it.second }
    }

    fun search(q: DoubleArray, k: Int, ef: Int): List<Pair<String, Double>> {
        val path = mutableListOf<String>()
        val start = greedy(entry, q, upper, path)
        println("top layer path: ${path.joinToString(" -> ")}")
        return beam(start, q, maxOf(ef, k)).take(k)
    }
}

fun main() {
    val points = mapOf(
        "A" to doubleArrayOf(1.0, 1.0), "B" to doubleArrayOf(2.0, 4.0),
        "C" to doubleArrayOf(4.0, 2.0), "D" to doubleArrayOf(5.0, 5.0),
        "E" to doubleArrayOf(7.0, 3.0), "F" to doubleArrayOf(8.0, 7.0),
        "G" to doubleArrayOf(6.0, 8.0), "H" to doubleArrayOf(3.0, 7.0),
    )
    fun undirected(vararg edges: Pair<String, String>): Map<String, List<String>> =
        edges.flatMap { (a, b) -> listOf(a to b, b to a) }.groupBy({ it.first }, { it.second })

    val index = TinyHnsw(
        points,
        upper = undirected("A" to "D", "D" to "F"),
        base = undirected(
            "A" to "B", "A" to "C", "B" to "H", "B" to "D", "C" to "D", "C" to "E",
            "D" to "E", "D" to "G", "D" to "H", "E" to "F", "F" to "G", "G" to "H",
        ),
        entry = "A",
    )
    index.search(doubleArrayOf(7.0, 6.0), k = 3, ef = 3).forEach { (id, dist) ->
        println("$id %.3f".format(dist))
    }
}
```

Output:

```
top layer path: A -> D -> F
visited 7 of 8 nodes
F 1.414
D 2.236
G 2.236
```

What happens internally:

* `candidates` is a min-heap (closest first) of nodes still to expand; `results` is a max-heap (farthest first) of the best `ef` found, so the worst result is always at `peek()` ([Heap](../../02-data-structures/13-heap/README.md), [Priority Queue](../../02-data-structures/14-priority-queue/README.md)).
* The early `break` is what makes HNSW fast: once the closest unexpanded candidate is farther than the worst result, no path through it can help.
* `visited` prevents re-scoring nodes reached through different neighbours, as in graph BFS ([Graph](../../02-data-structures/16-graph/README.md)).
* A real HNSW also builds the graph (choosing `M` neighbours per node with heuristics) and assigns random top layers; this example hard-codes the graph to focus on search.

---

## 11. Dart Example

A minimal IVF index — k-means centroids plus inverted lists — measuring how recall grows with `nprobe` against exact search.

```dart
import 'dart:math';

typedef Vec = List<double>;

double dist2(Vec a, Vec b) {
  var s = 0.0;
  for (var i = 0; i < a.length; i++) {
    final d = a[i] - b[i];
    s += d * d;
  }
  return s;
}

int nearest(Vec v, List<Vec> centroids) {
  var best = 0;
  for (var c = 1; c < centroids.length; c++) {
    if (dist2(v, centroids[c]) < dist2(v, centroids[best])) best = c;
  }
  return best;
}

/// A minimal IVF index: k-means centroids, one inverted list per centroid.
class IvfIndex {
  IvfIndex(this.data, int nlist, {int iterations = 5, int seed = 7}) {
    final rnd = Random(seed);
    centroids = [for (var i = 0; i < nlist; i++) List.of(data[rnd.nextInt(data.length)])];
    for (var it = 0; it < iterations; it++) {
      // Assign every vector to its nearest centroid, then move centroids to the mean.
      lists = List.generate(nlist, (_) => <int>[]);
      for (var i = 0; i < data.length; i++) {
        lists[nearest(data[i], centroids)].add(i);
      }
      for (var c = 0; c < nlist; c++) {
        if (lists[c].isEmpty) continue;
        final dims = data.first.length;
        centroids[c] = List.generate(dims, (d) => lists[c].map((i) => data[i][d]).reduce((a, b) => a + b) / lists[c].length);
      }
    }
    lists = List.generate(nlist, (_) => <int>[]);
    for (var i = 0; i < data.length; i++) {
      lists[nearest(data[i], centroids)].add(i);
    }
  }

  final List<Vec> data;
  late List<Vec> centroids;
  late List<List<int>> lists;

  /// Scans only the [nprobe] lists whose centroids are closest to the query.
  (List<int>, int) search(Vec q, int k, int nprobe) {
    final order = List.generate(centroids.length, (c) => c)
      ..sort((a, b) => dist2(q, centroids[a]).compareTo(dist2(q, centroids[b])));
    final candidates = [for (final c in order.take(nprobe)) ...lists[c]];
    candidates.sort((a, b) => dist2(q, data[a]).compareTo(dist2(q, data[b])));
    return (candidates.take(k).toList(), candidates.length);
  }
}

List<int> exact(List<Vec> data, Vec q, int k) =>
    (List.generate(data.length, (i) => i)..sort((a, b) => dist2(q, data[a]).compareTo(dist2(q, data[b]))))
        .take(k)
        .toList();

void main() {
  final rnd = Random(42);
  Vec randomVec() => List.generate(16, (_) => rnd.nextDouble());
  final data = List.generate(5000, (_) => randomVec());
  final queries = List.generate(50, (_) => randomVec());
  final index = IvfIndex(data, 32);

  for (final nprobe in [1, 2, 4, 8, 32]) {
    var hits = 0, scanned = 0;
    for (final q in queries) {
      final truth = exact(data, q, 10).toSet();
      final (found, count) = index.search(q, 10, nprobe);
      hits += found.where(truth.contains).length;
      scanned += count;
    }
    final recall = hits / (queries.length * 10);
    final share = scanned / (queries.length * data.length);
    print('nprobe=${nprobe.toString().padLeft(2)}  recall@10=${recall.toStringAsFixed(2)}  '
        'scanned=${(share * 100).toStringAsFixed(0)}%');
  }
}
```

Output:

```
nprobe= 1  recall@10=0.31  scanned=3%
nprobe= 2  recall@10=0.45  scanned=6%
nprobe= 4  recall@10=0.63  scanned=12%
nprobe= 8  recall@10=0.89  scanned=25%
nprobe=32  recall@10=1.00  scanned=100%
```

What happens internally:

* k-means alternates two steps: assign each vector to its nearest centroid, then move each centroid to the mean of its vectors. Five iterations are enough to show the idea.
* `search` sorts the 32 centroids by distance and scans only the closest `nprobe` lists.
* Recall is computed exactly as production teams do it: compare ANN results with exact results for sample queries.
* With `nprobe = 32`, every list is scanned, so recall is 1.00 but there's no speed-up — it's an exact scan with extra steps.
* Seeded `Random` makes the run reproducible; the exact numbers depend on the data and seed.

---

## 12. Android Example

Phones have small Java heaps. Memory-mapping a downloaded vector pack lets the app scan vectors that live in **file-backed memory** managed by the OS, not in the Java heap — the OS pages data in as it's read and can evict it under memory pressure.

```kotlin
import java.io.File
import java.io.RandomAccessFile
import java.nio.ByteOrder
import java.nio.FloatBuffer
import java.nio.channels.FileChannel
import java.util.PriorityQueue

/**
 * Searches a downloaded vector pack without copying it into the Java heap.
 * Layout: [count: Int][dims: Int] then count × dims little-endian, unit-length floats.
 * [grades] holds one metadata value per row for pre-filtering.
 */
class MappedVectorPack(file: File, private val grades: IntArray) : AutoCloseable {
    private val channel = RandomAccessFile(file, "r").channel
    private val bytes = channel.map(FileChannel.MapMode.READ_ONLY, 0, channel.size())
        .order(ByteOrder.LITTLE_ENDIAN)
    val count: Int = bytes.getInt(0)
    val dims: Int = bytes.getInt(4)
    private val floats: FloatBuffer = bytes.duplicate().apply { position(8) }.slice()
        .order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer()

    init {
        require(grades.size == count) { "metadata rows ${grades.size} != vectors $count" }
    }

    /** Exact top-k among rows whose grade matches (pre-filter, so k results if they exist). */
    fun search(query: FloatArray, k: Int, grade: Int): List<Pair<Int, Float>> {
        require(query.size == dims)
        val heap = PriorityQueue<Pair<Int, Float>>(compareBy { it.second })
        for (row in 0 until count) {
            if (grades[row] != grade) continue                 // filter before scoring
            var dot = 0f
            val base = row * dims
            for (i in 0 until dims) dot += floats.get(base + i) * query[i]
            heap += row to dot
            if (heap.size > k) heap.poll()
        }
        return heap.sortedByDescending { it.second }
    }

    override fun close() = channel.close()
}
```

What happens internally:

* `FileChannel.map` creates a `MappedByteBuffer`: reading `floats.get(i)` touches file pages the OS loads lazily. A 20 MB pack doesn't add 20 MB to the Java heap.
* `slice()` resets byte order to big-endian, so `.order(LITTLE_ENDIAN)` is applied again before `asFloatBuffer()` — a classic bug if forgotten.
* The grade filter runs **before** scoring, so a grade 8 query returns *k* grade 8 results whenever they exist (in a test pack with rows `[1,0]`, `[0.6,0.8]`, `[0,1]`, `[0.8,0.6]` and grades `8, 8, 9, 8`, the query `[0.8, 0.6]` returns rows 3 (1.00) and 1 (0.96)).
* Run `search` on `Dispatchers.Default` from a ViewModel, and open the pack once per session rather than per query.
* This is exact search — the right choice for tens of thousands of vectors on a device. Beyond that, an on-device ANN library or a server index is needed.

---

## 13. Flutter Example

Searching tens of thousands of vectors takes long enough to drop frames on the UI isolate. `Isolate.run` moves the scan to a background isolate.

```dart
import 'dart:isolate';

import 'package:flutter/foundation.dart';

/// A search request that can be sent to another isolate (plain data only).
class SearchJob {
  const SearchJob(this.vectors, this.dims, this.grades, this.query, this.grade, this.k);
  final Float32List vectors;   // row-major, unit-length
  final int dims;
  final Int32List grades;
  final Float32List query;
  final int grade;
  final int k;
}

/// Runs in a background isolate: pre-filter by grade, score, keep the top k.
List<(int, double)> runSearch(SearchJob job) {
  final hits = <(int, double)>[];
  final rows = job.grades.length;
  for (var row = 0; row < rows; row++) {
    if (job.grades[row] != job.grade) continue;
    var dot = 0.0;
    final base = row * job.dims;
    for (var i = 0; i < job.dims; i++) {
      dot += job.vectors[base + i] * job.query[i];
    }
    hits.add((row, dot));
  }
  hits.sort((a, b) => b.$2.compareTo(a.$2));
  return hits.take(job.k).toList();
}

/// Keeps the UI isolate free while tens of thousands of vectors are scanned.
Future<List<(int, double)>> searchInBackground(SearchJob job) =>
    Isolate.run(() => runSearch(job));
```

What happens internally:

* Isolates don't share memory. `Isolate.run` copies the `SearchJob` into the new isolate and copies the small result list back.
* Copying a large `Float32List` on every query is wasteful. For repeated searches, start a long-lived isolate once, send it the vectors at startup, and then send only queries (for example, with `Isolate.spawn` and a `SendPort`).
* `Float32List` and `Int32List` keep data in compact typed storage, which is cheap to scan and to copy.
* With the same four test rows as §12, `runSearch` returns rows 3 (1.00) and 1 (0.96).

---

## 14. iOS Example

`Data(contentsOf:options: .alwaysMapped)` memory-maps a vector file, and `withUnsafeBytes` scans it as `Float` values with Accelerate — no copy into Swift arrays.

```swift
import Accelerate
import Foundation

/// A read-only vector pack mapped from disk: pages load on demand, not into the heap.
/// Layout: count × dims little-endian Float32 values, unit length.
struct MappedVectorPack {
    let data: Data
    let dims: Int
    let grades: [Int]            // one metadata value per row
    var count: Int { data.count / (dims * MemoryLayout<Float>.size) }

    init(url: URL, dims: Int, grades: [Int]) throws {
        self.data = try Data(contentsOf: url, options: .alwaysMapped)
        self.dims = dims
        self.grades = grades
        precondition(grades.count == count, "metadata must match vector rows")
    }

    /// Exact top-k among rows with the requested grade.
    func search(_ query: [Float], k: Int, grade: Int) -> [(row: Int, score: Float)] {
        precondition(query.count == dims)
        var scored: [(row: Int, score: Float)] = []
        data.withUnsafeBytes { raw in
            let floats = raw.bindMemory(to: Float.self)       // assumes little-endian (all Apple CPUs)
            for row in 0..<count where grades[row] == grade {
                let slice = UnsafeBufferPointer(rebasing: floats[(row * dims)..<((row + 1) * dims)])
                scored.append((row, vDSP.dot(slice, query)))
            }
        }
        return Array(scored.sorted { $0.score > $1.score }.prefix(k))
    }
}

let url = FileManager.default.temporaryDirectory.appendingPathComponent("pack.vec")
let rows: [Float] = [1, 0, 0.6, 0.8, 0, 1, 0.8, 0.6]
try rows.withUnsafeBytes { try Data($0).write(to: url) }
let pack = try MappedVectorPack(url: url, dims: 2, grades: [8, 8, 9, 8])
for hit in pack.search([0.8, 0.6], k: 2, grade: 8) {
    print(hit.row, String(format: "%.2f", hit.score))
}
```

Output:

```
3 1.00
1 0.96
```

What happens internally:

* `.alwaysMapped` asks Foundation to map the file instead of reading it into memory; untouched pages never load, and the OS can drop clean pages under memory pressure without terminating the app.
* `bindMemory(to: Float.self)` reinterprets the bytes as floats without copying. The file has no header here, so the data starts at offset 0 and stays 4-byte aligned.
* `UnsafeBufferPointer(rebasing:)` creates a view of one row for `vDSP.dot`, which uses SIMD instructions.
* `MappedVectorPack` is a struct holding `Data` (a value type with reference-counted storage), so copying the struct doesn't copy the mapping. The unsafe pointers are only valid inside the `withUnsafeBytes` closure — never store them.

---

## 15. React Native Example

Large indexes live on the server. The app sends the query and **non-security** filters; the server adds the tenant from the authenticated session.

```ts
import { useEffect, useState } from 'react';

/** Filters the app may request; the server adds the tenant (school) from the session. */
export type LessonFilter = { grade: number; language: 'en' | 'hi'; subject?: string };

export type LessonHit = { chunkId: string; lessonTitle: string; score: number };

type SearchResponse = { modelId: string; hits: LessonHit[] };

/** Calls EduVerse's search API, which embeds the query and queries the vector index. */
export function useLessonSearch(query: string, filter: LessonFilter, k = 8) {
  const [hits, setHits] = useState<LessonHit[]>([]);
  const [error, setError] = useState<string | null>(null);
  const { grade, language, subject } = filter;

  useEffect(() => {
    if (query.trim().length < 3) { setHits([]); return; }
    const controller = new AbortController();

    fetch('https://api.eduverse.example/search/lessons', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, k, filter: { grade, language, subject } }),
      signal: controller.signal,
    })
      .then((res) => {
        if (!res.ok) throw new Error(`search failed: ${res.status}`);
        return res.json() as Promise<SearchResponse>;
      })
      .then((body) => { setHits(body.hits); setError(null); })
      .catch((e: unknown) => {
        if (!controller.signal.aborted) setError(e instanceof Error ? e.message : 'search failed');
      });

    return () => controller.abort();       // cleanup: drop stale responses
  }, [query, grade, language, subject, k]);

  return { hits, error };
}
```

What happens internally:

* The filter object is destructured into primitive dependencies, so a new `{ grade: 8, language: 'en' }` object on each render doesn't re-run the search.
* The request body is small JSON; the native networking layer sends it, and only the result list (IDs, titles, scores) enters the **JS heap**. The 5-million-vector index never touches the device.
* There's deliberately **no** `schoolId` in `LessonFilter`. If the client could choose the tenant, a modified app could read another school's private notes.
* `modelId` in the response lets the app detect a server model change, for example to refresh offline vector packs.
* The cleanup aborts in-flight requests when the query or filters change, preventing older responses from overwriting newer ones.

---

## 16. FinTech Example

### PayFlow's Similar-Case Search

Agents search past resolved tickets: *"settlement delayed after bank holiday"*.

| Requirement | Design |
| ----------- | ------ |
| Merchant isolation | One namespace per merchant for merchant-visible search; agent search across merchants requires an agent role checked by the server |
| Data erasure | Deleting a ticket deletes its vector in the same workflow; deletes are verified and compaction runs on a schedule so tombstoned data is physically removed |
| Redaction | Tickets are redacted before embedding; the vector store holds IDs and minimal metadata, not raw text |
| Audit | Searches are logged with agent ID, namespace, and result IDs |
| Recall monitoring | Weekly job compares ANN results with exact search on a query sample |

> **Note:** A vector index is a **copy of data**. Erasure, retention, encryption, and access policies that apply to tickets apply to their vectors and metadata too — and to every replica and backup.

---

## 17. EdTech Example

### EduVerse's Lesson Index

| Concern | Design |
| ------- | ------ |
| Scale | 5 M chunks in an HNSW index, sharded by language, replicated for exam-night load |
| Filters | Grade, board, subject, language as indexed metadata; filter during search |
| Teacher notes | Separate namespace per school; tenant taken from the session |
| Freshness | New lessons embedded and inserted on publish; target: searchable within 5 minutes |
| Offline | Per-course vector packs (int8, memory-mapped on device) with exact search |
| Quality | Recall@10 against exact search tracked per shard; alert if it drops below the target |

---

## 18. AI Example

### Vector Stores Across AI Features

| Feature | Index content | Notes |
| ------- | ------------- | ----- |
| RAG retrieval | Document chunks | Freshness and filters matter most ([RAG](../rag/README.md)) |
| Semantic cache | Past questions with answers | Very high similarity threshold; scope by prompt and model version |
| Agent memory | Summaries of past interactions | Per-user namespaces; deletion on request ([Agents](../agents/README.md)) |
| Deduplication | Generated quiz questions | Skip near-duplicates of existing items |

> **Clarification:** A vector store finds what is **similar**, not what is **true** or **relevant to the task**. Retrieval quality depends on chunking, embeddings, filters, and ranking — topics covered in [Semantic Search](../semantic-search/README.md) and [RAG](../rag/README.md).

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a large-scale similarity service, you would shard an ANN index, replicate shards for read load, and monitor recall against exact search. |
| **Stripe** | If designing similar-case search for support, you would isolate data per account and make deletes propagate to the vector index and its replicas. |
| **Adyen** | If designing merchant help search across regions, you would partition indexes by region to respect data-residency requirements. |
| **Cashfree** | If designing developer-docs search at modest scale, you would start with a vector extension in the existing database before adding a new system. |
| **Physics Wallah** | If designing exam-night lesson search, you would replicate the index for peak read load and filter by course during search. |
| **Teachmint** | If designing school-private notes search, you would use a namespace per school with the tenant derived from the session. |

---

## 20. Architecture Insight

A Staff Engineer treats the vector index as a **derived, rebuildable, approximate** view of the source data — and makes its accuracy and freshness observable.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Index | HNSW — fast, high recall, RAM-hungry | IVF-PQ — compact, more tuning, lower recall |
| Search effort | High `ef` / `nprobe` — better recall | Low — lower latency |
| Isolation | Namespace per tenant — strong | Shared index + filter — simpler, riskier |
| System | Extension in existing DB — fewer systems | Dedicated vector DB — more scale and features |
| Location | Server — any size | Device — offline, limited to small packs |

How experienced teams apply this:

* **Start simple:** brute force for thousands, a database extension for low millions, a dedicated system when scale or features demand it.
* **Measure recall** against exact search on real queries, continuously.
* **Enforce tenants on the server**, ideally with separate namespaces.
* **Keep the source of truth elsewhere** and be able to rebuild the index.
* **Schedule compaction** and track index freshness as an SLO.

Experienced engineers ask:

> "If recall quietly dropped to 80% tomorrow, which metric would tell us?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse has 2 million lesson chunks. Lesson text and metadata already live in PostgreSQL. Search traffic is moderate, peaking at a few hundred queries per second on exam nights.

**Should the team:**

* **Option A** — Add a vector extension to the existing PostgreSQL database, storing vectors next to the lesson rows with an ANN index?
* **Option B** — Run a dedicated vector database and sync vectors and metadata into it from PostgreSQL?

<!-- diagram: diagrams/13-decision.mmd -->
```mermaid
flowchart TB
    Start["2 M lesson chunks<br/>already in Postgres"] --> A
    Start --> B
    subgraph A["Option A — vector extension in Postgres"]
        A1["vectors next to rows"] --> A2["one system, joins, backups<br/>enough at this scale"]
    end
    subgraph B["Option B — dedicated vector DB"]
        B1["new service"] --> B2["more scale and features<br/>sync and ops burden"]
    end
    A ~~~ B
    A --> Pick["Choose A now<br/>revisit at scale"]
```

**Discussion:** Option B offers more headroom, specialised features, and independent scaling — but it adds a new stateful system to operate, a sync pipeline that can lag or drift (deleted lessons lingering in search), and a second place to enforce access control and data-retention rules.

Option A keeps vectors next to the source rows: filters are ordinary SQL conditions, deletes are transactional, backups and access control already exist, and there's no sync to break. Two million 768-dimension vectors (about 6 GB raw at float32, less with compression) and a few hundred queries per second are within reach of a well-provisioned database with an ANN index, though the team must load-test it.

At this scale, choose **Option A**, with clear triggers to revisit: index memory outgrowing the database server, search load hurting transactional queries, or recall and latency targets that can't be met. Then move to **Option B**, keeping PostgreSQL as the source of truth.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| *Efficient and Robust Approximate Nearest Neighbor Search Using HNSW Graphs* (Malkov and Yashunin) | The HNSW paper |
| *Product Quantization for Nearest Neighbor Search* (Jégou, Douze, and Schmid, 2011) | The PQ paper |

---

## Chapter Summary

* Exact nearest-neighbour search is O(N·d); high dimensions defeat classic space-partitioning trees.
* ANN indexes trade a little recall for large speed-ups: HNSW (layered graphs), IVF (clusters), PQ (compressed codes).
* `ef` and `nprobe` tune recall against latency; recall loss is silent, so measure it against exact search.
* Filter during search or partition by key; post-filtering returns too few results, and tenants must be enforced by the server.
* Memory ≈ vectors + index overhead; PQ and int8 shrink it; replicas multiply it.
* Deletes are tombstones until compaction; the index is a rebuildable copy of the source data.
* Start with brute force or a database extension; adopt a dedicated vector database when scale or features require it.

**Next chapters:** [Semantic Search](../semantic-search/README.md) · [RAG](../rag/README.md) · [Agents](../agents/README.md)

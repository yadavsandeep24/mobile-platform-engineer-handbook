# Vector Databases — Homework

## Exercise 1

An index holds 3 million vectors of 384 dimensions. Estimate the memory for (a) an HNSW index with M = 16 (vectors plus layer-0 links of 4 bytes each), and (b) an IVF-PQ index with 48 one-byte codes per vector. If the HNSW index runs with three copies (a primary and two replicas), what is the total?

## Exercise 2

An IVF index holds 10 million vectors of 768 dimensions in 4,096 lists, searched with `nprobe = 16`. Assuming vectors are spread evenly across lists, how many multiply-adds does one query need (centroid comparisons plus list scans)? How does that compare with exact search?

## Exercise 3

Only 5% of EduVerse's chunks are grade 8. A developer runs ANN search for the top 10 and then filters to grade 8. How many results should they expect? How many candidates would they need to fetch to expect 10 grade 8 results, and what is a better design?

## Exercise 4

For two test queries, exact search returns the true top 5. The ANN index returns:

* Query 1 — exact {a, b, c, d, e}; ANN {a, c, f, b, g}
* Query 2 — exact {p, q, r, s, t}; ANN {p, q, r, s, x}

Compute recall@5 for each query and the average. What would you do if this average were measured on a large query sample?

## Exercise 5

Using the eight-node graph from §6, trace the search for query (2, 6) with `k = 2` and `ef = 2`. Give the top-layer path, the final results, and how many nodes the beam search visits.

---

# Model Homework Answers

### Exercise 1

```
(a) vectors: 3,000,000 × 384 × 4 B  = 4.608 GB
    links:   3,000,000 × 32 × 4 B   = 0.384 GB     (layer 0 ≈ 2M = 32 links per node)
    HNSW ≈ 4.99 GB                  (plus upper layers, IDs, metadata)

(b) IVF-PQ codes: 3,000,000 × 48 B = 144 MB       (plus centroids and codebooks)

three HNSW copies ≈ 3 × 4.99 GB ≈ 15 GB
```

PQ is about 35× smaller than the HNSW index, at the cost of lower recall unless the top candidates are rescored with full vectors.

---

### Exercise 2

```
centroid comparisons: 4,096 × 768                   ≈ 3.15 M
vectors scanned:      (16 / 4,096) × 10,000,000      ≈ 39,063
list scans:           39,063 × 768                   ≈ 30.0 M
total                                                ≈ 33.1 M multiply-adds

exact search:         10,000,000 × 768               = 7.68 billion
```

IVF does roughly **230× less work** per query, at the cost of missing neighbours that live in unprobed lists. Real lists are uneven, so actual scans vary per query.

---

### Exercise 3

If the ANN results are unrelated to grade, about 5% of them match: **10 × 0.05 = 0.5** expected grade 8 results — often zero. To expect 10, they'd need to fetch about **10 ÷ 0.05 = 200** candidates, and even that fails for rarer filters.

Better designs:

* **Filter during search**, so the index only considers grade 8 nodes.
* **Pre-filter + exact search** when the filter matches a small set (5% of a modest index may be few enough to score exactly).
* **Partition** by grade (separate indexes or namespaces) if grade is always part of the query.

---

### Exercise 4

```
Query 1: ANN ∩ exact = {a, b, c}       → recall@5 = 3/5 = 0.6
Query 2: ANN ∩ exact = {p, q, r, s}    → recall@5 = 4/5 = 0.8
average                                 = 0.7
```

An average of 0.7 on a large sample means 30% of the true top results are missing. Increase `ef` (HNSW) or `nprobe` (IVF), check whether filters or tombstones are hurting the graph, consider rescoring with full-precision vectors, and re-measure latency to find the best trade-off. Then decide whether the *downstream* metric (search success, RAG answer quality) is actually affected.

---

### Exercise 5

Distances to (2, 6): H 1.414, B 2.000, D 3.162, C 4.472, G 4.472, A 5.099, E 5.831, F 6.083.

**Top layer:** start at A (5.10) → D (3.16) is closer, move → D's neighbours A (5.10) and F (6.08) aren't closer, stop. Path: **A → D**.

**Layer 0, `ef = 2`:**

1. Start: results {D 3.16}.
2. Expand D: B (2.00) added; C (4.47), E (5.83), G (4.47) don't beat the worst (3.16); H (1.414) does, so D is dropped. Results {H 1.41, B 2.00}.
3. Expand H: its neighbours B, D, G are already visited.
4. Expand B: A (5.10) is new but doesn't qualify.
5. No candidates left.

**Result: H 1.414, B 2.000** — the true top 2. The beam visited **7 of 8** nodes (D, B, C, E, G, H, A); only F was never visited. The Kotlin example in §10 prints the same path and results when run with this query.

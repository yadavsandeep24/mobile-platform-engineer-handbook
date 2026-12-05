# Embeddings — Homework

## Exercise 1

Given a = [1, 2, 2], b = [2, 0, 1], and c = [2, 4, 4], compute cos(a, b), cos(a, c), and the Euclidean distance between a and c. What does the result for a and c tell you about cosine similarity?

## Exercise 2

EduVerse wants to ship 50,000 lesson-chunk vectors to phones for offline search. Compute the download size for 384-dimension float32 vectors, the same vectors in int8, and 768-dimension float32 vectors. Which would you ship, and what else would you check?

## Exercise 3

A server does exact (brute-force) search over 200,000 vectors of 768 dimensions. How many multiply-add operations does one query need? How many per second at 100 queries per second? What would you change as the collection grows to 20 million vectors?

## Exercise 4

The team labels ten question pairs and records the model's cosine scores:

* Same meaning: 0.91, 0.86, 0.80, 0.74, 0.69
* Different meaning: 0.77, 0.66, 0.58, 0.52, 0.41

For thresholds 0.65, 0.70, and 0.78, compute precision and recall for "same meaning". Which threshold would you pick for a semantic answer cache, and which for "related questions" suggestions?

## Exercise 5

EduVerse is moving 1 million chunks from embedding model v1 to v2. The embedding service can process about 500 chunks per second (illustrative). Estimate the backfill time, and write a step-by-step migration plan that never mixes vector spaces and allows rollback.

---

# Model Homework Answers

### Exercise 1

```
a · b = 1×2 + 2×0 + 2×1 = 4
‖a‖ = √(1 + 4 + 4) = 3      ‖b‖ = √(4 + 0 + 1) = √5 ≈ 2.236
cos(a, b) = 4 / (3 × 2.236) ≈ 0.596

a · c = 2 + 8 + 8 = 18      ‖c‖ = √(4 + 16 + 16) = 6
cos(a, c) = 18 / (3 × 6) = 1.0

‖a − c‖ = √(1 + 4 + 4) = 3
```

c is exactly 2 × a, so they point in the same direction: cosine is **1.0** even though their Euclidean distance is 3. Cosine measures **direction only** and ignores length. After normalisation, a and c become the same unit vector, and their distance becomes 0.

---

### Exercise 2

| Option | Size |
| ------ | ---: |
| 50,000 × 384 × 4 bytes (float32) | **76.8 MB** |
| 50,000 × 384 × 1 byte (int8) | **19.2 MB** |
| 50,000 × 768 × 4 bytes (float32) | **153.6 MB** |

Ship 384-dimension **int8** vectors (19.2 MB), if evaluation shows the quality loss is acceptable — compare retrieval quality of int8 and float32 on a labelled query set first. Also check: the query embedder on the device must be the **same model** that produced these vectors; downloads should be per subject or per course rather than all at once; and the vectors should carry the `modelId` so a later model change triggers a re-download.

---

### Exercise 3

```
per query:   200,000 × 768 = 153,600,000 multiply-adds  (≈ 154 million)
per second:  153.6 M × 100  = 15,360,000,000            (≈ 15.4 billion)
```

That's feasible on a server with SIMD, but it grows linearly with the collection. At 20 million vectors, each query would need about 15.4 billion operations — too slow per query. Switch to an **ANN index** such as HNSW or IVF ([Vector Databases](../vector-db/README.md)), consider int8 quantization to cut memory bandwidth, and filter by metadata (subject, grade) to search smaller subsets.

---

### Exercise 4

| Threshold | True positives | False positives | Precision | Recall |
| --------: | -------------: | --------------: | --------: | -----: |
| 0.65 | 5 | 2 (0.77, 0.66) | 5/7 ≈ **0.71** | **1.0** |
| 0.70 | 4 | 1 (0.77) | **0.80** | **0.80** |
| 0.78 | 3 | 0 | **1.0** | **0.60** |

* **Semantic answer cache → 0.78.** A false positive returns the wrong answer to a different question, so precision matters most. Missing a cache hit only costs a model call.
* **"Related questions" suggestions → 0.65.** A slightly off suggestion is harmless, and showing more related items helps students.

Ten pairs is far too few for a real decision; use hundreds, drawn from real traffic.

---

### Exercise 5

```
backfill time ≈ 1,000,000 ÷ 500 per second = 2,000 s ≈ 33 minutes
```

Plan:

1. Create a **new v2 index** (or a `modelId = v2` partition); leave v1 serving all queries.
2. Turn on **dual writes**: new and edited chunks are embedded with both v1 and v2.
3. **Backfill** all existing chunks into v2 in batches, keyed by `contentHash` so the job can resume after failures.
4. **Verify** completeness: v2 row count and hashes match v1.
5. **Evaluate** v2 on the labelled retrieval set; optionally shadow real queries against both indexes and compare.
6. **Switch** query embedding and search to v2 in one configuration change; the query must use v2 too.
7. **Monitor** search success metrics (click-through, "no results" rate) per cohort.
8. Keep v1 and dual writes for a rollback window, then stop writing v1 and delete it.

At no point does a query compare vectors from different models.

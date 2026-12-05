# Vector Databases — Interview Questions

## Beginner

1. What is a vector database?
2. Why not just compare the query with every stored vector?
3. What does "approximate" mean in approximate nearest neighbour search?
4. What is metadata filtering, and why is it needed?
5. What is recall@k?

## Intermediate

1. Explain how HNSW finds nearest neighbours.
2. Explain how an IVF index works and what `nprobe` controls.
3. What is product quantization, and why use it?
4. Compare pre-filtering, post-filtering, and filtering during search.
5. How do updates and deletes work in an ANN index?

## Senior

1. How do you estimate and reduce the memory of a vector index?
2. How do you monitor and maintain recall in production?
3. How do you implement strict multi-tenant isolation in vector search?
4. When would you choose a database extension over a dedicated vector database?
5. How would you search vectors on a phone without exhausting memory?

## Staff Engineer

1. Design the vector search tier for EduVerse at 50 million chunks with exam-night peaks.
2. A data-erasure request requires deleting a merchant's data. How do you guarantee it's gone from vector search?
3. Search latency is fine, but users say results got worse after an index rebuild. How do you investigate?

---

# Model Interview Answers

## Beginner

### Q1. What is a vector database?

**Answer**

A vector database stores vectors (such as embeddings) together with IDs and metadata, and finds the vectors nearest to a query vector very quickly. It builds special indexes so it doesn't have to compare the query with every stored vector. It also supports filtering by metadata, adding and deleting records, saving data durably, and copying it across machines. Apps use it for semantic search, recommendations, and retrieving context for AI models.

---

### Q2. Why not just compare the query with every stored vector?

**Answer**

Comparing with every vector, called brute-force or exact search, costs the number of vectors times the number of dimensions for every query. That's fine for thousands of vectors but too slow for millions: five million 768-dimension vectors means billions of operations per query. With many users searching at once, servers can't keep up. Indexes avoid most of these comparisons by only examining vectors likely to be close.

---

### Q3. What does "approximate" mean in approximate nearest neighbour search?

**Answer**

It means the index usually returns the true nearest vectors, but not always: it may miss some and return slightly farther ones instead. In exchange, it searches only a small fraction of the data and is far faster. How close it gets is measured by recall — for example, returning 95 of the true top 100 results. Search parameters let you trade more speed for less accuracy or the reverse.

---

### Q4. What is metadata filtering, and why is it needed?

**Answer**

Metadata filtering restricts search to records whose extra fields match conditions, such as grade = 8, language = Hindi, or school = 17. Without it, a grade 8 student might get grade 12 lessons, or a school might see another school's private notes. Filters must be applied carefully: filtering after the search can leave too few results. For security boundaries such as schools or merchants, the server must apply the filter, not the app.

---

### Q5. What is recall@k?

**Answer**

Recall@k is the fraction of the true top k nearest neighbours, found by exact search, that an approximate index actually returns in its top k. If exact search's top 10 and the index's top 10 share 9 items, recall@10 is 0.9. It's the main accuracy measure for vector indexes. Because an index always returns k results whether or not they're the best, recall must be measured deliberately.

---

## Intermediate

### Q1. Explain how HNSW finds nearest neighbours.

**Answer**

HNSW builds a graph where each vector links to several nearby vectors, and stacks multiple layers: layer 0 contains every node, and each higher layer contains a random, much smaller subset with longer links. A search starts at an entry point on the top layer and greedily moves to whichever neighbour is closest to the query until no neighbour is closer, then drops a layer and repeats. On layer 0 it runs a beam search that keeps the best `ef` candidates, expanding the closest unexplored node until nothing can improve the list. Upper layers provide long jumps; the bottom layer refines locally. Higher `M` (links) and `ef` give better recall at the cost of memory and latency.

---

### Q2. Explain how an IVF index works and what `nprobe` controls.

**Answer**

IVF runs k-means to find `nlist` centroids and assigns each vector to the list of its nearest centroid. At query time, it compares the query with the centroids, picks the `nprobe` closest, and scans only the vectors in those lists. `nprobe` controls the trade-off: scanning more lists finds more true neighbours (higher recall) but costs more time; `nprobe = nlist` is an exact search. Work per query is roughly nlist·d for centroids plus (nprobe/nlist)·N·d for the lists. Centroids must be retrained if the data distribution shifts a lot.

---

### Q3. What is product quantization, and why use it?

**Answer**

Product quantization compresses vectors by splitting each into m sub-vectors, learning a codebook of 256 representative values per sub-space, and storing each sub-vector as a one-byte code. A 768-dimension float32 vector of 3,072 bytes might become 96 bytes, about 32× smaller. Distances are estimated quickly from lookup tables. It's used when the full-precision index won't fit in RAM. The cost is approximation error, so systems often combine it with IVF and rescore the top candidates using full vectors stored elsewhere.

---

### Q4. Compare pre-filtering, post-filtering, and filtering during search.

**Answer**

Post-filtering runs the ANN search for the top k and then removes non-matching results; with a selective filter, it returns far fewer than k results, because most neighbours don't match. Pre-filtering selects matching records first and searches only those, often exactly, which works well when the filter matches a small set but is slow when it matches millions. Filtering during search makes the index skip non-matching records as it traverses, which keeps k results and stays fast in most cases, though graph indexes degrade under very restrictive filters. Partitioning (separate indexes per tenant or language) avoids the problem for keys that are always present.

---

### Q5. How do updates and deletes work in an ANN index?

**Answer**

An update is usually a delete plus an insert: the changed text is re-embedded and the new vector inserted. Deletes are typically tombstones — the record is marked and skipped at query time — because removing nodes from an HNSW graph or rebalancing IVF lists is expensive. Tombstones waste space and, in graphs, can weaken connectivity, so periodic compaction or rebuilds reclaim space and restore quality. Inserts into HNSW cost a search plus link updates. IVF centroids are fixed at build time, so heavy drift in the data requires retraining.

---

## Senior

### Q1. How do you estimate and reduce the memory of a vector index?

**Answer**

Estimate raw vectors as N × d × bytes per value, then add index overhead: for HNSW about N × 2M × 4 bytes for layer-0 links, plus IDs, metadata, and write buffers; then multiply by the number of replicas. One million 768-dimension float32 vectors is about 3.07 GB, plus around 0.13 GB of links at M = 16. Reduce it with smaller embedding dimensions, float16 or int8 vectors, PQ codes with rescoring from disk, lower M where recall allows, storing only filterable metadata in the index, and removing stale or duplicate content. Always confirm recall and latency after each change.

---

### Q2. How do you monitor and maintain recall in production?

**Answer**

Sample real queries continuously, run them through exact search offline (on a snapshot or a subset of shards), and compute recall@k against the live index results, sliced by shard, filter type, and tenant. Alert when recall falls below target. Common causes of drift are accumulating tombstones, restrictive filters, distribution shifts that make IVF centroids stale, and parameter changes; fix them with compaction, rebuilds, retraining, or higher `ef` and `nprobe`. Also track downstream metrics — search success, RAG answer quality — because a small recall change may or may not matter to users.

---

### Q3. How do you implement strict multi-tenant isolation in vector search?

**Answer**

Derive the tenant from the authenticated session on the server; never accept a tenant ID from the client as a filter. Prefer physical or logical separation — a namespace, collection, or index per tenant — so a query can't reach another tenant's vectors even if a filter is wrong. If a shared index is unavoidable, enforce the tenant filter in a server-side layer that every query passes through, with tests asserting it can't be bypassed. Apply the same isolation to caches, logs, and backups, propagate deletions per tenant, and audit cross-tenant access attempts.

---

### Q4. When would you choose a database extension over a dedicated vector database?

**Answer**

Choose an extension in the existing database when vectors number in the low millions, query rates are moderate, and the data already lives there: filters become ordinary queries, deletes are transactional, and backups, access control, and operations already exist, with no sync pipeline to drift. Choose a dedicated vector database when the index outgrows a database server's memory, vector queries compete with transactional workloads, you need features such as advanced quantization, hybrid ranking, or very high query throughput with sharding, or independent scaling matters. Load-test with realistic data and filters before deciding, and define triggers for moving later.

---

### Q5. How would you search vectors on a phone without exhausting memory?

**Answer**

Keep packs small: only the downloaded courses, quantized to int8 or float16, with fewer dimensions if the model allows. Store them in a flat binary file with a documented layout and byte order, and memory-map it (`FileChannel.map` on Android, `Data(.alwaysMapped)` on iOS) so the OS pages data in on demand outside the managed heap. Pre-filter by metadata, scan with SIMD (Accelerate on iOS), and run off the main thread or in a background isolate. For tens of thousands of vectors, exact search takes milliseconds and needs no index. Beyond that, keep the index on the server.

---

## Staff Engineer

### Q1. Design the vector search tier for EduVerse at 50 million chunks with exam-night peaks.

**Answer**

Keep PostgreSQL (or the content store) as the source of truth, and feed a vector tier from a change stream: publish → embed → upsert, with an SLO of searchable within minutes. At 50 million 768-dimension vectors (about 154 GB float32), use int8 or PQ with rescoring, and shard by language or board so most queries hit one shard group; replicate shards for read throughput and availability. School-private notes go into per-school namespaces. Use HNSW with filter-during-search for grade and subject. Capacity-plan from load tests at peak QPS, add autoscaling for replicas ahead of known exam dates, and cache popular queries. Observability: p95 latency per shard, recall@10 from offline sampling, index freshness lag, tombstone ratio, and search success metrics. Rebuilds happen blue-green: build a new index, evaluate it, switch traffic, keep the old one for rollback.

---

### Q2. A data-erasure request requires deleting a merchant's data. How do you guarantee it's gone from vector search?

**Answer**

Map every place derived data lives: the primary vector index and its replicas, per-merchant namespaces, caches of search results, semantic caches, embedding caches keyed by content hash, analytics copies, and backups. Drive deletion from one workflow keyed by merchant and record IDs: delete from the source, delete vectors (or drop the merchant's namespace, which is why per-tenant namespaces help), invalidate caches, and record each step. Because deletes are tombstones, run compaction so data is physically removed within the policy's deadline, and handle backups according to retention policy. Verify by querying for the deleted IDs and by exact search of a few known texts, and keep an audit record that the erasure completed.

---

### Q3. Search latency is fine, but users say results got worse after an index rebuild. How do you investigate?

**Answer**

Quantify first: compare search success metrics before and after, and run the labelled retrieval evaluation against both the old and new indexes. Then check what changed in the rebuild: was the embedding model or version different for some records (mixed vector spaces), was normalisation or the distance metric changed, were build parameters (M, efConstruction, nlist, PQ settings) or search parameters lowered, did IVF centroids train on a skewed sample, were filters' metadata fields mapped differently, or was the rebuild incomplete (missing shards or records)? Measure recall against exact search on the new index. If the old index is still available, switch traffic back while fixing it. Prevent recurrence by gating index switches on recall and retrieval-quality checks.

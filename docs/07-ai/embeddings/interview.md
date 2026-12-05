# Embeddings — Interview Questions

## Beginner

1. What is an embedding?
2. Why can't keyword search find "photosynthesis" for the query "how do plants eat"?
3. What is cosine similarity?
4. Why must queries and documents be embedded with the same model?
5. Name three features an app can build with embeddings.

## Intermediate

1. How does an embedding model turn a passage into one vector?
2. Why do systems normalise embeddings, and what does it change?
3. What is the cost of exact nearest-neighbour search, and when does it stop being practical?
4. How much memory do embeddings need, and how can you reduce it?
5. Where do embeddings perform poorly, and how do you compensate?

## Senior

1. How do you choose a similarity threshold for a feature such as a semantic cache?
2. Design on-device lesson search for an offline-first app.
3. How do you migrate a large corpus to a new embedding model safely?
4. What privacy risks do embeddings carry, and how do you handle them?
5. How do you evaluate whether one embedding model is better than another for your app?

## Staff Engineer

1. Design an embedding platform shared by search, RAG, recommendations, and caching.
2. Search quality dropped after a release, but no errors were logged. How do you investigate?
3. Should EduVerse run embeddings on device, on the server, or both? Justify the architecture.

---

# Model Interview Answers

## Beginner

### Q1. What is an embedding?

**Answer**

An embedding is a list of numbers — a vector — that represents the meaning of a piece of text, an image, or other data. An embedding model is trained so that things with similar meanings get vectors that are close together. That lets software compare meanings by measuring distances between vectors. Every vector from a given model has the same length, such as 384 or 768 numbers.

---

### Q2. Why can't keyword search find "photosynthesis" for the query "how do plants eat"?

**Answer**

Keyword search matches the words in the query against the words in documents. The query contains "plants" and "eat", while the lesson uses "photosynthesis", "light", and "chemical energy", so there's little overlap and the lesson scores poorly. Keyword search has no idea that eating and making food through photosynthesis are related. Embeddings fix this by comparing meanings rather than exact words.

---

### Q3. What is cosine similarity?

**Answer**

Cosine similarity measures how closely two vectors point in the same direction. It's the dot product of the vectors divided by the product of their lengths, giving a value from −1 to 1, where 1 means the same direction. Because it ignores length, a vector and a scaled copy of it have similarity 1. It's the most common way to compare text embeddings.

---

### Q4. Why must queries and documents be embedded with the same model?

**Answer**

Each embedding model creates its own vector space: what each dimension means depends entirely on how that model was trained. A vector from one model compared with a vector from another produces a number, but it has no meaning, even if both have the same number of dimensions. Even a new version of the same model can change the space. So every vector should be stored with its model ID, and only vectors from the same model should be compared.

---

### Q5. Name three features an app can build with embeddings.

**Answer**

Semantic search, which finds lessons or help articles by meaning rather than exact words. Recommendations, such as "similar practice questions" or "more lessons like this". Duplicate detection, such as merging forum posts that ask the same question. Others include retrieval for AI assistants, semantic caching of answers, and clustering support tickets.

---

## Intermediate

### Q1. How does an embedding model turn a passage into one vector?

**Answer**

The passage is tokenized, and a transformer encoder produces one contextual vector per token, attending across the whole input. A pooling step combines them into a single vector, typically by averaging or by taking a special summary token's vector. The result has a fixed number of dimensions regardless of passage length, and is often normalised to length 1. Text beyond the model's maximum input length is truncated, which is why long documents are split into chunks first. The model was trained contrastively, so passages that should match end up close together.

---

### Q2. Why do systems normalise embeddings, and what does it change?

**Answer**

Normalising scales each vector to length 1. Then cosine similarity equals the plain dot product, because the lengths in the denominator are 1, so query-time scoring skips square roots and divisions. Euclidean distance between unit vectors is √(2 − 2·cos), so ranking by distance and by cosine gives the same order. Normalising once at insert time makes every later comparison cheaper. It doesn't change rankings for cosine, but it does if the model was trained for raw dot product where length carries meaning, so follow the model's guidance.

---

### Q3. What is the cost of exact nearest-neighbour search, and when does it stop being practical?

**Answer**

Exact search scores the query against every vector, costing O(N·d) multiply-adds, plus O(N log k) to keep the top k in a min-heap. For a few thousand vectors on a phone or a few hundred thousand on a server, that's milliseconds and perfectly fine — and it gives perfect recall. It becomes impractical when N reaches millions with high query rates, because each query touches every vector and memory bandwidth becomes the bottleneck. Then approximate nearest-neighbour indexes such as HNSW or IVF trade a little recall for sub-linear search.

---

### Q4. How much memory do embeddings need, and how can you reduce it?

**Answer**

Raw memory is N × dimensions × bytes per value: one million 768-dimension float32 vectors take about 3.07 GB, before index overhead and metadata. Reduce it with fewer dimensions (a smaller model, or one trained to allow truncated vectors), lower precision (float16 halves it, int8 quarters it, binary cuts it 32× and is usually followed by rescoring with full vectors), and by indexing only what's needed (filtering out duplicates and stale content). On mobile, store vectors in contiguous typed arrays rather than lists of boxed numbers.

---

### Q5. Where do embeddings perform poorly, and how do you compensate?

**Answer**

They blur exact identifiers (order IDs, product codes), numbers and amounts, negation ("allowed" vs "not allowed"), and rare domain jargon the model didn't see in training. They also struggle with very short queries and with languages the model handles poorly. Compensate with hybrid search that combines embeddings with keyword search, exact lookups for identifiers, metadata filters, a re-ranking step, and domain-specific evaluation — or a domain-tuned model. Never use similarity alone for decisions where a near-miss matters, such as financial actions.

---

## Senior

### Q1. How do you choose a similarity threshold for a feature such as a semantic cache?

**Answer**

Collect hundreds of labelled pairs from real traffic: question pairs that should and shouldn't share an answer, including hard near-misses ("boiling point at sea level" vs "on Everest"). Score them with the production model, then compute precision and recall at candidate thresholds. For a semantic cache, a false positive serves a wrong answer, so pick a threshold with very high precision even if recall is low. For suggestions, favour recall. Recalibrate whenever the model, prompt, or domain changes, and monitor online signals such as users rejecting cached answers.

---

### Q2. Design on-device lesson search for an offline-first app.

**Answer**

When a course is downloaded, ship its chunk vectors (precomputed on the server, ideally int8, tagged with `modelId`) alongside the content, stored in a contiguous file or a database BLOB. At query time, embed the query with an on-device model — which must be the same model as the stored vectors — or fall back to keyword search if it isn't available. Score with brute force (thousands of vectors take milliseconds), run off the main thread, debounce typing, and discard stale results. Combine with an on-device keyword index for exact terms. Re-download vectors when the server's model changes, and measure offline search success separately.

---

### Q3. How do you migrate a large corpus to a new embedding model safely?

**Answer**

Treat it as a data migration. Create a separate index for the new model, turn on dual writes so new and changed content is embedded with both models, and backfill existing content in resumable batches keyed by content hash. Verify completeness, then evaluate the new index on a labelled retrieval set and shadow real queries against both. Switch query embedding and search together in one configuration change, monitor search metrics, and keep the old index and dual writes for a rollback window before deleting it. Budget the compute, the temporary double storage, and any rate limits on the embedding service.

---

### Q4. What privacy risks do embeddings carry, and how do you handle them?

**Answer**

Embeddings aren't anonymous: research has shown that the original text can be partially reconstructed from vectors, and nearest-neighbour queries can reveal whether similar content exists. Embedding personal data therefore creates new copies of personal data. Redact identifiers before embedding where possible, apply the same access controls, encryption, retention, and deletion rules as the source text, and delete vectors when the source is deleted. Scope indexes by tenant or user so searches can't cross boundaries, and be cautious about sending personal text to third-party embedding services.

---

### Q5. How do you evaluate whether one embedding model is better than another for your app?

**Answer**

Build a labelled retrieval set from real queries: for each query, the documents that should be found. Embed the corpus with each candidate model and measure recall@k, MRR, or nDCG (see [Semantic Search](../semantic-search/README.md)), sliced by language, subject, and query type. Add hard cases: synonyms, jargon, negation, IDs. Compare cost factors too: dimensions (storage and search time), embedding latency and price, maximum input length, and whether it can run on device. Public benchmarks are a starting point, but your own data decides. Confirm with an online experiment measuring search success.

---

## Staff Engineer

### Q1. Design an embedding platform shared by search, RAG, recommendations, and caching.

**Answer**

Provide one embedding service that wraps approved models, with batching, retries, and a cache keyed by `hash(text) + modelId`. A registry records each model's ID, dimensions, metric, maximum input, query/document conventions, and owners. Content pipelines call the service and write vectors with `modelId`, `contentHash`, tenant, and metadata into vector indexes owned by each use case — each index pinned to one model. Migrations follow a standard playbook: new index, dual writes, backfill, evaluation, switch, rollback window. Each consuming feature owns its own thresholds and evaluation sets. Enforce privacy rules centrally: redaction, tenant scoping, deletion propagation. Observe embedding latency, error rate, cache hit rate, backfill progress, index freshness, and cost per feature, with SLOs on freshness for search and RAG.

---

### Q2. Search quality dropped after a release, but no errors were logged. How do you investigate?

**Answer**

Silent quality drops in embedding systems usually come from mismatches. First confirm with metrics: click-through, zero-result rate, reformulation rate, and offline evaluation run against production. Then check what changed in the release: did query embedding move to a new model or version while the index didn't (or vice versa)? Did preprocessing change — lowercasing, a query prefix, truncation, language detection? Did normalisation or the distance metric change? Is a partial backfill mixing models in one index? Did a threshold or filter change? Compare the vectors for a sample query between versions, check `modelId` distributions in the index, and roll back the suspected change. Afterwards, add guards: refuse cross-model comparisons, alert on zero-result rates, and run the retrieval evaluation in CI.

---

### Q3. Should EduVerse run embeddings on device, on the server, or both? Justify the architecture.

**Answer**

Both, with clear rules. The server embeds the full catalogue with the best model the team can afford, because it can upgrade models and re-index centrally, and it powers online search, RAG, and recommendations. For offline-first use, downloaded courses include server-computed vectors, quantized to keep downloads small. Query embedding on device is only valid if the device runs the same model; if a suitable small model exists, use it for offline queries (private and instant); otherwise fall back to on-device keyword search offline and server embedding online. This avoids mixing vector spaces, keeps the app size reasonable, and keeps a single source of truth. Track online and offline search success separately, and version downloaded vector packs so a model change triggers a refresh.

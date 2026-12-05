# Semantic Search — Interview Questions

## Beginner

1. What is the difference between keyword search and semantic search?
2. What is an inverted index?
3. Why do search boxes wait a moment before sending a request?
4. What is a zero-result rate, and why track it?
5. Why shouldn't a payments app match transaction IDs approximately?

## Intermediate

1. Explain BM25 and what its parameters do.
2. What is hybrid search, and why combine lexical and dense retrieval?
3. How does reciprocal rank fusion work, and why use ranks instead of scores?
4. Compare bi-encoders and cross-encoders.
5. Explain precision@k, recall@k, MRR, and nDCG.

## Senior

1. Design a latency budget for a hybrid search request and explain where to cut first.
2. How do you build and maintain a labelled evaluation set for search?
3. How do you use click data without being misled by position bias?
4. How would you implement search-as-you-type on Android and iOS correctly?
5. How would you support multilingual and mixed-language queries?

## Staff Engineer

1. Design EduVerse's search system end to end, including offline search.
2. A new embedding model improved offline nDCG but online lesson starts dropped. What happened, and what do you do?
3. How would you safely add LLM query rewriting to an existing search pipeline?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between keyword search and semantic search?

**Answer**

Keyword search finds documents that contain the words in the query, so it's exact but misses documents that say the same thing in other words. Semantic search ranks documents by meaning, usually with embeddings, so "how do plants eat" can find a lesson on photosynthesis. Semantic search, however, can blur exact codes, names, and numbers. Good production search combines both.

---

### Q2. What is an inverted index?

**Answer**

An inverted index maps each word (term) to the list of documents that contain it, often with how many times it appears. It's like the index at the back of a book. To answer a query, the engine reads only the lists for the query's terms instead of scanning every document. It's the core data structure behind keyword search engines.

---

### Q3. Why do search boxes wait a moment before sending a request?

**Answer**

This is called debouncing: the app waits until the user pauses typing, for example for 300 ms, before searching. Without it, typing "photosynthesis" would send a request for every letter, wasting network, battery, and server capacity. Results for half-typed words are rarely useful anyway. Apps also cancel any older request when a new one starts so stale results don't replace fresh ones.

---

### Q4. What is a zero-result rate, and why track it?

**Answer**

The zero-result rate is the share of searches that return no results. A high or rising rate means users are searching for things the system can't find — missing content, misspellings, other languages, or broken indexing. It's easy to measure and directly actionable: you can read the failing queries and fix them. It's one of the first metrics to put on a search dashboard.

---

### Q5. Why shouldn't a payments app match transaction IDs approximately?

**Answer**

A transaction ID, UTR, or order number identifies exactly one record, and a near-match is a different transaction. Showing a "similar" transaction could lead a merchant to refund or dispute the wrong payment. IDs should go to an exact lookup on an indexed field, and if there's no match the app should say so. Approximate matching is for natural-language queries, not identifiers.

---

## Intermediate

### Q1. Explain BM25 and what its parameters do.

**Answer**

BM25 scores a document by summing, over query terms, the term's IDF times a term-frequency component adjusted for document length. IDF makes rare terms count more than common ones. The `k1` parameter (around 1.2) controls saturation: extra occurrences of a term help less and less, approaching a cap of k1 + 1. The `b` parameter (around 0.75) controls length normalisation: a match in a long document counts less than in a short one, since long documents contain more words by chance. It's fast because it only touches documents in the query terms' posting lists, and it's strong on exact terms but can't handle synonyms.

---

### Q2. What is hybrid search, and why combine lexical and dense retrieval?

**Answer**

Hybrid search runs lexical retrieval (BM25 over an inverted index) and dense retrieval (embeddings over an ANN index), then merges the candidate lists. The two fail differently: lexical misses paraphrases and synonyms, while dense blurs exact codes, names, numbers, and rare terms. Combining them covers both kinds of query, and documents that both methods rank highly are usually the best results. The merged list is often re-ranked by a cross-encoder for final ordering.

---

### Q3. How does reciprocal rank fusion work, and why use ranks instead of scores?

**Answer**

RRF gives each document a score of 1 / (k + rank) from every list it appears in and sums them, with k typically 60. Documents ranked well by several methods rise to the top, while documents found by only one still appear. Ranks are used because BM25 scores and cosine similarities are on different, query-dependent scales; adding them requires fragile normalisation. RRF needs no tuning beyond k and no training data, which makes it a robust default before investing in learned ranking.

---

### Q4. Compare bi-encoders and cross-encoders.

**Answer**

A bi-encoder embeds the query and each document separately into vectors and compares them by similarity, so document vectors can be precomputed and searched over millions of items in milliseconds. A cross-encoder reads the query and a document together and outputs a single relevance score, so it can model how specific query words relate to document words — more accurate, but every pair needs a full model pass and nothing can be precomputed. So bi-encoders retrieve candidates, and cross-encoders re-rank the top few dozen within the latency budget.

---

### Q5. Explain precision@k, recall@k, MRR, and nDCG.

**Answer**

Precision@k is the fraction of the top k results that are relevant — how much of what we show is useful. Recall@k is the fraction of all relevant documents that appear in the top k — whether we found what exists. MRR averages 1 / rank of the first relevant result across queries, rewarding getting one good result near the top. nDCG uses graded relevance: each result's gain (2^grade − 1) is discounted by log₂(rank + 1), summed, and divided by the score of the ideal ordering, so it rewards putting the best results first. Each needs labelled judgments; teams track several because they answer different questions.

---

## Senior

### Q1. Design a latency budget for a hybrid search request and explain where to cut first.

**Answer**

Set an end-to-end target, for example p95 under 300 ms as perceived on mobile, then split it: client debounce aside, network round trip, then server stages — query understanding and query embedding (~20 ms), BM25 and ANN in parallel (~15 ms), fusion and filters (a few ms), cross-encoder re-ranking (~60 ms for 50 candidates) — with headroom. Measure each stage in traces. Cut first where cost is highest and quality impact lowest: usually re-rank fewer candidates, use a smaller re-ranker, or skip re-ranking for navigational queries such as exact codes. Cache query embeddings for popular queries, and tune ANN parameters against recall. Re-check nDCG after each cut.

---

### Q2. How do you build and maintain a labelled evaluation set for search?

**Answer**

Sample real queries from logs, stratified by frequency (head and long tail), language, user segment, and query type (concept, code, name, question), with privacy review. For each query, pool candidates from several systems and have trained labellers (teachers for EduVerse) grade them 0–3 using written guidelines; measure agreement between labellers. LLM-drafted labels can speed this up if a human-validated sample confirms their quality. Use the set to compute nDCG and recall per segment for every change, and refresh it regularly: add queries from new failure reports and new content areas, and retire stale ones. Keep a held-out portion to avoid tuning to the test.

---

### Q3. How do you use click data without being misled by position bias?

**Answer**

Users click higher positions more regardless of relevance, so raw CTR by result favours whatever is already ranked high. Log impressions and clicks with ranks, then use techniques that account for position: compare CTR at the same position across variants (A/B tests), run small randomised interleaving or result-swapping experiments to estimate position effects, and weight clicks by inverse propensity when using them as training labels. Prefer downstream success signals — lesson started, problem solved, no immediate reformulation — over clicks alone. Combine online signals with offline labelled metrics before deciding.

---

### Q4. How would you implement search-as-you-type on Android and iOS correctly?

**Answer**

On Android, hold the query in a `MutableStateFlow` in a ViewModel, then `debounce` (around 300 ms), `distinctUntilChanged`, and `flatMapLatest` into the network call so the previous request is cancelled when the query changes; expose the result with `stateIn` and handle loading, empty, and error states. On iOS, use `.searchable` with `.task(id: query)`: the task restarts on every change, a `Task.sleep` at the start provides the debounce, and cancellation propagates to the `URLSession` call. On both, set a minimum query length, never let an older response overwrite a newer one, log a `queryId` with impressions and clicks, and show useful empty states.

---

### Q5. How would you support multilingual and mixed-language queries?

**Answer**

Detect language and script in query understanding, and handle transliteration (Hinglish written in Latin script) by normalising or generating variants. Use language-aware analysers for lexical search (tokenization, stemming per language; Indic scripts need proper Unicode handling) and a multilingual embedding model for dense retrieval so a Hindi query can match English content and vice versa. Index content in each language it exists in, and tag documents with language metadata for filtering or boosting the user's preferred language. Evaluate separately per language segment, because aggregate metrics hide regressions in smaller languages, and track zero-result rates per language.

---

## Staff Engineer

### Q1. Design EduVerse's search system end to end, including offline search.

**Answer**

Content changes flow from the CMS into an indexing pipeline that chunks lessons, analyses text per language for a lexical index, embeds chunks with a versioned multilingual model into an ANN index, and stores metadata (grade, board, subject, school) for filters; private teacher notes go into per-school namespaces. The search API runs query understanding (language, codes, filters), BM25 and ANN in parallel, RRF fusion, filters during retrieval, and cross-encoder re-ranking of the top 50 within a ~100 ms server budget, logging `queryId`, component versions, and stage timings. Offline, downloaded courses include a small lexical index (and optionally a vector pack if the on-device embedder matches the server model); the app shows local results instantly and fuses server results when online. Quality is governed by a labelled set per language and query type, online metrics (zero results, reformulations, lesson starts), and A/B tests; freshness and latency have SLOs.

---

### Q2. A new embedding model improved offline nDCG but online lesson starts dropped. What happened, and what do you do?

**Answer**

Possible causes: the offline set doesn't represent real traffic (for example, it's English-heavy while the drop is in Hindi, or it lacks code and name queries); the rollout mixed vector spaces or changed preprocessing, so production differs from the offline setup; latency rose (bigger model) and users abandoned; or the model shifted results toward items that are relevant but less engaging or not grade-appropriate. Segment the online metrics by language, platform, query type, and latency bucket; compare production result lists with offline ones for sample queries; and check that query and document embeddings use the same model in production. Roll back or reduce the ramp while investigating, then fix the evaluation set's coverage so offline gains predict online results.

---

### Q3. How would you safely add LLM query rewriting to an existing search pipeline?

**Answer**

Treat the rewriter as an optional stage with a strict budget. Apply it only to queries likely to benefit (long natural-language questions, low-confidence results), not to IDs or codes detected by query understanding. Keep the original query as one retrieval input and add the rewrite as another, fusing both with RRF so a bad rewrite can't remove good results. Cache rewrites for popular queries, set a timeout with fallback to the original query, and keep the prompt server-side and versioned. Evaluate on the labelled set by segment and run an A/B test watching nDCG, latency, cost per search, and lesson starts. Log the rewrite with each request for debugging, and protect against prompt injection by treating the query as data.

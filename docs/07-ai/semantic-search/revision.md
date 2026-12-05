# Semantic Search — Revision Sheet

## Remember These Concepts

* Semantic search = query understanding → lexical + dense retrieval → fusion → re-ranking → rules.
* Inverted index: term → posting list; a query reads only its terms' lists.
* BM25: rare terms count more (IDF), repetition saturates (k1), long documents are penalised (b).
* Dense retrieval finds paraphrases; it blurs codes, names, numbers — so use hybrid.
* RRF fuses by rank: Σ 1 / (k + rank), k ≈ 60; no score normalisation needed.
* Bi-encoders retrieve (precomputed vectors); cross-encoders re-rank a short list (per-pair model runs).
* Offline metrics: precision@k, recall@k, MRR, nDCG. Online: CTR, zero results, reformulations.
* Clicks have position bias; confirm changes with labelled sets and A/B tests.
* Debounce and cancel on the client; enforce access on the server.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Inverted index | Map from term to the documents containing it |
| Posting list | The documents (and counts) for one term |
| BM25 | Lexical ranking function |
| Dense retrieval | Retrieval by embedding similarity |
| Hybrid search | Lexical + dense combined |
| RRF | Reciprocal rank fusion |
| Bi-encoder / cross-encoder | Separate vs joint encoding of query and document |
| Relevance judgment | Label saying how relevant a document is to a query |
| nDCG | Position-discounted graded relevance, normalised |
| Zero-result rate | Share of searches with no results |

## Key Formulas / Rules

```
IDF(t)  = ln(1 + (N − df + 0.5) / (df + 0.5))
BM25    = Σ IDF × tf(k1+1) / (tf + k1(1 − b + b|d|/avgdl))
RRF(d)  = Σ 1 / (k + rank)
P@k     = relevant in top k / k        R@k = relevant in top k / all relevant
MRR     = mean(1 / rank of first relevant)
nDCG@k  = Σ (2^g − 1)/log₂(i + 1)  ÷  ideal
```

## Related Chapters

* [Embeddings](../embeddings/README.md) — dense vectors
* [Vector Databases](../vector-db/README.md) — ANN retrieval and filters
* [RAG](../rag/README.md) — retrieval for LLM answers
* [HashMap](../../02-data-structures/09-hashmap/README.md) and [Trie](../../02-data-structures/15-trie/README.md) — index structures
* [Observability](../../08-system-design/observability/README.md) — per-stage latency

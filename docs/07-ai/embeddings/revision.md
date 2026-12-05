# Embeddings — Revision Sheet

## Remember These Concepts

* An embedding is a fixed-length vector representing meaning; similar texts → nearby vectors.
* Embedding models are transformer encoders + pooling, trained contrastively on matching pairs.
* Cosine = dot ÷ lengths; measures direction, ignores length.
* Normalise to unit length → cosine equals dot product and ranks like Euclidean distance.
* Vectors from different models or versions are **not** comparable; store `modelId` with each vector.
* Exact search is O(N·d) plus O(N log k) for top-k with a heap; ANN indexes for large N.
* Storage = N × dims × bytes; int8 is 4× smaller than float32, binary 32×.
* Embeddings blur IDs, numbers, and negation — combine with keyword search.
* Thresholds must be calibrated per model on labelled data.
* Changing models = re-embed everything into a new index, evaluate, switch, keep rollback.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Embedding | Dense vector representing meaning |
| Dimension | Number of values in the vector |
| Encoder | Model that reads the whole input and outputs vectors |
| Pooling | Combining token vectors into one |
| Contrastive training | Pull matching pairs together, push others apart |
| Cosine similarity | Cosine of the angle between two vectors |
| Unit vector | Vector of length 1 |
| Quantization | Storing values with fewer bits |
| Content hash | Hash of embedded text; detects changes |
| Re-indexing | Re-embedding a corpus with a new model |

## Key Formulas / Rules

```
a · b = Σ aᵢ bᵢ
‖a‖ = √Σ aᵢ²
cos(a, b) = (a · b) / (‖a‖ ‖b‖)
unit vectors: cos = a · b,   ‖a − b‖ = √(2 − 2 cos)
exact search = O(N · d) + O(N log k)
memory = N × d × bytes per value
```

## Related Chapters

* [Large Language Models](../llm/README.md) — tokens and transformers
* [Vector Databases](../vector-db/README.md) — ANN indexes and filtering
* [Semantic Search](../semantic-search/README.md) — hybrid ranking with keywords
* [Heap](../../02-data-structures/13-heap/README.md) — top-k selection
* [CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md) — why contiguous vectors scan fast
* [Caching](../../08-system-design/caching/README.md) — semantic caches

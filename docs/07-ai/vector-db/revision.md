# Vector Databases — Revision Sheet

## Remember These Concepts

* A vector database stores IDs, vectors, metadata, and namespaces, and answers nearest-neighbour queries fast.
* Exact search is O(N·d); trees fail in high dimensions; ANN indexes give up a little recall for speed.
* HNSW: layered graph; greedy descent through upper layers, beam search (`ef`) on layer 0.
* IVF: k-means centroids; scan only the `nprobe` nearest lists.
* PQ: split vectors into sub-vectors, store one-byte codebook IDs; often rescored with full vectors.
* Recall@k = overlap with exact top-k ÷ k; recall loss is silent, so measure it.
* Filter during search or partition; post-filtering returns too few results.
* Tenant isolation is enforced by the server, ideally with namespaces.
* Deletes are tombstones until compaction; the index is a rebuildable copy.
* Start simple: brute force → database extension → dedicated vector database.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| ANN | Approximate nearest neighbour search |
| HNSW | Hierarchical navigable small world graph index |
| `M` / `ef` | Links per node / beam width in HNSW |
| IVF | Inverted file index of clusters |
| `nlist` / `nprobe` | Number of clusters / clusters scanned per query |
| PQ | Product quantization (compressed codes) |
| Recall@k | Share of true top-k returned |
| Pre/post-filter | Filter before/after the ANN search |
| Namespace | Partition of an index, e.g. per tenant |
| Tombstone | Marker for a deleted record awaiting compaction |

## Key Formulas / Rules

```
exact search        = O(N · d)
IVF work            ≈ nlist · d + (nprobe / nlist) · N · d
HNSW memory         ≈ N · d · 4 B + N · 2M · 4 B
PQ memory           = N · m bytes
recall@k            = |ANN ∩ exact| / k
post-filter results ≈ k × filter selectivity
```

## Related Chapters

* [Embeddings](../embeddings/README.md) — what the vectors are
* [Semantic Search](../semantic-search/README.md) — hybrid ranking and evaluation
* [Graph](../../02-data-structures/16-graph/README.md) — graph traversal behind HNSW
* [Heap](../../02-data-structures/13-heap/README.md) — candidate and result queues
* [Scalability](../../08-system-design/scalability/README.md) — sharding and replicas

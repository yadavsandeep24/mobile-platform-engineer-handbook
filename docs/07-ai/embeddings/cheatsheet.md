# Embeddings — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| What | Fixed-length vector representing meaning |
| Made by | Transformer encoder + pooling, trained contrastively |
| Default metric | Cosine (normalise, then dot product) |
| Golden rule | Same model + version for queries and documents |
| Store with | `modelId`, `contentHash`, metadata |
| Weak at | Exact IDs, numbers, negation |

## Complexity Quick Reference

| Operation | Cost | Why |
| --------- | ---: | --- |
| Embed one text | One encoder pass | Grows with tokens |
| One similarity | O(d) | One pass over dimensions |
| Exact search | O(N · d) | Score every vector |
| Top-k selection | O(N log k) | Min-heap of size k |
| Re-index | O(N) encoder passes | Every document again |

## Storage Quick Reference (1 million vectors)

| Dims | float32 | int8 | binary |
| ---: | ------: | ---: | -----: |
| 384 | 1.54 GB | 384 MB | 48 MB |
| 768 | 3.07 GB | 768 MB | 96 MB |
| 1,024 | 4.10 GB | 1.02 GB | 128 MB |

## Vectors by Platform

| Platform | Type | Fast math |
| -------- | ---- | --------- |
| Android / Kotlin | `FloatArray` | Plain loops; BLOB in Room |
| iOS | `[Float]` | Accelerate `vDSP`; `NLEmbedding` on device |
| Flutter | `Float32List` | Loops; `Isolate.run` for big scans |
| React Native | `Float32Array` | Native module via JSI for large indexes |

## Production Checklist

- [ ] One embedding model per index; `modelId` stored and checked
- [ ] Vectors normalised at insert; metric matches the model's training
- [ ] Re-embed only on `contentHash` change; embeddings cached by hash + model
- [ ] Thresholds calibrated on labelled pairs from real data
- [ ] Keyword search alongside embeddings for IDs and exact terms
- [ ] PII redacted before embedding; vectors protected like the source text
- [ ] Re-index plan: new index, dual writes, evaluate, switch, rollback window

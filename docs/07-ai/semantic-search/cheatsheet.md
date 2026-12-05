# Semantic Search — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Pipeline | Understand → retrieve (BM25 + dense) → fuse → re-rank → rules |
| Lexical | Inverted index + BM25 (k1 ≈ 1.2, b ≈ 0.75) |
| Dense | Bi-encoder + ANN |
| Fusion | RRF, k ≈ 60 |
| Re-rank | Cross-encoder on top ~50 |
| Quality | nDCG offline; CTR, zero results online |

## Complexity Quick Reference

| Stage | Cost | Why |
| ----- | ---: | --- |
| BM25 | O(Σ posting lengths) | Only query terms' lists |
| Top-k | O(c log k) | Heap |
| Dense | ANN, sub-linear typical | Graph or cluster index |
| RRF | O(total candidates) | Hash map pass |
| Cross-encoder | O(c) model runs | One transformer pass per pair |

## Which Retrieval for Which Query?

| Query type | Method |
| ---------- | ------ |
| IDs, UTRs, order numbers | Exact field lookup |
| Amounts, dates | Structured filters |
| Codes, names, rare terms | Lexical (BM25) |
| Paraphrases, questions | Dense |
| Everything else | Hybrid + re-rank |

## Search UI by Platform

| Platform | Debounce + cancel |
| -------- | ----------------- |
| Android | `debounce` + `distinctUntilChanged` + `flatMapLatest` |
| iOS | `.searchable` + `.task(id:)` + `Task.sleep` |
| Flutter | `Timer` debounce + generation counter |
| React Native | `setTimeout` + `AbortController` in `useEffect` cleanup |

## Production Checklist

- [ ] Query understanding detects IDs, codes, filters, language
- [ ] Lexical and dense retrieval fused by rank
- [ ] Re-ranker within an explicit latency budget
- [ ] Labelled evaluation set, segmented by language and query type
- [ ] `queryId`, impressions, clicks with rank, component versions logged
- [ ] Zero-result and reformulation rates on a dashboard
- [ ] Access and tenant filters enforced server-side

# Semantic Search — Homework

## Exercise 1

A corpus has 1,000 documents. The term "chlorophyll" appears in 10 of them and "plant" in 500. Using `IDF(t) = ln(1 + (N − df + 0.5) / (df + 0.5))`, compute both IDF values. What does the difference mean for ranking?

## Exercise 2

With `k1 = 1.2` and a document of exactly average length (so the length factor is 1), compute the BM25 term-frequency part `tf × (k1 + 1) / (tf + k1)` for tf = 1, 2, 5, and 10. What value does it approach, and why is that useful?

## Exercise 3

BM25 returns `[a, b, c]` and dense retrieval returns `[c, a, d]`. Compute RRF scores with k = 60 and give the fused ranking.

## Exercise 4

For one query, the labelled relevant documents are r1 (grade 3), r2 (grade 1), and r3 (grade 2). The system returns `[x, r1, y, r2, z]`. Compute precision@5, recall@5, reciprocal rank, and nDCG@5.

## Exercise 5

Design query routing for PayFlow's merchant search box. For each query, say how it should be handled: (a) `402918337465`; (b) `refund 1499`; (c) `customers asking for invoice copies`; (d) `pf_order_88213`; (e) `why was settlement held`.

---

# Model Homework Answers

### Exercise 1

```
chlorophyll: ln(1 + (1000 − 10 + 0.5) / (10 + 0.5)) = ln(1 + 94.33) = ln(95.33) ≈ 4.557
plant:       ln(1 + (1000 − 500 + 0.5) / (500 + 0.5)) = ln(2) ≈ 0.693
```

A match on "chlorophyll" is worth about **6.6×** a match on "plant". Rare terms say much more about what a document is about, so BM25 lets them dominate the score; very common terms barely move rankings.

---

### Exercise 2

| tf | tf × 2.2 / (tf + 1.2) |
| -: | --------------------: |
| 1 | 1.000 |
| 2 | 1.375 |
| 5 | 1.774 |
| 10 | 1.964 |

It approaches **k1 + 1 = 2.2** as tf grows. This **saturation** means a document can't win just by repeating a word 50 times (a classic way to game TF-IDF): the second occurrence helps, the tenth barely does.

---

### Exercise 3

| Doc | BM25 rank | Dense rank | RRF |
| --- | --------: | ---------: | --: |
| a | 1 | 2 | 1/61 + 1/62 ≈ **0.03252** |
| c | 3 | 1 | 1/63 + 1/61 ≈ **0.03227** |
| b | 2 | — | 1/62 ≈ **0.01613** |
| d | — | 3 | 1/63 ≈ **0.01587** |

Fused ranking: **a, c, b, d**. Documents found by both methods (a, c) beat documents found by only one, even when the single-list rank was good (b was second in BM25).

---

### Exercise 4

* Precision@5 = relevant in top 5 ÷ 5 = 2 ÷ 5 = **0.40**
* Recall@5 = 2 found ÷ 3 relevant = **0.667**
* Reciprocal rank = first relevant at rank 2 → **0.5**

```
DCG  = (2³ − 1)/log₂3 + (2¹ − 1)/log₂5 = 4.417 + 0.431 = 4.847
IDCG = (2³ − 1)/log₂2 + (2² − 1)/log₂3 + (2¹ − 1)/log₂4 = 7 + 1.893 + 0.5 = 9.393
nDCG@5 = 4.847 / 9.393 ≈ 0.516
```

The low nDCG reflects two problems: the best document isn't first, and r3 (grade 2) wasn't retrieved at all.

---

### Exercise 5

| Query | Handling |
| ----- | -------- |
| (a) `402918337465` | 12 digits → looks like a UTR: **exact** lookup on the indexed UTR field; if none, say "no transaction with this UTR" |
| (b) `refund 1499` | Parse into **structured filters**: type = refund, amount = ₹1,499; show exact matches sorted by date |
| (c) `customers asking for invoice copies` | Natural-language intent → **hybrid search** over help articles and the merchant's own tickets |
| (d) `pf_order_88213` | Matches the order-ID pattern → **exact** lookup on order ID |
| (e) `why was settlement held` | Question → **hybrid** help-article search, re-ranked; may feed a RAG answer |

The router runs **before** semantic retrieval: identifiers and amounts are never matched fuzzily, and every lookup is scoped to the authenticated merchant on the server.

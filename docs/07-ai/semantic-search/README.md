# Semantic Search

> **Volume 7 – AI**
>
> *"Keywords find what you typed. Semantics finds what you meant. Good search does both."*

---

## 1. Introduction

After the [Embeddings](../embeddings/README.md) chapter, EduVerse replaced its keyword search with embedding search. Students searching *"how do plants eat"* finally found the photosynthesis lesson. The team celebrated.

A week later, complaints arrived from the other direction:

* *"NCERT 8.7 exercise 3"* returned general chapters about the topic instead of the exact exercise.
* *"Newton's 2nd law"* ranked a lesson about Newton's biography above the physics lesson.
* A teacher searching for a colleague's notes by name got notes by people with similar-sounding names.

Embedding search understands meaning but blurs exact codes, names, and numbers. Keyword search is exact but misses paraphrases. **Semantic search**, done well, is a **pipeline** that combines both, re-ranks the best candidates with a more accurate model, applies business rules, and is measured continuously against what users actually need.

<!-- diagram: diagrams/01-keyword-vs-semantic.mmd -->
```mermaid
flowchart TB
    Q1["'how do plants eat'"] --> S1["semantic: photosynthesis ✓<br/>keyword: weak match"]
    Q2["'NCERT 8.7 exercise 3'"] --> K2["keyword: exact code ✓<br/>semantic: may miss"]
    S1 --> H["hybrid search<br/>gets both"]
    K2 --> H
```

This chapter turns the building blocks — [Embeddings](../embeddings/README.md) and [Vector Databases](../vector-db/README.md) — into a production search system.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain lexical search with inverted indexes and BM25.
* Combine lexical and dense retrieval with reciprocal rank fusion (RRF).
* Explain bi-encoders and cross-encoders, and why re-ranking is applied only to a few candidates.
* Measure search quality offline (precision, recall, MRR, nDCG) and online (CTR, zero-result rate, reformulations).
* Budget latency across pipeline stages.
* Build responsive, cancellable search UIs on Android, iOS, Flutter, and React Native.

---

## 2. Why Was Semantic Search Needed?

### The Problem: Words Are a Lossy Signal of Intent

People describe the same need in different words (**vocabulary mismatch**): "make food" vs "photosynthesis", "payout" vs "settlement". They also type short, ambiguous, misspelled, and mixed-language queries ("plants khana kaise banate hain"). Matching words alone can't bridge that gap.

### How Search Evolved

| Stage | Idea | Limitation |
| ----- | ---- | ---------- |
| **Boolean retrieval** | Documents match AND/OR/NOT conditions | No ranking; all-or-nothing |
| **TF-IDF, BM25** | Rank by how often query terms appear, weighted by rarity, adjusted for length. BM25 came from the Okapi research system in the 1990s | Exact terms only; no synonyms |
| **Learning to rank** | A model combines many signals (text scores, popularity, freshness) | Needs labelled data and features |
| **Dense retrieval** | Embed queries and documents; nearest neighbours by meaning | Weak on exact codes, names, numbers |
| **Hybrid + re-ranking** | Lexical and dense candidates, fused, then re-ranked by a cross-encoder | More components and latency to manage |

<!-- diagram: diagrams/02-history.mmd -->
```mermaid
flowchart TB
    A["Boolean retrieval<br/>AND, OR, NOT"] --> B["TF-IDF and BM25<br/>ranked by term statistics"]
    B --> C["learning to rank<br/>models combine signals"]
    C --> D["dense retrieval<br/>embeddings + ANN"]
    D --> E["hybrid + re-ranking<br/>lexical, dense, cross-encoder"]
```

> **Clarification:** "Semantic search" is often used to mean "embedding search". In this book it means **search that ranks by meaning and intent**, which in practice is a hybrid of lexical and dense retrieval plus re-ranking.

---

## 3. Problem Statement

> **How can an app return the most useful results for short, messy, multilingual queries — within a latency budget — and prove that changes make search better?**

### EduVerse

Students search lessons, exercises, and videos by concept, by syllabus code, by teacher name, in English, Hindi, or a mix. Results must respect grade and board, and search must work partially offline for downloaded courses.

### PayFlow

Merchants search transactions ("UTR 4029…", "₹1,499 yesterday", "refunds to food delivery customers") and help articles ("why is my payout late"). Transaction search is mostly **structured and exact**; help search is mostly **semantic**.

### Engineering Challenge

| Application | Query style | What must work |
| ----------- | ----------- | -------------- |
| Messaging App | Names, phrases | Exact names and recent messages |
| Video Streaming | Topics, titles | Paraphrases and typos |
| FinTech App | IDs, amounts, dates | Exact match first, never fuzzy |
| EdTech App | Concepts, codes, Hinglish | Both meaning and exact codes |
| AI Assistant | Natural questions | Best passages for the model ([RAG](../rag/README.md)) |

Engineers must decide:

* Which retrieval methods generate candidates, and how are they combined?
* Where does re-ranking happen, and on how many candidates?
* How is quality measured before and after each change?
* What does the UI do while results are loading, and when the query changes?

---

## 4. Internal Working

### The Pipeline

<!-- diagram: diagrams/03-pipeline.mmd -->
```mermaid
flowchart TB
    Q["query"] --> U["understand<br/>normalise, language, spelling"]
    U --> L["lexical: BM25<br/>inverted index"]
    U --> D["dense: embedding<br/>ANN index"]
    L --> F["fuse: RRF"]
    D --> F
    F --> R["re-rank top 50<br/>cross-encoder"]
    R --> B["filters and rules<br/>grade, freshness"]
```

| Stage | Job | Typical tools |
| ----- | --- | ------------- |
| Query understanding | Normalise case and Unicode, detect language, fix spelling, detect IDs and filters | Rules, small models |
| Lexical retrieval | Find documents containing the query terms | Inverted index + BM25 |
| Dense retrieval | Find documents with similar meaning | Embeddings + ANN index |
| Fusion | Merge candidate lists into one ranking | Reciprocal rank fusion |
| Re-ranking | Score the top candidates more accurately | Cross-encoder model |
| Rules | Apply filters, boosts, deduplication, diversity | Business logic |

### Lexical Retrieval: the Inverted Index

An **inverted index** maps each term to a **posting list**: the documents containing it (and how many times). It's a map from term to documents, like the [HashMap](../../02-data-structures/09-hashmap/README.md) you already know; prefix and autocomplete features often use a [Trie](../../02-data-structures/15-trie/README.md).

<!-- diagram: diagrams/04-inverted-index.mmd -->
```mermaid
flowchart TB
    T1["'light'"] --> P1["d1 · d4"]
    T2["'plants'"] --> P2["d3"]
    T3["'energy'"] --> P3["d1 ×2"]
    P1 ~~~ N["query reads only the<br/>posting lists of its terms"]
```

Before indexing, text is **tokenized** and normalised: lowercased, punctuation removed, sometimes stemmed ("plants" → "plant"), with very common **stop words** ("the", "in") optionally dropped.

### BM25

**BM25** scores a document for a query by summing, over each query term *t*:

```
score(t, d) = IDF(t) × tf × (k1 + 1) / (tf + k1 × (1 − b + b × |d| / avgdl))
IDF(t)      = ln(1 + (N − df + 0.5) / (df + 0.5))
```

| Symbol | Meaning |
| ------ | ------- |
| `tf` | How many times *t* appears in document *d* |
| `df` | How many documents contain *t* |
| `N` | Number of documents |
| `|d|`, `avgdl` | Length of *d*, average document length |
| `k1` (≈ 1.2) | How quickly extra repetitions stop helping (**saturation**) |
| `b` (≈ 0.75) | How strongly long documents are penalised |

<!-- diagram: diagrams/05-bm25.mmd -->
```mermaid
flowchart TB
    S["BM25 score for a term"] --> I["IDF<br/>rare terms count more"]
    S --> F["term frequency<br/>saturates via k1"]
    S --> L["length normalisation<br/>long docs penalised via b"]
    I --> Sum["sum over query terms"]
    F --> Sum
    L --> Sum
```

In words: rare terms count more, repeating a term helps less and less, and a match in a short document counts more than the same match in a long one.

> **Note:** The IDF formula above is the variant used by Lucene-based engines; textbooks show small variations. The ingredients are the same.

### Dense Retrieval

Dense retrieval embeds the query and finds the nearest document vectors ([Vector Databases](../vector-db/README.md)). The model that embeds queries and documents **separately** is a **bi-encoder**: document vectors are precomputed, so only the query is embedded at search time.

### Bi-Encoders vs Cross-Encoders

<!-- diagram: diagrams/06-bi-cross.mmd -->
```mermaid
flowchart TB
    subgraph BI["bi-encoder · retrieval"]
        Q1["query → vector"] --> C1["compare with<br/>precomputed doc vectors"]
    end
    subgraph CE["cross-encoder · re-ranking"]
        Q2["query + doc together"] --> C2["one relevance score<br/>per pair"]
    end
    BI ~~~ CE
```

| | Bi-encoder | Cross-encoder |
| - | ---------- | ------------- |
| Input | Query and document separately | Query and document together |
| Output | Two vectors, compared by cosine | One relevance score |
| Precompute documents? | Yes | No — every pair runs the model |
| Speed | Millisecond search over millions | Too slow for more than tens or hundreds of pairs |
| Accuracy | Good | Better: it sees how query words relate to document words |

That's why cross-encoders **re-rank** a short list rather than retrieve.

### Fusion: Reciprocal Rank Fusion

BM25 scores and cosine similarities live on different scales, so adding them directly is meaningless without careful normalisation. **Reciprocal rank fusion (RRF)** uses only ranks:

```
RRF(d) = Σ over lists  1 / (k + rank of d in that list)       (k = 60 is common)
```

<!-- diagram: diagrams/07-rrf.mmd -->
```mermaid
flowchart TB
    L["BM25 ranks<br/>d3, d4, d1"] --> F["score = Σ 1 / (60 + rank)"]
    D["dense ranks<br/>d1, d3, d4, d2"] --> F
    F --> R["fused: d3, d1, d4, d2"]
```

A document ranked well by **both** methods rises to the top; a document found by only one method still appears. The constant *k* dampens the advantage of first place, so one list can't dominate.

### The Retrieval Funnel

<!-- diagram: diagrams/08-funnel.mmd -->
```mermaid
flowchart TB
    A["5 M chunks"] --> B["~200 candidates<br/>BM25 + ANN, ms"]
    B --> C["~50 after fusion<br/>and filters"]
    C --> D["top 10 after<br/>cross-encoder re-rank"]
```

Cheap methods narrow millions of documents to a few hundred; the expensive re-ranker only sees the top few dozen.

### Measuring Quality

<!-- diagram: diagrams/09-metrics.mmd -->
```mermaid
flowchart TB
    M["search quality"] --> O["offline<br/>labelled queries"]
    M --> N["online<br/>user behaviour"]
    O --> O1["precision@k · recall@k<br/>MRR · nDCG"]
    N --> N1["CTR · zero results<br/>reformulation · time to click"]
```

**Offline metrics** use a set of queries with **relevance judgments** (labels saying which documents are relevant, sometimes graded 0–3):

| Metric | Formula / idea | Answers |
| ------ | -------------- | ------- |
| Precision@k | Relevant results in top *k* ÷ *k* | How much of what we show is useful? |
| Recall@k | Relevant results in top *k* ÷ all relevant | Did we find what exists? |
| MRR | Average of 1 ÷ rank of the first relevant result | How soon does the first good result appear? |
| nDCG@k | Graded gains discounted by position, divided by the ideal | Are the *best* results at the top? |

**Online metrics** come from user behaviour: click-through rate (CTR), **zero-result rate**, **reformulation rate** (users rewriting their query), time to first click, and successful outcomes (lesson started, article solved the problem).

> **Clarification:** Clicks are biased — users click higher positions more regardless of quality (**position bias**). Use them as signals alongside labelled evaluation, and run A/B tests for important changes.

---

## 5. Search Index Representation

### Lexical Index

```
term       → posting list
"light"    → [(d1, tf=1), (d4, tf=1)]
"energy"   → [(d1, tf=2)]
"plants"   → [(d3, tf=1)]
```

Plus per-document lengths and the average length for BM25.

### Search Request and Event Records

| Record | Fields | Why |
| ------ | ------ | --- |
| Request | `queryId`, query text, filters (grade, board, language), locale | One ID ties results and clicks together |
| Response | Ranked `lessonId`s, scores per stage, model and index versions | Debugging and attribution |
| Impression event | `queryId`, result IDs as shown | Denominator for CTR |
| Click event | `queryId`, `lessonId`, rank | Online quality and future training data |

### Runtime Caveats

* **On the server**, the lexical engine and the vector index may be one system (a search engine with vector fields) or two queried in parallel.
* **On the device**, offline search over downloaded lessons is usually lexical (a small inverted index or SQLite full-text search), optionally with exact vector search over a small pack ([Vector Databases §12](../vector-db/README.md#12-android-example)).
* **Query text is personal data** in many contexts; log it under the same privacy rules as other user content.

---

## 6. Step-by-Step Execution

Four EduVerse snippets, one query: *"how do plants make food from light"*.

| ID | Text |
| -- | ---- |
| d1 | Photosynthesis converts light energy into chemical energy in leaves |
| d2 | Newton's second law: force equals mass times acceleration |
| d3 | Plants make food from sunlight, water and carbon dioxide |
| d4 | Light travels in straight lines and reflects from mirrors |

<!-- diagram: diagrams/10-worked-example.mmd -->
```mermaid
flowchart TB
    Q["'how do plants make<br/>food from light'"] --> B["BM25: d3 3.66,<br/>d4 0.75, d1 0.70"]
    Q --> D["dense: d1, d3, d4, d2"]
    B --> R["RRF: d3 .03252, d1 .03227,<br/>d4 .03200, d2 .01563"]
    D --> R
```

**Step 1: Tokenize.** After lowercasing and removing stop words ("how", "do", "from", "in", "into", "and"), the query terms are **plants, make, food, light**. Document lengths: d1 = 7, d2 = 9, d3 = 7, d4 = 6 terms; average = 7.25.

**Step 2: IDF.** "plants", "make", and "food" each appear in 1 of 4 documents: IDF = ln(1 + 3.5 / 1.5) ≈ **1.204**. "light" appears in 2: IDF = ln(1 + 2.5 / 2.5) = ln 2 ≈ **0.693**.

**Step 3: BM25 scores** (k1 = 1.2, b = 0.75, every tf = 1):

* d3 matches plants, make, food. Length factor = 0.25 + 0.75 × 7 / 7.25 ≈ 0.974. Each term contributes 1.204 × 2.2 / (1 + 1.2 × 0.974) ≈ 1.221, so d3 ≈ **3.664**.
* d4 matches light in a short document: 0.693 × 2.2 / (1 + 1.2 × 0.871) ≈ **0.746**.
* d1 matches light in a longer document: ≈ **0.703**.
* d2 matches nothing.

BM25 ranking: **d3, d4, d1**. Lexically, the mirror lesson (d4) beats photosynthesis (d1), because both contain only "light" and d4 is shorter.

**Step 4: Dense ranking.** The embedding index (illustrative) ranks by meaning: **d1, d3, d4, d2** — photosynthesis is the best conceptual match.

**Step 5: Fuse with RRF (k = 60).**

| Doc | BM25 rank | Dense rank | RRF score |
| --- | --------: | ---------: | --------: |
| d3 | 1 | 2 | 1/61 + 1/62 = **0.03252** |
| d1 | 3 | 1 | 1/63 + 1/61 = **0.03227** |
| d4 | 2 | 3 | 1/62 + 1/63 = **0.03200** |
| d2 | — | 4 | 1/64 = **0.01563** |

Fused ranking: **d3, d1, d4, d2**. Photosynthesis climbs from third to second; the mirror lesson drops to third.

**Step 6: Re-rank.** A cross-encoder reads the query with each of the top candidates and may refine the order further (for example, swapping d1 above d3). Here the list is already sensible.

**Step 7: Evaluate.** If the labels say d1 is perfect (grade 3) and d3 is good (grade 2), the result list d3, d1, d4 has nDCG@3 = 7.42 / 8.89 ≈ **0.834** (§11 computes it). Putting d1 first would score 1.0.

---

## 7. Time Complexity

| Stage | Cost | Why |
| ----- | ---: | --- |
| Tokenize query | O(query length) | One pass |
| BM25 retrieval | O(Σ posting-list lengths of query terms) | Only documents containing a query term are touched |
| Top-k selection | O(candidates · log k) | Heap ([Heap](../../02-data-structures/13-heap/README.md)) |
| Dense retrieval | ANN cost, typically sub-linear in N | [Vector Databases §7](../vector-db/README.md#7-time-complexity) |
| RRF fusion | O(total candidates) | One pass with a hash map |
| Cross-encoder re-rank | O(c) model runs, each costing a transformer pass over query + document | Every pair is a full model evaluation |

Common terms have long posting lists, which is one reason engines drop or down-weight stop words.

**Best case:** a query with rare terms, small candidate lists, re-ranking 20 items — tens of milliseconds.
**Worst case:** common terms with huge posting lists, broad filters, and re-ranking hundreds of items — the re-ranker dominates and blows the budget.

### Latency Budget

<!-- diagram: diagrams/12-latency-budget.mmd -->
```mermaid
flowchart TB
    A["embed query · ~20 ms"] --> B["BM25 + ANN in parallel · ~15 ms"]
    B --> C["fuse + filter · ~2 ms"]
    C --> D["re-rank 50 · ~60 ms"]
    D --> E["total ≈ 100 ms<br/>illustrative"]
```

| Stage | Illustrative budget |
| ----- | ------------------: |
| Embed query | ~20 ms |
| BM25 + ANN (in parallel) | ~15 ms |
| Fusion and filters | ~2 ms |
| Re-rank 50 candidates | ~60 ms |
| **Server total** | **≈ 100 ms** |

> **Real hardware caveat:** These numbers are a planning illustration, not a benchmark. Measure each stage separately in production traces ([Observability](../../08-system-design/observability/README.md)) — the slowest stage is the one to optimise, and the re-ranker is usually it.

On top of the server time, mobile users pay network latency, which is why the client debounces typing and cancels outdated requests.

---

## 8. Space Complexity

| Component | Grows with | Notes |
| --------- | ---------- | ----- |
| Inverted index | Total tokens in the corpus | Compressed posting lists are compact |
| Vector index | N × dims × bytes (+ graph links) | Usually the largest part ([Vector Databases §8](../vector-db/README.md#8-space-complexity)) |
| Re-ranker model | Model parameters | Loaded once per server; GPU or CPU memory |
| Event logs | Searches × results shown | Retention policy needed |

On a device, an inverted index for a few downloaded courses is small — usually far smaller than the course's videos — and SQLite's full-text search can host it.

---

## 9. Advantages and Risks

**Advantages:**

* Finds results for paraphrases, synonyms, and some cross-language queries.
* Hybrid retrieval keeps exact matches for codes, names, and IDs.
* Re-ranking lifts the best results to the top where users look.
* Offline and online metrics make quality measurable and changes safe.

**Risks:**

* **Exactness loss:** dense-only search mangles IDs, numbers, and names.
* **Latency creep:** every added stage costs milliseconds; re-rankers are expensive.
* **Silent regressions:** a new model or tokenizer can quietly reduce quality.
* **Position bias:** naive click metrics reward whatever is already on top.
* **Privacy:** query logs reveal what users are looking for.
* **Filter leaks:** search over private content must enforce access on the server.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

A minimal BM25 index and reciprocal rank fusion, reproducing §6.

```kotlin
import kotlin.math.ln

/** A minimal BM25 index: an inverted index from term to (docId → term frequency). */
class Bm25Index(docs: Map<String, String>, private val k1: Double = 1.2, private val b: Double = 0.75) {
    private val postings = HashMap<String, MutableMap<String, Int>>()
    private val lengths = HashMap<String, Int>()
    private val avgLength: Double
    private val n = docs.size

    init {
        for ((id, text) in docs) {
            val terms = tokenize(text)
            lengths[id] = terms.size
            for (t in terms) postings.getOrPut(t) { HashMap() }.merge(id, 1, Int::plus)
        }
        avgLength = lengths.values.average()
    }

    private fun idf(term: String): Double {
        val df = postings[term]?.size ?: 0
        return ln(1 + (n - df + 0.5) / (df + 0.5))
    }

    /** Scores only documents that contain at least one query term. */
    fun search(query: String): List<Pair<String, Double>> {
        val scores = HashMap<String, Double>()
        for (term in tokenize(query).toSet()) {
            val docs = postings[term] ?: continue                     // unknown term: skip
            val idf = idf(term)
            for ((id, tf) in docs) {
                val norm = 1 - b + b * lengths.getValue(id) / avgLength   // long docs are penalised
                scores.merge(id, idf * tf * (k1 + 1) / (tf + k1 * norm), Double::plus)
            }
        }
        return scores.entries.sortedByDescending { it.value }.map { it.key to it.value }
    }

    companion object {
        private val stopWords = setOf("how", "do", "the", "in", "and", "from", "into", "a", "of")
        fun tokenize(text: String): List<String> =
            text.lowercase().split(Regex("[^a-z0-9]+")).filter { it.isNotBlank() && it !in stopWords }
    }
}

/** Reciprocal rank fusion: score(d) = Σ 1 / (k + rank of d in each list). */
fun rrf(vararg rankings: List<String>, k: Int = 60): List<Pair<String, Double>> {
    val scores = HashMap<String, Double>()
    for (ranking in rankings) {
        ranking.forEachIndexed { index, id -> scores.merge(id, 1.0 / (k + index + 1), Double::plus) }
    }
    return scores.entries.sortedByDescending { it.value }.map { it.key to it.value }
}

fun main() {
    val docs = mapOf(
        "d1" to "Photosynthesis converts light energy into chemical energy in leaves",
        "d2" to "Newton's second law: force equals mass times acceleration",
        "d3" to "Plants make food from sunlight, water and carbon dioxide",
        "d4" to "Light travels in straight lines and reflects from mirrors",
    )
    val bm25 = Bm25Index(docs).search("how do plants make food from light")
    println("BM25:  " + bm25.joinToString { (id, s) -> "$id %.3f".format(s) })

    val dense = listOf("d1", "d3", "d4", "d2")          // from the embedding index (illustrative)
    val fused = rrf(bm25.map { it.first }, dense)
    println("RRF:   " + fused.joinToString { (id, s) -> "$id %.5f".format(s) })
}
```

Output:

```
BM25:  d3 3.664, d4 0.746, d1 0.703
RRF:   d3 0.03252, d1 0.03227, d4 0.03200, d2 0.01563
```

What happens internally:

* `postings` is the inverted index: a `HashMap` from term to a map of document → term frequency, built in one pass over the corpus.
* `search` touches only the posting lists of the query's terms, so d2 is never scored by BM25.
* The tokenizer's stop-word list and `[^a-z0-9]+` split are deliberately simple; it would drop Hindi text entirely. Production analysers handle Unicode, stemming, and per-language rules.
* `rrf` adds `1 / (k + rank)` per list using 1-based ranks; d2 appears in the fused list even though BM25 never found it.

---

## 11. Dart Example

Offline evaluation metrics, computed exactly as a search team's evaluation job would.

```dart
import 'dart:math';

/// Relevance labels for one query: docId → grade (0 = irrelevant … 3 = perfect).
typedef Judgments = Map<String, int>;

double precisionAtK(List<String> results, Judgments rel, int k) =>
    results.take(k).where((d) => (rel[d] ?? 0) > 0).length / k;

double recallAtK(List<String> results, Judgments rel, int k) {
  final relevant = rel.values.where((g) => g > 0).length;
  return relevant == 0 ? 0 : results.take(k).where((d) => (rel[d] ?? 0) > 0).length / relevant;
}

/// 1 / rank of the first relevant result (0 if none).
double reciprocalRank(List<String> results, Judgments rel) {
  for (var i = 0; i < results.length; i++) {
    if ((rel[results[i]] ?? 0) > 0) return 1 / (i + 1);
  }
  return 0;
}

/// Normalised discounted cumulative gain: rewards putting the best results first.
double ndcgAtK(List<String> results, Judgments rel, int k) {
  double dcg(List<int> grades) {
    var sum = 0.0;
    for (var i = 0; i < grades.length && i < k; i++) {
      sum += (pow(2, grades[i]) - 1) / (log(i + 2) / ln2);
    }
    return sum;
  }

  final actual = dcg([for (final d in results) rel[d] ?? 0]);
  final ideal = dcg(rel.values.toList()..sort((a, b) => b.compareTo(a)));
  return ideal == 0 ? 0 : actual / ideal;
}

void main() {
  final queries = <String, (List<String>, Judgments)>{
    'how do plants make food': (['d3', 'd1', 'd4'], {'d1': 3, 'd3': 2}),
    'newton second law': (['d4', 'd2', 'd1'], {'d2': 3}),
  };
  var mrr = 0.0;
  for (final MapEntry(key: q, value: (results, rel)) in queries.entries) {
    final rr = reciprocalRank(results, rel);
    mrr += rr / queries.length;
    print('$q: P@3=${precisionAtK(results, rel, 3).toStringAsFixed(2)} '
        'R@3=${recallAtK(results, rel, 3).toStringAsFixed(2)} '
        'RR=${rr.toStringAsFixed(2)} nDCG@3=${ndcgAtK(results, rel, 3).toStringAsFixed(3)}');
  }
  print('MRR=${mrr.toStringAsFixed(2)}');
}
```

Output:

```
how do plants make food: P@3=0.67 R@3=1.00 RR=1.00 nDCG@3=0.834
newton second law: P@3=0.33 R@3=1.00 RR=0.50 nDCG@3=0.631
MRR=0.75
```

<!-- diagram: diagrams/11-ndcg.mmd -->
```mermaid
flowchart TB
    G["gain = 2^grade − 1"] --> D["discount = log₂(rank + 1)"]
    D --> S["DCG = Σ gain ÷ discount"]
    S --> N["nDCG = DCG ÷ ideal DCG<br/>example: 7.42 ÷ 8.89 = 0.834"]
```

What happens internally:

* For the first query, DCG = (2² − 1)/log₂2 + (2³ − 1)/log₂3 = 3 + 4.417 = 7.417. The ideal order (d1 then d3) gives 7 + 1.893 = 8.893, so nDCG = 0.834.
* For the second query, the only relevant document is at rank 2: RR = 0.5, and nDCG = (7 / log₂3) / 7 ≈ 0.631.
* Precision@3 penalises the irrelevant d4 in both lists, while recall@3 is perfect — the metrics answer different questions.
* `log(i + 2) / ln2` converts a natural log to log₂, matching the standard nDCG definition.

---

## 12. Android Example

A search ViewModel that waits for a pause in typing, skips duplicate queries, and cancels the previous request when the query changes.

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.FlowPreview
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.debounce
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn

data class SearchHit(val lessonId: String, val title: String, val snippet: String)

/** App-defined boundary to EduVerse's hybrid search API. */
interface SearchApi {
    suspend fun search(query: String, grade: Int): List<SearchHit>
}

sealed interface SearchUiState {
    data object Idle : SearchUiState
    data object Loading : SearchUiState
    data class Results(val query: String, val hits: List<SearchHit>) : SearchUiState
    data class Failed(val query: String) : SearchUiState
}

@OptIn(FlowPreview::class, ExperimentalCoroutinesApi::class)
class SearchViewModel(private val api: SearchApi, private val grade: Int) : ViewModel() {
    private val query = MutableStateFlow("")

    val state: StateFlow<SearchUiState> = query
        .map { it.trim() }
        .debounce(300)                       // wait for a pause in typing
        .distinctUntilChanged()              // "photo" → "photos" → "photo" sends once
        .flatMapLatest { q ->                // cancel the previous request when q changes
            if (q.length < 2) {
                flow { emit(SearchUiState.Idle) }
            } else {
                flow<SearchUiState> {
                    emit(SearchUiState.Loading)
                    emit(SearchUiState.Results(q, api.search(q, grade)))
                }.catch { emit(SearchUiState.Failed(q)) }
            }
        }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), SearchUiState.Idle)

    fun onQueryChanged(text: String) { query.value = text }
}
```

What happens internally:

* `debounce(300)` drops intermediate values typed within 300 ms of each other, so "p-h-o-t-o" sends one request, not five.
* `flatMapLatest` cancels the inner flow for the old query when a new one arrives; a Retrofit `suspend` call or OkHttp call bound to that coroutine is cancelled too, so stale responses never overwrite new ones.
* `catch` turns a network failure into a `Failed` state without crashing the outer flow; it doesn't intercept the cancellation used by `flatMapLatest`.
* `stateIn(... WhileSubscribed(5_000))` keeps the pipeline alive across short configuration changes (rotation) and stops it five seconds after the UI goes away.
* `debounce` and `flatMapLatest` are marked preview and experimental in kotlinx.coroutines, hence the `@OptIn`.

---

## 13. Flutter Example

Search quality can't be measured without impressions and clicks tied to a query. This list reports both against a `queryId`.

```dart
import 'package:flutter/material.dart';

/// One search the user ran; every click is reported against it.
class SearchSession {
  SearchSession({required this.queryId, required this.query, required this.resultIds});
  final String queryId;          // generated per search, sent with the request
  final String query;
  final List<String> resultIds;  // in the order shown
}

/// Analytics boundary: implemented with the app's event pipeline.
abstract interface class SearchAnalytics {
  void resultsShown(SearchSession s);
  void resultClicked(SearchSession s, String lessonId, int rank);
}

class SearchResultsList extends StatefulWidget {
  const SearchResultsList({
    super.key,
    required this.session,
    required this.titles,
    required this.analytics,
    required this.onOpen,
  });
  final SearchSession session;
  final Map<String, String> titles;
  final SearchAnalytics analytics;
  final void Function(String lessonId) onOpen;

  @override
  State<SearchResultsList> createState() => _SearchResultsListState();
}

class _SearchResultsListState extends State<SearchResultsList> {
  @override
  void initState() {
    super.initState();
    widget.analytics.resultsShown(widget.session);       // impressions: the denominator for CTR
  }

  @override
  void didUpdateWidget(SearchResultsList old) {
    super.didUpdateWidget(old);
    if (old.session.queryId != widget.session.queryId) {
      widget.analytics.resultsShown(widget.session);
    }
  }

  @override
  Widget build(BuildContext context) {
    final ids = widget.session.resultIds;
    if (ids.isEmpty) {
      return const Center(child: Text('No lessons found. Try different words.'));
    }
    return ListView.builder(
      itemCount: ids.length,
      itemBuilder: (context, index) {
        final id = ids[index];
        return ListTile(
          title: Text(widget.titles[id] ?? id),
          onTap: () {
            widget.analytics.resultClicked(widget.session, id, index + 1);   // 1-based rank
            widget.onOpen(id);
          },
        );
      },
    );
  }
}
```

What happens internally:

* `resultsShown` fires once per `queryId` (in `initState`, and in `didUpdateWidget` when the query changes), not on every rebuild — rebuilds would inflate impressions.
* The click event carries the **rank**, so the team can measure where users click and correct for position bias.
* An empty result list is logged too: the zero-result rate is one of the most actionable search metrics.
* `ListView.builder` builds only visible rows, so long result lists stay cheap.

---

## 14. iOS Example

SwiftUI's `.searchable` plus `.task(id:)` gives debouncing and cancellation almost for free.

```swift
import SwiftUI

struct LessonHit: Identifiable, Decodable, Sendable {
    let id: String
    let title: String
}

/// App-defined boundary to EduVerse's hybrid search endpoint.
protocol LessonSearching: Sendable {
    func search(_ query: String) async throws -> [LessonHit]
}

struct LessonSearchView: View {
    let searcher: any LessonSearching
    @State private var query = ""
    @State private var hits: [LessonHit] = []
    @State private var failed = false

    var body: some View {
        NavigationStack {
            List(hits) { hit in
                Text(hit.title)
            }
            .overlay {
                if failed { ContentUnavailableView("Search is unavailable", systemImage: "wifi.slash") }
            }
            .navigationTitle("Lessons")
            .searchable(text: $query, prompt: "Search in your own words")
            .task(id: query) {                      // restarts (and cancels the old task) on every change
                let q = query.trimmingCharacters(in: .whitespaces)
                guard q.count >= 2 else { hits = []; return }
                do {
                    try await Task.sleep(for: .milliseconds(300))   // debounce; throws if cancelled
                    hits = try await searcher.search(q)
                    failed = false
                } catch is CancellationError {
                    // a newer query replaced this one
                } catch {
                    failed = true
                }
            }
        }
    }
}
```

What happens internally:

* `.task(id: query)` cancels the running task and starts a new one whenever `query` changes. If the user keeps typing, `Task.sleep` throws `CancellationError` before any request is sent — that's the debounce.
* If a request is in flight when the query changes, the task is cancelled, and a `URLSession`-based `search` implementation cancels its network call.
* State is updated on the main actor because SwiftUI views and their tasks run there; only the network wait suspends.
* `LessonHit` is a `Sendable` value type, so results cross from the networking layer to the view safely without retain cycles.

---

## 15. React Native Example

Show on-device keyword results immediately (they work offline), then fuse in server results with RRF when they arrive.

```ts
// fuse.ts
export type Ranked = { id: string; title: string };

/**
 * Reciprocal rank fusion of several ranked lists (for example, on-device keyword
 * matches from downloaded lessons and the server's hybrid results).
 * Ranks are combined, never raw scores, so lists with different score scales mix safely.
 */
export function fuseRankings(lists: ReadonlyArray<ReadonlyArray<Ranked>>, k = 60): Ranked[] {
  const scores = new Map<string, { item: Ranked; score: number }>();
  for (const list of lists) {
    list.forEach((item, index) => {
      const entry = scores.get(item.id) ?? { item, score: 0 };
      entry.score += 1 / (k + index + 1);
      scores.set(item.id, entry);
    });
  }
  return [...scores.values()].sort((a, b) => b.score - a.score).map((e) => e.item);
}
```

```ts
// useMergedSearch.ts
import { useEffect, useState } from 'react';
import { fuseRankings, type Ranked } from './fuse';

/** Shows on-device results instantly, then fuses in server results when they arrive. */
export function useMergedSearch(
  query: string,
  searchLocal: (q: string) => Ranked[],
  searchServer: (q: string, signal: AbortSignal) => Promise<Ranked[]>,
): Ranked[] {
  const [results, setResults] = useState<Ranked[]>([]);

  useEffect(() => {
    const q = query.trim();
    if (q.length < 2) { setResults([]); return; }
    const local = searchLocal(q);
    setResults(local);                                   // instant, works offline

    const controller = new AbortController();
    const timer = setTimeout(() => {
      searchServer(q, controller.signal)
        .then((remote) => setResults(fuseRankings([remote, local])))
        .catch(() => { /* offline or aborted: keep local results */ });
    }, 250);

    return () => { clearTimeout(timer); controller.abort(); };
  }, [query, searchLocal, searchServer]);

  return results;
}
```

With local results `[photo-01, light-02]` and server results `[plants-03, photo-01, cells-04]`, `fuseRankings([remote, local])` returns `photo-01, plants-03, light-02, cells-04`: the lesson both sources agree on rises to the top.

What happens internally:

* RRF works on ranks, so a local keyword score and a server relevance score never need to be on the same scale.
* The local search runs synchronously on the JS thread; keep its index small (downloaded courses only), or move it into a native module (SQLite full-text search) so large lookups don't block rendering.
* Result arrays live in the **JS heap**; the network response arrives through the **native** networking layer.
* The effect cleanup clears the timer and aborts the request on every keystroke and on unmount.
* `searchLocal` and `searchServer` must be stable (`useCallback`), or the effect re-runs every render.

---

## 16. FinTech Example

### PayFlow's Two Kinds of Search

| Query | Right approach |
| ----- | -------------- |
| "UTR 402918337465" | Exact lookup on an indexed field — never fuzzy |
| "₹1,499 yesterday" | Parse into structured filters: amount = 1499, date = yesterday |
| "refunds to food delivery customers" | Structured filters (type = refund) plus semantic match on merchant category |
| "why is my payout late" | Hybrid search over help articles, re-ranked |

### Rules

* **Detect identifiers first.** If the query looks like a UTR, order ID, or card's last four digits, route it to exact search and show exact matches above anything else.
* **Never show a "close" transaction as if it matched.** A near-miss on an amount or ID is worse than "no results".
* **Scope by merchant on the server.** Transaction search only ever covers the authenticated merchant's data.
* **Treat query logs as sensitive.** Queries can contain amounts, names, and phone numbers; mask them in analytics.

---

## 17. EdTech Example

| EduVerse challenge | Technique |
| ------------------ | --------- |
| "how do plants eat" | Dense retrieval |
| "NCERT 8.7 ex 3" | Query understanding detects a syllabus code → exact lexical match, boosted |
| Typos ("photosinthesis") | Fuzzy lexical matching, and dense retrieval (more robust to small typos) |
| Hinglish ("plants khana kaise banate") | Multilingual embedding model; transliteration in query understanding |
| Grade 8 student | Filter by grade and board during retrieval; boost the student's current chapter |
| Offline | On-device lexical index for downloaded courses, fused with server results when online |

### Measuring EduVerse Search

* **Offline:** 500 labelled queries (sampled from logs, labelled by teachers), nDCG@10 and recall@50 per change.
* **Online:** zero-result rate, reformulation rate, lesson-start rate after search, per language and grade.
* **Gate:** a change ships only if offline nDCG doesn't regress in any language segment and online metrics hold in an A/B test.

---

## 18. AI Example

### Search Inside AI Systems

| Use | Notes |
| --- | ----- |
| **RAG retrieval** | The same hybrid pipeline finds passages for the LLM; recall matters more because the model can skip irrelevant passages but can't use missing ones ([RAG](../rag/README.md)) |
| **Query rewriting** | An LLM can expand "newton 2nd law" into a clearer query; cache rewrites and keep the original query as one of the fused lists in case the rewrite drifts |
| **LLM re-ranking** | A general LLM can judge relevance, but it's slower and costlier than a cross-encoder; reserve it for small candidate sets or offline labelling |
| **Synthetic labels** | LLMs can draft relevance judgments for evaluation sets; validate a sample with humans |

> **Note:** Every model added to the pipeline (rewriter, embedder, re-ranker) is versioned and logged with the request, so a quality change can be traced to the component that caused it.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing in-app search for a large catalogue, you would combine lexical and dense retrieval, re-rank a short list, and track nDCG and zero-result rate per locale. |
| **Razorpay** | If designing transaction search for merchants, you would detect payment IDs and amounts and route them to exact, merchant-scoped lookups. |
| **Juspay** | If designing developer-docs search, you would boost exact API names and error codes while using semantic matching for "how do I…" questions. |
| **Paytm** | If designing help search in several languages, you would use a multilingual embedding model and measure quality separately per language. |
| **Physics Wallah** | If designing lecture search, you would detect chapter and exercise codes and fuse exact matches with semantic results. |
| **Teachmint** | If designing offline search for downloaded classes, you would ship a small lexical index and fuse it with server results when online. |

---

## 20. Architecture Insight

A Staff Engineer treats search as a **measured pipeline**: every stage has a job, a latency budget, a version, and a metric.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Retrieval | Lexical — exact, explainable | Dense — meaning, paraphrases |
| Fusion | RRF — simple, robust | Learned ranking — better, needs labels |
| Re-ranking depth | More candidates — better ordering | Fewer — lower latency and cost |
| Evaluation | Offline labels — controlled | Online behaviour — real, biased |
| Location | Server — complete, fresh | Device — offline, partial |

How experienced teams apply this:

* **Run lexical and dense retrieval together** and fuse by rank.
* **Detect IDs, codes, and filters** before semantic matching.
* **Re-rank only the top few dozen** candidates, within an explicit latency budget.
* **Keep a labelled evaluation set** and gate every change on it, per segment.
* **Log `queryId`, impressions, clicks, and component versions** for every search.

Experienced engineers ask:

> "Which queries are failing today — and how would we know?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's embedding-only search handles paraphrases well, but teachers report that syllabus codes, exercise numbers, and teacher names return poor results.

**Should the team:**

* **Option A** — Keep dense-only search and try a larger embedding model to fix exact queries?
* **Option B** — Build a hybrid pipeline: BM25 and dense retrieval in parallel, fused with RRF, re-ranked by a cross-encoder, with query understanding that detects codes and names?

<!-- diagram: diagrams/13-decision.mmd -->
```mermaid
flowchart TB
    Start["EduVerse search<br/>needs meaning + exact codes"] --> A
    Start --> B
    subgraph A["Option A — dense only"]
        A1["embeddings + ANN"] --> A2["great paraphrases<br/>misses codes, names"]
    end
    subgraph B["Option B — hybrid"]
        B1["BM25 + dense + RRF<br/>+ re-rank"] --> B2["both kinds of query<br/>measured by nDCG"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** A larger embedding model in Option A may improve paraphrase matching further, but embeddings are inherently fuzzy about exact tokens: "8.7" and "8.1" or two similar names stay close in vector space. It also requires re-embedding the whole corpus, with no guarantee the exact-match problem improves.

Option B adds a lexical index (cheap and mature), a fusion step (a few lines of code), and a re-ranker with a latency cost the team can budget. Exact codes and names match lexically and rise through fusion; paraphrases still come from dense retrieval. The labelled evaluation set, segmented by query type, shows the improvement before launch.

Production search systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| *Introduction to Information Retrieval* (Manning, Raghavan, and Schütze) | Classic textbook on indexing, ranking, and evaluation |
| *Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods* (Cormack, Clarke, and Büttcher, 2009) | The RRF paper |

---

## Chapter Summary

* Semantic search is a pipeline: query understanding, lexical and dense retrieval, fusion, re-ranking, and rules.
* BM25 ranks by term rarity, saturating frequency, and length normalisation over an inverted index.
* Dense retrieval finds paraphrases but blurs exact codes, names, and numbers — hybrid search keeps both.
* RRF fuses rankings by rank, avoiding incompatible score scales.
* Bi-encoders retrieve fast; cross-encoders re-rank a short list accurately.
* Measure offline (precision, recall, MRR, nDCG) and online (CTR, zero results, reformulations), correcting for position bias.
* Budget latency per stage, debounce and cancel on the client, and enforce access on the server.

**Next chapters:** [RAG](../rag/README.md) · [Agents](../agents/README.md) · [On-Device AI](../on-device-ai/README.md)

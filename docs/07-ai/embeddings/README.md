# Embeddings

> **Volume 7 – AI**
>
> *"An embedding turns meaning into geometry: similar ideas end up close together."*

---

## 1. Introduction

A student types *"how do plants eat"* into EduVerse's search box. The lesson they need is titled **"Photosynthesis: Converting Light into Chemical Energy"**.

Keyword search finds nothing: the words "plants" and "eat" barely appear in the lesson, and "photosynthesis" never appears in the query. The student concludes EduVerse has no lesson on the topic and gives up.

The problem is that keyword search matches **words**, while the student is searching for a **meaning**.

An **embedding** is a list of numbers — a **vector** — that represents the meaning of a piece of text (or an image, or audio). An **embedding model** is trained so that texts with similar meanings get vectors that are close together. "How do plants eat" and "photosynthesis converts light into chemical energy" end up as neighbours, even though they share almost no words.

<!-- diagram: diagrams/01-meaning-space.mmd -->
```mermaid
flowchart TB
    Q["'how do plants make food'"] --> M["embedding model"]
    D1["'photosynthesis converts light'"] --> M
    D2["'refund policy for fees'"] --> M
    M --> S["vector space"]
    S --> N["query and photosynthesis:<br/>close together"]
    S --> F["refund policy:<br/>far away"]
```

Embeddings are the foundation of most of this volume: [Vector Databases](../vector-db/README.md) store and search them, [Semantic Search](../semantic-search/README.md) ranks with them, [RAG](../rag/README.md) uses them to find context for a model, and semantic caches ([Caching §18](../../08-system-design/caching/README.md#18-ai-example)) use them to reuse answers.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what an embedding is and how an embedding model produces one.
* Compute and compare dot product, cosine similarity, and Euclidean distance.
* Explain why normalised vectors make cosine a dot product.
* Explain why vectors from different models or versions can't be compared.
* Estimate the cost of embedding text, searching vectors, and storing them.
* Store and search embeddings on Android, iOS, Flutter, and React Native.
* Plan a safe re-indexing when the embedding model changes.

---

## 2. Why Were Embeddings Invented?

### The Problem: Computers Compare Symbols, Not Meanings

To a computer, "car" and "automobile" are just different strings. Early text systems represented words as **one-hot vectors** — a vector as long as the vocabulary with a single 1 — or as **bag-of-words** counts. In those representations, every pair of different words is equally different. There's no notion that "car" is closer to "automobile" than to "banana".

### Dense Vectors Learned from Context

The **distributional hypothesis** — words that appear in similar contexts have similar meanings — led to learning short, **dense** vectors where every dimension carries some information.

| Stage | Idea | Limitation |
| ----- | ---- | ---------- |
| **One-hot / bag of words** | One dimension per vocabulary word | Huge, sparse, no similarity between different words |
| **Word vectors** (for example, word2vec, Mikolov et al., 2013) | Train vectors so words predict their neighbours | One vector per word, regardless of context ("bank" of a river vs a bank) |
| **Contextual models** (Transformers) | A token's vector depends on the surrounding text | Produces one vector per token, not per passage |
| **Sentence embeddings** (for example, Sentence-BERT, 2019) | Train a model to output one vector per passage, so similar passages are close | Quality depends on training data and domain |
| **Multimodal embeddings** (for example, CLIP, 2021) | Text and images share one vector space | Larger models; domain gaps remain |

<!-- diagram: diagrams/02-history.mmd -->
```mermaid
flowchart TB
    O["one-hot and bag of words<br/>sparse, no notion of similarity"] --> W["word vectors, 2013<br/>dense, similar words close"]
    W --> C["contextual models<br/>meaning depends on context"]
    C --> S["sentence embeddings<br/>one vector per passage"]
    S --> X["multimodal embeddings<br/>text and images, shared space"]
```

> **Clarification:** The embedding table inside a language model ([LLM §4](../llm/README.md#4-internal-working)) gives one vector per *token*. An **embedding model** in this chapter gives one vector per *text* — a sentence, paragraph, or document chunk — trained specifically so that distances reflect meaning.

---

## 3. Problem Statement

> **How can an app compare texts, images, or users by meaning — quickly, at scale, and consistently over time?**

### EduVerse

Students search in their own words, sometimes in Hindi or mixed Hindi-English. EduVerse needs to match those queries to lesson content, find similar practice questions, detect duplicate doubts in class forums, and retrieve the right lesson passages for the AI tutor.

### PayFlow

Support tickets describe the same problem in many different ways. PayFlow wants to group similar tickets, suggest relevant help articles, and categorise free-text transaction descriptions — while keeping personal data out of places it shouldn't be.

### Engineering Challenge

| Application | Embedding use | Challenge |
| ----------- | ------------- | --------- |
| Messaging App | Find related messages | Privacy of message content |
| Video Streaming | "More like this" lessons | Cold start for new videos |
| FinTech App | Group similar support tickets | Domain jargon, PII |
| EdTech App | Search lessons by meaning | Multilingual queries |
| AI Assistant | Retrieve context for answers | Freshness, re-indexing |

Engineers must decide:

* Which embedding model, and where does it run — on the server or on the device?
* Which similarity metric, and is the threshold for "similar enough" calibrated?
* How are vectors stored, and how much memory do they need?
* What happens when the model is upgraded?

---

## 4. Internal Working

### From Text to Vector

<!-- diagram: diagrams/03-encoder.mmd -->
```mermaid
flowchart TB
    T["text"] --> K["tokens"]
    K --> E["transformer encoder<br/>one vector per token"]
    E --> P["pooling<br/>mean or special token"]
    P --> V["fixed-length vector<br/>e.g. 384 or 768 dims"]
    V --> N["normalise to length 1"]
```

1. **Tokenize** the text ([LLM §4](../llm/README.md#4-internal-working)).
2. A **transformer encoder** produces one vector per token. Unlike a text generator, an encoder usually attends in both directions — each token sees the whole input.
3. **Pooling** combines the token vectors into one: commonly the average (mean pooling) or the vector of a special summary token.
4. The result is a **fixed-length vector** — the same number of **dimensions** (for example 384, 768, or 1,024) no matter how long the text was.
5. Many systems **normalise** the vector to length 1.

> **Note:** Embedding models have their own maximum input length. Text beyond it is usually truncated, and its meaning is lost. That's one reason documents are split into chunks before embedding ([RAG](../rag/README.md)).

### How Embedding Models Learn

Most modern embedding models are trained **contrastively**: the model sees pairs that should match (a question and a passage that answers it, two translations, a title and its article) and pairs that shouldn't. Training adjusts the model to pull matching pairs together and push non-matching ones apart.

<!-- diagram: diagrams/04-contrastive.mmd -->
```mermaid
flowchart TB
    A["question:<br/>'how do plants eat'"] --> P["matching passage<br/>'photosynthesis...'"]
    A --> X["non-matching passage<br/>'refund policy...'"]
    P --> U["pull closer"]
    X --> D["push apart"]
```

The training data defines what "similar" means. A model trained on general web text may not know that "UPI mandate" and "autopay" are related in PayFlow's world, or that "NCERT chapter 7" refers to a particular syllabus topic.

### Measuring Similarity

<!-- diagram: diagrams/05-metrics.mmd -->
```mermaid
flowchart TB
    M["compare vectors a, b"] --> D["dot product<br/>Σ aᵢ·bᵢ"]
    M --> C["cosine<br/>dot ÷ lengths, −1 to 1"]
    D ~~~ E["Euclidean distance<br/>straight-line gap"]
    M --> E
    C --> R["unit vectors: cosine = dot<br/>and same ranking as Euclidean"]
```

For vectors **a** and **b** with *d* dimensions:

| Metric | Formula | Meaning |
| ------ | ------- | ------- |
| **Dot product** | `a · b = Σ aᵢ bᵢ` | Larger = more similar; affected by vector length |
| **Cosine similarity** | `(a · b) / (‖a‖ ‖b‖)` | The cosine of the angle between them: 1 = same direction, 0 = unrelated, −1 = opposite |
| **Euclidean distance** | `‖a − b‖ = √Σ (aᵢ − bᵢ)²` | Smaller = more similar |

Here `‖a‖ = √Σ aᵢ²` is the vector's **length** (norm).

### Normalisation

<!-- diagram: diagrams/06-normalisation.mmd -->
```mermaid
flowchart TB
    V["raw vector<br/>length 0.95"] --> N["divide by length"]
    N --> U["unit vector<br/>length 1"]
    U --> D["cosine = dot product<br/>cheaper at query time"]
```

If every vector is scaled to length 1 (a **unit vector**), then:

* Cosine similarity **equals** the dot product, because the denominator is 1.
* Euclidean distance is `√(2 − 2·cos)`, so ranking by smallest distance gives the **same order** as ranking by largest cosine.

So most systems normalise vectors once, at insert time, and use the cheap dot product at query time.

> **Clarification:** Which metric to use is set by the embedding model's training. If a model's documentation says to use cosine, use cosine (or normalise and use dot). Using a metric the model wasn't trained for can quietly degrade results.

### The Same-Model Rule

Each embedding model defines its **own** vector space. Dimension 17 in one model means nothing in another — even a newer version of the same model.

<!-- diagram: diagrams/07-same-model.mmd -->
```mermaid
flowchart TB
    Q["query vector<br/>model v2"] --> C{"same model<br/>and version?"}
    D["document vector<br/>model v1"] --> C
    C -->|"no"| X["scores are meaningless<br/>re-embed documents"]
    C -->|"yes"| OK["compare"]
```

> **Note:** A dimension check catches some mistakes, but two different models can output the same number of dimensions. Store the model ID and version with every vector, and refuse to compare across them.

### Asymmetric Queries

Some embedding models are trained to embed short queries and long passages slightly differently — for example, by expecting a task-specific prefix on queries. Follow the model's documentation exactly; mixing up the query and document modes lowers retrieval quality.

---

## 5. Embedding Representation

### In Memory

An embedding is an array of floating-point numbers, usually **32-bit floats**:

```
bytes per vector = dimensions × bytes per value
768 dims × 4 bytes = 3,072 bytes ≈ 3 KB
```

Store vectors in **contiguous** typed arrays (`FloatArray`, `Float32List`, `[Float]`, `Float32Array`) rather than lists of boxed numbers. Contiguous memory is smaller and much faster to scan, because the CPU reads it sequentially through its caches ([CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md)).

### Stored Record

<!-- diagram: diagrams/08-vector-record.mmd -->
```mermaid
flowchart TB
    R["embedding row"] --> I["chunkId"]
    R --> M["modelId + version"]
    I ~~~ H["contentHash<br/>re-embed only on change"]
    M ~~~ V["vector<br/>float32 × dims"]
    R --> H
    R --> V
```

| Field | Purpose |
| ----- | ------- |
| `chunkId` | Which lesson passage, ticket, or product the vector represents |
| `modelId` + version | Which vector space it lives in |
| `contentHash` | Hash of the exact text embedded; re-embed only when it changes |
| `vector` | The numbers, usually normalised |
| metadata | Language, grade, subject, tenant — used for filtering ([Vector Databases](../vector-db/README.md)) |

### Compression

| Precision | Bytes per dimension | Trade-off |
| --------- | ------------------: | --------- |
| float32 | 4 | Full precision |
| float16 | 2 | Usually negligible quality loss |
| int8 (scalar quantization) | 1 | Small quality loss; 4× smaller than float32 |
| binary (1 bit) | 1/8 | Large loss; used for a fast first pass, then rescore with full vectors |

### Runtime Caveats

* **JVM / Android:** `FloatArray` is a contiguous primitive array. `List<Float>` boxes every value — avoid it for vectors.
* **Dart:** `Float32List` stores real 32-bit floats; a `List<double>` holds 64-bit doubles.
* **Swift:** `[Float]` is contiguous; Accelerate's `vDSP` functions operate on it directly with SIMD instructions.
* **Hermes / JavaScript:** `Float32Array` is backed by an `ArrayBuffer` (contiguous memory); a plain array of numbers is not guaranteed to be.

---

## 6. Step-by-Step Execution

Let's rank three lessons for the query *"how do plants make food"*. To keep the arithmetic readable, the vectors have **4 dimensions**; real embeddings have hundreds or thousands, and these numbers are invented for illustration.

| Text | Vector |
| ---- | ------ |
| Query: "how do plants make food" | q = [0.8, 0.1, 0.5, 0.1] |
| A: "Photosynthesis converts light into chemical energy" | [0.7, 0.2, 0.6, 0.0] |
| B: "Plant cells have cell walls" | [0.5, 0.6, 0.1, 0.3] |
| C: "Refund policy for course fees" | [0.0, 0.1, 0.1, 0.9] |

**Step 1: Lengths.** ‖q‖ = √(0.64 + 0.01 + 0.25 + 0.01) = √0.91 ≈ **0.9539**. Similarly ‖A‖ ≈ 0.9434, ‖B‖ ≈ 0.8426, ‖C‖ ≈ 0.9110.

**Step 2: Dot products.**

* q · A = 0.56 + 0.02 + 0.30 + 0.00 = **0.88**
* q · B = 0.40 + 0.06 + 0.05 + 0.03 = **0.54**
* q · C = 0.00 + 0.01 + 0.05 + 0.09 = **0.15**

**Step 3: Cosine similarities.**

* cos(q, A) = 0.88 / (0.9539 × 0.9434) ≈ **0.9778**
* cos(q, B) = 0.54 / (0.9539 × 0.8426) ≈ **0.6718**
* cos(q, C) = 0.15 / (0.9539 × 0.9110) ≈ **0.1726**

**Step 4: Rank.** Photosynthesis (0.978) > Plant cells (0.672) > Refund policy (0.173).

<!-- diagram: diagrams/09-worked-example.mmd -->
```mermaid
flowchart TB
    Q["query q"] --> A["photosynthesis<br/>cos = 0.978"]
    Q --> B["plant cells<br/>cos = 0.672"]
    Q --> C["refund policy<br/>cos = 0.173"]
    A --> R["rank: photosynthesis,<br/>plant cells, refund policy"]
```

**Step 5: Check with Euclidean distance.** After normalising, the distances are √(2 − 2 × 0.9778) ≈ 0.211, √(2 − 2 × 0.6718) ≈ 0.810, and √(2 − 2 × 0.1726) ≈ 1.286. Same order — as §4 promised.

**Step 6: Apply a threshold.** If EduVerse only shows results with cosine ≥ 0.5, the refund policy is filtered out entirely. The right threshold depends on the model and must be **calibrated on labelled examples** — 0.5 is not a universal constant.

> **Real hardware caveat:** With real models, cosine scores for unrelated texts often sit well above 0 (for example, 0.2–0.4), and the useful range is narrow. Compare scores only within one model, and choose thresholds from data, never by intuition.

---

## 7. Time Complexity

### Embedding Text

Embedding one text is one forward pass of the encoder: cost grows with the number of tokens (and, inside attention, with the square of the tokens up to the model's input limit). Embedding is far cheaper than generating text with an LLM, because it produces one vector rather than many sequential tokens.

| Operation | Cost | Why |
| --------- | ---: | --- |
| Embed one text of *t* tokens | O(t²·d) attention + O(t·d²) per layer | One encoder pass, no sequential decoding |
| Embed *N* documents | O(N) passes | Embarrassingly parallel; batch them |
| Re-embed after a model change | O(N) passes | Every document, again |

### Comparing Vectors

| Operation | Cost | Why |
| --------- | ---: | --- |
| One similarity | O(d) | One pass over the dimensions |
| Exact search over *N* vectors | O(N · d) | Score every vector |
| Keep the top *k* | O(N log k) | A min-heap of size *k* ([Heap](../../02-data-structures/13-heap/README.md)) |
| Approximate search (ANN) | Sub-linear in *N*, typically | An index visits only a small fraction of vectors ([Vector Databases](../vector-db/README.md)) |

<!-- diagram: diagrams/10-brute-force.mmd -->
```mermaid
flowchart TB
    Q["query vector"] --> S["score all n vectors<br/>O(n · d)"]
    S --> H["min-heap of size k<br/>O(n log k)"]
    H --> R["top k results"]
    S ~~~ L["fine for thousands<br/>ANN index for millions"]
```

**Best case:** a few thousand vectors on a phone — exact search finishes in milliseconds.
**Worst case:** tens of millions of vectors on a server — exact search is far too slow per query, so an ANN index is needed.

---

## 8. Space Complexity

```
index memory ≈ N × dims × bytes per dimension (+ index overhead)
```

<!-- diagram: diagrams/11-storage.mmd -->
```mermaid
flowchart TB
    F["float32<br/>4 bytes/dim → 3.07 GB"] --> I["int8<br/>1 byte/dim → 768 MB"]
    I --> B["binary<br/>1 bit/dim → 96 MB"]
    B --> T["smaller = less exact<br/>rescore top results"]
```

| Scenario | Vectors | Dims | Precision | Size |
| -------- | ------: | ---: | --------- | ---: |
| EduVerse lessons on device | 20,000 | 384 | float32 | 30.7 MB |
| Lesson chunks on server | 1,000,000 | 768 | float32 | 3.07 GB |
| Same, int8 | 1,000,000 | 768 | int8 | 768 MB |
| Same, binary | 1,000,000 | 768 | 1 bit | 96 MB |
| Help-centre corpus | 2,000,000 | 1,024 | float32 | 8.19 GB |

> **Note:** These are raw vector sizes. ANN indexes add overhead (graph links, centroids), and databases add metadata. Model choice matters too: halving dimensions halves storage and search time.

On a phone, 30 MB of vectors is reasonable to ship or download. Hundreds of MB is not, which is one reason large indexes stay on the server.

---

## 9. Advantages and Risks

**Advantages:**

* Matches meaning, not exact words: synonyms, paraphrases, and some cross-language queries.
* One representation powers search, recommendations, clustering, deduplication, and caching.
* Fixed-size vectors make storage and comparison predictable.
* Cheap compared with LLM generation; can run on device with small models.

**Risks:**

* **Domain mismatch:** a general model may miss specialised jargon (UPI terms, curriculum codes).
* **Precision gaps:** embeddings often blur negation ("refund allowed" vs "refund not allowed"), numbers, and exact identifiers like order IDs — keyword search still matters ([Semantic Search](../semantic-search/README.md)).
* **Version lock-in:** changing models means re-embedding everything.
* **Threshold mistakes:** uncalibrated "similar enough" cut-offs return wrong matches or none.
* **Privacy:** research has shown that text can be partially reconstructed from embeddings. Treat embeddings of personal data as personal data.
* **Bias:** vectors reflect associations in training data, which can skew rankings.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Cosine similarity and brute-force top-k with a min-heap, using the vectors from §6.

```kotlin
import java.util.PriorityQueue
import kotlin.math.sqrt

/** Cosine similarity: dot product divided by both lengths. Range −1..1. */
fun cosine(a: FloatArray, b: FloatArray): Float {
    require(a.size == b.size) { "Vectors from different models? ${a.size} vs ${b.size} dims" }
    var dot = 0f; var na = 0f; var nb = 0f
    for (i in a.indices) {
        dot += a[i] * b[i]
        na += a[i] * a[i]
        nb += b[i] * b[i]
    }
    return dot / (sqrt(na) * sqrt(nb))
}

data class Scored<T>(val item: T, val score: Float)

/**
 * Brute-force top-k: scores every item, keeping the best [k] in a min-heap.
 * O(n · d) to score plus O(n log k) for the heap.
 */
fun <T> topK(query: FloatArray, items: List<Pair<T, FloatArray>>, k: Int): List<Scored<T>> {
    val heap = PriorityQueue<Scored<T>>(compareBy { it.score })   // smallest score on top
    for ((item, vector) in items) {
        heap.add(Scored(item, cosine(query, vector)))
        if (heap.size > k) heap.poll()                              // drop the worst
    }
    return heap.sortedByDescending { it.score }
}

fun main() {
    // Toy 4-dimensional vectors; real embeddings have hundreds or thousands of dimensions.
    val query = floatArrayOf(0.8f, 0.1f, 0.5f, 0.1f)               // "how do plants make food"
    val lessons = listOf(
        "Photosynthesis converts light into chemical energy" to floatArrayOf(0.7f, 0.2f, 0.6f, 0.0f),
        "Plant cells have cell walls" to floatArrayOf(0.5f, 0.6f, 0.1f, 0.3f),
        "Refund policy for course fees" to floatArrayOf(0.0f, 0.1f, 0.1f, 0.9f),
    )
    for ((title, score) in topK(query, lessons, k = 2)) {
        println("%.4f  %s".format(score, title))
    }
}
```

Output:

```
0.9778  Photosynthesis converts light into chemical energy
0.6718  Plant cells have cell walls
```

What happens internally:

* `FloatArray` is a primitive `float[]` on the JVM — contiguous, unboxed, and fast to scan.
* The heap never holds more than *k* + 1 items, so memory is O(k) regardless of how many lessons are scored.
* Each `poll()` removes the current worst of the best, so after the loop the heap holds exactly the top *k*.
* `require` on dimension size catches the most obvious model mix-up; storing a `modelId` (as in §12) catches the rest.

---

## 11. Dart Example

A tiny on-device index that normalises vectors on insert and packs them into one `Float32List`, so search is a tight loop of dot products.

```dart
import 'dart:math';
import 'dart:typed_data';

/// An in-memory index of unit-length vectors, packed into one Float32List.
class VectorIndex {
  VectorIndex(this.dims);
  final int dims;
  final _ids = <String>[];
  var _data = Float32List(0);

  int get length => _ids.length;

  /// Normalises once on insert, so search needs only dot products.
  void add(String id, List<double> vector) {
    if (vector.length != dims) throw ArgumentError('expected $dims dims');
    final norm = sqrt(vector.fold<double>(0, (s, x) => s + x * x));
    final grown = Float32List(_data.length + dims)..setAll(0, _data);
    for (var i = 0; i < dims; i++) {
      grown[_data.length + i] = vector[i] / norm;
    }
    _data = grown;
    _ids.add(id);
  }

  /// Returns the ids of the [k] most similar vectors with their cosine scores.
  List<(String, double)> search(List<double> query, {int k = 3}) {
    final norm = sqrt(query.fold<double>(0, (s, x) => s + x * x));
    final scores = <(String, double)>[];
    for (var row = 0; row < _ids.length; row++) {
      var dot = 0.0;
      final base = row * dims;
      for (var i = 0; i < dims; i++) {
        dot += _data[base + i] * query[i];
      }
      scores.add((_ids[row], dot / norm));
    }
    scores.sort((a, b) => b.$2.compareTo(a.$2));
    return scores.take(k).toList();
  }
}

void main() {
  final index = VectorIndex(4)
    ..add('photosynthesis', [0.7, 0.2, 0.6, 0.0])
    ..add('plant-cells', [0.5, 0.6, 0.1, 0.3])
    ..add('refund-policy', [0.0, 0.1, 0.1, 0.9]);

  for (final (id, score) in index.search([0.8, 0.1, 0.5, 0.1], k: 3)) {
    print('${score.toStringAsFixed(4)}  $id');
  }
  print('${index.length * index.dims * 4} bytes of vectors');
}
```

Output:

```
0.9778  photosynthesis
0.6718  plant-cells
0.1726  refund-policy
48 bytes of vectors
```

What happens internally:

* All vectors live in **one** `Float32List`: row *r* occupies indices `r × dims` to `r × dims + dims − 1`. Scanning it is sequential memory access.
* Because stored vectors are unit length, `dot / norm(query)` is exactly the cosine.
* `Float32List` stores 4 bytes per value, versus 8 for the 64-bit doubles in a `List<double>`.
* `add` copies the whole buffer each time to keep the example short (O(n) per insert). Real code builds the buffer once from a downloaded file, or grows capacity by doubling like a dynamic array ([Dynamic Arrays](../../02-data-structures/02-dynamic-arrays/README.md)).

---

## 12. Android Example

Room can store embeddings as `BLOB`s. Each row records the model that produced it and a hash of the text, so the app re-embeds only what changed and never mixes vector spaces.

```kotlin
import androidx.room.ColumnInfo
import androidx.room.Dao
import androidx.room.Entity
import androidx.room.Query
import androidx.room.TypeConverter
import androidx.room.Upsert
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** One lesson chunk's embedding, tagged with the model that produced it. */
@Entity(tableName = "lesson_embeddings", primaryKeys = ["chunkId", "modelId"])
data class LessonEmbedding(
    val chunkId: String,
    @ColumnInfo(name = "modelId") val modelId: String,   // e.g. "edu-embed-v2"; never mix models
    val contentHash: String,                            // re-embed only when the text changes
    val vector: FloatArray,                             // stored as a BLOB via the converter
)

class VectorConverters {
    /** 4 bytes per float, little-endian: 384 dims → 1,536 bytes per row. */
    @TypeConverter
    fun toBlob(vector: FloatArray): ByteArray =
        ByteBuffer.allocate(vector.size * 4).order(ByteOrder.LITTLE_ENDIAN)
            .apply { asFloatBuffer().put(vector) }
            .array()

    @TypeConverter
    fun fromBlob(bytes: ByteArray): FloatArray {
        val floats = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer()
        return FloatArray(floats.remaining()).also { floats.get(it) }
    }
}

@Dao
interface LessonEmbeddingDao {
    @Query("SELECT * FROM lesson_embeddings WHERE modelId = :modelId")
    suspend fun allFor(modelId: String): List<LessonEmbedding>

    @Upsert
    suspend fun upsert(rows: List<LessonEmbedding>)
}
```

What happens internally:

* The converter writes each float as 4 little-endian bytes, so a 384-dimension vector is a 1,536-byte BLOB. The byte order is fixed explicitly so the data is portable.
* The composite primary key `(chunkId, modelId)` lets vectors from an old and a new model coexist during a migration (see §21).
* `allFor(modelId)` loads one model's vectors; the app then scores them in memory with the `cosine` function from §10, off the main thread.
* SQLite can't search vectors by similarity on its own, so this works for thousands of rows. Larger on-device indexes use a vector extension or a dedicated library ([Vector Databases](../vector-db/README.md)).
* Register the converter on the database with `@TypeConverters(VectorConverters::class)`.

> **Note:** A `data class` with a `FloatArray` property compares arrays by reference in `equals`. Don't rely on `==` between two `LessonEmbedding` objects; compare `contentHash` instead.

---

## 13. Flutter Example

A debounced search controller: wait until the student pauses typing, embed the query, and rank lesson vectors already on the device.

```dart
import 'dart:async';
import 'dart:math';

import 'package:flutter/foundation.dart';

/// App-defined boundary: turns a query into a vector (backend or on-device model).
abstract interface class Embedder {
  String get modelId;
  Future<Float32List> embed(String text);
}

/// A lesson with a precomputed, unit-length embedding from the same model.
class LessonVector {
  const LessonVector(this.title, this.modelId, this.vector);
  final String title;
  final String modelId;
  final Float32List vector;
}

/// Debounced semantic search over lessons already on the device.
class LessonSearchController extends ChangeNotifier {
  LessonSearchController(this._embedder, this._lessons);
  final Embedder _embedder;
  final List<LessonVector> _lessons;
  Timer? _debounce;
  int _generation = 0;
  List<String> results = const [];

  void onQueryChanged(String query) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 300), () => _search(query));
  }

  Future<void> _search(String query) async {
    final generation = ++_generation;
    final q = await _embedder.embed(query);
    if (generation != _generation) return;           // a newer query already started

    final qNorm = sqrt(q.fold<double>(0, (s, x) => s + x * x));
    final scored = <(String, double)>[
      for (final lesson in _lessons)
        if (lesson.modelId == _embedder.modelId)       // never compare across models
          (lesson.title, _dot(q, lesson.vector) / qNorm),
    ]..sort((a, b) => b.$2.compareTo(a.$2));

    results = [for (final (title, score) in scored.take(5)) if (score > 0.3) title];
    notifyListeners();
  }

  static double _dot(Float32List a, Float32List b) {
    var sum = 0.0;
    for (var i = 0; i < a.length; i++) {
      sum += a[i] * b[i];
    }
    return sum;
  }

  @override
  void dispose() {
    _debounce?.cancel();
    super.dispose();
  }
}
```

What happens internally:

* The 300 ms debounce turns ten keystrokes into one embedding request.
* `_generation` discards results from an older query that finishes after a newer one — a classic race in search-as-you-type.
* The `modelId` check skips any lesson vector from a different model instead of producing a meaningless score.
* For tens of thousands of vectors, move scoring into a background isolate (`Isolate.run`) so the UI thread stays smooth.
* The `0.3` cut-off is a placeholder; calibrate it for the real model (§6).

---

## 14. iOS Example

Apple's **NaturalLanguage** framework includes on-device sentence embeddings (`NLEmbedding.sentenceEmbedding(for:)`), and **Accelerate** computes dot products with SIMD instructions.

```swift
import Accelerate
import NaturalLanguage

/// Cosine similarity using Accelerate's vectorised dot product.
func cosine(_ a: [Float], _ b: [Float]) -> Float {
    precondition(a.count == b.count, "vectors must come from the same model")
    let dot = vDSP.dot(a, b)
    return dot / (sqrt(vDSP.sumOfSquares(a)) * sqrt(vDSP.sumOfSquares(b)))
}

/// On-device sentence embeddings from Apple's NaturalLanguage framework.
struct OnDeviceEmbedder {
    private let model: NLEmbedding

    init?(language: NLLanguage = .english) {
        guard let model = NLEmbedding.sentenceEmbedding(for: language) else { return nil }
        self.model = model
    }

    var dimension: Int { model.dimension }

    /// Returns the sentence vector, or nil if the text can't be embedded.
    func embed(_ text: String) -> [Float]? {
        model.vector(for: text).map { $0.map(Float.init) }   // [Double] → [Float] halves memory
    }
}

let query: [Float] = [0.8, 0.1, 0.5, 0.1]
let photosynthesis: [Float] = [0.7, 0.2, 0.6, 0.0]
let refunds: [Float] = [0.0, 0.1, 0.1, 0.9]
print(String(format: "%.4f", cosine(query, photosynthesis)))   // 0.9778
print(String(format: "%.4f", cosine(query, refunds)))          // 0.1726

if let embedder = OnDeviceEmbedder(),
   let a = embedder.embed("How do plants make food?"),
   let b = embedder.embed("Photosynthesis turns light into chemical energy.") {
    print(embedder.dimension, a.count == b.count)               // dimension depends on the OS model
}
```

What happens internally:

* `NLEmbedding.sentenceEmbedding(for:)` returns `nil` when no model is available for that language on this OS version, so the app must have a fallback (for example, server-side embeddings).
* `vector(for:)` returns `[Double]`; converting to `[Float]` halves memory for stored vectors.
* `vDSP.dot` and `vDSP.sumOfSquares` process several floats per CPU instruction, which matters when scanning thousands of vectors.
* The on-device model belongs to the OS and can change between OS versions. Treat the OS version as part of the `modelId`, and don't mix these vectors with a server model's vectors.
* `[Float]` is a value type with copy-on-write: passing vectors around doesn't copy them until one is mutated.

---

## 15. React Native Example

Typed-array math in TypeScript for small on-device indexes, plus a debounced search hook.

```ts
// vectors.ts
/** Cosine similarity over typed arrays (contiguous memory, no boxing). */
export function cosine(a: Float32Array, b: Float32Array): number {
  if (a.length !== b.length) throw new Error(`dimension mismatch: ${a.length} vs ${b.length}`);
  let dot = 0, na = 0, nb = 0;
  for (let i = 0; i < a.length; i++) {
    dot += a[i] * b[i];
    na += a[i] * a[i];
    nb += b[i] * b[i];
  }
  return dot / (Math.sqrt(na) * Math.sqrt(nb));
}

export type Hit = { id: string; score: number };

/** Brute-force top-k: fine for a few thousand vectors; use a native index beyond that. */
export function topK(query: Float32Array, rows: ReadonlyArray<[string, Float32Array]>, k: number): Hit[] {
  return rows
    .map(([id, v]) => ({ id, score: cosine(query, v) }))
    .sort((x, y) => y.score - x.score)
    .slice(0, k);
}
```

```ts
// useSemanticSearch.ts
import { useEffect, useState } from 'react';
import { topK, type Hit } from './vectors';

/** Debounces the query, embeds it via the backend, and ranks on-device lesson vectors. */
export function useSemanticSearch(
  query: string,
  embed: (text: string, signal: AbortSignal) => Promise<Float32Array>,
  lessons: ReadonlyArray<[string, Float32Array]>,
): Hit[] {
  const [hits, setHits] = useState<Hit[]>([]);

  useEffect(() => {
    if (query.trim().length < 3) { setHits([]); return; }
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const q = await embed(query, controller.signal);
        setHits(topK(q, lessons, 5));
      } catch {
        /* aborted or offline: keep previous results */
      }
    }, 300);
    return () => { clearTimeout(timer); controller.abort(); };   // cleanup on every keystroke
  }, [query, embed, lessons]);

  return hits;
}
```

Running `topK` on the §6 vectors with `k = 2` returns `photosynthesis 0.9778` and `plant-cells 0.6718`.

What happens internally:

* `Float32Array` data lives in an `ArrayBuffer` — contiguous memory inside the **JS heap** (Hermes). A regular `number[]` would store 64-bit values with more overhead.
* Every keystroke runs the effect cleanup, which clears the pending timer and aborts any in-flight embedding request, so only the latest query's results arrive.
* `embed` and `lessons` should be memoised by the caller (`useCallback` / `useMemo`); otherwise the effect re-runs on every render.
* For large indexes, keep vectors in **native** memory and search with a native library exposed through a JSI/Turbo Module. JavaScript then sends only the query vector and receives IDs — no megabytes crossing into the JS heap.

---

## 16. FinTech Example

### Grouping PayFlow Support Tickets

Merchants describe the same incident in many ways: *"settlement not received"*, *"payout stuck since Monday"*, *"money not credited to bank"*. Embedding each ticket and clustering nearby vectors reveals an incident hours before anyone notices the pattern manually.

| Step | Detail |
| ---- | ------ |
| Redact | Remove account numbers, UPI IDs, phone numbers, and names before embedding |
| Embed | One vector per ticket, tagged with `modelId` |
| Cluster | Group tickets whose cosine to a cluster centre exceeds a calibrated threshold |
| Alert | A cluster growing quickly in an hour pages the on-call payments team |

### Where Embeddings Fall Short

* **Exact identifiers:** "order PF-88213" vs "order PF-88231" look nearly identical to an embedding model. Look up IDs with exact search.
* **Negation and amounts:** "refund of ₹500 approved" and "refund of ₹5,000 rejected" can be close in vector space. Never use similarity to make financial decisions.
* **Personal data:** embeddings of tickets that contain personal data must be protected, retained, and deleted like the original text.

---

## 17. EdTech Example

| EduVerse feature | How embeddings help |
| ---------------- | ------------------- |
| Lesson search | Match "how do plants eat" to the photosynthesis lesson |
| Similar practice questions | Find questions near one a student got wrong |
| Duplicate doubts | Merge forum posts asking the same thing; show the existing answer |
| Multilingual search | A multilingual model places "प्रकाश संश्लेषण" (photosynthesis in Hindi) near the English lesson |
| Tutor context | Retrieve lesson passages for the AI tutor ([RAG](../rag/README.md)) |

### On Device or on the Server?

| | On device | Server |
| - | --------- | ------ |
| Query embedding | Small model, offline, private | Larger model, better quality, needs network |
| Lesson vectors | Shipped with downloaded lessons (tens of MB) | Full catalogue, any size |
| Consistency | Must match the server model if mixed | One model, easy to upgrade |

A common EduVerse design: downloaded lessons come with precomputed vectors from the **server** model, and offline queries are embedded by a small on-device model **only if it's the same model**. Otherwise offline search falls back to keyword search.

---

## 18. AI Example

### Embeddings Across the AI Stack

<!-- diagram: diagrams/12-uses.mmd -->
```mermaid
flowchart TB
    E["embeddings"] --> S["semantic search"]
    E --> R["RAG retrieval"]
    S ~~~ C["semantic cache"]
    R ~~~ P["similar-item<br/>recommendations"]
    E --> C
    E --> P
    C ~~~ D["duplicate detection"]
    P ~~~ K["clustering and<br/>classification"]
    E --> D
    E --> K
```

| Use | How |
| --- | --- |
| Retrieval for RAG | Embed chunks offline; embed the question at query time; fetch the nearest chunks |
| Semantic cache | Reuse an answer when a new question is very close to a cached one (high threshold) |
| Classification | Train a small classifier (for example, logistic regression) on embeddings instead of fine-tuning a large model |
| Feedback mining | Cluster thumbs-down comments to find common failure themes |
| Evaluation | Measure how close generated answers are to reference answers (as one signal among several) |

### Embedding Pipelines

* Embed in **batches** on the server; batching uses accelerators efficiently.
* Key a cache of embeddings by `hash(text) + modelId`, so unchanged content is never re-embedded.
* Monitor embedding latency and failures like any dependency; a failed embedding should leave the old vector in place, not a gap.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing search inside a large app, you would combine embedding similarity with keyword matching so exact names and IDs still match. |
| **Stripe** | If designing support-ticket clustering, you would redact payment identifiers before embedding and treat the vectors as personal data. |
| **PhonePe** | If designing multilingual help search, you would evaluate a multilingual embedding model on real Indic-language queries before launch. |
| **Paytm** | If designing transaction categorisation, you would embed merchant descriptions and train a small classifier on top, with rules for known merchants. |
| **Physics Wallah** | If designing doubt deduplication, you would embed forum posts and suggest existing answers above a calibrated similarity threshold. |
| **Teachmint** | If designing offline lesson search, you would ship precomputed vectors with downloaded content and fall back to keyword search when models don't match. |

---

## 20. Architecture Insight

A Staff Engineer treats an embedding model as a **schema**: every stored vector depends on it, and changing it is a data migration.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Dimensions | More — finer distinctions | Fewer — less memory, faster search |
| Precision | float32 — exact | int8 / binary — 4–32× smaller, some loss |
| Model location | Server — larger, better, easy to upgrade | Device — offline, private, limited |
| Model type | General — broad coverage | Domain-tuned — better on jargon, more work |
| Search | Exact — perfect recall, O(N·d) | Approximate — fast, slight recall loss |

How experienced teams apply this:

* **Store `modelId` and `contentHash` with every vector**; never compare across models.
* **Normalise at insert time** and use dot products at query time.
* **Calibrate thresholds** on labelled pairs from your own data.
* **Pair embeddings with keyword search** for IDs, names, numbers, and negation.
* **Plan re-indexing** before adopting a model: backfill, evaluate, switch, keep a rollback.

Experienced engineers ask:

> "When we change the embedding model, how long does re-indexing take, what does it cost, and how do we roll back?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse has 1 million lesson-chunk embeddings from model v1. A new model, v2, scores clearly better on the team's retrieval evaluation. New lessons are added daily.

**Should the team:**

* **Option A** — Start embedding new lessons with v2 and keep the existing v1 vectors in the same index?
* **Option B** — Build a separate v2 index by re-embedding all chunks in the background, evaluate it, switch queries to v2 in one step, and keep v1 until the switch is proven?

<!-- diagram: diagrams/13-reindex-decision.mmd -->
```mermaid
flowchart TB
    Start["better embedding<br/>model available"] --> A
    Start --> B
    subgraph A["Option A — embed new content only"]
        A1["old and new vectors<br/>in one index"] --> A2["scores not comparable<br/>silent ranking bugs"]
    end
    subgraph B["Option B — versioned re-index"]
        B1["backfill v2 index<br/>alongside v1"] --> B2["evaluate, switch,<br/>keep v1 for rollback"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A looks cheap, but v1 and v2 vectors live in different spaces. A v2 query compared with v1 vectors produces meaningless scores; a v1 query against v2 vectors does too. Ranking quietly degrades for old lessons, and the bug may not show up in any error log — just in students who can't find things.

Option B costs one full re-embedding pass (1 million encoder calls, batched, plus temporary double storage — about 3 GB extra at 768 float32 dimensions). In return, every query compares vectors from one model, the new index can be evaluated before any student sees it, the switch is a single configuration change, and rollback is instant. During the backfill, new lessons are embedded with **both** models so neither index falls behind.

Production systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| *Efficient Estimation of Word Representations in Vector Space* (Mikolov et al., 2013) | The word2vec paper |
| *Sentence-BERT* (Reimers and Gurevych, 2019) | Sentence embeddings from transformer encoders |

---

## Chapter Summary

* An embedding is a fixed-length vector that represents meaning; similar texts get nearby vectors.
* Embedding models are encoders trained contrastively; their training data defines "similar".
* Cosine similarity compares direction; for unit vectors it equals the dot product and ranks like Euclidean distance.
* Vectors are only comparable within one model and version — store `modelId` with every vector.
* Exact search costs O(N·d); top-k uses a heap; large collections need ANN indexes.
* Storage is N × dims × bytes; quantization shrinks it 4–32× at some cost in accuracy.
* Embeddings blur exact IDs, numbers, and negation — pair them with keyword search and never use them for financial decisions.
* Changing models is a migration: re-embed into a new index, evaluate, switch, and keep a rollback.

**Next chapters:** [Vector Databases](../vector-db/README.md) · [Semantic Search](../semantic-search/README.md) · [RAG](../rag/README.md)

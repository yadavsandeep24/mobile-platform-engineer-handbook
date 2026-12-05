# Retrieval-Augmented Generation — Homework

## Exercise 1

A 30,000-token policy document is chunked at 500 tokens with 100 tokens of overlap. How many chunks are produced, and what is the storage overhead caused by the overlap?

## Exercise 2

A RAG prompt uses 8 chunks of 350 tokens, a 250-token system prompt, a 20-token question, and reserves 500 tokens for the answer. What is the total token budget? An evaluation shows 4 chunks give equally good answers. At 200,000 questions a day, how many input tokens per day does that save?

## Exercise 3

Classify each failure as a **retrieval**, **context**, or **generation** problem, and propose a fix:

(a) The answer is correct but cites [3], which is about a different topic.
(b) The fee table the answer needed was split across two chunks; only the second half was retrieved.
(c) The right lesson exists, but the question used "photosynthesis" in Hindi and nothing relevant was retrieved.
(d) The answer quotes last year's settlement policy, which was replaced last week.
(e) All the right chunks were in the prompt, but the answer added a fact found in none of them.

## Exercise 4

A golden set has 20 questions; 4 of them are deliberately unanswerable from the content. For the 16 answerable ones, the correct chunk appears in the top 5 for 13. Of those 13, 11 answers are judged faithful. For the 4 unanswerable ones, the system says NOT_FOUND 3 times and guesses once. Compute retrieval recall@5, faithfulness (on answers where the evidence was retrieved), and not-found accuracy. What would you work on first?

## Exercise 5

Using the Dart `checkCitations` validator from §11 with 3 sources, predict the report for each answer:

(a) `Oxygen is released when water splits [1][3]. Glucose is made in the Calvin cycle [2].`
(b) `Chlorophyll is green [0]. It absorbs light [1].`
(c) `NOT_FOUND`
(d) `Leaves need light! They also need water [2].`

---

# Model Homework Answers

### Exercise 1

```
step   = 500 − 100 = 400 tokens
chunks = ⌈(30,000 − 500) / 400⌉ + 1 = ⌈73.75⌉ + 1 = 74 + 1 = 75
overhead ≈ 500 / 400 − 1 = 25%
```

A larger overlap protects more boundary sentences but stores (and embeds) 25% more text. Structure-aware chunking often needs less overlap, because it rarely cuts mid-thought.

---

### Exercise 2

```
total = 8 × 350 + 250 + 20 + 500 = 2,800 + 770 = 3,570 tokens
saved per request = 4 × 350 = 1,400 tokens
saved per day     = 1,400 × 200,000 = 280,000,000 tokens (280 M)
```

Fewer chunks also lower time to first token and reduce the chance that an irrelevant chunk distracts the model.

---

### Exercise 3

| Case | Type | Fix |
| ---- | ---- | --- |
| (a) Wrong citation | Generation | Stricter citation instructions; a faithfulness check that verifies each cited passage supports its sentence |
| (b) Table split | Context (chunking) | Structure-aware chunking that keeps tables whole; retrieve neighbouring chunks of a hit |
| (c) Hindi query, no results | Retrieval | Multilingual embeddings; transliteration and language-aware lexical analysis |
| (d) Outdated policy | Context (freshness/version) | Re-index on change; `effectiveFrom` metadata; prefer the version in force |
| (e) Added fact | Generation | "Only from sources" rule, lower temperature, sentence-level faithfulness checks, strip unsupported claims |

---

### Exercise 4

```
retrieval recall@5   = 13 / 16 ≈ 0.81
faithfulness         = 11 / 13 ≈ 0.85
not-found accuracy   = 3 / 4  = 0.75
```

Start with **retrieval**: 3 of 16 answerable questions never had the evidence in the prompt, and no prompt change can fix that. Look at those three for patterns (language, chunking, filters). Then tackle the guessed unanswerable question and the two unfaithful answers, which are generation problems. Twenty questions is a toy set; real golden sets need hundreds, segmented by subject and language.

---

### Exercise 5

| Answer | Report | Why |
| ------ | ------ | --- |
| (a) | `ok=true`, cited {1, 3, 2} | Both sentences cite valid sources |
| (b) | `ok=false`, cited {1}, invalid {0} | Sources are numbered from 1; `[0]` points to nothing |
| (c) | `ok=false`, uncited [NOT_FOUND] | The validator treats it as an uncited sentence — the backend must check for the exact `NOT_FOUND` reply **before** running citation checks |
| (d) | `ok=false`, cited {2}, uncited ["Leaves need light!"] | The first sentence (ending in `!`) has no citation |

Case (c) is a real integration bug waiting to happen: handle special outcomes first, then validate citations.

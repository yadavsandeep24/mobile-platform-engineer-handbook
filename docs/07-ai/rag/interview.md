# Retrieval-Augmented Generation — Interview Questions

## Beginner

1. What is retrieval-augmented generation?
2. Why can't a language model answer questions about your own documents by itself?
3. What is a chunk, and why are documents split into chunks?
4. Why should a RAG answer include citations?
5. What should a RAG assistant do when the documents don't contain the answer?

## Intermediate

1. Walk through the indexing and query pipelines of a RAG system.
2. How do you choose chunk size and overlap?
3. How do you assemble the retrieved context into the prompt?
4. When would you use fine-tuning instead of, or alongside, RAG?
5. How do you keep a RAG index fresh when documents change?

## Senior

1. How do you enforce permissions in a RAG system?
2. How do you evaluate a RAG system?
3. A RAG answer was wrong. How do you find out which part failed?
4. What security risks does RAG introduce, and how do you mitigate them?
5. How do you control the cost and latency of a RAG feature?

## Staff Engineer

1. Design EduVerse's RAG-based tutor end to end.
2. Design PayFlow's policy assistant so it never quotes an outdated fee.
3. How would you roll out a change to chunking or the embedding model in a live RAG system?

---

# Model Interview Answers

## Beginner

### Q1. What is retrieval-augmented generation?

**Answer**

Retrieval-augmented generation is a pattern where the system first searches your content for passages relevant to a question, puts them in the prompt, and asks a language model to answer using only those passages. The model doesn't learn the documents; it reads them for that one request. Answers usually include citations to the passages used. This lets an assistant answer from fresh and private content.

---

### Q2. Why can't a language model answer questions about your own documents by itself?

**Answer**

A model only knows patterns from its training data, which was collected before your documents existed and never included your private content. When asked about something it doesn't know, it may generate a plausible but false answer. It also can't point to where an answer came from. RAG solves this by giving the model the relevant text at question time.

---

### Q3. What is a chunk, and why are documents split into chunks?

**Answer**

A chunk is a small piece of a document, such as a section or a few paragraphs, that the system retrieves as a unit. Documents are split because whole documents are too long for embedding models and prompts, and a long document mixes many topics, which makes its embedding less precise. Smaller chunks let the system retrieve just the relevant part. Chunks that are too small, though, lose the context needed to answer.

---

### Q4. Why should a RAG answer include citations?

**Answer**

Citations show which passages support each part of the answer, so users can check it and open the source for more detail. They build trust and make mistakes easier to spot. For teams, citations make debugging possible: you can see whether the right passage was used. The app can also verify that every citation points to a passage that was actually provided.

---

### Q5. What should a RAG assistant do when the documents don't contain the answer?

**Answer**

It should say clearly that the answer isn't in the available content, rather than guessing from general knowledge. The prompt usually instructs the model to reply with a special marker like NOT_FOUND, and the app shows a helpful message, such as suggesting the student ask their teacher. This "not found" outcome is designed and tested like any other. Guessing in this situation is the main cause of confident wrong answers.

---

## Intermediate

### Q1. Walk through the indexing and query pipelines of a RAG system.

**Answer**

Indexing runs whenever content changes: extract text with its structure and locations, split it into chunks, embed each chunk and add it to lexical and vector indexes, and store metadata such as source, section, version, and access rules; unchanged content is skipped using content hashes. The query pipeline runs per question: determine what the user may access, run hybrid retrieval filtered by those permissions, re-rank candidates with a cross-encoder, assemble the top few into a numbered context within a token budget, generate an answer with a grounded prompt, validate the citations, and return the answer with source metadata for the app to render.

---

### Q2. How do you choose chunk size and overlap?

**Answer**

Start from the content's structure: split at headings and paragraphs, keep tables and lists intact, and cap chunk size, often at a few hundred tokens for prose, within the embedding model's input limit. Add a small overlap so boundary sentences survive in one chunk; structure-aware chunking needs less overlap than fixed-size splitting. Then evaluate: measure retrieval recall@k and answer quality on a golden set for a few candidate sizes, and consider cost — overlap adds storage, and larger chunks add prompt tokens. Prefixing chunks with document title and heading path often improves retrieval.

---

### Q3. How do you assemble the retrieved context into the prompt?

**Answer**

Take the re-ranked chunks, remove duplicates and near-duplicates (overlapping chunks often repeat text), and add them best-first until the token budget is reached, leaving room for the system prompt, question, and answer. Number each source and include its title and section so the model can cite it and the app can link it. Put the strongest evidence early, since models may use the middle of long contexts less reliably, and keep the question at the end. Mark the sources as data, not instructions.

---

### Q4. When would you use fine-tuning instead of, or alongside, RAG?

**Answer**

Use RAG for knowledge: facts that change, private or per-user content, and anything that needs citations or permissions. Use fine-tuning for behaviour: a consistent tone, a specialised output format, domain-specific phrasing, or making a smaller model perform a narrow task well. They combine well — for example, fine-tuning a model to follow the grounded-answer format and cite precisely, while RAG supplies the facts. Fine-tuning to memorise content needs retraining for every change, can't enforce per-user access, and still can't cite.

---

### Q5. How do you keep a RAG index fresh when documents change?

**Answer**

Drive indexing from content change events: when a document is created, edited, or deleted, re-extract and re-chunk only that document, re-embed chunks whose content hash changed, and delete chunks that no longer exist, including from replicas and caches. Store versions and effective dates so the right version is retrieved and cited. Track index freshness — time from publish to searchable — as an SLO with alerts, and run a periodic reconciliation job comparing the source of truth with the index to catch missed events.

---

## Senior

### Q1. How do you enforce permissions in a RAG system?

**Answer**

Store access attributes with every chunk — tenant, school, course, visibility, roles — copied from the source system at indexing time. At query time, derive the user's permissions from the authenticated session on the server and apply them as filters during retrieval, or use separate namespaces per tenant, so unauthorised chunks never reach the prompt; filtering after generation is too late because the model may already have paraphrased them. Keep permission changes flowing to the index quickly, apply the same scoping to caches, and test with users who should and shouldn't see specific documents.

---

### Q2. How do you evaluate a RAG system?

**Answer**

Build a golden set of real questions labelled with the passages that answer them and reference answers, including unanswerable questions. Evaluate retrieval separately: recall@k and context precision. Evaluate generation: faithfulness (every claim supported by cited sources), answer relevance, citation accuracy, and not-found accuracy, using human review and a model judge calibrated against human labels. Slice by subject, language, and question type. Run the suite on every change to chunking, embeddings, retrieval, prompts, or models, and complement it with online signals such as thumbs-down rate, citation clicks, and escalations.

---

### Q3. A RAG answer was wrong. How do you find out which part failed?

**Answer**

Use the request log: question, permissions applied, retrieved candidates with scores, the final context, prompt and model versions, and the answer. First check retrieval: was the correct passage in the candidates, and did it survive re-ranking? If not, it's a retrieval problem (query language, filters, embeddings, missing or stale index). If it was retrieved, check the context: was it cut mid-table, outdated, or buried among many irrelevant chunks? If the right evidence was clearly present, it's a generation problem: the model ignored or misread it. Add the case to the golden set so the fix is verified and protected.

---

### Q4. What security risks does RAG introduce, and how do you mitigate them?

**Answer**

Data leakage through retrieval: unauthorised chunks reaching the prompt — mitigate with permission-aware retrieval and per-tenant namespaces. Indirect prompt injection: instructions hidden in indexed documents — mitigate by treating sources as data, validating output, limiting the assistant's capabilities, and restricting who can publish indexed content. Poisoning: attackers adding misleading content — mitigate with content review and source trust levels. Stale or deleted data persisting in indexes, caches, or backups — mitigate with deletion propagation and freshness monitoring. Sensitive data in logs — mitigate with redaction and retention policies.

---

### Q5. How do you control the cost and latency of a RAG feature?

**Answer**

Context tokens usually dominate, so tune k and chunk size against the golden set and use the smallest values that keep quality. Re-rank fewer candidates or use a smaller re-ranker, and run lexical and vector retrieval in parallel. Cache retrieval results and answers for popular questions, keyed by permissions and content version, and use prefix caching for the stable system prompt. Route simple questions to smaller models, stream answers, cap output length, and cancel generations when users leave. Track cost per answer and per-stage latency as metrics.

---

## Staff Engineer

### Q1. Design EduVerse's RAG-based tutor end to end.

**Answer**

Content from the CMS (lessons, transcripts with timestamps, teacher notes) flows through an event-driven indexing pipeline: structure-aware extraction, chunking with heading paths, embedding with a versioned multilingual model, and lexical plus vector indexing with board, grade, course, school, and visibility metadata; teacher notes live in per-school namespaces. The tutor API derives permissions from the session, rewrites follow-up questions into standalone queries, runs hybrid retrieval and re-ranking, assembles about five numbered sources, and calls the model through the gateway with a versioned grounded prompt, streaming sources first and then text. The backend validates citations, handles NOT_FOUND, and applies safety filters for children. Apps render tappable citations that deep-link to lesson sections or video timestamps, and fall back offline to showing retrieved passages. Quality is governed by a golden set per subject and language, online feedback, and per-version dashboards; SLOs cover index freshness, p95 time to first token, and error rate; budgets cap tokens per student.

---

### Q2. Design PayFlow's policy assistant so it never quotes an outdated fee.

**Answer**

Treat policies as versioned documents with `effectiveFrom` and `effectiveTo`, region, and plan metadata, published through a reviewed workflow that triggers re-indexing and deletes or marks superseded chunks. Retrieval filters by the merchant's region and plan from the session and by "in force today" unless the question explicitly asks about the past. Fee tables are chunked whole, and ideally fee values come from a structured fee service rather than text, with the model only explaining them. Answers must cite a policy version; uncited sentences are removed, and NOT_FOUND routes to human support. Monitor freshness lag after publishes, run a reconciliation job comparing indexed versions with the source, include "recently changed fee" questions in the golden set, and cache answers keyed by policy version so a change invalidates them.

---

### Q3. How would you roll out a change to chunking or the embedding model in a live RAG system?

**Answer**

Treat it as a re-index migration. Build a new index (new chunking or embedding model) alongside the old one with dual writes for content changes, backfill it, and verify completeness. Evaluate offline on the golden set — retrieval recall, faithfulness, citation accuracy, not-found accuracy — and compare cost (chunk counts, prompt tokens). Shadow real questions against both pipelines and compare retrieved sources and answers. Then ramp traffic with a flag, watching online feedback, latency, and cost per answer, with automatic rollback thresholds. Keep the old index until the new one is proven, and log index and model versions with every answer so issues can be attributed.

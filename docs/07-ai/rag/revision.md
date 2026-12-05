# Retrieval-Augmented Generation — Revision Sheet

## Remember These Concepts

* RAG = retrieve relevant passages, then generate an answer only from them, with citations.
* It supplies fresh, private, verifiable knowledge without changing the model.
* Fine-tuning shapes behaviour and style; it's a poor way to store changing facts.
* Indexing: extract with structure → chunk (structure-aware + overlap) → embed → index with metadata and permissions → re-index by content hash.
* Query: authorise → hybrid retrieve → re-rank → assemble numbered context → generate → validate citations.
* Context tokens (k × chunk size) dominate prompt cost and TTFT.
* Put the strongest evidence first; keep context focused.
* Permissions are enforced during retrieval; retrieved text is untrusted.
* Failures are retrieval, context, or generation problems — evaluate each.
* NOT_FOUND is a designed outcome, not an error.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Chunk | Unit of retrieval |
| Overlap | Tokens repeated between neighbouring chunks |
| Structure-aware chunking | Splitting at headings and paragraphs |
| Context assembly | Choosing, ordering, and numbering chunks for the prompt |
| Grounded answer | Answer supported by the provided sources |
| Faithfulness | Every claim is supported by cited sources |
| Context precision | Share of retrieved context that's relevant |
| Golden set | Questions with expected sources and answers |
| Permission-aware retrieval | Filtering by what the user may see |
| Query rewriting | Turning follow-ups into standalone questions |

## Key Formulas / Rules

```
chunks ≈ ⌈(N − size) / (size − overlap)⌉ + 1
overlap overhead ≈ size / (size − overlap) − 1
prompt ≈ system + k × chunk + question;  + reserved output ≤ window
latency ≈ retrieve + re-rank + TTFT(prompt) + output × per-token
check NOT_FOUND before validating citations
```

## Related Chapters

* [Large Language Models](../llm/README.md) — context windows and latency
* [Prompt Engineering](../prompt-engineering/README.md) — grounded prompts and injection
* [Embeddings](../embeddings/README.md) and [Vector Databases](../vector-db/README.md) — the index
* [Semantic Search](../semantic-search/README.md) — hybrid retrieval and evaluation
* [Agents](../agents/README.md) — multi-step retrieval and tools
* [Caching](../../08-system-design/caching/README.md) — answer and retrieval caches

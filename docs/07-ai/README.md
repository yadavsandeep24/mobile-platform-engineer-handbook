# Volume 7 – AI

> *"A model is a component, not a product. The product is everything you build around it."*

Volumes 1–3 explained how computers, data structures, and algorithms work, and Volume 8 shows how whole systems stay fast and reliable. This volume applies all of that to AI features in mobile apps: tutors that explain lessons, search that understands meaning, assistants that take actions, and models that run on the phone itself.

The volume is vendor-neutral. It explains the mechanisms — tokens, attention, embeddings, nearest-neighbour indexes, retrieval, tool calling, quantization — and how to engineer around them: streaming, validation, permissions, evaluation, cost, privacy, and offline behaviour. Code that calls a hosted model goes through a small interface each chapter defines, never an invented SDK, and prices, context sizes, and benchmark figures are given only as clearly labelled illustrations.

## Chapters

| Chapter | What you'll learn |
| ------- | ----------------- |
| [Large Language Models](./llm/README.md) | Tokens, context windows, attention, sampling, latency, KV cache, streaming, and model gateways |
| [Prompt Engineering](./prompt-engineering/README.md) | Prompt structure, few-shot, structured output and validation, prompt injection, and versioned templates |
| [Embeddings](./embeddings/README.md) | Vectors that capture meaning, cosine similarity, normalisation, storage, and safe re-indexing |
| [Vector Databases](./vector-db/README.md) | HNSW, IVF, product quantization, recall vs latency, filtering, and tenant isolation |
| [Semantic Search](./semantic-search/README.md) | BM25, hybrid retrieval, reciprocal rank fusion, re-ranking, and search evaluation |
| [Retrieval-Augmented Generation](./rag/README.md) | Chunking, permission-aware retrieval, grounded answers with citations, and RAG evaluation |
| [AI Agents](./agents/README.md) | Tool calling, agent loops, permission tiers, human confirmation, idempotency, and budgets |
| [On-Device AI](./on-device-ai/README.md) | LiteRT and Core ML, quantization, memory and throughput limits, model delivery, and hybrid routing |

Each chapter comes with interview questions (18, with model answers), homework (5 exercises with solutions), a revision sheet, and a cheat sheet.

## How to Read This Volume

Read **Large Language Models** and **Prompt Engineering** first: every later chapter assumes their vocabulary. **Embeddings → Vector Databases → Semantic Search → RAG** form one path, from what a vector means to grounded answers built on retrieval. **Agents** builds on prompts and RAG. **On-Device AI** can be read any time after the first chapter.

Every chapter follows the book's 21-section structure: a real EduVerse (EdTech) or PayFlow (FinTech) problem, how the technique works internally, a step-by-step worked example, cost and complexity analysis, platform examples in Kotlin, Dart, Android, Flutter, iOS, and React Native, applications to FinTech, EdTech, and AI, and a Design Decision Lab. Worked examples, numbers, and code outputs were checked by running them.

## Related Volumes

* Volume 2 – Data Structures — [Heap](../02-data-structures/13-heap/README.md) for top-k, [HashMap](../02-data-structures/09-hashmap/README.md) and [Trie](../02-data-structures/15-trie/README.md) for indexes, [Graph](../02-data-structures/16-graph/README.md) behind HNSW
* [Volume 8 – System Design](../08-system-design/README.md) — caching, observability, and reliability for AI backends

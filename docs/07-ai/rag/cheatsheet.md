# Retrieval-Augmented Generation — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Search first, then generate from what you found |
| Chunking | Structure-aware, size cap, small overlap |
| Retrieval | Hybrid → re-rank → top ~5 |
| Prompt | Only from numbered sources, cite [n], else NOT_FOUND |
| Output check | Citations valid, every sentence cited |
| Security | Permissions in retrieval; sources are untrusted |

## Complexity Quick Reference

| Step | Cost | Why |
| ---- | ---: | --- |
| Chunk a corpus | O(total tokens) | One pass |
| Embed | O(chunks) encoder passes | Batched |
| Retrieve | ANN + BM25, tens of ms | Indexes |
| Re-rank | O(candidates) model runs | Per pair |
| Prefill | Grows with k × chunk size | Context dominates prompt |
| Decode | O(answer tokens) | Sequential |

## Failure → Fix

| Symptom | Layer | Fix |
| ------- | ----- | --- |
| Right doc never retrieved | Retrieval | Hybrid search, multilingual model, filters, chunking |
| Half a table retrieved | Context | Structure-aware chunks, neighbour expansion |
| Old policy quoted | Context | Re-index on change, version metadata |
| Invented fact | Generation | Strict prompt, faithfulness checks |
| Wrong citation | Generation | Citation verification |

## Citations by Platform

| Platform | Rendering |
| -------- | --------- |
| Android | Compose chips / annotated text from `sources` |
| iOS | `AttributedString` with `.link`, routed via `openURL` |
| Flutter | `Text.rich` + `TapGestureRecognizer` (dispose them) |
| React Native | Sources-first SSE events + reducer |

## Production Checklist

- [ ] Permissions derived from the session and applied during retrieval
- [ ] Chunks keep headings, positions, versions, and embedding model
- [ ] Re-index on content change by hash; deletes propagate
- [ ] Grounded prompt with NOT_FOUND; citations validated
- [ ] Golden set with unanswerable questions; recall and faithfulness tracked
- [ ] k and chunk size tuned against cost and quality
- [ ] Content, prompt, and model versions logged per answer

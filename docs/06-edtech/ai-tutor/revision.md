# AI Tutor — Revision Sheet

## Remember These Concepts

* An AI tutor = LLM + gateway + safety + retrieval + prompt packing + tools + output checks + streaming.
* Hint ladder: ask what they tried → nudge → hint → worked step → full solution (practice only).
* Modes: practice (full ladder), homework (capped), graded test (disabled).
* Enforce policy in code, prompt and output checks — not prompts alone.
* Version-aware retrieval grounds answers in the student's course; cite sources.
* Pack prompts by priority under a token budget; summarise old history.
* Tools for exact work: calculator, answer checker.
* Stream replies; Stop cancels generation.
* Safety for minors: redaction, classifiers, no companion personas, expert-designed safeguarding.
* Evaluate every change: correctness, pedagogy, answer leaks, safety, fairness, cost.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Token | Word piece a model reads or writes |
| Context window | Maximum tokens per request |
| RAG | Retrieval-augmented generation |
| Hallucination | Confident but false model output |
| Tool use | Model requests a function; server runs it |
| SSE | Server-sent events streaming over HTTP |
| Time to first token | Delay before the first words appear |
| Red-teaming | Testing with adversarial inputs |
| Safeguarding | Processes to protect children at risk |

## Key Formulas / Rules

```
packing:   mandatory (system + question) → chunks greedy by score ≤ cap → history newest-first, contiguous
cost/session = turns × (in/1000 × p_in + out/1000 × p_out)
ladder:    escalate one level per step; past "hint" requires an attempt; never beyond mode ceiling
English tokens ≈ characters / 4   (approximate)
```

## Related Chapters

* [LLM](../../07-ai/llm/README.md) — how language models generate text
* [RAG](../../07-ai/rag/README.md) — retrieval-augmented generation
* [Quiz Engine](../quiz-engine/README.md) — modes, keys and the answer checker
* [Video Learning](../video-learning/README.md) — doubts at video moments
* [Recommendation System](../recommendation-system/README.md) — when to suggest a tutor session

# Prompt Engineering — Revision Sheet

## Remember These Concepts

* A prompt has parts: role, task, context, constraints, output format, examples.
* Zero-shot = instructions only; few-shot = instructions + examples (paid on every call).
* Step-by-step reasoning helps multi-step tasks but adds output tokens and latency.
* Ask for structured output; validate parse → shape → meaning; repair once; fail safely.
* Schemas guarantee shape, not truth.
* Prompt injection: direct (user types it) or indirect (hidden in documents, emails, web pages).
* No wording fully prevents injection — limit what a hijacked model can do.
* Never put secrets in prompts; assume the system prompt can leak.
* Prompts are versioned server-side templates, tied to model versions and gated by evaluations.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| System prompt | Developer instructions, stable across requests |
| Zero-shot / few-shot | Without / with examples in the prompt |
| Delimiters | Tags that mark untrusted text as data |
| Structured output | Output constrained to a schema (often JSON) |
| Repair call | Re-asking with the validator's errors |
| Prompt injection | Input text that overrides developer intent |
| Indirect injection | Injection via retrieved or tool-provided content |
| Prompt template | Versioned prompt text with variables |
| Evaluation set | Fixed inputs with checks used to compare prompt versions |
| LLM-as-judge | A model grading another model's output |

## Key Formulas / Rules

```
one repair:  expected calls = 1 + f,  final failure ≈ f²  (best case)
k repairs:   final failure ≈ f^(k+1)  (failures are often correlated)
example cost/day = examples × tokens per example × requests per day
validate: parse → shape → meaning → then use
untrusted text → wrap, label, never grant authority
```

## Related Chapters

* [Large Language Models](../llm/README.md) — tokens, context windows, sampling
* [RAG](../rag/README.md) — retrieved context and indirect injection
* [Agents](../agents/README.md) — tool permissions and confirmation
* [Observability](../../08-system-design/observability/README.md) — logging versions and feedback

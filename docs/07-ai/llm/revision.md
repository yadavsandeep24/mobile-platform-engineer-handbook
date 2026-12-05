# Large Language Models — Revision Sheet

## Remember These Concepts

* An LLM predicts the next token from all previous tokens; it generates one token at a time (autoregressive).
* Tokenizers (usually BPE variants) split text into subword tokens; ~4 characters per token in English is only a rule of thumb.
* Pipeline: tokens → embeddings → transformer layers (attention + feed-forward) → logits → softmax → sample.
* Attention: queries compare with keys; weights mix values. Causal attention only looks backwards.
* Temperature sharpens or flattens the distribution; top-k and top-p cut unlikely tokens.
* Prefill processes the prompt in parallel; decode produces tokens sequentially using the KV cache.
* The context window holds prompt **and** output; the model has no memory between requests.
* Keys stay on the server behind a model gateway; the app talks to its own backend.
* Output is non-deterministic and can be wrong: stream it, validate it, never let it move money.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Token | Unit of text the model reads and writes |
| Context window | Max tokens per request, prompt + output |
| Parameters | Learned numbers (weights) in the network |
| Logit | Raw score for a candidate next token |
| Temperature | Divisor applied to logits before softmax |
| Top-k / top-p | Keep k best / smallest set with total probability ≥ p |
| Prefill / decode | Process the prompt / generate output tokens |
| TTFT | Time to first token |
| KV cache | Stored keys and values of earlier tokens |
| Hallucination | Fluent but false output |
| Model gateway | Backend service that fronts all model calls |

## Key Formulas / Rules

```
p_i = exp(z_i / T) / Σ_j exp(z_j / T)
latency ≈ TTFT + output_tokens × time_per_token
weights ≈ parameters × bytes_per_parameter
KV bytes/token = 2 × layers × kv_heads × head_dim × bytes
cost = input_tokens × input_rate + output_tokens × output_rate
prompt + max_output ≤ context window
```

## Related Chapters

* [Prompt Engineering](../prompt-engineering/README.md) — structuring prompts and defending against injection
* [Embeddings](../embeddings/README.md) — the vectors behind meaning-based search
* [RAG](../rag/README.md) — grounding answers in your own documents
* [On-Device AI](../on-device-ai/README.md) — small quantized models on the phone
* [Caching](../../08-system-design/caching/README.md) — exact, semantic, and prefix caches for AI
* [Reliability](../../08-system-design/reliability/README.md) — timeouts, fallbacks, and SLOs

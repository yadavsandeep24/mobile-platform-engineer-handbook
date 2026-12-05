# Large Language Models — Homework

## Exercise 1

A model's three most likely next tokens have logits `[2.0, 1.0, 0.1]`. Compute the softmax probabilities at temperature 1.0 and at temperature 0.5 (round to three decimals). Which temperature makes the top token more likely, and why?

## Exercise 2

A tutor model has a time to first token of 600 ms and generates each further token in about 25 ms. Estimate the total time for a 200-token answer and for an 80-token answer. How long does the student wait before seeing *anything* if the answer is streamed, and if it isn't?

## Exercise 3

An illustrative small model has 24 layers, 4 key-value heads, a head dimension of 64, and stores keys and values in 16 bits. How many bytes of KV cache does each token need? How much for a 2,048-token context? How much memory do the weights of a 1-billion-parameter model need at 4 bits per parameter?

## Exercise 4

Trace `fitToContext` from §10 with `contextWindow = 200`, `reservedForOutput = 60`, a system prompt of 30 tokens, a question of 10 tokens, and four history messages (oldest to newest) of 40, 25, 30, and 35 tokens. Which history messages are kept, and how many tokens are sent in total?

## Exercise 5

For each PayFlow task, decide whether an LLM should do it, and if so with what safeguards: (a) explaining a bank decline code to a merchant; (b) calculating a partial refund amount; (c) summarising a 40-message dispute thread for an agent; (d) deciding whether to accept a chargeback; (e) translating a help article into Hindi.

---

# Model Homework Answers

### Exercise 1

Softmax: `p_i = exp(z_i / T) / Σ exp(z_j / T)`.

| Token | Logit | T = 1.0 | T = 0.5 |
| ----- | ----: | ------: | ------: |
| A | 2.0 | **0.659** | **0.864** |
| B | 1.0 | 0.242 | 0.117 |
| C | 0.1 | 0.099 | 0.019 |

At T = 0.5 the logits are effectively doubled to `[4.0, 2.0, 0.2]`, so the gaps between them grow and the exponential magnifies them. The top token becomes much more likely (0.659 → 0.864): lower temperature means more predictable output.

---

### Exercise 2

```
total ≈ TTFT + output_tokens × per-token time
200 tokens: 0.6 s + 200 × 0.025 s = 5.6 s
 80 tokens: 0.6 s +  80 × 0.025 s = 2.6 s
```

Streamed, the student sees the first words after about **0.6 s** in both cases. Not streamed, they stare at a spinner for the full **5.6 s** (or 2.6 s). Asking for shorter answers cuts total time; streaming cuts *perceived* time.

---

### Exercise 3

```
KV bytes per token = 2 × layers × kv_heads × head_dim × bytes
                   = 2 × 24 × 4 × 64 × 2 = 24,576 bytes = 24 KiB
2,048 tokens × 24 KiB = 48 MiB
weights = 1,000,000,000 × 0.5 byte = 0.5 GB
```

The weights are fixed per loaded model; the KV cache is per active conversation and grows with every token.

---

### Exercise 4

Budget for history = 200 − 60 − 30 − 10 = **100** tokens.

Walking newest-first:

| Message | Cost | Fits? | Budget left |
| ------- | ---: | ----- | ----------: |
| #4 (newest) | 35 | yes | 65 |
| #3 | 30 | yes | 35 |
| #2 | 25 | yes | 10 |
| #1 (oldest) | 40 | no → stop | 10 |

Kept: messages #2, #3, #4 in chronological order. Total sent = 30 + 25 + 30 + 35 + 10 = **130 tokens**, leaving room for the 60-token answer.

---

### Exercise 5

| Task | LLM? | Safeguards |
| ---- | ---- | ---------- |
| (a) Explain decline code | Yes | Put PayFlow's official code table in the prompt; low temperature; the model only rephrases |
| (b) Calculate refund | **No** | Deterministic code with integer minor units ([Payment System](../../08-system-design/payment-system/README.md)); the LLM may *explain* the result |
| (c) Summarise dispute | Yes | Redact card and UPI identifiers; agent reviews; amounts inserted from the ledger |
| (d) Accept a chargeback | **No** | A human or rules engine decides; the LLM can prepare a summary for that person |
| (e) Translate help article | Yes | Human review before publishing; keep product names and amounts untranslated; check token cost for Indic scripts |

The rule: LLMs **draft, explain, and summarise**; deterministic systems and people **decide and move money**.

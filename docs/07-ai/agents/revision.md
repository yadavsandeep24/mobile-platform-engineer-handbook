# AI Agents — Revision Sheet

## Remember These Concepts

* An agent loops: the model chooses a tool call, the app runs it, the result returns, until a final answer or a guard.
* The model never executes anything; the app validates, authorises, and runs tools.
* Tools have a name, description, argument schema, tier, and limits.
* Tiers: read (auto), reversible write (confirm), irreversible / money (rules + human, or not exposed).
* Pending actions get server-issued IDs that double as idempotency keys.
* Stop conditions: max steps, token budget, timeout, loop detection.
* Workflows (code picks steps) beat agents (model picks steps) when the path is known.
* Transcript re-sent every turn → input tokens grow ~K²; compact results and summarise.
* Tool results and documents are untrusted; assume the model can be manipulated.
* Evaluate by task success, trajectories, cost, approvals, and safety incidents.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Tool calling | Model returns a structured request to call a function |
| Agent loop | Repeated decide → act → observe |
| Observation | Tool result or error fed back to the model |
| Workflow | Code-defined sequence of steps |
| Permission tier | Risk class of a tool |
| Pending action | Proposed side effect awaiting approval |
| Idempotency key | ID that makes retries execute once |
| Short / long-term memory | Transcript / stored, retrieved facts |
| Trajectory | The sequence of steps in a run |
| Guard | A limit that stops a run |

## Key Formulas / Rules

```
input at step k  = B + Δ(k − 1)
total input      = K·B + Δ·K(K − 1)/2
run latency      ≈ Σ (model + tool) + approval wait
model proposes → rules validate → human approves → service executes once
```

## Related Chapters

* [Large Language Models](../llm/README.md) — latency and tokens
* [Prompt Engineering](../prompt-engineering/README.md) — injection and structured output
* [RAG](../rag/README.md) — retrieval as a tool and as memory
* [Payment System](../../08-system-design/payment-system/README.md) — idempotency keys
* [Observability](../../08-system-design/observability/README.md) — tracing runs

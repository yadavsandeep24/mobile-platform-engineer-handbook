# Payment Routing — Revision Sheet

## Remember These Concepts

* Routing picks the gateway, acquirer or partner bank for each new attempt.
* Goals: approval rate, cost, latency; constraints are filters.
* Pipeline: eligibility → scoring → selection (with exploration) → fallbacks.
* Success estimates: sliding windows or EWMA, per segment, with minimum samples.
* Expected value = P(approve) × (amount − fee); approvals usually dominate fees.
* Exploration (ε-greedy, UCB, Thompson sampling) keeps estimates fresh.
* Breakers remove failing routes fast; estimates handle performance shifts.
* Fail over only when not sent; inquire after timeouts; cascade soft declines sparingly.
* Captures, refunds, inquiries and disputes follow the original route.
* Apps show method health; servers choose routes.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Route | One processing path (gateway, acquirer, partner bank) |
| Eligibility | Hard constraints a route must satisfy |
| Segment | Slice of traffic (method, network, issuer, card type) |
| EWMA | Exponentially weighted moving average |
| Exploration | Sending some traffic to non-best routes to learn |
| Cascading | Retrying a declined attempt on another route |
| Sticky operation | Follow-up that must use the original route |
| Orchestration | Routing across gateways above them |

## Key Formulas / Rules

```
value = P(approve) × (amount − fee)       fee = amount × bps / 10,000 (integers)
EWMA: rate ← α·result + (1 − α)·rate       half-life ≈ ln 0.5 / ln(1 − α)
SE(p̂) ≈ √(p̂(1 − p̂) / n)
decision cost: O(r log r) for r routes
```

## Related Chapters

* [Payment Gateway](../payment-gateway/README.md) — where the router lives
* [Retry](../retry/README.md) — classifying failures before failover
* [Cards](../cards/README.md) — network tokens and portability
* [Fraud Detection](../fraud-detection/README.md) — risk checks before routing
* [Reliability](../../08-system-design/reliability/README.md) — circuit breakers

# Merchant Integration — Revision Sheet

## Remember These Concepts

* The merchant owns orders, prices, keys, webhooks, fulfilment, refunds and its own reconciliation.
* Components: order service, payment module, webhook receiver, event processor, fulfilment, status sync, refund service, reconciliation.
* Sandbox first; live keys after verification; environments fully separated.
* Secret keys in a secrets manager, one module, rotated with overlap.
* Merchant order states add fulfilment: awaiting payment → paid → fulfilled → refunded.
* Webhooks: raw body, HMAC, constant-time compare, timestamp tolerance, event dedupe, fast 200.
* Events are notifications: re-fetch state, apply forward-only transitions.
* Status sync catches missed webhooks.
* Fulfilment and refunds exactly once: conditional updates, idempotency keys, permissions.
* Reconcile payout ↔ report ↔ orders daily; book gross, fees, refunds separately.
* Apps: return links carry only an order reference; status comes from the backend.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Sandbox / live | Test and production environments |
| Merchant KYC | Business verification before live access |
| HMAC | Keyed hash proving a webhook's origin and integrity |
| Replay protection | Rejecting old timestamps |
| Status sync | Periodic check of stuck orders |
| Payout / settlement | Bank credit covering many payments |
| Settlement report | Line-level breakdown of a payout |
| App Link / universal link | Verified https deep links |

## Key Formulas / Rules

```
net payout = Σ gross payments − Σ fees − Σ refunds (− chargebacks, reserves)
worst-case fulfilment delay without webhooks ≈ sync threshold + sync interval
verify (raw body) → dedupe → store → 200 → re-fetch → forward-only transitions
refund ≤ paid − prior refunds
```

## Related Chapters

* [Payment Gateway](../payment-gateway/README.md) — orders, attempts, webhooks from the provider side
* [Payment SDK](../payment-sdk/README.md) — the client half of the integration
* [Idempotency](../idempotency/README.md) — keys, inbox tables, conditional updates
* [Payment Routing](../payment-routing/README.md) — integrating several providers
* [Payment System](../../08-system-design/payment-system/README.md) — reconciliation and ledgers

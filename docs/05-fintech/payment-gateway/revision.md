# Payment Gateway — Revision Sheet

## Remember These Concepts

* A gateway is one merchant API in front of many banks, networks and methods.
* Components: API layer, orchestrator (state machine), risk, router, connectors, vault, ledger, webhook dispatcher, reconciliation.
* Orders fix the amount; attempts are tries; at most one attempt succeeds; late duplicates are refunded.
* Server creates orders with the secret key; the app confirms with a publishable key and a client token.
* Connectors normalize bank codes into approved / declined(reason) / action required / unknown.
* Next actions: 3-D Secure, redirects, UPI intent, UPI collect — always end by asking the server.
* Timeouts nest; a timeout is unknown, resolved by inquiry and reconciliation.
* Outbox pattern: state change and event in one transaction.
* Per-merchant limits, bulkheads and per-connector breakers keep failures local.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Gateway / PSP | Technology layer merchants call to take payments |
| Aggregator | Onboards merchants and settles funds to them |
| Acquirer / issuer | Merchant's card bank / customer's bank |
| Connector | Adapter for one bank or network |
| ISO 8583 | Card transaction message standard |
| Next action | Customer step needed before the result is known |
| Client token | Short-lived, order-scoped credential for the app |
| Status inquiry | Asking the bank for a transaction's result |
| Outbox | Events stored with state changes for reliable delivery |
| MDR | Fee deducted from the merchant's settlement |

## Key Formulas / Rules

```
inner timeout < outer timeout          (connector < gateway < app)
P(paid within k attempts) = 1 − (1 − p)^k   (independent attempts only)
merchant amount = gross − fee           (integer minor units)
at most one succeeded attempt per order
timeout ⇒ UNKNOWN ⇒ inquiry ⇒ final state (never re-authorize)
```

## Related Chapters

* [Payment System](../../08-system-design/payment-system/README.md) — ledgers, webhooks, reconciliation
* [Reliability](../../08-system-design/reliability/README.md) — timeouts, breakers, bulkheads
* [Cards](../cards/README.md) — vault, tokens, 3-D Secure
* [UPI](../upi/README.md) — intent and collect flows
* [Idempotency](../idempotency/README.md) — keys and deduplication
* [Payment Routing](../payment-routing/README.md) — choosing connectors

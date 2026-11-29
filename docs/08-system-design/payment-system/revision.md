# Payment System — Revision Sheet

## Remember These Concepts

* Payments span independent parties; no global transaction exists.
* Cards: tokenize → authorize → capture → settle. UPI intent: approve in UPI app → NPCI → PSP callback.
* Explicit state machine; forward-only transitions; unknown is a real state.
* Idempotency keys (client), references (banks), event IDs (webhooks) → exactly-once effects.
* Double-entry, append-only ledger; balances derived; refunds are new entries.
* Money as integer minor units + currency.
* Webhooks: verify signature + timestamp, dedupe, transact, return 200 fast.
* Timeouts: resolve by status checks and callbacks, never by re-charging.
* Reconcile daily against settlement files.
* Apps display status; servers decide; card data stays with the PSP.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| PSP / gateway | Connects merchants to banks and networks |
| Acquirer / issuer | Merchant's bank / customer's bank |
| Authorization / capture / settlement | Approve and hold / collect / move funds |
| Idempotency key | Makes repeated requests safe |
| Double-entry | Balanced debits and credits |
| Webhook | Signed asynchronous event callback |
| Reconciliation | Matching internal ledger with external records |
| Tokenization | Replacing card data with a token |
| PCI DSS | Card data security standard |
| UTR / RRN | Bank references used for matching |

## Key Formulas / Rules

```
exactly-once effect = at-least-once delivery + idempotent processing
Σ debits = Σ credits for every posting
merchant amount = gross − fees      (all in minor units)
total refunds ≤ captured amount
timeout ⇒ UNKNOWN ⇒ status check / callback ⇒ final state
```

## Related Chapters

* [Reliability](../reliability/README.md) — timeouts, retries, unknown outcomes
* [HashMap](../../02-data-structures/09-hashmap/README.md) — idempotency key stores
* [Notification System](../notification-system/README.md) — push as a hint for status
* [Analytics](../analytics/README.md) — ledger as truth, analytics as behavior

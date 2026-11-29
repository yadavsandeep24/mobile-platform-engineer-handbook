# Payment System — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Retries | Same idempotency key, always |
| State | Explicit machine, forward-only |
| Money | Integer minor units + currency |
| Records | Double-entry, append-only ledger |
| Webhooks | Verify, dedupe, transact, 200 fast |
| Timeouts | Unknown → resolve by status |
| Truth | Ledger + reconciliation |
| Card data | Tokenized via PSP |

## Payment States

| From | Allowed to |
| ---- | ---------- |
| created | pending, failed |
| pending | authorized, failed, unknown |
| unknown | authorized, failed |
| authorized | captured, failed |
| captured | settled, refunded |
| settled | refunded |

## Client Responsibilities

| Do | Don't |
| -- | ----- |
| Generate one idempotency key per attempt | Create a new key on retry |
| Show "confirming" for unknown outcomes | Show "failed" after a timeout |
| Ask the backend for status | Trust a UPI app's return string |
| Use PSP SDKs / wallets for cards | Collect or log card numbers |
| Block double taps | Allow parallel submissions |

## Production Checklist

- [ ] Unique constraint on (merchant, idempotency key)
- [ ] State transitions validated in the same transaction as ledger postings
- [ ] Ledger postings balanced and immutable
- [ ] Webhooks signed with timestamp tolerance; event IDs deduplicated
- [ ] Unknown payments polled with backoff; alerts when stuck
- [ ] Daily reconciliation with mismatch alerts per bank
- [ ] Refund totals capped by captured amount
- [ ] Fulfillment only on server-verified success

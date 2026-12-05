# Payment Gateway — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Amount | Fixed on the server when the order is created |
| Keys | Secret on server; publishable + client token in app |
| Unit of payment | Order with many attempts, one success |
| Bank responses | Normalized to four outcomes |
| Timeouts | Nested; timeout = unknown |
| Events | Outbox + signed, retried webhooks |
| Fulfilment | Webhook or server status, never the app |

## Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Idempotency lookup | O(1) | Unique index / hash on (merchant, key) |
| Response-code normalization | O(1) | Table lookup per response |
| Find paid attempt for an order | O(a) | Scan the order's *a* attempts (small) or read `paid_by` in O(1) |
| Webhook delivery | O(r) | *r* retries until 2xx or dead letter |

## Outcome Handling

| Outcome | App shows | Server does |
| ------- | --------- | ----------- |
| Approved | "Confirming…" until status says paid | Ledger, outbox, webhook |
| Declined(reason) | Reason + method suggestions | Record, keep order open |
| Action required | Bank page / UPI app | Wait with expiry |
| Unknown | "Confirming…" | Inquiry with backoff |

## Production Checklist

- [ ] No secret key in any app build
- [ ] Unique constraint on (merchant, idempotency key)
- [ ] Conditional `paid_by` update; auto-refund for late duplicate successes
- [ ] Mapping table per connector; alert on unrecognized codes
- [ ] Timeouts nested connector < gateway < app
- [ ] Unknown attempts inquired and dashboarded by age
- [ ] Outbox-based webhooks with signatures and event IDs
- [ ] Per-merchant rate limits and bulkheads for large merchants

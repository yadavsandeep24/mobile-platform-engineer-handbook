# Merchant Integration — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Prices | Server-side only |
| Secret key | Secrets manager, one module |
| Webhooks | Verify raw body, dedupe, 200 fast |
| Event handling | Re-fetch, forward-only |
| Missed events | Status sync job |
| Fulfilment | Conditional, once |
| Refunds | Backend, permissions, idempotency key |
| Books | Daily reconciliation, gross/fees/refunds |
| Return links | Order reference only |

## Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Verify signature | O(b) | HMAC over *b* bytes |
| Dedupe event | O(log n) | Unique index |
| Sync sweep | O(k) | *k* stuck orders |
| Reconcile payout | O(m + o) | Hash *o* orders, scan *m* lines |

## Webhook Handler Steps

| Step | Why |
| ---- | --- |
| Read raw body | Signature covers exact bytes |
| HMAC + constant-time compare | Authenticity without timing leaks |
| Timestamp tolerance | Replay protection |
| Insert event ID | Deduplication |
| Store, enqueue, 200 | Avoid timeouts and redeliveries |
| Re-fetch and transition | Order-independent truth |

## Production Checklist

- [ ] No secret keys in apps or repositories; rotation tested
- [ ] Orders and amounts created server-side
- [ ] Webhook verification, tolerance, dedupe, async processing
- [ ] Re-fetch on events; forward-only conditional transitions
- [ ] Status sync job with stuck-order alerts
- [ ] Refund permissions, limits, idempotency keys, audit log
- [ ] Daily payout and line-level reconciliation
- [ ] Verified App Links / universal links for returns
- [ ] Sandbox drills for duplicate, late and missing webhooks

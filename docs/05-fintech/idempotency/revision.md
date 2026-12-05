# Idempotency — Revision Sheet

## Remember These Concepts

* Idempotent: repeating has the same effect as doing once; *f(f(x)) = f(x)*.
* Exactly-once effect = at-least-once delivery + idempotent processing.
* Natural idempotency: unique constraints, conditional updates, versioned writes.
* Idempotency key = one client intent; scope per merchant (and endpoint).
* Server: fingerprint → insert-first claim → execute → store response → COMPLETED.
* Concurrent duplicate → 409; same key, different body → 422; completed → replay.
* Key and effect in one transaction; recovery points around external calls.
* Deterministic downstream references; inquiry where banks don't dedupe.
* Inbox for consumers, outbox for producers.
* Client: create per intent, persist before sending, reuse, stop before retention ends.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Idempotency key | Client-chosen ID for one intended operation |
| Fingerprint | Hash of method, path and canonical body |
| Claim / lease | Insert-first ownership that expires on crash |
| Replay | Returning the stored response for a retry |
| Recovery point | Committed progress marker in a multi-phase operation |
| Inbox | Processed-event table for consumers |
| Outbox | Pending-event table for producers |
| Retention window | How long the server remembers keys |

## Key Formulas / Rules

```
exactly-once effect = at-least-once delivery + idempotent processing
storage ≈ keys/day × record size × retention days
client retry window < server retention window
insert first, never check-then-insert
same key + same fingerprint → replay;  same key + different fingerprint → 422
```

## Related Chapters

* [Payment Gateway](../payment-gateway/README.md) — orders, attempts, outbox
* [Retry](../retry/README.md) — when and how to retry
* [Payment System](../../08-system-design/payment-system/README.md) — keys in the end-to-end flow
* [HashMap](../../02-data-structures/09-hashmap/README.md) — key lookups
* [Offline Sync](../../08-system-design/offline-sync/README.md) — outboxes on devices

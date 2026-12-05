# Idempotency — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Key | One per user intent, random UUID |
| Client storage | Persist before the first request |
| Retries | Always the same key |
| Server claim | Insert first, unique constraint |
| Atomicity | Key + effect in one transaction |
| External calls | Recovery points, deterministic refs |
| Consumers | Inbox table on event IDs |
| After retention | Query status, don't resend |

## Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Claim / lookup key | O(log n) | B-tree index over *n* keys |
| Fingerprint | O(b) | Hash every byte of a *b*-byte request |
| Replay | O(r) | Return an *r*-byte stored response |
| Inbox check | O(log m) | Index over *m* processed events |
| Storage | O(k · d) | *k* keys/day for *d* days |

## Response Rules

| Situation | Response |
| --------- | -------- |
| New key | Execute, store response |
| Completed, same fingerprint | Replay status + body |
| Completed, different fingerprint | 422 |
| In progress | 409 + Retry-After |
| Validation / auth failure | Not stored; fix and retry |

## Production Checklist

- [ ] Keys mandatory on every money-moving endpoint
- [ ] Unique `(merchant, endpoint, key)` with insert-first claims and leases
- [ ] Key completion committed with business writes
- [ ] Recovery points and deterministic bank references
- [ ] Inbox tables in every event consumer
- [ ] Client SDKs persist keys per intent
- [ ] Replay, mismatch, conflict and stuck-key metrics with alerts
- [ ] Keys homed in one region

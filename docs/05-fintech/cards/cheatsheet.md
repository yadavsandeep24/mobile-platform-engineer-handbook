# Cards — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Card entry | Gateway SDK fields, Apple Pay, Google Pay |
| Display | Brand + last 4 only |
| CVV | Use once, never store or log |
| Saved cards | Network tokens with consent |
| Authentication | EMV 3DS; native SDK on mobile |
| Renewals | MIT flag + original reference |
| Limits | capture ≤ auth; refunds ≤ capture |
| Disputes | Track deadlines; submit evidence |

## Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Luhn check | O(n) | One pass over *n* ≤ 19 digits |
| BIN lookup (sorted ranges) | O(log m) | Binary search over *m* ranges |
| BIN lookup (prefix hash) | O(1) | Hash on a fixed-length prefix |
| Refund limit check | O(r) or O(1) | Sum *r* prior refunds, or keep a running total |

## Token Types

| Type | Scope | Cryptogram | Survives reissue |
| ---- | ----- | ---------- | ---------------- |
| Gateway token | One gateway | No | Not by itself |
| Network token | One merchant | Yes | Usually |
| Device token | One device | Yes | Usually |

## Production Checklist

- [ ] No PAN or CVV in app code, backend, logs, analytics or crash reports
- [ ] `FLAG_SECURE` / app-switcher masking on card screens
- [ ] Native 3DS SDK; robust return handling and status polling
- [ ] Network tokens requested on save, with consent recorded
- [ ] CIT/MIT flags set server-side from the order type
- [ ] Capture and refund limits enforced in a locked transaction
- [ ] Dispute webhooks handled with deadline tracking

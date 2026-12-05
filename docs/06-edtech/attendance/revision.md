# Attendance — Revision Sheet

## Remember These Concepts

* Attendance must be fast, offline-capable, auditable, timely for parents and privacy-preserving.
* Methods: teacher roll call, rotating QR, BLE, geofence, biometrics — trade proof against privacy and inclusion.
* Schools: teacher roll call with an explicit all-present default. Colleges: rotating QR.
* Store append-only events; current status = latest event per student by server sequence.
* Offline: cached rosters, events + outbox in one transaction, idempotent pushes.
* Rotating QR = HMAC(secret, sessionId:window), truncated; accept current and previous window.
* Compare codes in constant time; rate-limit attempts; measure the display's clock offset.
* Classes needed: x = ⌈(r·t − p) ÷ (1 − r)⌉, computed with integer fractions.
* Notify guardians after finalisation and a grace period.
* Avoid biometrics and location tracking for minors; proxy signals are prompts, not proof.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Session | One class meeting where attendance is taken |
| Attendance event | One mark or correction, never edited |
| Finalisation | Teacher submits; session closes |
| TOTP | Time-based one-time password |
| HMAC | Keyed hash proving knowledge of a secret |
| Window | Time slot: floor(time ÷ window length) |
| Clock offset | Server time minus device time |
| Proxy attendance | Checking in for someone else |
| Summary | Precomputed per-term counts |

## Key Formulas / Rules

```
window       = floor(epochSeconds / 15)
code         = HMAC-SHA256(secret, "session:window")[0..4] & 0x7fffffff  mod 10^6
accept       if window ∈ {current, current − 1} and code matches (constant time)
percentage   = attended / held         (excused removed from held, per policy)
needed x     = ceil((r·t − p) / (1 − r))
can miss y   = floor(p / r − t)
current      = event with max server_seq per (session, student)
```

## Related Chapters

* [Student ERP](../student-erp/README.md) — rosters, sections and guardian flags
* [Offline Sync](../../08-system-design/offline-sync/README.md) — outboxes and ordering
* [Notification System](../../08-system-design/notification-system/README.md) — delivering absence alerts
* [Assignments](../assignments/README.md) — the next daily classroom workflow

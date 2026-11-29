# Notification System — Revision Sheet

## Remember These Concepts

* Push uses one OS connection to APNs / FCM — no polling.
* Tokens identify installs; refresh, re-upload, and delete when reported invalid.
* Pipeline: event → policy (prefs, quiet hours, caps, dedupe) → render → fan-out → senders + inbox.
* Visible notifications for must-see content; data messages are OS-limited.
* TTL drops stale messages; high priority only for time-sensitive ones; collapse keys keep the latest.
* Dedupe keys prevent duplicates on retries.
* Delivery is best-effort: server state + in-app inbox are the truth; push is a hint.
* Ask permission in context; use categories / channels for control.
* No sensitive data on lock screens.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| APNs / FCM | Apple / Google push services |
| Device token | Address of one app install |
| Notification vs data message | Shown by OS vs handled by app |
| TTL | How long the provider retries delivery |
| Priority | Immediate vs battery-friendly delivery |
| Collapse key | Newer message replaces older undelivered one |
| Dedupe key | Ensures a logical notification is sent once |
| Notification channel | Android user-controllable category |
| Provisional authorization | iOS quiet delivery without a prompt |
| Fan-out | Splitting one send into many device sends |

## Key Formulas / Rules

```
fan-out time ≈ tokens ÷ sends per second
tokens ≈ users × devices per user (valid, permitted)
batch count = ceil(tokens ÷ batch size)      (FCM multicast: 500 per call)
time-sensitive TTL ≈ time until the message stops being useful
```

## Related Chapters

* [Scalability](../scalability/README.md) — fan-out spikes and jitter
* [Reliability](../reliability/README.md) — best-effort channels and fallbacks
* [Offline Sync](../offline-sync/README.md) — data messages triggering sync
* [Payment System](../payment-system/README.md) — status as server truth

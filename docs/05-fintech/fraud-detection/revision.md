# Fraud Detection — Revision Sheet

## Remember These Concepts

* Fraud types: stolen credentials, account takeover, card testing, friendly fraud, scams, merchant fraud.
* Defence in depth: device integrity → authentication → velocity → ML → review → dispute feedback.
* Decisions: allow, challenge (step-up), review, block; challenge the grey zone.
* Velocity counters over sliding windows; distinct cards per device catches card testing.
* Real-time budget of tens of ms; rules fallback when models are slow.
* Point-in-time features, shared code for training and serving.
* Labels are late (chargebacks) and missing for blocked payments → holdouts.
* Precision, recall, FPR, basis points and cost — not accuracy.
* Base-rate problem: rare fraud means low precision.
* Device binding, Play Integrity, App Attest: strong signals, not hard gates.
* Scams: verified payee names, targeted warnings, proportional friction.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Card testing | Checking stolen cards with small payments |
| Account takeover | Fraudster controls a real customer's account |
| Friendly fraud | Real customer disputes a genuine purchase |
| Step-up | Asking for more proof for risky payments |
| Velocity | Event counts per key over time windows |
| Feature store | Online and offline feature serving |
| Leakage | Training on information unavailable at decision time |
| Holdout | Random slice allowed through for unbiased labels |
| Attestation | Platform-signed proof of genuine app/device |
| bps | Basis points: 1/100 of a percent |

## Key Formulas / Rules

```
precision = TP / (TP + FP)    recall = TP / (TP + FN)    FPR = FP / (FP + TN)
block if p × (amount + chargeback fee) > (1 − p) × margin
fraud bps = fraud amount / volume × 10,000
total cost = fraud + fees + false declines + challenge drop-off + review + infra
```

## Related Chapters

* [Cards](../cards/README.md) — 3-D Secure, chargebacks, tokens
* [UPI](../upi/README.md) — PIN, device binding, collect scams
* [Payment Gateway](../payment-gateway/README.md) — where risk checks run
* [Retry](../retry/README.md) — retries that look like attacks
* [Payment System](../../08-system-design/payment-system/README.md) — AI fraud scoring overview

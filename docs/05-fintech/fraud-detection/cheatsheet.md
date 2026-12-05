# Fraud Detection — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Grey zone | Challenge, don't block |
| Card testing | Distinct cards per device/IP limits |
| Scoring budget | Tens of ms; rules fallback |
| Features | Point-in-time, shared code |
| Labels | Wait for maturity; keep a holdout |
| Metrics | Precision, recall, FPR, bps, cost |
| Attestation | Risk feature, not a gate |
| Block messages | Never reveal the rule |

## Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Sliding counter hit | O(1) amortized | Each event added and evicted once |
| Bucketed counter read | O(B) | Sum *B* buckets |
| Linear model | O(f) | *f* features |
| Tree ensemble | O(T · d) | *T* trees of depth *d* |
| Metrics evaluation | O(n) | One pass over *n* payments |

## Signals by Fraud Type

| Fraud | Key signals |
| ----- | ----------- |
| Card testing | Many cards per device, high declines, tiny amounts |
| Account takeover | New device, password reset, SIM change, new payee |
| Friendly fraud | Disputes after access/delivery logs show use |
| Scams | New payee, high first amount, urgency, reports |
| Promo abuse | Instrument and device reuse across accounts |

## Production Checklist

- [ ] Velocity counters keyed by fingerprints, not PANs
- [ ] Decisions with reasons and model/rule versions logged
- [ ] Rules fallback when model or feature store is slow
- [ ] Label maturity windows and random holdouts
- [ ] Thresholds set from cost, validated by experiments
- [ ] False declines measured alongside fraud bps
- [ ] Attestation verified server-side with fresh nonces
- [ ] Data minimized and retention limited

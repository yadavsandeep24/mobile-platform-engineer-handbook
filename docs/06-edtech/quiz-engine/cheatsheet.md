# Quiz Engine — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Model | Bank → template → frozen attempt |
| Timer | Server deadline; client countdown with offset |
| Answers | Local autosave; sequence-numbered idempotent upload |
| Order | Seeded Fisher–Yates with an owned PRNG |
| Keys | Server-only for graded; device for practice |
| Quality | Item difficulty and discrimination |
| Adaptive | IRT, items near current θ |

## Complexity

| Operation | Complexity |
| --------- | ---------: |
| Create attempt + shuffle | O(q) |
| Save one answer | O(1) |
| Score one attempt | O(q · k) |
| Item difficulty | O(n) |
| Discrimination (sort by total) | O(n log n) |
| Leaderboard update (top k) | O(log k) |

## Scoring Rules (illustrative)

| Type | Rule |
| ---- | ---- |
| Single | +4 / −1 / 0 |
| Multi-select | Exact +4; +1 per correct if no wrong; −1 if any wrong |
| Numeric | +4 if within tolerance |
| Fill-in | Normalised text match |

## Production Checklist

- [ ] Deadline fixed on the server at start; grace period defined
- [ ] Countdown recomputed from deadline and offset each tick
- [ ] Answers saved locally + outbox; server keeps highest sequence
- [ ] Late answers rejected by server receive time
- [ ] Shuffle uses owned PRNG with cross-platform test vectors
- [ ] Graded keys never shipped to devices; results released by policy
- [ ] Questions versioned and frozen per attempt
- [ ] Payloads pre-generated and CDN-cached for start spikes
- [ ] Item analysis after each test; regrade tooling with audit trail
- [ ] No invasive proctoring of minors; integrity by design

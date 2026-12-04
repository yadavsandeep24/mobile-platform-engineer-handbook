# Quiz Engine — Revision Sheet

## Remember These Concepts

* Question bank → quiz template → attempt (frozen at start with versions, seed, deadline).
* Question types: single, multi-select, numeric (tolerance), fill-in, matching — each with its own rule.
* The server fixes the deadline; apps display it with a clock offset and recompute every tick.
* Grace period absorbs latency; answers after deadline + grace are rejected.
* Autosave: local store + outbox; server keeps the highest sequence per question.
* Deterministic shuffle: FNV-1a seed → xorshift32 → Fisher–Yates, identical on all platforms.
* Graded keys stay on the server; practice keys can ship to the device.
* Item analysis: difficulty p and discrimination D; D ≤ 0 means review.
* IRT/Rasch: P(correct) = 1 ÷ (1 + e^−(θ − b)); adaptive tests pick items near θ.
* Avoid invasive proctoring for minors; design for integrity instead.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Attempt | One student's frozen instance of a quiz |
| Negative marking | Deducting marks for wrong answers |
| Clock offset | Server time minus device time |
| Grace period | Short window after the deadline for in-flight answers |
| Seed | Number that determines a pseudo-random sequence |
| Fisher–Yates | O(n) unbiased shuffle |
| p-value (item) | Fraction of students answering correctly |
| Discrimination | Upper-group minus lower-group correct rate |
| IRT | Item response theory |
| θ, b | Student ability, item difficulty |

## Key Formulas / Rules

```
deadline        = startedAt + duration         (server)
countdown       = deadline − (deviceNow + offset)
accept answer   ⇔ receivedAt ≤ deadline + grace and seq > storedSeq
Fisher–Yates    for i = n−1 … 1: j = rand % (i+1); swap(i, j)
numeric correct ⇔ |answer − key| ≤ tolerance
difficulty p    = correct / attempts
discrimination  = p_upper − p_lower
Rasch           P = 1 / (1 + e^−(θ − b))
```

## Related Chapters

* [Assignments](../assignments/README.md) — human-graded work and rubrics
* [Heap](../../02-data-structures/13-heap/README.md) — top-k leaderboards
* [Offline Sync](../../08-system-design/offline-sync/README.md) — outboxes and sequence numbers
* [Scalability](../../08-system-design/scalability/README.md) — handling the 10:00 start spike
* [Recommendation System](../recommendation-system/README.md) — using quiz results to choose what's next

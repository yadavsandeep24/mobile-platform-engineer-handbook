# Recommendation System — Revision Sheet

## Remember These Concepts

* Learning recommenders pick the next most useful activity and explain why.
* Pipeline: candidates → filter → rank → re-rank → explain.
* Candidate sources: course graph, weak skills, due reviews, similar content, teacher assignments.
* Knowledge state = mastery per skill; BKT updates it in O(1) per answer.
* Spaced repetition (SM-2) schedules reviews at growing intervals by ease factor.
* Ranking features measure learning value: gain, fit, due, teacher priority, novelty.
* Optimising clicks or watch time creates feedback loops; optimise mastery gain.
* Cold start: syllabus priors + short diagnostic.
* Guardrails for minors: learning-first objective, no autoplay chains, no ad profiling, explanations, overrides, fairness checks.
* Log requests and feedback with IDs for evaluation and audits.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Candidate generation | Cheap gathering of plausible items |
| Re-ranking | Rules applied after scoring |
| BKT | Bayesian Knowledge Tracing |
| Guess / slip | Correct without knowing / wrong despite knowing |
| Mastery threshold | P(L) above which a skill counts as known |
| Forgetting curve | Recall decays over time |
| Ease factor | SM-2 multiplier for interval growth |
| Cold start | No history for a new student or item |
| Feedback loop | Model's outputs shape its future training data |

## Key Formulas / Rules

```
BKT correct: P(L|c) = P(L)(1−S) / [P(L)(1−S) + (1−P(L))G]
BKT wrong:   P(L|w) = P(L)S / [P(L)S + (1−P(L))(1−G)]
then:        P(L) = post + (1 − post)·T
SM-2:  q<3 → reps=0, interval=1 (EF unchanged)
       else interval = 1, 6, then round(prev × EF)
       EF' = max(1.3, EF + 0.1 − (5−q)(0.08 + (5−q)·0.02))
score  = Σ wᵢ·featureᵢ ; top-k with a heap in O(c log k)
```

## Related Chapters

* [Quiz Engine](../quiz-engine/README.md) — the answers that drive mastery
* [Learning Management System](../lms/README.md) — the course graph and prerequisites
* [Heap](../../02-data-structures/13-heap/README.md) — top-k selection
* [Embeddings](../../07-ai/embeddings/README.md) — similarity between content
* [AI Tutor](../ai-tutor/README.md) — a different modality for persistent struggles

# Recommendation System — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Goal | Next most useful learning activity |
| Pipeline | Candidates → filter → rank → re-rank → explain |
| Knowledge | Per-skill mastery via BKT |
| Memory | SM-2 spaced repetition |
| Objective | Mastery gain, not engagement |
| Control | Teacher and parent pins, blocks, limits |
| Offline | On-device ranker over downloaded content |

## Complexity

| Operation | Complexity |
| --------- | ---------: |
| BKT update | O(1) |
| SM-2 update | O(1) |
| Due cards today | O(log r + d) |
| Rank c candidates | O(c · f) |
| Top-k | O(c log k) |
| Brute-force similarity | O(n · dim) |

## Feature Guide

| Feature | Signal |
| ------- | ------ |
| Gain | 1 − mastery × skill weight |
| Fit | Difficulty near current level |
| Due | Review scheduled today |
| Teacher | Assigned / this week's syllabus |
| Novelty | Not shown recently |

## Production Checklist

- [ ] Objective defined as learning outcome; engagement as guardrail
- [ ] Per-skill mastery with explainable updates
- [ ] Spaced review scheduled and capped
- [ ] Every suggestion has a faithful reason
- [ ] Teacher pins/blocks; parent study limits respected
- [ ] No autoplay chains, ad profiling or sensitive inferences
- [ ] Request and feedback logs with IDs; limited retention
- [ ] Offline evaluation + A/B tests on learning metrics
- [ ] Fairness checks across groups after every model change
- [ ] Graceful fallback to syllabus order

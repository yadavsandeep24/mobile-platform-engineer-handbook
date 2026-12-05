# Recommendation System — Interview Questions

## Beginner

1. What does a recommendation system do in a learning app?
2. Why is "most popular" a poor way to recommend learning content?
3. What is spaced repetition?
4. Why should a learning recommender explain its suggestions?
5. What is the cold-start problem?

## Intermediate

1. Describe the stages of a recommendation pipeline and why they're separated.
2. How does Bayesian Knowledge Tracing update a student's mastery estimate?
3. How does SM-2 decide when to show a flashcard again?
4. Which ranking features would you use for learning content, and why?
5. How do you log recommendations so they can be evaluated and debugged?

## Senior

1. How do feedback loops harm learning recommenders, and how do you prevent them?
2. How would you evaluate a new ranking model for EduVerse?
3. What guardrails would you build into a recommender used by children?
4. How would you give students useful recommendations while offline?
5. How do you check a recommender for fairness across student groups?

## Staff Engineer

1. Design EduVerse's recommendation platform end to end.
2. The growth team wants to optimise engagement; teachers want learning. How do you set the objective and metrics?
3. How would you roll out a learned ranker to replace a rule-based one safely?

---

# Model Interview Answers

## Beginner

### Q1. What does a recommendation system do in a learning app?

**Answer**

It picks the next most useful activity for each student — a lesson to start, a topic to review, flashcards that are due — from everything available. It uses the course structure, the student's recent answers and what is known about memory. Good recommenders also say why they chose something, such as "because you missed two graph questions today", so students and teachers can trust and correct them.

---

### Q2. Why is "most popular" a poor way to recommend learning content?

**Answer**

Popular content is often popular because it's easy or entertaining, not because a particular student needs it. A student struggling with graphs needs graph practice, even if most students prefer a fun video. Popularity also ignores what each student already knows. Learning recommenders should rank by how much an activity is likely to help this student learn.

---

### Q3. What is spaced repetition?

**Answer**

Spaced repetition is reviewing material at increasing intervals — for example after 1 day, 6 days, then about two weeks — timed for just before you're likely to forget. Each successful review makes the memory last longer, so the next interval can be longer. It makes learning stick with less total study time than cramming.

---

### Q4. Why should a learning recommender explain its suggestions?

**Answer**

Explanations help students understand why an activity matters, which makes them more likely to do it. Teachers and parents can see whether the reasoning makes sense and correct it if not. Explanations also expose mistakes in the system — a strange reason points to a bug or bad data. For children's products, transparency is part of being trustworthy.

---

### Q5. What is the cold-start problem?

**Answer**

A recommender learns from history, but a new student has no answers yet and a new lesson has no usage data. Without history, it can't personalise. Learning apps handle this by starting from the class syllabus and level, asking a short diagnostic quiz to estimate initial mastery, and adapting quickly as real answers arrive.

---

## Intermediate

### Q1. Describe the stages of a recommendation pipeline and why they're separated.

**Answer**

Candidate generation gathers a few hundred plausible items cheaply from sources like newly unlocked lessons, weak skills, due reviews and similar content. Filtering removes locked, completed or disallowed items. Ranking scores each remaining candidate with richer features or a model, O(c × f). Re-ranking applies rules such as diversity and teacher pins and selects the top k with a heap in O(c log k). Explanation attaches a reason. Separating stages keeps the expensive scoring on a small set and lets rules stay explicit instead of being buried in a model.

---

### Q2. How does Bayesian Knowledge Tracing update a student's mastery estimate?

**Answer**

BKT treats mastery as a hidden yes/no state with probability P(L), and uses guess G, slip S and learn T parameters per skill. After a correct answer, P(L|correct) = P(L)(1−S) ÷ [P(L)(1−S) + (1−P(L))G]; after a wrong one, P(L|wrong) = P(L)S ÷ [P(L)S + (1−P(L))(1−G)]. Then the chance of learning is applied: P(L) ← posterior + (1 − posterior)T. Each update is O(1), so it can run on the device after every answer. With P(L₀)=0.3, T=0.1, G=0.2, S=0.1, the sequence wrong, correct, correct, correct gives 0.146, 0.491, 0.831, 0.961 — mastered at a 0.95 threshold.

---

### Q3. How does SM-2 decide when to show a flashcard again?

**Answer**

Each card has an ease factor (starting 2.5), a repetition count and an interval. After a review graded 0–5: if the grade is below 3, the card restarts at a 1-day interval. Otherwise the interval is 1 day for the first success, 6 days for the second, then the previous interval × ease. The ease is updated by EF + (0.1 − (5−q)(0.08 + (5−q)×0.02)), with a floor of 1.3, so hard recalls slow future growth. Updates are O(1); finding today's due cards is an indexed query on the due date.

---

### Q4. Which ranking features would you use for learning content, and why?

**Answer**

Learning gain (1 − mastery of the item's skill, weighted by importance), because that's where improvement is possible. Difficulty fit, because items that are too easy or too hard teach little. Due-for-review, to fight forgetting. Teacher priority, so classroom plans come first. Novelty, to avoid repeating the same suggestion. Time cost, to fit the student's available minutes. A weighted sum is a good, explainable start; a learned model can replace it later, with explanations drawn from the top contributing features.

---

### Q5. How do you log recommendations so they can be evaluated and debugged?

**Answer**

Log each request with an ID, the student (pseudonymised for analytics), the candidates shown with their scores, features and reasons, the model version and the time. Log feedback events — shown, opened, completed, not now — with the same request ID. This lets you answer "why was this shown?", replay requests against new models offline, measure outcomes per model version, and audit fairness. Keep raw logs for a limited period, then aggregate, and never use them for advertising.

---

## Senior

### Q1. How do feedback loops harm learning recommenders, and how do you prevent them?

**Answer**

The system learns from what students do with its own suggestions. If it optimises clicks, it shows easy, fun content; students click it; the data "confirms" that easy content is best, and hard topics disappear — learning stalls. Similarly, a student estimated as weak may only get easy items and never get a chance to show growth. Prevent it by optimising learning outcomes, reserving some exploration (occasionally showing items the model ranks lower, within safe bounds), correcting for position bias in training data, keeping teacher priorities, and monitoring the diversity and difficulty of what each group receives.

---

### Q2. How would you evaluate a new ranking model for EduVerse?

**Answer**

Offline first: replay logged requests and measure ranking quality against learning-related labels (later correctness on the recommended skill, completion), correcting for the fact that logs only show outcomes for items that were shown. Check calibration and fairness across groups. Then an online A/B test with the primary metric tied to learning — for example improvement on related quiz questions a week later and review retention — and guardrails: completion rates, time per session, dismissals, teacher overrides and complaints. Run long enough to observe learning, not just clicks, and segment results by grade and device.

---

### Q3. What guardrails would you build into a recommender used by children?

**Answer**

An objective of learning gain rather than engagement; no autoplay chains and respect for daily study limits set by parents or schools; no advertising profiles and no inferences about sensitive characteristics; explanations on every suggestion; teacher and parent overrides (pin, block); content filtered to age-appropriate items; minimal, purpose-bound data with retention limits; and fairness monitoring. These align with children's design codes and privacy laws in several jurisdictions and should be reviewed with legal and child-safety experts.

---

### Q4. How would you give students useful recommendations while offline?

**Answer**

Keep the student's mastery estimates, review cards and the course graph on the device, along with the downloaded packs. A lightweight on-device ranker uses the same features as the server (gain, fit, due, teacher priority) to choose among downloaded items, so suggestions only point to content that's actually available. BKT and SM-2 updates run locally after each answer and sync later; the server recomputes authoritatively and may adjust. The server also precomputes a short list of upcoming recommendations to guide which packs to prefetch.

---

### Q5. How do you check a recommender for fairness across student groups?

**Answer**

Define the groups you're allowed and need to analyse (for example school type, region, language, device class, and, where lawful and consented, demographic groups), and the outcomes that matter: difficulty of recommended items, share of stretch content, learning gains, and error rates of the mastery model. Compare these across groups with comparable starting mastery. Look for systematically easier recommendations or worse-calibrated mastery estimates for some groups. Fix through features, calibration per group, or rules (for example a minimum share of grade-level content). Re-check after every model change, and document results.

---

## Staff Engineer

### Q1. Design EduVerse's recommendation platform end to end.

**Answer**

**Signals:** quiz answers, video coverage, assignments, course graph, teacher plans — via the event pipeline.

**Knowledge services:** per-skill BKT mastery (O(1) updates, server-authoritative, mirrored on devices), SM-2 review cards.

**Recommendation service:** candidate generators (graph, weak skills, due reviews, embedding similarity via a vector index, teacher assignments), filters, a ranker (weighted features first, learned model later), re-ranker with rules and guardrails, explanation generator.

**Clients:** "Up next" surfaces, feedback logging with request IDs, offline on-device ranker.

**Ops:** recommendation logs for evaluation, offline replay, A/B framework with learning metrics, fairness dashboards.

**SLOs:** for example p95 latency for home-screen recommendations and availability with a graceful fallback to syllabus order.

**Privacy:** pseudonymised analytics, retention limits, no ads, parental and teacher controls.

**Rollout:** rules-based first, learned components behind flags.

---

### Q2. The growth team wants to optimise engagement; teachers want learning. How do you set the objective and metrics?

**Answer**

Make learning the primary objective and engagement a constraint. Define a north-star learning metric — for example skill mastery gains verified by later assessments, or the share of syllabus skills mastered before exams. Use faster proxies that correlate with it (BKT mastery change, review retention) for day-to-day iteration, validated periodically against real outcomes. Track engagement (active days, completion) as guardrails, because a recommender nobody uses teaches nothing. Agree this in writing with growth, product, teachers and leadership, and make experiment readouts lead with learning metrics. Reject changes that raise engagement while lowering learning.

---

### Q3. How would you roll out a learned ranker to replace a rule-based one safely?

**Answer**

Log features and outcomes from the rule-based system for long enough to train on, including some randomised exploration so the data covers more than the current policy's choices. Train and evaluate offline with counterfactual methods; check fairness and calibration. Run the learned ranker in shadow mode, comparing its choices with the rules and reviewing disagreements with teachers. Then A/B test on a small share of students with guardrails and automatic rollback triggers, keeping rules for teacher pins, safety and diversity on top of the model. Expand gradually, keep explanations from top features, and retain the rule-based system as an instant fallback.

# Recommendation System — Homework

## Exercise 1

A skill has BKT parameters P(L₀) = 0.5, T = 0.2, G = 0.25, S = 0.05. Compute the mastery estimate after one correct answer, and separately after one wrong answer. Round to 3 decimal places.

## Exercise 2

Run SM-2 for a new card with grades 4, 5, 5. Give the interval after each review and the ease factor after each update (start EF = 2.5).

## Exercise 3

Score these candidates with 0.5 × gain + 0.2 × fit + 0.2 × due + 0.1 × teacher, then pick the top 2 with a rule of at most one item per topic:

| Item | Topic | Gain | Fit | Due | Teacher |
| ---- | ----- | ---: | --: | --: | ------: |
| P | Fractions | 0.7 | 0.8 | 0 | 0 |
| Q | Fractions | 0.6 | 0.9 | 1 | 0 |
| R | Decimals | 0.5 | 0.7 | 0 | 1 |
| S | Geometry | 0.3 | 0.9 | 0 | 0 |

## Exercise 4

A recommender trained on clicks shows "Fun facts" videos to students in one region far more often than practice problems. Explain how this could happen without anyone intending it, and list three fixes.

## Exercise 5

Write explanations (one sentence each) for: (a) a review recommended because it is due, (b) a lesson assigned by the teacher, (c) remediation after three wrong answers on a skill. Then explain why the explanation should come from the score's features rather than from a separately generated story.

---

# Model Homework Answers

### Exercise 1

**Correct:** posterior = 0.5 × 0.95 ÷ (0.5 × 0.95 + 0.5 × 0.25) = 0.475 ÷ 0.6 = 0.7917. After learning: 0.7917 + 0.2083 × 0.2 = **0.833**.

**Wrong:** posterior = 0.5 × 0.05 ÷ (0.5 × 0.05 + 0.5 × 0.75) = 0.025 ÷ 0.4 = 0.0625. After learning: 0.0625 + 0.9375 × 0.2 = **0.250**.

---

### Exercise 2

| Review | Grade | Interval | EF after |
| ------ | ----: | -------: | -------: |
| 1 | 4 | 1 day | 2.5 + (0.1 − 1 × (0.08 + 0.02)) = **2.50** |
| 2 | 5 | 6 days | 2.50 + 0.1 = **2.60** |
| 3 | 5 | 6 × 2.60 = 15.6 → **16 days** | **2.70** |

---

### Exercise 3

* P = 0.35 + 0.16 + 0 + 0 = **0.51**
* Q = 0.30 + 0.18 + 0.2 + 0 = **0.68**
* R = 0.25 + 0.14 + 0 + 0.1 = **0.49**
* S = 0.15 + 0.18 + 0 + 0 = **0.33**

Ranked: Q, P, R, S. One per topic: Q (fractions), skip P (fractions), take **R** (decimals). Top 2: **Q and R**.

---

### Exercise 4

Possible cause: in that region, students used older devices or slower networks where practice problems loaded slowly or rendered poorly, or they were younger on average; they clicked short videos more, and the click-trained model learned "show this region fun videos". The feedback loop then reinforced it, because practice problems were rarely shown and so rarely clicked.

Fixes:

* Change the objective to learning gain (later quiz improvement), with clicks only as a guardrail.
* Add exploration and position-bias correction so practice items get fair exposure in training data.
* Add re-ranking rules (a minimum share of grade-level practice) and monitor recommendation mix and learning outcomes by region; fix any performance problems behind low engagement.

---

### Exercise 5

* (a) "Reviewing this now will help you remember it next week."
* (b) "Your teacher set this for Friday's class."
* (c) "You missed 3 questions on fractions today — this short lesson explains the tricky step."

Explanations derived from the actual top-contributing features are **faithful**: they describe why the system really chose the item, so they can be checked and corrected. A separately generated story may sound plausible but be untrue, which misleads students and hides bugs. An LLM may rephrase the reason, but only from the real features.

# Recommendation System

> **Volume 6 – EdTech**
>
> *"A good learning recommender doesn't ask what you'll click. It asks what you're ready to learn."*

---

## 1. Introduction

Ravi has just finished a quiz on **Graphs of Motion**. He got two of the five velocity–time graph questions wrong. It's 8:40 pm and he has about 20 minutes left before dinner.

The EduVerse home screen shows three suggestions:

1. **Review: reading v–t graphs** (7 min) — "Because you missed 2 graph questions today."
2. **Flashcards due: 6 cards** (4 min) — "Reviewing now helps you remember them next week."
3. **Next lesson: Equations of Motion** (12 min) — "Your teacher set this for Friday."

There's no cricket-physics video at the top, although students click those far more often. The system chose what was most likely to help him **learn**, and it said why.

That's an **educational recommendation system**: software that picks the next most useful learning activity for each student, using what the system knows about the course, the student's current knowledge and how memory works. It shares machinery with product and media recommenders — candidates, ranking, feedback — but optimises for a different goal, under stricter rules, because many users are children.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    R["Ravi finishes a quiz<br/>struggled with graphs"] --> E["recommendation<br/>service"]
    E --> A["review: v–t graphs<br/>because of 2 wrong answers"]
    E --> B["next: Equations of motion<br/>prerequisites met"]
    E --> C["flashcards due: 6"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe the candidate → filter → rank → re-rank → explain pipeline.
* Estimate per-skill mastery with Bayesian Knowledge Tracing.
* Schedule reviews with spaced repetition (SM-2).
* Design ranking features that measure learning value.
* Handle cold start, diversity and feedback loops.
* Apply guardrails for minors: learning-first objectives, explanations, overrides and data limits.

---

## 2. Why Were Learning Recommenders Invented?

### One Pace for Thirty Students

A classroom moves at one pace. Some students are bored, others lost. Educational research has long shown that one-to-one tutoring, which adapts to each student, produces large learning gains compared with conventional classes — Benjamin Bloom called this the "2 sigma problem" in 1984: how to get tutoring-like results at classroom cost.

### Intelligent Tutoring Systems

From the 1970s to the 1990s, researchers built **intelligent tutoring systems** that modelled what a student knew and chose the next problem. **Bayesian Knowledge Tracing** (Corbett and Anderson, 1994) gave a simple, explainable way to estimate whether a student had mastered a skill from their sequence of right and wrong answers.

### Spaced Repetition

Hermann Ebbinghaus's experiments in the 1880s described the **forgetting curve**: memory fades quickly, then more slowly, and reviews slow the fading. Flashcard systems like the Leitner box and the SM-2 algorithm (Piotr Woźniak, late 1980s) turned this into review schedules.

### Media Recommenders Arrived Later

E-commerce and streaming popularised collaborative filtering ("students like you also watched…") and large-scale ranking. Those techniques help with discovery, but optimising for clicks or watch time can work against learning.

### Why Earlier Approaches Failed

* **Fixed sequences** — everyone gets the same next lesson, regardless of gaps.
* **Popularity ranking** — entertaining content beats what students need.
* **Black boxes** — teachers and parents couldn't see or correct why something was suggested.
* **No memory model** — students "finished" topics and forgot them before the exam.

---

## 3. Problem Statement

> **How do we choose, for each student and moment, the learning activity most likely to improve their understanding, explain the choice, and avoid harmful incentives?**

### EduVerse

* Course graphs with prerequisites ([LMS](../lms/README.md)).
* Quiz results per skill ([Quiz Engine](../quiz-engine/README.md)), video coverage ([Video Learning](../video-learning/README.md)).
* Teacher assignments and syllabus deadlines.
* Students aged 10 to adult, on small screens, with limited time.

### PayFlow

* Choosing which payment method to show first at checkout is also a recommendation, with its own guardrails: no steering users to costlier options.

### Engineering Challenge

| Requirement | Why it is hard |
| ----------- | -------------- |
| Learning-first objective | Learning gains are slow to measure; clicks are instant |
| Knowledge estimation | Answers are noisy: guesses and slips |
| Memory | What was mastered last month may be forgotten |
| Cold start | New students and new content have no history |
| Explainability | Teachers, parents and students must understand suggestions |
| Fairness | Recommendations must not lower expectations for some groups |
| Children's data | Strict limits on profiling and use |

Engineers must decide:

* What does the recommender optimise?
* How is "what the student knows" represented and updated?
* How much runs on the device versus the server?
* Who can override the recommender, and how?

---

## 4. Internal Working

### The Pipeline

<!-- diagram: diagrams/02-pipeline.mmd -->
```mermaid
flowchart TB
    C["candidate generation<br/>hundreds of items"] --> F["filter<br/>locked, done, not allowed"]
    F --> R["rank<br/>score each candidate"]
    R --> RR["re-rank<br/>diversity · guardrails"]
    RR --> X["explain<br/>'because…'"]
    X --> U["top 3 to the app"]
```

| Stage | Purpose | Typical size |
| ----- | ------- | -----------: |
| Candidate generation | Gather possibly useful items cheaply | Hundreds |
| Filtering | Remove items that are locked, completed, not allowed or out of syllabus | Tens to hundreds |
| Ranking | Score each candidate on learning value | Tens |
| Re-ranking | Enforce diversity, guardrails and teacher priorities | 3–10 |
| Explanation | Attach a human-readable reason | 3–10 |

Splitting the work keeps expensive scoring on a small set, the same pattern used by large-scale recommenders.

### Candidate Sources

<!-- diagram: diagrams/03-candidate-sources.mmd -->
```mermaid
flowchart TB
    S["candidates"] --> P["prerequisite graph<br/>newly unlocked lessons"]
    S --> W["weak skills<br/>low mastery"]
    S --> D["spaced review<br/>items due today"]
    S --> M["similar content<br/>embeddings"]
    P ~~~ W
    D ~~~ M
```

* **Course graph** — lessons whose prerequisites are now complete ([Topological Sort](../../03-algorithms/09-topological-sort/README.md)).
* **Weak skills** — remediation content for skills with low mastery.
* **Spaced review** — flashcards and mini-quizzes due today.
* **Similar content** — items close in embedding space to what the student is studying ([Embeddings](../../07-ai/embeddings/README.md)).
* **Teacher assignments** — always candidates, usually pinned.

### The Knowledge State

The recommender keeps a **mastery estimate per skill** — a number from 0 to 1 — rather than a single "level".

<!-- diagram: diagrams/04-knowledge-state.mmd -->
```mermaid
flowchart TB
    K["Ravi's knowledge state"] --> A["speed and velocity<br/>0.92"]
    K --> B["v–t graphs<br/>0.15"]
    K --> C["equations of motion<br/>0.40"]
    A ~~~ B
    B --> W["weakest prerequisite<br/>→ remediation first"]
```

### Bayesian Knowledge Tracing (BKT)

BKT treats mastery of a skill as hidden: the student either knows it or not, and we only see answers. It uses four parameters per skill:

| Parameter | Meaning | Illustrative value |
| --------- | ------- | -----------------: |
| P(L₀) | Probability the student already knows the skill | 0.30 |
| T | Probability of learning it after each practice opportunity | 0.10 |
| G | Probability of guessing correctly without knowing | 0.20 |
| S | Probability of slipping (wrong despite knowing) | 0.10 |

After each answer, Bayes' rule updates the belief, then the learning chance is applied:

```text
correct:  P(L | correct) = P(L)(1 − S) / [ P(L)(1 − S) + (1 − P(L)) G ]
wrong:    P(L | wrong)   = P(L) S       / [ P(L) S       + (1 − P(L)) (1 − G) ]
then:     P(L next)      = P(L | answer) + (1 − P(L | answer)) T
```

<!-- diagram: diagrams/05-bkt-update.mmd -->
```mermaid
flowchart TB
    P["prior P of mastery"] --> A{"answer"}
    A -->|"correct"| C["posterior: mastered and<br/>didn't slip, or guessed"]
    A -->|"wrong"| W["posterior: mastered but<br/>slipped, or didn't know"]
    C --> L["apply learning<br/>chance T"]
    W --> L
    L --> N["new P of mastery"]
```

A skill counts as **mastered** when P(L) passes a threshold, commonly 0.95.

> **Simplified model:** BKT assumes knowledge is all-or-nothing and that students never forget. Richer models (performance factors analysis, deep knowledge tracing) add more signals, but BKT remains popular because each number is explainable to a teacher.

### Memory and Spaced Repetition

Mastery fades. Reviews scheduled at growing intervals keep it:

<!-- diagram: diagrams/07-forgetting-curve.mmd -->
```mermaid
flowchart TB
    L["learned on day 0"] --> F1["recall fades"]
    F1 --> R1["review on day 1"]
    R1 --> F2["fades more slowly"]
    F2 --> R2["review on day 7"]
    R2 --> F3["fades slower still"]
    F3 --> R3["review on day 23"]
```

**SM-2** keeps, per card, an **ease factor** (EF, starting at 2.5), a repetition count and an interval. After each review, the student (or the app, from correctness and speed) grades recall quality from 0 to 5:

* Quality < 3 → forgotten: restart the interval sequence (1 day, then 6), EF unchanged.
* Otherwise: interval = 1 day, then 6 days, then previous interval × EF.
* EF' = EF + (0.1 − (5 − q)(0.08 + (5 − q) × 0.02)), never below 1.3.

<!-- diagram: diagrams/08-sm2-intervals.mmd -->
```mermaid
flowchart TB
    Q1["quality 5 · interval 1 day<br/>ease 2.6"] --> Q2["quality 4 · 6 days<br/>ease 2.6"]
    Q2 --> Q3["quality 3 · 16 days<br/>ease 2.46"]
    Q3 --> Q4["quality 2 · forgot<br/>reset to 1 day"]
    Q4 --> Q5["quality 5 · 1 day<br/>ease 2.56"]
```

### Ranking

Each filtered candidate gets a score from features that describe **learning value**:

<!-- diagram: diagrams/09-ranking-features.mmd -->
```mermaid
flowchart TB
    C["candidate"] --> G["learning gain<br/>low mastery"]
    C --> Z["difficulty fit<br/>near level"]
    C --> D["due for<br/>review"]
    G ~~~ T["teacher<br/>priority"]
    Z ~~~ N["novelty"]
    D ~~~ S["weighted score"]
    C --> T
    C --> N
```

| Feature | What it captures |
| ------- | ---------------- |
| Learning gain | Room to improve: 1 − mastery of the item's skill, weighted by its importance |
| Difficulty fit | How close the item's difficulty is to the student's level (not too easy, not too hard) |
| Due | 1 if a review is due today |
| Teacher priority | Assigned or on this week's syllabus |
| Novelty | Not shown recently (avoids repeating the same suggestion) |

A simple, explainable start is a weighted sum; a learned model (for example gradient-boosted trees) can replace it once there's enough outcome data — but explanations still come from the top contributing features.

### Re-Ranking and Explanation

Re-ranking applies rules a score shouldn't decide alone: at most two items from the same topic, teacher-assigned work pinned, nothing beyond the study-time limit the parent or school set. Each surviving item carries the reason that contributed most to its score: "Because you missed 2 graph questions today".

---

## 5. Recommendation Data Representation

| Table | Key columns |
| ----- | ----------- |
| `skill` | `id`, `name`, `prereq_skill_ids`, `bkt_params` (L0, T, G, S) |
| `item_skill` | `item_id`, `skill_id`, `weight` |
| `mastery` | `student_id`, `skill_id`, `p_mastery`, `updated_at` |
| `review_card` | `student_id`, `card_id`, `ease`, `reps`, `interval_days`, `due_date` |
| `recommendation_log` | `request_id`, `student_id`, `items_json`, `scores_json`, `reasons_json`, `model_version`, `at` |
| `feedback` | `request_id`, `item_id`, `action` (opened, completed, dismissed, not now) |

**The mastery table is small and explainable**: one number per student per skill. A course with 200 skills and a million students is 200 million rows — large, but each row is tiny, and it's only updated when a student answers.

**Recommendation logs** record what was shown, with what scores and why. They make it possible to debug "why did the app suggest this?", evaluate new models offline, and audit fairness.

> **Runtime caveat:** On the device, the mastery map for one course (a few hundred skills) is a few kilobytes — small enough to keep in memory for on-device re-ranking and offline suggestions. Use primitive arrays or a `Map<String, Double>`; on the JVM and Dart VM each boxed `Double` costs an object, which only matters at much larger scales.

---

## 6. Step-by-Step Execution

### Part A — Updating Mastery

Ravi's skill **v–t graphs** starts at the prior P(L₀) = 0.30, with T = 0.1, G = 0.2, S = 0.1.

**Step 1: Wrong answer.** P(L | wrong) = 0.30 × 0.1 ÷ (0.30 × 0.1 + 0.70 × 0.8) = 0.03 ÷ 0.59 ≈ 0.0508. Apply learning: 0.0508 + 0.9492 × 0.1 ≈ **0.1458**.

**Step 2: Correct answer.** P(L | correct) = 0.1458 × 0.9 ÷ (0.1458 × 0.9 + 0.8542 × 0.2) ≈ 0.1312 ÷ 0.3021 ≈ 0.4343. Apply learning → **0.4909**.

**Step 3: Correct answer.** Posterior ≈ 0.8127; after learning → **0.8314**.

**Step 4: Correct answer.** Posterior ≈ 0.9569; after learning → **0.9612**. Above 0.95 → **mastered**.

<!-- diagram: diagrams/06-bkt-walkthrough.mmd -->
```mermaid
flowchart TB
    S["start 0.30"] --> A["wrong → 0.15"]
    A --> B["correct → 0.49"]
    B --> C["correct → 0.83"]
    C --> D["correct → 0.96<br/>mastered"]
```

Notice how much one wrong answer lowers the estimate early on, and how a correct answer after a low estimate is partly attributed to guessing.

### Part B — Ranking Tonight's Suggestions

Before Part A's last three answers, at 8:40 pm Ravi's v–t graph mastery is 0.15. Four candidates survive filtering. Score = 0.5 × gain + 0.2 × fit + 0.2 × due + 0.1 × teacher (illustrative weights).

| Candidate | Gain | Fit | Due | Teacher | Score |
| --------- | ---: | --: | --: | ------: | ----: |
| A — Review v–t graphs | 0.85 | 0.9 | 0 | 1 | **0.705** |
| B — 6 flashcards due | 0.3 | 1.0 | 1 | 0 | **0.550** |
| D — Equations of motion | 0.6 | 0.5 | 0 | 1 | **0.500** |
| C — Physics of cricket video | 0.2 | 0.6 | 0 | 0 | **0.220** |

**Step 5: Rank.** A, B, D, C.

**Step 6: Re-rank.** A and D are both "motion" topics — within the limit of two per topic. D is teacher-assigned, so it stays in the top three. C drops out.

**Step 7: Explain.** A: largest contribution is gain → "Because you missed 2 graph questions today". B: due → "Reviewing now helps you remember". D: teacher → "Your teacher set this for Friday".

**Step 8: Learn from outcomes.** Ravi completes A, then answers three graph questions correctly. Mastery rises to 0.96. Tomorrow, D's difficulty fit improves (its prerequisite is now mastered) and it moves to the top.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| BKT update | O(1) | A few multiplications per answer |
| SM-2 update | O(1) | Constant arithmetic per review |
| Due reviews today | O(log r + d) | Index on `due_date`; d due cards among r |
| Candidate generation | O(c) | Union of sources; graph neighbours of the current lesson |
| Ranking | O(c · f) | f features for each of c candidates |
| Top-k selection | O(c log k) | A heap of size k ([Heap](../../02-data-structures/13-heap/README.md)) |
| Embedding similarity (brute force) | O(n · dim) | Compare with n items; approximate nearest-neighbour indexes make it sub-linear |

**Why candidate generation comes first:** scoring every item in a 10,000-item catalogue with a rich model for every request is wasteful. Cheap sources produce a few hundred plausible items; the expensive ranker only sees those.

**Best case:** a student with one teacher-assigned item and no due reviews — the pipeline returns almost immediately.

**Worst case:** a broad catalogue with many similar items requires an approximate nearest-neighbour index for the similarity source; see [Vector DB](../../07-ai/vector-db/README.md).

---

## 8. Space Complexity

| Data | Grows with | Note |
| ---- | ---------- | ---- |
| Mastery | Students × skills touched | One small row each |
| Review cards | Students × cards | Three numbers and a date |
| Item embeddings | Items × dimensions | For example 10,000 items × 384 floats × 4 bytes ≈ 15 MB (illustrative) |
| Recommendation logs | Requests | Largest; sample or expire raw logs after evaluation windows |
| On-device state | One student's mastery and cards | Kilobytes |

Logs need deliberate retention: enough to evaluate and audit models (for example a few months, illustrative), aggregated after that, and never sold or used for advertising.

---

## 9. Advantages and Risks

**Advantages of a learning-first recommender:**

* Students spend limited time on what helps most.
* Gaps are caught early through mastery estimates.
* Spaced review fights forgetting before exams.
* Explanations build trust with students, parents and teachers.
* Teacher priorities and overrides keep humans in charge.

**Risks:**

* **Engagement traps** — optimising clicks or time-in-app.

<!-- diagram: diagrams/10-feedback-loop.mmd -->
```mermaid
flowchart TB
    R["recommend what<br/>gets clicked"] --> E["easy, fun videos<br/>get clicks"]
    E --> D["more data says<br/>easy videos win"]
    D --> R
    D --> H["hard topics never<br/>recommended · learning stalls"]
```

* **Self-fulfilling low expectations** — a student labelled "weak" only gets easy content and never gets the chance to show more.
* **Bias** — models trained on historical data can reproduce gaps between groups.
* **Opaque suggestions** — teachers can't correct what they can't see.
* **Over-collection** — detailed behavioural profiles of children.
* **Sensitive inferences** — guessing health, family circumstances or other sensitive traits from behaviour.
* **Cold start** — poor first experience for new students.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Bayesian Knowledge Tracing for one skill:

```kotlin
/** BKT parameters for one skill. */
data class BktParams(val prior: Double, val learn: Double, val guess: Double, val slip: Double)

/**
 * Returns the mastery estimate after one answer: Bayes' rule on the evidence,
 * then the chance of learning from this practice opportunity.
 */
fun bktUpdate(pMastery: Double, correct: Boolean, p: BktParams): Double {
    val posterior = if (correct) {
        pMastery * (1 - p.slip) / (pMastery * (1 - p.slip) + (1 - pMastery) * p.guess)
    } else {
        pMastery * p.slip / (pMastery * p.slip + (1 - pMastery) * (1 - p.guess))
    }
    return posterior + (1 - posterior) * p.learn
}

fun main() {
    val vtGraphs = BktParams(prior = 0.30, learn = 0.10, guess = 0.20, slip = 0.10)
    var mastery = vtGraphs.prior
    for ((i, correct) in listOf(false, true, true, true).withIndex()) {
        mastery = bktUpdate(mastery, correct, vtGraphs)
        val label = if (mastery >= 0.95) "mastered" else "practising"
        println("answer ${i + 1} ${if (correct) "correct" else "wrong  "} → %.4f %s".format(mastery, label))
    }
}
```

Output:

```text
answer 1 wrong   → 0.1458 practising
answer 2 correct → 0.4909 practising
answer 3 correct → 0.8314 practising
answer 4 correct → 0.9612 mastered
```

What happens internally:

* Each update is a handful of floating-point operations — O(1) — so it can run on the device after every answer, giving instant feedback even offline.
* The guess parameter explains why the first correct answer only lifts mastery to about 0.49: a 20% guess rate means a correct answer from a student who doesn't know the skill is quite plausible.
* `withIndex()` destructures into index and value without manual counters.
* The server repeats the same update when answers sync, keeping the authoritative estimate; the device's value is a preview. The parameters themselves are fitted per skill from historical data.

---

## 11. Dart Example

SM-2 spaced-repetition scheduling for one flashcard:

```dart
class Card {
  Card({this.ease = 2.5, this.reps = 0, this.intervalDays = 0});
  double ease;
  int reps;
  int intervalDays;
}

/// Applies one review with recall quality [q] (0–5) using SM-2.
/// q < 3 restarts the interval sequence without changing the ease factor.
void review(Card c, int q) {
  if (q < 3) {
    c.reps = 0;
    c.intervalDays = 1;
    return;
  }
  c.reps += 1;
  c.intervalDays = switch (c.reps) {
    1 => 1,
    2 => 6,
    _ => (c.intervalDays * c.ease).round(),
  };
  final d = 5 - q;
  final newEase = c.ease + (0.1 - d * (0.08 + d * 0.02));
  c.ease = newEase < 1.3 ? 1.3 : newEase;
}

void main() {
  final card = Card();
  for (final q in [5, 4, 3, 2, 5]) {
    review(card, q);
    print('q=$q → next review in ${card.intervalDays} day(s), ease ${card.ease.toStringAsFixed(2)}');
  }
}
```

Output:

```text
q=5 → next review in 1 day(s), ease 2.60
q=4 → next review in 6 day(s), ease 2.60
q=3 → next review in 16 day(s), ease 2.46
q=2 → next review in 1 day(s), ease 2.46
q=5 → next review in 1 day(s), ease 2.56
```

* The third interval is 6 × 2.6 = 15.6 → 16 days, computed with the ease **before** this review's update — the order used by common SM-2 implementations.
* A quality-3 answer (correct but hard) lowers the ease to 2.46, so future intervals grow more slowly.
* Forgetting (q = 2) restarts the sequence at 1 day but keeps the ease, as in the original SM-2 description.
* The due date is `today + intervalDays` in the student's local calendar; storing it as a date (not an instant) avoids cards becoming "due" at odd hours across time zones.

---

## 12. Android Example

An "Up next" ViewModel that exposes suggestions with reasons and records each impression once:

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

data class Suggestion(
    val requestId: String,
    val itemId: String,
    val title: String,
    val minutes: Int,
    val reason: String,
)

interface RecommendationRepository {
    /** Server suggestions when online; on-device fallback from local mastery and due cards offline. */
    fun upNext(studentId: String): Flow<List<Suggestion>>
    suspend fun logFeedback(requestId: String, itemId: String, action: String)
}

class UpNextViewModel(private val repo: RecommendationRepository, studentId: String) : ViewModel() {
    val suggestions: StateFlow<List<Suggestion>> =
        repo.upNext(studentId).stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    private val impressed = mutableSetOf<Pair<String, String>>()

    /** Call when a card becomes visible; logs each (request, item) impression only once. */
    fun onShown(s: Suggestion) {
        if (impressed.add(s.requestId to s.itemId)) {
            viewModelScope.launch { repo.logFeedback(s.requestId, s.itemId, "shown") }
        }
    }

    fun onOpened(s: Suggestion) = viewModelScope.launch { repo.logFeedback(s.requestId, s.itemId, "opened") }

    fun onNotNow(s: Suggestion) = viewModelScope.launch { repo.logFeedback(s.requestId, s.itemId, "not_now") }
}
```

What happens internally:

* `stateIn` turns the repository `Flow` into a `StateFlow` that survives configuration changes; the UI collects it and recomposes when suggestions change.
* `impressed` deduplicates impressions in memory: Compose may re-show a card many times while scrolling, but the log should record "shown" once per request.
* Every feedback event carries the `requestId`, linking it to the exact scores and model version in `recommendation_log` — essential for offline evaluation and for answering "why was this shown?".
* `logFeedback` writes to a local outbox, so feedback given offline is kept and uploaded later.

---

## 13. Flutter Example

An "Up next" card that always shows the reason and lets the student say "Not now":

```dart
import 'package:flutter/material.dart';

class UpNextCard extends StatelessWidget {
  const UpNextCard({
    super.key,
    required this.title,
    required this.minutes,
    required this.reason,
    required this.onOpen,
    required this.onNotNow,
  });

  final String title;
  final int minutes;
  final String reason;
  final VoidCallback onOpen;
  final VoidCallback onNotNow;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Card(
      child: InkWell(
        onTap: onOpen,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: text.titleMedium),
              Text('$minutes min', style: text.bodySmall),
              const SizedBox(height: 6),
              Row(
                children: [
                  const Icon(Icons.lightbulb_outline, size: 16),
                  const SizedBox(width: 4),
                  Expanded(child: Text(reason, style: text.bodyMedium)),
                ],
              ),
              Align(
                alignment: Alignment.centerRight,
                child: TextButton(onPressed: onNotNow, child: const Text('Not now')),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
```

* The reason ("Because you missed 2 graph questions today") is part of the card, not hidden behind a menu — explanations are a core feature, not a debug tool.
* The estimated time helps students fit learning into the time they have, which is how real study decisions are made.
* **Not now** is softer than "dislike": it tells the system the timing was wrong without implying the content is bad, and it should only lower the item's priority temporarily.
* `InkWell` inside `Card` gives the standard ripple and a single large tap target, easier for younger students.

---

## 14. iOS Example

Finding related lessons on the device with Apple's NaturalLanguage sentence embeddings:

```swift
import NaturalLanguage

struct LessonSummary {
    let id: String
    let summary: String
}

/// Returns up to `k` lessons whose summaries are closest to `query`, computed fully on the device.
func relatedLessons(to query: String, in lessons: [LessonSummary], k: Int = 3) -> [(id: String, distance: Double)] {
    guard let embedding = NLEmbedding.sentenceEmbedding(for: .english) else { return [] }
    let scored = lessons.map { lesson in
        (id: lesson.id, distance: embedding.distance(between: query, and: lesson.summary, distanceType: .cosine))
    }
    return Array(scored.sorted { $0.distance < $1.distance }.prefix(k))
}

let lessons = [
    LessonSummary(id: "vt-graphs", summary: "Reading velocity-time graphs and finding acceleration from the slope"),
    LessonSummary(id: "eq-motion", summary: "Equations of motion for constant acceleration"),
    LessonSummary(id: "cricket", summary: "The physics of spin bowling in cricket"),
]
let related = relatedLessons(to: "How do I find acceleration from a graph?", in: lessons)
```

* `NLEmbedding.sentenceEmbedding(for:)` (iOS 14+) loads a built-in model that maps sentences to vectors; `distance(between:and:distanceType:)` compares them. Nothing leaves the device, which suits a child's free-text question.
* The method returns `nil` where the model isn't available for a language, so the app falls back to server-side similarity or tag matching.
* Brute-force comparison is O(n) embeddings per query — fine for a few hundred lessons in a downloaded course; larger catalogues need precomputed vectors and an index.
* `LessonSummary` is a struct and the function is pure, so it's easy to test and safe to call from a background task.

---

## 15. React Native Example

Batching impression and feedback events, flushed periodically and on unmount:

```tsx
import { useCallback, useEffect, useRef } from 'react';
import { AppState } from 'react-native';

type FeedbackEvent = { requestId: string; itemId: string; action: 'shown' | 'opened' | 'not_now'; at: number };

export function useRecommendationFeedback(send: (events: FeedbackEvent[]) => Promise<void>) {
  const buffer = useRef<FeedbackEvent[]>([]);
  const seenImpressions = useRef(new Set<string>());

  const flush = useCallback(() => {
    if (buffer.current.length === 0) return;
    const batch = buffer.current;
    buffer.current = [];
    send(batch).catch(() => { buffer.current = batch.concat(buffer.current); });   // retry next flush
  }, [send]);

  const record = useCallback((requestId: string, itemId: string, action: FeedbackEvent['action']) => {
    if (action === 'shown') {
      const key = `${requestId}:${itemId}`;
      if (seenImpressions.current.has(key)) return;   // one impression per request and item
      seenImpressions.current.add(key);
    }
    buffer.current.push({ requestId, itemId, action, at: Date.now() });
  }, []);

  useEffect(() => {
    const timer = setInterval(flush, 15_000);
    const sub = AppState.addEventListener('change', (s) => { if (s !== 'active') flush(); });
    return () => {
      clearInterval(timer);
      sub.remove();
      flush();
    };
  }, [flush]);

  return record;
}
```

What happens internally:

* Events accumulate in a `useRef` buffer in the JS heap without causing re-renders; a single network request carries the batch.
* The cleanup clears the timer, removes the `AppState` listener and flushes what's left, so leaving the screen neither leaks a timer nor loses events.
* Failed sends put the batch back at the front of the buffer; in production, `send` would write to persistent storage first so events survive the app being killed.
* `record` is stable (`useCallback` with no dependencies), so passing it to list items doesn't cause them to re-render.

---

## 16. FinTech Example

### Recommending a Payment Method

At checkout, PayFlow can order payment methods by how likely the user is to complete payment with each — for example UPI first for a user who always pays by UPI. That's a recommendation, and it needs guardrails like EduVerse's:

| Rule | Why |
| ---- | --- |
| Optimise successful, low-friction payment — not provider revenue | Steering users to options with higher fees for them is a dark pattern |
| Never preselect a costlier option without showing the cost | Users must see fees before choosing |
| Explain where useful ("Used last time") | Builds trust, like learning explanations |
| Respect regulation on default choices | Some markets restrict defaulting to particular methods |
| Exclude sensitive inferences | Don't infer financial distress to push credit products |
| Log what was shown and why | Audit and dispute resolution |

The engineering pattern — candidates (available methods), filters (amount limits, merchant support), ranking (success probability, user habit), re-ranking (rules) and explanations — is the same pipeline as this chapter's.

---

## 17. EdTech Example

| EduVerse surface | Recommender design |
| ---------------- | ------------------ |
| Home "Up next" | Top 3 from the full pipeline, with reasons and minutes |
| After a quiz | Remediation for the weakest skill in that quiz |
| Daily review | SM-2 cards due today, capped to a few minutes |
| Offline | On-device fallback from local mastery and due cards ([Offline Learning](../offline-learning/README.md)) |
| Teacher dashboard | Class-level skill gaps; teachers can pin or block items |
| New students | Syllabus priors and a short diagnostic |

**Cold start.** A new student has no answers yet. The system starts from the class syllabus and a short diagnostic quiz to set initial mastery priors per skill, then adapts as answers arrive.

<!-- diagram: diagrams/12-cold-start.mmd -->
```mermaid
flowchart TB
    N["new student"] --> S["school syllabus<br/>and class level"]
    N --> D["5-minute diagnostic<br/>quiz"]
    S --> P["initial mastery<br/>priors per skill"]
    D --> P
    P --> R["first recommendations"]
```

**Guardrails for minors.** Children's codes and laws in several jurisdictions (for example the UK Age Appropriate Design Code) push services towards high-privacy defaults and away from features that encourage compulsive use. EduVerse's recommender follows a learning-first set of rules:

<!-- diagram: diagrams/11-guardrails.mmd -->
```mermaid
flowchart TB
    G["guardrails"] --> A["optimise mastery,<br/>not time in app"]
    G --> B["no autoplay chains<br/>study-time limits"]
    G --> C["no ad profiling<br/>no sensitive inferences"]
    A ~~~ D["explain every<br/>suggestion"]
    B ~~~ E["teacher and parent<br/>can override"]
    G --> D
    G --> E
```

* The objective is predicted mastery gain, never time-in-app.
* No autoplay chains; daily study limits set by parents or schools are respected.
* No advertising profiles, no inferences about sensitive traits.
* Every suggestion has an explanation, and teachers and parents can override.
* Evaluate outcomes across groups so that no group systematically gets easier, lower-expectation content.

---

## 18. AI Example

* **Embeddings for similarity.** Lessons, questions and transcripts are embedded so the recommender can find "explanations like this one" or alternative explanations of the same idea ([Semantic Search](../../07-ai/semantic-search/README.md)).
* **LLM-written explanations, grounded.** A language model can turn the top features into a friendly sentence ("You've nailed speed — let's lock in graphs before Friday's lesson"), constrained to the actual reasons so it never invents a justification.
* **Generating practice where gaps exist.** When the weakest skill has few practice items, an LLM can draft new questions for teacher review, which then enter the bank and item analysis ([Quiz Engine](../quiz-engine/README.md)).
* **Learned rankers.** With enough logged outcomes, a model can predict mastery gain per candidate. Evaluate it offline on held-out students using learning outcomes (later quiz performance), not clicks, and check fairness before an A/B test.
* **The AI tutor as a candidate source.** When a student repeatedly struggles, the recommender can suggest a guided session with the [AI Tutor](../ai-tutor/README.md) — a different modality, not just more of the same videos.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Physics Wallah** | If designing practice recommendations for exam preparation, you would rank by predicted mastery gain on weak, high-weight topics rather than by popularity. |
| **Teachmint** | If designing recommendations inside a school platform, you would let teachers pin and block items and show the reason behind every suggestion. |
| **Google** | If designing on-device related-content suggestions for students, you would compute similarity locally from embeddings so children's queries stay on the device. |
| **PhonePe** | If designing payment method ordering, you would rank by the user's likelihood of completing payment and never preselect options with hidden costs. |
| **Juspay** | If designing a checkout SDK that orders payment options, you would log what was shown and why, to support audits and disputes. |
| **Cashfree** | If designing smart retries that suggest an alternative payment method after a failure, you would explain the suggestion and respect the user's choice. |

---

## 20. Architecture Insight

A Staff Engineer treats the **objective** as the most important design decision: the system becomes whatever it optimises.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Objective | Clicks / watch time — fast feedback | Mastery gain — slow but right |
| Model | Black-box ranker — accurate | Explainable features — trusted, debuggable |
| Location | Server only — consistent | On-device fallback — offline, private |
| Knowledge model | Single level per student | Per-skill mastery — targeted |
| Human control | Fully automatic | Teacher pins, blocks and overrides |
| Data | Rich behavioural profiles | Minimal, purpose-bound signals |

How experienced teams apply this:

* **Define success as learning outcomes** and measure it with later assessments.
* **Keep candidate generation cheap and ranking focused.**
* **Model knowledge per skill** with explainable methods first.
* **Schedule reviews** so mastery lasts until the exam.
* **Explain every suggestion** and let humans override.
* **Log decisions** for evaluation and fairness audits, with limited retention.

Experienced engineers ask:

> "If this recommender worked perfectly by its own metric, would students actually know more?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's growth team proposes training the home-screen recommender to maximise watch time, which is easy to measure daily. Early tests show short, entertaining science videos at the top and a 15% increase in watch time (illustrative). Teachers report that students are watching more but quiz scores haven't moved.

**Should the team:**

* **Option A** — Optimise watch time, adding a small boost for teacher-assigned content?
* **Option B** — Optimise predicted mastery gain (weak, important skills; due reviews; difficulty fit), keep teacher priorities, and judge success by improvement on later quizzes, with watch time only as a guardrail metric?

<!-- diagram: diagrams/13-objective-decision.mmd -->
```mermaid
flowchart TB
    Start["choose what the<br/>recommender optimises"] --> A
    Start --> B
    subgraph A["Option A — watch time"]
        A1["easy, fun videos<br/>rise to the top"] --> A2["engagement up,<br/>learning flat"]
    end
    subgraph B["Option B — mastery gain"]
        B1["weak prerequisites<br/>and due reviews first"] --> B2["measured by quiz<br/>improvement"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A measures what is easy, not what matters. Watch time rewards content that is pleasant and easy, so the feedback loop pushes students away from the hard topics they need. A small teacher boost doesn't change the incentive: the model still learns that entertainment wins. For children, maximising time in the app is also exactly what design codes and parents push against.

Option B aligns the system with the product's purpose. Mastery gain is slower to observe, so the team uses proxies that are tied to learning — BKT mastery changes, quiz improvements a week later, review retention — and runs experiments long enough to see them. Watch time still matters as a guardrail: if it collapses, suggestions may be too hard or poorly explained. Teachers keep control through pins and blocks, and every suggestion explains itself.

Production EdTech systems should choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* Learning recommenders choose the next most useful activity and explain why.
* The pipeline is candidate generation → filtering → ranking → re-ranking → explanation.
* Bayesian Knowledge Tracing updates per-skill mastery in O(1) per answer, accounting for guesses and slips.
* SM-2 schedules reviews at growing intervals using an ease factor.
* Ranking features measure learning value: gain, difficulty fit, due reviews, teacher priority, novelty.
* Optimising clicks or watch time creates feedback loops that stall learning; optimise mastery gain instead.
* Guardrails for minors: learning-first objectives, explanations, human overrides, minimal data and fairness checks.

**Next chapters:** [AI Tutor](../ai-tutor/README.md) · [Analytics](../../08-system-design/analytics/README.md) · [Embeddings](../../07-ai/embeddings/README.md)

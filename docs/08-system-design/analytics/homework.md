# Analytics — Homework

## Exercise 1

A checkout funnel has these unique-user counts: opened 20,000; method selected 16,000; submitted 12,800; OTP entered 11,520; completed 10,368. Compute each step's conversion rate and the overall conversion. Which step loses the most users?

## Exercise 2

An app has 1.5 million daily active users who generate 120 events each per day at about 400 bytes per event. Estimate events per day, average events per second, raw bytes per day, and upload requests per day with batches of 40.

## Exercise 3

An experiment shows control 4,800 submissions out of 8,000 starts and treatment 5,040 out of 8,000. Compute both rates and the z-statistic of a two-proportion test (pooled). Is the difference significant at the 5% level (|z| > 1.96)?

## Exercise 4

Group these events for user u5 into sessions using a 30-minute inactivity gap: 09:00, 09:10, 09:38, 10:15, 10:20, 13:00. How many sessions are there, and how long is each?

## Exercise 5

Review this event and list every problem: `{"event": "QuizDone", "user": "priya.s@gmail.com", "time": "10/3 9:15pm", "score": "8/10", "comment": "too hard, call me at 98765 43210", "duration": 412}`. Rewrite it correctly.

---

# Model Homework Answers

### Exercise 1

| Step | Users | Conversion from previous |
| ---- | ----: | -----------------------: |
| Opened | 20,000 | — |
| Method selected | 16,000 | 80% |
| Submitted | 12,800 | 80% |
| OTP entered | 11,520 | 90% |
| Completed | 10,368 | 90% |

Overall: 10,368 ÷ 20,000 = **51.84%**. The biggest losses are opened → method selected and method selected → submitted (4,000 and 3,200 users, 20% each).

---

### Exercise 2

* Events per day: 1,500,000 × 120 = **180 million**
* Average rate: 180,000,000 ÷ 86,400 ≈ **2,083 events/s**
* Raw size: 180,000,000 × 400 B = **72 GB/day**
* Upload requests: 180,000,000 ÷ 40 = **4.5 million/day** (~52 per second)

---

### Exercise 3

Control: 4,800 ÷ 8,000 = **60%**. Treatment: 5,040 ÷ 8,000 = **63%**.

Pooled p = 9,840 ÷ 16,000 = 0.615. Standard error = √(0.615 × 0.385 × (1/8,000 + 1/8,000)) ≈ √(0.236775 × 0.00025) ≈ 0.007694.

z = 0.03 ÷ 0.007694 ≈ **3.90**. Since |z| > 1.96, the difference is **significant** at the 5% level (p ≈ 0.0001).

---

### Exercise 4

| Event | Gap from previous | Session |
| ----- | ----------------- | ------- |
| 09:00 | — | 1 |
| 09:10 | 10 min | 1 |
| 09:38 | 28 min | 1 |
| 10:15 | 37 min → new | 2 |
| 10:20 | 5 min | 2 |
| 13:00 | 160 min → new | 3 |

**3 sessions**: 09:00–09:38 (38 min), 10:15–10:20 (5 min), and 13:00 (a single event, 0 min).

---

### Exercise 5

Problems:

* `event` name not from a plan and inconsistently cased (`QuizDone` vs `quiz_submitted`).
* `user` is an email — personal data used as an identifier.
* `time` is ambiguous, local, and unparseable reliably.
* `score` is a string mixing two numbers.
* `comment` is free text containing a phone number.
* `duration` has no unit.
* Missing: event ID, schema version, quiz ID, app version, platform, session ID.

```json
{
  "event_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "name": "quiz_submitted",
  "schema_version": 3,
  "user_id": "u-17",
  "session_id": "s-4f2",
  "event_time": "2026-03-10T15:45:00Z",
  "app_version": "5.2.0",
  "platform": "android",
  "properties": { "quiz_id": "q-77", "correct": 8, "question_count": 10, "duration_s": 412, "offline": false }
}
```

The comment is removed — feedback text belongs in a separate, consented support channel, not analytics.

# Quiz Engine — Homework

## Exercise 1

A test uses +4 / −1 / 0 for single-choice questions. A student answers 25 questions: 17 correct, 6 wrong, 2 unanswered. What is the score out of 100? If they had guessed the 2 unanswered questions with 4 options each, what is the expected change in score?

## Exercise 2

A student's phone clock is 3 minutes slow. The server starts the attempt at 14:00:00 server time with a 20-minute duration and a 30-second grace. (a) What countdown does the phone show at device time 13:59:10? (b) An answer leaves the phone at device time 14:17:40 and reaches the server 5 seconds later. Accepted? (c) Another arrives at server time 14:20:45. Accepted?

## Exercise 3

Trace Fisher–Yates on [A, B, C, D] with this random stream: 7, 2, 9 (use `j = r % (i + 1)` for i = 3, 2, 1). What is the final order?

## Exercise 4

For a multi-select question with key {A, C, D} and the scheme "exact +4; otherwise +1 per correct pick if no wrong pick; −1 if any wrong pick", score these answers: {A, C, D}, {A, D}, {C}, {A, B}, {} (unanswered).

## Exercise 5

Ten students took a test. Q7 was answered correctly by students ranked 1, 2, 4, 6, 7 and 9 (rank 1 = highest total). Compute Q7's difficulty, and its discrimination using the top 5 and bottom 5. Then do the same for Q8, answered correctly by ranks 3, 6, 8, 9 and 10. Which question needs review, and why?

---

# Model Homework Answers

### Exercise 1

Score = 17 × 4 − 6 × 1 + 2 × 0 = 68 − 6 = **62 / 100**.

A random guess with 4 options: expected value = ¼ × 4 + ¾ × (−1) = 1 − 0.75 = **+0.25** per question, so +0.5 expected for two guesses. Negative marking with −1 still slightly rewards pure guessing here; eliminating even one option makes guessing clearly worthwhile (⅓ × 4 − ⅔ × 1 = +0.67).

---

### Exercise 2

Offset = server − device = +3 minutes. Deadline = 14:20:00.

* (a) Device 13:59:10 → server 14:02:10 → **17:50** remaining.
* (b) Sent at device 14:17:40 = server 14:20:40, arrives 14:20:45. Deadline + grace = 14:20:30 → **rejected**. (The student's countdown would have reached zero at device 14:17:00 and auto-submitted.)
* (c) Server 14:20:45 > 14:20:30 → **rejected**.

---

### Exercise 3

* i = 3: j = 7 % 4 = 3 → swap index 3 with itself → [A, B, C, D].
* i = 2: j = 2 % 3 = 2 → swap with itself → [A, B, C, D].
* i = 1: j = 9 % 2 = 1 → swap with itself → [A, B, C, D].

Final order: **[A, B, C, D]** — the identity permutation is a valid shuffle outcome (probability 1/24). A different stream such as 5, 0, 0 gives: i = 3, j = 1 → [A, D, C, B]; i = 2, j = 0 → [C, D, A, B]; i = 1, j = 0 → [D, C, A, B].

---

### Exercise 4

| Answer | Wrong picks? | Score |
| ------ | ------------ | ----: |
| {A, C, D} | No, exact | **+4** |
| {A, D} | No | **+2** |
| {C} | No | **+1** |
| {A, B} | Yes (B) | **−1** |
| {} | Unanswered | **0** |

---

### Exercise 5

**Q7:** correct by 6 of 10 → difficulty p = **0.6**. Top 5 (ranks 1–5): ranks 1, 2, 4 → 3/5 = 0.6. Bottom 5 (ranks 6–10): ranks 6, 7, 9 → 3/5 = 0.6. Discrimination D = 0.6 − 0.6 = **0.0**.

**Q8:** correct by 5 of 10 → p = **0.5**. Top 5: rank 3 → 1/5 = 0.2. Bottom 5: ranks 6, 8, 9, 10 → 4/5 = 0.8. D = 0.2 − 0.8 = **−0.6**.

Both need attention, but **Q8 most urgently**: negative discrimination means stronger students did worse, which usually signals a wrong key or an ambiguous question. Q7 doesn't separate strong and weak students at all and should be reviewed or rewritten.

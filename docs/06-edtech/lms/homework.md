# Learning Management System — Homework

## Exercise 1

A module has lessons A, B, C, D, E with prerequisites: B ← A, C ← A, D ← B and C, E ← D. A student has completed A and C only. List every lesson's state (complete, available or locked) and give a valid topological order.

## Exercise 2

A course has 4 items: video 10 min (done), reading 4 min (done), quiz 6 min (not done), assignment 20 min (not done). Compute progress by item count and by minutes. Which would you show to a student, and why?

## Exercise 3

The progress service receives these events for one item, in this order: `complete (e7)`, `in_progress (e5)`, `complete (e7)`, `score 0.8 (e9)`, `score 0.6 (e10)`. What is the final state and best score with a monotonic, deduplicated fold? What would a naive "last event wins" store show?

## Exercise 4

Asha has grants: teacher on section 10-A, parent on student Ravi (section 8-B). For each request, say allowed or denied: (a) view 10-A's quiz results, (b) view Ravi's progress, (c) view progress of Ravi's classmate Meera, (d) grade an assignment in 10-B.

## Exercise 5

A teacher publishes version 4 of a course. Version 3 items: i1, i2, i3, i4. Version 4 items: i1, i2, i5, i4, i6 (i3 was replaced by i5, i6 is new). A student on version 3 completed i1, i2, i3. After migrating to version 4, what is their progress by item count, and what should the app tell them?

---

# Model Homework Answers

### Exercise 1

Topological order: A, B, C, D, E (A, C, B, D, E is also valid).

| Lesson | Prerequisites | State |
| ------ | ------------- | ----- |
| A | — | complete |
| B | A (complete) | available |
| C | A (complete) | complete |
| D | B (not complete), C | locked |
| E | D (not complete) | locked |

---

### Exercise 2

* By count: 2 of 4 = **50%**.
* By minutes: (10 + 4) / (10 + 4 + 6 + 20) = 14 / 40 = **35%**.

Minutes are a better estimate of remaining effort, because the long assignment is still ahead. Either is defensible if used consistently; showing "35% · about 26 minutes left" is clearer than a bare number.

---

### Exercise 3

Monotonic, deduplicated fold:

* `e7 complete` → state complete.
* `e5 in_progress` → ignored (state can't move backwards).
* `e7` again → duplicate, ignored.
* `e9 score 0.8` → best score 0.8.
* `e10 score 0.6` → best stays 0.8.

Final: **complete, best score 0.8**. A naive last-event-wins store would show the score as 0.6, and if it stored state from the last state event it would have shown **in progress** after `e5`.

---

### Exercise 4

* (a) **Allowed** — teacher grant on 10-A.
* (b) **Allowed** — parent grant scoped to Ravi.
* (c) **Denied** — the parent grant is scoped to Ravi, not to his section.
* (d) **Denied** — no grant on 10-B.

---

### Exercise 5

Carried over by ID: i1 and i2 are complete. i3 doesn't exist in version 4, i5 and i6 are new. Progress = 2 of 5 = **40%** (it was 3 of 4 = 75%).

The app should explain the change instead of silently dropping the number: "This course was updated. Your progress on 2 lessons carried over. 'Lesson 3' was replaced with a new version, and 1 new lesson was added." Many teams also record the old completion of i3 in history, and teachers can mark i5 as equivalent to i3 if the content barely changed.

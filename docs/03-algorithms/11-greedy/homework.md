# Greedy — Homework

## Exercise 1

Seven students request one-on-one tutoring with the same teacher:

| Student | Time |
| ------- | ---- |
| Asha | 8:00–9:00 |
| Ben | 8:30–9:30 |
| Chen | 9:00–10:00 |
| Dev | 9:30–11:00 |
| Esha | 10:00–10:30 |
| Farah | 10:30–12:00 |
| Gita | 11:00–11:30 |

Using earliest finish first (touching sessions are allowed), which sessions are accepted? Show each decision. How many rooms (teachers) would be needed to accept every request?

## Exercise 2

Give a small counterexample showing that each of these greedy rules can schedule fewer non-overlapping sessions than possible: (a) earliest start first, (b) shortest session first.

## Exercise 3

Explain, using an exchange argument, why "smallest lesson first" downloads the maximum **number** of lessons into a fixed amount of storage. Then explain why it doesn't maximize total **priority**.

## Exercise 4

A loyalty program uses point vouchers of 1, 7 and 10 points. (a) Does largest-first give the fewest vouchers for 14 points? (b) Find all amounts up to 30 where largest-first isn't optimal. (c) How would you check a coin system before shipping a "fewest vouchers" feature?

## Exercise 5

After coming back online, EduVerse must run four uploads one at a time:

| Job | Duration (s) | Deadline (s from now) |
| --- | -----------: | --------------------: |
| Notes upload | 30 | 40 |
| Video upload | 90 | 100 |
| Quiz sync | 20 | 30 |
| Photo upload | 60 | 120 |

Compute the maximum lateness for (a) earliest deadline first, (b) shortest job first, and (c) the order listed. Which order minimizes the maximum lateness?

---

# Model Homework Answers

### Exercise 1

Sorted by end time: Asha (9:00), Ben (9:30), Chen (10:00), Esha (10:30), Dev (11:00), Gita (11:30), Farah (12:00).

| Session | Time | Free from | Decision |
| ------- | ---- | --------- | -------- |
| Asha | 8:00–9:00 | — | accept |
| Ben | 8:30–9:30 | 9:00 | reject |
| Chen | 9:00–10:00 | 9:00 | accept |
| Esha | 10:00–10:30 | 10:00 | accept |
| Dev | 9:30–11:00 | 10:30 | reject |
| Gita | 11:00–11:30 | 10:30 | accept |
| Farah | 10:30–12:00 | 11:30 | reject |

Accepted: **Asha, Chen, Esha, Gita: 4 sessions**, which an exhaustive check confirms is the maximum.

To accept every request, count the maximum number of overlapping sessions with a sweep (+1 at each start, −1 at each end, ends before starts at the same time): the peak is **2** (first reached at 8:30, when Asha and Ben overlap). So **2 teachers** suffice.

---

### Exercise 2

**(a) Earliest start:** sessions [0, 10], [1, 2], [3, 4]. Earliest start picks [0, 10], which blocks both others: **1 session**. Optimal: [1, 2] and [3, 4]: **2 sessions**.

**(b) Shortest first:** sessions [0, 5], [4, 6], [5, 10]. The shortest is [4, 6] (length 2); it overlaps both others: **1 session**. Optimal: [0, 5] and [5, 10] (touching is allowed): **2 sessions**.

In the chapter's test on 2,000 random instances, these rules failed 375 and 48 times respectively, while earliest finish never failed.

---

### Exercise 3

**Count.** Let S be any set of lessons that fits, with k lessons, and let G be the k smallest lessons overall. Exchange each lesson in S that isn't among the k smallest for one of the smallest that isn't in S: each swap replaces a lesson with one that's no larger, so the total size never increases and the set still fits. After all swaps, S has become G. So the k smallest lessons fit whenever any k lessons fit, and greedy (taking smallest first until the next doesn't fit) finds the largest such k.

**Priority.** The exchange breaks down because swapping a big lesson for a small one can **lower** total priority. In the chapter's example, smallest first gets 5 lessons but only 58 priority points; even "priority per MB first" gets 86, while Algebra I + Algebra II gets 90. Maximizing total value under a size limit with whole items is the 0/1 knapsack problem, which needs dynamic programming.

---

### Exercise 4

**(a)** Largest-first for 14: 10 + 1 + 1 + 1 + 1 = **5 vouchers**. Optimal: 7 + 7 = **2 vouchers**. No.

**(b)** Comparing greedy with an exact DP for every amount 0–30, greedy is suboptimal for **14, 15, 16, 24, 25, 26**. (For example, 15 = 7 + 7 + 1 uses 3, while greedy uses 10 + 1 × 5 = 6.)

**(c)** Compute the exact minimum with dynamic programming for every amount up to a safe limit and compare it with greedy, exactly as the chapter's Dart example does for rupees. (For the related check of whether a system is canonical, it's known that if greedy fails at all, it fails at some amount below the sum of the two largest denominations, so the check is cheap.) For {1, 7, 10}, the check fails, so the feature must use DP, which for amounts up to a few thousand points is instant.

---

### Exercise 5

| Order | Finish times (deadline) | Lateness per job | Maximum lateness |
| ----- | ----------------------- | ---------------- | ---------------: |
| **(a) EDF:** Quiz, Notes, Video, Photo | 20 (30), 50 (40), 140 (100), 200 (120) | 0, 10, 40, 80 | **80 s** |
| **(b) Shortest first:** Quiz, Notes, Photo, Video | 20 (30), 50 (40), 110 (120), 200 (100) | 0, 10, 0, 100 | 100 s |
| **(c) Listed:** Notes, Video, Quiz, Photo | 30 (40), 120 (100), 140 (30), 200 (120) | 0, 20, 110, 80 | 110 s |

**Earliest deadline first** gives the smallest maximum lateness, 80 s, and checking all 24 orders confirms no order does better. Lateness is unavoidable here (the jobs take 200 s in total and the latest deadline is 120 s), but EDF spreads it as evenly as possible. The proof is an exchange argument: if two adjacent jobs are out of deadline order, swapping them never increases the maximum lateness.

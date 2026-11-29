# Sliding Window — Homework

## Exercise 1

A student's daily study minutes are `[30, 45, 0, 60, 20, 15, 50, 40, 35]`. Using a fixed window of 3 days, find the 3-day total for every window and the best 3-day stretch. Count the additions and subtractions you used, and compare with recomputing each window.

## Exercise 2

PayFlow wants the **longest run** of consecutive payments whose total stays **at most ₹1,000**. Payments: `[200, 500, 100, 900, 300, 400, 100]`. Solve it with a variable window, and show `left`, `right` and the sum after each step.

## Exercise 3

A sliding log limiter allows **3 attempts in any 10 seconds**. An attempt exactly 10 seconds old has left the window. Attempts arrive at t = 0, 2, 4, 9, 10, 11, 14, 15 seconds. Which are allowed? Show the stored timestamps after each one.

## Exercise 4

A developer uses the "shortest window with sum ≥ k" algorithm on PayFlow balance changes, which include refunds (negative values): `[84, −37, 32, 40, 95]` with k = 167. What does the algorithm return, what's the correct answer, and why does it fail?

## Exercise 5

Find the maximum latency in every window of 3 samples for `[120, 80, 300, 90, 60, 250, 70, 40]` using a monotonic deque. Show the deque's values after each step, and explain why the total work is O(n).

---

# Model Homework Answers

### Exercise 1

Start with the first window: 30 + 45 + 0 = **75** (2 additions). Then for each step, add the new day and subtract the day that left:

| Window (days) | Update | Total |
| ------------- | ------ | ----: |
| 1–3 | 30 + 45 + 0 | 75 |
| 2–4 | + 60 − 30 | 105 |
| 3–5 | + 20 − 45 | 80 |
| 4–6 | + 15 − 0 | 95 |
| 5–7 | + 50 − 60 | 85 |
| 6–8 | + 40 − 20 | 105 |
| 7–9 | + 35 − 15 | **125** |

The best stretch is **days 7–9 (125 minutes)**.

Work: 2 additions for the first window, then 6 windows × 2 operations = **14 operations**. Recomputing each of the 7 windows costs 2 additions each = 14 as well. With k = 3, sliding saves nothing; the savings grow with k. With k = 7 over a year, it's 723 operations versus 2,513, and with k = 1,000 the measured speed-up was about 500×.

---

### Exercise 2

All amounts are positive, so shrinking always reduces the sum. Grow `right`; while the sum exceeds ₹1,000, shrink `left`; then record the length.

| right | Add | Shrink | left | Sum | Length |
| ----: | --: | ------ | ---: | --: | -----: |
| 0 | 200 | — | 0 | 200 | 1 |
| 1 | 500 | — | 0 | 700 | 2 |
| 2 | 100 | — | 0 | 800 | **3** |
| 3 | 900 | sum 1,700 → remove 200, 500 | 2 | 1,000 | 2 |
| 4 | 300 | sum 1,300 → remove 100, 900 | 4 | 300 | 1 |
| 5 | 400 | — | 4 | 700 | 2 |
| 6 | 100 | — | 4 | 800 | 3 |

The longest run has length **3**: indexes 0–2 (₹800) and, tied, indexes 4–6 (₹800). Each index entered once and left at most once: O(n).

---

### Exercise 3

Before each attempt, drop timestamps `≤ t − 10`.

| t | Dropped | Stored before | Decision | Stored after |
| -: | ------- | ------------- | -------- | ------------ |
| 0 | — | [] | allow | [0] |
| 2 | — | [0] | allow | [0, 2] |
| 4 | — | [0, 2] | allow | [0, 2, 4] |
| 9 | — | [0, 2, 4] | **block** | [0, 2, 4] |
| 10 | 0 | [2, 4] | allow | [2, 4, 10] |
| 11 | — | [2, 4, 10] | **block** | [2, 4, 10] |
| 14 | 2, 4 | [10] | allow | [10, 14] |
| 15 | — | [10, 14] | allow | [10, 14, 15] |

Allowed: **0, 2, 4, 10, 14, 15**. Blocked: **9, 11**. Notice that the blocked attempts aren't stored; storing them would let a user who keeps tapping stay blocked forever. Whether an attempt exactly T old is inside or outside the window is a choice; here it's outside (`≤ t − 10` is dropped), and a unit test should pin it down.

---

### Exercise 4

The algorithm adds 84, −37, 32, 40 (sum 119) and then 95 (sum 214 ≥ 167): length 5. It shrinks by removing 84, leaving 130 < 167, and stops. It returns **5**.

The correct answer is **3**: `32 + 40 + 95 = 167`.

It fails because the algorithm assumes that removing items from the left can only make the sum smaller, so once the window becomes invalid it stops shrinking. After removing 84, the window `[−37, 32, 40, 95]` sums to 130, which is invalid, so it stops. But removing the −37 as well would **raise** the sum back to 167 in a shorter window. With negative values, the sum isn't monotonic as the window shrinks, so "shrink until invalid" can stop too early and miss the answer.

The fix for arrays with negative values is prefix sums with a monotonic deque of prefix indexes, or other prefix-sum techniques ([Prefix Sum](../05-prefix-sum/README.md)).

---

### Exercise 5

The deque holds indexes whose values decrease from front to back. Values shown for readability:

| i | Value | Pop from back | Drop from front | Deque (values) | Window max |
| -: | ----: | ------------- | --------------- | -------------- | ---------: |
| 0 | 120 | — | — | [120] | — |
| 1 | 80 | — | — | [120, 80] | — |
| 2 | 300 | 80, 120 | — | [300] | 300 |
| 3 | 90 | — | — | [300, 90] | 300 |
| 4 | 60 | — | — | [300, 90, 60] | 300 |
| 5 | 250 | 60, 90 | 300 (index 2 left the window) | [250] | 250 |
| 6 | 70 | — | — | [250, 70] | 250 |
| 7 | 40 | — | — | [250, 70, 40] | 250 |

Window maxima: **`[300, 300, 300, 250, 250, 250]`**.

Why O(n): every index is pushed exactly once, and popped (from the back or the front) at most once. So across all n steps there are at most 2n deque operations, even though a single step can pop several. Space is O(k).

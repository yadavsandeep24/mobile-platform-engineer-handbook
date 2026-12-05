# Video Learning — Homework

## Exercise 1

A 15-minute (900 s) video. A student's watched ranges, in viewing order: [0, 200], [150, 350], [500, 650], [640, 700], [850, 900]. Merge them, compute coverage, and list the gaps in mm:ss. Does the student meet a 90% completion rule?

## Exercise 2

For the same session, the ranges were played at these speeds: 1×, 1×, 1.5×, 1×, 2×. Compute the wall-clock watch time in seconds. Why is it different from coverage?

## Exercise 3

Cue points are at 60, 240, 420 and 780 seconds. Using lower-bound binary search, which cue is next after a seek to (a) 0, (b) 240, (c) 241, (d) 800?

## Exercise 4

The server already has intervals [[0, 300], [600, 900]] for a student. Heartbeats arrive: [290, 610], then the same heartbeat again, then [100, 200]. Show the intervals after each, and the final coverage of a 1,000 s video.

## Exercise 5

There are 400,000 concurrent viewers during an evening peak. Compare the heartbeat request rate for (a) one heartbeat every 10 seconds, (b) every 30 seconds, (c) every 60 seconds plus one on each pause, seek or exit, assuming each viewer pauses, seeks or exits once every 4 minutes on average.

---

# Model Homework Answers

### Exercise 1

Sorted: [0, 200], [150, 350], [500, 650], [640, 700], [850, 900].

* [0, 200] + [150, 350] → [0, 350].
* [500, 650] + [640, 700] → [500, 700].
* [850, 900] separate.

Merged: [0, 350], [500, 700], [850, 900]. Coverage = 350 + 200 + 50 = **600 s = 66.7%**.

Gaps: **05:50–08:20**, **11:40–14:10**. Not complete under a 90% rule.

---

### Exercise 2

| Range | Content s | Speed | Wall s |
| ----- | --------: | ----: | -----: |
| [0, 200] | 200 | 1× | 200 |
| [150, 350] | 200 | 1× | 200 |
| [500, 650] | 150 | 1.5× | 100 |
| [640, 700] | 60 | 1× | 60 |
| [850, 900] | 50 | 2× | 25 |

Watch time = **585 s**. Coverage is 600 s: rewatching [150, 200] and [640, 650] adds watch time but no coverage, while faster speeds reduce watch time without reducing coverage.

---

### Exercise 3

Lower bound = first cue ≥ position.

* (a) 0 → **60**.
* (b) 240 → **240** (equal counts, so it fires immediately).
* (c) 241 → **420**.
* (d) 800 → **none** (index 4 = past the end).

---

### Exercise 4

* Start: [0, 300], [600, 900].
* Add [290, 610]: overlaps both → **[0, 900]**.
* Same heartbeat again: inside [0, 900] → **[0, 900]** (unchanged — idempotent).
* Add [100, 200]: inside → **[0, 900]**.

Coverage = 900 ÷ 1,000 = **90%**.

---

### Exercise 5

* (a) 400,000 ÷ 10 = **40,000 requests/s**.
* (b) 400,000 ÷ 30 ≈ **13,333 requests/s**.
* (c) Periodic: 400,000 ÷ 60 ≈ 6,667/s. Events: one per 240 s per viewer → 400,000 ÷ 240 ≈ 1,667/s. Total ≈ **8,333 requests/s**.

Option (c) is about 5× cheaper than (a) and still captures the important moments (pause, seek, exit) immediately.

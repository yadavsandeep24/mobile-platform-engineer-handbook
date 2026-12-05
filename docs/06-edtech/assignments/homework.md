# Assignments — Homework

## Exercise 1

A 17 MiB file is uploaded in 4 MiB chunks. How many chunks are there, and how large is the last one (in bytes)? The connection drops during chunk 4 after chunks 1–3 committed. How many bytes does a resume send, and how many would a restart send?

## Exercise 2

An assignment is due 5 March at 23:59 in `Asia/Kolkata` (UTC+05:30). A student submits at 5 March 18:45 UTC. Another submits at 7 March 01:00 UTC. With a policy of 10% per started day capped at 50%, what penalty does each get?

## Exercise 3

A camera photo is 4,032 × 3,024 pixels. The target long edge is 1,600 pixels. What `inSampleSize` does the "largest power of two whose decoded long edge stays ≥ target" rule choose? How much memory does the decoded ARGB_8888 bitmap take, compared with decoding at full size?

## Exercise 4

A rubric has criteria worth 5, 3 and 2 points. A student scores 4, 2 and 2, and submits 2 days late under the policy above. Compute the final score in tenths of a point using integer arithmetic.

## Exercise 5

A team proposes "the submission time is when the upload finishes". Give two scenarios where this is unfair and one where it could be exploited if you instead trusted the device clock. Propose the rule you would use.

---

# Model Homework Answers

### Exercise 1

17 MiB = 17,825,792 bytes; 4 MiB = 4,194,304 bytes. 17 ÷ 4 = 4 full chunks with 1 MiB left, so **5 chunks**; the last is **1,048,576 bytes**.

Committed after chunks 1–3: 12 MiB = 12,582,912 bytes. A resume sends 17,825,792 − 12,582,912 = **5,242,880 bytes** (chunk 4 and chunk 5). A restart sends all **17,825,792 bytes**.

---

### Exercise 2

Due instant: 5 March 23:59 IST = **5 March 18:29 UTC**.

* Student A at 18:45 UTC: 16 minutes late → 1 started day → **10%**.
* Student B at 7 March 01:00 UTC: 1 day 6 hours 31 minutes late → ⌈1,831 ÷ 1,440⌉ = 2 started days → **20%**.

---

### Exercise 3

Long edge 4,032. Sample 2 → 2,016 ≥ 1,600 ✓. Sample 4 → 1,008 < 1,600 ✗. So **inSampleSize = 2**, decoding 2,016 × 1,512.

Memory: 2,016 × 1,512 × 4 bytes = **12,192,768 bytes ≈ 12.2 MB**. Full size: 4,032 × 3,024 × 4 = **48,771,072 bytes ≈ 48.8 MB** — four times more.

---

### Exercise 4

Raw = 4 + 2 + 2 = 8 of 10 = 80 tenths. Penalty for 2 days = 20%. Final = 80 × (100 − 20) ÷ 100 = **64 tenths = 6.4 / 10**.

---

### Exercise 5

Unfair with completion time:

* A student on slow 3G taps Submit at 23:50 with a 10 MB video; the upload finishes at 00:15 and is marked late.
* The upload stalls when the network drops at 23:59 and resumes in the morning; the student did everything on time.

Exploit with device time: a student changes the phone's clock back to 23:30 and submits on Saturday; a device-time rule would accept it.

Rule: record **server time when the upload session is created** (the student has the finished file and has started submitting), require completion within a grace period, store device time only for support, and allow teacher overrides with reasons.

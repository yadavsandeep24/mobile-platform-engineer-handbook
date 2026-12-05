# Attendance — Homework

## Exercise 1

A student has attended 50 of 72 classes. The threshold is 75%. How many consecutive classes must they attend to reach it? Verify your answer.

## Exercise 2

Rotating codes use 15-second windows and accept the current and previous window. A code is displayed at epoch second 1,800,000,007. Which window is it? For scans arriving at 1,800,000,012, 1,800,000,029 and 1,800,000,030, is each accepted or expired?

## Exercise 3

These events arrive for Ravi in session S (server sequence in brackets): `absent` [101], `present` [97, synced late from an offline device, device time earlier], `late` [105], `excused` [104]. What is his current status? What would the status be if ordering used device time and the offline device's clock were 30 minutes fast?

## Exercise 4

A school's policy: late counts as present; excused sessions are removed from "held". Over a term: 40 sessions held, present 30, late 3, absent 4, excused 3. Compute the attendance percentage.

## Exercise 5

Design the absence notification rule for a school where teachers often correct marks within 5 minutes and parents complained about false alarms. Specify when to send, who receives it, and what happens if the mark is corrected after the message is sent.

---

# Model Homework Answers

### Exercise 1

x ≥ (0.75 × 72 − 50) ÷ 0.25 = (54 − 50) ÷ 0.25 = **16**.

Check: (50 + 16) ÷ (72 + 16) = 66 ÷ 88 = 0.75 exactly. With 15: 65 ÷ 87 ≈ 74.7%, not enough.

---

### Exercise 2

1,800,000,007 ÷ 15 = 120,000,000 remainder 7, so the window is **120,000,000** (it began at 1,800,000,000 and ends before 1,800,000,015).

| Scan time | Server window | Accepted? |
| --------- | ------------- | --------- |
| 1,800,000,012 | 120,000,000 (same) | Yes |
| 1,800,000,029 | 120,000,001 (previous is 120,000,000) | Yes |
| 1,800,000,030 | 120,000,002 | **Expired** |

---

### Exercise 3

Order by server sequence: present [97], absent [101], excused [104], late [105]. The latest is **late** [105].

With device-time ordering and a clock 30 minutes fast, the offline `present` event would carry a later timestamp than the others and win, so Ravi would wrongly show as **present** — exactly why ordering must use server sequence.

---

### Exercise 4

Held excluding excused = 40 − 3 = 37. Counted present = 30 + 3 = 33. Percentage = 33 ÷ 37 ≈ **89.2%**.

(Check: 30 + 3 + 4 + 3 = 40 sessions.)

---

### Exercise 5

* **When:** after the teacher submits (finalises) the session, wait a grace period longer than typical corrections — for example 10 minutes — then check the current status. If still absent, send.
* **Who:** guardians with `receives_messages` for that child; never restricted guardians; no other students' information in the message.
* **Corrected after sending:** send a short follow-up ("Update: Ravi has been marked present for period 1") to the same guardians, and record both messages in the notification log. Track the correction-after-send rate; if it is high, lengthen the grace period.

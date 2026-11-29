# Notification System — Homework

## Exercise 1

EduVerse has 800,000 students who each have on average 1.4 devices with valid tokens. A school-wide announcement must reach everyone. At 12,000 sends per second, how long does fan-out take? If the announcement is "Exams postponed — check the new date", what problem might it cause for the backend, and how would you mitigate it?

## Exercise 2

For each notification, choose priority (high/normal), a TTL, and whether to use a collapse key: (a) "Class starts in 10 minutes"; (b) a live quiz leaderboard update; (c) "New lesson available"; (d) "Your payment status changed".

## Exercise 3

A notification job crashes after sending to 30,000 of 50,000 students and is restarted. Describe what happens with and without dedupe keys, and how you'd implement deduplication.

## Exercise 4

Rewrite this PayFlow notification so it's safe for the lock screen: "₹12,400 debited from HDFX A/c XX4521 to Ravi Kumar. Avl bal ₹3,215. Not you? Use OTP 482913 to block."

## Exercise 5

A student enabled notifications on her phone but reports never receiving class reminders. List at least five possible causes across the backend, the provider, and the device, and how you'd check each.

---

# Model Homework Answers

### Exercise 1

Tokens: 800,000 × 1.4 = 1,120,000. At 12,000 per second: 1,120,000 ÷ 12,000 ≈ **93 seconds**.

Problem: an important announcement makes a large share of students open the app within a minute or two — a self-inflicted traffic spike on the exam-schedule API. Mitigations: spread sending over several minutes, include the key information (the new date) in the notification so fewer people need to open the app, serve the schedule from a CDN or precomputed file, and warn the backend team so capacity is ready ([Scalability](../scalability/README.md)).

---

### Exercise 2

| Notification | Priority | TTL | Collapse key |
| ------------ | -------- | --- | ------------ |
| (a) Class in 10 min | High | ~15 min (useless after class starts) | Per class (`class-482`) |
| (b) Leaderboard update | Normal | Short (1–2 min) | Yes — only the latest matters (`quiz-77-board`) |
| (c) New lesson | Normal | Days | Optional (per course) |
| (d) Payment status changed | High | Hours | Per payment (`pay-91f2`) — the app fetches the current status anyway |

---

### Exercise 3

**Without dedupe keys:** the restarted job sends to all 50,000 again, so 30,000 students receive the reminder twice.

**With dedupe keys:** before sending to each user, the job atomically records `class-482:reminder:<userId>` (for example Redis `SET key 1 NX EX 86400`, or an insert into a table with a unique constraint). On restart, the 30,000 keys already exist, so those users are skipped; only the remaining 20,000 are sent. Record the key before sending (accepting that a crash between recording and sending may drop a few notifications) or after a confirmed send (accepting a small chance of duplicates) — choose based on which failure is worse for the category.

---

### Exercise 4

> **PayFlow:** A payment was made from your account. Open PayFlow to see details. If this wasn't you, secure your account in the app.

Removed: amount, bank, account digits, recipient name, balance, and the OTP. The app shows details after unlock and authentication, and the security flow happens inside the app (with an SMS/email alert as a backup channel for security events).

---

### Exercise 5

| Possible cause | How to check |
| -------------- | ------------ |
| She muted the class-reminder category or Android channel | Preferences in the backend; channel state reported by the app |
| OS notification permission later revoked | App reports permission state on launch |
| Stale or missing token (reinstall, token refresh not uploaded) | Token table: `last_seen`, app version, provider errors |
| Backend policy dropped it (quiet hours misconfigured time zone, frequency cap) | Policy decision logs for her user ID |
| Fan-out started too late; TTL expired before delivery | Send timestamps vs TTL; provider responses |
| Battery saver / OEM background restrictions or Focus mode | Device diagnostics; test notification; OEM-specific settings |
| Wrong environment (sandbox vs production APNs) for her build | Token environment vs sender configuration |

Start by sending a test notification to her device from the admin tool and following it through the logs.

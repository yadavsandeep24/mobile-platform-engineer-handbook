# Attendance — Interview Questions

## Beginner

1. What are the common ways to capture attendance in an app?
2. Why is an "all present" default useful in a teacher's roll call?
3. Why should attendance corrections add a new record instead of editing the old one?
4. Why must a teacher's attendance app work offline?
5. Why is a static QR code a poor way to take attendance?

## Intermediate

1. How does a rotating QR attendance code work?
2. How do you calculate how many more classes a student must attend to reach 75%?
3. When should a parent be notified of an absence, and why not immediately?
4. How do you order attendance marks that arrive from offline devices?
5. How do you make attendance reports fast for a whole school?

## Senior

1. What are the privacy risks of face recognition and geofencing for school attendance, and what would you recommend?
2. How would you detect and handle proxy attendance in self check-in?
3. Design the sync of offline roll calls so that no marks are lost or duplicated.
4. How do you handle clock problems in rotating QR codes?
5. A parent disputes an absence that affected exam eligibility. What does your system need to answer them?

## Staff Engineer

1. Design EduVerse's attendance platform for schools and colleges.
2. Every school starts at 8:00, so attendance finalises in the same few minutes nationwide. How do you design for that spike?
3. How would you roll out a new attendance capture method safely across thousands of institutions?

---

# Model Interview Answers

## Beginner

### Q1. What are the common ways to capture attendance in an app?

**Answer**

The most common is teacher roll call, where the teacher marks each student on a phone or tablet. For large lectures, students can check in themselves by scanning a rotating QR code. Some campuses use Bluetooth beacons or location geofences, and a few use face recognition. Each method trades speed and proof of presence against cost, inclusion and privacy; for children, teacher roll call is usually the safest choice.

---

### Q2. Why is an "all present" default useful in a teacher's roll call?

**Answer**

In most classes nearly everyone is present. If every student starts as present, the teacher only taps the few who are absent — three taps instead of thirty-eight. That makes attendance fast enough to do at the start of every lesson. The default must be an explicit step, such as a "Submit" button, so an unopened session is never counted as full attendance.

---

### Q3. Why should attendance corrections add a new record instead of editing the old one?

**Answer**

Attendance can affect exam eligibility and is sometimes reported to authorities, so disputes happen. If a mark is overwritten, nobody can tell what was recorded first, who changed it, or why. Adding a correcting event with the actor, time and reason keeps the full history while the "current" status is simply the latest event. It's the same idea as an accounting ledger.

---

### Q4. Why must a teacher's attendance app work offline?

**Answer**

School networks are often unreliable, and attendance happens at fixed times that can't wait for the Wi-Fi. If the app needs the network, attendance either doesn't get taken or gets entered later from memory, which is error-prone. An offline-first app caches the rosters, saves marks locally with an outbox, and syncs when the network returns.

---

### Q5. Why is a static QR code a poor way to take attendance?

**Answer**

A static code never changes, so one student can photograph it and share it in a group chat, and absent students can check in from anywhere. A rotating code changes every few seconds and old codes expire, so a shared screenshot stops working almost immediately. Even then, rotating codes only prove the code was seen recently, so occasional head counts are still useful.

---

## Intermediate

### Q1. How does a rotating QR attendance code work?

**Answer**

The session has a random secret held by the server and the lecturer's device. Time is divided into windows, for example 15 seconds: window = floor(time ÷ 15). The code for a window is an HMAC-SHA256 of `sessionId:window` with the secret, truncated to a few digits, like a TOTP. The student app sends the session, window and code; the server recomputes the code, accepts the current or previous window to allow for delay, compares in constant time, and records the student once (idempotently). Verification is O(1) — one HMAC and one lookup.

---

### Q2. How do you calculate how many more classes a student must attend to reach 75%?

**Answer**

Solve (p + x) ÷ (t + x) ≥ r for the smallest whole x, where p is classes attended and t is classes held. Rearranging gives x ≥ (r·t − p) ÷ (1 − r). For p = 27, t = 40, r = 0.75: x ≥ (30 − 27) ÷ 0.25 = 12, and 39 ÷ 52 is exactly 75%. It's O(1), and doing it with the threshold as an integer fraction (3/4) and ceiling division avoids floating-point edge cases.

---

### Q3. When should a parent be notified of an absence, and why not immediately?

**Answer**

After the session is finalised and a short grace period. Teachers mis-tap and correct within minutes, and students arrive late. Sending on every tap produces false alarms that worry parents and erode trust in the alerts. Once finalised, the system checks that the student is still absent and notifies guardians with `receives_messages` set, through the notification platform, with retries and no other students' data.

---

### Q4. How do you order attendance marks that arrive from offline devices?

**Answer**

By server sequence, not device time. Each event has a client UUID and the device's timestamp, and the server assigns a monotonically increasing sequence when it accepts the event. The current status is the event with the highest sequence for that student and session. Device time is kept for display and audit but not used to decide order, because device clocks can be wrong or changed. If a correction must override an older offline mark that arrives later, the correction includes the ID of the event it supersedes.

---

### Q5. How do you make attendance reports fast for a whole school?

**Answer**

Maintain precomputed summaries per student per term — held, present, late, excused — updated incrementally by a worker when events are accepted. A report then reads O(students) small rows instead of scanning O(events). Percentages and eligibility are computed from the summary in O(1) per student. Recompute summaries from events in a nightly job to catch drift, and partition events by school and month.

---

## Senior

### Q1. What are the privacy risks of face recognition and geofencing for school attendance, and what would you recommend?

**Answer**

Face recognition processes biometric data, which many laws classify as especially sensitive, and children's biometrics even more so; it also risks misidentification and bias, and creates a database that is dangerous if breached. Geofencing requires continuous or frequent location access, which reveals far more than presence in class and drains battery. For schools I'd recommend teacher roll call and, for older students, rotating QR codes — methods that need neither biometrics nor location. If a client insists, require legal review, explicit opt-in consent, an equal alternative, on-device processing with immediate deletion, and a documented retention policy.

---

### Q2. How would you detect and handle proxy attendance in self check-in?

**Answer**

Raise the cost first: rotating codes with short windows, logged-in accounts bound to devices, and rate limits. Then collect signals: one device ID used by several accounts, bursts of check-ins from one device, check-ins from networks far from campus, and check-in counts exceeding a head count. Flag sessions or patterns for the lecturer to review rather than penalising automatically, because signals have false positives (shared family phones, campus network quirks). Track flags per session in a dashboard, and use periodic head counts as ground truth.

---

### Q3. Design the sync of offline roll calls so that no marks are lost or duplicated.

**Answer**

Cache rosters each morning and on session open. When the teacher submits, write all events (client UUIDs, device time) and their outbox rows in one local transaction. A sync worker (WorkManager, BGTaskScheduler, or on foreground) pushes batches; the server inserts events with `ON CONFLICT (event_id) DO NOTHING`, so retries are harmless, and returns accepted IDs, which the client then removes from the outbox. The server validates that the teacher was assigned to that session; invalid events are quarantined, not dropped. Signals: outbox age on devices, quarantine count, sessions never submitted by end of day (prompt the teacher).

---

### Q4. How do you handle clock problems in rotating QR codes?

**Answer**

The lecturer's device computes codes from its clock, so measure a server offset when the session opens (from a server timestamp in a response) and apply it to every window calculation. The server accepts the previous window to absorb scan and network delay, and could accept one window ahead if offsets are imprecise. Monitor rejection reasons: a spike in "expired" for one session suggests the display's clock offset is wrong. Students' clocks don't matter, because they submit the scanned window and the server checks it against its own time.

---

### Q5. A parent disputes an absence that affected exam eligibility. What does your system need to answer them?

**Answer**

The full event history for that student and session: each mark with status, actor, device time, server receive time, method (roll call or QR) and reason for corrections. For QR, the check-in attempts and their rejection reasons (for example, an expired window). The session's finalisation time and notification delivery record (when the parent was informed). The policy in force (how late and excused count, the threshold) and the summary calculation. Access to this view should be role-restricted and itself audited, and the school should be able to add an approved correction with a reason, which recalculates eligibility.

---

## Staff Engineer

### Q1. Design EduVerse's attendance platform for schools and colleges.

**Answer**

**Capture:** teacher roll call (offline-first, all-present default) for schools; rotating QR for colleges; pluggable methods behind one event API.

**Data:** sessions linked to ERP sections and timetable; append-only events with client UUIDs, device and server timestamps; a current-status table; per-term summaries.

**Services:** an ingestion API with idempotent inserts and assignment validation; a QR service (session secrets, verification, rate limits); a finaliser that closes sessions and emits absence events; a notification consumer with grace periods; a reporting service on summaries.

**Policies per tenant:** how late and excused count, thresholds, grace periods, quiet hours.

**Privacy:** no biometrics or location by default; minimal device data; retention schedules; audited access to histories.

**SLOs and signals:** event acceptance success, outbox age p95 on teacher devices, finalisation lag, notification latency after finalisation, QR rejection rates by reason, unsubmitted sessions per day.

**Rollout:** tenant by tenant behind flags, with a parallel-run period comparing app attendance to existing registers.

---

### Q2. Every school starts at 8:00, so attendance finalises in the same few minutes nationwide. How do you design for that spike?

**Answer**

Estimate it: for example, 10,000 schools × 30 sections finalising within ten minutes is 300,000 sessions and roughly 10 million events (illustrative) — a burst far above average load. Make ingestion cheap: batch events per session in one request, insert idempotently, and acknowledge quickly while summaries and notifications are processed asynchronously from a queue. Clients add jitter to background pushes and back off on 429/503, as in [Reliability](../../08-system-design/reliability/README.md). Autoscale consumers ahead of the known morning peak. Notifications go through a rate-limited fan-out. Load-test the morning peak before term start, and alert on queue lag and finalisation delay.

---

### Q3. How would you roll out a new attendance capture method safely across thousands of institutions?

**Answer**

Start with a privacy and inclusion review: does it need new permissions, does it exclude students without devices, does it change data collection? Build it behind a tenant-level flag, keeping the existing method available as a fallback for every session. Pilot with a few volunteer institutions and run in parallel with the old method, comparing results to measure disagreement rates. Watch success rates, time per session, rejection reasons, support tickets and teacher feedback. Expand in stages (1%, 10%, 50%) with a kill switch that reverts to roll call instantly. Communicate changes to parents where the method affects students, and update consent where required.

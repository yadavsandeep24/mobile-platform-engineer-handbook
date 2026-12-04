# Quiz Engine — Interview Questions

## Beginner

1. What is the difference between a question bank, a quiz template and an attempt?
2. Why shouldn't a timed test rely on the phone's clock?
3. What is negative marking?
4. Why should numeric answers be compared with a tolerance?
5. Why are answers saved automatically during a quiz?

## Intermediate

1. How do you implement a server-authoritative quiz timer on mobile?
2. How do you make answer autosave safe against retries and out-of-order delivery?
3. Why and how would you shuffle questions deterministically?
4. Where should the answer key live for practice quizzes versus graded tests?
5. How do you score a multi-select question with partial credit?

## Senior

1. Design the start of a mock test that 50,000 students begin at exactly 10:00.
2. How do you keep a student's answers across process death and network loss on Android and iOS?
3. How would you detect bad questions after a test?
4. How do you design an offline exam for schools with unreliable connectivity?
5. What are the trade-offs of AI-based proctoring, and what would you recommend for school students?

## Staff Engineer

1. Design EduVerse's quiz platform for practice, graded tests and live classroom quizzes.
2. How would you introduce adaptive testing, and how would you validate it?
3. How do you guarantee that Android, iOS, web and the server agree on every attempt's order and score?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between a question bank, a quiz template and an attempt?

**Answer**

The question bank stores every question with its type, content, answer key and tags. A quiz template is a recipe: which questions or pools to use, how many, the duration and the marking scheme. An attempt is one student's instance of a template, frozen at start with its exact question versions, order, start time and deadline. Freezing means later edits to the bank don't change an attempt in progress.

---

### Q2. Why shouldn't a timed test rely on the phone's clock?

**Answer**

The phone's clock can be wrong, and students can change it to gain time. If the app decided when time was up, moving the clock back would extend the test. Instead, the server fixes the deadline when the attempt starts and rejects answers that arrive after it. The app only displays a countdown, corrected by the difference between server time and device time.

---

### Q3. What is negative marking?

**Answer**

Negative marking subtracts marks for wrong answers, for example +4 for correct, −1 for wrong and 0 for unanswered. It discourages random guessing, because a guess has an expected cost. The rules belong to the quiz template and must be shown to students before they start, since they change how students should answer.

---

### Q4. Why should numeric answers be compared with a tolerance?

**Answer**

Computers store decimal numbers in binary floating point, which can't represent most decimals exactly, so 9.81 − 9.8 is not exactly 0.01. Students also round differently. Comparing with a tolerance — correct if the absolute difference is at most, say, 0.1 — accepts reasonable answers and avoids floating-point surprises. The tolerance is part of the question.

---

### Q5. Why are answers saved automatically during a quiz?

**Answer**

Phones lose network, run out of battery, and get their apps killed when memory is low. If answers were only sent at the end, any of these could lose the whole attempt. Saving each answer locally and uploading it in the background means the student can continue offline and resume after a crash with nothing lost.

---

## Intermediate

### Q1. How do you implement a server-authoritative quiz timer on mobile?

**Answer**

When the student starts, the server records the start time and computes `deadline = start + duration`, returning the deadline and its current time. The app computes `offset = serverNow − deviceNow` and displays `deadline − (deviceNow + offset)`, recomputing every tick rather than decrementing, so backgrounding doesn't cause drift. At zero, the app submits. The server accepts answers until `deadline + grace` (to absorb latency) and auto-submits after that. On resume after a kill, the app refetches the attempt and continues with the same deadline.

---

### Q2. How do you make answer autosave safe against retries and out-of-order delivery?

**Answer**

Each change gets a per-attempt sequence number and is written to a local store and outbox. Uploads carry `(attemptId, questionId, value, seq)`. The server upserts keyed by `(attemptId, questionId)` and only overwrites if the incoming `seq` is greater than the stored one, so duplicates and late older changes are ignored. Each save is O(1). The server also rejects any write received after deadline + grace, regardless of what the device says.

---

### Q3. Why and how would you shuffle questions deterministically?

**Answer**

Shuffling reduces copying between neighbours, but the order must be reproducible for review, support and multi-device resume. Derive a seed from the attempt ID (for example FNV-1a), feed it to a small PRNG implemented identically on every platform (for example xorshift32), and run Fisher–Yates: from the last index down, swap with a random index at or below it. It's O(q) time, and storing just the seed reproduces the order. Platform RNGs differ between Kotlin, Dart and Swift, so own the algorithm and share test vectors.

---

### Q4. Where should the answer key live for practice quizzes versus graded tests?

**Answer**

For practice, the key can ship to the device: instant feedback and offline use matter more than secrecy, because the score has no consequences. For graded tests, the key must never leave the server, because anything in an app — even encrypted — can be extracted, as the app must decrypt it to use it. The device sends answers; the server scores with the frozen question versions and releases results after submission or after the window closes.

---

### Q5. How do you score a multi-select question with partial credit?

**Answer**

Compare the chosen set with the key set using set operations. If any chosen option isn't in the key, apply the penalty (for example −1). If the chosen set equals the key, give full marks (+4). Otherwise give partial credit, for example +1 per correct option chosen. With hash sets this is O(k) for k options. The exact rule varies by exam, so it belongs in the template's marking scheme.

---

## Senior

### Q1. Design the start of a mock test that 50,000 students begin at exactly 10:00.

**Answer**

The spike is in attempt creation and question download. Pre-generate the question payload per template (bodies and options, no keys) as a static, cacheable file on a CDN, available a few minutes early but encrypted, with the decryption key released at start — or simply published at 10:00 with CDN caching. Attempt creation becomes a small write: attempt ID, seed, start time, deadline. The client applies the seeded shuffle locally. Add jitter to client retries and have clients fetch the payload before the start screen. Autoscale the attempt and answer services ahead of the known time, rate-limit per user, and load-test the spike. Signals: start latency p95, errors, answer-write throughput.

---

### Q2. How do you keep a student's answers across process death and network loss on Android and iOS?

**Answer**

Three layers. First, a durable local store: every answer goes to Room or Core Data/SQLite with an outbox entry in one transaction. Second, fast UI restoration: on Android, `SavedStateHandle` restores small state after process death; on iOS, state restoration or reloading from the local store on launch. Third, background upload: a sync worker sends the outbox with sequence numbers when online; WorkManager on Android, foreground and background refresh on iOS. On relaunch, the app reads the attempt (deadline, answers) from local storage and reconciles with the server. Monitor outbox age and the number of answers rejected as late.

---

### Q3. How would you detect bad questions after a test?

**Answer**

Run item analysis on every question version. Difficulty p is the fraction correct; values near 0 or 1 give little information. Discrimination compares correct rates between top and bottom scorers (for example top and bottom 27%), or uses a point-biserial correlation; zero or negative values suggest ambiguity or a wrong key. Also look at distractor analysis — an option chosen often by strong students may be a second correct answer. Flag items automatically for teacher review, and support regrading if a key was wrong: rescore all affected attempts from stored answers, with an audit trail and notifications.

---

### Q4. How do you design an offline exam for schools with unreliable connectivity?

**Answer**

Download the paper in advance to registered devices, encrypted with a key that's released at start time — over a brief connection, or entered by the invigilator. Store answers locally, each with device time and a monotonic counter, and sign the answer set with a per-device key. When connectivity returns, sync answers; the server validates signatures, checks that the device was registered for that exam, and scores. Because device clocks can't be trusted, timing is enforced by supervision in the room, and the app records anomalies (clock changes, app restarts). Answers are kept in durable storage until the server confirms receipt.

---

### Q5. What are the trade-offs of AI-based proctoring, and what would you recommend for school students?

**Answer**

AI proctoring (webcam, microphone, screen recording, gaze tracking) can deter some cheating, but it's invasive, produces false flags for normal behaviour, may perform worse for some groups, needs good hardware and bandwidth, and creates sensitive recordings of children. For school students, I'd recommend design-based integrity: question pools and randomisation, server-side timing and scoring, results released after the window, open-book or applied questions, and supervised settings for high-stakes tests. If any monitoring is required, use it with explicit consent, minimal retention, human review of every flag, and an alternative for families who decline.

---

## Staff Engineer

### Q1. Design EduVerse's quiz platform for practice, graded tests and live classroom quizzes.

**Answer**

**Core:** a versioned question bank with types, keys, tags and IRT parameters; templates with selection rules, duration and marking schemes; attempts frozen with question versions, seed, start and deadline.

**Practice mode:** payload with keys and explanations, scored on the device, works offline, progress events sent to the LMS.

**Graded mode:** keys server-only; server-authoritative deadline; autosave with sequence numbers; scoring service; results released by policy; item analysis jobs.

**Live mode:** WebSocket rooms; answers stream in; scores updated; top-k heap broadcast once per second; capped room sizes and graceful degradation to polling.

**Platform:** shared scoring and shuffle libraries with cross-platform test vectors; CDN-hosted payloads; spike-ready attempt service.

**SLOs and signals:** start latency, answer-write success, late-rejection rate, scoring completion time, item flags.

**Privacy:** minimal data, no invasive proctoring for minors, results visible only to the student, guardians and teachers.

**Rollout:** practice first, then graded tests per school behind flags, then live quizzes.

---

### Q2. How would you introduce adaptive testing, and how would you validate it?

**Answer**

First, calibrate: collect responses on a fixed-form test to estimate each item's difficulty (and possibly discrimination) with an IRT model, and keep only items that fit well. Then build the adaptive loop: start θ at a prior, choose the most informative unused item near θ subject to content-balance and exposure limits, update θ after each answer (maximum likelihood or Bayesian), and stop when the standard error is small enough or a length limit is reached. Validate offline by simulating students with known θ and comparing estimates, then run a study where students take both adaptive and fixed forms and compare scores and reliability. Monitor item exposure (overused items leak), fairness across groups and student experience. Roll out first for low-stakes practice, explaining to students why their tests differ.

---

### Q3. How do you guarantee that Android, iOS, web and the server agree on every attempt's order and score?

**Answer**

Make the logic deterministic and owned: the shuffle uses a specified hash and PRNG (not platform `Random`), integer arithmetic with defined overflow, and the scoring scheme is data in the template. Put the canonical implementation on the server and either share code (Kotlin Multiplatform, a TS/Dart port generated from a spec) or reimplement per platform against a shared suite of test vectors — attempt IDs with expected orders, and answer sets with expected scores, including non-ASCII IDs and floating-point edge cases. Run the vectors in each platform's CI. In production, the server's score is authoritative; clients report what they displayed, and a mismatch metric catches drift after releases.

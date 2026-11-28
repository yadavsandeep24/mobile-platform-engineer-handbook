# System Design Interviews — Homework

## Exercise 1

For the prompt *"Design a homework submission feature for EduVerse, where students upload photos of handwritten work"*, write:

1. Five clarifying questions.
2. Three functional and three non-functional requirements.
3. Two items you'd declare out of scope.

## Exercise 2

PayFlow's merchant dashboard app has 300,000 daily active merchants. Each opens the app about 6 times a day, and each open makes 5 API calls. Most usage happens in a 4-hour evening window. Estimate the average and peak requests per second, and state your assumptions.

## Exercise 3

Write the API contract (methods, paths, key request and response fields, and headers) for the homework submission feature in Exercise 1. Make uploads safe to retry.

## Exercise 4

Draw (as a list of boxes and arrows, or Mermaid) the client architecture for the homework submission feature, and explain what happens when the student submits on a train with no signal and then closes the app.

## Exercise 5

For each kind of EduVerse data, choose a conflict strategy — last write wins, per-field merge, server authority or show a conflict to the user — and justify it:

1. The student's "last opened lesson".
2. A teacher's private notes on a student, editable on phone and tablet.
3. A quiz score.
4. A class timetable edited by two administrators.

---

# Model Homework Answers

### Exercise 1

1. Clarifying questions:
   * How many photos per submission, and how large? (Say up to 10 photos, phone camera resolution.)
   * How long can students be offline? (Up to a few days.)
   * Can a student resubmit before the deadline? (Yes; the latest submission counts.)
   * Must submissions be on time even if they upload after the deadline? (The capture time counts if it's before the deadline — needs a policy decision.)
   * Which devices? (Low-end Android phones with limited storage and data plans.)
2. Requirements:
   * Functional: capture or pick photos; submit for an assignment; see upload progress and "submitted" status.
   * Non-functional: never lose a submission; works offline and on flaky networks; uses little mobile data; fits low storage.
3. Out of scope: teacher grading and annotation; handwriting recognition.

---

### Exercise 2

* Calls per day: 300,000 × 6 × 5 = **9 million**.
* Average: 9,000,000 ÷ 86,400 ≈ **104 per second**.
* Peak: assume about 70% of calls happen in the 4-hour (14,400-second) window: 6,300,000 ÷ 14,400 ≈ **440 per second**, and allow a further 2× for spikes within the window → design for roughly **900 per second**.

State the assumptions (70% in the window, 2× spike factor) explicitly; the interviewer cares more about the reasoning than the exact number.

---

### Exercise 3

```
POST /v1/submissions
  Idempotency-Key: <submissionId>
  body: { submissionId, assignmentId, capturedAt, photoCount }
  → 201 { submissionId, uploadUrls: [url per photo], status: "AWAITING_FILES" }

PUT  <uploadUrl>                         (one per photo, resumable or chunked)
  → 200

POST /v1/submissions/{submissionId}/complete
  Idempotency-Key: <submissionId>-complete
  → 200 { status: "SUBMITTED", receivedAt }

GET  /v1/submissions/{submissionId}
  → 200 { status, receivedAt, photos: [...] }
```

Design notes: the client generates `submissionId`, so every step is retryable; photos upload directly to object storage through pre-signed URLs, keeping large files off the API servers; `complete` is a separate, idempotent step, so a submission is "submitted" only when all photos have arrived; `capturedAt` is recorded but the server's `receivedAt` is authoritative.

---

### Exercise 4

```
UI → SubmissionViewModel → SubmissionRepository
SubmissionRepository → Local DB (submission + photo rows, outbox row)
SubmissionRepository → Photo storage on disk (compressed copies)
Upload worker (WorkManager / background URLSession) → API + object storage
Upload worker → Local DB (status updates)
```

On the train: the student taps Submit. The app compresses photos to a reasonable resolution, saves them to app storage, and writes the submission, photo rows and an outbox row in one transaction. The UI shows "Saved on this phone — will upload when online". The student closes the app; the process may be killed. The upload work is persisted with a network constraint, so when connectivity returns, the system runs the worker, which creates the submission (idempotently), uploads each photo (resuming any partial uploads), calls `complete`, and updates the local status to "Submitted". If the worker is interrupted, it resumes from the last confirmed step because every step is idempotent.

---

### Exercise 5

1. **Last opened lesson → last write wins.** Low stakes; the most recent value is what the student wants.
2. **Teacher's private notes → show a conflict (or merge by paragraph).** Silently losing a teacher's written note is unacceptable; keep both versions and let the teacher choose.
3. **Quiz score → server authority.** The client never computes or edits the authoritative score, so there's nothing to merge.
4. **Timetable → per-field merge, with conflicts shown.** Two administrators usually edit different periods; merge at the period level, and flag the rare case where both changed the same period differently.

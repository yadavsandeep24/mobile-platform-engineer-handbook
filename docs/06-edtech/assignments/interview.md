# Assignments — Interview Questions

## Beginner

1. Why are an assignment and a submission modelled as separate things?
2. Why should photos of homework be compressed on the phone before uploading?
3. What is a presigned URL?
4. Why should a deadline be stored with the school's time zone?
5. What is a rubric, and why do teachers use one?

## Intermediate

1. How does a resumable, chunked upload work?
2. How do you decide whether a submission is late when uploads can be slow?
3. How do you avoid out-of-memory crashes when processing camera photos on Android?
4. Why should resubmissions create new versions rather than overwrite files?
5. How would you compute a late penalty of 10% per started day, capped at 50%?

## Senior

1. Design the upload pipeline for photo homework from low-end phones on 3G.
2. How do you make sure an upload finishes even if the student leaves the app?
3. How would you secure submitted files?
4. How would you introduce AI-assisted grading responsibly?
5. A student says "I submitted before midnight but the app says late." How do you investigate?

## Staff Engineer

1. Design EduVerse's assignment system end to end for a million students.
2. Plan capacity and cost for the nightly submission peak.
3. How would you measure and improve submission reliability across devices and networks?

---

# Model Interview Answers

## Beginner

### Q1. Why are an assignment and a submission modelled as separate things?

**Answer**

An assignment is the task the teacher sets — instructions, due date and rubric — and there is one for the whole class. A submission is one student's response to it, with its own files, time and grade. Each has its own states: the assignment can be open or closed while each student's submission is not started, submitted, late or graded. Keeping them separate lets the teacher extend one student's deadline or grade one submission without touching the others.

---

### Q2. Why should photos of homework be compressed on the phone before uploading?

**Answer**

Camera photos are several megabytes each, and many students use slow connections and small data plans. Cropping the page, reducing the resolution to what handwriting needs, and compressing the JPEG can shrink each page to a fraction of its original size. Uploads finish faster and fail less often, families spend less data, and the server stores less. The teacher still sees readable work.

---

### Q3. What is a presigned URL?

**Answer**

It is a URL to cloud object storage that includes a cryptographic signature granting permission for one specific action — for example, uploading one file to one location — for a short time. The app gets it from the API after a permission check, then uploads the file directly to storage. That keeps large uploads off the application servers. When it expires, it can't be reused.

---

### Q4. Why should a deadline be stored with the school's time zone?

**Answer**

"Due at 23:59" only has meaning in a particular time zone. If the server's zone or the student's device zone were used, students travelling or the server being elsewhere would get the wrong deadline. Storing the local time with the school's zone converts it into one exact instant, which each device then displays in its own local time. Using a zone ID instead of a fixed offset also handles daylight saving correctly.

---

### Q5. What is a rubric, and why do teachers use one?

**Answer**

A rubric is a list of criteria — such as method, accuracy and presentation — each with defined levels and points. The teacher picks a level for each criterion, and the total is the grade. It makes grading faster, more consistent across students, and easier to explain, because students see exactly where they gained or lost marks.

---

## Intermediate

### Q1. How does a resumable, chunked upload work?

**Answer**

The client creates an upload session and sends the file in fixed-size chunks, each with its byte offset. The server records the committed offset after each chunk. If the connection drops, the client asks the server for the committed offset and continues from the next chunk, so at most one chunk's worth of data is wasted. Total work is O(file size) plus at most one chunk per failure, compared with O(file size) per failure when restarting. Protocols like tus and cloud multipart uploads implement this; chunks of a few MiB are a common compromise between overhead and wasted work.

---

### Q2. How do you decide whether a submission is late when uploads can be slow?

**Answer**

Use server time, recorded when the student starts the submission — that is, when the API creates the upload session — because it proves the student had the finished work by then. Require the upload to complete within a grace period. Never use the device clock, which can be wrong or changed, and don't use the completion time, which penalises slow networks. Compare the server instant with the due instant (or the student's override) and compute started days late with ceiling division.

---

### Q3. How do you avoid out-of-memory crashes when processing camera photos on Android?

**Answer**

Never decode the full image just to shrink it. First decode with `inJustDecodeBounds = true` to read the dimensions without allocating pixels. Choose an `inSampleSize` (a power of two) that decodes close to the target size — a 4,000 × 3,000 photo with sample size 2 takes about 12 MB instead of 48 MB. Then scale precisely, compress to a file, and recycle bitmaps. Do it off the main thread, one page at a time.

---

### Q4. Why should resubmissions create new versions rather than overwrite files?

**Answer**

The first version may be the evidence that the student submitted on time, and the teacher may need to compare versions. Overwriting destroys that history and makes disputes impossible to resolve. Versions also make concurrency simple: an upload in progress never collides with a file being graded. Each version has its own server timestamp; the teacher grades the latest by default.

---

### Q5. How would you compute a late penalty of 10% per started day, capped at 50%?

**Answer**

Compute the time between the due instant and the submission instant. If it's zero or negative, the penalty is 0. Otherwise compute started days with ceiling division: days = ⌈minutes ÷ 1,440⌉, so 10 hours 41 minutes is 1 day. The penalty is min(days × 10%, 50%). Apply it to the raw score in integer units (for example tenths): 80 tenths × 90 ÷ 100 = 72 tenths = 7.2. It's O(1), and showing raw score and penalty separately keeps it explainable.

---

## Senior

### Q1. Design the upload pipeline for photo homework from low-end phones on 3G.

**Answer**

On the device: capture, detect edges, crop and deskew, decode with sampling, downscale to around 1,600–2,000 pixels, JPEG-compress, assemble a PDF, compute a SHA-256, and save to app storage before any network call. Then a background job (WorkManager with a network constraint; a background `URLSession` on iOS) creates the upload session — fixing the submission time — gets a presigned URL, uploads (resumable chunks for large files), and calls "complete" idempotently with the session ID. The server verifies size and checksum, scans for malware, and records the version. The UI shows "saved", "uploading", "waiting for network" and "submitted". Signals: time from save to submitted, failure reasons, bytes per page.

---

### Q2. How do you make sure an upload finishes even if the student leaves the app?

**Answer**

Decouple the upload from screens. On Android, enqueue a unique WorkManager job per submission with a network constraint and exponential backoff; it survives process death and reboots. On iOS, use a background `URLSession` upload from a file, so the system continues the transfer while the app is suspended and relaunches it on completion. In Flutter or React Native, call into these native mechanisms through plugins or native modules. Keep the file in durable app storage until the server confirms, and show status from the job's state when the student returns.

---

### Q3. How would you secure submitted files?

**Answer**

Authorise every upload in the API before issuing a presigned URL scoped to one unguessable object key, with a short expiry and content-type and size limits. Verify checksums on completion, scan for malware before teachers can open files, and strip metadata such as GPS location from photos. Store files encrypted at rest in private buckets; serve them only through short-lived signed download URLs after checking that the viewer is the student, their guardian or the section's teacher. Apply retention policies, and audit access to submissions.

---

### Q4. How would you introduce AI-assisted grading responsibly?

**Answer**

Start with assistance, not automation: the model suggests a rubric level per criterion with quoted evidence, and the teacher confirms or changes each one; the grade is the teacher's, flagged as AI-assisted. Evaluate offline first on a set of teacher-graded submissions, measuring agreement per criterion and across student groups. Roll out to volunteer teachers behind a flag, monitor disagreement rates, and allow switching it off per school. Send minimal data (no names), use providers whose terms prohibit training on it, and get school and parent-facing policies approved. Avoid unreliable AI-writing detectors as evidence.

---

### Q5. A student says "I submitted before midnight but the app says late." How do you investigate?

**Answer**

Look up the submission's server timestamps: upload session creation, completion, and any failed attempts, along with the device time and app version. Check the assignment's due instant and zone, any per-student override, and whether the displayed deadline matched (time-zone or daylight-saving bugs). If the session was created after the deadline, check client logs for when the student tapped Submit versus when the background job ran — maybe the job was deferred by a constraint or battery optimisation. If the system was at fault, the teacher can grant an override with a reason. Then fix the cause: for example, create the upload session immediately on tap, before waiting for a network constraint.

---

## Staff Engineer

### Q1. Design EduVerse's assignment system end to end for a million students.

**Answer**

**Model:** assignments (section, due instant + zone, cut-off, rubric, late policy); per-student overrides; versioned submissions; files with checksums and scan state; grades with criterion scores and penalties.

**Client:** capture pipeline on the device; durable local storage; background uploads; clear status UI; local-time display of deadlines.

**Upload path:** API creates upload sessions (fixing submission time), issues presigned URLs, and completes idempotently; object storage absorbs bytes; resumable for large files; malware scanning and thumbnailing via a queue.

**Grading:** a teacher queue sorted by status; annotation on page images; rubric scoring; optional AI suggestions with human confirmation.

**Notifications:** reminders staggered before deadlines; graded and returned events to students and guardians.

**SLOs:** for example, create-upload p95 latency and success rate during the nightly peak, time from save to submitted, scan latency.

**Privacy:** private buckets, signed downloads, metadata stripping, retention, audited access.

**Rollout:** new pipeline behind flags per school, dual-recording submission times during migration to confirm fairness.

---

### Q2. Plan capacity and cost for the nightly submission peak.

**Answer**

Model it: suppose 1 million students, 30% submit on a given night, 80% of those in the last three hours, three pages each at about 300 KB after compression (all illustrative). That's 240,000 submissions in 3 hours ≈ 22 per second on average, with a much higher spike in the final minutes — say 5–10× — so plan the API for a few hundred create/complete calls per second. Bytes: 240,000 × 0.9 MB ≈ 216 GB per night into object storage, roughly 6–7 TB a month before lifecycle rules. Presigned uploads keep bytes off the API, so API cost scales with requests, not megabytes. Storage cost is controlled by on-device compression, storing one processed copy, and moving old terms to cheaper classes. Scanning workers autoscale on queue depth. Load-test the deadline spike before term starts.

---

### Q3. How would you measure and improve submission reliability across devices and networks?

**Answer**

Define the user outcome as an SLI: the percentage of submissions that reach "submitted" within, say, 10 minutes of the student tapping Submit while the device is online, and the percentage ever lost. Instrument each step — capture, save, session create, chunk uploads, complete, verify — with reason codes, app version, device class and network type, sent as privacy-safe telemetry. Slice by device RAM (to catch OOMs), OS version and network. Typical improvements: smaller chunks or adaptive chunking on poor networks, earlier session creation, better compression on low-end devices, background-job tuning for OEM battery restrictions. Ship changes behind flags and compare cohorts. Alert on lost submissions (target zero) and on spikes in any failure reason.

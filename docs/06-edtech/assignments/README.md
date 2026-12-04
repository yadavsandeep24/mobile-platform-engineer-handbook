# Assignments

> **Volume 6 – EdTech**
>
> *"Homework is due at midnight. The network, the camera and the time zone don't care."*

---

## 1. Introduction

On Wednesday, Asha sets a Science worksheet for section 8-B: "Draw and label a plant cell; answer questions 1–5." It is due Thursday at 23:59.

On Thursday night:

* Ravi photographs three handwritten pages on a budget Android phone. Each photo is several megabytes.
* His home connection is slow 3G. The upload stalls at 60% when his little sister takes the phone to watch a video.
* Meera is visiting relatives in Dubai, one and a half hours behind India. Her app must still show the deadline correctly.
* Kabir submits at 10:40 on Friday morning — late.

On Friday, Asha grades all 38 submissions on a tablet, using a rubric, and returns feedback that students and parents can see.

That is the **assignments** domain: creating work, collecting submissions reliably from phones on poor networks, enforcing deadlines fairly, grading consistently, and returning feedback. Uploads, time zones and state machines make it far harder than "attach a file".

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    T["teacher sets<br/>Science worksheet"] --> S["38 students<br/>photograph pages at home"]
    S --> U["uploads on 3G<br/>at 22:00"]
    U --> G["teacher grades<br/>with a rubric"]
    G --> R["feedback returned<br/>to student and parent"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Model assignments and submissions as two separate state machines.
* Design an on-device capture pipeline for photographed work.
* Upload large files reliably with presigned URLs and resumable chunks.
* Store and display deadlines correctly across time zones.
* Implement late policies and rubric scoring.
* Design feedback, resubmission and AI-assisted grading with a human in the loop.

---

## 2. Why Was Digital Assignment Handling Invented?

### Paper Piles

Paper homework is collected, carried home, marked and handed back. It works, but it's slow, easy to lose, and gives parents no visibility. A teacher with five sections may carry 200 notebooks.

### Email Attachments

Early digital assignments arrived by email. Files had random names, inboxes filled up, there was no record of what was submitted when, and "I sent it, you didn't get it?" became a daily argument.

### LMS Dropboxes

LMS products added assignment "dropboxes": a deadline, an upload button, a submission timestamp and a gradebook. They assumed a desktop computer with a stable connection.

### Mobile-First Submission

In many households the only computer is a shared phone. Students photograph paper work, networks drop, and the app is killed when someone else needs the phone. Modern assignment systems are built around **unreliable uploads** and **phone cameras**.

### Why Earlier Approaches Failed

* **Single-request uploads** — a 5 MB upload that fails at 90% starts again from zero.
* **Server-local deadlines** — "due 23:59" interpreted in the server's time zone, not the school's.
* **Overwriting submissions** — resubmitting replaced the original, losing evidence of on-time work.
* **Free-form grading** — no rubric, so grades varied with the teacher's mood and time of day.

---

## 3. Problem Statement

> **How do we let students submit work from unreliable phones and networks, record exactly what was submitted and when, enforce deadlines fairly, and help teachers grade consistently and return useful feedback?**

### EduVerse

* Students submit photos of handwritten work, typed answers, PDFs, audio or short videos.
* Teachers grade with rubrics on phones and tablets, often in short breaks.
* Parents see due dates, submission status and returned feedback for their children.

### PayFlow

PayFlow's merchant onboarding collects identity and business documents — the same problem in another domain: large uploads from phones, integrity checks, malware scanning, encryption and strict retention.

### Engineering Challenge

| Requirement | Why it is hard |
| ----------- | -------------- |
| Uploads on 3G | Multi-megabyte files, frequent drops, app kills |
| Exact submission time | Device clocks are wrong; uploads finish after the deadline started |
| Fair deadlines | Students and teachers in different time zones, daylight saving |
| History | Resubmissions must not erase earlier versions |
| Consistent grading | Rubrics, partial credit, late penalties |
| Storage cost | Thousands of photos a night |
| Safety | Uploaded files may contain malware or inappropriate content |

Engineers must decide:

* When is a submission "on time" — when the student taps Submit, or when the last byte arrives?
* Where do upload bytes go — through API servers or directly to storage?
* How much processing happens on the device before upload?
* Which grading decisions can software assist with, and which must stay human?

---

## 4. Internal Working

### Two State Machines

An **assignment** has a lifecycle set by the teacher:

<!-- diagram: diagrams/02-assignment-lifecycle.mmd -->
```mermaid
flowchart TB
    D["draft"] -->|"publish"| O["open for submission"]
    O -->|"due date"| L["late window"]
    L -->|"cut-off"| C["closed"]
    C --> G["grading"]
    G --> R["grades returned"]
```

Each student's **submission** has its own:

<!-- diagram: diagrams/03-submission-states.mmd -->
```mermaid
flowchart TB
    N["not started"] --> D["draft saved"]
    D --> S["submitted"]
    D --> L["submitted late"]
    S --> G["graded"]
    L --> G
    G --> R["returned"]
    R -->|"resubmission allowed"| S2["resubmitted"]
    S2 --> G
```

Keeping them separate avoids a classic bug: when the teacher extends the deadline for one student, the assignment stays the same, and that student's submission gets a personal **due-date override**.

### Capture on the Device

Photos straight from a phone camera are large: a 12-megapixel JPEG is typically a few megabytes (approximate). Sending three of them on 3G is slow and expensive for families on small data plans.

<!-- diagram: diagrams/04-capture-pipeline.mmd -->
```mermaid
flowchart TB
    C["camera · 12 MP photo"] --> E["detect page edges<br/>crop and deskew"]
    E --> Z["downscale and<br/>JPEG compress"]
    Z --> P["combine pages<br/>into one PDF"]
    P --> F["save to app storage<br/>before upload starts"]
```

* **Edge detection and cropping** remove the table and background.
* **Downscaling** to roughly 1,600–2,000 pixels on the long edge keeps handwriting readable.
* **JPEG compression** at a moderate quality (for example 75–85) often brings a page to a few hundred KB (illustrative).
* **Combining into a PDF** gives the teacher one file in page order.
* The result is **saved to app storage before the upload starts**, so an app kill doesn't lose the work.

### Upload Path: Presigned URLs

Pushing every byte through the application servers ties them up for the whole duration of each slow upload. Instead, the API issues a **presigned URL**: a short-lived URL that grants permission to upload one specific object to object storage.

<!-- diagram: diagrams/05-presigned-upload.mmd -->
```mermaid
flowchart TB
    A["app: create upload<br/>size · type · checksum"] --> API["assignment API<br/>checks permission"]
    API --> URL["returns signed URL<br/>valid for minutes"]
    URL --> OS["app uploads bytes<br/>to object storage"]
    OS --> C["app: complete upload"]
    C --> V["API verifies size and<br/>checksum · scans file"]
    V --> S["submission recorded"]
```

1. The app asks the API to create an upload, sending size, content type and a SHA-256 checksum.
2. The API checks that the student may submit to this assignment and returns a signed URL valid for a few minutes, scoped to one object key.
3. The app uploads directly to object storage.
4. The app calls "complete". The API verifies size and checksum, queues a malware scan, and records the submission.

### Resumable, Chunked Uploads

For large files, a single PUT that fails at 90% wastes everything. **Resumable uploads** split the file into chunks. The server records how many bytes it has committed; after a failure, the client asks for the committed offset and continues from there. Protocols such as **tus** and cloud storage multipart or resumable upload APIs implement this.

<!-- diagram: diagrams/06-chunked-resume.mmd -->
```mermaid
flowchart TB
    F["file 23 MiB"] --> C1["chunk 1 · 0–5 MiB ✓"]
    C1 --> C2["chunk 2 · 5–10 MiB ✓"]
    C2 --> C3["chunk 3 · network drops ✗"]
    C3 --> Q["ask server: offset?<br/>answer: 10 MiB"]
    Q --> R["resume at chunk 3"]
```

### What Is the Submission Time?

The device clock can be wrong, and an upload that starts at 23:58 may finish at 00:03. A fair, common rule:

* The submission time is when the server **creates the upload session** (step 1), because that proves the student had the finished file and started submitting.
* The upload must then **complete within a grace period** (for example 1 hour, illustrative).
* The device time is stored too, for support, but never decides lateness.

### Deadlines and Time Zones

A deadline means "23:59 **in the school's time zone**". It's entered as a local date-time plus the school's zone, converted to an **instant** (a point on the UTC timeline) and stored as that instant. Each device displays it in its own local time.

<!-- diagram: diagrams/08-deadline-timezones.mmd -->
```mermaid
flowchart TB
    D["due 10 Dec 23:59<br/>school zone Asia/Kolkata"] --> I["stored instant<br/>10 Dec 18:29 UTC"]
    I --> K["student in Kolkata sees<br/>23:59"]
    I --> B["student in Dubai sees<br/>22:29"]
    K ~~~ B
```

> **Clarification:** Store the zone ID (`Asia/Kolkata`), not a fixed offset (`+05:30`). Zones with daylight saving change offsets during the year, and a fixed offset would move deadlines by an hour.

---

## 5. Assignment Data Representation

| Table | Key columns |
| ----- | ----------- |
| `assignment` | `id`, `section_id`, `title`, `instructions`, `due_at` (instant), `cutoff_at`, `late_policy_id`, `rubric_id`, `allow_resubmission`, `state` |
| `due_override` | `assignment_id`, `student_id`, `due_at`, `reason`, `granted_by` |
| `submission` | `id`, `assignment_id`, `student_id`, `version`, `submitted_at` (server), `device_time`, `state`, `late_days` |
| `submission_file` | `submission_id`, `object_key`, `size`, `sha256`, `mime`, `scan_state` |
| `upload_session` | `id`, `submission_id`, `object_key`, `total_bytes`, `committed_bytes`, `expires_at` |
| `rubric_criterion` | `rubric_id`, `name`, `max_points`, `levels_json` |
| `grade` | `submission_id`, `criterion_scores_json`, `raw_points`, `penalty_pct`, `final_points`, `graded_by`, `ai_assisted` |

**Versions, not overwrites.** Each resubmission is a new `submission` row with `version + 1`. The teacher grades the latest by default, but earlier versions and their timestamps stay available.

**Object keys are unguessable and scoped**: `tenant/assignment/submission/version/page-1.jpg` behind access checks, served to teachers through short-lived signed download URLs — never public links.

> **Runtime caveat:** Decoding a 12 MP photo into a bitmap takes roughly 12 million pixels × 4 bytes ≈ 48 MB of memory. On a low-end Android phone that can trigger an out-of-memory crash. Decode at a reduced size (`inSampleSize`) as shown in section 12. On iOS, use ImageIO thumbnail APIs; in Flutter and React Native, use plugins that resize natively, so the full bitmap never enters the Dart or JS heap.

---

## 6. Step-by-Step Execution

Kabir uploads a recorded explanation for a project: **23 MiB** (24,117,248 bytes), in **5 MiB** chunks (5,242,880 bytes). The assignment is due 10 December at 23:59 Asia/Kolkata.

**Step 1: Plan the chunks.** 24,117,248 ÷ 5,242,880 = 4 full chunks with a remainder of 3,145,728 bytes, so **5 chunks**: four of 5 MiB and a last one of 3 MiB.

**Step 2: Create the upload session.** Kabir taps Submit at 10:40 IST on 11 December (05:10 UTC). The server records `submitted_at = 2026-12-11T05:10:00Z` and returns an upload session ID.

**Step 3: Upload chunks 1 and 2.** The server commits 10,485,760 bytes.

**Step 4: The network drops during chunk 3.** The partial chunk is discarded by the server.

**Step 5: Resume.** When the connection returns, the app asks for the session's committed offset: 10,485,760. It resumes with chunk 3 and sends chunks 3–5: 24,117,248 − 10,485,760 = **13,631,488 bytes**. Restarting from zero would have sent all 24,117,248 bytes — about 77% more.

<!-- diagram: diagrams/07-resume-walkthrough.mmd -->
```mermaid
flowchart TB
    T["total 24,117,248 bytes"] --> K["committed before drop<br/>10,485,760 bytes"]
    K --> R["resume sends<br/>13,631,488 bytes"]
    T --> X["restart would send<br/>24,117,248 bytes"]
    R ~~~ X
```

**Step 6: Complete and verify.** The server checks the final size and SHA-256, then queues a malware scan.

**Step 7: Compute lateness.** Due instant: 10 Dec 23:59 IST = **18:29 UTC**. Submission instant: 11 Dec 05:10 UTC. Difference: **10 hours 41 minutes** → 1 started day late.

**Step 8: Apply the late policy.** The illustrative policy deducts 10% per started day, capped at 50%. Kabir's penalty: **10%**.

<!-- diagram: diagrams/09-late-policy.mmd -->
```mermaid
flowchart TB
    S["submitted at"] --> Q{"after due?"}
    Q -->|"no"| On["on time · no penalty"]
    Q -->|"yes"| D["days late = started<br/>24-hour periods"]
    D --> P["penalty = 10% per day<br/>capped at 50%"]
    P --> C{"after cut-off?"}
    C -->|"yes"| X["not accepted"]
```

**Step 9: Grade with the rubric.** Method 3/4, accuracy 4/4, presentation 1/2 → **8/10**. After the 10% penalty: **7.2/10**.

<!-- diagram: diagrams/10-rubric-scoring.mmd -->
```mermaid
flowchart TB
    R["rubric · 10 points"] --> M["method · 0–4"]
    R --> A["accuracy · 0–4"]
    R --> P["presentation · 0–2"]
    M --> S["3 + 4 + 1 = 8 of 10"]
    A --> S
    P --> S
```

> **Note:** Many teachers prefer to record the raw score and the penalty separately, so the feedback says "8/10 for the work, −10% for lateness". It makes the grade explainable to students and parents.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Upload a file of size S | O(S) | Every byte is sent once (plus retried chunks) |
| Resume after failure | O(S − committed) | Only uncommitted bytes are re-sent |
| Restart after failure | O(S) | Everything is re-sent |
| Compute SHA-256 | O(S) | Hashes every byte once; done on a background thread |
| Image downscale | O(pixels) | Each output pixel is computed from source pixels |
| Late penalty | O(1) | One time difference, one formula |
| Rubric score | O(c) | Sum of c criteria |
| Teacher's grading queue | O(n log n) | Sort n submissions by status and time |

**Why chunk size matters:** smaller chunks lose less work per failure but add per-request overhead (headers, TLS round trips). On flaky mobile networks, chunks of a few MiB are a common compromise (illustrative); some libraries adapt chunk size to measured throughput.

**Best case:** a small photo on Wi-Fi uploads in one request in about a second.

**Worst case:** a large video on intermittent 3G; resumable chunks bound the waste per failure to at most one chunk.

---

## 8. Space Complexity

| Data | Grows with | Illustrative size |
| ---- | ---------- | ----------------- |
| Raw photo on device | Pixels | A few MB per 12 MP JPEG (approximate) |
| Processed page | Output resolution × quality | A few hundred KB (illustrative) |
| Decoded bitmap in memory | width × height × 4 bytes | ≈ 48 MB at 12 MP; ≈ 4 MB at 1,600 × 1,200 after sampling |
| Server storage | Students × assignments × pages × versions | Thousands of pages per school per week |
| Metadata | Submissions | Small rows |

Storage policies keep costs bounded: compress on the device, store one processed copy (not the raw photo), move submissions from past terms to cheaper storage classes, and delete according to the school's retention policy.

On the device, processed files waiting to upload live in app storage (not a cache directory the OS may purge) and are deleted once the server confirms the submission.

---

## 9. Advantages and Risks

**Advantages of a mobile-first design:**

* Students on poor networks can still submit, thanks to compression and resumable uploads.
* Server-recorded submission times make deadlines fair and disputes resolvable.
* Versioned submissions preserve evidence.
* Rubrics make grading faster and more consistent.
* Presigned uploads keep API servers responsive at the 23:59 peak.

**Risks:**

* **Lost work** — processed files stored in a purgeable cache, or uploads tied to a screen that gets closed.
* **Unfair lateness** — using the device clock or the completion time of a slow upload.
* **Time zone bugs** — fixed offsets or server-local deadlines.
* **Public file links** — submissions guessable or shareable outside the class.
* **Memory crashes** — decoding full-size photos on low-end phones.
* **Unscanned files** — malware uploaded as homework.
* **Over-trusting AI** — automated grades or "AI-written" accusations without human review.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Deadlines with `java.time`, the late policy and rubric scoring:

```kotlin
import java.time.Duration
import java.time.Instant
import java.time.LocalDateTime
import java.time.ZoneId

/** Illustrative policy: [percentPerDay] per started 24-hour period, capped at [capPercent]. */
data class LatePolicy(val percentPerDay: Int = 10, val capPercent: Int = 50)

/** Started days late: 1 minute late counts as 1 day; on time is 0. */
fun daysLate(due: Instant, submitted: Instant): Long {
    if (!submitted.isAfter(due)) return 0
    val minutes = Duration.between(due, submitted).toMinutes()
    return (minutes + 24 * 60 - 1) / (24 * 60)
}

fun penaltyPercent(days: Long, policy: LatePolicy): Int =
    minOf(days * policy.percentPerDay, policy.capPercent.toLong()).toInt()

/** Final score in tenths of a point, to avoid floating-point surprises. */
fun finalTenths(criterionPoints: List<Int>, penaltyPercent: Int): Int {
    val rawTenths = criterionPoints.sum() * 10
    return rawTenths * (100 - penaltyPercent) / 100
}

fun main() {
    val school = ZoneId.of("Asia/Kolkata")
    val due = LocalDateTime.of(2026, 12, 10, 23, 59).atZone(school).toInstant()
    println("due instant: $due")
    println("shown in Dubai: ${due.atZone(ZoneId.of("Asia/Dubai")).toLocalDateTime()}")

    val kabir = Instant.parse("2026-12-11T05:10:00Z")
    val days = daysLate(due, kabir)
    val penalty = penaltyPercent(days, LatePolicy())
    println("late by ${Duration.between(due, kabir)} → $days day(s), penalty $penalty%")

    val tenths = finalTenths(listOf(3, 4, 1), penalty)
    println("score: ${tenths / 10}.${tenths % 10} / 10")
    println("five days late → ${penaltyPercent(daysLate(due, due.plus(Duration.ofDays(5))), LatePolicy())}%")
}
```

Output:

```text
due instant: 2026-12-10T18:29:00Z
shown in Dubai: 2026-12-10T22:29
late by PT10H41M → 1 day(s), penalty 10%
score: 7.2 / 10
five days late → 50%
```

What happens internally:

* `atZone(school).toInstant()` consults the time zone database (tzdb) shipped with the JVM to find the offset in force on that date, then produces a UTC instant. On Android, `java.time` is available from API 26, or via core library desugaring on older versions.
* `Duration.between` subtracts two instants exactly; there is no calendar ambiguity because instants are on the UTC timeline.
* `(minutes + 1439) / 1440` is ceiling division: any part of a day counts as a started day.
* Scores are kept in tenths as integers: 80 tenths × 90 / 100 = 72 tenths = 7.2.

---

## 11. Dart Example

Planning chunks and resuming from the server's committed offset:

```dart
class Chunk {
  const Chunk(this.index, this.start, this.end);
  final int index;
  final int start; // inclusive
  final int end;   // exclusive
  int get length => end - start;
  @override
  String toString() => 'chunk $index: $start–$end ($length bytes)';
}

List<Chunk> planChunks(int totalBytes, int chunkBytes) => [
      for (var i = 0, start = 0; start < totalBytes; i++, start += chunkBytes)
        Chunk(i + 1, start, (start + chunkBytes < totalBytes) ? start + chunkBytes : totalBytes),
    ];

/// Chunks still to send, given the byte count the server has committed.
List<Chunk> remainingFrom(List<Chunk> plan, int committedBytes) =>
    plan.where((c) => c.end > committedBytes).toList();

void main() {
  const mib = 1024 * 1024;
  const total = 23 * mib;
  final plan = planChunks(total, 5 * mib);
  plan.forEach(print);

  const committed = 2 * 5 * mib; // chunks 1–2 committed before the drop
  final left = remainingFrom(plan, committed);
  final resumeBytes = left.fold<int>(0, (sum, c) => sum + c.length);
  print('resume from chunk ${left.first.index}: $resumeBytes bytes instead of $total');
}
```

Output:

```text
chunk 1: 0–5242880 (5242880 bytes)
chunk 2: 5242880–10485760 (5242880 bytes)
chunk 3: 10485760–15728640 (5242880 bytes)
chunk 4: 15728640–20971520 (5242880 bytes)
chunk 5: 20971520–24117248 (3145728 bytes)
resume from chunk 3: 13631488 bytes instead of 24117248
```

* The collection-`for` with two loop variables builds the plan in one list literal; the last chunk is clamped to the file size.
* `remainingFrom` trusts the **server's** committed offset, not the client's memory of what it sent: a chunk may have been sent but never committed.
* In a real uploader, each chunk is read from the file with `RandomAccessFile.setPosition` and `read`, so only one chunk is in memory at a time — never the whole 23 MiB in the Dart heap.

---

## 12. Android Example

Downscaling and compressing a photographed page without loading the full-size bitmap:

```kotlin
import android.content.ContentResolver
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import java.io.File
import java.io.FileOutputStream

/** Largest power-of-two sample size whose decoded long edge is still ≥ [targetLongEdge]. */
fun sampleSizeFor(width: Int, height: Int, targetLongEdge: Int): Int {
    var sample = 1
    while (maxOf(width, height) / (sample * 2) >= targetLongEdge) sample *= 2
    return sample
}

/**
 * Decodes [source] at reduced size, compresses to JPEG and writes [dest].
 * Must run off the main thread. Returns the output size in bytes.
 */
fun compressPage(resolver: ContentResolver, source: Uri, dest: File, targetLongEdge: Int = 1600, quality: Int = 80): Long {
    val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
    resolver.openInputStream(source)?.use { BitmapFactory.decodeStream(it, null, bounds) }
        ?: error("Cannot open $source")

    val options = BitmapFactory.Options().apply {
        inSampleSize = sampleSizeFor(bounds.outWidth, bounds.outHeight, targetLongEdge)
    }
    val bitmap = resolver.openInputStream(source)?.use { BitmapFactory.decodeStream(it, null, options) }
        ?: error("Cannot decode $source")

    val longEdge = maxOf(bitmap.width, bitmap.height)
    val scaled = if (longEdge > targetLongEdge) {
        val ratio = targetLongEdge.toFloat() / longEdge
        Bitmap.createScaledBitmap(bitmap, (bitmap.width * ratio).toInt(), (bitmap.height * ratio).toInt(), true)
    } else bitmap

    FileOutputStream(dest).use { out -> scaled.compress(Bitmap.CompressFormat.JPEG, quality, out) }
    if (scaled !== bitmap) scaled.recycle()
    bitmap.recycle()
    return dest.length()
}
```

What happens internally:

* With `inJustDecodeBounds = true`, `BitmapFactory` reads only the image header and fills `outWidth` and `outHeight` without allocating pixels.
* `inSampleSize = 2` decodes every second pixel in each direction (a quarter of the memory); for a 4,000 × 3,000 photo and a 1,600-pixel target, the sample size is 2, giving 2,000 × 1,500 ≈ 12 MB instead of ≈ 48 MB.
* `createScaledBitmap` then reaches exactly 1,600 on the long edge with filtering for readable handwriting.
* `dest` lives in `filesDir`, not `cacheDir`, so the OS won't delete it before the upload finishes. A WorkManager job with a network constraint then uploads it and deletes it after the server confirms.

---

## 13. Flutter Example

A submission status card that always tells the student where their work is:

```dart
import 'package:flutter/material.dart';

enum UploadPhase { savedOnDevice, uploading, waitingForNetwork, submitted, failed }

class SubmissionCard extends StatelessWidget {
  const SubmissionCard({
    super.key,
    required this.title,
    required this.phase,
    required this.progress,
    required this.dueLabel,
    this.onRetry,
  });

  final String title;
  final UploadPhase phase;
  final double progress; // 0.0–1.0
  final String dueLabel; // already formatted in the device's local time
  final VoidCallback? onRetry;

  String get _message => switch (phase) {
        UploadPhase.savedOnDevice => 'Saved on this phone. Upload starting…',
        UploadPhase.uploading => 'Uploading ${(progress * 100).round()}%',
        UploadPhase.waitingForNetwork => 'Saved. Will upload when you are back online.',
        UploadPhase.submitted => 'Submitted ✓',
        UploadPhase.failed => 'Upload failed. Your work is still saved.',
      };

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: Theme.of(context).textTheme.titleMedium),
            Text('Due $dueLabel'),
            const SizedBox(height: 8),
            if (phase == UploadPhase.uploading) LinearProgressIndicator(value: progress),
            Text(_message),
            if (phase == UploadPhase.failed && onRetry != null)
              TextButton(onPressed: onRetry, child: const Text('Try again')),
          ],
        ),
      ),
    );
  }
}
```

* A Dart 3 `switch` expression over an enum is checked for exhaustiveness: adding a new phase without a message is a compile error.
* The card separates **saved** from **submitted**. Students panic when they can't tell whether their work exists; "Saved on this phone" calms that fear before the upload finishes.
* The due date arrives pre-formatted for the device's zone (for example via `intl`'s `DateFormat` on a `DateTime.toLocal()`), so this widget never does time-zone maths.
* The widget is stateless; the upload service owns the phase and progress and rebuilds the card through whatever state management the app uses.

---

## 14. iOS Example

A background `URLSession` upload that continues after the app is suspended:

```swift
import Foundation

final class SubmissionUploader: NSObject, URLSessionTaskDelegate {
    static let shared = SubmissionUploader()

    private lazy var session: URLSession = {
        let config = URLSessionConfiguration.background(withIdentifier: "com.eduverse.submissions")
        config.isDiscretionary = false            // homework is time-sensitive
        config.sessionSendsLaunchEvents = true    // relaunch the app when uploads finish
        return URLSession(configuration: config, delegate: self, delegateQueue: nil)
    }()

    /// Uploads a processed file to a presigned URL. The file must stay on disk until completion.
    func upload(fileURL: URL, to presignedURL: URL, submissionId: String) {
        var request = URLRequest(url: presignedURL)
        request.httpMethod = "PUT"
        request.setValue("application/pdf", forHTTPHeaderField: "Content-Type")
        let task = session.uploadTask(with: request, fromFile: fileURL)
        task.taskDescription = submissionId       // survives app relaunch; maps task → submission
        task.resume()
    }

    func urlSession(_ session: URLSession, task: URLSessionTask,
                    didSendBodyData bytesSent: Int64, totalBytesSent: Int64, totalBytesExpectedToSend: Int64) {
        let fraction = Double(totalBytesSent) / Double(max(totalBytesExpectedToSend, 1))
        NotificationCenter.default.post(name: .submissionProgress, object: task.taskDescription, userInfo: ["fraction": fraction])
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: Error?) {
        guard let id = task.taskDescription else { return }
        if let error {
            print("upload \(id) failed: \(error.localizedDescription)")   // retry with a fresh presigned URL
        } else {
            print("upload \(id) done; call the API's complete endpoint")
        }
    }
}

extension Notification.Name {
    static let submissionProgress = Notification.Name("submissionProgress")
}
```

* A **background session** hands the transfer to a system daemon, so it continues while the app is suspended or even terminated by the system. Background sessions require `uploadTask(with:fromFile:)` — uploads from in-memory `Data` aren't supported.
* `taskDescription` persists with the task, letting the relaunched app match a finished upload to its submission.
* When the app is relaunched for background events, the app delegate's `application(_:handleEventsForBackgroundURLSession:completionHandler:)` must store the completion handler and call it after the delegate finishes processing.
* The singleton holds the session for the app's lifetime. The session keeps a strong reference to its delegate, which is fine here because both live for the whole process.

---

## 15. React Native Example

An upload hook with progress that aborts cleanly when the screen unmounts:

```tsx
import { useCallback, useEffect, useRef, useState } from 'react';

type Phase = 'idle' | 'uploading' | 'done' | 'failed';

export function usePresignedUpload() {
  const [phase, setPhase] = useState<Phase>('idle');
  const [progress, setProgress] = useState(0);
  const xhrRef = useRef<XMLHttpRequest | null>(null);

  const start = useCallback((fileUri: string, presignedUrl: string, mime: string) => {
    xhrRef.current?.abort();
    const xhr = new XMLHttpRequest();
    xhrRef.current = xhr;
    setPhase('uploading');
    setProgress(0);

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) setProgress(e.loaded / e.total);
    };
    xhr.onload = () => setPhase(xhr.status >= 200 && xhr.status < 300 ? 'done' : 'failed');
    xhr.onerror = () => setPhase('failed');

    xhr.open('PUT', presignedUrl);
    xhr.setRequestHeader('Content-Type', mime);
    xhr.send({ uri: fileUri, type: mime, name: 'submission' } as unknown as Blob);  // RN streams the file natively
  }, []);

  useEffect(() => () => {
    xhrRef.current?.abort();          // unmount: stop the transfer and its callbacks
    xhrRef.current = null;
  }, []);

  return { phase, progress, start };
}
```

What happens internally:

* React Native's networking layer reads the file from `fileUri` on the **native** side and streams it; the file's bytes never enter the Hermes JS heap. Only progress numbers cross back to JS.
* `xhr.upload.onprogress` fires as the native layer sends data, so the UI can show a real percentage.
* The effect's cleanup aborts the request when the component unmounts, so no callback later calls `setPhase` on a dead component.
* An upload tied to a screen stops when the screen closes. For homework that must finish regardless, hand the file to a native background uploader (WorkManager on Android, a background `URLSession` on iOS) and let the screen only observe progress.

---

## 16. FinTech Example

### PayFlow Merchant Document Uploads

When a small business signs up for PayFlow, it uploads identity and business documents from a phone. The pipeline is the assignment pipeline with stricter rules:

| Concern | Assignments | PayFlow onboarding documents |
| ------- | ----------- | ---------------------------- |
| Upload path | Presigned, resumable | Presigned, resumable, short URL expiry |
| Integrity | SHA-256 checksum | SHA-256 checksum plus tamper checks |
| Scanning | Malware scan | Malware scan, document quality checks |
| Encryption | At rest | At rest with tightly controlled keys; field-level for ID numbers |
| Access | Teacher of the section | Small, audited review team |
| Retention | School policy | Regulatory retention, then deletion |
| On-device processing | Crop and compress | Crop, glare detection, no lossy over-compression of ID text |

The idempotency lessons from payments apply to submissions too: the "complete upload" call carries the upload session ID, so a retried completion after a timeout can't create a duplicate submission ([Idempotency](../../05-fintech/idempotency/README.md)).

---

## 17. EdTech Example

| EduVerse feature | Design |
| ---------------- | ------ |
| Photo homework | Crop, downscale, compress, PDF; saved before upload |
| Uploads | Presigned URLs; resumable chunks for large files; background upload |
| Deadlines | Local time + school zone → instant; per-student overrides |
| Lateness | Server time at upload-session creation; completion grace period |
| Versions | Every resubmission is a new version |
| Grading | Rubrics; raw score and late penalty shown separately |
| Feedback | Annotations on page images; student and guardian notified |
| Parent view | Due dates, status and returned feedback for their child only |

<!-- diagram: diagrams/11-feedback-loop.mmd -->
```mermaid
flowchart TB
    G["teacher annotates<br/>page images"] --> F["rubric + comment"]
    F --> R["returned to student"]
    R --> N["student and guardian<br/>notified"]
    R --> S["resubmission<br/>if allowed"]
    S --> G
```

The 23:59 rush is the predictable peak: most submissions arrive in the last hours before a deadline. Presigned uploads keep it off the API servers, and notification reminders ("due in 3 hours") go out staggered, as described in [Notification System](../../08-system-design/notification-system/README.md).

---

## 18. AI Example

* **AI-suggested rubric levels.** A model can read a typed answer or OCR'd handwriting and suggest a level for each rubric criterion, quoting the evidence ("labels the cell wall and chloroplast correctly"). The teacher accepts or changes every grade; the grade is recorded as the teacher's, with an `ai_assisted` flag.
* **Measure disagreement.** Track how often teachers change AI suggestions per criterion. A rising disagreement rate means the model is drifting or the rubric is ambiguous.
* **Be careful with "AI-written" detection.** Tools that claim to detect AI-generated text are unreliable and can produce false accusations, with reports of disproportionate false positives for non-native English writers. Never penalise a student on a detector score alone; design assignments (drafts, oral follow-ups, in-class work) that make learning visible instead.
* **Feedback drafting.** AI can draft personalised feedback comments from the rubric scores, which the teacher edits before returning.
* **Children's work stays protected.** Send the minimum (the answer, not the student's name), use providers whose terms prohibit training on the data, and get school approval for AI processing of student work.

<!-- diagram: diagrams/12-ai-grading-loop.mmd -->
```mermaid
flowchart TB
    S["submission"] --> AI["model suggests levels<br/>with quoted evidence"]
    AI --> T["teacher reviews"]
    T -->|"accept"| G["grade recorded<br/>as teacher's"]
    T -->|"change"| G
    G --> M["disagreement rate<br/>monitored"]
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing homework submission for a classroom tool, you would store deadlines as instants with the class's time zone and show them in each device's local time. |
| **Teachmint** | If designing photo homework for students on low-end phones, you would downscale and compress pages on the device before a resumable upload. |
| **Physics Wallah** | If designing assignment uploads for very large batches, you would use presigned direct-to-storage uploads so the deadline rush never reaches API servers. |
| **Razorpay** | If designing merchant onboarding document uploads, you would combine presigned uploads with checksums, malware scanning and strict retention. |
| **Cashfree** | If designing a document-collection SDK, you would make the "complete upload" call idempotent with an upload session ID. |
| **Stripe** | If designing identity document capture in a mobile SDK, you would run quality checks on the device so users retake blurry photos before uploading. |

---

## 20. Architecture Insight

A Staff Engineer designs assignments around the **worst network and the busiest minute**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Upload path | Through API — simple auth | Presigned direct — scalable, needs completion step |
| Upload protocol | Single request — simple | Resumable chunks — survives drops |
| Processing | On server — consistent | On device — saves data, needs care with memory |
| Submission time | Upload completion — simple, unfair | Session creation + grace — fair |
| Resubmission | Overwrite — simple | Versions — evidence preserved |
| Grading assistance | Fully manual — slow | AI-suggested, teacher-confirmed — faster, needs monitoring |

How experienced teams apply this:

* **Save first, upload second**: work exists on the device before any network call.
* **Upload in the background**, independent of screens.
* **Decide lateness with server time**, recorded at the start of submission.
* **Store deadlines as instants plus zone IDs**.
* **Version submissions**, never overwrite.
* **Keep humans responsible for grades**, with AI as an assistant whose accuracy is measured.

Experienced engineers ask:

> "If the network drops at 23:58 with the upload at 90%, what does the student see, and is their work on time?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse uploads submissions through its API servers. Every school night between 21:00 and 23:59, about 2,000 students in a large school group submit photos over slow connections. API latency for **all** features spikes, some uploads time out, and students miss deadlines.

**Should the team:**

* **Option A** — Add more API servers and raise request timeouts so slow uploads can finish?
* **Option B** — Switch to presigned direct uploads to object storage (resumable for large files), with the API handling only "create upload" and "complete upload" calls, and record submission time at upload-session creation?

<!-- diagram: diagrams/13-upload-decision.mmd -->
```mermaid
flowchart TB
    Start["2,000 photo uploads<br/>between 21:00 and 23:59"] --> A
    Start --> B
    subgraph A["Option A — via API servers"]
        A1["every byte passes<br/>through app servers"] --> A2["servers tied up by<br/>slow 3G uploads"]
    end
    subgraph B["Option B — presigned direct"]
        B1["bytes go to<br/>object storage"] --> B2["API handles only<br/>small metadata calls"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A buys capacity, but each slow 3G upload holds a server connection (and often a worker) for minutes, so cost grows with the slowest users, not with the work done. Longer timeouts make it worse: stuck connections pile up and starve unrelated features like the timetable. Students still lose everything when an upload fails late.

Option B moves byte transfer to object storage, which is built to absorb many slow parallel uploads. API servers handle two small, fast calls per submission, so their latency stays flat during the rush. Resumable chunks bound the waste of each failure, and recording submission time when the upload session is created means a slow network no longer makes a student late. The cost is a little more client and server code for the completion and verification steps.

Production systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* Assignments and submissions are separate state machines; per-student overrides handle extensions.
* Photographed work is cropped, downscaled and compressed on the device, and saved before upload.
* Presigned URLs send bytes directly to object storage; resumable chunks survive network drops.
* Submission time is server time at upload-session creation, with a completion grace period.
* Deadlines are local times in the school's zone, stored as instants and displayed locally.
* Late penalties and rubric scores are simple integer formulas, shown separately for transparency.
* Submissions are versioned; AI can suggest grades, but teachers decide.

**Next chapters:** [Quiz Engine](../quiz-engine/README.md) · [Offline Learning](../offline-learning/README.md) · [Reliability](../../08-system-design/reliability/README.md)

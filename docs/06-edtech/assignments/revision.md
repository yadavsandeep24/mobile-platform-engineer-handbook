# Assignments — Revision Sheet

## Remember These Concepts

* Assignment (one per class) and submission (one per student) are separate state machines.
* Per-student due-date overrides handle extensions.
* On-device capture: crop, sample-decode, downscale, compress, PDF, save before upload.
* Presigned URLs send bytes straight to object storage; the API handles metadata.
* Resumable chunked uploads resume from the server's committed offset.
* Submission time = server time at upload-session creation, plus a completion grace period.
* Deadlines: local time + zone ID → instant; display in device local time.
* Late penalty: started days by ceiling division, percentage per day, capped.
* Resubmissions are new versions; nothing is overwritten.
* Background uploads (WorkManager, background URLSession), independent of screens.
* AI can suggest rubric levels; teachers decide; AI-writing detectors aren't evidence.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Submission | One student's response to an assignment |
| Due override | Personal deadline for one student |
| Presigned URL | Short-lived signed permission to upload or download one object |
| Resumable upload | Upload that continues from the committed offset |
| Committed offset | Bytes the server has durably stored |
| Instant | Exact point on the UTC timeline |
| Zone ID | Named time zone, e.g. Asia/Kolkata |
| Rubric | Criteria with levels and points |
| inSampleSize | Android decode-time downsampling factor |

## Key Formulas / Rules

```
chunks          = ceil(totalBytes / chunkBytes); last = total − (chunks − 1) × chunk
resume bytes    = total − committedOffset
days late       = ceil(minutesLate / 1440)        (0 if on time)
penalty         = min(days × perDay, cap)
final (tenths)  = raw × 10 × (100 − penalty) / 100
bitmap bytes    = width × height × 4   (ARGB_8888)
```

## Related Chapters

* [Attendance](../attendance/README.md) — the previous classroom workflow
* [Quiz Engine](../quiz-engine/README.md) — auto-graded assessment
* [Offline Sync](../../08-system-design/offline-sync/README.md) — durable local work and outboxes
* [Reliability](../../08-system-design/reliability/README.md) — retries, backoff and timeouts
* [Idempotency](../../05-fintech/idempotency/README.md) — safe "complete upload" retries

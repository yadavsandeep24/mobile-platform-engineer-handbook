# Video Learning — Revision Sheet

## Remember These Concepts

* Streaming delivers video; video learning measures and enriches it.
* Watch time (wall clock), furthest position (resume) and unique coverage (completion) differ.
* Track content-time ranges; close a range on pause, seek or end.
* Heartbeats: periodic plus on pause, seek, exit; persisted in an outbox.
* Merge intervals: sort by start, extend overlaps — O(n log n); idempotent.
* Resume point = latest by server order; completion = monotonic coverage.
* Cue points drive in-video quizzes; lower-bound binary search after seeks.
* Reviewed captions (WebVTT) and transcripts for accessibility, search, notes and AI.
* Paid access via server-issued, short-lived playback tokens; previews authorise only preview segments.
* Live classes for minors: watch-only defaults, filtered public chat, no student DMs, moderation.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Unique coverage | Content seconds played at least once |
| Watch time | Wall-clock seconds spent playing |
| Range | Contiguous stretch of content time played |
| Heartbeat | Periodic batch of watched ranges |
| Cue point | Content time that triggers an action |
| WebVTT | Caption file format with timed cues |
| Playback token | Short-lived credential to fetch media |
| Half-open interval | [start, end): includes start, excludes end |

## Key Formulas / Rules

```
coverage   = Σ (end − start) over merged intervals / duration
merge      sort by start; if next.start ≤ cur.end → cur.end = max(cur.end, next.end)
wall time  = Σ content length / playback rate
next cue   = lowerBound(cues, position)        O(log c)
heartbeats/s ≈ viewers / interval + viewers / mean time between events
```

## Related Chapters

* [Video Streaming](../../08-system-design/video-streaming/README.md) — delivery, ABR, DRM, live latency
* [Binary Search](../../03-algorithms/01-binary-search/README.md) — finding the next cue
* [Sorting](../../03-algorithms/02-sorting/README.md) — the step that makes interval merging work
* [Learning Management System](../lms/README.md) — completion and progress events
* [Offline Learning](../offline-learning/README.md) — downloading lessons

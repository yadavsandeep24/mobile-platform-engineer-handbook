# Video Learning

> **Volume 6 – EdTech**
>
> *"Pressing play is easy. Knowing whether anyone learned anything is the product."*

---

## 1. Introduction

Ravi opens a 20-minute EduVerse lecture on **Equations of Motion** at 9 pm. In the next half hour he:

* Watches the first five minutes at normal speed.
* Rewinds a minute to rewatch a derivation.
* Skips three minutes he thinks he already knows.
* Answers a quiz that pops up at 08:00.
* Pauses at 06:42 to write a note, and asks a doubt: "Why is *a* negative here?"
* Watches the last five minutes at 2× speed and closes the app.

Tomorrow his teacher's dashboard says the lesson is **85% complete**, with a gap from 07:00 to 10:00. Ravi's tablet offers to resume at the end, or to fill the gap.

How video gets from a server to his phone — encoding ladders, adaptive bitrate, CDNs, DRM — is covered in [Video Streaming](../../08-system-design/video-streaming/README.md). This chapter is about the **learning product** built on top of the player: measuring what was actually watched, interactive lessons, transcripts and notes, live classes, and paid access.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    R["Ravi opens<br/>20-min Motion lecture"] --> W["watches at 1× and 2×<br/>rewinds once, skips 3 min"]
    W --> Q["in-video quiz<br/>at 08:00"]
    Q --> N["timestamped note<br/>and a doubt"]
    N --> D["is the lesson<br/>complete?"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Distinguish watch time, furthest position and unique coverage, and choose the right one for each purpose.
* Track watched ranges with heartbeats and merge them into intervals in O(n log n).
* Design completion rules that resist skipping.
* Implement in-video quizzes with cue points and binary search.
* Use captions and transcripts for accessibility, search and notes.
* Design live-class interaction safely for minors.
* Gate paid lessons with server-issued playback tokens.

---

## 2. Why Did Video Learning Become Its Own Discipline?

### Recorded Lectures

Universities recorded lectures and distributed them on tapes, then DVDs, then websites. The video was a copy of the classroom: one long recording with no structure.

### Short, Structured Videos

Online learning platforms found that students engage better with **short videos** organised into lessons, with quizzes in between. Videos became content items in a course, tracked like any other item in the [LMS](../lms/README.md).

### The Measurement Problem

Once completion counted towards certificates, compliance training or teacher dashboards, "did they watch it?" mattered. Early systems marked a video complete when the player fired an "ended" event — which anyone could reach by dragging the seek bar to the end.

### Interactive and Live

Players gained chapters, captions, variable speed, in-video questions, notes and searchable transcripts. Live classes added chat, polls and raised hands, bringing classroom interaction to phones — and new safety concerns for children.

### Why Earlier Approaches Failed

* **"Ended" event = complete** — a seek to the end counted as watching.
* **Watch time as progress** — 30 minutes with the video paused in a background tab looked like diligence.
* **One giant video** — impossible to navigate, revise or search.
* **Unmoderated live chat** — unsafe for minors.

---

## 3. Problem Statement

> **How do we turn video playback into trustworthy learning signals and interactive study tools, on unreliable phones and networks, without violating students' privacy?**

### EduVerse

* Recorded lessons inside courses, with completion rules.
* In-video quizzes, chapters, captions, notes and doubts.
* Live classes for large batches.
* Downloads for offline viewing ([Offline Learning](../offline-learning/README.md)).

### PayFlow

* Paid courses offer a free preview; the rest needs a purchase.
* Access must be enforced on the server, not by hiding a button.

### Engineering Challenge

| Requirement | Why it is hard |
| ----------- | -------------- |
| Honest completion | Seeking, skipping, speed changes, background tabs |
| Reliable tracking | App kills, offline viewing, duplicate reports |
| Scale | Millions of heartbeats from concurrent viewers |
| Interactivity | Quizzes must fire at the right moment even after seeks |
| Accessibility | Captions, transcripts, screen readers, speed control |
| Live safety | Chat among minors needs moderation |
| Paid access | Preview limits must be enforced server-side |

Engineers must decide:

* Which metric means "complete"?
* How often does the player report progress, and in what shape?
* Where are watched ranges merged — device or server?
* What can students do in a live class, and who can see it?

---

## 4. Internal Working

### The Lesson Player

<!-- diagram: diagrams/02-player-features.mmd -->
```mermaid
flowchart TB
    P["lesson player"] --> C["chapters and<br/>transcript"]
    P --> S["speed 0.75×–2×<br/>with pitch correction"]
    P --> Q["in-video quizzes<br/>at cue points"]
    C ~~~ N["timestamped notes<br/>and doubts"]
    S ~~~ K["captions<br/>WebVTT"]
    Q ~~~ O["downloads<br/>for offline"]
    P --> N
    P --> K
    P --> O
```

The platform player (Media3 ExoPlayer on Android, `AVPlayer` on iOS, `video_player` in Flutter, `react-native-video` in React Native) handles decoding and adaptive streaming. The **lesson player** wraps it with learning features and a **tracker** that observes position changes.

### Three Different Metrics

<!-- diagram: diagrams/03-watch-vs-coverage.mmd -->
```mermaid
flowchart TB
    V["20-min lecture"] --> T["watch time<br/>wall clock spent"]
    V --> F["furthest position<br/>where they got to"]
    V --> U["unique coverage<br/>content seconds seen"]
    T --> T1["engagement"]
    F --> F1["resume point"]
    U --> U1["completion"]
```

| Metric | Definition | Use it for | Don't use it for |
| ------ | ---------- | ---------- | ---------------- |
| **Watch time** | Wall-clock seconds spent playing | Engagement, study-time reports | Completion (speed and rewinds distort it) |
| **Furthest position** | Highest position reached | Resume point | Completion (a seek reaches it instantly) |
| **Unique coverage** | Content seconds seen at least once | Completion | Engagement (rewatching doesn't add) |

Watching at 2× halves watch time but covers the same content. Rewinding adds watch time but no coverage. Seeking jumps the position without adding coverage.

### Tracking Watched Ranges

The tracker records **ranges** of content time actually played. A range starts when playback starts (or resumes after a seek) and ends at a pause, a seek, the end of the video, or a heartbeat boundary.

<!-- diagram: diagrams/04-heartbeat-pipeline.mmd -->
```mermaid
flowchart TB
    P["player position ticks"] --> R["collect watched range<br/>start → end"]
    R --> H["heartbeat every 30 s<br/>or on pause, seek, exit"]
    H --> O["local outbox"]
    O --> S["server merges<br/>into intervals"]
    S --> C["coverage %<br/>and resume point"]
```

* **Heartbeats** send the ranges collected so far every 30 seconds (illustrative), plus immediately on pause, seek, and exit.
* Each heartbeat has an ID and goes through a local outbox, so offline viewing is reported later ([Offline Sync](../../08-system-design/offline-sync/README.md)).
* Ranges are **content seconds**, not wall-clock seconds. The playback rate is reported separately for watch-time stats.

### Merging Intervals

The server (or the device, for instant UI) keeps a sorted list of non-overlapping intervals per `(student, video)`. New ranges merge in:

<!-- diagram: diagrams/05-interval-merge.mmd -->
```mermaid
flowchart TB
    A["ranges in any order"] --> S["sort by start"]
    S --> M{"next start ≤<br/>current end?"}
    M -->|"yes"| E["extend current end"]
    M -->|"no"| N["close current,<br/>start a new interval"]
    E --> M
    N --> M
```

Merging is **idempotent**: merging the same range twice changes nothing. That makes duplicate heartbeats harmless — a property worth more than any deduplication table.

### Resume Point vs Completion

<!-- diagram: diagrams/07-resume-vs-complete.mmd -->
```mermaid
flowchart TB
    E["student exits at 20:00"] --> R["resume point<br/>last position 20:00"]
    E --> C["coverage stays 85%"]
    R --> X["next open: offer<br/>resume or fill gap"]
    C --> X
```

The **resume point** is the last position (synced across devices with "latest by server order"). **Completion** comes only from coverage, and like all [LMS](../lms/README.md) progress, it is monotonic.

### In-Video Quizzes

**Cue points** are content times where something happens: a quiz, a "try this yourself" prompt, a chapter boundary. They're sorted by time. On each position tick, the player checks whether it has crossed the next cue.

<!-- diagram: diagrams/08-cue-points.mmd -->
```mermaid
flowchart TB
    P["position 07:58"] --> B["binary search<br/>cues 120 · 480 · 900"]
    B --> N["next cue 480 s"]
    N --> Q{"reached 480?"}
    Q -->|"yes"| Z["pause · show quiz"]
    Z --> A["answer → resume"]
```

After a seek, the next cue is found with **binary search** over the sorted cue list: O(log c). A policy decides whether seeking past a mandatory quiz is allowed or snaps back to it.

---

## 5. Video Learning Data Representation

| Table | Key columns |
| ----- | ----------- |
| `lesson_video` | `item_id`, `asset_id`, `duration_s`, `completion_rule` (e.g. coverage ≥ 0.9), `cues_json`, `captions_url` |
| `watch_intervals` | `student_id`, `item_id`, `intervals` (sorted `[start, end]` pairs), `covered_s`, `updated_at` |
| `watch_heartbeat` | `heartbeat_id`, `student_id`, `item_id`, `ranges_json`, `rate`, `wall_s`, `device_time` |
| `resume_point` | `student_id`, `item_id`, `position_s`, `server_seq` |
| `note` | `id`, `student_id`, `item_id`, `position_s`, `text` |
| `doubt` | `id`, `student_id`, `item_id`, `position_s`, `question`, `state` |

**Intervals as a compact array.** A student who watched a video straight through has one interval `[0, 1200]`. Even messy viewing rarely produces more than a few dozen intervals, so storing them as a small JSON array on one row is efficient.

**Captions** are stored as **WebVTT** files: a list of cues with start time, end time and text.

```text
WEBVTT

00:06:40.000 --> 00:06:44.500
So the final velocity is v equals u plus a t.
```

> **Runtime caveat:** Position callbacks arrive often — Media3 and `AVPlayer` can report many times per second. Don't allocate a new object or post a network request per tick. Extend the current range in place (two numbers) and only create objects at range boundaries and heartbeats. On React Native, this matters doubly: every progress event crosses from native to JS, so request progress events at a modest interval (for example every 250–1,000 ms).

---

## 6. Step-by-Step Execution

The lecture is **1,200 seconds** (20:00). The completion rule is **unique coverage ≥ 90%**.

**Step 1: First stretch.** Ravi plays from 0 to 300 s at 1×. Range **[0, 300]**. Wall clock: 300 s.

**Step 2: Rewind.** At 300 s he seeks back to 240 s and plays to 420 s. The seek closes the first range and opens **[240, 420]**. Wall clock: 180 s more.

**Step 3: Skip.** At 420 s he seeks forward to 600 s and plays to 900 s at 1×. Range **[600, 900]**. Wall clock: 300 s. (The quiz cue at 480 s is inside the skipped part; under this lesson's policy, the quiz is offered when he next reaches it, not forced.)

**Step 4: Speed up.** At 900 s he rewinds 20 s to 880 s, switches to 2× and plays to the end. Range **[880, 1200]**: 320 content seconds in 160 wall-clock seconds.

**Step 5: Merge.** Sort by start: [0, 300], [240, 420], [600, 900], [880, 1200].

* [0, 300] and [240, 420] overlap (240 ≤ 300) → **[0, 420]**.
* [600, 900] starts after 420 → new interval.
* [880, 1200] overlaps [600, 900] (880 ≤ 900) → **[600, 1200]**.

**Step 6: Coverage.** 420 + 600 = **1,020 s** of 1,200 → **85%**. Below 90%, so not complete.

<!-- diagram: diagrams/06-coverage-walkthrough.mmd -->
```mermaid
flowchart TB
    R["0–300 · 240–420<br/>600–900 · 880–1200"] --> M["merged: 0–420<br/>and 600–1200"]
    M --> C["420 + 600 = 1,020 s"]
    C --> P["1,020 ÷ 1,200 = 85%<br/>below 90% rule"]
    P --> G["show gap 07:00–10:00"]
```

**Step 7: The other metrics.** Watch time = 300 + 180 + 300 + 160 = **940 s** (15:40). Furthest position = **1,200 s**. An "ended event" rule would have marked the lesson complete; a watch-time rule would show 78% (940 ÷ 1,200) and reward nothing in particular.

**Step 8: Feedback.** The app shows the gap "07:00–10:00 not watched" and offers to play it. Ten minutes later he watches it at 1.5×; the new range [420, 600] merges everything into [0, 1200] → 100% → complete.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Extend current range on a tick | O(1) | Update one number |
| Merge n ranges from scratch | O(n log n) | Sorting dominates; the merge pass is O(n) |
| Insert one range into k sorted intervals | O(log k + m) | Binary search for position, then merge the m overlapping neighbours |
| Coverage | O(k) | Sum interval lengths (or keep a running total) |
| Next cue after a seek | O(log c) | Binary search over c sorted cue times |
| Transcript search | O(t) or index | Linear scan of t cues, or an inverted index for a course |

**Why sorting is needed:** ranges arrive in viewing order, not content order — a rewind produces a range that starts before the previous one. Once sorted by start, overlapping ranges are always adjacent, so one pass merges them.

**Best case:** a straight-through viewer produces one growing range; each heartbeat extends a single interval.

**Worst case:** a student who scrubs back and forth creates many small ranges; k stays small in practice because merged intervals coalesce.

---

## 8. Space Complexity

| Data | Grows with | Note |
| ---- | ---------- | ---- |
| Intervals per student per video | Gaps in viewing | Usually 1–10 pairs |
| Heartbeats | Viewing time ÷ heartbeat interval | Raw heartbeats kept briefly for debugging, then aggregated |
| Notes and doubts | Student actions | Small text |
| Captions | Video length | A few KB to tens of KB per lecture (approximate) |
| On-device tracker | One open range + unsent heartbeats | Bytes |

Heartbeat **volume** matters more than size. With 1 million concurrent viewers and a 30-second interval (illustrative), the backend receives about 33,000 heartbeats per second. Longer intervals, batching several videos' ranges into one request, and sending immediately only on pause, seek and exit keep this affordable. [Analytics](../../08-system-design/analytics/README.md) covers event pipelines at this scale.

---

## 9. Advantages and Risks

**Advantages of coverage-based tracking:**

* Completion reflects content actually played, not seeks or idle time.
* Duplicate and late heartbeats are harmless because merging is idempotent.
* Gaps can be shown to students and teachers.
* Speed changes are handled naturally (content time vs wall time).

**Risks:**

* **Playing isn't learning** — a video playing in a muted background tab still "covers" content. Pair coverage with quizzes.
* **Over-tracking** — second-by-second behavioural data about children, kept forever.
* **Heartbeat storms** — too-frequent reports overwhelming the backend.
* **Lost offline progress** — heartbeats not persisted before upload.
* **Forced quizzes** — blocking seeks frustrates revision; use policies per course.
* **Inaccessible content** — no captions or transcripts.
* **Unsafe live chat** — private messages between students and strangers.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Merging watched ranges and computing coverage and gaps:

```kotlin
/** A half-open range of content seconds [start, end). */
data class Span(val start: Int, val end: Int) {
    init { require(start <= end) }
    val length get() = end - start
}

/** Merges overlapping or touching spans. O(n log n) for the sort, then one pass. */
fun merge(spans: List<Span>): List<Span> {
    if (spans.isEmpty()) return emptyList()
    val sorted = spans.sortedBy { it.start }
    val out = mutableListOf(sorted.first())
    for (s in sorted.drop(1)) {
        val last = out.last()
        if (s.start <= last.end) out[out.lastIndex] = Span(last.start, maxOf(last.end, s.end))
        else out += s
    }
    return out
}

/** Unwatched parts of [0, duration). */
fun gaps(merged: List<Span>, duration: Int): List<Span> {
    val result = mutableListOf<Span>()
    var cursor = 0
    for (s in merged) {
        if (s.start > cursor) result += Span(cursor, s.start)
        cursor = maxOf(cursor, s.end)
    }
    if (cursor < duration) result += Span(cursor, duration)
    return result
}

fun mmss(seconds: Int) = "%02d:%02d".format(seconds / 60, seconds % 60)

fun main() {
    val duration = 1200
    val ravi = listOf(Span(0, 300), Span(240, 420), Span(600, 900), Span(880, 1200))
    val merged = merge(ravi)
    val covered = merged.sumOf { it.length }
    println("merged: $merged")
    println("coverage: $covered s = ${covered * 100 / duration}%")
    println("gaps: " + gaps(merged, duration).joinToString { "${mmss(it.start)}–${mmss(it.end)}" })

    val after = merge(merged + Span(420, 600) + Span(420, 600))   // duplicate heartbeat
    println("after filling the gap: $after → ${after.sumOf { it.length } * 100 / duration}%")
}
```

Output:

```text
merged: [Span(start=0, end=420), Span(start=600, end=1200)]
coverage: 1020 s = 85%
gaps: 07:00–10:00
after filling the gap: [Span(start=0, end=1200)] → 100%
```

What happens internally:

* `sortedBy` copies and sorts the list (TimSort, O(n log n)). Because ranges arrive in viewing order, rewinds make the input unsorted, which is why the sort is needed.
* Using half-open ranges `[start, end)` means touching ranges like `[0, 420)` and `[420, 600)` merge cleanly (`420 <= 420`) and lengths are simply `end − start`.
* Merging the same span twice yields the same result, so duplicate heartbeats can't inflate coverage.
* `data class` gives readable `toString` and value equality for tests; each `Span` is a small object, fine for a few dozen intervals.

---

## 11. Dart Example

Finding the next in-video quiz with binary search, including after seeks:

```dart
class Cue {
  const Cue(this.atSecond, this.quizId);
  final int atSecond;
  final String quizId;
}

/// Index of the first cue with atSecond >= position (cues sorted by time). O(log c).
int lowerBound(List<Cue> cues, int position) {
  var lo = 0, hi = cues.length;
  while (lo < hi) {
    final mid = (lo + hi) >> 1;
    if (cues[mid].atSecond < position) {
      lo = mid + 1;
    } else {
      hi = mid;
    }
  }
  return lo;
}

class CueScheduler {
  CueScheduler(this.cues);
  final List<Cue> cues;
  final Set<String> answered = {};
  int _next = 0;

  /// Called after a seek: re-find the next cue from the new position.
  void seekTo(int position) => _next = lowerBound(cues, position);

  /// Called on each position tick; returns a cue to show, if one was just reached.
  Cue? onTick(int position) {
    while (_next < cues.length && cues[_next].atSecond <= position) {
      final cue = cues[_next++];
      if (!answered.contains(cue.quizId)) return cue;
    }
    return null;
  }
}

void main() {
  final scheduler = CueScheduler(const [Cue(120, 'q1'), Cue(480, 'q2'), Cue(900, 'q3')]);
  print(scheduler.onTick(121)?.quizId);   // reached 02:00
  scheduler.answered.add('q1');
  scheduler.seekTo(600);                  // skipped past q2
  print(scheduler.onTick(601)?.quizId);   // nothing yet
  print(scheduler.onTick(900)?.quizId);   // reached 15:00
  scheduler.seekTo(470);                  // rewound before q2
  print(scheduler.onTick(480)?.quizId);   // q2 now fires
}
```

Output:

```text
q1
null
q3
q2
```

* `lowerBound` is the classic binary search for the first element not less than the target; see [Binary Search](../../03-algorithms/01-binary-search/README.md). With three cues it hardly matters, but long lectures with many prompts and frequent seeks benefit.
* Between seeks, the scheduler just advances an index, O(1) per tick.
* Seeking past a cue skips it under this permissive policy; rewinding before it brings it back. A compliance course could instead refuse seeks beyond the first unanswered mandatory cue.
* `answered` prevents showing a quiz again after the student has answered it.

---

## 12. Android Example

A player-agnostic tracker that turns position ticks into ranges and flushes them when the app goes to the background:

```kotlin
import androidx.lifecycle.DefaultLifecycleObserver
import androidx.lifecycle.LifecycleOwner
import java.util.UUID

data class WatchedRange(val startS: Int, val endS: Int)
data class Heartbeat(val id: String, val itemId: String, val ranges: List<WatchedRange>, val rate: Float)

/** Persists heartbeats to the local outbox; a sync worker uploads them. */
fun interface HeartbeatSink {
    fun enqueue(heartbeat: Heartbeat)
}

class WatchTracker(
    private val itemId: String,
    private val sink: HeartbeatSink,
) : DefaultLifecycleObserver {
    private val closed = mutableListOf<WatchedRange>()
    private var openStart: Int? = null
    private var lastPos = 0
    var rate = 1f

    /** Feed from the player's position updates while playing (e.g. every 500 ms). */
    fun onPlayingAt(positionS: Int) {
        if (openStart == null) openStart = positionS
        lastPos = positionS
    }

    /** Call on pause, seek start, or end of media. */
    fun closeRange() {
        val start = openStart ?: return
        if (lastPos > start) closed += WatchedRange(start, lastPos)
        openStart = null
    }

    /** Periodic (every 30 s) and on lifecycle stop. */
    fun flush() {
        val wasOpen = openStart != null
        closeRange()
        if (closed.isNotEmpty()) {
            sink.enqueue(Heartbeat(UUID.randomUUID().toString(), itemId, closed.toList(), rate))
            closed.clear()
        }
        if (wasOpen) openStart = lastPos          // keep tracking if still playing
    }

    override fun onStop(owner: LifecycleOwner) = flush()   // app backgrounded or screen left
}
```

What happens internally:

* The tracker stores only two integers per open range; position ticks don't allocate, which matters when the player reports several times a second.
* With Media3, you'd call `onPlayingAt(player.currentPosition / 1000)` from a periodic handler while `player.isPlaying`, `closeRange()` from `Player.Listener.onIsPlayingChanged(false)` and `onPositionDiscontinuity` (seeks), and set `rate` from `onPlaybackParametersChanged`.
* Registering the tracker with `lifecycle.addObserver(tracker)` makes `onStop` flush pending ranges when the user leaves, so a swipe-away never loses the last 29 seconds.
* `HeartbeatSink` writes to Room in a transaction with an outbox row; the server merges ranges idempotently, so a heartbeat uploaded twice is harmless.

---

## 13. Flutter Example

Drawing watched intervals on the progress bar so students can see their gaps:

```dart
import 'package:flutter/material.dart';

class WatchedBar extends StatelessWidget {
  const WatchedBar({super.key, required this.intervals, required this.durationS, required this.positionS});
  final List<(int, int)> intervals; // merged [start, end) in seconds
  final int durationS;
  final int positionS;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final covered = intervals.fold<int>(0, (sum, r) => sum + (r.$2 - r.$1));
    return Semantics(
      label: 'Watched ${(covered * 100 / durationS).round()} percent of the lesson',
      child: CustomPaint(
        size: const Size(double.infinity, 8),
        painter: _WatchedPainter(intervals, durationS, positionS, scheme.surfaceContainerHighest, scheme.primary, scheme.onSurface),
      ),
    );
  }
}

class _WatchedPainter extends CustomPainter {
  _WatchedPainter(this.intervals, this.durationS, this.positionS, this.track, this.watched, this.head);
  final List<(int, int)> intervals;
  final int durationS;
  final int positionS;
  final Color track, watched, head;

  @override
  void paint(Canvas canvas, Size size) {
    double x(int s) => size.width * s / durationS;
    canvas.drawRect(Offset.zero & size, Paint()..color = track);
    final paint = Paint()..color = watched;
    for (final (start, end) in intervals) {
      canvas.drawRect(Rect.fromLTRB(x(start), 0, x(end), size.height), paint);
    }
    canvas.drawRect(Rect.fromLTWH(x(positionS) - 1, 0, 2, size.height), Paint()..color = head);
  }

  @override
  bool shouldRepaint(_WatchedPainter old) =>
      old.positionS != positionS || old.intervals != intervals || old.durationS != durationS;
}
```

* Dart 3 **records** `(int, int)` hold each interval without a class; the `for (final (start, end) in ...)` pattern destructures them.
* `CustomPainter` draws directly on the canvas — one rectangle per interval — which is far cheaper than a widget per segment.
* `shouldRepaint` returns true only when inputs change, so the bar doesn't repaint on unrelated rebuilds. Pass a new list when intervals change (immutable updates), because the comparison is by identity.
* Colours come from the theme, so the bar works in dark mode, and the `Semantics` label gives screen-reader users the same information as the coloured gaps.

---

## 14. iOS Example

Observing `AVPlayer` time and turning it into watched ranges, with a correctly removed observer:

```swift
import AVFoundation

final class AVWatchTracker {
    private let player: AVPlayer
    private var timeObserver: Any?
    private var openStart: Double?
    private var lastPosition: Double = 0
    private(set) var ranges: [(start: Double, end: Double)] = []

    init(player: AVPlayer) {
        self.player = player
        let interval = CMTime(seconds: 0.5, preferredTimescale: 600)
        timeObserver = player.addPeriodicTimeObserver(forInterval: interval, queue: .main) { [weak self] time in
            self?.tick(time.seconds)
        }
    }

    private func tick(_ position: Double) {
        guard player.timeControlStatus == .playing else { closeRange(); return }
        if let start = openStart, position < lastPosition || position - lastPosition > 2 {
            // jumped backwards or forwards: a seek happened between ticks
            ranges.append((start, lastPosition))
            openStart = position
        } else if openStart == nil {
            openStart = position
        }
        lastPosition = position
    }

    func closeRange() {
        guard let start = openStart else { return }
        if lastPosition > start { ranges.append((start, lastPosition)) }
        openStart = nil
    }

    deinit {
        if let timeObserver { player.removeTimeObserver(timeObserver) }
    }
}
```

* `addPeriodicTimeObserver` returns an opaque token that **must** be passed to `removeTimeObserver` on the same player; forgetting it keeps the closure alive and firing.
* The closure captures `[weak self]`. The player retains the observer block; if the block retained the tracker strongly and the tracker retained the player, neither would ever be freed — a classic retain cycle.
* A jump of more than 2 seconds between half-second ticks (or any backward move) means a seek, which closes the current range. At 2× speed, 0.5 s ticks advance about 1 s of content, safely under the threshold.
* Positions are content time (`CMTime` of the item), so speed changes don't distort coverage; `player.rate` is reported separately for watch-time stats.

---

## 15. React Native Example

Batching progress events into heartbeats, flushing on background and unmount:

```tsx
import { useEffect, useRef } from 'react';
import { AppState } from 'react-native';

type Range = { start: number; end: number };
type Send = (itemId: string, ranges: Range[]) => void;   // writes to a persistent outbox

export function useWatchHeartbeats(itemId: string, send: Send, intervalMs = 30_000) {
  const closed = useRef<Range[]>([]);
  const open = useRef<{ start: number; last: number } | null>(null);

  const closeRange = () => {
    const o = open.current;
    if (o && o.last > o.start) closed.current.push({ start: o.start, end: o.last });
    open.current = null;
  };

  const flush = () => {
    const wasOpen = open.current;
    closeRange();
    if (closed.current.length > 0) {
      send(itemId, closed.current);
      closed.current = [];
    }
    if (wasOpen) open.current = { start: wasOpen.last, last: wasOpen.last };
  };

  /** Wire to the player's onProgress (e.g. progressUpdateInterval = 500 ms). */
  const onProgress = (positionS: number, playing: boolean) => {
    if (!playing) return closeRange();
    const o = open.current;
    if (!o) open.current = { start: positionS, last: positionS };
    else if (positionS < o.last || positionS - o.last > 2) {           // seek detected
      closeRange();
      open.current = { start: positionS, last: positionS };
    } else o.last = positionS;
  };

  useEffect(() => {
    const timer = setInterval(flush, intervalMs);
    const sub = AppState.addEventListener('change', (s) => { if (s !== 'active') flush(); });
    return () => {
      clearInterval(timer);
      sub.remove();
      flush();                       // leaving the lesson: send what we have
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [itemId, intervalMs]);

  return { onProgress, onSeek: closeRange, onEnd: flush };
}
```

What happens internally:

* Ranges live in `useRef`, so updating them on every progress event doesn't re-render the component. Only heartbeats cause work, and they don't touch React state at all.
* The cleanup clears the interval, removes the `AppState` listener and flushes the final ranges. Without it, a closed lesson would keep a timer running and lose its last ranges.
* Each progress event crosses from the native player to JS; choosing a 500 ms progress interval rather than the fastest available keeps that bridge traffic modest in both the old bridge and the New Architecture.
* `send` should persist to a native-backed store (SQLite or MMKV) before returning, so heartbeats survive the JS context being torn down.

---

## 16. FinTech Example

### Paid Lessons and Previews

Hiding the play button isn't access control: the video URL can be copied. EduVerse enforces access when it issues **playback tokens**:

<!-- diagram: diagrams/12-paid-preview.mmd -->
```mermaid
flowchart TB
    O["open paid lesson"] --> E{"entitlement?"}
    E -->|"yes"| F["token for full<br/>playlist · 15 min"]
    E -->|"no"| P["token for preview<br/>first 2 min only"]
    P --> B["paywall at 02:00<br/>PayFlow checkout"]
```

1. The app asks for a playback session for a lesson.
2. The server checks the entitlement granted by PayFlow ([LMS §16](../lms/README.md#16-fintech-example)).
3. With an entitlement, it returns a short-lived signed URL (or DRM licence) for the full playlist.
4. Without one, it returns a token that only authorises the **preview segments** (for example the first two minutes), and the player shows a paywall at 02:00 with PayFlow checkout.
5. After purchase, the webhook grants the entitlement, and the next playback session returns the full token.

| Concern | Rule |
| ------- | ---- |
| Preview limit | Enforced by which segments the token authorises, not by the player stopping |
| Token lifetime | Short (minutes), refreshed while playing |
| Refunds | Revoke the entitlement; new tokens are refused, cached segments expire |
| Sharing | Tokens bound to the user session; concurrent-stream limits per account |
| Children | A parent purchases; the child's profile receives the entitlement |

The same pattern protects any paid digital good: the server decides what each token can unlock.

---

## 17. EdTech Example

| EduVerse feature | Design |
| ---------------- | ------ |
| Completion | Unique coverage ≥ 90% (per course setting), plus the lesson quiz |
| Tracking | Ranges in content time; heartbeats every 30 s and on pause, seek, exit; outbox |
| Resume | Last position, latest by server order across devices |
| In-video quizzes | Cue points with binary search; per-course seek policy |
| Captions | Reviewed captions in WebVTT; multiple languages |
| Transcript | Searchable, tap to jump; used by notes and the AI tutor |
| Notes and doubts | Timestamped; doubts routed to teachers or the AI tutor |
| Live classes | Low-latency stream; filtered chat; polls; teacher-approved audio |

<!-- diagram: diagrams/09-transcript-search.mmd -->
```mermaid
flowchart TB
    V["lecture audio"] --> T["speech-to-text<br/>reviewed captions"]
    T --> W["WebVTT cues<br/>start · end · text"]
    W --> C["captions on screen"]
    W --> S["search 'acceleration'<br/>→ jump to 06:42"]
```

<!-- diagram: diagrams/11-notes-doubts.mmd -->
```mermaid
flowchart TB
    P["pause at 06:42"] --> N["note: 'v = u + at'<br/>stored with timestamp"]
    P --> D["doubt: 'why is a<br/>negative here?'"]
    D --> T["teacher or AI tutor<br/>sees transcript window"]
    N --> R["revision list<br/>tap to jump back"]
```

**Live classes for minors.** Chat is filtered for profanity and personal information (phone numbers, addresses), there are no private messages between students, moderators can mute or remove participants, and students' cameras and microphones are off unless the teacher enables them. Recordings of live classes that include children's voices or faces need clear consent and retention rules. Streaming latency choices (LL-HLS for large batches, WebRTC for small interactive groups) are covered in [Video Streaming](../../08-system-design/video-streaming/README.md).

<!-- diagram: diagrams/10-live-class.mmd -->
```mermaid
flowchart TB
    T["teacher streams"] --> V["students watch<br/>low-latency stream"]
    V --> C["chat · filtered<br/>no private DMs"]
    V --> P["polls · aggregated"]
    V --> H["raise hand<br/>teacher approves audio"]
    C --> M["moderators can mute<br/>and remove"]
```

---

## 18. AI Example

* **Captions and transcripts.** Speech recognition produces draft captions in minutes; a human review pass fixes technical terms ("Newton" vs "new ton") before they are published, because wrong captions mislead students who rely on them.
* **Auto-chapters and summaries.** Models segment a lecture into chapters from the transcript and generate summaries, which teachers approve. Chapters make revision and navigation far easier on small screens.
* **Doubts with context.** When Ravi asks "Why is *a* negative here?" at 06:42, the [AI Tutor](../ai-tutor/README.md) receives the transcript around that moment and the lesson's learning objectives, so its answer is grounded in what the teacher actually said.
* **Search inside lessons.** Embeddings of transcript chunks let students search "where does she explain deceleration?" across a whole course and jump to the moment.
* **Learning signals, carefully.** Coverage gaps and repeated rewinds of the same segment are useful signals for the [Recommendation System](../recommendation-system/README.md) ("students often rewatch 06:30–07:30 — consider a clearer explanation"). Aggregate such signals across students for teachers; don't build fine-grained attention profiles of individual children.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Physics Wallah** | If designing recorded lectures for exam preparation, you would track unique coverage from heartbeat ranges and show students the gaps they skipped. |
| **Teachmint** | If designing live classes for schools, you would disable private chat between students and give teachers mute, remove and approve-to-speak controls. |
| **Google** | If designing captions for educational video at scale, you would generate drafts with speech recognition and publish after human review for technical vocabulary. |
| **Razorpay** | If designing payments for paid video courses, you would grant entitlements from webhooks and let the video service issue tokens only for entitled lessons. |
| **Stripe** | If designing subscriptions for a video learning platform, you would revoke playback by refusing new short-lived tokens when a subscription ends. |
| **Paytm** | If designing a pay-per-lesson flow in a wallet app, you would unlock content only after server confirmation, never from the client's success screen. |

---

## 20. Architecture Insight

A Staff Engineer separates **playback** (a solved problem, use the platform player) from **learning measurement** (the product's real differentiator).

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Completion signal | "Ended" event — trivial, gameable | Unique coverage — honest, needs merging |
| Heartbeat frequency | Frequent — precise, expensive | Periodic + on events — cheap, slightly coarser |
| Merge location | Device only — instant, can diverge | Server authoritative + device preview — consistent |
| Quiz enforcement | Forced cues — compliance | Optional cues — free revision |
| Access control | Client-side hiding — easy, insecure | Server-issued tokens — secure |
| Data granularity | Second-by-second per child — rich, invasive | Intervals + aggregates — enough, respectful |

How experienced teams apply this:

* **Track content-time ranges**, not wall-clock or positions.
* **Merge idempotently**, so duplicates and late heartbeats are safe.
* **Batch heartbeats** and send on pause, seek and exit.
* **Use the platform player** and observe it; don't reimplement playback.
* **Make lessons accessible**: reviewed captions, transcripts, speed control.
* **Enforce access with tokens**, and keep tracking data proportionate.

Experienced engineers ask:

> "If a student drags the seek bar to the end, what does the teacher's dashboard say?"

---

## 21. Design Decision Lab

**Scenario:** A school uses EduVerse for mandatory safety-training videos, and completion is reported to the school board. Today, a video is marked complete when the player reports reaching the end. Teachers notice students "completing" a 20-minute video in 30 seconds.

**Should the team:**

* **Option A** — Keep the "reached the end" rule, but disable the seek bar for these videos?
* **Option B** — Mark completion from unique coverage (merged watched ranges ≥ 90%), keep seeking allowed, show students their gaps, and add a short end-of-video quiz?

<!-- diagram: diagrams/13-completion-decision.mmd -->
```mermaid
flowchart TB
    Start["compliance course<br/>must prove watching"] --> A
    Start --> B
    subgraph A["Option A — reached the end"]
        A1["seek to 19:59"] --> A2["marked complete<br/>without watching"]
    end
    subgraph B["Option B — unique coverage ≥ 90%"]
        B1["merge watched<br/>intervals"] --> B2["skips visible,<br/>gaps shown"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A blocks the obvious trick but punishes honest students: they can't rewind to rewatch a confusing part or skip back after an interruption, and accessibility suffers for those who need to review. It also stays fragile — any client that reports "ended" (a modified app, a bug after a seek) still completes the video, because the rule depends on a single client event.

Option B measures what matters: which content seconds were actually played. Seeking stays free, but skipping shows up as a gap, which the app highlights so the student can fill it. Because merging is done on the server from content-time ranges, duplicate or replayed heartbeats can't inflate coverage. The quiz adds evidence of attention that coverage alone can't give. The cost is the tracker and interval storage — both small.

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

* Video learning is the product layer above streaming: measurement, interactivity, accessibility and access.
* Watch time, furthest position and unique coverage answer different questions; completion uses coverage.
* Players report content-time ranges in batched heartbeats through an outbox.
* Sorting and merging intervals gives coverage in O(n log n); merging is idempotent.
* Cue points drive in-video quizzes; binary search finds the next cue after a seek.
* Reviewed captions and transcripts power accessibility, search, notes and AI doubts.
* Paid access is enforced by server-issued playback tokens; live classes for minors need strict moderation.

**Next chapters:** [Offline Learning](../offline-learning/README.md) · [Video Streaming](../../08-system-design/video-streaming/README.md) · [AI Tutor](../ai-tutor/README.md)

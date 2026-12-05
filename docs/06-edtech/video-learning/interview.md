# Video Learning — Interview Questions

## Beginner

1. What is the difference between watch time and unique coverage?
2. Why is "the video reached the end" a poor completion rule?
3. What is a heartbeat in video tracking?
4. Why do learning videos need captions and transcripts?
5. What is an in-video quiz, and how is it triggered?

## Intermediate

1. How do you compute unique coverage from watched ranges, and what is the complexity?
2. How do you handle playback speed in tracking?
3. How do you find the next cue point after a seek?
4. How do you keep the resume position consistent across a phone and a tablet?
5. How do you design heartbeats so that duplicates and offline viewing are safe?

## Senior

1. How would you enforce paid access and free previews for lesson videos?
2. Design the client-side tracker for Android and iOS so it is accurate and cheap.
3. How do you design live classes safely for school students?
4. How do you size the heartbeat backend for a million concurrent viewers?
5. What learning-analytics signals would you derive from video, and what privacy limits would you set?

## Staff Engineer

1. Design EduVerse's video learning platform on top of an existing streaming stack.
2. Teachers say coverage numbers differ between Android and iOS. How do you investigate and prevent this?
3. How would you introduce AI-generated chapters, captions and summaries responsibly?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between watch time and unique coverage?

**Answer**

Watch time is how long the student spent playing the video, measured on a clock. Unique coverage is how much of the video's content was played at least once. Watching at 2× halves watch time without changing coverage, and rewinding adds watch time without adding coverage. Coverage is the right measure for completion; watch time is better for engagement or study-time reports.

---

### Q2. Why is "the video reached the end" a poor completion rule?

**Answer**

A student can drag the seek bar to the last second and the player reports that it reached the end, even though almost nothing was watched. The rule depends on a single client event, so bugs or modified apps can also trigger it. Measuring unique coverage — which content seconds were actually played — reflects real viewing, and skipped parts show up as gaps.

---

### Q3. What is a heartbeat in video tracking?

**Answer**

A heartbeat is a small periodic report from the player to the server, for example every 30 seconds, plus immediately on pause, seek and exit. It contains the ranges of the video watched since the last heartbeat and the playback speed. The server merges these ranges into the student's record. Batching reports this way keeps network and server load reasonable compared with sending every position update.

---

### Q4. Why do learning videos need captions and transcripts?

**Answer**

Captions make videos accessible to deaf and hard-of-hearing students and help students watching in noisy places or in a second language. Transcripts let students read, search and jump to the moment a topic was explained, which helps revision. They also give AI features and notes precise text to work with. Captions should be reviewed, because automatic speech recognition often mishears technical terms.

---

### Q5. What is an in-video quiz, and how is it triggered?

**Answer**

It's a question that appears at a specific moment in the video to check understanding, like "What is the acceleration here?" at 08:00. The moment is stored as a cue point. The player watches its position and, when it reaches the cue's time, pauses and shows the question. After the student answers, playback continues.

---

## Intermediate

### Q1. How do you compute unique coverage from watched ranges, and what is the complexity?

**Answer**

Treat each range as a half-open interval of content seconds. Sort ranges by start, then walk them: if a range starts at or before the current interval's end, extend the end to the maximum; otherwise close the current interval and start a new one. Sum the merged lengths and divide by the duration. Sorting costs O(n log n) and the pass O(n). For incremental updates, keep intervals sorted and insert each new range with a binary search plus a merge of its overlapping neighbours.

---

### Q2. How do you handle playback speed in tracking?

**Answer**

Record ranges in **content time** — the position within the video — not wall-clock time. Then a stretch watched at 2× produces the same range as at 1×, and coverage is unaffected. Report the playback rate and wall-clock seconds separately for engagement statistics. Seek detection must account for speed: at 2×, position advances about twice as fast between ticks, so the "jump" threshold needs headroom.

---

### Q3. How do you find the next cue point after a seek?

**Answer**

Keep cues sorted by time and run a lower-bound binary search for the first cue at or after the new position: O(log c). Store that index; on each tick, check only whether the position has reached `cues[next]` and advance the index when it fires, which is O(1). A policy then decides what skipped cues mean — skipped silently, offered later, or blocking the seek for compliance courses.

---

### Q4. How do you keep the resume position consistent across a phone and a tablet?

**Answer**

Store the resume position on the server with a server-assigned sequence or timestamp and resolve conflicts as "latest by server order". The client reports its position on pause, exit and in heartbeats. When the student opens the lesson on another device, it fetches the latest position. Unlike coverage, the resume point can move backwards — rewatching an earlier section is legitimate — so it shouldn't use max-position-wins. The app can also offer "resume at 20:00 or fill the gap at 07:00".

---

### Q5. How do you design heartbeats so that duplicates and offline viewing are safe?

**Answer**

Give each heartbeat a client-generated ID and persist it to a local outbox before sending, so offline viewing is reported when the device reconnects. Make the server operation idempotent by design: merging the same interval twice changes nothing, so even without deduplication, duplicates can't inflate coverage. Keep completion monotonic, so a late heartbeat can never reduce it. Rate-limit and validate ranges (within the video's duration, plausible against wall-clock time) to reject garbage.

---

## Senior

### Q1. How would you enforce paid access and free previews for lesson videos?

**Answer**

Access is enforced when the server issues playback credentials, never by the client hiding buttons. The playback API checks the student's entitlement (granted from verified payment webhooks). Entitled users get a short-lived signed URL or DRM licence for the full playlist; others get one authorising only the preview segments. Tokens are refreshed while playing, bound to the session, and refused after a refund or expiry; concurrent-stream limits prevent account sharing. The player shows a paywall at the preview boundary and launches checkout. Signals: token denials, preview-to-purchase conversion, and suspicious concurrent streams.

---

### Q2. Design the client-side tracker for Android and iOS so it is accurate and cheap.

**Answer**

Observe the platform player rather than replacing it: Media3's `Player.Listener` callbacks (`onIsPlayingChanged`, `onPositionDiscontinuity`, `onPlaybackParametersChanged`) plus a periodic position read on Android; `addPeriodicTimeObserver` and `timeControlStatus` on iOS, with the observer removed in `deinit` and a weak capture. Keep one open range as two numbers; close it on pause, seek or end. Detect seeks from discontinuity callbacks or position jumps. Flush heartbeats every 30 seconds and on lifecycle stop or app background, writing to a local outbox. Avoid per-tick allocation and network calls. Test with scripted sessions (seek, speed change, background, kill) and compare with server-computed coverage.

---

### Q3. How do you design live classes safely for school students?

**Answer**

Default students to watch-only: cameras and microphones off, audio enabled only when the teacher approves a raised hand. Chat is public to the class, filtered for profanity and personal data like phone numbers, with no private messages between students; moderators can mute and remove. Only enrolled students can join, through authenticated, short-lived room tokens, so links can't be shared with strangers. Recordings that include students need consent and retention limits. Provide reporting tools, keep moderation logs, and design for the teacher to manage the room easily on a tablet.

---

### Q4. How do you size the heartbeat backend for a million concurrent viewers?

**Answer**

At one heartbeat per 30 seconds, one million viewers produce about 33,000 requests per second on average, more during spikes like the end of a live class. Reduce it by batching (one request carries ranges for the current video plus any queued offline ones), sending immediately only on pause, seek and exit, and lengthening the interval when the device is on a poor network. Make the ingestion endpoint cheap: validate, append to a stream, and acknowledge; merge intervals asynchronously keyed by `(student, video)`. Partition by student. Clients back off on errors with jitter. Load-test and alert on ingestion lag.

---

### Q5. What learning-analytics signals would you derive from video, and what privacy limits would you set?

**Answer**

Useful signals: coverage and gaps per student (for completion), drop-off curves per video (where students stop), rewatch hotspots (confusing segments), speed usage and in-video quiz accuracy. Most of these are valuable as **aggregates** for teachers and content creators. Limits: no second-by-second attention profiles of individual children, no camera-based attention tracking, short retention for raw heartbeats (aggregate then delete), minimum group sizes for dashboards, and no use of viewing data for advertising. Document the purpose of each signal and review new ones for privacy.

---

## Staff Engineer

### Q1. Design EduVerse's video learning platform on top of an existing streaming stack.

**Answer**

**Playback:** reuse the streaming stack (ladders, CDN, DRM) and platform players.

**Lesson layer:** items in the LMS with completion rules, cues, captions and chapters; a playback-session service that checks entitlements and issues tokens.

**Tracking:** client trackers producing content-time ranges; heartbeats through outboxes; an ingestion stream; an interval-merge service writing coverage and resume points; completion events to the LMS progress service.

**Study tools:** transcript service (ASR draft + human review), search index, timestamped notes and doubts routed to teachers or the AI tutor.

**Live:** low-latency streaming plus an interaction service (chat with moderation, polls, raised hands).

**SLOs and signals:** playback start success, heartbeat ingestion lag, coverage computation delay, caption availability, moderation response time.

**Privacy:** proportionate data, retention limits, aggregate dashboards.

**Rollout:** tracking in shadow mode alongside the old "ended" rule, compare, then switch completion per course.

---

### Q2. Teachers say coverage numbers differ between Android and iOS. How do you investigate and prevent this?

**Answer**

Pick affected sessions and compare raw heartbeats from each platform with what the student did. Likely culprits: different seek-detection thresholds, ranges recorded in wall-clock time on one platform, position rounding (milliseconds vs seconds), missed final flushes on background, or tick rates that miss short ranges. Write a specification for the tracker (content time, half-open ranges, seek rules, flush triggers) and shared test scripts — "play 0–300, seek to 240, play to 420, background" — with expected heartbeats, run on both platforms in CI with a fake player. Make the server the only place coverage is computed. Add a metric comparing client-displayed and server coverage per platform and app version.

---

### Q3. How would you introduce AI-generated chapters, captions and summaries responsibly?

**Answer**

Treat AI output as drafts with provenance. Generate captions with ASR, then route them through human review focused on technical vocabulary before publishing; mark auto-captions clearly if published unreviewed for speed. Generate chapters and summaries from the reviewed transcript, and let teachers edit and approve. Evaluate quality on a sample: caption word error rate on domain terms, chapter boundary agreement with teachers, summary accuracy ratings. Roll out per subject behind flags, starting with subjects where ASR performs best. Keep the original audio processing within approved providers and regions, and don't send student data — lecture content only.

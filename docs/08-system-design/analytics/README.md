# Analytics

> **Volume 8 – System Design**
>
> *"An opinion with data is still an opinion — unless the data is trustworthy."*

---

## 1. Introduction

EduVerse redesigned its quiz screen: questions now appear one at a time, with a progress bar. The product team believes more students will finish quizzes. The design team believes the old layout was better. Both have screenshots and anecdotes.

To settle it, the team needs to know, for thousands of students: how many started a quiz, how many answered each question, how many submitted, and how many looked at their results — split between students who saw the old flow and those who saw the new one. And they need to trust those numbers enough to make a decision that affects millions of learners.

**Product analytics** is the system that records what users do in an app — as **events** — and turns them into answers: funnels, retention, engagement, and experiment results. It's related to observability ([Observability](../observability/README.md)) but answers a different question: not "is the system working?" but "is the product helping people, and which changes make it better?"

For mobile engineers, analytics is a system design problem with real constraints: events generated offline and uploaded late, batching for battery and data, identity across devices, consistent naming across teams and platforms, privacy and consent, and pipelines processing hundreds of millions of events a day.

<!-- diagram: diagrams/01-question.mmd -->
```mermaid
flowchart TB
    Q["Did the new quiz flow<br/>improve completion?"] --> D["events from apps"]
    D --> F["funnel · started → answered<br/>→ submitted → viewed results"]
    F --> E["experiment: control vs new flow"]
    E --> A["answer with confidence"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Distinguish product analytics from observability.
* Design an event schema and a tracking plan that teams can rely on.
* Build client SDKs that queue, batch, and upload events efficiently and safely.
* Describe an analytics pipeline from collector to warehouse to dashboards.
* Compute funnels, retention cohorts, and A/B test results correctly.
* Handle identity, late and duplicate events, consent, and data minimization.

---

## 2. Why Does Analytics Matter?

### Decisions Need Evidence

Mobile products change constantly: new onboarding, new layouts, new pricing. Without measurement, teams debate opinions; with careless measurement, they make confident decisions based on wrong numbers. Trustworthy analytics lets teams learn what works.

### From Page Views to Events

Early web analytics counted page views from server logs. Mobile apps have no page loads to count, and much of their behavior happens offline, so analytics moved to **events** emitted by the app itself: `quiz_started`, `payment_completed`, `lesson_downloaded`, each with properties.

### Experiments Became Standard Practice

Large internet companies popularized online controlled experiments (A/B tests): randomly showing some users a change and comparing outcomes against a control group. Randomization is what turns "students who used the new flow submitted more" (which could be coincidence or self-selection) into "the new flow **caused** more submissions".

> **Clarification:** Analytics data drives product decisions over days and weeks; observability data drives operational decisions over minutes. They can share pipelines, but they have different accuracy, latency, and retention needs.

<!-- diagram: diagrams/02-observability-vs-analytics.mmd -->
```mermaid
flowchart TB
    subgraph O["Observability"]
        o1["latency, errors, crashes"] --> o2["minutes · on-call"]
    end
    subgraph A["Product analytics"]
        a1["funnels, retention, experiments"] --> a2["days · product decisions"]
    end
    O ~~~ A
```

---

## 3. Problem Statement

> **How can a product record what users do — across devices, platforms, and offline periods — and turn it into accurate, privacy-respecting answers that teams can act on?**

### EduVerse

Quiz funnels, lesson completion, retention of new students by week, and experiments on quiz formats and reminders.

### PayFlow

Checkout funnels per bank and method, drop-off after OTP, adoption of new payment methods, and the effect of UI changes on payment success.

### Engineering Challenge

| Application     | Key analysis | Hard part |
| --------------- | ------------ | --------- |
| Messaging App | Daily active users, messages per user | Identity across devices |
| Video Streaming | Watch time, completion rate | High event volume (heartbeats) |
| FinTech App | Checkout funnel | Sensitive data, exact counts matter |
| EdTech App | Learning retention, quiz completion | Offline events, minors' privacy |
| AI Assistant | Feature adoption, answer helpfulness | Measuring quality, not just usage |

Engineers must decide:

* Which events and properties to record, named how, owned by whom?
* How events get from millions of devices to a warehouse reliably?
* How to identify users without collecting personal data unnecessarily?
* How to run experiments that produce trustworthy conclusions?

---

## 4. Internal Working

### The Pipeline

<!-- diagram: diagrams/03-pipeline.mmd -->
```mermaid
flowchart TB
    SDK["app SDK · queue + batch"] --> C["collector API"]
    C --> S["event stream"]
    S --> V["validate schema · dedupe ·<br/>enrich · drop PII"]
    V --> W["warehouse · columnar,<br/>partitioned by date"]
    W --> M["models · sessions, funnels, cohorts"]
    M --> D["dashboards · experiments"]
```

1. **Client SDK** records events into a persisted queue and uploads compressed batches.
2. **Collector API** authenticates batches and writes them to an event stream.
3. **Processing** validates events against their schema, deduplicates by event ID, enriches them (server receive time, geography at country level), and drops or quarantines invalid ones.
4. **Warehouse** stores events in columnar tables partitioned by date.
5. **Models** turn raw events into sessions, funnels, cohorts, and experiment metrics.
6. **Dashboards and experiment tools** present results.

### The Tracking Plan

The most common analytics failure isn't technical; it's inconsistency. One team sends `quizSubmitted`, another `quiz_submit`, iOS sends `duration` in seconds and Android in milliseconds. A **tracking plan** — a registry of event names, properties, types, units, and owners — prevents this, especially when SDK functions are generated from it so typos can't compile.

<!-- diagram: diagrams/04-tracking-plan.mmd -->
```mermaid
flowchart TB
    T["tracking plan"] --> E["event · quiz_submitted"]
    E --> P["properties · quiz_id, question_count,<br/>duration_s, offline: bool"]
    E --> O["owner · learning team"]
    E --> V["schema version · 3"]
    P --> G["generated, typed SDK functions"]
```

### Client Batching

Sending every event as its own request would wake the radio constantly. SDKs append events to a bounded, persisted queue and upload batches — every N events, every T seconds, or when the app goes to the background — compressed, with retries. Events survive app restarts and offline periods.

<!-- diagram: diagrams/06-client-batching.mmd -->
```mermaid
flowchart TB
    E["track(event)"] --> Q["persisted queue · max 1,000"]
    Q --> T{"50 events or<br/>30 s or background?"}
    T -->|"yes"| U["gzip batch upload"]
    U -->|"200"| D["delete sent events"]
    U -->|"fail"| R["keep · retry with backoff"]
```

### Identity

Before sign-in, events carry a random **anonymous ID** generated on install. After sign-in, the SDK adds the **user ID** and the pipeline links the two (aliasing), so earlier anonymous behavior joins the same person. Signing out resets to a new anonymous ID. Never use phone numbers or emails as identifiers in events.

<!-- diagram: diagrams/05-identity.mmd -->
```mermaid
flowchart TB
    A["install → anonymous_id a-91"] --> B["browse lessons as a-91"]
    B --> S["sign in → user_id u-17"]
    S --> L["alias a-91 → u-17"]
    L --> J["earlier events joined<br/>to the same person"]
```

### Late and Duplicate Events

Offline devices upload events hours or days late, and retried uploads can send a batch twice. The pipeline deduplicates by `event_id` and analyzes by **event time** (when it happened), not receive time — reprocessing recent days as late data arrives. Device clocks can be wrong, so the SDK also records a monotonic offset, and the server can correct obviously skewed timestamps.

<!-- diagram: diagrams/10-late-events.mmd -->
```mermaid
flowchart TB
    O["offline on Monday<br/>events queued"] --> U["uploaded Tuesday"]
    U --> E["event_time Monday · received Tuesday"]
    E --> P["partition by event time<br/>reprocess Monday's metrics"]
    U --> D["retry resends batch → dedupe by event_id"]
```

---

## 5. Event Representation

| Field | Example | Purpose |
| ----- | ------- | ------- |
| `event_id` | UUID | Deduplication |
| `name` | `quiz_submitted` | From the tracking plan |
| `schema_version` | 3 | Evolve properties safely |
| `anonymous_id` / `user_id` | `a-91` / `u-17` | Identity (pseudonymous) |
| `session_id` | `s-4f2` | Sessionization |
| `event_time` | device time (UTC) | When it happened |
| `received_time` | server time | Late-arrival handling, clock correction |
| `app_version`, `platform`, `os` | `5.2.0`, `ios`, `17.4` | Segmentation |
| `properties` | `{quiz_id: "q-77", questions: 10, duration_s: 412, offline: true}` | Event details |
| `experiments` | `{quiz_layout: "one_at_a_time"}` | Experiment assignment |

### Rules for Properties

* Use stable IDs and enumerations, not free text.
* Fix units in the name or schema (`duration_s`).
* Bucket sensitive values (amount ranges rather than exact amounts) unless exact values are necessary and allowed.
* Never include names, emails, phone numbers, addresses, card data, or message contents.

---

## 6. Step-by-Step Execution

EduVerse runs an experiment on the quiz layout.

<!-- diagram: diagrams/09-experiment.mmd -->
```mermaid
flowchart TB
    U["eligible students"] --> R["random assignment by user ID hash"]
    R --> C["control · 10,000 · 60% submit"]
    R --> T["new flow · 10,000 · 63% submit"]
    C --> Z["two-proportion test<br/>z ≈ 4.4 · p < 0.001"]
    T --> Z
```

**Step 1 — hypothesis and metric:** "Showing one question at a time increases the share of started quizzes that are submitted." The primary metric is `submitted ÷ started`, chosen **before** the experiment starts.

**Step 2 — assignment:** Each eligible student is assigned by hashing their user ID with the experiment name — stable across sessions and devices — to control (old layout) or treatment (new layout), 50/50. Every event carries the assignment.

**Step 3 — events:** The apps record `quiz_started`, `question_answered`, `quiz_submitted`, and `results_viewed`, including events from offline quizzes uploaded later.

**Step 4 — funnel:** For the control group:

<!-- diagram: diagrams/07-funnel.mmd -->
```mermaid
flowchart TB
    S1["quiz_started · 10,000"] --> S2["question_answered · 8,500 · 85%"]
    S2 --> S3["quiz_submitted · 6,000 · 70.6%"]
    S3 --> S4["results_viewed · 5,400 · 90%"]
    S4 --> O["overall 54% · biggest drop<br/>between answering and submitting"]
```

10,000 started → 8,500 answered at least one question (85%) → 6,000 submitted (70.6% of those) → 5,400 viewed results (90%). Overall, 54% reached results; the biggest drop is between answering and submitting.

**Step 5 — compare:** Treatment: 10,000 started, 6,300 submitted (63%) versus control's 6,000 (60%).

**Step 6 — significance:** A two-proportion z-test gives z ≈ 4.4, p < 0.001: a difference this large is very unlikely by chance with these sample sizes.

**Step 7 — guardrails:** The team also checks guardrail metrics — quiz scores, time per quiz, crash rate — to ensure the new flow didn't improve submission at some other cost.

**Step 8 — decision:** Roll out the new layout, and keep monitoring the metric after launch.

> **Note:** Small effects need large samples. Detecting a change from 60% to 61% at the usual 5% significance and 80% power needs roughly 37,000 users per group. Decide the sample size up front; stopping as soon as a result "looks significant" inflates false positives.

---

## 7. Event Volume and Throughput

<!-- diagram: diagrams/12-volume.mmd -->
```mermaid
flowchart TB
    U["2 million daily users × 150 events"] --> E["300 million events per day"]
    E --> R["≈ 3,500 events/s on average"]
    E --> B["× 500 bytes ≈ 150 GB/day raw"]
    B --> C["columnar compression shrinks<br/>storage several-fold"]
```

| Quantity | Estimate |
| -------- | -------: |
| Daily active users | 2,000,000 |
| Events per user per day | 150 |
| Events per day | 300 million |
| Average rate | ~3,500 events/s (peaks several times higher) |
| Raw size at ~500 bytes each | ~150 GB/day |
| Upload requests at 50 events per batch | 6 million/day (~70/s average) |

Batching cuts request volume fiftyfold. High-frequency signals — video playback heartbeats, scroll depth — are aggregated on the device or sampled rather than sent individually.

### Computing Metrics at Scale

Funnels and cohorts over hundreds of millions of events run in a columnar warehouse that scans only needed columns and partitions. Count-distinct of users over large ranges can use approximate algorithms (HyperLogLog) when exact counts aren't required — but financial and experiment metrics usually need exact counts.

---

## 8. Storage, Retention, and Privacy

### Storage

Columnar formats compress event data well because each column holds similar values. Tables are partitioned by event date, so queries scan only the days they need, and late events can rewrite only affected partitions.

### Retention

Raw events are kept for a limited period (for example 13 months), aggregates longer. Deletion requests must remove a user's events across raw tables, derived tables, and backups within the legally required time — which is far easier if events use pseudonymous IDs that map to a person in exactly one place.

### Consent and Minimization

<!-- diagram: diagrams/11-consent.mmd -->
```mermaid
flowchart TB
    C{"user consented to analytics?"} -->|"no"| E["essential events only<br/>or none"]
    C -->|"yes"| M["collect minimal properties"]
    M --> S["no names, emails, phone numbers,<br/>exact amounts, free text"]
    S --> R["retention limits · deletion on request"]
```

Collect analytics only with the consent your users' jurisdictions require (for example under India's DPDP Act or the EU's GDPR), collect the minimum needed, and apply stricter defaults for children. On iOS, tracking users across other companies' apps requires App Tracking Transparency permission; first-party product analytics doesn't, but must still follow privacy rules and be declared in privacy disclosures.

---

## 9. Advantages and Risks

**Advantages:**

* Decisions based on evidence rather than opinion.
* Funnels show exactly where users struggle.
* Experiments measure causal impact.
* Retention cohorts reveal whether the product keeps users over time.

**Risks:**

* **Inconsistent events** — broken funnels and conflicting dashboards.
* **Silent data loss** — dropped batches, unflushed queues on app kill.
* **Double counting** — retries without event-ID dedupe.
* **Biased experiments** — non-random assignment, peeking, changing metrics mid-test.
* **Privacy violations** — personal data in properties, missing consent.
* **SDK overhead** — battery, data, and main-thread work from chatty tracking.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
data class Event(val userId: String, val name: String, val timeMillis: Long)
data class Session(val userId: String, val start: Long, val end: Long, val events: Int)

/** Groups each user's events into sessions separated by 30 minutes of inactivity. */
fun sessionize(events: List<Event>, gapMillis: Long = 30 * 60_000L): List<Session> =
    events.groupBy { it.userId }.flatMap { (user, userEvents) ->
        val sorted = userEvents.sortedBy { it.timeMillis }
        val sessions = mutableListOf<Session>()
        var start = sorted.first().timeMillis
        var last = start
        var count = 0
        for (e in sorted) {
            if (e.timeMillis - last > gapMillis) {
                sessions += Session(user, start, last, count)
                start = e.timeMillis; count = 0
            }
            last = e.timeMillis
            count++
        }
        sessions += Session(user, start, last, count)
        sessions
    }

fun main() {
    val min = 60_000L
    val events = listOf(
        Event("u17", "app_open", 0), Event("u17", "quiz_started", 2 * min),
        Event("u17", "quiz_submitted", 9 * min),
        Event("u17", "app_open", 70 * min),                       // 61 minutes later → new session
        Event("u42", "app_open", 5 * min),
    )
    sessionize(events).forEach { println("${it.userId}: ${it.events} events, ${(it.end - it.start) / min} min") }
    // u17: 3 events, 9 min / u17: 1 events, 0 min / u42: 1 events, 0 min
}
```

What happens internally:

* Events are grouped by user and sorted by event time — necessary because offline uploads arrive out of order.
* A gap longer than 30 minutes closes the current session; the threshold is a convention, so it's defined once in the pipeline rather than differently on each platform.
* The same logic runs in the warehouse (with window functions) over all users.

---

## 11. Dart Example

```dart
import 'dart:async';
import 'dart:collection';

/// Bounded event queue that flushes in batches by size or time.
class EventQueue {
  EventQueue({
    required this.upload,
    this.batchSize = 50,
    this.maxQueued = 1000,
    Duration interval = const Duration(seconds: 30),
  }) {
    _timer = Timer.periodic(interval, (_) => flush());
  }

  final Future<bool> Function(List<Map<String, Object?>> batch) upload;
  final int batchSize, maxQueued;
  final _queue = ListQueue<Map<String, Object?>>();
  late final Timer _timer;
  bool _flushing = false;

  void track(Map<String, Object?> event) {
    if (_queue.length >= maxQueued) _queue.removeFirst();     // drop oldest when full
    _queue.addLast(event);
    if (_queue.length >= batchSize) unawaited(flush());
  }

  Future<void> flush() async {
    if (_flushing || _queue.isEmpty) return;
    _flushing = true;
    try {
      final batch = _queue.take(batchSize).toList();
      if (await upload(batch)) {
        for (var i = 0; i < batch.length; i++) {
          _queue.removeFirst();
        }
      }
    } finally {
      _flushing = false;
    }
  }

  int get pending => _queue.length;

  void dispose() => _timer.cancel();
}

Future<void> main() async {
  final sent = <int>[];
  final q = EventQueue(upload: (b) async { sent.add(b.length); return true; }, batchSize: 3);
  for (var i = 0; i < 7; i++) {
    q.track({'name': 'question_answered', 'n': i});
  }
  while (q.pending > 0) {
    await q.flush();                  // waits out the flush started by track()
  }
  print(sent);   // [3, 3, 1]
  q.dispose();
}
```

* Events are removed only after a successful upload, so a failed request keeps them for the next attempt.
* The queue is bounded: under a long outage it drops the oldest events instead of growing without limit.
* A production SDK persists the queue to disk (so events survive app kills), flushes when the app goes to the background, and gzips batches.

---

## 12. Android Example

```kotlin
import android.content.Context
import androidx.work.*
import java.util.concurrent.TimeUnit

/** Uploads persisted analytics batches when the device is online; survives process death. */
class AnalyticsUploadWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val store = AnalyticsStore.get(applicationContext)          // Room-backed event queue
        while (true) {
            val batch = store.nextBatch(limit = 50)
            if (batch.isEmpty()) return Result.success()
            val ok = AnalyticsApi.uploadGzipped(batch)              // POST with event IDs
            if (!ok) return Result.retry()                          // WorkManager backs off
            store.delete(batch.map { it.eventId })
        }
    }
}

fun scheduleAnalyticsUpload(context: Context) {
    val request = PeriodicWorkRequestBuilder<AnalyticsUploadWorker>(15, TimeUnit.MINUTES)
        .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
        .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 1, TimeUnit.MINUTES)
        .build()
    WorkManager.getInstance(context)
        .enqueueUniquePeriodicWork("analytics-upload", ExistingPeriodicWorkPolicy.KEEP, request)
}
// AnalyticsStore and AnalyticsApi are app classes (not shown).
```

* Events are written to a Room table immediately; the worker uploads them later, so tracking never blocks the UI or depends on the network.
* `Result.retry()` uses WorkManager's exponential backoff instead of hammering the collector during outages.
* The periodic job (15 minutes is WorkManager's minimum interval) is a safety net; the SDK also triggers an immediate one-time upload when the app goes to the background.

---

## 13. Flutter Example

```dart
import 'package:flutter/widgets.dart';

/// Records screen_view events automatically from named routes.
class AnalyticsRouteObserver extends NavigatorObserver {
  AnalyticsRouteObserver(this.track);
  final void Function(String name, Map<String, Object?> props) track;

  void _screen(Route<dynamic>? route, String trigger) {
    final name = route?.settings.name;
    if (name == null) return;                       // unnamed routes (dialogs) are skipped
    track('screen_view', {'screen': name, 'trigger': trigger});
  }

  @override
  void didPush(Route<dynamic> route, Route<dynamic>? previousRoute) => _screen(route, 'push');

  @override
  void didPop(Route<dynamic> route, Route<dynamic>? previousRoute) => _screen(previousRoute, 'pop');

  @override
  void didReplace({Route<dynamic>? newRoute, Route<dynamic>? oldRoute}) => _screen(newRoute, 'replace');
}

// MaterialApp(navigatorObservers: [AnalyticsRouteObserver(events.track)], ...)
```

* A `NavigatorObserver` sees every push, pop, and replace, so screen tracking is consistent without code in every screen.
* Route names come from a fixed set (`/quiz`, `/results`), keeping the `screen` property low-cardinality — never put IDs in route names used for analytics.
* On pop, the screen the user returns to is recorded, so time-on-screen calculations stay correct.

---

## 14. iOS Example

```swift
import Foundation

/// Consent-aware analytics client; an actor serializes access from any thread.
actor Analytics {
    enum Consent { case unknown, granted, denied }

    private var consent: Consent = .unknown
    private var buffer: [[String: String]] = []
    private let uploader: ([[String: String]]) async -> Bool

    init(uploader: @escaping ([[String: String]]) async -> Bool) { self.uploader = uploader }

    func setConsent(_ value: Consent) {
        consent = value
        if value == .denied { buffer.removeAll() }       // discard anything collected while unknown
    }

    func track(_ name: String, _ properties: [String: String] = [:]) {
        guard consent != .denied else { return }
        var event = properties
        event["name"] = name
        event["event_id"] = UUID().uuidString
        event["event_time"] = ISO8601DateFormatter().string(from: Date())
        buffer.append(event)
        if buffer.count > 1_000 { buffer.removeFirst(buffer.count - 1_000) }
    }

    func flush() async {
        guard consent == .granted, !buffer.isEmpty else { return }
        let batch = Array(buffer.prefix(50))
        if await uploader(batch) { buffer.removeFirst(batch.count) }
    }
}
```

* Events are buffered while consent is unknown, uploaded only after consent is granted, and discarded if it's denied.
* The actor makes `track` safe to call from any thread without locks; callers use `await analytics.track(...)`.
* First-party analytics doesn't need App Tracking Transparency permission, but must still be declared in the App Store privacy details.

---

## 15. React Native Example

```ts
/** The tracking plan as types: invalid event names or properties fail to compile. */
type EventMap = {
  quiz_started: { quiz_id: string; question_count: number };
  question_answered: { quiz_id: string; index: number; correct: boolean };
  quiz_submitted: { quiz_id: string; duration_s: number; offline: boolean };
  payment_completed: { method: 'upi' | 'card' | 'netbanking'; amount_bucket: '0-500' | '500-5000' | '5000+' };
};

type EventName = keyof EventMap;

export function createTracker(send: (e: { name: string; event_id: string; properties: object }) => void) {
  return function track<N extends EventName>(name: N, properties: EventMap[N]): void {
    send({ name, event_id: crypto.randomUUID(), properties });
  };
}

const track = createTracker((e) => console.log(e.name));
track('quiz_submitted', { quiz_id: 'q-77', duration_s: 412, offline: true });
// track('quizSubmitted', {});                          // compile error: unknown event name
// track('payment_completed', { method: 'upi', amount: 1250 });   // compile error: wrong properties
```

* Encoding the tracking plan in TypeScript types makes misspelled events and missing or extra properties compile-time errors.
* In practice, the types are generated from the same schema registry the pipeline uses for validation, so app and pipeline can't drift apart.
* `amount_bucket` instead of an exact amount is enforced by the type.

---

## 16. FinTech Example

### The Checkout Funnel

PayFlow measures `checkout_opened → method_selected → payment_submitted → otp_entered → payment_completed`, segmented by bank, method, platform, and app version. A drop between `otp_entered` and `payment_completed` for one bank points to that bank's flow; a drop after a release points to the app.

### Financial Data Rules

* Amounts are bucketed or omitted; card numbers, account numbers, and UPI IDs never enter analytics.
* Business-critical counts (payments completed, revenue) come from the payments ledger, not from client analytics, which can lose or duplicate events. Analytics explains **behavior**; the ledger is the **truth**.

---

## 17. EdTech Example

| EduVerse analysis | Events and method |
| ----------------- | ----------------- |
| Quiz completion | Funnel over quiz events; A/B tests on layouts |
| Learning retention | Weekly cohorts of new students, day-7 and day-30 return rates |
| Offline usage | `offline: true` property; late-event handling |
| Lesson engagement | Watch time aggregated on device, not per-second heartbeats |
| Minors' privacy | Stricter consent, no free text, shorter retention |

The retention figures in the cohort diagram are illustrative of how cohorts are read: compare each week's day-7 and day-30 rates.

<!-- diagram: diagrams/08-retention.mmd -->
```mermaid
flowchart TB
    C1["cohort week 1 · day 7: 42% · day 30: 25%"] --> C2["cohort week 2 · day 7: 45% · day 30: 27%"]
    C2 --> C3["cohort week 3 · day 7: 48%"]
    C3 --> I["new onboarding improving<br/>early retention"]
```

---

## 18. AI Example

* **Measuring AI features.** Usage alone is misleading; track helpfulness (thumbs up/down), regenerate and edit rates, task completion after an answer, and retention of users who adopt the feature.
* **Experiments on models and prompts.** A/B test model or prompt versions like any feature, with quality and cost guardrails.
* **Natural-language analytics.** LLMs can translate questions ("quiz completion by grade last week") into warehouse queries — with access controls, query review, and validation, because a plausible but wrong query produces a confident wrong number.
* **Consent for training data.** Using analytics or content to train models needs explicit policy and consent; analytics consent alone doesn't cover it.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing an experimentation platform, you would assign users by hashing IDs so assignment is stable across devices. |
| **Stripe** | If designing merchant dashboards, you would compute revenue from the ledger and use analytics only to explain behavior. |
| **Razorpay** | If designing checkout analytics, you would segment funnels by bank and method to locate drop-offs. |
| **PhonePe** | If designing event collection at scale, you would batch and compress uploads and dedupe by event ID. |
| **Paytm** | If designing a tracking plan, you would generate typed SDK methods so teams can't send inconsistent events. |
| **Physics Wallah** | If designing learning analytics, you would aggregate watch time on device instead of sending per-second events. |
| **Teachmint** | If designing analytics for schools, you would apply stricter consent and retention rules for minors' data. |

---

## 20. Architecture Insight

A Staff Engineer treats analytics data as a **product with a contract**: schemas, owners, quality checks, and privacy rules.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Flexibility | Free-form events — fast to add | Typed tracking plan — consistent, reviewable |
| Volume | Track everything | Track what answers questions; aggregate on device |
| Latency | Streaming — minutes | Batch — cheaper, hours |
| Accuracy | Approximate counts — cheap | Exact counts — required for money and experiments |
| Privacy | Rich properties | Minimal, bucketed, consented |

How experienced teams apply this:

* **Maintain a tracking plan with owners**, generate SDK code from it, and validate events in CI and at ingestion.
* **Make uploads reliable and idempotent**: persisted queues, batching, event IDs.
* **Analyze by event time** and reprocess late data.
* **Pre-register experiment metrics** and sample sizes; don't peek.
* **Use ledgers for financial truth**, analytics for behavior.

Experienced engineers ask:

> "If two dashboards disagree, which one is right — and how would we know?"

---

## 21. Design Decision Lab

**Scenario:** Five EduVerse teams add analytics events across Android, iOS, Flutter, and web. Dashboards disagree: the quiz funnel shows more submissions than starts on iOS, and nobody knows which events are current.

**Should the team:**

* **Option A** — Keep the flexible `track(name, map)` API and ask teams to follow a naming guideline document?
* **Option B** — Introduce a tracking plan in a schema registry, generate typed tracking functions for each platform, validate events in CI and at ingestion, and quarantine invalid events?

<!-- diagram: diagrams/13-plan-decision.mmd -->
```mermaid
flowchart TB
    Start["5 teams adding events<br/>dashboards disagree"] --> A
    Start --> B
    subgraph A["Option A — free-form track(name, map)"]
        A1["fast to add"] --> A2["QuizSubmit, quiz_submitted,<br/>quizSubmitted · broken funnels"]
    end
    subgraph B["Option B — typed tracking plan"]
        B1["schema registry + generated SDK"] --> B2["invalid events rejected in CI<br/>and at ingestion"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A relies on everyone reading and following a document across four platforms and many releases. Typos (`QuizSubmit`), unit mismatches (seconds vs milliseconds), and stale events keep slipping in, and they're discovered only when a dashboard looks wrong — sometimes after a decision was made.

Option B makes the plan executable: a misspelled event or wrong property type fails to compile, events that don't match their schema are rejected at ingestion and reported to the owning team, and every event has a documented owner and meaning. Adding an event takes a small review — a cost that pays for itself the first time a funnel is trusted.

Production teams choose **Option B**.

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

* Product analytics records user behavior as events and turns it into funnels, retention, and experiment results.
* A tracking plan with typed, generated SDK functions keeps events consistent across teams and platforms.
* Client SDKs queue events durably, batch and compress uploads, and retry idempotently with event IDs.
* Pipelines validate, dedupe, and store events by event time in partitioned columnar tables.
* Experiments need random, stable assignment, pre-registered metrics, adequate samples, and guardrails.
* Identity uses anonymous IDs linked to user IDs — never personal data as identifiers.
* Collect minimally and with consent; financial truth comes from ledgers, not analytics.

**Next chapters:** [Observability](../observability/README.md) · [Payment System](../payment-system/README.md) · [Video Streaming](../video-streaming/README.md)

# Observability

> **Volume 8 – System Design**
>
> *"You can't fix what you can't see — and the user's phone is part of what you need to see."*

---

## 1. Introduction

PayFlow's server dashboards are green: 99.95% of payment API requests succeed, latency is normal, no alerts are firing. Meanwhile, support tickets pile up: "My payment is stuck." "The app spins forever after I approve in my bank."

After hours of digging, the team finds it. Version 3.8.0 of the Android app changed how the bank's approval page returns to the app, and for one large bank the return never arrives. The payment API never even receives the final request — so from the server's point of view, nothing failed.

The servers were monitored; the **system** wasn't observable. **Observability** is the ability to understand what a system is doing — and why — from the data it emits, including questions nobody thought to ask in advance. For mobile platforms, that system includes millions of devices running many app versions, on unreliable networks, talking to dozens of backend services and third parties.

This chapter covers the three kinds of telemetry (metrics, logs, and traces), the signals that matter, client-side telemetry on mobile, and how to alert on what users actually experience.

<!-- diagram: diagrams/01-blind-spot.mmd -->
```mermaid
flowchart TB
    S["server dashboard<br/>99.95% success · all green"] --> Q["support tickets:<br/>'payment stuck'"]
    Q --> R["real cause: Android 3.8.0<br/>+ one bank's redirect"]
    R --> G["only visible with client telemetry<br/>segmented by version and bank"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Distinguish monitoring from observability, and metrics, logs, and traces.
* Use the golden signals and percentiles to describe service health.
* Propagate trace context from a mobile app through backend services.
* Design client-side telemetry that is bounded, sampled, and privacy-safe.
* Avoid high-cardinality traps and control telemetry cost.
* Alert on user-facing SLOs with burn rates, and investigate from alert to root cause.

---

## 2. Why Does Observability Matter?

### From Monitoring to Observability

Traditional **monitoring** watches known indicators — CPU, disk, a health check — and alerts when they cross thresholds. It answers questions you predicted. Modern systems fail in ways nobody predicted: a combination of app version, OS, bank, network, and feature flag. **Observability**, a term borrowed from control theory, means the system emits rich enough data that engineers can ask new questions without shipping new code.

### Distributed Systems Hide Failures

A single tap on "Pay" may touch the app, an API gateway, the payment service, a fraud vendor, and a bank. A slowdown anywhere looks like "the app is slow" to the user. Without a way to follow one request across all of them, teams guess.

### Mobile Is a Black Box by Default

Server logs can't see:

* Requests that never left the phone (no network, a crash, a stuck WebView).
* Time spent on device: rendering, decoding, cold start.
* Which app version, OS version, device, and network the user had.

Only telemetry from the app itself reveals those.

> **Clarification:** Observability isn't a tool you buy; it's a property of the system. Tools (Prometheus, OpenTelemetry, Grafana, Crashlytics, Sentry, and many others) help, but only if the system emits useful, well-structured data.

---

## 3. Problem Statement

> **How can engineers detect user-impacting problems quickly, locate their cause across devices and services, and do it at an acceptable cost and without collecting personal data unnecessarily?**

### EduVerse

Video start failures in one region; quiz submissions slow on low-end devices; a crash in the new lesson player affecting one OS version.

### PayFlow

Payment success by bank, method, and app version; latency per dependency; stuck payments that never reach the server.

### Engineering Challenge

| Application     | Key signal | Needs client data? |
| --------------- | ---------- | ------------------ |
| Messaging App | Message send latency, delivery rate | Yes — sends that never left the phone |
| Video Streaming | Startup time, rebuffering ratio | Yes — playback happens on device |
| FinTech App | Payment success by bank and version | Yes — bank redirects happen on device |
| EdTech App | Submission success, screen load time | Yes |
| AI Assistant | Time to first token, error rate | Both |

Engineers must decide:

* Which signals represent user experience?
* What context must every event carry (version, platform, trace ID)?
* How much to collect and sample, and at what cost?
* What must never be collected (personal data, secrets)?

---

## 4. Internal Working

### The Three Kinds of Telemetry

<!-- diagram: diagrams/02-three-pillars.mmd -->
```mermaid
flowchart TB
    M["metrics · numbers over time<br/>success rate, p95 latency"] --> W["what is wrong?"]
    T["traces · one request across services<br/>spans with timings"] --> Wh["where is it slow?"]
    L["logs · structured events<br/>with context"] --> Y["why did it fail?"]
    W ~~~ Wh ~~~ Y
```

| Telemetry | What it is | Strength | Weakness |
| --------- | ---------- | -------- | -------- |
| **Metrics** | Numeric measurements aggregated over time (counters, gauges, histograms) | Cheap, fast to query, good for alerts | Lose individual detail |
| **Logs** | Timestamped events, ideally structured key-value records | Rich context for one event | Expensive at volume; hard to correlate |
| **Traces** | The path of one request across services, as nested timed **spans** | Show where time goes | Require propagation; usually sampled |

Modern stacks link them: a log line carries a trace ID, and a metric spike links to example traces.

### The Golden Signals

For any service, four signals summarize health:

<!-- diagram: diagrams/03-golden-signals.mmd -->
```mermaid
flowchart TB
    G["golden signals"] --> L["latency · p50 / p95 / p99"]
    G --> T["traffic · requests per second"]
    G --> E["errors · failure rate"]
    G --> S["saturation · CPU, pools, queues"]
```

### Percentiles, Not Averages

Averages hide the slow tail. If 98 requests take 200 ms and 2 take 9 s, the average is 376 ms — which looks fine — but the 99th percentile is 9 s: one user in a hundred waits nine seconds. Track **p50, p95, and p99**, and compute them from **histograms** (counts per latency bucket), which can be merged across servers and devices; percentiles themselves can't be averaged.

<!-- diagram: diagrams/04-percentiles.mmd -->
```mermaid
flowchart TB
    D["100 requests:<br/>98 × 200 ms · 2 × 9,000 ms"] --> A["average = 376 ms<br/>looks acceptable"]
    D --> P["p50 = 200 ms · p99 = 9,000 ms<br/>1 in 100 users waits 9 s"]
```

### Distributed Tracing

A trace starts when the user taps "Pay". The app creates a **trace ID** and sends it with the request (the W3C `traceparent` header). Each service creates a **span** for its own work and passes the context on. Collected together, the spans show exactly where the 2.7 seconds went.

<!-- diagram: diagrams/05-trace.mmd -->
```mermaid
sequenceDiagram
    participant App as PayFlow app
    participant API as Payment API
    participant Fraud as Fraud check
    participant Bank as Bank gateway
    App->>API: POST /pay · traceparent abc
    API->>Fraud: score · abc
    Fraud-->>API: 120 ms
    API->>Bank: charge · abc
    Bank-->>API: 2,400 ms
    API-->>App: 200 · total 2.7 s
```

### Structured Logs

Logs written as key-value events can be filtered and counted ("payment failures by reason and bank, last hour"); free text can't. Every log should carry the same core context: event name, timestamp, service, app version, platform, and trace ID.

<!-- diagram: diagrams/06-structured-logs.mmd -->
```mermaid
flowchart TB
    U["unstructured:<br/>'payment failed for user 42 bank HDFX'"] --> X["hard to query"]
    S["structured:<br/>event=payment_failed reason=bank_timeout<br/>bank=HDFX app=3.8.0 trace=abc"] --> Q["count by reason, bank, version"]
```

---

## 5. Telemetry Event Representation

A client telemetry event in PayFlow looks like this (simplified):

| Field | Example | Notes |
| ----- | ------- | ----- |
| `name` | `payment_completed` | Stable, documented event name |
| `timestamp` | `2026-03-12T14:32:05.120Z` | Device clock — also record server receipt time |
| `trace_id` | `4bf92f…` | Links to backend spans |
| `app_version` / `platform` / `os` | `3.8.0` / `android` / `14` | Essential for segmentation |
| `attributes` | `{bank: "HDFX", method: "upi", duration_ms: 2710, outcome: "success"}` | Low-cardinality values |
| `session_id` | random per session | Never a phone number or email |

### Cardinality

Each unique combination of metric labels becomes a separate time series. Bank × method × app version might be a few thousand series; adding `user_id` makes it billions. High-cardinality identifiers (user IDs, payment IDs) belong in **logs and traces**, not metric labels.

<!-- diagram: diagrams/08-cardinality.mmd -->
```mermaid
flowchart TB
    G["payment_latency labels"] --> Ok["bank × method × app version<br/>≈ 50 × 5 × 10 = 2,500 series"]
    G --> Bad["+ user_id<br/>× 10,000,000 users"]
    Bad --> Boom["25 billion series<br/>put IDs in logs and traces instead"]
```

### Privacy

Telemetry must never contain passwords, card numbers, one-time codes, or message contents. Use pseudonymous IDs, scrub free text, honor user consent and regional regulations, and set retention limits.

---

## 6. Step-by-Step Execution

From alert to root cause for PayFlow's stuck payments:

<!-- diagram: diagrams/10-investigation.mmd -->
```mermaid
flowchart TB
    A["alert: payment success 99.2%"] --> S["segment: drop only on<br/>Android 3.8.0 + bank HDFX"]
    S --> T["traces: bank redirect step<br/>timing out at 30 s"]
    T --> L["logs: WebView callback URL<br/>mismatch in 3.8.0"]
    L --> Fix["flag off new flow · hotfix"]
```

**Step 1: Alert.** The client-side SLI "payments completed ÷ payments started" drops from 99.8% to 99.2%. The burn-rate alert pages the on-call engineer — server SLIs are still green.

**Step 2: Segment.** Breaking the metric down by platform, app version, method, and bank shows the drop is entirely on Android 3.8.0 with bank HDFX's redirect flow.

**Step 3: Traces.** Sampled traces for failed attempts show the app span "bank_redirect" running until the app's 30-second timeout, with no subsequent "payment_confirm" span on the server.

**Step 4: Logs.** Client logs for those traces record `event=redirect_callback_missing` and the callback URL the WebView received, which no longer matches the pattern 3.8.0 expects.

**Step 5: Mitigate.** The team switches off the new redirect handler with a remote flag for 3.8.0, restoring the old flow. Success returns to 99.8% within minutes — confirmed on the same dashboard.

**Step 6: Fix and learn.** A hotfix ships through a staged rollout; the postmortem adds an automated test for the bank's callback pattern and a per-bank success panel to the release dashboard.

Every step relied on telemetry that existed **before** the incident: client SLIs, version and bank labels, trace propagation, and structured logs.

---

## 7. Signals and Alerting

### Alert on Symptoms, Not Causes

Alert on what users feel — success rate and latency against SLOs — rather than on every possible cause (CPU, memory, restarts). Causes go on dashboards for investigation. This keeps alerts few and meaningful ([Reliability §4](../reliability/README.md#4-internal-working)).

### Burn-Rate Alerts

An error budget of 0.1% over 30 days can be consumed slowly or quickly. **Burn rate** is how many times faster than "exactly on budget" it's being spent:

| Window | Burn rate | Meaning | Action |
| ------ | --------: | ------- | ------ |
| 1 hour | 14.4× | Month's budget gone in ~2 days | Page immediately |
| 6 hours | 6× | Gone in ~5 days | Page |
| 3 days | 1× | On pace to exactly exhaust budget | Ticket |

<!-- diagram: diagrams/09-slo-burn.mmd -->
```mermaid
flowchart TB
    B["error budget 0.1% over 30 days"] --> F["fast burn: 14× in 1 h<br/>budget gone in ~2 days → page"]
    B --> S["slow burn: 2× over 6 h<br/>→ ticket for working hours"]
    F ~~~ N["alerts on user impact,<br/>not on CPU"]
```

### Mobile Signals

<!-- diagram: diagrams/12-screen-metrics.mmd -->
```mermaid
flowchart TB
    M["mobile signals"] --> S["cold start time"]
    M --> J["slow and frozen frames"]
    M --> C["crash-free users"]
    M --> A["ANRs / hangs"]
    M --> N["network errors by carrier"]
```

| Signal | Why it matters |
| ------ | -------------- |
| Cold start time | First impression; affects retention |
| Slow / frozen frames | Jank users feel |
| Crash-free users | Basic stability |
| ANRs / hangs | Main-thread blocking |
| Screen load time | Time until content is usable |
| Network error rate by carrier/region | Connectivity problems outside your servers |

---

## 8. Cost and Sampling

Telemetry volume grows with traffic, and storage and processing cost real money.

| Technique | How it controls cost |
| --------- | -------------------- |
| Metrics over logs for counts | One counter instead of millions of log lines |
| Head sampling | Keep a fixed share (e.g. 1%) of traces, decided at the start |
| Tail sampling | Keep all errors and slow traces, sample the rest |
| Client-side sampling | Only a share of devices send detailed events |
| Bounded buffers on device | Cap memory and disk; drop oldest when full |
| Retention tiers | Detailed data for days, aggregates for months |

<!-- diagram: diagrams/11-sampling.mmd -->
```mermaid
flowchart TB
    R["all requests"] --> H["head sampling · keep 1%<br/>decided at the start"]
    R --> Tl["tail sampling · keep all errors<br/>and slow requests, 1% of the rest"]
    Tl --> V["rare failures always visible"]
```

On device, telemetry must also respect the user's battery and data plan: batch uploads, prefer Wi-Fi for bulky data, compress payloads, and never let telemetry block the UI thread.

<!-- diagram: diagrams/07-client-telemetry.mmd -->
```mermaid
flowchart TB
    E["app events · spans · crashes"] --> B["local buffer · bounded"]
    B --> F["scrub PII · sample"]
    F --> U["batch upload<br/>Wi-Fi or every few minutes"]
    U --> P["ingestion → metrics, logs, traces"]
```

---

## 9. Advantages and Risks

**Advantages:**

* Problems are detected from user impact, often before users report them.
* Root causes are found in minutes instead of hours.
* Releases can be judged by data (per-version dashboards).
* Capacity and performance work is guided by real measurements.

**Risks:**

* **Blind spots** — server-only telemetry missing client-side failures.
* **Alert fatigue** — noisy cause-based alerts that train people to ignore pages.
* **Cardinality explosions** — IDs in metric labels blowing up cost.
* **Privacy violations** — personal data in logs or events.
* **Telemetry overhead** — logging on the main thread, unbounded buffers, battery drain.
* **Averages** — dashboards that hide tail latency.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Latency histogram with fixed buckets: O(1) recording, mergeable, percentile estimates. */
class LatencyHistogram(private val boundsMillis: LongArray = longArrayOf(50, 100, 200, 500, 1_000, 2_000, 5_000, 10_000)) {
    private val counts = LongArray(boundsMillis.size + 1)   // last bucket = overflow
    var total = 0L
        private set

    fun record(millis: Long) {
        val i = boundsMillis.indexOfFirst { millis <= it }.let { if (it == -1) boundsMillis.size else it }
        counts[i]++
        total++
    }

    fun merge(other: LatencyHistogram) {
        for (i in counts.indices) counts[i] += other.counts[i]
        total += other.total
    }

    /** Upper bound of the bucket containing the [p]th percentile (0 < p ≤ 100). */
    fun percentileUpperBound(p: Double): Long {
        val rank = kotlin.math.ceil(total * p / 100).toLong()
        var seen = 0L
        for (i in counts.indices) {
            seen += counts[i]
            if (seen >= rank) return if (i < boundsMillis.size) boundsMillis[i] else Long.MAX_VALUE
        }
        return Long.MAX_VALUE
    }
}

fun main() {
    val device1 = LatencyHistogram().apply { repeat(98) { record(180) } }
    val device2 = LatencyHistogram().apply { repeat(2) { record(9_000) } }
    device1.merge(device2)
    println(device1.percentileUpperBound(50.0))   // 200   — p50 falls in the ≤ 200 ms bucket
    println(device1.percentileUpperBound(99.0))   // 10000 — p99 falls in the ≤ 10 s bucket
}
```

What happens internally:

* Recording increments one bucket counter, so it's cheap enough for every request or frame and allocates nothing.
* Histograms from many devices or servers merge by adding counts — percentiles computed after merging are correct, unlike averaging per-device percentiles.
* Bucket boundaries set the precision: the answer is "p99 is between 5 and 10 seconds", which is what alerting needs.

---

## 11. Dart Example

```dart
/// Structured logger with shared context and simple PII scrubbing.
class TelemetryLogger {
  TelemetryLogger(this.context, {required this.sink});
  final Map<String, Object> context;               // app_version, platform, session_id …
  final void Function(Map<String, Object?>) sink;  // buffer → batch upload

  static final _email = RegExp(r'[\w.+-]+@[\w-]+\.[\w.]+');
  static final _longDigits = RegExp(r'\d{10,}');   // phone or card-like numbers

  void event(String name, [Map<String, Object?> attributes = const {}]) {
    sink({
      'name': name,
      'ts': DateTime.now().toUtc().toIso8601String(),
      ...context,
      for (final e in attributes.entries) e.key: _scrub(e.value),
    });
  }

  Object? _scrub(Object? v) => v is String
      ? v.replaceAll(_email, '<email>').replaceAll(_longDigits, '<number>')
      : v;
}

void main() {
  final log = TelemetryLogger(
    {'app_version': '3.8.0', 'platform': 'android', 'session_id': 's-91f2'},
    sink: (e) => print(e),
  );
  log.event('payment_failed', {
    'reason': 'bank_timeout',
    'bank': 'HDFX',
    'note': 'user ravi@example.com phone 9876543210',
  });
}
```

* Every event carries the same context keys, so dashboards can segment by version and platform.
* Scrubbing catches accidental personal data in free-text fields; the real rule is to avoid putting such fields in telemetry at all.
* The sink should be a bounded buffer flushed in batches off the UI isolate.

---

## 12. Android Example

```kotlin
import okhttp3.Interceptor
import okhttp3.Response
import java.security.SecureRandom

/** Adds W3C trace context to each request and reports latency and outcome. */
class TracingInterceptor(
    private val report: (name: String, traceId: String, millis: Long, code: Int?) -> Unit,
) : Interceptor {
    private val random = SecureRandom()

    private fun hex(bytes: Int) = ByteArray(bytes).also(random::nextBytes).joinToString("") { "%02x".format(it) }

    override fun intercept(chain: Interceptor.Chain): Response {
        val traceId = hex(16)
        val spanId = hex(8)
        val request = chain.request().newBuilder()
            .header("traceparent", "00-$traceId-$spanId-01")      // version-trace-parent-flags
            .build()
        val start = System.nanoTime()
        try {
            val response = chain.proceed(request)
            report(request.url.encodedPath, traceId, (System.nanoTime() - start) / 1_000_000, response.code)
            return response
        } catch (e: Exception) {
            report(request.url.encodedPath, traceId, (System.nanoTime() - start) / 1_000_000, null)
            throw e
        }
    }
}
```

* The `traceparent` header lets backend services join the same trace, so a slow payment can be followed from the phone to the bank gateway.
* Reporting the URL **path** (not the full URL with query strings) keeps personal data and cardinality out of telemetry; production code also templates IDs out of paths (`/payments/{id}`).
* OpenTelemetry's Android instrumentation provides this, plus spans for app start and screens.

---

## 13. Flutter Example

```dart
import 'dart:ui';
import 'package:flutter/scheduler.dart';

/// Counts slow and frozen frames using the engine's frame timings.
class FrameStats {
  int frames = 0, slow = 0, frozen = 0;

  void start() => SchedulerBinding.instance.addTimingsCallback(_onTimings);
  void stop() => SchedulerBinding.instance.removeTimingsCallback(_onTimings);

  void _onTimings(List<FrameTiming> timings) {
    for (final t in timings) {
      final ms = t.totalSpan.inMicroseconds / 1000;
      frames++;
      if (ms > 16.7) slow++;          // missed a 60 Hz frame
      if (ms > 700) frozen++;         // user-visible freeze
    }
  }

  Map<String, num> snapshot() => {
        'frames': frames,
        'slow_pct': frames == 0 ? 0 : 100 * slow / frames,
        'frozen': frozen,
      };
}
```

* `addTimingsCallback` delivers batches of `FrameTiming` from the engine with build and raster durations, at negligible cost.
* Reporting slow-frame percentage per screen and app version turns "the app feels janky" into a measurable signal.
* On 90/120 Hz displays, the frame budget is shorter; production code uses the display's refresh rate.

---

## 14. iOS Example

```swift
import MetricKit
import os

final class PerformanceReporter: NSObject, MXMetricManagerSubscriber {
    private let logger = Logger(subsystem: "com.payflow.app", category: "performance")
    private let signposter = OSSignposter(subsystem: "com.payflow.app", category: "checkout")

    func start() { MXMetricManager.shared.add(self) }

    /// Wraps a checkout step in a signpost interval visible in Instruments.
    func measureCheckout<T>(_ work: () throws -> T) rethrows -> T {
        let state = signposter.beginInterval("checkout")
        defer { signposter.endInterval("checkout", state) }
        return try work()
    }

    // Daily aggregated metrics from the OS: launch time, hangs, memory, energy.
    func didReceive(_ payloads: [MXMetricPayload]) {
        for payload in payloads {
            logger.info("MetricKit payload \(payload.timeStampEnd, privacy: .public)")
            // upload payload.jsonRepresentation() to the telemetry backend
        }
    }

    func didReceive(_ payloads: [MXDiagnosticPayload]) {
        logger.error("Diagnostics received: \(payloads.count, privacy: .public)")   // crashes, hangs
    }
}
```

* MetricKit delivers OS-collected metrics (launch time, hang rate, memory, energy) and diagnostics (crash and hang call stacks) without the app measuring them itself.
* `OSSignposter` intervals appear in Instruments, making a checkout step's timing visible during profiling.
* `Logger` marks values private by default; only explicitly `.public` values appear in logs collected from devices.

---

## 15. React Native Example

```ts
import { useEffect, useRef } from 'react';

type Report = (event: { name: string; screen: string; ms: number }) => void;

/** Measures time from mount until the screen's data is ready (time to interactive). */
export function useScreenTiming(screen: string, ready: boolean, report: Report) {
  const start = useRef(performance.now());
  const reported = useRef(false);

  useEffect(() => {
    if (ready && !reported.current) {
      reported.current = true;
      report({ name: 'screen_ready', screen, ms: Math.round(performance.now() - start.current) });
    }
  }, [ready, screen, report]);

  useEffect(() => () => {
    if (!reported.current) {                                     // left before content loaded
      report({ name: 'screen_abandoned', screen, ms: Math.round(performance.now() - start.current) });
    }
  }, [screen, report]);
}

// const { data } = usePayments(); useScreenTiming('PaymentHistory', data !== undefined, telemetry.report);
```

* "Screen ready" measures what users experience — time until content is usable — rather than when a component mounted.
* Reporting abandonment captures users who gave up waiting, which pure load-time metrics miss.
* Reports go into a batched, bounded telemetry queue; with Hermes, `performance.now()` provides a monotonic clock.

---

## 16. FinTech Example

### Payment Funnels

PayFlow tracks each payment as a funnel of client and server events sharing a trace ID: `pay_tapped` → `payment_created` → `bank_redirect_started` → `bank_redirect_returned` → `payment_confirmed`. Drop-off between any two steps, segmented by bank, method, app version, and OS, pinpoints where payments get stuck — including steps that happen entirely on the phone.

### Per-Dependency Dashboards

Each bank and gateway gets success-rate and latency panels. When one bank degrades, routing ([Reliability](../reliability/README.md)) can shift traffic, and support knows what to tell users. Logs record decline reasons as codes, never card numbers.

---

## 17. EdTech Example

| EduVerse signal | Source | Used for |
| --------------- | ------ | -------- |
| Video startup time, rebuffer ratio | Player telemetry | CDN and bitrate tuning |
| Quiz submission success | Client + server | Exam-day SLO |
| Screen ready time on low-end devices | Client timing | Performance budgets |
| Crash-free users per version | Crash reporting | Rollout gates |
| Offline sync backlog age | Client metric | Detecting stuck sync |

---

## 18. AI Example

* **AI-specific latency.** Track time to first token and tokens per second as well as total duration; users judge streaming responses by the first token.
* **Cost as a signal.** Tokens per request and per user, cache hit rate, and cost per successful answer belong on dashboards next to latency.
* **Quality signals.** Thumbs up/down, regenerate rate, and validation failures (malformed JSON, refusals) are AI's equivalent of error rate.
* **Privacy.** Prompts and responses can contain personal data; log them only with consent, scrubbing, access controls, and short retention — or log only metadata.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing app quality monitoring, you would track crash-free users, ANRs, and startup time per version to gate rollouts. |
| **Stripe** | If designing API observability, you would attach a request ID to every response and log so merchants and support can trace issues. |
| **Adyen** | If designing payment monitoring, you would segment success rates by issuer, method, and region. |
| **Razorpay** | If designing checkout analytics, you would instrument each funnel step so drop-offs show exactly where payments stall. |
| **PhonePe** | If designing on-call alerting, you would page on payment success burn rate rather than server CPU. |
| **Physics Wallah** | If designing live-class monitoring, you would track join time and rebuffering per region and network type. |
| **Teachmint** | If designing app performance tracking, you would measure screen ready time on low-end devices. |

---

## 20. Architecture Insight

A Staff Engineer treats telemetry as a **product with a schema, a budget, and privacy rules**, designed before incidents rather than during them.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Detail | Log everything — expensive, noisy | Metrics + sampled traces — cheap, enough |
| Alerts | Cause-based — many, noisy | Symptom/SLO-based — few, user-impacting |
| Vantage point | Server only — blind to devices | Client + server — complete picture |
| Labels | Rich labels — flexible, costly | Low-cardinality labels — cheap, plan ahead |
| Privacy | Collect freely | Minimize, scrub, consent, retain briefly |

How experienced teams apply this:

* **Define client-side SLIs** for critical journeys, measured on devices.
* **Propagate trace context from the app** through every service.
* **Version the telemetry schema** and review new events like API changes.
* **Alert on burn rates**, investigate with segments, traces, and logs.
* **Budget telemetry cost and device overhead** explicitly.

Experienced engineers ask:

> "If this broke for one bank on one app version tonight, how long would it take us to know — and to know why?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's on-call engineers receive about 40 alerts a week — mostly CPU, memory, and pod-restart alerts — yet the 3.8.0 redirect bug went unnoticed for hours because no alert fired.

**Should the team:**

* **Option A** — Add more cause-based alerts (more resource thresholds, more health checks) to cover more failure modes?
* **Option B** — Replace most of them with SLO burn-rate alerts on user-facing signals — payment success and latency — measured both on the server and from client telemetry, segmented on dashboards?

<!-- diagram: diagrams/13-alert-decision.mmd -->
```mermaid
flowchart TB
    Start["on-call gets 40 alerts a week<br/>misses real outages"] --> A
    Start --> B
    subgraph A["Option A — alert on causes"]
        A1["CPU > 80%, disk, pod restarts"] --> A2["noisy · misses client-side failures"]
    end
    subgraph B["Option B — alert on symptoms"]
        B1["SLO burn rate on success<br/>and latency, server + client"] --> B2["few alerts · all user-impacting"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A adds noise without fixing the blind spot. Resource alerts fire when nothing is wrong for users (a CPU spike during a batch job) and stay silent when users suffer for reasons outside the servers — exactly what happened with the redirect bug. Engineers learn to ignore pages.

Option B pages only when users are affected and the error budget is burning fast, regardless of cause — including failures that never reach the server, because client-side completion rates are part of the SLI. Resource metrics move to dashboards for investigation. Alert volume falls, and every page matters.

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

* Observability is understanding a system's behavior from its telemetry, including unanticipated questions.
* Metrics detect, traces locate, and logs explain; link them with trace IDs.
* The golden signals — latency, traffic, errors, saturation — summarize health; use percentiles from histograms, not averages.
* Mobile apps must emit their own telemetry: server data can't see what never reached the server.
* Keep metric labels low-cardinality, sample traces, bound device buffers, and scrub personal data.
* Alert on user-facing SLO burn rates; investigate by segmenting, then tracing, then reading logs.

**Next chapters:** [Caching](../caching/README.md) · [Offline Sync](../offline-sync/README.md) · [Analytics](../analytics/README.md)

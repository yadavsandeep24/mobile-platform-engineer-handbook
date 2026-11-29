# Reliability

> **Volume 8 – System Design**
>
> *"Everything fails. Reliable systems decide in advance what failing looks like."*

---

## 1. Introduction

It's the first evening of PayFlow's festival sale. Traffic is high but well within capacity — until an external fraud-scoring vendor starts responding in 10 seconds instead of 200 milliseconds.

PayFlow's payment API calls the vendor on every payment and waits. Within a minute, every worker thread is stuck waiting on the fraud check. New requests queue behind them — including requests that never touch the vendor, like login and payment history. Apps time out and retry, adding load. Checkout is down, and nothing in PayFlow itself has crashed.

This is a **cascading failure**: one slow dependency consumed shared resources, and the failure spread to everything. **Reliability** is a system's ability to keep doing its job — correctly and on time — despite failures in hardware, networks, dependencies, deploys, and its own bugs.

At scale, failures aren't exceptional; they're constant. Disks die, networks drop packets, vendors slow down, and bad builds ship. Reliable systems are designed so that each failure stays small: bounded by timeouts, contained by bulkheads, stopped by circuit breakers, and hidden from users by graceful degradation. On mobile, reliability also means apps that survive bad networks, crash rarely, and can be switched to safe behavior without a new release.

<!-- diagram: diagrams/01-cascading-failure.mmd -->
```mermaid
flowchart TB
    F["fraud vendor slows<br/>200 ms → 10 s"] --> T["payment API threads<br/>all waiting on it"]
    T --> P["no threads left for<br/>any request"]
    P --> C["checkout, history, login<br/>all time out"]
    C --> R["apps retry →<br/>more load"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Define SLIs, SLOs, SLAs, and error budgets, and compute availability in "nines".
* Calculate the availability of dependencies in series and in parallel.
* Apply timeouts, safe retries, circuit breakers, bulkheads, and load shedding.
* Design graceful degradation so core flows survive dependency failures.
* Make mobile releases safe with staged rollouts, kill switches, and forced updates.
* Handle unknown outcomes in payments without losing or duplicating money.

---

## 2. Why Does Reliability Matter?

### Failure Is Normal at Scale

With thousands of servers, some are always failing. With dozens of dependencies, some are always degraded. Google's Site Reliability Engineering practice, described publicly in the 2010s, reframed reliability as an engineering discipline: measure it, set explicit targets, and spend a deliberate **error budget** on change.

### 100% Is the Wrong Target

Every extra "nine" of availability costs much more engineering than the last, and users can't tell 99.999% from 99.99% when their own phone's network fails more often than that. The question is: **how reliable does this feature need to be**, measured from the user's point of view?

### Mobile Adds Its Own Failures

* Networks are slow, lossy, and switch between Wi-Fi and cellular.
* Apps are killed in the background at any moment.
* Shipped app versions **can't be rolled back** — a bad build lives on users' phones until they update.
* Devices vary enormously in memory, storage, and OS version.

> **Clarification:** **Availability** (is it up?) is one part of reliability. Correctness (did it do the right thing?), latency (was it fast enough?), and durability (is the data still there?) matter just as much — a payment API that is "up" but double-charges isn't reliable.

---

## 3. Problem Statement

> **How can a system keep serving users correctly and on time when its components and dependencies fail — and how do we measure whether it does?**

### EduVerse

Exam submissions must never be lost; video lessons should keep playing at lower quality when the CDN struggles; the AI tutor may fail without breaking the rest of the app.

### PayFlow

Payments must never be lost or duplicated; a slow fraud vendor or bank gateway must not take down checkout; a bad app release must be containable within hours.

### Engineering Challenge

| Application     | Failure | Reliable behavior |
| --------------- | ------- | ----------------- |
| Messaging App | Server unreachable | Queue messages locally, send later |
| Video Streaming | CDN degradation | Lower bitrate, switch CDN |
| FinTech App | Bank gateway timeout | Mark pending, reconcile, never double charge |
| EdTech App | Upload fails at deadline | Persist locally, retry, show clear status |
| AI Assistant | Model provider outage | Fallback model or cached answers |

Engineers must decide:

* What does "working" mean for each feature, and what target do we set?
* What happens when each dependency is slow or down?
* Which failures may the user see, and which must be hidden?
* How do we stop a bad release quickly?

---

## 4. Internal Working

### Measuring Reliability: SLI, SLO, SLA

| Term | Meaning | Example |
| ---- | ------- | ------- |
| **SLI** (indicator) | A measured ratio of good events | Payments confirmed within 2 s ÷ all payments |
| **SLO** (objective) | Internal target for the SLI | 99.9% over a rolling 30 days |
| **Error budget** | Allowed failure: 1 − SLO | 0.1% ≈ 43 minutes of failure per 30 days |
| **SLA** (agreement) | External promise with consequences | 99.5%, or service credits |

<!-- diagram: diagrams/02-sli-slo-sla.mmd -->
```mermaid
flowchart TB
    SLI["SLI · measurement<br/>share of payments confirmed in < 2 s"] --> SLO["SLO · internal target<br/>99.9% over 30 days"]
    SLO --> EB["error budget<br/>0.1% = 43 minutes of failure"]
    SLO --> SLA["SLA · contract<br/>99.5% or service credits"]
```

When the error budget is healthy, teams ship faster; when it's spent, they slow releases and fix reliability. This turns "is it reliable enough?" from an argument into a number.

### Redundancy and Failover

Run more than one of everything that can fail: several API instances, database replicas with automatic failover, multiple availability zones, and — for critical dependencies like payment gateways — more than one provider. Redundancy only helps if failover is automatic and tested.

### Timeouts

Every network call needs a timeout. Without one, a slow dependency holds a thread, a connection, and the user's patience indefinitely. Set timeouts from the dependency's normal latency (for example, a little above its p99) and the caller's own deadline.

<!-- diagram: diagrams/05-timeouts.mmd -->
```mermaid
flowchart TB
    R["call fraud check"] --> W{"answer within 800 ms?"}
    W -->|"yes"| U["use answer"]
    W -->|"no"| F["stop waiting · free the thread"]
    F --> D["fallback decision"]
```

### Safe Retries

Retries fix transient failures — a dropped connection, a `503` — but they multiply load and can repeat side effects. Retry only when the failure is transient **and** the operation is idempotent (a `GET`, or a `POST` with an idempotency key), with exponential backoff, jitter, and a small cap ([Scalability §10](../scalability/README.md#10-kotlin-example)).

<!-- diagram: diagrams/06-safe-retries.mmd -->
```mermaid
flowchart TB
    E["request failed"] --> T{"transient?<br/>timeout · 503 · reset"}
    T -->|"no · 400, 401, 422"| X["don't retry"]
    T -->|"yes"| I{"idempotent?<br/>GET or idempotency key"}
    I -->|"no"| X
    I -->|"yes"| B["retry with backoff + jitter<br/>max 3 attempts"]
```

### Circuit Breakers

A **circuit breaker** wraps calls to a dependency. While calls succeed, it's **closed**. After too many failures, it **opens**: calls fail immediately (or go to a fallback) without waiting. After a cool-down, it goes **half-open** and lets a trial call through; success closes it, failure re-opens it. Failing fast frees resources and gives the dependency room to recover.

<!-- diagram: diagrams/07-breaker-states.mmd -->
```mermaid
flowchart TB
    C["CLOSED<br/>calls pass through"] -->|"failures ≥ threshold"| O["OPEN<br/>fail fast · use fallback"]
    O -->|"after cool-down"| H["HALF-OPEN<br/>allow a trial call"]
    H -->|"trial succeeds"| C
    H -->|"trial fails"| O
```

### Bulkheads

Ships have watertight compartments so one breach doesn't sink the vessel. A **bulkhead** gives each dependency its own limited pool of threads or connections, so one slow dependency can only exhaust its own pool.

<!-- diagram: diagrams/09-bulkheads.mmd -->
```mermaid
flowchart TB
    API["payment API"] --> P1["pool A · 20 threads<br/>fraud vendor"]
    API --> P2["pool B · 40 threads<br/>bank gateway"]
    API --> P3["pool C · 10 threads<br/>receipts"]
    P1 --> X["fraud slow → only pool A fills"]
    P2 --> OK["payments still reach the bank"]
```

### Load Shedding and Rate Limiting

When demand exceeds capacity, serving everyone slowly is worse than serving most people well. **Load shedding** rejects low-priority requests early (`429` or `503` with `Retry-After`) so critical ones succeed. **Rate limiting** caps each client or tenant so no one can monopolize capacity.

<!-- diagram: diagrams/10-load-shedding.mmd -->
```mermaid
flowchart TB
    In["incoming requests"] --> Q{"server overloaded?"}
    Q -->|"no"| All["serve everything"]
    Q -->|"yes"| P{"priority"}
    P -->|"payment, login"| Serve["serve"]
    P -->|"history, analytics"| Rej["429 + Retry-After"]
```

### Graceful Degradation

Decide in advance what each screen does when a dependency fails: show cached data, hide a non-essential section, lower video quality, or offer a simpler path. The core job — paying, submitting, watching — keeps working.

<!-- diagram: diagrams/11-degradation.mmd -->
```mermaid
flowchart TB
    D["recommendation service down"] --> H["home screen shows<br/>popular courses from cache"]
    V["video CDN slow"] --> L["lower bitrate"]
    A["AI tutor down"] --> M["show saved notes and FAQs"]
    H ~~~ K["core flows keep working"]
```

---

## 5. Availability Representation

Availability is usually expressed as the fraction of time (or of requests) that a service works:

| Availability | Downtime per 30 days | Downtime per year |
| -----------: | -------------------: | ----------------: |
| 99% | 7.2 hours | ~3.65 days |
| 99.5% | 3.6 hours | ~1.8 days |
| 99.9% | 43.2 minutes | ~8.8 hours |
| 99.99% | 4.3 minutes | ~53 minutes |
| 99.999% | 26 seconds | ~5.3 minutes |

<!-- diagram: diagrams/03-nines.mmd -->
```mermaid
flowchart TB
    A["99% · 7.2 h per 30 days"] --> B["99.9% · 43 min"]
    B --> C["99.99% · 4.3 min"]
    C --> D["99.999% · 26 s"]
    D --> N["each nine costs<br/>far more engineering"]
```

> **Note:** Request-based SLIs ("99.9% of requests succeed") usually reflect user experience better than time-based uptime, because an outage at 3 a.m. affects far fewer users than one at 8 p.m.

### Mobile Reliability Signals

| Signal | Typical meaning |
| ------ | --------------- |
| Crash-free users / sessions | Share of users or sessions without a crash |
| ANR rate (Android) | App not responding — main thread blocked ~5 s |
| App hangs (iOS) | Main thread unresponsive |
| Network error rate | Requests failing from the client's view |
| Successful-action rate | e.g. payments completed ÷ payments started |

---

## 6. Step-by-Step Execution

Let's trace a circuit breaker protecting PayFlow's fraud check: failure threshold 3 consecutive failures, cool-down 30 seconds, per-call timeout 800 ms.

<!-- diagram: diagrams/08-breaker-trace.mmd -->
```mermaid
flowchart TB
    T1["10:00:00 · 3 timeouts in a row → OPEN"] --> T2["10:00:01–29 · calls fail fast<br/>fallback rules decide"]
    T2 --> T3["10:00:30 · HALF-OPEN · trial call times out → OPEN"]
    T3 --> T4["10:01:00 · HALF-OPEN · trial succeeds → CLOSED"]
    T4 --> T5["normal traffic resumes"]
```

**Step 1 (09:59):** The breaker is **closed**. Fraud checks return in ~200 ms; payments flow normally.

**Step 2 (10:00:00):** The vendor degrades. Three consecutive calls hit the 800 ms timeout. The failure count reaches 3 → the breaker **opens**.

**Step 3 (10:00:01–10:00:29):** Every call fails immediately — no waiting. PayFlow's fallback applies: low-risk payments (small amounts, known devices, trusted merchants) proceed on internal rules; high-risk payments are held for review. Threads stay free; checkout stays up.

**Step 4 (10:00:30):** The cool-down ends → **half-open**. One trial call is allowed. It times out → the breaker **opens** again for another 30 seconds.

**Step 5 (10:01:00):** Half-open again. The trial call succeeds in 210 ms → the breaker **closes** and the failure count resets.

**Step 6:** Held high-risk payments are re-checked from the review queue; normal traffic resumes.

Without the breaker, each payment would have waited the full timeout (or longer), and the vendor would have received the full retry load while trying to recover.

---

## 7. Availability Math

### Dependencies in Series

If a request needs several components to all work, their availabilities **multiply**:

```
A_total = A₁ × A₂ × … × Aₙ
API 99.95% × database 99.99% × fraud vendor 99.9% ≈ 99.84%
```

Every hard dependency lowers the ceiling. Three dependencies at 99.9% each give about 99.7%. That's why critical paths should have as few synchronous dependencies as possible, and why optional dependencies need fallbacks that remove them from the series.

<!-- diagram: diagrams/04-composition.mmd -->
```mermaid
flowchart TB
    subgraph S["in series · all must work"]
        s1["API 99.95%"] --> s2["DB 99.99%"] --> s3["fraud 99.9%"]
        s3 --> s4["total ≈ 99.84%"]
    end
    subgraph P["in parallel · any one works"]
        p1["replica 99%"] ~~~ p2["replica 99%"]
        p2 --> p3["total = 1 − 0.01² = 99.99%"]
    end
    S ~~~ P
```

### Redundancy in Parallel

If any one of several independent copies is enough, **unavailabilities multiply**:

```
A_total = 1 − (1 − A)ⁿ
two replicas at 99% → 1 − 0.01² = 99.99%
```

This assumes failures are independent. Replicas in the same data center, on the same software version, or sharing a configuration often fail together — which is why regions, gradual rollouts, and diverse providers matter.

### Retries and Availability

A retry turns two independent tries at 99% into 1 − 0.01² = 99.99% success — for transient, independent failures. During a real outage, failures are correlated, retries don't help, and they add load. Hence: few retries, backoff, jitter, and circuit breakers.

---

## 8. Error Budgets and Capacity for Failure

### Spending the Budget

A 99.9% SLO over 30 days allows 43.2 minutes of failure. A bad deploy that breaks 10% of requests for 2 hours consumes 12 minutes' worth of budget (10% × 120 minutes). Teams track budget burn rate and alert when it's spent too fast — for example, at a pace that would exhaust the month's budget in a few days.

### N+1 and N+2

If the peak needs N servers, run at least N + 1 so one failure or deploy doesn't overload the rest; critical systems run N + 2, or spread across zones so losing an entire zone still leaves enough capacity. Capacity for failure is part of the capacity model ([Scalability §5](../scalability/README.md#5-capacity-model-representation)).

### Unknown Outcomes

A timeout doesn't mean the operation failed — the server may have completed it. For payments, a timed-out request is **unknown**, not failed. The app shows "pending", and the system resolves it by querying status with the same idempotency key, never by blindly charging again.

---

## 9. Advantages and Risks

**Advantages of reliability engineering:**

* Failures stay small and local instead of cascading.
* Users keep their core flows during partial outages.
* Error budgets balance speed of change against stability with data.
* Incidents are shorter because systems fail in known ways.

**Risks:**

* **Missing timeouts** — the root of most cascading failures.
* **Retry storms** — aggressive retries turning a blip into an outage.
* **Untested failover** — redundancy that fails when finally needed.
* **Correlated failures** — "independent" replicas sharing a bug or zone.
* **Silent degradation** — fallbacks that hide problems without alerting anyone.
* **Unrecallable releases** — mobile builds that can't be switched off remotely.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Minimal circuit breaker. [now] is injectable so behavior is testable. */
class CircuitBreaker(
    private val failureThreshold: Int = 3,
    private val coolDownMillis: Long = 30_000,
    private val now: () -> Long = System::currentTimeMillis,
) {
    enum class State { CLOSED, OPEN, HALF_OPEN }

    var state = State.CLOSED
        private set
    private var failures = 0
    private var openedAt = 0L

    fun <T> call(block: () -> T, fallback: () -> T): T {
        if (state == State.OPEN) {
            if (now() - openedAt < coolDownMillis) return fallback()   // fail fast
            state = State.HALF_OPEN                                     // allow one trial
        }
        return try {
            block().also { failures = 0; state = State.CLOSED }
        } catch (e: Exception) {
            failures++
            if (state == State.HALF_OPEN || failures >= failureThreshold) {
                state = State.OPEN
                openedAt = now()
            }
            fallback()
        }
    }
}

fun main() {
    var clock = 0L
    val breaker = CircuitBreaker(now = { clock })
    val down = { throw RuntimeException("timeout") }
    val up = { "score: low risk" }
    val rules = { "fallback: rules decided" }

    repeat(3) { breaker.call(down, rules) }
    println(breaker.state)                         // OPEN
    clock = 10_000; println(breaker.call(up, rules))   // fallback: rules decided (still cooling down)
    clock = 30_000; breaker.call(down, rules); println(breaker.state)   // OPEN (trial failed)
    clock = 60_000; println(breaker.call(up, rules)); println(breaker.state)   // score: low risk, CLOSED
}
```

What happens internally:

* While open, `call` returns the fallback without invoking the dependency, so no thread waits on a dead vendor.
* After the cool-down, exactly one trial runs in the half-open state; its result decides whether to close or re-open.
* Production versions (for example Resilience4j) add sliding failure-rate windows, slow-call detection, concurrency limits for half-open trials, and metrics.

---

## 11. Dart Example

```dart
import 'dart:async';

/// Fetches fresh data with a deadline, falling back to the last good value.
class ResilientValue<T> {
  ResilientValue(this._fetch, {this.timeout = const Duration(seconds: 2)});
  final Future<T> Function() _fetch;
  final Duration timeout;
  T? _lastGood;

  Future<({T? value, bool stale})> get() async {
    try {
      final v = await _fetch().timeout(timeout);
      _lastGood = v;
      return (value: v, stale: false);
    } on TimeoutException {
      return (value: _lastGood, stale: true);
    } catch (_) {
      return (value: _lastGood, stale: true);
    }
  }
}

Future<void> main() async {
  var slow = false;
  final timetable = ResilientValue<String>(() async {
    if (slow) await Future<void>.delayed(const Duration(seconds: 5));
    return 'Maths 9:00, Physics 10:30';
  }, timeout: const Duration(milliseconds: 300));

  print(await timetable.get());   // (stale: false, value: Maths 9:00, Physics 10:30)
  slow = true;
  print(await timetable.get());   // (stale: true, value: Maths 9:00, Physics 10:30)
}
```

* `Future.timeout` bounds the wait; the screen shows the last good timetable with a "may be out of date" label instead of a spinner.
* The underlying request isn't cancelled by `timeout` — production code also cancels it (for example with an HTTP client that supports aborting) so it doesn't waste data.

---

## 12. Android Example

```kotlin
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import com.google.android.play.core.appupdate.AppUpdateManagerFactory
import com.google.android.play.core.appupdate.AppUpdateOptions
import com.google.android.play.core.install.model.AppUpdateType
import com.google.android.play.core.install.model.UpdateAvailability

/** Forces an update when remote config marks this version as unsafe (e.g. a payment bug). */
class CheckoutActivity : ComponentActivity() {
    private val updateLauncher =
        registerForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) { /* re-check on return */ }

    fun enforceMinimumVersion(minimumVersionCode: Long, currentVersionCode: Long) {
        if (currentVersionCode >= minimumVersionCode) return
        val manager = AppUpdateManagerFactory.create(this)
        manager.appUpdateInfo.addOnSuccessListener { info ->
            if (info.updateAvailability() == UpdateAvailability.UPDATE_AVAILABLE &&
                info.isUpdateTypeAllowed(AppUpdateType.IMMEDIATE)
            ) {
                manager.startUpdateFlowForResult(
                    info, updateLauncher, AppUpdateOptions.newBuilder(AppUpdateType.IMMEDIATE).build(),
                )
            }
        }
    }
}
```

* A shipped APK can't be recalled, so apps fetch a **minimum supported version** (and feature flags) from remote config at startup.
* For a dangerous bug, the server raises the minimum version and the Play in-app updates API shows a blocking update screen. Less severe problems are handled by switching the affected feature off with a flag.
* Combine this with staged rollouts in the Play Console: halt at 1–10% if crash-free rate or payment success drops.

<!-- diagram: diagrams/12-release-safety.mmd -->
```mermaid
flowchart TB
    B["new build"] --> S["staged rollout<br/>1% → 10% → 50% → 100%"]
    S --> W{"crash-free rate<br/>and key metrics OK?"}
    W -->|"no"| H["halt rollout · flag off feature"]
    W -->|"yes"| N["continue"]
    H --> U["broken versions already installed:<br/>kill switch or forced update"]
```

---

## 13. Flutter Example

```dart
import 'dart:ui';
import 'package:flutter/material.dart';

void main() {
  FlutterError.onError = (details) {
    FlutterError.presentError(details);
    // report(details.exception, details.stack);   // send to crash reporting
  };
  PlatformDispatcher.instance.onError = (error, stack) {
    // report(error, stack);                        // uncaught async errors
    return true;                                     // handled: don't crash the app
  };
  ErrorWidget.builder = (details) => const Center(   // replace the red error screen in release
        child: Text('This section is unavailable right now.'),
      );
  runApp(const MaterialApp(home: Scaffold(body: Center(child: Text('EduVerse')))));
}
```

* `FlutterError.onError` catches framework errors (build, layout, paint); `PlatformDispatcher.onError` catches uncaught asynchronous errors.
* `ErrorWidget.builder` replaces a broken widget with a calm placeholder, so one failing section doesn't ruin the whole screen.
* Reporting these errors with context (screen, app version, device) feeds the crash-free and error-rate SLIs.

---

## 14. iOS Example

```swift
import Foundation

enum ReliableClient {
    static let session: URLSession = {
        let config = URLSessionConfiguration.default
        config.timeoutIntervalForRequest = 10        // max idle time waiting for data
        config.timeoutIntervalForResource = 60       // max total time for the transfer
        config.waitsForConnectivity = true           // wait for a network instead of failing instantly
        return URLSession(configuration: config)
    }()

    /// Retries GET requests on transient failures with exponential backoff and jitter.
    static func get(_ url: URL, maxAttempts: Int = 3) async throws -> Data {
        var attempt = 0
        while true {
            do {
                let (data, response) = try await session.data(from: url)
                if let http = response as? HTTPURLResponse, (500...599).contains(http.statusCode),
                   attempt + 1 < maxAttempts {
                    throw URLError(.badServerResponse)       // treat 5xx as transient
                }
                return data
            } catch let error as URLError where attempt + 1 < maxAttempts &&
                [.timedOut, .networkConnectionLost, .badServerResponse].contains(error.code) {
                attempt += 1
                let ceiling = 0.5 * pow(2, Double(attempt))
                try await Task.sleep(nanoseconds: UInt64(Double.random(in: 0...ceiling) * 1e9))
            }
        }
    }
}
```

* Explicit request and resource timeouts bound how long the app waits; `waitsForConnectivity` avoids failing instantly when the device is briefly offline.
* Only `GET` is retried here; a payment `POST` would be retried only with an idempotency key.
* Non-transient errors (bad URL, cancelled, 4xx) propagate immediately.

---

## 15. React Native Example

```tsx
import React from 'react';
import { Text, View } from 'react-native';

type Props = { name: string; children: React.ReactNode };
type State = { failed: boolean };

/** Contains rendering errors to one section of the screen. */
export class SectionBoundary extends React.Component<Props, State> {
  state: State = { failed: false };

  static getDerivedStateFromError(): State {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    // report(error, { section: this.props.name, stack: info.componentStack });
  }

  render() {
    if (this.state.failed) {
      return (
        <View>
          <Text>{this.props.name} is unavailable right now.</Text>
        </View>
      );
    }
    return this.props.children;
  }
}

// <SectionBoundary name="Recommendations"><Recommendations /></SectionBoundary>
```

* An error boundary catches errors thrown while rendering its children, so a crash in the recommendations carousel doesn't blank the whole home screen.
* Error boundaries don't catch errors in event handlers or async code — handle those with `try/catch` and a global handler that reports them.

---

## 16. FinTech Example

### Never Lose, Never Duplicate

PayFlow's reliability rules for payments:

* Every payment has a client-generated **idempotency key**, persisted before the first attempt.
* A timeout means **unknown**, not failed. The app shows "Payment pending" and queries status with the same key; the backend reconciles with the bank.
* Retries reuse the same key, so the bank sees at most one charge.

### Multi-Gateway Failover

PayFlow routes payments through more than one gateway. Each gateway sits behind its own circuit breaker and bulkhead; when one degrades, its breaker opens and traffic shifts to the others. Gateway health — success rate and latency per bank and method — drives routing in real time.

---

## 17. EdTech Example

| EduVerse feature | Reliability design |
| ---------------- | ------------------ |
| Exam submission | Persist locally first; retry with backoff; server dedupes by submission ID |
| Video lessons | Adaptive bitrate; secondary CDN on errors |
| AI tutor | Timeout + fallback to saved notes and FAQs |
| Timetable | Last good copy shown when the network fails |
| App releases | Staged rollout, crash-free gate, remote kill switches |

---

## 18. AI Example

* **Model providers fail and slow down.** Wrap LLM calls with timeouts (often longer than ordinary APIs, but bounded), a circuit breaker, and a fallback — a smaller or self-hosted model, a cached answer, or a polite "try again" message.
* **Streaming changes timeouts.** Measure time to first token and maximum gap between tokens, not just total duration.
* **Retries cost money.** A retried long generation can double cost; retry only on clearly transient errors, and cap retries.
* **Validate outputs.** A model that returns malformed JSON is a failure too — validate, repair, or retry once with a stricter prompt before falling back.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a consumer app's release process, you would gate staged rollouts on crash-free rate and key success metrics. |
| **Stripe** | If designing payment retries, you would treat timeouts as unknown outcomes and resolve them with idempotency keys. |
| **Adyen** | If designing terminal payments, you would keep offline fallbacks with strict limits when the network fails. |
| **Juspay** | If designing payment routing, you would put each gateway behind a circuit breaker and shift traffic on degradation. |
| **Razorpay** | If designing webhook delivery, you would retry with backoff and dead-letter events that keep failing. |
| **Physics Wallah** | If designing live classes, you would degrade video quality before dropping a session. |
| **Teachmint** | If designing exam submission, you would persist answers locally until the server confirms them. |

---

## 20. Architecture Insight

A Staff Engineer designs for **how things fail**, not only for how they work.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Target | Higher SLO — fewer failures | Lower SLO — faster change, lower cost |
| Dependencies | Synchronous — simple, fragile | Async or optional with fallbacks — resilient |
| Retries | More retries — hide blips | Fewer retries — avoid storms |
| Failure handling | Fail fast — protect the system | Wait longer — succeed on slow responses |
| Mobile releases | Ship to everyone — fast | Staged + flags — slower, recoverable |

How experienced teams apply this:

* **Every network call has a timeout**, and every retry is idempotent, jittered, and capped.
* **Critical paths have few hard dependencies**; everything else degrades gracefully.
* **SLOs and error budgets** guide release pace.
* **Mobile builds ship behind flags** with a remote minimum-version check.
* **Failover is rehearsed** with game days and fault injection, not assumed.

Experienced engineers ask:

> "When this dependency is slow — not down, slow — what happens to everything else?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow calls an external fraud vendor on every payment. During peaks, the vendor's latency occasionally jumps from 200 ms to 10 s for several minutes.

**Should the team:**

* **Option A** — Give fraud calls a generous 10-second timeout and retry up to 3 times, so that every payment gets a real score?
* **Option B** — Use an 800 ms timeout, a circuit breaker, and a separate thread pool, with internal rules as the fallback (allow low-risk payments, hold high-risk ones for review)?

<!-- diagram: diagrams/13-fraud-decision.mmd -->
```mermaid
flowchart TB
    Start["fraud vendor latency<br/>spikes during a sale"] --> A
    Start --> B
    subgraph A["Option A — 10 s timeout, 3 retries"]
        A1["up to 30 s per payment"] --> A2["threads exhausted<br/>checkout down"]
    end
    subgraph B["Option B — 800 ms timeout + breaker + fallback"]
        B1["fail fast when vendor is down"] --> B2["rules decide · high-risk held<br/>checkout stays up"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A maximizes scoring coverage in theory, but during an incident each payment can wait up to 30 seconds. Threads fill, unrelated endpoints fail, users abandon checkout, and the vendor receives triple load while it's struggling. The failure cascades.

Option B bounds the cost of the vendor at 800 ms per call, isolates it in its own pool, and stops calling it entirely while it's unhealthy. The fallback rules keep checkout running with an accepted, measured risk: small payments from known devices proceed, and anything risky is held and re-scored later. Alerts fire when the breaker opens, so the degradation is visible.

Production systems choose **Option B**. Reliability means deciding ahead of time what "degraded but safe" looks like.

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

* Reliability is doing the right thing, on time, despite failures; availability is one part of it.
* SLIs measure, SLOs target, error budgets balance change against stability, and SLAs are external promises.
* Dependencies in series multiply availability down; redundancy in parallel multiplies unavailability down.
* Timeouts, safe retries, circuit breakers, bulkheads, and load shedding keep failures from cascading.
* Graceful degradation keeps core flows working when dependencies fail.
* Mobile releases can't be rolled back: use staged rollouts, feature flags, kill switches, and forced updates.
* In payments, a timeout is an unknown outcome — resolve it with idempotency keys, never with blind retries.

**Next chapters:** [Scalability](../scalability/README.md) · [Caching](../caching/README.md) · [Observability](../observability/README.md)

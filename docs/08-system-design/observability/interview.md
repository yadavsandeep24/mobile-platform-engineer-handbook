# Observability — Interview Questions

## Beginner

1. What is observability, and how is it different from monitoring?
2. What are metrics, logs, and traces?
3. What are the four golden signals?
4. Why are percentiles better than averages for latency?
5. Why do mobile apps need their own telemetry?

## Intermediate

1. What is a distributed trace, and how does trace context propagate from an app?
2. What makes a log "structured", and why does it matter?
3. What is metric cardinality, and why can it explode?
4. Why should latency be recorded in histograms?
5. Which signals would you track for a mobile app's performance?

## Senior

1. What is SLO burn-rate alerting, and why is it better than threshold alerts?
2. How do you design client telemetry that doesn't hurt battery, data, or privacy?
3. Compare head and tail sampling for traces.
4. Walk through investigating a drop in payment success rate.
5. How do you keep personal data out of logs and traces?

## Staff Engineer

1. Design end-to-end observability for PayFlow's checkout across apps, services, and banks.
2. Telemetry costs have tripled in a year. How do you bring them down without losing visibility?
3. How would you use observability data to gate mobile releases?

---

# Model Interview Answers

## Beginner

### Q1. What is observability, and how is it different from monitoring?

**Answer**

Monitoring watches predefined indicators — CPU, error counts, health checks — and alerts when they cross thresholds; it answers questions you anticipated. Observability is the property of a system that lets you understand its internal behavior from the telemetry it emits, including questions you didn't anticipate, such as "why do payments fail only for one bank on one app version?" Monitoring is something you do; observability is something you design into the system.

---

### Q2. What are metrics, logs, and traces?

**Answer**

Metrics are numeric measurements aggregated over time — request counts, error rates, latency histograms — cheap to store and ideal for dashboards and alerts. Logs are timestamped records of individual events, best as structured key-value data, providing detailed context. Traces follow one request through every service it touches as a tree of timed spans, showing where time is spent. Metrics tell you something is wrong, traces show where, and logs explain why.

---

### Q3. What are the four golden signals?

**Answer**

Latency (how long requests take, ideally as percentiles), traffic (how much demand, such as requests per second), errors (the rate of failed requests), and saturation (how full the service is — CPU, memory, connection pools, queue depth). Together they summarize the health of almost any service and are a good starting point for dashboards.

---

### Q4. Why are percentiles better than averages for latency?

**Answer**

Averages hide the slow tail. If 98 requests take 200 ms and 2 take 9 seconds, the average is 376 ms, which looks acceptable, but 1 in 100 users waits 9 seconds — and heavy users make many requests, so most of them eventually hit the tail. Percentiles such as p95 and p99 show what the slowest users experience. Track p50 for typical experience and p95/p99 for the tail.

---

### Q5. Why do mobile apps need their own telemetry?

**Answer**

Many failures never reach the server: no network, a crash before the request, a stuck WebView, slow rendering, or a long cold start. Server logs also lack device context — app version, OS, device model, network type. Client telemetry such as crash reports, performance metrics, and funnel events, tagged with version and platform, reveals problems the server can't see and lets teams segment by the factors that cause mobile-specific bugs.

---

## Intermediate

### Q1. What is a distributed trace, and how does trace context propagate from an app?

**Answer**

A distributed trace records one operation across multiple components as spans — each with a start time, duration, and parent — sharing a trace ID. The app starts the trace when the user acts (for example, taps "Pay"), creates a span, and sends the context in a header such as W3C `traceparent` with each request. Each backend service reads the header, creates child spans for its work, and forwards the context to its own calls. A tracing backend assembles the spans into a timeline showing where time went, from the phone to the bank.

---

### Q2. What makes a log "structured", and why does it matter?

**Answer**

A structured log records an event as key-value fields — `event=payment_failed reason=bank_timeout bank=HDFX app_version=3.8.0 trace_id=abc` — instead of a free-text sentence. Structured logs can be filtered, grouped, and counted ("failures by reason and bank in the last hour"), joined with traces through the trace ID, and turned into metrics. Free text requires fragile parsing and makes those questions slow or impossible.

---

### Q3. What is metric cardinality, and why can it explode?

**Answer**

Cardinality is the number of unique time series a metric produces — one per distinct combination of label values. Labels with few values (bank, platform, app version) keep it manageable; labels with unbounded values (user ID, payment ID, full URL) multiply it by millions, overwhelming storage and query engines and driving costs up. Keep metric labels low-cardinality and put identifiers in logs and traces, where per-event detail belongs.

---

### Q4. Why should latency be recorded in histograms?

**Answer**

A histogram counts observations per latency bucket. Recording is cheap — one counter increment — and histograms from many servers or devices can be merged by adding counts, after which percentiles can be estimated correctly. Percentiles computed per server or per device can't be averaged into a correct global percentile. Bucket boundaries determine precision, so choose them around your SLO thresholds.

---

### Q5. Which signals would you track for a mobile app's performance?

**Answer**

Cold and warm start time, screen load (time until content is usable), slow and frozen frame rates, crash-free users and sessions, ANRs on Android and hangs on iOS, network request latency and error rates by carrier and region, and app size and memory. Segment all of them by app version, OS version, and device class, since problems often concentrate on old devices or a new release. Use tools such as Android vitals, JankStats, MetricKit, Flutter frame timings, and crash reporting SDKs.

---

## Senior

### Q1. What is SLO burn-rate alerting, and why is it better than threshold alerts?

**Answer**

Burn rate measures how fast the error budget is being consumed relative to an even pace. A burn rate of 1 would exhaust a 30-day budget in exactly 30 days; 14.4 would exhaust it in about two days. Burn-rate alerts combine a short window (to catch severe outages within minutes) with a longer window (to catch slow leaks), and page only when users are meaningfully affected. Fixed thresholds on errors or resources either fire on harmless blips or miss slow degradations, and cause-based alerts miss user-facing failures outside the servers. Burn rates tie alerts to user impact and reduce noise.

---

### Q2. How do you design client telemetry that doesn't hurt battery, data, or privacy?

**Answer**

Record events cheaply off the main thread into a bounded on-device buffer (dropping oldest or lowest-priority data when full), aggregate where possible (histograms instead of raw samples), and upload in compressed batches at sensible intervals, deferring bulky data to Wi-Fi. Sample detailed events on a fraction of devices, and use remote config to tune sampling and turn off noisy events. For privacy: define an event schema, forbid personal fields, scrub free text, use pseudonymous session IDs, honor consent and regional rules, and set retention limits. Measure the SDK's own CPU, memory, and battery overhead.

---

### Q3. Compare head and tail sampling for traces.

**Answer**

Head sampling decides at the start of a request whether to keep its trace — for example 1% — and propagates the decision. It's simple and cheap, but most errors and slow requests are dropped, because the decision is made before anyone knows whether the request will be interesting. Tail sampling buffers spans until the trace completes, then keeps all errors, slow traces, and a sample of normal ones. It captures rare failures but needs a collector that buffers traces, adding cost and complexity. Many systems combine them: light head sampling on clients, tail sampling in the collector.

---

### Q4. Walk through investigating a drop in payment success rate.

**Answer**

Confirm the drop and its scope from the SLI dashboard — client and server views — and note when it started, correlating with deploys, flag changes, and partner incidents. Segment by platform, app version, payment method, bank, region, and network to find where it concentrates. Pull traces for failing attempts in that segment to see which step fails or stalls, then read the structured logs on those traces for error codes and context. Mitigate first (flag off a feature, halt a rollout, shift routing), confirm recovery on the same SLI, then fix the root cause and write a blameless postmortem with follow-ups such as new panels, tests, or alerts.

---

### Q5. How do you keep personal data out of logs and traces?

**Answer**

Prevent it at the source: define an approved telemetry schema, use typed logging APIs instead of string formatting, and review new events in code review. Never log request or response bodies by default; log IDs, codes, and sizes instead. Use pseudonymous identifiers, and template IDs out of URL paths. Add automated scrubbing (emails, phone numbers, card-like numbers) in the SDK and the ingestion pipeline as a safety net, mark sensitive values private (iOS `Logger` does by default), restrict access to raw logs, and set short retention. Run periodic scans of stored telemetry for leaked data.

---

## Staff Engineer

### Q1. Design end-to-end observability for PayFlow's checkout across apps, services, and banks.

**Answer**

Define client-side SLIs — payments completed ÷ payments started, and time to confirmation — and server SLIs per service, with SLOs and burn-rate alerts. Instrument the app with OpenTelemetry-compatible spans for each checkout step, propagate `traceparent` through every service and into partner calls where supported, and record bank and gateway responses as structured events with standardized decline codes. Build dashboards per bank, method, platform, and app version, plus a funnel showing drop-off between steps. Use tail sampling to keep all failed and slow checkouts. Enforce a schema with no personal data, version it, and control cost with low-cardinality metric labels. Integrate deploys and flag changes as annotations so changes correlate with incidents, and run regular reviews of alert quality.

---

### Q2. Telemetry costs have tripled in a year. How do you bring them down without losing visibility?

**Answer**

Measure where cost comes from: series counts per metric, log volume per service and event, and trace volume. Remove high-cardinality labels and move identifiers into logs or traces; drop or aggregate verbose debug logs; convert high-volume log-based counts into metrics; adopt tail sampling so you keep errors and slow traces while dropping most routine ones; reduce client event volume with sampling and on-device aggregation; and tier retention (detailed data for days, aggregates for months). Give teams per-service budgets and dashboards of their telemetry cost. Confirm visibility is preserved by checking that recent incidents would still have been detected and diagnosed with the reduced data.

---

### Q3. How would you use observability data to gate mobile releases?

**Answer**

Define release health metrics per version: crash-free users, ANR and hang rates, startup time, key journey success rates (payments, submissions), and screen performance, compared against the previous version at the same rollout percentage and device mix. Automate the staged rollout: advance from 1% to 5% to 20% only when metrics stay within thresholds with enough sample size, and halt automatically on regressions, notifying the release owner. Tie feature flags into the same dashboards so a regression can be mitigated by turning off a feature instead of halting the whole release. Keep these dashboards visible to every team and review rollout decisions in release retrospectives.

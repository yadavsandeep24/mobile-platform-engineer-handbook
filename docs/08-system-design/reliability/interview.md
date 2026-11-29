# Reliability — Interview Questions

## Beginner

1. What is reliability, and how is it different from availability?
2. What are SLIs, SLOs, and SLAs?
3. Why does every network call need a timeout?
4. What does "three nines" mean in downtime?
5. Why can't a mobile app release be rolled back like a server deploy?

## Intermediate

1. When is it safe to retry a request?
2. How does a circuit breaker work?
3. What is a bulkhead, and what failure does it prevent?
4. How do you compute availability for dependencies in series and in parallel?
5. What is an error budget, and how do teams use it?

## Senior

1. Explain a cascading failure and the techniques that prevent it.
2. How should a payment app handle a request that timed out?
3. What is load shedding, and how do you decide what to shed?
4. How do you design graceful degradation for a home screen with five independent sections?
5. How do you make mobile releases safe and recoverable?

## Staff Engineer

1. Define SLOs for PayFlow's checkout and explain how you'd use them operationally.
2. Design multi-gateway payment routing that stays up when one gateway degrades.
3. How would you run a reliability program across ten mobile and backend teams?

---

# Model Interview Answers

## Beginner

### Q1. What is reliability, and how is it different from availability?

**Answer**

Reliability is a system's ability to keep doing its job correctly and on time despite failures. Availability is one part of it: the fraction of time or requests the system is up and responding. A system can be available but unreliable — for example, a payment API that responds but sometimes charges twice, or responds so slowly that users give up. Reliability also covers correctness, latency, and durability of data.

---

### Q2. What are SLIs, SLOs, and SLAs?

**Answer**

An SLI (service level indicator) is a measurement of good behavior, usually a ratio such as "payments confirmed within 2 seconds ÷ all payments". An SLO (service level objective) is the internal target for that SLI, such as 99.9% over 30 days. An SLA (service level agreement) is an external, contractual promise — usually looser than the SLO — with consequences like service credits if it's missed. Teams operate against SLOs and keep a margin before the SLA.

---

### Q3. Why does every network call need a timeout?

**Answer**

Without a timeout, a slow or unresponsive dependency makes the caller wait indefinitely, holding a thread, a connection, and memory — and leaving the user staring at a spinner. Enough stuck calls exhaust the caller's resources, so a problem in one dependency becomes an outage everywhere. A timeout bounds the cost of a slow dependency and lets the caller fall back, retry, or report an error. Timeouts are usually set slightly above the dependency's normal p99 latency.

---

### Q4. What does "three nines" mean in downtime?

**Answer**

Three nines is 99.9% availability, which allows 0.1% downtime: about 43 minutes per 30-day month, or roughly 8.8 hours per year. Each extra nine divides allowed downtime by ten — four nines is about 4.3 minutes per month. Higher targets cost much more engineering, so teams pick the level users actually need.

---

### Q5. Why can't a mobile app release be rolled back like a server deploy?

**Answer**

A server deploy can be reverted in minutes because the company controls the servers. A mobile release is installed on users' devices; once a version is out, the company can't remove it, and users update on their own schedule — some never. So a bad build may live for months. Mobile teams compensate with staged rollouts (halting at a small percentage), feature flags and kill switches controlled by the server, and forced updates for dangerous versions.

---

## Intermediate

### Q1. When is it safe to retry a request?

**Answer**

When the failure is transient and the operation is idempotent. Transient failures include timeouts, connection resets, and 503 or 502 responses; non-transient ones — 400, 401, 403, 404, 422 — will fail again, so retrying wastes load. Idempotent operations can run more than once with the same effect: GET, PUT, DELETE, or a POST carrying an idempotency key that the server uses to deduplicate. Retries should use exponential backoff with jitter, a small attempt cap, and respect Retry-After.

---

### Q2. How does a circuit breaker work?

**Answer**

A circuit breaker wraps calls to a dependency and tracks failures. In the closed state, calls go through. When failures exceed a threshold (consecutive failures or a failure rate in a window), it opens: calls fail immediately or go to a fallback, without contacting the dependency. After a cool-down, it moves to half-open and allows a few trial calls; if they succeed, it closes, and if they fail, it opens again. This frees the caller's resources quickly and gives the dependency room to recover.

---

### Q3. What is a bulkhead, and what failure does it prevent?

**Answer**

A bulkhead isolates resources per dependency or per type of work — for example, a separate thread pool or connection limit for the fraud vendor, the bank gateway, and receipt generation. It prevents one slow dependency from consuming all shared resources, which would starve unrelated requests. The name comes from ships' watertight compartments: a breach floods one compartment, not the whole ship.

---

### Q4. How do you compute availability for dependencies in series and in parallel?

**Answer**

In series — when all components must work — multiply availabilities: three dependencies at 99.9% give about 99.7%. In parallel — when any one of several redundant copies suffices — multiply unavailabilities: two independent replicas at 99% give 1 − 0.01 × 0.01 = 99.99%. The parallel formula assumes independent failures; shared zones, versions, or configurations make real failures correlated, so redundancy should be spread across failure domains.

---

### Q5. What is an error budget, and how do teams use it?

**Answer**

An error budget is the amount of failure an SLO allows: with a 99.9% SLO over 30 days, 0.1% of requests (or about 43 minutes) may fail. Teams track how fast they consume it. While budget remains, they ship features and take risks; when it's nearly spent, they slow releases and prioritize reliability work. Alerting on burn rate — how quickly budget is being consumed — catches serious incidents fast while ignoring harmless blips.

---

## Senior

### Q1. Explain a cascading failure and the techniques that prevent it.

**Answer**

A cascading failure is when a problem in one component spreads: a slow dependency holds threads, the caller's pools fill, unrelated requests queue and time out, clients retry and add load, and other services that depend on the caller fail too. Prevention: timeouts on every call, bulkheads per dependency, circuit breakers that fail fast, retries that are capped, jittered, and only for idempotent operations, load shedding and rate limits that protect capacity, and graceful degradation so optional features drop out instead of blocking. Observability — saturation metrics, breaker state, tail latency — and fault-injection testing confirm these work before a real incident.

---

### Q2. How should a payment app handle a request that timed out?

**Answer**

Treat it as an unknown outcome: the server or bank may have processed it. The app must not tell the user it failed, and must not resend a new payment. Every payment carries a client-generated idempotency key persisted before the first attempt; the app shows "Payment pending", then queries status (or retries the same request with the same key, which the server deduplicates), backing off with jitter. The backend reconciles with the bank and pushes the final status. Monitor how many payments stay pending and for how long, and give users a clear path to support.

---

### Q3. What is load shedding, and how do you decide what to shed?

**Answer**

Load shedding deliberately rejects some requests when demand exceeds capacity, so the rest succeed quickly instead of everything slowing down. Decide by business priority: protect payments, login, and submissions; shed analytics, history refreshes, recommendations, and background sync first. Shed as early as possible (at the gateway or by the client), return 429 or 503 with Retry-After so clients back off, and use signals like concurrency, queue depth, or latency to trigger it. Clients should treat shed responses as a cue to back off and show cached data.

---

### Q4. How do you design graceful degradation for a home screen with five independent sections?

**Answer**

Load each section independently with its own timeout, so one slow backend can't delay the others, and render sections as they arrive. Give each a defined fallback: cached data with a freshness label, a simplified version, or hiding it entirely. Wrap each in an error boundary (Compose and SwiftUI equivalents, React Native error boundaries, Flutter's error widgets) so a rendering crash stays local. On the server, a backend-for-frontend can apply per-section deadlines and return partial results. Make degradations visible in telemetry, and add remote flags to switch off a misbehaving section without a release.

---

### Q5. How do you make mobile releases safe and recoverable?

**Answer**

Ship risky features behind server-controlled flags, default off, and ramp them gradually. Use staged rollouts (1%, 5%, 20%, 50%, 100%), gating each step on crash-free users, ANRs or hangs, and business metrics such as payment success. Keep a kill switch for every major feature, a remote minimum supported version with forced-update flows (Play in-app updates, an App Store prompt), and backward-compatible APIs so old versions keep working. Monitor per-version dashboards and keep release notes tied to flags so incidents can be traced quickly.

---

## Staff Engineer

### Q1. Define SLOs for PayFlow's checkout and explain how you'd use them operationally.

**Answer**

Define user-centric SLIs: payment success rate (payments completed ÷ payments attempted, excluding user errors and genuine declines), latency (share of payments confirmed within 3 s), and correctness (zero duplicate charges, tracked separately as a hard invariant). Set SLOs such as 99.95% success and 99% under 3 s over 28 days, measured both server-side and from client telemetry, segmented by platform, method, and bank. Alert on fast and slow burn rates. Use budget status in release decisions: freeze risky changes when budget is low, and fund reliability work from postmortems. Review SLOs quarterly against user and business needs, and keep SLAs to merchants looser than internal SLOs.

---

### Q2. Design multi-gateway payment routing that stays up when one gateway degrades.

**Answer**

Abstract gateways behind a common interface and route each payment by method, bank, cost, and live health. Measure per-gateway, per-bank success rate and latency in sliding windows, and wrap each gateway in its own circuit breaker and bulkhead. When a gateway degrades, shift new traffic to healthy ones progressively, with probe traffic to detect recovery. Never fail over a payment whose outcome is unknown — reconcile it first using the original idempotency key to avoid double charges. Keep routing rules in remote config for quick manual overrides, and test failover regularly with fault injection. Monitor success rate per route and the share of traffic each gateway carries.

---

### Q3. How would you run a reliability program across ten mobile and backend teams?

**Answer**

Start with shared definitions: each critical user journey (sign-in, checkout, submission, playback) gets SLIs and SLOs owned by a named team, with dashboards visible to everyone. Provide platform defaults so reliability is the easy path: standard HTTP clients with timeouts and jittered retries, circuit breaker libraries, feature-flag and kill-switch tooling, staged rollout pipelines, and crash and ANR reporting. Run blameless postmortems with tracked action items, regular game days and fault injection, and on-call training. Use error budgets to negotiate release pace with product teams. Track a small set of program metrics — SLO attainment, incident count and duration, time to mitigate, crash-free rate — and review them monthly with leadership.

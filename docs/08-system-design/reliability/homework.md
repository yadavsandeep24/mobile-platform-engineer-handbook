# Reliability — Homework

## Exercise 1

A service has an SLO of 99.95% of requests succeeding over 30 days and handles 50 million requests in that period. How many failed requests does the error budget allow? A bad deploy fails 2% of requests for 90 minutes at a steady 20 requests per second. How much of the budget did it use?

## Exercise 2

A checkout request calls, in series, an API gateway (99.99%), the payment service (99.95%), a fraud vendor (99.9%), and a bank connector (99.9%). What is the checkout's availability? If the fraud vendor gets a fallback that makes it optional, what is the new availability (assuming the fallback always works)?

## Exercise 3

Trace a circuit breaker with a threshold of 2 consecutive failures and a cool-down of 10 seconds. Calls happen at t = 0 (fail), 1 (fail), 3, 8, 11 (fail), 15, 22 (success), 23 (success). For each call, give the state before the call and what happens.

## Exercise 4

Classify each failure as retryable or not, and explain: (a) GET timeout; (b) POST /payments with no idempotency key times out; (c) 422 validation error; (d) 503 with Retry-After: 30; (e) 401 unauthorized.

## Exercise 5

An app version has a bug that double-submits quiz answers. It's on 30% of devices. List the steps you would take in the first hour, and the longer-term fixes.

---

# Model Homework Answers

### Exercise 1

Error budget = 0.05% × 50,000,000 = **25,000 failed requests**.

The deploy: 90 minutes × 60 × 20 = 108,000 requests, of which 2% failed = **2,160 failures** — about **8.6%** of the month's budget.

---

### Exercise 2

0.9999 × 0.9995 × 0.999 × 0.999 ≈ **0.9974** → about 99.74% (≈ 1.9 hours of failure per 30 days).

Without the fraud vendor in the series: 0.9999 × 0.9995 × 0.999 ≈ **0.9984** → about 99.84%. Removing one hard dependency recovers roughly 0.1 percentage points — about 43 minutes per month.

---

### Exercise 3

| t | State before | What happens |
| -: | ------------ | ------------ |
| 0 | CLOSED | Fails (1 failure) |
| 1 | CLOSED | Fails (2) → **OPEN** at t = 1 |
| 3 | OPEN | Fails fast — fallback (2 s since opening) |
| 8 | OPEN | Fails fast — fallback (7 s) |
| 11 | OPEN → HALF-OPEN (10 s passed) | Trial fails → **OPEN** at t = 11 |
| 15 | OPEN | Fails fast — fallback (4 s) |
| 22 | OPEN → HALF-OPEN (11 s passed) | Trial succeeds → **CLOSED** |
| 23 | CLOSED | Succeeds normally |

---

### Exercise 4

| Failure | Retry? | Why |
| ------- | ------ | --- |
| (a) GET timeout | Yes | Transient and idempotent; backoff + jitter |
| (b) POST /payments timeout, no key | **No** | Outcome unknown; a retry could double-charge. Query status, and fix the API to require idempotency keys |
| (c) 422 validation | No | The request itself is wrong; retrying fails again |
| (d) 503 + Retry-After: 30 | Yes, after 30 s | Server asked clients to come back later |
| (e) 401 | No (refresh credentials first) | Re-authenticate, then retry once |

---

### Exercise 5

**First hour:**

1. Halt the staged rollout so no more devices get the version.
2. Switch the affected feature off with a remote flag (or route quiz submission to a safe code path) for that version.
3. Make the server deduplicate submissions by submission ID so duplicates have no effect — protecting data regardless of client version.
4. Identify and correct already-duplicated records; tell affected teachers if grades were affected.
5. If the bug corrupts data and can't be flagged off, raise the minimum supported version and force an update once a fix is available.

**Longer term:** ship a fixed build with tests for retry behavior; require idempotent submission IDs in the API contract; gate rollouts on submission success and duplicate-rate metrics; add a kill switch for every major feature; write a blameless postmortem.

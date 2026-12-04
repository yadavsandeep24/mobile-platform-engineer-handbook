# Retry — Interview Questions

## Beginner

1. Why do systems retry failed requests?
2. What is exponential backoff?
3. What is jitter, and why is it needed?
4. Why is retrying a payment request dangerous without an idempotency key?
5. What is the difference between a soft decline and a hard decline?

## Intermediate

1. How do you decide whether a failed request is safe to retry?
2. Compare full jitter, equal jitter and decorrelated jitter.
3. What is a retry budget, and how does it differ from a circuit breaker?
4. Why should only one layer retry calls to a given dependency?
5. When should a mobile app retry a failed request?

## Senior

1. A bank starts timing out during a sale. Walk through what your retry design does.
2. How do you propagate deadlines through a payment call chain?
3. Design a dunning strategy for failed subscription renewals.
4. How do you test retry behaviour in a mobile app?
5. A merchant's retries are causing duplicate attempts and rate limiting. How do you help?

## Staff Engineer

1. Define PayFlow's organization-wide retry standard.
2. How would you detect and stop a retry storm in production?
3. How would you design retries for a multi-gateway checkout that can fail over between gateways?

---

# Model Interview Answers

## Beginner

### Q1. Why do systems retry failed requests?

**Answer**

Many failures are brief — a dropped packet, a server restarting, a phone switching networks — and trying again a moment later often succeeds. Retrying hides these transient failures from users. But retries must be limited and spaced out, because during a real outage every retry adds load to a system that's already failing.

---

### Q2. What is exponential backoff?

**Answer**

Exponential backoff doubles the waiting time after each failed attempt, up to a maximum: for example 200 ms, 400 ms, 800 ms, 1.6 s, capped at 5 s. Early retries happen quickly to catch brief glitches, while later ones are spaced out so a struggling server gets time to recover instead of being hit at full rate.

---

### Q3. What is jitter, and why is it needed?

**Answer**

Jitter adds randomness to the backoff delay. Without it, many clients that failed at the same moment would retry at exactly the same moments too, creating synchronized spikes — a thundering herd — that can knock a recovering server over again. With jitter, retries spread out over time and the load stays smooth.

---

### Q4. Why is retrying a payment request dangerous without an idempotency key?

**Answer**

If the first request reached the server and succeeded but the response was lost, a retry looks like a brand-new payment and the customer is charged twice. An idempotency key lets the server recognize the retry and return the original result. Without one, a request whose outcome is unknown must not be resent; the system should ask for its status instead.

---

### Q5. What is the difference between a soft decline and a hard decline?

**Answer**

A soft decline may succeed later — the issuer was temporarily unavailable, or there wasn't enough balance today. A hard decline won't succeed — the card was reported stolen, the account is closed or the number is invalid. Soft declines may be retried later, sparingly; hard declines should never be retried, and the customer should be asked for another payment method.

---

## Intermediate

### Q1. How do you decide whether a failed request is safe to retry?

**Answer**

Ask whether the server could have acted on it. If the request was never sent — DNS failure, connection refused — retrying is safe. If it was sent and then timed out or the connection reset, the outcome is ambiguous: retry only with an idempotency key, or inquire about status. If the server responded, follow the status: retry 409 (in progress), 429 and 503 after a delay; treat 500/502/504 as ambiguous; never retry 4xx validation or authentication errors or declines. On mobile, distinguish "offline" from "server error" so the app waits for connectivity instead of looping.

---

### Q2. Compare full jitter, equal jitter and decorrelated jitter.

**Answer**

**Full jitter** picks a delay uniformly between zero and the exponential ceiling; it spreads retries the most, and some happen almost immediately. **Equal jitter** waits half the ceiling plus a random amount up to the other half, guaranteeing a minimum wait. **Decorrelated jitter** picks a delay between the base and three times the previous delay, capped, so each delay depends on the last. All are O(1) to compute. Full jitter is a common default because it minimizes contention; equal jitter suits cases where very short retries would be wasteful.

---

### Q3. What is a retry budget, and how does it differ from a circuit breaker?

**Answer**

A retry budget limits retries to a fraction of normal traffic, typically with a token bucket that earns a fraction of a token per success and spends one per retry. During an outage successes stop, tokens run out, and retries stop, so a client can't multiply its traffic. A circuit breaker instead stops *all* calls to a dependency after too many failures, then probes for recovery. They work together: the budget bounds amplification while the breaker hasn't tripped, and the breaker cuts traffic once failure is clear.

---

### Q4. Why should only one layer retry calls to a given dependency?

**Answer**

Retries multiply across layers: three attempts at each of three layers can send 27 requests to the bottom dependency for one user action — exponential in the number of layers. Picking one owner, usually the layer closest to the dependency with the most context about its health and idempotency, keeps the multiplier bounded. Other layers fail fast and report the outcome, including "unknown", upward. In payments, the gateway owns bank retries; merchants retry the gateway sparingly with the same key; apps retry reads.

---

### Q5. When should a mobile app retry a failed request?

**Answer**

On signals rather than in loops: when connectivity returns (`ConnectivityManager.NetworkCallback`, `NWPathMonitor`), when the app comes back to the foreground, through scheduled background work with a network constraint (WorkManager, `BGTaskScheduler`), or when the user taps Retry. Status reads can be polled with jittered backoff while online. Writes are resent only with the same persisted idempotency key. Retrying while offline wastes battery and radio wake-ups for no benefit.

---

## Senior

### Q1. A bank starts timing out during a sale. Walk through what your retry design does.

**Answer**

Timeouts on authorizations are ambiguous, so the connector marks attempts unknown and schedules status inquiries with jittered backoff rather than resending — unless that bank deduplicates references. The bank's retry budget drains quickly, limiting extra load; its circuit breaker opens and the router sends new attempts to other banks. Merchant backends receive "pending" within their deadline and don't retry. Apps show "confirming" and poll status with jitter. When the bank recovers, inquiries resolve the unknowns, and the breaker's half-open probes restore traffic gradually. Dashboards show retry rate, budget exhaustion, breaker state and unknown backlog per bank throughout.

---

### Q2. How do you propagate deadlines through a payment call chain?

**Answer**

The edge sets an absolute deadline from the user-facing timeout. Each hop passes the remaining time downstream — gRPC does this natively; HTTP services use a header carrying the deadline or remaining milliseconds — and subtracts its own overhead. Before each attempt or retry, a hop checks whether enough time remains for a realistic attempt; if not, it returns immediately (an error or "unknown") instead of starting work nobody will wait for. Timeouts at each hop are set from the remaining deadline, which keeps them nested. Measure deadline-exceeded counts per hop to tune budgets.

---

### Q3. Design a dunning strategy for failed subscription renewals.

**Answer**

Normalize the decline into soft or hard. Hard declines: no retries; notify the customer immediately with an "update payment method" link. Soft declines: a small number of retries spaced over days (for example days 1, 3 and 7, tuned by data), each a new attempt with its own idempotency key and correct merchant-initiated flags or mandate references. Notify the customer at failure and before the last retry, and keep access through a grace period before pausing. Cancel the schedule on success or a method update. Respect network reattempt rules and local recurring-payment rules. Measure recovery rate by retry day, decline code and issuer, and run experiments on timing.

---

### Q4. How do you test retry behaviour in a mobile app?

**Answer**

Unit-test policies with injected clocks and seeded randomness so delays and attempt counts are deterministic. Use a fake server or MockWebServer that returns 429 with `Retry-After`, 503, and drops connections after processing, and assert one payment and the same idempotency key on every attempt. Test offline and reconnect with emulator network controls, the iOS Network Link Conditioner or a proxy such as Charles/Proxyman. Test process death mid-request and confirm the persisted key is reused. Check battery and wake-ups with Android Studio's Energy Profiler or Instruments, and confirm no polling happens while offline.

---

### Q5. A merchant's retries are causing duplicate attempts and rate limiting. How do you help?

**Answer**

Look at their traffic: attempts per order, idempotency key reuse, retry intervals, response codes and `Retry-After` handling. Common findings are new keys per retry, retries in several layers (app, backend, job queue), no backoff or jitter, and ignoring 429. Share a concrete fix: one key per intent, persisted; retries only in the backend with capped jittered backoff; honour `Retry-After`; apps poll status instead of resending. Offer SDKs that do this by default. On PayFlow's side, return clear `Retry-After` values and `retryable` hints, and protect the platform with per-merchant rate limits while they fix it.

---

## Staff Engineer

### Q1. Define PayFlow's organization-wide retry standard.

**Answer**

**Libraries:** shared retry libraries for every language PayFlow uses, configured by policy rather than custom loops.

**Defaults:** maximum 3 attempts, exponential backoff with full jitter, a cap, propagated deadlines, `Retry-After` honoured, retry budgets of about 10% per client per dependency, and circuit breakers per dependency.

**Classification:** not-sent failures retry; ambiguous failures retry only with idempotency or switch to inquiry; 4xx and declines never retry technically.

**Ownership:** each dependency has exactly one retrying layer, documented in the service catalogue.

**Mobile SDKs:** signal-driven retries, persisted keys.

**Observability:** retry rate, budget exhaustion, amplification ratio (downstream requests per upstream request) and deadline-exceeded counts per dependency, with alerts.

**Governance:** design reviews check retry ownership; game days inject dependency failures to verify bounded load.

**Rollout:** library adoption tracked, with policy changes behind configuration so they can be tuned without deploys.

---

### Q2. How would you detect and stop a retry storm in production?

**Answer**

Detect it by the amplification ratio — requests to a dependency divided by upstream user requests — rising sharply, together with retry-budget exhaustion, error-rate spikes and connection pool saturation. Stop it by opening circuit breakers (automatically or via an operator switch), tightening retry budgets and rate limits through dynamic configuration, shedding low-priority traffic, and returning `Retry-After` to clients so they back off. For mobile clients, remote config can raise backoff ceilings without an app release. After recovery, ramp traffic back gradually through half-open breakers. Afterwards, find which layer amplified and fix ownership or budgets, and add the scenario to failure-injection tests.

---

### Q3. How would you design retries for a multi-gateway checkout that can fail over between gateways?

**Answer**

Fail over only when the first attempt definitely wasn't processed: connection refused, a gateway-reported "not processed", or a circuit breaker already open. For ambiguous failures, the attempt is unknown at gateway A; failing over to gateway B could charge twice, so B is used only after A's status is known, or with the order/attempt model that auto-refunds a late duplicate success ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working)). Each gateway attempt has its own idempotency key derived from the order and gateway. Soft declines may be retried on another gateway only for codes known to be route-related, within network reattempt rules. Track duplicate-success refunds, failover rate and success uplift per route, and roll out failover rules per method with kill switches.

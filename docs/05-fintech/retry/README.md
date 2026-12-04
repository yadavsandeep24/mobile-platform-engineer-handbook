# Retry

> **Volume 5 – FinTech**
>
> *"A retry is a second chance for the user — and a second request for a system that may already be on its knees."*

---

## 1. Introduction

It's results day. Thousands of EduVerse students rush to pay for a re-examination course in the same ten minutes. One of PayFlow's partner banks slows down, then starts timing out.

Every layer reacts the way it was programmed to. The EduVerse app retries its checkout call three times. EduVerse's backend retries its call to PayFlow three times. PayFlow's connector retries the bank three times. For every student tap, the struggling bank receives up to **27** requests. It collapses completely, and takes twenty minutes to recover instead of two.

Meanwhile, students whose payments *did* go through — but whose responses were lost — are shown "Payment failed" and pay again.

Retries are essential: most failures in distributed systems are brief, and a well-timed retry turns a failure into a success the user never notices. But in payments, a retry is also the main source of **duplicate charges** and the main amplifier of **outages**.

Volume 8's [Reliability](../../08-system-design/reliability/README.md#4-internal-working) chapter introduced the basics — retry only transient failures of idempotent operations, with backoff and jitter. This chapter goes deeper into retries as payment engineers design them: classifying failures by whether the request could have taken effect, choosing backoff and jitter, retry budgets and deadlines, which layer should retry, soft versus hard declines, subscription **dunning**, and how mobile apps should retry on Android, iOS, Flutter and React Native.

<!-- diagram: diagrams/01-amplification.mmd -->
```mermaid
flowchart TB
    APP["app: 3 attempts"] --> MB["merchant backend: 3 attempts each"]
    MB --> GW["gateway: 3 attempts each"]
    GW --> BANK["struggling bank receives<br/>3 × 3 × 3 = 27 requests<br/>for one user tap"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Classify failures as safe, ambiguous or final, based on where in the request they happened.
* Choose an exponential backoff with an appropriate jitter strategy, and compute its delays.
* Cap retries with retry budgets, attempt limits and deadlines.
* Decide which layer of a payment stack should retry, and why the others should fail fast.
* Distinguish soft from hard declines, and design subscription dunning schedules.
* Make mobile apps retry on the right signals — connectivity, foreground, background work, user action.
* Explain retry amplification and how to prevent retry storms.

---

## 2. Why Do Systems Retry?

### Most Failures Are Transient

A request can fail because a packet was dropped, a connection was reset, a server was restarting during a deploy, a load balancer briefly had no healthy target, or a mobile phone moved between cell towers. These problems usually last milliseconds to seconds. Trying again a moment later often works.

If independent attempts each fail with probability *q*, the chance that all *n* attempts fail is *qⁿ*. With *q* = 10%, three attempts all fail only 0.1% of the time.

### But Failures Aren't Always Independent

During a real outage — a bank down, a database overloaded — failures are **correlated**: every attempt fails for the same reason. Retries then don't help; they add load to a system that's already failing. And overload is self-reinforcing: more load means more timeouts, which means more retries.

### And Payments Have Side Effects

A retried `GET /orders/7781` is harmless. A retried "debit ₹1,250" may debit twice. That's why payment retries depend on [Idempotency](../idempotency/README.md): without an idempotency key or a status inquiry, a payment request whose outcome is unknown must **not** be resent.

> **Clarification:** "Retry" in payments means two different things. **Technical retries** resend the same request after a transport or server failure (same idempotency key, same bank reference). **Business retries** make a *new* attempt after a decline — a different card, a different route, or the same card days later for a subscription. They have different rules.

---

## 3. Problem Statement

> **How should each layer of a payment stack retry failed requests so that transient failures are hidden from users, outcomes are never duplicated, and retries never turn a partial outage into a total one?**

### EduVerse

The app runs on phones that lose connectivity in lifts, trains and rural areas. Its backend calls PayFlow. Its subscriptions renew monthly, and some renewals are declined.

### PayFlow

PayFlow calls dozens of banks and acquirers, each with its own failure patterns and rate limits. It must retry where safe, inquire where not, and protect partners during incidents.

### Engineering Challenge

| Application | Retry need | Hardest part |
| ----------- | ---------- | ------------ |
| Messaging App | Resend a payment message | Never sending money twice |
| Video Streaming | Renew a failed subscription | Recovering revenue without annoying users |
| FinTech App | Bank calls during incidents | Not amplifying the outage |
| EdTech App | Checkout on flaky networks | Retrying after reconnect, not in tight loops |
| AI Assistant | Agent re-calling a payment tool | Retry vs new intent |

Engineers must decide:

* Is this failure safe to retry, ambiguous, or final?
* How long to wait between attempts, and how many attempts to allow?
* Which layer owns retries?
* When does a decline deserve another attempt?

---

## 4. Internal Working

### Where the Failure Happened

<!-- diagram: diagrams/03-where-it-failed.mmd -->
```mermaid
flowchart TB
    A["DNS / connect"] --> B["send request bytes"]
    B --> C["server processing"]
    C --> D["response bytes"]
    A -.-> A1["fails here: not sent<br/>retry is safe"]
    C -.-> C1["fails here or later:<br/>may have taken effect"]
```

The key question is not "did it fail?" but "**could the server have acted on it?**"

* **Definitely not sent:** DNS resolution failed, the connection was refused, TLS failed before the request was written. Retrying is safe even for non-idempotent operations.
* **Ambiguous:** a timeout or connection reset *after* the request was sent. The server may have processed it. Retry only with an idempotency key — otherwise inquire about the status.
* **Definite response:** the server answered. The status code says what to do.

### Classifying a Failure

<!-- diagram: diagrams/02-classify.mmd -->
```mermaid
flowchart TB
    E["request failed"] --> D{"could the server<br/>have acted on it?"}
    D -->|"no"| S["not sent<br/>retry"]
    D -->|"maybe"| I{"timeout · has<br/>idempotency key?"}
    I -->|"yes"| S2["retry,<br/>same key"]
    I -->|"no"| X["inquire<br/>status"]
    D -->|"responded"| R{"status code"}
    R -->|"409 429 503"| S3["retry<br/>after delay"]
    R -->|"4xx · decline"| N["don't<br/>retry"]
```

| Response | Meaning | Retry? |
| -------- | ------- | ------ |
| `400`, `401`, `403`, `404`, `422` | The request is wrong | No — fix it |
| `402` / decline | The payment was refused | Not technically; maybe as a business retry |
| `409` (idempotency in progress) | Same request still running | Yes, same key, after a delay |
| `429` | Rate limited | Yes, after `Retry-After` |
| `500` | Server error — may or may not have acted | Only with idempotency |
| `502`, `504` | A proxy couldn't get an answer upstream — ambiguous | Only with idempotency |
| `503` | Service unavailable, often before processing | Yes, with backoff (and idempotency, to be safe) |

### Exponential Backoff

Waiting a fixed second between retries means that during an outage, clients hammer the server at full rate. **Exponential backoff** doubles the wait each time: base *b*, attempt *n* (starting at 0), capped at *c*:

```
delay(n) = min(c, b · 2ⁿ)
```

With *b* = 200 ms and *c* = 5 s: 200, 400, 800, 1,600, 3,200, 5,000, 5,000 ms…

### Jitter

<!-- diagram: diagrams/04-thundering-herd.mmd -->
```mermaid
flowchart TB
    O["bank recovers at t = 0"] --> N["no jitter: 10,000 clients<br/>retry at exactly 1 s, 2 s, 4 s"]
    N --> SP["synchronized spikes<br/>bank fails again"]
    O --> J["full jitter: retries spread<br/>uniformly over each window"]
    J --> SM["smooth load<br/>bank stays up"]
```

If 10,000 clients failed at the same moment, pure exponential backoff makes them all retry at the same moments too — a **thundering herd** that knocks the server over again. **Jitter** adds randomness so retries spread out.

<!-- diagram: diagrams/05-jitter-variants.mmd -->
```mermaid
flowchart TB
    B["base delay b · cap c<br/>attempt n"] --> EX["exponential<br/>min(c, b·2ⁿ)"]
    EX --> FJ["full jitter<br/>random(0, exp)"]
    EX --> EJ["equal jitter<br/>exp/2 + random(0, exp/2)"]
    B --> DJ["decorrelated jitter<br/>min(c, random(b, prev·3))"]
```

| Strategy | Formula | Property |
| -------- | ------- | -------- |
| **Full jitter** | `random(0, min(c, b·2ⁿ))` | Maximum spread; some retries happen almost immediately |
| **Equal jitter** | `e/2 + random(0, e/2)` where `e = min(c, b·2ⁿ)` | Guarantees at least half the backoff |
| **Decorrelated jitter** | `min(c, random(b, previous·3))` | Each delay depends on the previous one |

> **Note:** These variants were compared in a widely read AWS Architecture Blog post on exponential backoff and jitter, which found that jittered strategies — full jitter in particular — reduce total work and completion time under contention compared with un-jittered backoff.

### Attempt Limits and Deadlines

<!-- diagram: diagrams/07-deadline.mmd -->
```mermaid
flowchart TB
    APP["app deadline: 20 s"] --> MB["backend receives<br/>remaining 19.5 s"]
    MB --> GW["gateway receives<br/>remaining 18 s"]
    GW --> Q{"remaining > expected<br/>attempt time?"}
    Q -->|"yes"| RT["retry"]
    Q -->|"no"| ST["stop · return unknown<br/>or error now"]
```

Every retry loop needs two limits:

* **Maximum attempts** — for example 3. Beyond that, retries mostly add load.
* **A deadline** — the absolute time by which the caller needs an answer. Each hop passes the *remaining* time downstream (gRPC propagates deadlines natively; HTTP services pass a header). A hop doesn't start an attempt it can't finish in time. This is the retry-side version of nested timeouts ([Payment Gateway §7](../payment-gateway/README.md#7-latency-and-timeout-budgets)).

### Honouring Retry-After

<!-- diagram: diagrams/08-retry-after.mmd -->
```mermaid
flowchart TB
    R["429 or 503<br/>Retry-After: 30"] --> W["wait at least 30 s<br/>plus jitter"]
    W --> T["retry with same key"]
    R2["429 without Retry-After"] --> B["exponential backoff<br/>with jitter"]
```

A server that sends `Retry-After` knows its own state better than the client. Clients wait at least that long, adding jitter so all rate-limited clients don't return at the same second.

### Retry Budgets

<!-- diagram: diagrams/06-retry-budget.mmd -->
```mermaid
flowchart TB
    R["each successful request<br/>adds 0.1 token"] --> BK["bucket · max 10 tokens"]
    F["request failed"] --> Q{"token available?"}
    BK --> Q
    Q -->|"yes · spend 1"| RT["retry"]
    Q -->|"no"| FF["fail fast<br/>don't add load"]
```

Attempt limits cap retries *per request*; a **retry budget** caps them *per client or service*. A token bucket earns a fraction of a token per success (here 0.1) and spends one per retry. In normal times, rare failures always find a token. During an outage, successes stop, tokens run out, and retries stop — limiting extra load to roughly 10% of normal traffic plus the bucket's initial size.

Retry budgets complement **circuit breakers** ([Reliability §4](../../08-system-design/reliability/README.md#4-internal-working)): the breaker stops calls to a failing dependency entirely; the budget limits how much a client multiplies its own traffic.

### Retry at One Layer

<!-- diagram: diagrams/12-one-layer.mmd -->
```mermaid
flowchart TB
    APP["app: retries status checks<br/>creates nothing new"] --> MB["merchant backend:<br/>no automatic retry of payments"]
    MB --> GW["gateway: owns bank retries<br/>budget + breaker + inquiry"]
    GW --> BANK["bank sees at most<br/>a bounded number of attempts"]
```

Retries at every layer multiply. The fix is to pick **one layer** — usually the one closest to the failing dependency and with the most context — to own retries for that dependency. Others fail fast and report the outcome (including "unknown") upward.

For payments:

* **The gateway** owns retries and inquiries towards banks: it knows the bank's health, its rate limits and whether a reference can be resent.
* **The merchant backend** retries calls to the gateway only with the same idempotency key, and only a small number of times.
* **The app** retries *reads* (status checks) freely with backoff, and re-sends *writes* only with the same idempotency key, preferably on a user action or a connectivity signal.

### Soft and Hard Declines

<!-- diagram: diagrams/09-declines.mmd -->
```mermaid
flowchart TB
    D["card or bank decline"] --> S["soft decline<br/>issuer unavailable · try later ·<br/>temporary limit"]
    D --> H["hard decline<br/>stolen card · closed account ·<br/>invalid number"]
    S --> SR["limited retries later<br/>or another route"]
    H --> HN["never retry this instrument<br/>ask for another method"]
```

A decline is a valid response, not a transport failure, so technical retries don't apply. But some declines may succeed later:

* **Soft declines** — issuer temporarily unavailable, "try again later", insufficient funds today, a temporary velocity limit.
* **Hard declines** — reported lost or stolen, account closed, invalid card number, "do not try again" codes.

Retrying hard declines is useless and harmful: card networks have rules limiting how often a declined transaction may be reattempted, and issuers may treat repeated attempts as suspicious. Soft declines may be retried later or, for some codes, through a different acquirer ([Payment Routing](../payment-routing/README.md)).

### Subscription Dunning

**Dunning** is the process of recovering failed recurring payments.

<!-- diagram: diagrams/10-dunning.mmd -->
```mermaid
flowchart TB
    F["renewal declined day 0<br/>soft decline"] --> N0["notify: update payment method"]
    N0 --> R1["retry day 1"]
    R1 --> R2["retry day 3"]
    R2 --> R3["retry day 7"]
    R3 --> END["grace period ends<br/>pause subscription"]
    F -.->|"hard decline"| ASK["no retries · ask for<br/>a new method now"]
```

A good dunning schedule:

* Retries **soft** declines a few times, spaced over days (funds often arrive later — for example after payday), not hours.
* Never retries **hard** declines; it asks the customer for a new method immediately.
* Tells the customer what happened and how to fix it, with an in-app "update payment method" link.
* Gives a **grace period** before pausing access.
* Follows the market's rules for recurring payments, such as mandate limits and pre-debit notifications ([Cards §4](../cards/README.md#4-internal-working), [UPI §4](../upi/README.md#4-internal-working)).

The schedule in the diagram is illustrative; teams tune it by measuring recovery per retry day and decline reason.

### When Mobile Apps Retry

<!-- diagram: diagrams/11-mobile-triggers.mmd -->
```mermaid
flowchart TB
    FAIL["request failed · outcome unknown"] --> W["wait for a signal<br/>no tight loop"]
    W --> T1["network available<br/>NetworkCallback · NWPathMonitor"]
    T1 ~~~ T2["app back in foreground"]
    T2 ~~~ T3["background work<br/>WorkManager · BGTaskScheduler"]
    T3 ~~~ T4["user taps Retry"]
    T4 --> SAME["same idempotency key<br/>or status check"]
```

Phones spend real time offline. Retrying in a tight loop while there's no network wastes battery and achieves nothing. Mobile apps retry on **signals**:

* **Connectivity regained** — `ConnectivityManager.NetworkCallback` on Android, `NWPathMonitor` on iOS.
* **Foreground** — the user came back to the app.
* **Background work** — Android's WorkManager runs deferred work with constraints (such as "network connected") and its own exponential backoff; iOS's `BGTaskScheduler` runs work when the system allows.
* **User action** — a visible "Retry" button.

In every case, the retry uses the same idempotency key or simply asks for status.

---

## 5. Retry Policy Representation

A retry policy is configuration, not scattered code:

| Field | Example | Meaning |
| ----- | ------- | ------- |
| `max_attempts` | 3 | Including the first |
| `base_delay` | 200 ms | Backoff base |
| `max_delay` | 5 s | Cap |
| `jitter` | full | Strategy |
| `retry_on` | connect errors, 409, 429, 503 | Retryable conditions |
| `retry_on_ambiguous` | only with idempotency key | Timeouts, 500, 502, 504 |
| `honour_retry_after` | true | Use the server's hint |
| `budget_ratio` | 0.1 | Retries per success |
| `deadline` | from caller | Absolute time limit |

### A Dunning Policy

| Field | Example (illustrative) |
| ----- | ---------------------- |
| Soft-decline retry days | 1, 3, 7 |
| Hard-decline retries | none |
| Notifications | day 0, before final retry |
| Grace period | 7 days |
| Final action | pause, not cancel |

### Runtime Notes

* **Kotlin coroutines:** `delay` suspends without blocking a thread; cancellation (for example when a `ViewModel` is cleared) interrupts the wait.
* **Dart:** `Future.delayed` and `Timer` schedule on the event loop; cancel `Timer`s in `dispose`.
* **Swift concurrency:** `Task.sleep` is cancellable; check `Task.isCancelled` in loops.
* **JavaScript / Hermes:** `setTimeout` schedules on the JS thread; clear timers on unmount, and remember that timers may be delayed while the app is in the background.

---

## 6. Step-by-Step Execution

The results-day incident, replayed with a good retry design.

**Step 1 — tap.** A student taps Pay. The app persists idempotency key `K9` and calls EduVerse's backend, which creates an order and calls PayFlow with its own key for the order.

**Step 2 — first bank attempt.** PayFlow's connector sends the authorization to bank B with reference `att_70`. It times out after 10 s. The attempt is **unknown**: the request was sent.

**Step 3 — classify.** PayFlow's policy for bank B says: timeouts are ambiguous; bank B doesn't deduplicate references; therefore **inquire**, don't resend. PayFlow schedules a status inquiry for `att_70` with full-jitter backoff.

**Step 4 — budget and breaker.** Many other attempts to bank B are timing out too. Its circuit breaker opens. The retry budget for bank B is exhausted, so no further technical retries are sent to it; new attempts are routed to bank C ([Payment Routing](../payment-routing/README.md)).

**Step 5 — backend.** PayFlow answers EduVerse's backend within its deadline: attempt `att_70` unknown. EduVerse's backend does **not** retry — PayFlow owns bank retries. It returns "pending" to the app.

**Step 6 — app.** The app shows "Confirming your payment… don't pay again" and polls order status (a read) with full-jitter backoff: waits drawn from 0–1 s, 0–2 s, 0–4 s…, capped.

**Step 7 — connectivity.** The student's train enters a tunnel. Polls fail with "no network". The app stops polling and waits for the connectivity callback, instead of looping.

**Step 8 — recovery.** Bank B recovers. PayFlow's inquiry for `att_70` returns **approved**. The order is paid, the webhook fires, the course unlocks.

**Step 9 — back online.** The connectivity callback fires; the app's next status poll returns **paid**. The student never paid twice, and bank B received one authorization and a few inquiries instead of 27 authorizations.

---

## 7. Retry Math

### Success Probability

For independent failures with probability *q* per attempt:

```
P(all n attempts fail) = qⁿ          P(success within n) = 1 − qⁿ
```

| *q* | n = 1 | n = 2 | n = 3 |
| --: | ----: | ----: | ----: |
| 10% | 90% | 99% | 99.9% |
| 50% | 50% | 75% | 87.5% |

When failures are correlated (an outage), *q* → 100% for every attempt and retries add nothing but load.

### Amplification

With *a* attempts at each of *L* layers, one user action can produce up to *aᴸ* requests at the bottom:

| Attempts per layer | Layers | Worst case |
| -----------------: | -----: | ---------: |
| 3 | 1 | 3 |
| 3 | 2 | 9 |
| 3 | 3 | 27 |
| 5 | 3 | 125 |

The growth is exponential in the number of layers, which is why only one layer should retry each dependency.

### Expected Delays

With full jitter, the delay for attempt *n* is uniform on [0, eₙ], so its expected value is eₙ / 2. With *b* = 200 ms and *c* = 5 s:

| Retry *n* | Ceiling eₙ | Expected wait |
| --------: | ---------: | ------------: |
| 0 | 200 ms | 100 ms |
| 1 | 400 ms | 200 ms |
| 2 | 800 ms | 400 ms |
| 3 | 1,600 ms | 800 ms |
| 4 | 3,200 ms | 1,600 ms |
| **Total** | 6,200 ms | **3,100 ms** |

Five retries wait about 3.1 s in expectation and at most 6.2 s — which must fit inside the caller's deadline.

### Time Complexity

Computing a delay is O(1). A retry loop with at most *n* attempts does O(n) work, but its **latency** is dominated by the sum of waits — O(c · n) once delays reach the cap. The budget check is O(1).

---

## 8. Load and Cost of Retries

### An Incident, Three Designs

PayFlow normally sends 5,000 authorizations per second to bank B (illustrative). Bank B starts failing every request.

| Design | Requests/s at bank B |
| ------ | -------------------: |
| 3 attempts at each of 3 layers | up to 135,000 (27×) |
| 3 attempts at the gateway only | 15,000 (3×) |
| Gateway only + 10% retry budget | ≈ 5,500 (1.1×) |
| Plus circuit breaker open | ≈ 0 new requests; probes only |

### Space

A retry policy is a few bytes of configuration; a retry budget is one counter per client or dependency. Pending inquiries and dunning schedules are rows in a database — one per unknown attempt or failed renewal.

### Business Cost

* **Too few retries** — lost revenue from transient failures and recoverable renewals.
* **Too many** — duplicate risk, partner rate-limit violations, network penalties for excessive reattempts, and outages that last longer.

---

## 9. Advantages and Risks

**Advantages of well-designed retries:**

* Transient failures disappear from users' view.
* Ambiguous outcomes are resolved by inquiry instead of guesswork.
* Outages stay partial: budgets, breakers and jitter keep load bounded.
* Soft-declined renewals are recovered without annoying customers.

**Risks:**

* **Retrying without idempotency** — duplicate charges.
* **Retrying at every layer** — exponential amplification.
* **No jitter** — synchronized retry spikes after an outage.
* **No deadline** — retries continue after the user has given up, wasting work and creating late surprises.
* **Ignoring `Retry-After`** — rate-limit violations and bans.
* **Retrying hard declines** — network rule violations and suspicious-activity flags.
* **Tight loops on mobile** — battery drain while offline.
* **Treating ambiguous as failure** — the user pays again.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Failure classification, capped backoff with full jitter, and a retry budget:

```kotlin
import kotlin.random.Random

sealed interface Failure {
    data object NotSent : Failure                                    // DNS, connection refused
    data object Timeout : Failure                                    // sent, no answer
    data class Http(val status: Int) : Failure
}

enum class Action { RETRY, RETRY_SAME_KEY, INQUIRE, STOP }

/** What to do after a failed money-moving request. */
fun decide(f: Failure, hasIdempotencyKey: Boolean): Action = when (f) {
    Failure.NotSent -> Action.RETRY
    Failure.Timeout -> if (hasIdempotencyKey) Action.RETRY_SAME_KEY else Action.INQUIRE
    is Failure.Http -> when (f.status) {
        409, 429, 503 -> Action.RETRY_SAME_KEY
        500, 502, 504 -> if (hasIdempotencyKey) Action.RETRY_SAME_KEY else Action.INQUIRE
        else -> Action.STOP
    }
}

/** Backoff ceiling for retry n (0-based): min(cap, base · 2ⁿ). */
fun ceilingMs(n: Int, baseMs: Long, capMs: Long): Long = minOf(capMs, baseMs shl minOf(n, 30))

/** Full jitter: a uniform random delay in [0, ceiling]. */
fun fullJitterMs(n: Int, baseMs: Long, capMs: Long, rnd: Random): Long =
    rnd.nextLong(ceilingMs(n, baseMs, capMs) + 1)

/** Token bucket in tenths of a token: +1 per success, −10 per retry, max 100 (10 tokens). */
class RetryBudget(private val maxTenths: Int = 100) {
    private var tenths = maxTenths

    @Synchronized fun onSuccess() { tenths = minOf(maxTenths, tenths + 1) }

    @Synchronized fun tryAcquire(): Boolean =
        if (tenths >= 10) { tenths -= 10; true } else false
}

fun main() {
    println(decide(Failure.NotSent, hasIdempotencyKey = false))      // RETRY
    println(decide(Failure.Timeout, hasIdempotencyKey = false))      // INQUIRE
    println(decide(Failure.Timeout, hasIdempotencyKey = true))       // RETRY_SAME_KEY
    println(decide(Failure.Http(422), hasIdempotencyKey = true))     // STOP

    println((0..6).map { ceilingMs(it, 200, 5_000) })                // [200, 400, 800, 1600, 3200, 5000, 5000]

    val rnd = Random(42)
    println((0..999).all { fullJitterMs(it % 7, 200, 5_000, rnd) in 0..ceilingMs(it % 7, 200, 5_000) })  // true

    val budget = RetryBudget()
    println((1..25).count { budget.tryAcquire() })                   // 10
    repeat(20) { budget.onSuccess() }
    println((1..5).count { budget.tryAcquire() })                    // 2
}
```

What happens internally:

* `decide` encodes §4's table. A timeout without an idempotency key leads to an inquiry, never a resend.
* `baseMs shl n` multiplies by 2ⁿ with a bit shift; capping `n` at 30 prevents the shift from overflowing a `Long` long before the cap applies.
* `Random(42)` is seeded so the check is reproducible; production uses an unseeded generator so clients don't share the same "random" delays.
* `RetryBudget` counts in **tenths** of a token using integers, so ten successes add exactly one token. With `Double`s, adding 0.1 ten times to an empty bucket gives 0.9999999999999999, and the retry that ten successes should have earned would be refused.
* During 25 consecutive failures, only 10 retries are allowed (the bucket's initial size); after that, the budget refills only as fast as successes arrive.

---

## 11. Dart Example

Classifying declines and building a dunning schedule:

```dart
enum DeclineKind { soft, hard }

const _declineKinds = <String, DeclineKind>{
  'insufficient_funds': DeclineKind.soft,
  'issuer_unavailable': DeclineKind.soft,
  'try_again_later': DeclineKind.soft,
  'lost_or_stolen': DeclineKind.hard,
  'account_closed': DeclineKind.hard,
  'invalid_number': DeclineKind.hard,
};

/// Unknown codes are treated as hard: never retry what we don't understand.
DeclineKind kindOf(String code) => _declineKinds[code] ?? DeclineKind.hard;

/// Retry dates for a failed renewal. Hard declines get none.
List<DateTime> dunningSchedule(DateTime failedAt, String code, {List<int> days = const [1, 3, 7]}) =>
    kindOf(code) == DeclineKind.hard
        ? const []
        : [for (final d in days) failedAt.add(Duration(days: d))];

String ymd(DateTime d) => d.toIso8601String().substring(0, 10);

void main() {
  final failed = DateTime.utc(2026, 1, 30);
  print(dunningSchedule(failed, 'insufficient_funds').map(ymd).toList());
  // [2026-01-31, 2026-02-02, 2026-02-06]
  print(dunningSchedule(failed, 'lost_or_stolen')); // []
  print(kindOf('some_new_code')); // DeclineKind.hard
}
```

What happens internally:

* `_declineKinds` is a compile-time constant map; lookups are O(1). Real systems map each acquirer's raw codes to these normalized codes first ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working)).
* Unknown codes default to **hard**: retrying something you don't understand risks network rule violations.
* `DateTime.utc` plus `Duration(days: d)` adds exact 24-hour periods in UTC, so the schedule doesn't shift around daylight-saving changes; 30 January + 3 days correctly crosses into February.
* A production dunning service stores these dates as rows, runs each retry as a new payment attempt with its own idempotency key, and cancels the remaining schedule when the customer updates their method or the renewal succeeds.

---

## 12. Android Example

Retrying status checks only while online, with jittered backoff:

```kotlin
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.io.IOException
import kotlin.random.Random
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.filter
import kotlinx.coroutines.launch

/** Emits true when a network with internet capability is available. */
fun ConnectivityManager.onlineFlow(): Flow<Boolean> = callbackFlow {
    val callback = object : ConnectivityManager.NetworkCallback() {
        override fun onAvailable(network: Network) { trySend(true) }
        override fun onLost(network: Network) { trySend(false) }
    }
    val request = NetworkRequest.Builder()
        .addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
        .build()
    registerNetworkCallback(request, callback)
    trySend(activeNetwork != null)
    awaitClose { unregisterNetworkCallback(callback) }
}.distinctUntilChanged()

class PaymentStatusViewModel(
    online: Flow<Boolean>,
    private val fetchStatus: suspend () -> String, // GET — always safe to retry
) : ViewModel() {
    private val _status = MutableStateFlow("pending")
    val status: StateFlow<String> = _status.asStateFlow()

    init {
        viewModelScope.launch {
            online.filter { it }.collectLatest {
                var ceilingMs = 1_000L
                while (_status.value == "pending") {
                    try {
                        _status.value = fetchStatus()
                    } catch (e: IOException) {
                        // transient: fall through to backoff
                    }
                    if (_status.value != "pending") break
                    delay(Random.nextLong(ceilingMs + 1))           // full jitter
                    ceilingMs = (ceilingMs * 2).coerceAtMost(30_000L)
                }
            }
        }
    }
}
```

What happens internally:

* `callbackFlow` turns the callback-based `NetworkCallback` into a `Flow`. `awaitClose` unregisters the callback when collection stops, so the system doesn't keep a reference to a dead screen.
* `collectLatest` cancels the current polling loop whenever a new value arrives. When connectivity drops and returns, polling restarts from a short delay instead of waiting out a long backoff that was computed while offline.
* `filter { it }` means no polling happens while offline — no wasted battery or radio wake-ups.
* Status checks are reads, so retrying them is always safe. Writes (creating or confirming payments) would use the same idempotency key, or be deferred to WorkManager with a network constraint.
* `onLost` for one network can fire while another is still connected (for example Wi-Fi to mobile data handover); production code tracks the set of available networks. The simplified version is fine for illustrating the pattern.

---

## 13. Flutter Example

A status poller with jittered backoff that cancels its timer when disposed:

```dart
import 'dart:async';
import 'dart:math';

import 'package:flutter/material.dart';

class StatusPoller extends ChangeNotifier {
  StatusPoller(this.fetch, {Random? random}) : _random = random ?? Random();
  final Future<String> Function() fetch; // 'pending' | 'paid' | 'failed'
  final Random _random;

  String status = 'pending';
  Timer? _timer;
  int _attempt = 0;
  bool _disposed = false;

  void start() => _poll();

  Future<void> _poll() async {
    try {
      status = await fetch();
    } on Exception {
      // transient: keep 'pending'
    }
    if (_disposed) return;
    notifyListeners();
    if (status != 'pending' || _attempt >= 10) return;
    final ceilingMs = min(30000, 1000 * (1 << _attempt));
    _attempt++;
    _timer = Timer(Duration(milliseconds: _random.nextInt(ceilingMs + 1)), _poll);
  }

  /// Called when the app returns to the foreground: check now, reset backoff.
  void pokeNow() {
    _timer?.cancel();
    _attempt = 0;
    _poll();
  }

  @override
  void dispose() {
    _disposed = true;
    _timer?.cancel();
    super.dispose();
  }
}

class StatusText extends StatelessWidget {
  const StatusText({super.key, required this.poller});
  final StatusPoller poller;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: poller,
        builder: (context, _) => Text(switch (poller.status) {
          'paid' => 'Payment received.',
          'failed' => 'Payment failed.',
          _ => 'Confirming your payment…',
        }),
      );
}
```

What happens internally:

* Each poll schedules the next one with a one-shot `Timer` on the Dart event loop; the delay is a uniform random value up to a ceiling that doubles each time (1 s, 2 s, 4 s … capped at 30 s).
* `dispose` sets a flag and cancels the pending `Timer`, so no callback runs after the screen is gone. The flag also covers a `fetch` that completes after disposal.
* `pokeNow` resets the backoff when there's a strong signal — the app returning from a UPI app, or connectivity coming back — so the user isn't left waiting out a 30-second delay.
* After 10 attempts the poller stops; the order history screen shows the payment as pending and a push notification announces the final result.

---

## 14. iOS Example

Waiting for connectivity with `NWPathMonitor`, then retrying with backoff:

```swift
import Foundation
import Network

/// Emits true/false as the device's network path becomes usable or not. Keeps only the newest value.
func networkAvailability() -> AsyncStream<Bool> {
    AsyncStream(bufferingPolicy: .bufferingNewest(1)) { continuation in
        let monitor = NWPathMonitor()
        monitor.pathUpdateHandler = { path in
            continuation.yield(path.status == .satisfied)
        }
        continuation.onTermination = { _ in monitor.cancel() }
        monitor.start(queue: DispatchQueue(label: "eduverse.network-monitor"))
    }
}

/// Polls a payment's status with full-jitter backoff: up to 8 tries each time the network comes back.
func resolveStatus(fetch: () async throws -> String) async -> String {
    for await online in networkAvailability() {
        guard online else { continue }          // offline: wait for the next path update
        var ceiling: UInt64 = 1_000_000_000     // 1 s, reset after every reconnect
        for _ in 0..<8 {
            if Task.isCancelled { return "pending" }
            if let status = try? await fetch(), status != "pending" {
                return status
            }
            try? await Task.sleep(nanoseconds: UInt64.random(in: 0...ceiling))
            ceiling = min(ceiling * 2, 30_000_000_000)
        }
    }
    return "pending"
}
```

What happens internally:

* `NWPathMonitor` reports path changes on its own dispatch queue. `AsyncStream` bridges them into Swift concurrency; `.bufferingNewest(1)` keeps only the latest state, so a burst of changes during polling doesn't queue stale events. `onTermination` cancels the monitor when the consumer stops — no leaked monitors.
* While offline, the `for await` loop suspends, using no CPU or radio. Each time the path becomes satisfied, polling restarts with a short ceiling and up to 8 tries, so retries are bounded per connectivity episode.
* `Task.sleep` is cancellable. If the view that started this task disappears and cancels it, the sleep throws (ignored by `try?`), `Task.isCancelled` becomes true, and the function returns.
* `try? await fetch()` treats any error as transient for a read; a real implementation distinguishes "not found" or authorization errors and stops instead.

---

## 15. React Native Example

A fetch helper that honours `Retry-After`, plus a hook that cancels on unmount:

```tsx
import { useEffect, useState } from 'react';

const sleep = (ms: number, signal: AbortSignal) =>
  new Promise<void>((resolve, reject) => {
    const id = setTimeout(resolve, ms);
    signal.addEventListener('abort', () => {
      clearTimeout(id);
      reject(new Error('aborted'));
    });
  });

/** GETs with retries on network errors, 429 and 503; full jitter; honours Retry-After seconds. */
export async function getWithRetry(url: string, signal: AbortSignal, maxAttempts = 5): Promise<Response> {
  for (let attempt = 0; ; attempt++) {
    try {
      const res = await fetch(url, { signal });
      if ((res.status !== 429 && res.status !== 503) || attempt + 1 >= maxAttempts) return res;
      const retryAfter = Number(res.headers.get('Retry-After'));
      const ceiling = Math.min(30_000, 1_000 * 2 ** attempt);
      const wait = Number.isFinite(retryAfter) && retryAfter > 0
        ? retryAfter * 1_000 + Math.random() * 1_000
        : Math.random() * ceiling;
      await sleep(wait, signal);
    } catch (e) {
      if (signal.aborted || attempt + 1 >= maxAttempts) throw e;
      await sleep(Math.random() * Math.min(30_000, 1_000 * 2 ** attempt), signal);
    }
  }
}

export function useOrderStatus(orderUrl: string) {
  const [status, setStatus] = useState<'pending' | 'paid' | 'failed'>('pending');

  useEffect(() => {
    const controller = new AbortController();
    getWithRetry(orderUrl, controller.signal)
      .then((res) => res.json())
      .then((body: { status: 'pending' | 'paid' | 'failed' }) => setStatus(body.status))
      .catch(() => { /* aborted or gave up: stay 'pending' */ });
    return () => controller.abort(); // cancels the fetch and any pending sleep
  }, [orderUrl]);

  return status;
}
```

What happens internally:

* `sleep` wraps `setTimeout` in a promise and listens for the abort signal, so an unmount cancels both the in-flight `fetch` and any pending backoff timer.
* `Retry-After` in seconds is honoured with up to a second of extra jitter; otherwise the wait is full jitter on an exponential ceiling. (`Retry-After` can also be an HTTP date; this helper only handles seconds.)
* Only reads are retried here. A payment-creating `POST` would also need the idempotency key from [Idempotency §15](../idempotency/README.md#15-react-native-example).
* Timers run on the JS thread; while the app is backgrounded, the OS may pause the JS runtime and delay them, which is why apps also re-check status when `AppState` returns to `active`.

---

## 16. FinTech Example

### PayFlow's Retry Ownership

| Hop | Who retries | Policy |
| --- | ----------- | ------ |
| App → merchant backend | App, reads freely; writes with same key on signals | Full jitter, cap 30 s |
| Merchant backend → PayFlow | Merchant, with same idempotency key | Max 3, honour `Retry-After` |
| PayFlow → bank (not sent) | PayFlow connector | Immediate retry once, then route elsewhere |
| PayFlow → bank (ambiguous) | PayFlow inquiry scheduler | Inquiry with backoff; resend only to banks that dedupe references |
| PayFlow → merchant webhooks | PayFlow dispatcher | Backoff over hours, then dead letter |
| Declines | Merchant's business logic | Soft: dunning or another method; hard: never |

### Decline Taxonomy for Merchants

PayFlow returns a `retryable` hint and an `advice` field with every decline:

| Normalized code | Kind | Advice |
| --------------- | ---- | ------ |
| `issuer_unavailable` | soft | Retry later or another route |
| `insufficient_funds` | soft | Ask for another method; dunning may retry later |
| `try_again_later` | soft | Retry later |
| `do_not_honor` | usually treated as hard | Ask for another method |
| `lost_or_stolen` | hard | Never retry; consider fraud signals |
| `expired_card` | hard | Ask the customer to update the card |

### Webhook Retry Schedule

Webhooks are retried with growing intervals over many hours (for example 1 min, 5 min, 30 min, 2 h, 6 h — illustrative), with jitter, then moved to a dead-letter queue and surfaced in the merchant dashboard. Merchants can replay events and poll the status API ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working)).

---

## 17. EdTech Example

| EduVerse scenario | Retry design |
| ----------------- | ------------ |
| Checkout timeout | "Confirming…" state; status polling; same key if resending |
| Offline in a lift | Pause polling; resume on connectivity callback |
| Back from UPI app | Immediate status check, reset backoff |
| Monthly renewal declined (soft) | Dunning: retry days 1, 3, 7 (illustrative); in-app banner and email |
| Renewal declined (hard) | No retries; "update payment method" prompt; access kept through a grace period |
| Results-day spike | Client jitter and server `Retry-After`; queue screen instead of error |

---

## 18. AI Example

* **Smart retry timing.** Models can predict the best time to retry a soft-declined renewal (for example, just after a customer's typical salary day) and which decline codes are worth retrying at all. They should operate within hard rules: never retry hard declines, respect network reattempt limits and mandate rules.
* **Incident detection.** Anomaly detection on retry rates per bank spots a degrading partner faster than error-rate thresholds, triggering routing changes.
* **Agents and retries.** An AI agent whose tool call timed out should check status before calling again; tool APIs should return "unknown, check status with ID X" rather than a generic error, so the agent doesn't create a second payment.
* **Feature pipelines.** Retries generate duplicate events; fraud features such as "attempts per card per hour" must count logical attempts, not HTTP requests, or retries will look like card-testing attacks ([Fraud Detection](../fraud-detection/README.md)).

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing client libraries for a payments API, you would retry network errors and 409/429/503 automatically with the same idempotency key and jittered backoff. |
| **Adyen** | If designing retries for declined subscription payments, you would choose retry timing per decline reason and issuer rather than a fixed schedule. |
| **Razorpay** | If designing webhook delivery, you would retry with growing intervals for hours and let merchants replay events from a dashboard. |
| **Juspay** | If designing a multi-gateway checkout, you would retry technical failures on another gateway only when the first attempt definitely wasn't processed. |
| **Google** | If designing internal RPC infrastructure, you would propagate deadlines and enforce per-client retry budgets to prevent retry storms. |
| **Teachmint** | If designing fee collection for schools, you would run dunning with reminders to parents instead of repeated automatic debits. |

---

## 20. Architecture Insight

A Staff Engineer treats retries as **load the system creates for itself**, to be budgeted like any other load.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Attempts | More — hides more transient failures | Fewer — less amplification, faster failure |
| Delays | Short — quick recovery, more load | Long — gentle on dependencies, slower for users |
| Layer | Retry everywhere — simple locally | One owner per dependency — bounded load |
| Ambiguous outcomes | Resend — fast, risky | Inquire — slower, correct |
| Dunning | Aggressive — short-term recovery | Reason-aware — better long-term recovery and trust |

How experienced teams apply this:

* **Retry policies as shared libraries and configuration**, not ad-hoc loops.
* **One owner per dependency**, with budgets and breakers; other layers fail fast.
* **Deadlines propagated** through every hop.
* **Idempotency or inquiry** for every ambiguous write.
* **Signal-driven retries on mobile**, never tight loops.
* **Dashboards** for retry rate, budget exhaustion and amplification per dependency.

Experienced engineers ask:

> "If this dependency failed completely for ten minutes, how many requests would our retries send it — and would anyone be charged twice?"

---

## 21. Design Decision Lab

**Scenario:** About 8% of EduVerse's monthly card renewals fail on the first attempt (illustrative). A product manager proposes retrying every failed renewal every hour until it succeeds, to maximize recovered revenue. An engineer proposes retrying only soft declines, a few times spaced over a week, while notifying the parent and asking hard-declined customers for a new method immediately.

**Should the team:**

* **Option A** — Retry every failed renewal hourly until it succeeds?
* **Option B** — Use a reason-aware dunning schedule with notifications and a grace period?

<!-- diagram: diagrams/13-dunning-decision.mmd -->
```mermaid
flowchart TB
    Start["EduVerse monthly renewals<br/>8% fail first time"] --> A
    Start --> B
    subgraph A["Option A — retry every hour<br/>until it succeeds"]
        A1["recovers some quickly"] --> A2["hammers issuers · network<br/>rules · angry customers"]
    end
    subgraph B["Option B — few retries by<br/>decline reason + notify"]
        B1["soft: spaced retries<br/>hard: ask for new method"] --> B2["higher recovery,<br/>fewer wasted attempts"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A sends up to hundreds of attempts per failed renewal per month. Hard declines — closed accounts, lost cards — will never succeed, so those attempts are pure waste and can breach card network reattempt rules, inviting fees and scrutiny. Repeated attempts on an account with insufficient funds can also trigger issuer fraud controls or bank charges for the customer, and parents who see a string of declined debits lose trust.

Option B spends attempts where they can work: soft declines are retried a few times over days, when funds or issuer availability are likely to change; hard declines go straight to a clear "update payment method" message. Notifications and a grace period let the parent fix the problem without the student losing access. Teams then measure recovery per retry day and reason, and tune the schedule.

Production systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| AWS Architecture Blog — Exponential Backoff and Jitter | Comparison of jitter strategies |
| Google SRE book — Handling Overload, Addressing Cascading Failures | Retry budgets and deadlines |
| [Reliability](../../08-system-design/reliability/README.md) | Timeouts, circuit breakers, bulkheads |

---

## Chapter Summary

* Most failures are transient, so retries help — but correlated failures make retries pure load, and payment retries can duplicate effects.
* Classify each failure by whether the request could have taken effect: not sent (safe), ambiguous (idempotency key or inquiry), or a definite response (follow the status code).
* Use exponential backoff with jitter, attempt limits and propagated deadlines; honour `Retry-After`.
* Cap retries with budgets and circuit breakers, and let one layer own retries for each dependency to avoid exponential amplification.
* Declines aren't technical failures: never retry hard declines; retry soft declines sparingly, later or via another route.
* Dunning recovers renewals with reason-aware schedules, notifications and grace periods.
* Mobile apps retry on connectivity, foreground, background-work and user signals — never in tight loops — and always with the same key or a status check.

**Next chapters:** [Payment Routing](../payment-routing/README.md) · [Fraud Detection](../fraud-detection/README.md) · [Idempotency](../idempotency/README.md)

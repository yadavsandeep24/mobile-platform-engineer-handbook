# Payment Routing

> **Volume 5 – FinTech**
>
> *"Every payment has more than one road to the bank. Routing is choosing the one that's open, cheap and likely to say yes."*

---

## 1. Introduction

PayFlow connects to three card acquirers. On an ordinary Tuesday they all work. But they don't work equally well for everyone: acquirer A approves 92% of EduVerse's debit-card payments, acquirer B approves 94%, and for one large issuing bank, acquirer A suddenly approves only 70% since a configuration change on someone's side last night.

If PayFlow sends every payment through acquirer A because "that's how it was set up", thousands of EduVerse students are declined every day for no reason they'll ever understand. Many won't try again.

**Payment routing** is choosing, for each payment attempt, which path — which gateway, acquirer or partner bank — it takes. A good router raises approval rates, lowers costs, avoids routes that are failing right now, and respects contracts and regulations. A bad router, or no router, leaves money on the table and turns one partner's bad day into everyone's outage.

The [Payment Gateway](../payment-gateway/README.md#4-internal-working) chapter placed the router inside the gateway; Volume 8's [Reliability](../../08-system-design/reliability/README.md#16-fintech-example) chapter mentioned multi-gateway failover. This chapter explains how routers actually decide: eligibility rules, success-rate estimation, cost, exploration, circuit breakers, safe failover, sticky operations — and how mobile apps should (and shouldn't) participate.

<!-- diagram: diagrams/01-many-routes.mmd -->
```mermaid
flowchart TB
    P["card payment ₹1,250<br/>Visa debit · issuer X"] --> R{"router"}
    R --> A["acquirer A<br/>success 92% · fee 1.8%"]
    R --> B["acquirer B<br/>success 94% · fee 2.0%"]
    R --> C["acquirer C<br/>breaker open"]
    A --> I["issuer X"]
    B --> I
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what payment routing is and what it optimizes.
* Build a routing pipeline: eligibility filtering, scoring, selection and fallbacks.
* Estimate route success rates with sliding windows and exponentially weighted averages, per segment.
* Compare routes by expected value, combining approval probability and fees.
* Balance exploitation and exploration so estimates stay accurate.
* Fail over safely, and keep captures, refunds and inquiries on the original route.
* Show route health to users in mobile apps without letting the client choose routes.

---

## 2. Why Was Payment Routing Needed?

### One Connection Was a Single Point of Failure

Early merchants connected to one acquirer through one gateway. When that acquirer had an outage, the merchant stopped taking card payments. Merchants with enough volume began connecting to two, then three, and someone had to decide which one to use for each payment.

### Approval Rates Differ by Route

The same card can get different answers through different acquirers. Reasons include how each acquirer formats and enriches messages, which network features it supports (such as network tokens or particular authentication data), its relationship and connectivity with issuers, its own risk rules, and plain operational incidents. Differences of a few percentage points are common enough to matter, and they vary by issuer, card type and time.

### Costs Differ by Route

Acquirers and gateways charge different fees, sometimes varying by card type, volume tier or contract commitments. A merchant processing millions of payments sees fee differences of a fraction of a percent as real money.

### So Routing Became Its Own Discipline

Routing grew from static rules ("international cards → acquirer B") into systems that measure every route continuously and adapt within minutes. Some merchants now run a **payment orchestration** layer above several gateways, routing between gateways the way a gateway routes between acquirers.

> **Note:** Some routing choices aren't purely technical. Contracts may commit volume to a provider, card network rules govern which networks may process which transactions, and regulators in some countries require certain transactions to be processed domestically. Routers encode these as hard constraints.

---

## 3. Problem Statement

> **For each payment attempt, which of the available routes should process it — to maximize the chance of approval and the merchant's net revenue, while respecting constraints, avoiding failing routes, and never creating duplicate charges?**

### EduVerse

EduVerse's students pay with cards from many issuers and with UPI from many banks. EduVerse wants the highest approval rate at a reasonable cost, and wants a bank outage to be invisible to students.

### PayFlow

PayFlow routes card payments across several acquirers and UPI across more than one partner bank. It must react to partner incidents within minutes, measure performance per issuer and card type, and keep refunds and disputes tied to the route that processed the original payment.

### Engineering Challenge

| Application | Routing need | Hardest part |
| ----------- | ------------ | ------------ |
| Messaging App | Fast P2P transfers | Picking the healthiest bank path instantly |
| Video Streaming | Recurring card charges | Highest approval for renewals |
| FinTech App | Multi-acquirer checkout | Per-issuer differences, partner incidents |
| EdTech App | Exam-season spikes | Spreading load, avoiding a failing bank |
| AI Assistant | Explaining declines | Knowing whether a decline was route-related |

Engineers must decide:

* Which routes are eligible for this attempt?
* How do we estimate each route's chance of success, and how fresh must estimates be?
* How do we weigh success against cost?
* When a route fails, when is it safe to try another?

---

## 4. Internal Working

### Routing Goals

<!-- diagram: diagrams/02-goals.mmd -->
```mermaid
flowchart TB
    G["routing decision"] --> S["success rate<br/>more approvals"]
    G --> C["cost<br/>fees per route"]
    G --> L["latency<br/>faster checkout"]
    G --> K["constraints<br/>contracts · regulation ·<br/>method support"]
```

| Goal | Measured as |
| ---- | ----------- |
| **Success** | Approval (authorization) rate per route and segment |
| **Cost** | Fee per successful payment |
| **Latency** | Time to authorization result |
| **Constraints** | Hard rules: method support, currency, contracts, regulation |

Constraints are **filters**: a route that violates one is never chosen. Success, cost and latency are **scores** to optimize.

### The Routing Pipeline

<!-- diagram: diagrams/03-pipeline.mmd -->
```mermaid
flowchart TB
    IN["attempt: method, BIN,<br/>amount, currency, merchant"] --> F["1 · eligibility filter<br/>supports method? healthy?<br/>contract allows?"]
    F --> SC["2 · score each route<br/>success × net value"]
    SC --> SE["3 · select<br/>best, or explore"]
    SE --> FB["4 · keep ordered fallbacks<br/>for safe failover"]
```

1. **Eligibility.** Keep routes that support the method, currency and card network, are configured for this merchant, are allowed by contracts and regulation, and whose circuit breaker isn't open.
2. **Scoring.** Estimate each remaining route's probability of approval for this kind of payment, and combine it with cost (and sometimes latency) into a single score.
3. **Selection.** Usually pick the best score; occasionally pick another route to keep learning (exploration).
4. **Fallbacks.** Keep the ranked list, so a definite failure can move to the next route.

The whole decision must take a few milliseconds: it's on the critical path of every checkout.

### Rule-Based Routing

<!-- diagram: diagrams/04-rules.mmd -->
```mermaid
flowchart TB
    T["attempt"] --> M{"method?"}
    M -->|"UPI"| U["UPI partner bank P1"]
    M -->|"card"| B{"BIN country?"}
    B -->|"domestic"| D["acquirer A"]
    B -->|"international"| X["acquirer B<br/>multi-currency"]
```

The simplest router is a decision tree of rules on payment attributes: method, BIN range (issuer, country, card type), amount, currency, merchant category. Rules are easy to understand and audit, and they remain essential for **hard constraints**. Their weakness is that they don't notice when reality changes — an acquirer's approval rate for one issuer drops overnight, and the rule keeps sending traffic there.

### Measuring Route Health

<!-- diagram: diagrams/05-health-window.mmd -->
```mermaid
flowchart TB
    E["each attempt result"] --> W["sliding window<br/>last N results per route"]
    W --> SR["success rate =<br/>approvals / attempts"]
    E --> EW["or EWMA<br/>rate ← α·result + (1−α)·rate"]
    SR --> RT["router reads<br/>current estimates"]
    EW --> RT
```

Dynamic routers estimate each route's success rate from recent results:

* **Sliding window:** keep the last *N* outcomes (or the last few minutes) per route and compute approvals ÷ attempts. Old results fall out of the window.
* **EWMA** (exponentially weighted moving average): after each result, `rate ← α·result + (1 − α)·rate`, where result is 1 for approval and 0 otherwise. Recent results count most; older ones fade geometrically. It needs only one number per route.

What counts as "success" needs care. A hard decline because the customer has no money isn't the route's fault; counting it against the route punishes routes that happened to get more such customers. Many routers track **technical success** (the route responded properly) separately from **approval rate**, and compare approval rates within comparable segments.

### Segmenting Statistics

<!-- diagram: diagrams/11-segments.mmd -->
```mermaid
flowchart TB
    R["route B"] --> S1["Visa debit · issuer X<br/>96%"]
    R --> S2["Mastercard credit · issuer Y<br/>88%"]
    R --> S3["RuPay debit · issuer Z<br/>too few samples"]
    S3 --> FB["fall back to a broader<br/>segment's estimate"]
```

A route's overall average hides big differences between issuers and card types. Routers keep stats per **segment** — route × method × network × issuer (or BIN range) × card type — and fall back to broader segments when a narrow one has too few samples to trust. This is a classic bias–variance trade-off: narrow segments are precise but noisy; broad ones are stable but blurry.

### Scoring by Expected Value

<!-- diagram: diagrams/09-expected-value.mmd -->
```mermaid
flowchart TB
    A["route A: p = 0.92<br/>fee 1.8% on ₹1,000"] --> VA["0.92 × 982 = ₹903.44"]
    B["route B: p = 0.94<br/>fee 2.0% on ₹1,000"] --> VB["0.94 × 980 = ₹921.20"]
    VA --> P["choose B"]
    VB --> P
```

A simple, useful score is the **expected net value** of sending the attempt to a route:

```
value(route) = P(approve | route, segment) × (amount − fee(route, amount))
```

A cheaper route isn't better if it declines more payments: the lost sale costs far more than the fee difference.

> **Simplified model:** This assumes a declined customer is lost. In reality, some retry with another method, so the true cost of a decline is less than the full amount. It also ignores latency and the value of keeping contracted volumes. Real scoring functions add these terms, but the principle — approval probability usually dominates fee differences — holds.

### Exploration and Exploitation

<!-- diagram: diagrams/06-explore.mmd -->
```mermaid
flowchart TB
    A["new attempt"] --> Q{"explore?<br/>small fraction"}
    Q -->|"no · most traffic"| BEST["route with best<br/>estimated value"]
    Q -->|"yes · a few %"| OTH["another eligible route"]
    BEST --> UPD["update estimates<br/>with the result"]
    OTH --> UPD
```

If the router always sends traffic to the current best route, it stops learning about the others. When route A recovers from an incident, nobody notices, because nothing is sent there. This is the **exploration–exploitation** trade-off, studied as the **multi-armed bandit** problem:

* **ε-greedy:** send a small fraction ε (say 2–5%) of traffic to other eligible routes, the rest to the best.
* **Thompson sampling:** keep a probability distribution over each route's success rate (for example a Beta distribution from successes and failures), sample from each, and pick the highest sample. Uncertain routes get explored naturally.
* **Upper confidence bounds (UCB):** pick the route with the best optimistic estimate, so routes with few samples get tried.

Exploration costs a little approval rate today to keep estimates honest tomorrow. Its size is a business decision.

### Route Circuit Breakers

<!-- diagram: diagrams/07-route-breaker.mmd -->
```mermaid
flowchart TB
    H["route healthy"] -->|"success rate drops<br/>below threshold"| O["route OPEN<br/>excluded from routing"]
    O -->|"cool-down"| P["probe with a small<br/>share of traffic"]
    P -->|"recovered"| H
    P -->|"still failing"| O
```

Success-rate estimates react within minutes; an outage needs a faster, blunter response. Each route has a **circuit breaker** on technical failures (timeouts, connection errors, error responses): when it trips, the route is excluded entirely, then probed with a small share of traffic before returning ([Reliability §4](../../08-system-design/reliability/README.md#4-internal-working)).

### Safe Failover

<!-- diagram: diagrams/08-failover.mmd -->
```mermaid
flowchart TB
    F["attempt on route A failed"] --> Q{"what kind of failure?"}
    Q -->|"not sent / breaker open"| B["retry on route B now"]
    Q -->|"soft decline,<br/>route-related code"| C["maybe cascade to B<br/>within network rules"]
    Q -->|"timeout · unknown"| U["no failover yet<br/>inquire on A first"]
    Q -->|"hard decline"| N["stop · ask for<br/>another method"]
```

Failing over to another route within the same checkout is powerful and dangerous:

* **Not sent** (connection refused, breaker open): the payment never reached route A, so trying route B immediately is safe.
* **Unknown** (timeout after sending): route A may have approved. Sending to route B could debit the customer twice. Resolve route A's status first, or rely on the order/attempt model to refund a duplicate success ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working)).
* **Soft decline with a route-related code** (for example the acquirer's own issue): some routers **cascade** to another route. Card network rules limit reattempts of declined transactions, so cascading must be restricted to appropriate codes and counts.
* **Hard decline:** another route won't change the issuer's answer.

[Retry](../retry/README.md#4-internal-working) covers how to classify failures in detail.

### Sticky Operations

<!-- diagram: diagrams/10-sticky.mmd -->
```mermaid
flowchart TB
    O["payment authorized<br/>via acquirer B"] --> C["capture → B"]
    O --> R["refund → B"]
    C ~~~ Q["status inquiry → B"]
    R ~~~ D["disputes arrive<br/>from B"]
    Q ~~~ NOTE["route read from the<br/>stored attempt, not<br/>re-chosen by the router"]
```

Routing applies to **new** attempts. Every follow-up operation — capture, void, refund, status inquiry, dispute — must go to the route that processed the original, because only that acquirer knows the transaction. The attempt record stores its route, and follow-ups read it.

Saved cards add another constraint: a **gateway token** stored in one gateway's vault can't be charged through another gateway, while **network tokens** can be used across acquirers that support them ([Cards §4](../cards/README.md#4-internal-working)). Token portability expands routing options.

### Route Health on the Client

<!-- diagram: diagrams/12-client-health.mmd -->
```mermaid
flowchart TB
    SV["routing engine health"] --> CFG["checkout config API<br/>methods + status"]
    CFG --> APP["app shows: UPI ✓ ·<br/>cards ✓ · net banking<br/>for bank Q degraded"]
    APP --> PICK["user picks a method"]
    PICK --> SRV["server routes it"]
```

Apps never choose routes — they don't have the data, and routing logic in apps can't be changed quickly. But the router's health data helps the app's UX: a checkout configuration endpoint tells the app which methods are available, which banks are degraded ("Bank Q net banking is slow right now — try UPI"), and in which order to show methods. The user picks a *method*; the server picks the *route*.

---

## 5. Routing Data Representation

### The Route Table

| Field | Example | Notes |
| ----- | ------- | ----- |
| `route_id` | `acq_b` | |
| `type` | `card_acquirer` / `upi_bank` / `gateway` | |
| `methods` | `card` | Supported methods |
| `networks` | `visa, mastercard, rupay` | For cards |
| `currencies` | `INR, USD` | |
| `fee_bps` | `200` | Basis points (1 bps = 0.01%) |
| `fee_fixed_minor` | `0` | Fixed fee in paise |
| `enabled_merchants` | list or "all" | Contractual availability |
| `breaker_state` | `closed` | From the health service |

### Statistics per Segment

| Key | Value |
| --- | ----- |
| `(acq_b, card, visa, issuer_x, debit)` | attempts 18,204 · approvals 17,476 · EWMA 0.957 · updated 12 s ago |
| `(acq_a, card, visa, issuer_x, debit)` | attempts 9,880 · approvals 6,950 · EWMA 0.703 · updated 9 s ago |

Statistics live in fast storage (in-memory with periodic snapshots, or a low-latency key-value store) because every routing decision reads them. They're updated asynchronously from attempt results, so updates never slow down a payment.

### The Decision Record

Every attempt stores *why* it took its route — eligible routes, their scores, whether it was an exploration, the rule or model version. This is essential for debugging ("why did this payment go to A?"), for offline evaluation of new routing strategies, and for audits.

### Runtime Notes

* Fees in **basis points** and amounts in minor units keep fee arithmetic in integers; only the probability estimate is a floating-point number.
* On the JVM, a router's in-memory statistics should be updated without global locks (for example `LongAdder` counters or per-segment atomic references), because thousands of threads read and write them.

---

## 6. Step-by-Step Execution

An EduVerse student pays ₹1,250 with a Visa debit card from issuer X, during a partial incident at acquirer A.

**Step 1 — attempt.** PayFlow creates attempt `att_91` for order `ord_7781`: method card, network Visa, BIN mapped to issuer X, debit, ₹1,250, INR.

**Step 2 — eligibility.** Routes A, B and C support Visa debit in INR for EduVerse. Acquirer C's circuit breaker has been open for four minutes after a burst of timeouts. Eligible: **A, B**.

**Step 3 — statistics.** The segment `(visa, issuer_x, debit)` has EWMA approval estimates: A = 0.70 (it dropped overnight), B = 0.95. Both have thousands of recent samples, so the narrow segment is trusted.

**Step 4 — scoring.** Fees: A 1.8%, B 2.0%. Expected values on 125,000 paise: A = 0.70 × (125,000 − 2,250) = 85,925; B = 0.95 × (125,000 − 2,500) = 116,375. Ranked: **B, A**.

**Step 5 — selection.** This attempt isn't selected for exploration. It's routed to **B**, with A kept as fallback. The decision record stores scores and the strategy version.

**Step 6 — result.** Acquirer B returns approved. The attempt stores `route = acq_b` and the bank reference. The result is published to the statistics updater, which nudges B's estimate up.

**Step 7 — exploration elsewhere.** Meanwhile, 3% of similar attempts are sent to A as exploration. Over the next hour, A's approvals for issuer X recover to 0.93 as its partner fixes the configuration; the EWMA follows, and traffic shifts back gradually as A's expected value overtakes B's for students where A's lower fee wins.

**Step 8 — breaker probe.** Acquirer C's cool-down ends; the breaker sends a few probe attempts, they succeed, and C rejoins the eligible set.

**Step 9 — refund later.** A week later, EduVerse refunds this payment. The refund is sent to **acquirer B** because the attempt's route is sticky — whatever the router would choose for a new payment today.

---

## 7. Routing Math and Complexity

### Time Complexity of a Decision

| Step | Cost | Why |
| ---- | ---------: | --- |
| Eligibility filter | O(r) | Check each of *r* routes against constraints |
| Statistics lookup | O(r) | One hash lookup per eligible route (plus fallbacks to broader segments) |
| Scoring | O(r) | Constant work per route |
| Ranking | O(r log r) | Sort eligible routes |

With *r* typically under a few dozen, a decision takes microseconds of CPU — the cost is in reading statistics, which is why they're kept in memory.

### EWMA Memory

With smoothing factor α, a result from *k* attempts ago has weight α(1 − α)ᵏ. Its "half-life" — how many attempts until old data counts half as much — is about ln(0.5) / ln(1 − α):

| α | Half-life (attempts) |
| -: | -------------------: |
| 0.01 | ≈ 69 |
| 0.05 | ≈ 13.5 |
| 0.10 | ≈ 6.6 |

Larger α reacts faster to incidents but jumps around more on random noise.

A run of failures pulls the estimate down geometrically: starting at 0.94 with α = 0.1, ten consecutive failures leave 0.94 × 0.9¹⁰ ≈ 0.33.

### Expected Value Comparison

For ₹1,000 (100,000 paise) with A: *p* = 0.92, fee 1.8%; B: *p* = 0.94, fee 2.0%:

| Route | Fee (paise) | Net if approved | Expected value |
| ----- | ----------: | --------------: | -------------: |
| A | 1,800 | 98,200 | 90,344 |
| B | 2,000 | 98,000 | 92,120 |

B wins by 1,776 paise per attempt in expectation. A 2-point approval difference outweighs a 0.2-point fee difference — a pattern that holds in most realistic ranges.

### How Many Samples Are Enough?

The standard error of an observed success rate *p̂* from *n* attempts is about √(p̂(1 − p̂) / n). At *p̂* = 0.9:

| *n* | Standard error |
| --: | -------------: |
| 100 | 3.0 points |
| 1,000 | 0.95 points |
| 10,000 | 0.3 points |

To distinguish routes that differ by 1–2 points, each segment needs on the order of thousands of attempts — which is why narrow segments fall back to broader ones.

---

## 8. Throughput and Cost

### Throughput

| Quantity | Illustrative value |
| -------- | -----------------: |
| Routing decisions at peak | 20,000/s |
| Segments tracked | hundreds of thousands |
| Statistics updates | one per attempt result |
| Decision latency budget | a few ms |

Statistics updates are the write-heavy part. They're applied asynchronously (from an event stream of attempt results) and aggregated per segment, so the payment path only reads.

### Space

Each segment needs a few counters or one EWMA value per route: tens of bytes. Hundreds of thousands of segments × a dozen routes fits comfortably in memory on every routing node.

### Cost of Exploration

If exploration sends ε = 3% of traffic to routes that are on average 2 points worse, the approval cost is about 0.03 × 2 = 0.06 points. That's the price of noticing recoveries and regressions quickly.

---

## 9. Advantages and Risks

**Advantages of dynamic routing:**

* Higher approval rates, especially per issuer and card type.
* Partner incidents absorbed in minutes, often invisibly.
* Lower costs where cheaper routes perform as well.
* Negotiating leverage and resilience from multiple providers.

**Risks:**

* **Unsafe failover** — sending an unknown-outcome attempt to a second route causes double debits.
* **Feedback loops** — a route that gets fewer "good" customers looks worse and gets even fewer; segmenting and exploration counter this.
* **Noisy estimates** — tiny segments make the router chase randomness.
* **Lost stickiness** — refunds sent to the wrong acquirer fail.
* **Excessive cascading** — retrying declines across routes can breach network rules.
* **Opaque decisions** — without decision records, nobody can explain a route choice.
* **Token lock-in** — gateway tokens restrict which routes saved cards can use.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Scoring eligible routes by expected value with EWMA estimates:

```kotlin
data class Route(val id: String, val methods: Set<String>, val feeBps: Int, val breakerOpen: Boolean = false)

/** Exponentially weighted success estimate: rate ← α·result + (1 − α)·rate. */
class SuccessEstimate(initial: Double, private val alpha: Double = 0.1) {
    var rate: Double = initial
        private set

    fun record(approved: Boolean) {
        rate = alpha * (if (approved) 1.0 else 0.0) + (1 - alpha) * rate
    }
}

data class Attempt(val method: String, val amountMinor: Long)

/** Expected merchant value in minor units: P(approve) × (amount − fee). Fee is integer arithmetic. */
fun expectedValue(p: Double, amountMinor: Long, feeBps: Int): Double =
    p * (amountMinor - amountMinor * feeBps / 10_000)

class Router(private val routes: List<Route>, private val stats: Map<String, SuccessEstimate>) {
    /** Eligible routes, best first. */
    fun rank(a: Attempt): List<Pair<String, Double>> = routes
        .filter { a.method in it.methods && !it.breakerOpen }
        .mapNotNull { r -> stats[r.id]?.let { r.id to expectedValue(it.rate, a.amountMinor, r.feeBps) } }
        .sortedByDescending { it.second }
}

fun main() {
    val stats = mapOf(
        "acq_a" to SuccessEstimate(0.92),
        "acq_b" to SuccessEstimate(0.94),
        "acq_c" to SuccessEstimate(0.97),
    )
    val router = Router(
        listOf(
            Route("acq_a", setOf("card"), feeBps = 180),
            Route("acq_b", setOf("card"), feeBps = 200),
            Route("acq_c", setOf("card"), feeBps = 190, breakerOpen = true),
        ),
        stats,
    )
    val attempt = Attempt("card", 100_000)
    println(router.rank(attempt).map { "${it.first}=${"%.0f".format(it.second)}" })   // [acq_b=92120, acq_a=90344]

    repeat(10) { stats.getValue("acq_b").record(approved = false) }                     // incident at B
    println("%.3f".format(stats.getValue("acq_b").rate))                                // 0.328
    println(router.rank(attempt).map { it.first })                                      // [acq_a, acq_b]
    println(router.rank(Attempt("upi", 100_000)))                                       // []
}
```

What happens internally:

* The filter removes routes that don't support the method or whose breaker is open, so `acq_c` never appears despite its high estimate.
* `amountMinor * feeBps / 10_000` computes the fee in integer paise (1,800 or 2,000); only the probability is a `Double`.
* `SuccessEstimate.record` applies the EWMA update; ten failures multiply the estimate by 0.9¹⁰, dropping B from 0.94 to about 0.328 and reordering the ranking.
* An attempt for a method no route supports returns an empty list — the caller must show "method unavailable", not crash.
* In production, estimates are per segment, updated asynchronously from a stream of results, and read with lock-free structures; decisions are logged with the scores.

---

## 11. Dart Example

A sliding-window success rate with a minimum sample size, and deterministic exploration:

```dart
/// Success rate over the last [size] results; null until there are enough samples.
class SlidingWindow {
  SlidingWindow(this.size, {this.minSamples = 20}) : _buf = List<bool?>.filled(size, null);
  final int size;
  final int minSamples;
  final List<bool?> _buf;
  int _next = 0, _count = 0, _ok = 0;

  void record(bool approved) {
    final old = _buf[_next];
    if (old != null) {
      _count--;
      if (old) _ok--;
    }
    _buf[_next] = approved;
    _count++;
    if (approved) _ok++;
    _next = (_next + 1) % size;
  }

  double? get rate => _count < minSamples ? null : _ok / _count;
}

/// Sends every [exploreEvery]-th attempt to the next non-best route, round robin.
class Selector {
  Selector({this.exploreEvery = 20});
  final int exploreEvery;
  int _n = 0, _explored = 0;

  String pick(Map<String, double> estimates) {
    final ranked = estimates.keys.toList()..sort((a, b) => estimates[b]!.compareTo(estimates[a]!));
    _n++;
    if (ranked.length > 1 && _n % exploreEvery == 0) {
      return ranked[1 + (_explored++ % (ranked.length - 1))];
    }
    return ranked.first;
  }
}

void main() {
  final w = SlidingWindow(100);
  for (var i = 0; i < 80; i++) w.record(true);
  for (var i = 0; i < 20; i++) w.record(false);
  print(w.rate); // 0.8
  for (var i = 0; i < 50; i++) w.record(false);
  print(w.rate); // 0.3

  final s = Selector();
  final picks = <String, int>{};
  for (var i = 0; i < 100; i++) {
    final r = s.pick({'acq_a': 0.92, 'acq_b': 0.95, 'acq_c': 0.90});
    picks[r] = (picks[r] ?? 0) + 1;
  }
  print(picks); // {acq_b: 95, acq_a: 3, acq_c: 2}
}
```

What happens internally:

* `SlidingWindow` is a **ring buffer**: a fixed-size list where `_next` wraps around, and the oldest result is subtracted as it's overwritten. Each `record` is O(1), and memory is fixed at `size` entries.
* After 80 approvals, 20 declines and 50 more declines, the window holds the last 100 results: 30 approvals and 70 declines, so the rate is 0.3. The incident shows up fully once old results have rolled out.
* `rate` returns `null` below `minSamples`, so a cold route doesn't get a misleading 0% or 100% from two attempts; the router falls back to a broader segment's estimate.
* `Selector` explores every 20th attempt (5%), cycling through the non-best routes. Production systems usually explore randomly, but deterministic round robin makes the behaviour easy to test. The `!` in the sort comparator is safe because the keys come from the same map.

---

## 12. Android Example

Loading server-side method health into checkout, so the UI reflects routing reality without choosing routes:

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.io.IOException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

enum class Health { OK, DEGRADED, DOWN }

data class MethodStatus(
    val method: String,          // "upi", "card", "netbanking:bank_q"
    val label: String,
    val health: Health,
    val note: String? = null,    // e.g. "Bank Q is slow right now"
)

interface CheckoutConfigApi {
    suspend fun methods(merchantId: String): List<MethodStatus>
}

class CheckoutMethodsViewModel(
    private val api: CheckoutConfigApi,
    private val merchantId: String,
) : ViewModel() {
    private val _methods = MutableStateFlow<List<MethodStatus>>(emptyList())
    val methods: StateFlow<List<MethodStatus>> = _methods.asStateFlow()

    init { refresh() }

    /** Healthy first, degraded with a note, unavailable methods hidden. */
    fun refresh() {
        viewModelScope.launch {
            val fresh = try {
                api.methods(merchantId)
            } catch (e: IOException) {
                return@launch // keep the last known list
            }
            _methods.value = fresh
                .filter { it.health != Health.DOWN }
                .sortedBy { it.health.ordinal }
        }
    }
}
```

What happens internally:

* The checkout configuration is fetched once per screen (and on `refresh()`), and exposed as a `StateFlow` the UI collects; the list survives rotation inside the `ViewModel`.
* Sorting by `health.ordinal` puts `OK` before `DEGRADED`; `DOWN` methods are hidden rather than shown and failed.
* On a network error, the last known list stays, so a flaky connection doesn't empty the payment options.
* The app only learns which **methods** are healthy. Which acquirer or partner bank processes the payment stays on the server, where routing can change minute by minute without an app release.

---

## 13. Flutter Example

Showing degraded methods with a note, refreshed when the app resumes:

```dart
import 'package:flutter/material.dart';

enum Health { ok, degraded, down }

class MethodStatus {
  const MethodStatus(this.method, this.label, this.health, [this.note]);
  final String method;
  final String label;
  final Health health;
  final String? note;
}

class MethodsModel extends ChangeNotifier {
  MethodsModel(this.load);
  final Future<List<MethodStatus>> Function() load;
  List<MethodStatus> methods = const [];

  Future<void> refresh() async {
    try {
      final fresh = await load();
      methods = fresh.where((m) => m.health != Health.down).toList()
        ..sort((a, b) => a.health.index.compareTo(b.health.index));
      notifyListeners();
    } on Exception {
      // keep the last known list
    }
  }
}

class MethodList extends StatefulWidget {
  const MethodList({super.key, required this.model, required this.onPick});
  final MethodsModel model;
  final ValueChanged<String> onPick;

  @override
  State<MethodList> createState() => _MethodListState();
}

class _MethodListState extends State<MethodList> {
  late final AppLifecycleListener _listener;

  @override
  void initState() {
    super.initState();
    widget.model.refresh();
    _listener = AppLifecycleListener(onResume: widget.model.refresh);
  }

  @override
  void dispose() {
    _listener.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: widget.model,
        builder: (context, _) => Column(
          children: [
            for (final m in widget.model.methods)
              ListTile(
                title: Text(m.label),
                subtitle: m.health == Health.degraded ? Text(m.note ?? 'Slower than usual') : null,
                onTap: () => widget.onPick(m.method),
              ),
          ],
        ),
      );
}
```

What happens internally:

* `MethodsModel` filters and sorts on each refresh, then notifies; `ListenableBuilder` rebuilds just the list.
* `AppLifecycleListener(onResume: …)` refreshes health when the user comes back to the app — for example after giving up on a slow bank page — so the list reflects the latest state.
* The listener is disposed with the widget, so a closed checkout doesn't keep refreshing.
* Degraded methods stay selectable with a clear note: the user decides whether to wait, while the server still routes the payment to the healthiest path for that method.

---

## 14. iOS Example

A SwiftUI method list that refreshes health whenever the view appears:

```swift
import SwiftUI

enum Health: Int, Comparable {
    case ok, degraded, down
    static func < (a: Health, b: Health) -> Bool { a.rawValue < b.rawValue }
}

struct MethodStatus: Identifiable {
    let id: String          // "upi", "card", "netbanking:bank_q"
    let label: String
    let health: Health
    let note: String?
}

struct MethodListView: View {
    let load: () async throws -> [MethodStatus]
    let onPick: (String) -> Void
    @State private var methods: [MethodStatus] = []

    var body: some View {
        List(methods) { m in
            Button { onPick(m.id) } label: {
                VStack(alignment: .leading) {
                    Text(m.label)
                    if m.health == .degraded {
                        Text(m.note ?? "Slower than usual").font(.caption).foregroundStyle(.secondary)
                    }
                }
            }
        }
        .task { await refresh() }       // runs on appear, cancelled on disappear
        .refreshable { await refresh() } // pull to refresh
    }

    private func refresh() async {
        guard let fresh = try? await load() else { return } // keep the last known list
        methods = fresh.filter { $0.health != .down }.sorted { $0.health < $1.health }
    }
}
```

What happens internally:

* `.task` starts an async task when the view appears and cancels it automatically when the view disappears, so no manual cleanup is needed.
* `@State` stores `methods` outside the view struct; assigning it on the main actor triggers a redraw of the `List`.
* `Health` is an `Int`-backed enum conforming to `Comparable`, so sorting puts healthy methods first without string comparisons.
* `MethodStatus` is a value type: copying it into the list doesn't create shared mutable state, and there are no reference cycles to manage.

---

## 15. React Native Example

Polling checkout configuration while the screen is open, with cleanup:

```tsx
import { useEffect, useState } from 'react';

type Health = 'ok' | 'degraded' | 'down';
export type MethodStatus = { method: string; label: string; health: Health; note?: string };

const order: Record<Health, number> = { ok: 0, degraded: 1, down: 2 };

/** Loads method health now and every `intervalMs` while mounted. */
export function useCheckoutMethods(load: () => Promise<MethodStatus[]>, intervalMs = 60_000) {
  const [methods, setMethods] = useState<MethodStatus[]>([]);

  useEffect(() => {
    let cancelled = false;
    const refresh = async () => {
      try {
        const fresh = await load();
        if (cancelled) return;
        setMethods(
          fresh.filter((m) => m.health !== 'down').sort((a, b) => order[a.health] - order[b.health]),
        );
      } catch {
        // keep the last known list
      }
    };
    refresh();
    const id = setInterval(refresh, intervalMs);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [load, intervalMs]);

  return methods;
}
```

What happens internally:

* The effect loads immediately and then on a JS timer; the cleanup clears the interval and sets `cancelled`, so a late response from a closed screen is ignored.
* `order` maps health to a sort rank; `sort` on a fresh filtered array doesn't mutate the server response.
* The method list is small JSON in the JS heap; no routing logic or route identifiers reach the app.
* `load` should be memoized by the caller (`useCallback`), or the effect would restart its timer on every render.

---

## 16. FinTech Example

### PayFlow's Routing Engine

| Component | Responsibility |
| --------- | -------------- |
| Route registry | Routes, capabilities, fees, contracts, per-merchant enablement |
| Constraint rules | Hard filters: method, network, currency, regulation, contracts |
| Statistics service | Consumes attempt results; maintains EWMA and windowed rates per segment |
| Health service | Per-route circuit breakers on technical failures |
| Scorer | Expected value with latency and volume-commitment terms |
| Explorer | ε-greedy or Thompson sampling within guardrails |
| Decision log | Every decision with inputs, scores and strategy version |
| Experiment framework | Compares routing strategies on randomized traffic splits |

### Guardrails

* Any route's share of a merchant's traffic can be capped or pinned by operations.
* Exploration never sends traffic to a route with an open breaker.
* Cascading after declines only for an allow-listed set of normalized codes, at most once.
* A global kill switch reverts to static rules if the statistics service is unhealthy.

### Evaluating a New Strategy

PayFlow tests a new routing strategy on a random slice of traffic (for example 10%), compares approval rate, cost and latency against control over enough attempts for statistical significance, and checks per-segment results so an overall win doesn't hide a regression for one issuer.

---

## 17. EdTech Example

| EduVerse scenario | Routing design |
| ----------------- | -------------- |
| Exam-result day spike | Spread across acquirers and UPI partner banks; breakers isolate failures |
| Net-banking bank slow | App shows "Bank Q is slow — try UPI"; server routes other methods normally |
| International students | Rule: international cards → multi-currency acquirer |
| Subscription renewals | Route renewals where merchant-initiated approval rates are highest; refunds sticky |
| Cost review | Monthly report of approval and fees per route for EduVerse's finance team |

---

## 18. AI Example

* **Learned approval models.** Instead of segment averages, a model predicts approval probability per route from features (BIN, issuer, amount, time, device, recent route health). The router uses predictions as *p* in the expected-value score; constraints and breakers stay rule-based.
* **Contextual bandits.** Exploration becomes per-context: the router explores more where the model is uncertain (rare issuers) and less where it's confident.
* **Root-cause hints.** When a route's approval rate drops for one issuer, a model can correlate it with decline codes and recent changes and suggest a cause to on-call engineers.
* **Fairness and transparency.** Decision logs let teams audit that routing doesn't systematically disadvantage certain customer segments in ways the business didn't intend.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Juspay** | If designing a payment orchestration layer above several gateways, you would route each attempt by per-gateway success rates measured per method and issuer. |
| **Adyen** | If designing routing across connections to many card networks and acquirers, you would optimize authorization rates per issuer with continuous measurement. |
| **Stripe** | If designing a platform with multiple processing paths, you would keep routing on the server and expose only method availability to clients. |
| **Razorpay** | If designing UPI and card routing for Indian merchants, you would combine partner-bank health with circuit breakers to absorb bank incidents. |
| **Nimbbl** | If designing a checkout that sits across gateways for merchants, you would keep saved instruments portable so routing isn't limited by token lock-in. |
| **Cashfree** | If designing payouts across several banks, you would route each transfer by bank health and keep inquiries on the original bank. |

---

## 20. Architecture Insight

A Staff Engineer sees routing as **an online decision system**: measurements in, decisions out, with guardrails because mistakes cost real money.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Strategy | Static rules — predictable, auditable | Dynamic scores — adaptive, needs monitoring |
| Segments | Narrow — precise, noisy | Broad — stable, blurry |
| Reaction speed | High α / short windows — fast, jumpy | Low α / long windows — smooth, slow |
| Exploration | More — fresher estimates | Less — more approvals today |
| Failover | Aggressive — fewer visible failures | Conservative — no duplicate risk |

How experienced teams apply this:

* **Constraints as filters, value as score**, and nothing in between.
* **Breakers for outages, estimates for performance** — two time scales.
* **Sticky follow-ups** read from the attempt's stored route.
* **Decision logs and experiments** before any strategy change goes wide.
* **Kill switch** back to static rules.

Experienced engineers ask:

> "If our best route quietly got 5 points worse for one bank tonight, how long until our router noticed — and would any customer be charged twice while it did?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow routes card traffic across three acquirers with static rules written two years ago (domestic → A, international → B, C as manual backup). Analysis shows approval rates for several large issuers differ by 3–20 points between acquirers and change over time. The team debates whether to keep tuning rules by hand or adopt dynamic routing.

**Should the team:**

* **Option A** — Keep static rules, reviewed and adjusted monthly?
* **Option B** — Route by continuously measured success rates and expected value, with rules kept as hard constraints, plus exploration, breakers and a kill switch?

<!-- diagram: diagrams/13-routing-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow card traffic<br/>three acquirers"] --> A
    Start --> B
    subgraph A["Option A — static rules<br/>by BIN and method"]
        A1["predictable"] --> A2["slow to react ·<br/>misses per-issuer gaps"]
    end
    subgraph B["Option B — dynamic scores<br/>+ rules as guardrails"]
        B1["reacts in minutes"] --> B2["needs exploration,<br/>monitoring, kill switch"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is easy to reason about, but a month is a long time: an issuer-specific drop at acquirer A costs approvals every day until someone notices, and rules can't express "issuer X does better at B this week". Manual rules also can't respond to incidents in minutes.

Option B measures every route per segment and sends each payment where it's most likely to succeed at reasonable cost, adapting as conditions change. Its risks — noisy estimates, feedback loops, opaque decisions — are managed with minimum sample sizes and segment fallbacks, a small exploration budget, decision logs, experiments before rollout and a kill switch back to static rules. Hard constraints remain rules, so contracts and regulation are always respected.

Production systems at scale choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| Multi-armed bandit literature (ε-greedy, UCB, Thompson sampling) | Exploration strategies |
| [Retry](../retry/README.md) | Classifying failures before failover |
| [Reliability](../../08-system-design/reliability/README.md) | Circuit breakers and bulkheads |

---

## Chapter Summary

* Payment routing chooses the gateway, acquirer or partner bank for each attempt, balancing approval rate, cost, latency and hard constraints.
* The pipeline is: filter eligible routes, score them, select (with some exploration), and keep fallbacks.
* Success rates are estimated per segment with sliding windows or EWMAs, falling back to broader segments when samples are few.
* Expected value — approval probability × net amount — usually favours higher approval over lower fees.
* Exploration keeps estimates accurate; circuit breakers remove failing routes within seconds.
* Fail over only when the first attempt definitely didn't go through; keep captures, refunds and inquiries on the original route.
* Apps show method health from the server and let users pick methods; the server picks routes.

**Next chapters:** [Fraud Detection](../fraud-detection/README.md) · [Payment SDK](../payment-sdk/README.md) · [Merchant Integration](../merchant-integration/README.md)

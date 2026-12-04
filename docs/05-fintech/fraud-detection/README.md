# Fraud Detection

> **Volume 5 – FinTech**
>
> *"A fraud system is judged twice: by the fraud it stops, and by the honest customers it lets through."*

---

## 1. Introduction

At 2:14 a.m., a new EduVerse account on a freshly installed app tries to buy a ₹99 practice test with one card. Declined. Another card: declined. A third: approved. In the next four minutes, the same device tries 40 more cards. Eleven are approved.

Nobody wanted the practice tests. Someone bought a list of stolen card numbers and is using EduVerse's checkout to find out which ones still work — **card testing**. The working cards will be used for big purchases elsewhere. EduVerse will receive chargebacks for the small ones, plus fees, and if it happens often, warnings from the card networks.

A week later, a parent tries to pay ₹24,000 for a year of classes from a new phone, in a new city, at night. Everything about it looks unusual. It's also completely genuine: the family just moved. If PayFlow blocks it, EduVerse loses a year's revenue and a family's trust.

**Fraud detection** is the set of systems that decide, in milliseconds, whether a payment is likely fraudulent and what to do about it — allow it, ask for more proof, hold it for review or block it. It's a classification problem with unusual properties: fraud is rare, adversaries adapt, labels arrive weeks late, and both kinds of mistake cost real money.

Volume 8's [Payment System §18](../../08-system-design/payment-system/README.md#18-ai-example) mentioned real-time fraud scoring. This chapter explains the whole stack: fraud types, layered defences, velocity rules, real-time scoring, features and labels, thresholds and metrics, device attestation on Android and iOS, step-up challenges, and scam warnings.

<!-- diagram: diagrams/01-fraud-types.mmd -->
```mermaid
flowchart TB
    F["payment fraud"] --> S["stolen card or<br/>account details"]
    F --> T["account takeover<br/>SIM swap · phished login"]
    F --> C["card testing<br/>many tiny attempts"]
    S ~~~ FR["friendly fraud<br/>dispute after delivery"]
    T ~~~ SC["scams · customer<br/>tricked into paying"]
    C ~~~ M["merchant fraud<br/>fake or laundering"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Name the main types of payment fraud and the signals each leaves.
* Design layered defences: device integrity, authentication, velocity rules, ML scoring, review and feedback.
* Make allow / challenge / review / block decisions within a checkout's latency budget.
* Build sliding-window velocity counters and recognize card-testing patterns.
* Explain label delay, missing labels and why random holdouts matter.
* Choose thresholds with precision, recall, false-positive rate and cost, and explain the base-rate problem.
* Use Android Keystore device binding, Play Integrity and iOS App Attest as risk signals.

---

## 2. Why Was Fraud Detection Needed?

### Credentials Leak

Card numbers are printed on cards, typed into websites and stored in systems that get breached ([Cards §2](../cards/README.md#2-why-were-cards-invented)). Passwords and OTPs are phished. SIM cards are swapped. Anything that can be copied will eventually be used by someone else.

### Authentication Isn't Enough

3-D Secure, UPI PINs and device binding stop many attacks, but not all: phished OTPs pass 3DS, a victim tricked by a scammer enters their own UPI PIN, and friendly fraud is committed by the real cardholder. Some payments also skip strong authentication by design — exemptions, merchant-initiated renewals.

### Fraud Costs Everyone

| Who pays | How |
| -------- | --- |
| Merchants | Chargebacks, fees, lost goods, network monitoring programmes |
| Issuers | Reimbursing cardholders for unauthorized transactions |
| Customers | Stolen money, especially in scams where they authorized the payment |
| Gateways | Losses when merchants can't cover chargebacks; reputational risk |

### Rules, Then Models

Early fraud prevention was rules written by analysts: "block if amount > X and country ≠ Y". Rules are transparent but brittle — fraudsters learn them quickly. Statistical models, then machine learning (gradient-boosted trees, neural networks), learned patterns across hundreds of signals. Modern systems combine both: rules for hard limits and fast reaction, models for nuanced scoring.

---

## 3. Problem Statement

> **Within tens of milliseconds, for every payment, how do we estimate the risk of fraud and choose an action that minimizes fraud losses plus the cost of turning away genuine customers — while fraudsters actively adapt to our defences?**

### EduVerse

EduVerse sells digital goods (instantly delivered, easily resold accounts), has free trials and referral bonuses, and many first-time digital payers. It's attractive for card testing and promo abuse.

### PayFlow

PayFlow sees payments across thousands of merchants, so it can spot a stolen card used at several merchants or a device hopping between accounts. It must score every attempt in real time and support merchant-specific risk settings.

### Engineering Challenge

| Application | Fraud risk | Hardest part |
| ----------- | ---------- | ------------ |
| Messaging App | Scams between users | The victim authorizes the payment |
| Video Streaming | Stolen cards for subscriptions | Low-value, high-volume testing |
| FinTech App | All fraud types | Cross-merchant patterns at scale |
| EdTech App | Card testing, promo abuse | Digital goods, first-time payers |
| AI Assistant | Agent misuse, prompt-injected purchases | Distinguishing user intent from injected intent |

Engineers must decide:

* Which signals to collect, and which are too invasive?
* What action fits each risk level?
* How fast must scoring be, and what happens when it's slow?
* How do we learn from outcomes that arrive weeks later — or never?

---

## 4. Internal Working

### Defence in Depth

<!-- diagram: diagrams/02-defense-layers.mmd -->
```mermaid
flowchart TB
    D["device integrity<br/>attestation · binding"] --> A["authentication<br/>login · 3DS · UPI PIN"]
    A --> V["velocity rules<br/>limits per card, device, IP"]
    V --> ML["ML risk score"]
    ML --> MR["manual review<br/>for the grey zone"]
    MR --> PT["post-transaction<br/>disputes feed labels back"]
```

No single layer catches everything. Each layer is imperfect but **independent**, so together they stop much more:

| Layer | Stops |
| ----- | ----- |
| Device integrity | Emulators, modified apps, scripted clients |
| Authentication | Most stolen-credential use |
| Velocity rules | Card testing, bursts, brute force |
| ML scoring | Subtle patterns across many signals |
| Manual review | High-value ambiguous cases |
| Post-transaction | Learning from disputes; account closures |

### Risk Decisions

<!-- diagram: diagrams/03-decisions.mmd -->
```mermaid
flowchart TB
    S["risk score + rules"] --> AL["allow<br/>low risk"]
    S --> CH["challenge<br/>3DS · OTP · biometric"]
    S --> RV["review<br/>hold for an analyst"]
    S --> BL["block<br/>very high risk"]
```

The most important idea in practical fraud prevention is the **challenge** (also called **step-up authentication**). For medium-risk payments, instead of guessing, ask for more proof: force 3-D Secure, send an OTP, require a biometric check, or verify the device. Genuine customers usually pass with a few seconds of friction; fraudsters with only a stolen card number usually can't.

**Review** holds a payment (or delays fulfilment) for a human analyst. It suits high-value, low-urgency cases — a ₹2 lakh annual school-fee payment — not a ₹99 test bought at midnight.

### Real-Time Scoring

<!-- diagram: diagrams/04-scoring-pipeline.mmd -->
```mermaid
flowchart TB
    AT["attempt"] --> FE["fetch features<br/>online store · few ms"]
    FE --> RU["rules<br/>hard limits"]
    FE --> MO["model inference<br/>tens of ms budget"]
    MO -->|"timeout"| FB["fallback: rules only"]
    RU --> DE["decision"]
    MO --> DE
    FB --> DE
```

Scoring sits on the checkout's critical path, before the payment goes to a bank ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working)). Its budget is small — tens of milliseconds is typical (approximate). If the model or feature store is slow, the risk engine falls back to rules rather than delaying every payment ([Reliability §21](../../08-system-design/reliability/README.md#21-design-decision-lab)).

### Velocity Rules

<!-- diagram: diagrams/05-velocity.mmd -->
```mermaid
flowchart TB
    E["attempt: card c1,<br/>device d7, IP i3"] --> K1["attempts per card<br/>last 10 min"]
    E --> K2["distinct cards per device<br/>last 1 h"]
    E --> K3["declines per IP<br/>last 5 min"]
    K1 --> R{"any over limit?"}
    K2 --> R
    K3 --> R
    R -->|"yes"| X["challenge or block"]
    R -->|"no"| OK["continue to model"]
```

**Velocity** features count events per key over sliding time windows: attempts per card, distinct cards per device, declines per IP address, accounts per payment instrument. Bursts are the signature of automation.

Velocity counters are also the most important **model features**: a model that knows "this device used 9 cards in the last hour" doesn't need to be clever.

### Card Testing

<!-- diagram: diagrams/06-card-testing.mmd -->
```mermaid
flowchart TB
    L["list of stolen<br/>card numbers"] --> B["bot tries ₹1–₹10<br/>payments rapidly"]
    B --> P["approvals reveal<br/>live cards"]
    P --> U["live cards used<br/>for big fraud elsewhere"]
    B -.-> SIG["signals: many cards per device,<br/>high decline rate, sequential BINs"]
```

Card testing has clear signals: many distinct cards from one device, IP or account; high decline rates; small amounts; card numbers with sequential or shared BINs; newly created accounts. Defences include velocity limits, forced 3DS for new devices, rate limits on the card-entry endpoint, device attestation and blocking accounts that match the pattern. Gateways also watch across merchants: a sudden burst of small authorizations at one merchant is a warning for all of them.

### Features

| Category | Examples |
| -------- | -------- |
| Payment | Amount, currency, method, BIN country, card type, MCC |
| Velocity | Attempts per card/device/IP/account over windows; distinct counts |
| Device | Attestation verdict, OS version, app version, emulator signals, device age in the system |
| Account | Account age, verified email/phone, past successful payments, past disputes |
| Network | IP geolocation vs BIN country, known proxy/VPN ranges |
| Behaviour | Time from screen open to pay, paste vs typed card number |
| Graph | Shared devices, cards or addresses with known fraudulent accounts |

> **Note:** Collect only signals you need, tell users what you collect, and follow platform policies and privacy law. In India, the Digital Personal Data Protection Act, 2023 sets obligations for processing personal data; other markets have their own laws. Fraud prevention is often a legitimate purpose, but it isn't a licence to collect everything.

### Online and Offline Features

<!-- diagram: diagrams/07-feature-store.mmd -->
```mermaid
flowchart TB
    EV["payment events"] --> ST["stream processor"]
    ST --> ON["online store<br/>latest values · ms reads"]
    EV --> LK["data lake<br/>full history"]
    LK --> OFF["offline features<br/>point-in-time correct"]
    OFF --> TR["model training"]
    ON --> SV["real-time scoring"]
```

A **feature store** keeps two views of the same features: an **online** store with the latest values for millisecond reads during scoring, and an **offline** store with full history for training. Training must use **point-in-time correct** features — what the system knew at the moment of the payment, not what it learned later — otherwise the model learns from the future (**leakage**) and performs worse in production than in testing. Computing features with the same code in both paths avoids **training–serving skew**.

### Labels: Late and Missing

<!-- diagram: diagrams/08-label-delay.mmd -->
```mermaid
flowchart TB
    T["payment approved<br/>day 0"] --> CB["chargeback<br/>days to weeks later"]
    CB --> LB["label: fraud"]
    T2["payment blocked<br/>day 0"] --> NL["no outcome ever observed"]
    NL --> HO["small random holdout<br/>lets some through to learn"]
```

Fraud labels mostly come from **chargebacks** and fraud reports, which arrive days to weeks after the payment. Two consequences:

* **Label delay.** A model trained today can't use last week's payments as "not fraud" yet — some will become chargebacks. Training uses data old enough for labels to mature.
* **Selection bias.** Blocked payments never produce outcomes. If the model blocks a pattern, it never learns whether that pattern was really fraud. A small, random **holdout** of borderline payments that are allowed (or challenged instead of blocked) provides unbiased labels — at a measured cost.

### Device Attestation and Binding

<!-- diagram: diagrams/11-attestation.mmd -->
```mermaid
flowchart TB
    SV["server sends<br/>one-time nonce"] --> APP["app asks platform:<br/>Play Integrity / App Attest"]
    APP --> PL["platform returns a<br/>signed verdict or assertion"]
    PL --> SV2["server verifies signature,<br/>nonce, app identity"]
    SV2 --> RS["result becomes a risk<br/>feature, not the only check"]
```

* **Android:** the **Play Integrity API** returns a signed verdict about whether the request comes from the genuine app binary, installed from Google Play, on a device that passes integrity checks. Separately, apps can create a non-exportable key in the **Android Keystore** and register its public key with the server, then sign server challenges — **device binding**.
* **iOS:** **App Attest** (part of the DeviceCheck framework) generates a hardware-backed key, has Apple attest that it belongs to a genuine instance of the app, and then signs **assertions** for later requests.

Both are strong signals, but not proof: attestation can fail for genuine users (older devices, unsupported configurations, custom ROMs), so it feeds the risk score — a failed check usually means **challenge**, not automatic block.

### Scams and Authorized Push Payments

<!-- diagram: diagrams/12-scam-warning.mmd -->
```mermaid
flowchart TB
    U["user starts paying<br/>new payee · large amount"] --> R{"risk signals:<br/>new payee, urgency words,<br/>first-time high value"}
    R -->|"low"| P["pay normally"]
    R -->|"high"| W["show payee name +<br/>specific scam warning"]
    W --> C{"user confirms?"}
    C -->|"yes"| P
    C -->|"no"| X["payment cancelled"]
```

In a scam, the genuine customer authorizes the payment — with their own phone, PIN and approval — because someone deceived them ("pay ₹5,000 to unlock your refund"). Authentication can't stop it. Defences are about **context and friction**: showing the verified payee name, warning on first payments to new payees with unusual amounts, highlighting that "receiving money never needs your PIN" ([UPI §4](../upi/README.md#4-internal-working)), cooling-off periods for very large first-time transfers, and fast reporting paths.

---

## 5. Risk Data Representation

### The Risk Request

| Field | Example |
| ----- | ------- |
| `attempt_id` | `att_91` |
| `merchant_id`, `mcc` | `m_eduverse`, education |
| `amount_minor`, `currency` | `9900`, `INR` |
| `method`, `bin`, `card_fingerprint` | `card`, `411111`, `fp_7a…` |
| `customer_id`, `account_age_days` | `stu_381`, `0` |
| `device_id`, `attestation` | `d7`, `failed` |
| `ip`, `ip_country` | anonymized, `IN` |

The risk engine never needs the full card number: a BIN and a **fingerprint** (keyed hash of the PAN from the vault) identify the card for velocity counting without exposing it.

### The Risk Response

| Field | Example |
| ----- | ------- |
| `decision` | `challenge` |
| `score` | `0.62` |
| `reasons` | `["new_device", "cards_per_device_1h=3"]` |
| `model_version`, `rules_version` | for audit |
| `holdout` | `false` |

**Reasons** matter: support teams must explain declines, analysts tune rules, and regulations may require explaining automated decisions.

### Velocity Counter Storage

Each counter is keyed like `cards_per_device:d7:1h`. Implementations include sorted sets of timestamps per key in an in-memory store, bucketed counts (one counter per minute, summed over the window) to bound memory, and probabilistic structures such as HyperLogLog for approximate distinct counts at very high volume.

### On the Device

* **Android Keystore keys** live in secure hardware where available (TEE or StrongBox); the private key never leaves it.
* **App Attest keys** live in the Secure Enclave; the app holds only a key identifier.
* Neither platform gives apps a stable hardware identifier for tracking; device IDs used in risk are app-scoped and reset on reinstall, which is itself a signal ("new device").

---

## 6. Step-by-Step Execution

The 2:14 a.m. card-testing attack, with PayFlow's defences in place.

**Step 1 — first attempt.** Device `d7` (no attestation — the requests come from a script imitating the app) creates account `stu_9001` and tries card `c1` for ₹99. Velocity: 1 card on this device in the last hour. Account age 0, attestation failed → model score 0.55 → **challenge**: forced 3-D Secure. The attacker can't complete the issuer's challenge. Attempt fails.

**Step 2 — second and third cards.** Cards `c2` and `c3` from the same device: distinct cards per device rises to 3. Each is challenged and fails.

**Step 3 — fourth card.** `c4`: distinct cards = 4, decline count per device rising. Score 0.78 → still **challenge**.

**Step 4 — rule trips.** `c5`: distinct cards per device in 1 hour reaches 5 — the card-testing rule fires → **block**. The account is flagged; further attempts from `d7` and the IP are blocked for a cooling-off period.

**Step 5 — cross-merchant signal.** PayFlow notices the same IP range hitting two other merchants with small attempts. It raises velocity sensitivity for new devices across those merchants for an hour and alerts analysts.

**Step 6 — outcome.** No test payment was approved, so no chargebacks follow. The attacker moves on.

**Step 7 — the genuine parent.** A week later, the parent who just moved pays ₹24,000 from a new phone. Signals: new device (attested, genuine app), IP in a new city, high amount, but an account with two years of successful payments and no disputes. Score 0.48 → **challenge**. The parent approves 3DS in their banking app in five seconds. Payment approved; the new device is now associated with the account.

**Step 8 — learning.** Chargebacks over the following weeks label a small number of approved payments as fraud. They join training data once labels mature; a holdout of 1% of challenged-zone payments provides unbiased examples. The next model version is evaluated on recent data before replacing the current one.

---

## 7. Metrics, Thresholds and Complexity

### The Confusion Matrix

| | Actually fraud | Actually genuine |
| - | -------------- | ---------------- |
| **Flagged** | True positive (TP) | False positive (FP) |
| **Not flagged** | False negative (FN) | True negative (TN) |

```
precision = TP / (TP + FP)      of flagged payments, how many were fraud
recall    = TP / (TP + FN)      of fraud, how much we caught
FPR       = FP / (FP + TN)      of genuine payments, how many we bothered
```

**Accuracy is useless here.** If 0.1% of payments are fraud, a model that flags nothing is 99.9% accurate and catches no fraud at all.

### The Base-Rate Problem

<!-- diagram: diagrams/10-base-rate.mmd -->
```mermaid
flowchart TB
    P["100,000 payments<br/>0.1% fraud = 100"] --> F["fraud 100<br/>model catches 90"]
    P --> G["good 99,900<br/>1% flagged = 999"]
    F --> FL["flagged: 90 + 999 = 1,089"]
    G --> FL
    FL --> PR["precision = 90 / 1,089<br/>≈ 8.3%"]
```

A model with 90% recall and a 1% false-positive rate sounds excellent. But with a 0.1% fraud rate, about 11 of every 12 flagged payments are genuine. Blocking all of them would turn away 999 good customers to stop 90 frauds. That's why the flagged zone is **challenged**, not blocked: a challenge costs good customers seconds, not the sale.

### Choosing a Threshold

<!-- diagram: diagrams/09-threshold.mmd -->
```mermaid
flowchart TB
    S["risk score 0–1"] --> LO["low threshold 0.3<br/>catches more fraud<br/>blocks more good users"]
    S --> HI["high threshold 0.9<br/>blocks fewer good users<br/>misses more fraud"]
    LO --> PICK["pick by cost:<br/>fraud loss vs lost sales"]
    HI --> PICK
```

A cost-based rule for blocking: block when the expected fraud loss exceeds the expected profit from a genuine sale.

```
block if  p × (amount + chargeback fee)  >  (1 − p) × margin
```

For a ₹1,250 course with an illustrative ₹200 chargeback fee and ₹1,000 margin on genuine sales (digital goods have high margins), the break-even probability is about 1,000 / (1,450 + 1,000) ≈ 0.41. Challenging shifts the trade-off: genuine customers mostly pass, so challenges are worthwhile at much lower probabilities.

### Fraud Rate in Basis Points

Teams often report fraud as **basis points of volume**: fraud amount ÷ total amount × 10,000. ₹50,000 of chargebacked fraud on ₹10 crore of volume is 5 bps.

### Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Sliding-window counter hit | O(1) amortized | Each event is added once and evicted once |
| Counter memory | O(e) | *e* events currently inside the window per key |
| Bucketed counter | O(B) | Sum *B* buckets (e.g. 60 one-minute buckets) |
| Linear model score | O(f) | One multiply-add per feature *f* |
| Gradient-boosted trees | O(T · d) | Walk *T* trees of depth *d* |
| Rules | O(R) | Evaluate *R* rules |

Model inference is usually a small part of the budget; fetching features from the online store dominates, which is why features are precomputed by the stream processor.

---

## 8. Throughput, Data and Cost

### Throughput

| Quantity | Illustrative value |
| -------- | -----------------: |
| Scored attempts at peak | 20,000/s |
| Features per attempt | a few hundred |
| Velocity counter updates per attempt | dozens |
| Scoring latency budget | tens of ms |

### Data

Every decision is logged with features, score, reasons and versions, so models can be retrained, decisions explained and disputes answered. These logs are large and sensitive: they're access-controlled, minimized and retained for a defined period.

### Cost Accounting

The true cost of fraud prevention is:

```
total cost = fraud losses + chargeback fees + lost genuine sales (false declines)
             + challenge drop-off + review staff + infrastructure
```

False declines are often the largest and least visible line, because a declined genuine customer rarely complains — they just leave.

---

## 9. Advantages and Risks

**Advantages of layered, model-based fraud detection:**

* Stops automated attacks quickly with velocity rules.
* Catches subtle patterns across many signals with models.
* Step-up challenges protect revenue: good customers pass, fraudsters don't.
* Cross-merchant visibility at the gateway spots attacks early.
* Feedback from disputes keeps models current.

**Risks:**

* **False declines** — lost revenue and trust, often unmeasured.
* **Accuracy as a metric** — hides useless models.
* **Leakage and skew** — models that look great offline and fail in production.
* **No holdout** — blocked patterns are never re-evaluated.
* **Over-collection** — privacy violations and platform policy breaches.
* **Attestation as a hard gate** — locking out genuine users on older devices.
* **Static rules** — fraudsters learn and route around them.
* **Explaining nothing** — support can't help customers, regulators can't audit.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Sliding-window velocity counters and a rules-plus-score decision:

```kotlin
import java.util.ArrayDeque

/** Counts events per key within a sliding time window. */
class SlidingCounter(private val windowMs: Long) {
    private val events = HashMap<String, ArrayDeque<Long>>()

    /** Records an event at [nowMs] and returns how many events [key] has in the window. */
    fun hit(key: String, nowMs: Long): Int {
        val q = events.getOrPut(key) { ArrayDeque() }
        while (q.isNotEmpty() && q.peekFirst() <= nowMs - windowMs) q.pollFirst()
        q.addLast(nowMs)
        return q.size
    }
}

/** Counts distinct values per key within a sliding time window. */
class DistinctCounter(private val windowMs: Long) {
    private val lastSeen = HashMap<String, HashMap<String, Long>>()

    fun hit(key: String, value: String, nowMs: Long): Int {
        val m = lastSeen.getOrPut(key) { HashMap() }
        m.values.removeIf { it <= nowMs - windowMs }
        m[value] = nowMs
        return m.size
    }
}

enum class Decision { ALLOW, CHALLENGE, REVIEW, BLOCK }

data class Signals(
    val attemptsPerCard10m: Int,
    val cardsPerDevice1h: Int,
    val score: Double,
    val amountMinor: Long,
    val deviceAttested: Boolean,
)

fun decide(s: Signals): Decision = when {
    s.cardsPerDevice1h >= 5 -> Decision.BLOCK                          // card-testing pattern
    s.score >= 0.90 -> Decision.BLOCK
    s.attemptsPerCard10m >= 4 -> Decision.CHALLENGE
    s.score >= 0.50 || !s.deviceAttested -> Decision.CHALLENGE
    s.score >= 0.30 && s.amountMinor >= 5_000_000 -> Decision.REVIEW   // ≥ ₹50,000
    else -> Decision.ALLOW
}

fun main() {
    val perCard = SlidingCounter(windowMs = 10 * 60_000L)
    val cardsPerDevice = DistinctCounter(windowMs = 60 * 60_000L)

    // A script on device d7 tries six cards, one every 30 seconds.
    val decisions = (1..6).map { i ->
        val now = i * 30_000L
        val card = "c$i"
        decide(
            Signals(
                attemptsPerCard10m = perCard.hit(card, now),
                cardsPerDevice1h = cardsPerDevice.hit("d7", card, now),
                score = 0.2,
                amountMinor = 9_900,
                deviceAttested = false,
            ),
        )
    }
    println(decisions)   // [CHALLENGE, CHALLENGE, CHALLENGE, CHALLENGE, BLOCK, BLOCK]

    // A genuine parent: attested device, long history, high amount, moderate score.
    println(decide(Signals(1, 1, 0.35, 2_400_000, deviceAttested = true)))   // ALLOW
    println(decide(Signals(1, 1, 0.35, 6_000_000, deviceAttested = true)))   // REVIEW
    println(cardsPerDevice.hit("d7", "c1", 2 * 60 * 60_000L))                 // 1
}
```

What happens internally:

* `SlidingCounter` keeps a deque of timestamps per key. Each `hit` evicts timestamps older than the window from the front and appends the new one; every timestamp is added and removed once, so the cost is O(1) amortized.
* `DistinctCounter` remembers when each card was last seen per device and drops entries older than the window, so it counts **distinct** cards — the key card-testing signal.
* Rules are ordered from most to least severe; the first match wins. A failed attestation alone leads to a challenge, not a block.
* Two hours later, the window has emptied, so the device's distinct-card count resets to 1.
* In production, counters live in a shared in-memory store keyed by card fingerprint, device and IP, so all scoring nodes see the same counts; time-bucketed counters bound memory for hot keys.

---

## 11. Dart Example

Computing precision, recall and false-positive rate at different thresholds:

```dart
class Metrics {
  Metrics(this.tp, this.fp, this.fn, this.tn);
  final int tp, fp, fn, tn;
  double get precision => tp + fp == 0 ? 0 : tp / (tp + fp);
  double get recall => tp + fn == 0 ? 0 : tp / (tp + fn);
  double get fpr => fp + tn == 0 ? 0 : fp / (fp + tn);
}

/// Flags every payment with score >= threshold and compares with labels (true = fraud).
Metrics evaluate(List<double> scores, List<bool> labels, double threshold) {
  var tp = 0, fp = 0, fn = 0, tn = 0;
  for (var i = 0; i < scores.length; i++) {
    final flagged = scores[i] >= threshold;
    if (flagged && labels[i]) tp++;
    if (flagged && !labels[i]) fp++;
    if (!flagged && labels[i]) fn++;
    if (!flagged && !labels[i]) tn++;
  }
  return Metrics(tp, fp, fn, tn);
}

String pct(double x) => '${(x * 100).toStringAsFixed(0)}%';

void main() {
  final scores = [0.95, 0.85, 0.70, 0.65, 0.55, 0.40, 0.35, 0.20, 0.10, 0.05];
  final labels = [true, true, false, true, false, false, true, false, false, false];

  for (final t in [0.3, 0.5, 0.8]) {
    final m = evaluate(scores, labels, t);
    print('t=$t precision=${pct(m.precision)} recall=${pct(m.recall)} fpr=${pct(m.fpr)}');
  }
  // t=0.3 precision=57% recall=100% fpr=50%
  // t=0.5 precision=60% recall=75% fpr=33%
  // t=0.8 precision=100% recall=50% fpr=0%
}
```

What happens internally:

* `evaluate` makes one pass over the scores — O(n) — counting the four cells of the confusion matrix.
* Lowering the threshold from 0.8 to 0.3 raises recall (all four frauds caught) but triples the flagged genuine payments, so precision drops and FPR rises: the trade-off in §7.
* The tiny dataset is 40% fraud to make the numbers visible. Real data might be 0.1% fraud, where precision at any useful recall is far lower — the base-rate problem.
* Production evaluation uses large, recent, label-matured datasets, and also weights by amount (fraud basis points) because a missed ₹50,000 fraud matters more than a missed ₹99 one.

---

## 12. Android Example

Binding a device to an account with a non-exportable Keystore key:

```kotlin
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.Signature
import java.security.spec.ECGenParameterSpec

/** A P-256 key pair created inside Android Keystore; the private key never leaves secure hardware. */
class DeviceBinding(private val alias: String = "eduverse_device_key") {
    private val keyStore: KeyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }

    /** Creates the key once and returns the public key to register with the server. */
    fun publicKeyBase64(): String {
        if (!keyStore.containsAlias(alias)) {
            val generator = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC, "AndroidKeyStore")
            generator.initialize(
                KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_SIGN)
                    .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1"))
                    .setDigests(KeyProperties.DIGEST_SHA256)
                    .build(),
            )
            generator.generateKeyPair()
        }
        val certificate = keyStore.getCertificate(alias) ?: error("device key missing")
        return Base64.encodeToString(certificate.publicKey.encoded, Base64.NO_WRAP)
    }

    /** Signs the server's one-time challenge so the server knows the request comes from this device. */
    fun sign(challenge: ByteArray): String {
        val entry = keyStore.getEntry(alias, null) as? KeyStore.PrivateKeyEntry ?: error("device key missing")
        val signature = Signature.getInstance("SHA256withECDSA").apply {
            initSign(entry.privateKey)
            update(challenge)
        }
        return Base64.encodeToString(signature.sign(), Base64.NO_WRAP)
    }
}
```

What happens internally:

* `KeyPairGenerator` with the `AndroidKeyStore` provider generates the key inside the Keystore — in a trusted execution environment or StrongBox secure element where available. The app only ever holds a handle; `privateKey.encoded` isn't available.
* At registration, the app sends the public key; the server stores it against the account and device.
* At payment time, the server sends a random challenge; the app signs it and the server verifies the signature with the stored public key. A script on another machine can't produce it, which turns "new device" into a precise signal.
* The key is deleted on uninstall or app data clear, so a reinstall looks like a new device — usually prompting a challenge, not a block.
* For stronger evidence, apps pair this with **Play Integrity API** verdicts (requested with a server nonce, verified on the server) and, where needed, Keystore key attestation, which lets the server check that the key really lives in secure hardware.

---

## 13. Flutter Example

Handling a server's step-up challenge decision:

```dart
import 'package:flutter/material.dart';

enum RiskDecision { allow, challenge, review, block }

class StepUpModel extends ChangeNotifier {
  StepUpModel(this.confirm, this.verifyOtp);
  final Future<RiskDecision> Function() confirm; // server returns its decision
  final Future<bool> Function(String otp) verifyOtp;

  RiskDecision? decision;
  bool busy = false;
  String? error;

  Future<void> pay() async {
    busy = true;
    notifyListeners();
    try {
      decision = await confirm();
    } on Exception {
      error = 'Could not reach the server. Try again.';
    }
    busy = false;
    notifyListeners();
  }

  Future<void> submitOtp(String otp) async {
    busy = true;
    error = null;
    notifyListeners();
    final ok = await verifyOtp(otp);
    if (ok) {
      decision = RiskDecision.allow;
    } else {
      error = 'That code didn\'t match.';
    }
    busy = false;
    notifyListeners();
  }
}

class StepUpView extends StatelessWidget {
  const StepUpView({super.key, required this.model});
  final StepUpModel model;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: model,
        builder: (context, _) => switch (model.decision) {
          null => FilledButton(onPressed: model.busy ? null : model.pay, child: const Text('Pay')),
          RiskDecision.allow => const Text('Payment submitted. Confirming…'),
          RiskDecision.challenge => Column(children: [
              const Text('For your security, enter the code we sent to your phone.'),
              TextField(
                keyboardType: TextInputType.number,
                autofillHints: const [AutofillHints.oneTimeCode],
                onSubmitted: model.submitOtp,
              ),
              if (model.error != null) Text(model.error!),
            ]),
          RiskDecision.review => const Text('We\'re checking this payment. You\'ll hear from us shortly.'),
          RiskDecision.block => const Text('We couldn\'t process this payment. Try another method or contact support.'),
        },
      );
}
```

What happens internally:

* The server decides; the app renders. `RiskDecision` comes from the server's response, and every branch of the `switch` expression must be handled, so a new decision type can't be silently ignored.
* `AutofillHints.oneTimeCode` lets the OS offer the code from an incoming SMS (Android) or Messages (iOS), reducing friction for genuine users.
* The block message doesn't reveal *why* — telling fraudsters which rule fired helps them evade it. Support tools see the reasons server-side.
* "Allow" still means "submitted", not "paid": the payment status comes from the server afterwards, as in [Payment Gateway §12](../payment-gateway/README.md#12-android-example).

---

## 14. iOS Example

Attesting the app with App Attest and signing later requests:

```swift
import CryptoKit
import DeviceCheck

enum AttestationError: Error { case unsupported }

/// Creates an App Attest key and asks Apple to attest it. The server verifies the attestation.
func attestDevice(serverChallenge: Data) async throws -> (keyId: String, attestation: Data) {
    let service = DCAppAttestService.shared
    guard service.isSupported else { throw AttestationError.unsupported }
    let keyId = try await service.generateKey()
    let clientDataHash = Data(SHA256.hash(data: serverChallenge))
    let attestation = try await service.attestKey(keyId, clientDataHash: clientDataHash)
    return (keyId, attestation)
}

/// Signs a request payload with the attested key. The server checks the assertion and its counter.
func signRequest(keyId: String, payload: Data) async throws -> Data {
    let clientDataHash = Data(SHA256.hash(data: payload))
    return try await DCAppAttestService.shared.generateAssertion(keyId, clientDataHash: clientDataHash)
}
```

What happens internally:

* `generateKey()` creates a key pair in the Secure Enclave and returns only an identifier; the app stores the identifier (for example in the Keychain).
* `attestKey` sends a hash of the server's challenge to Apple, which returns an attestation object the server validates against Apple's App Attest root certificate, checking the app's identity and the challenge. This happens once per key.
* For later sensitive requests (confirming a payment), `generateAssertion` signs a hash of the request; the server verifies it with the stored public key and checks that a counter increases, which detects replayed assertions.
* `isSupported` is false on some devices and the Simulator, so the app falls back to other signals, and the server treats "unsupported" as a risk feature rather than a reason to block.

---

## 15. React Native Example

An OTP challenge screen with a resend countdown and cleanup:

```tsx
import { useEffect, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';

export function OtpChallenge({ onSubmit, onResend, resendAfterSec = 30 }: {
  onSubmit: (code: string) => void;
  onResend: () => void;
  resendAfterSec?: number;
}) {
  const [code, setCode] = useState('');
  const [left, setLeft] = useState(resendAfterSec);

  useEffect(() => {
    if (left === 0) return;
    const id = setTimeout(() => setLeft((s) => s - 1), 1000);
    return () => clearTimeout(id); // cleared on every tick and on unmount
  }, [left]);

  return (
    <View>
      <Text>For your security, enter the code sent to your phone.</Text>
      <TextInput
        value={code}
        onChangeText={(t) => setCode(t.replace(/\D/g, '').slice(0, 6))}
        keyboardType="number-pad"
        textContentType="oneTimeCode"
        autoComplete="sms-otp"
        onSubmitEditing={() => onSubmit(code)}
      />
      <Pressable
        disabled={left > 0}
        onPress={() => {
          onResend();
          setLeft(resendAfterSec);
        }}
      >
        <Text>{left > 0 ? `Resend in ${left}s` : 'Resend code'}</Text>
      </Pressable>
    </View>
  );
}
```

What happens internally:

* Each effect run schedules one `setTimeout`; its cleanup clears it, both before the next tick and when the screen unmounts, so no timer outlives the component.
* `textContentType="oneTimeCode"` (iOS) and `autoComplete="sms-otp"` (Android) let the OS fill the code from an incoming message.
* The resend countdown is also a rate limit on the client; the server enforces its own limit on OTP sends per account and device, since a client limit is trivially bypassed.
* The code is a short string in the JS heap and is sent to the server for verification; the app never decides whether it's correct.

---

## 16. FinTech Example

### PayFlow's Risk Engine

| Component | Responsibility |
| --------- | -------------- |
| Stream processor | Updates velocity counters and online features from every event |
| Online feature store | Millisecond reads of features keyed by card fingerprint, device, account, IP |
| Rules engine | Hard limits, merchant-specific rules, emergency rules deployable in minutes |
| Model service | Gradient-boosted trees (and other models) with strict latency budgets |
| Decision service | Combines rules and score into allow / challenge / review / block, with reasons |
| Case management | Review queues for analysts, with SLAs |
| Label pipeline | Chargebacks, fraud reports, analyst decisions → training data after maturity |
| Experimentation | Shadow scoring of new models; holdouts for unbiased labels |

### Merchant Risk

PayFlow also assesses **merchants**: identity and business verification at onboarding, expected volumes and categories, and monitoring for **transaction laundering** (a merchant processing payments for an undisclosed business), sudden volume spikes and chargeback ratios approaching network thresholds.

### Merchant Controls

Merchants get a risk dashboard with decisions and reasons, configurable rules (block lists, amount limits, force 3DS for new customers), and dispute evidence tools ([Cards §4](../cards/README.md#4-internal-working)).

---

## 17. EdTech Example

| EduVerse risk | Design |
| ------------- | ------ |
| Card testing on cheap practice tests | Distinct-cards-per-device limits; force 3DS for new devices; rate-limit card entry |
| Free-trial abuse | Card fingerprint reuse across trial accounts; one trial per instrument |
| Referral bonus farming | Device and instrument graph links between referrer and referees |
| Account takeover to use saved cards | Re-authenticate before paying with a saved card on a new device |
| Parent scam calls ("pay fees to this UPI ID") | Fees only payable to EduVerse's verified payee; in-app warnings |
| Friendly fraud ("I didn't buy this course") | Evidence: login history, device binding, course access logs |

---

## 18. AI Example

* **Gradient-boosted trees and neural networks** score attempts from hundreds of features; graph neural networks or graph features find rings of linked accounts and devices.
* **Sequence models** look at the order of user actions in a session (opening checkout, pasting a card, retrying quickly), which differs between people and scripts.
* **LLM-assisted investigation** summarizes cases for analysts — linked accounts, decision reasons, timelines — but the final decision and any customer communication stay with humans and policy.
* **Adversarial adaptation.** Fraudsters probe models; teams retrain frequently, monitor feature drift and keep rules for rapid response.
* **Agent-initiated payments.** When AI agents pay on users' behalf, risk systems must check that the purchase matches an explicit user approval, watch for prompt-injection patterns (an agent suddenly paying an unknown payee), and apply limits per agent session.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing fraud prevention for a large merchant network, you would use signals from across merchants to score each payment and expose rules merchants can customize. |
| **Adyen** | If designing risk for global commerce, you would combine shared risk models with per-merchant rules and step-up authentication through 3DS. |
| **Razorpay** | If designing risk for Indian merchants, you would focus on card testing on low-value checkouts and UPI scam patterns. |
| **PhonePe** | If designing a UPI app, you would show verified payee names and scam warnings for risky first-time payments. |
| **Paytm** | If designing a wallet and payments app, you would link devices, accounts and instruments in a graph to find abuse rings. |
| **Physics Wallah** | If designing checkout for a large learner base, you would limit trial and coupon abuse by instrument and device fingerprints. |

---

## 20. Architecture Insight

A Staff Engineer frames fraud detection as **minimizing total cost under adversarial pressure**, not maximizing a model metric.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Action | Block — stops fraud, loses good customers | Challenge — keeps most good customers, some drop-off |
| Threshold | Low — high recall, many false positives | High — few false positives, more fraud |
| Signals | More — better accuracy | Fewer — better privacy, less policy risk |
| Speed | Rules — instant, brittle | Models — nuanced, need data and latency budget |
| Learning | No holdout — no fraud allowed through | Holdout — unbiased labels, small measured loss |

How experienced teams apply this:

* **Defence in depth**, with each layer independent.
* **Challenge the grey zone**; block only the clearly bad.
* **Velocity first**: the cheapest, strongest signals.
* **Point-in-time features**, shared code for training and serving.
* **Holdouts and label maturity** built into the learning loop.
* **Reasons and versions** on every decision.
* **False declines measured** as carefully as fraud.

Experienced engineers ask:

> "For every 100 payments we decline or challenge, how many were genuine customers — and do we even know?"

---

## 21. Design Decision Lab

**Scenario:** After a card-testing incident, EduVerse asks PayFlow to block every card payment with a risk score above 0.4. Analysis shows that band contains most of the fraud, but also about 3% of all genuine payments — many of them parents paying from new devices.

**Should the team:**

* **Option A** — Block all payments above the threshold?
* **Option B** — Block only the highest-risk payments (and clear card-testing patterns), and step up the grey zone with 3-D Secure or OTP, keeping a small holdout for learning?

<!-- diagram: diagrams/13-block-vs-challenge.mmd -->
```mermaid
flowchart TB
    Start["EduVerse card payments<br/>score in the grey zone"] --> A
    Start --> B
    subgraph A["Option A — block everything<br/>above a score"]
        A1["simple, stops fraud"] --> A2["good parents declined ·<br/>lost sales · no learning"]
    end
    subgraph B["Option B — step up grey zone,<br/>block only the top"]
        B1["3DS / OTP for medium risk"] --> B2["fraudsters fail challenge ·<br/>good users pass"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A stops the fraud in that band — and declines 3% of genuine payments outright. Because fraud is rare, the declined genuine payments vastly outnumber the frauds stopped (the base-rate problem), and most of those customers won't try again. Blocking also produces no labels, so EduVerse never learns whether the threshold was right.

Option B uses the challenge as a filter that's cheap for genuine customers and expensive for fraudsters: a parent approves 3DS in seconds, while someone holding only a stolen card number can't. Velocity rules still block card testing outright, and the very highest scores are blocked. A small holdout keeps the learning loop honest. The cost is some challenge drop-off, which teams measure and minimize with good 3DS UX.

Production systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| Android Play Integrity API and Keystore documentation | Device integrity and binding |
| Apple App Attest (DeviceCheck) documentation | App and device attestation on iOS |
| [Cards](../cards/README.md) | 3-D Secure, chargebacks and tokenization |

---

## Chapter Summary

* Payment fraud includes stolen credentials, account takeover, card testing, friendly fraud, scams and merchant fraud; each leaves different signals.
* Defence in depth combines device integrity, authentication, velocity rules, ML scoring, manual review and dispute feedback.
* Decisions are allow, challenge, review or block; challenging the grey zone protects revenue while stopping most fraud.
* Velocity counters over sliding windows are cheap, powerful signals, especially against card testing.
* Real-time scoring must fit tens of milliseconds, with rules as a fallback; features must be point-in-time correct and consistent between training and serving.
* Labels are delayed and biased by blocking; random holdouts provide unbiased learning.
* Accuracy is meaningless at low fraud rates; use precision, recall, FPR, basis points and cost — and remember the base-rate problem.
* Device binding (Android Keystore, Play Integrity) and App Attest are strong risk signals, not hard gates.

**Next chapters:** [Payment SDK](../payment-sdk/README.md) · [Merchant Integration](../merchant-integration/README.md) · [Cards](../cards/README.md)

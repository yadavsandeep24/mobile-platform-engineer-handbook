# Merchant Integration

> **Volume 5 – FinTech**
>
> *"Integrating payments isn't adding a button. It's adding a small distributed system that must agree with someone else's ledger every day."*

---

## 1. Introduction

EduVerse has chosen PayFlow. The mobile team drops PayFlow's SDK into the app, a backend engineer adds an endpoint that creates orders, and within a week students can pay. Launch day goes well.

Then the questions start. A parent says they paid but the course is still locked — the webhook never arrived because a firewall rule changed. A support agent refunds a student twice by clicking the button again. Finance asks why yesterday's bank credit is ₹4,000 less than the sum of course sales. A security review finds the PayFlow secret key in a configuration file committed to the repository three years ago. And a webhook that arrived out of order marked a refunded order as paid again.

None of these are PayFlow bugs. They're **merchant integration** problems — the part of the payment system the merchant builds and owns: creating orders, keeping keys safe, receiving and verifying webhooks, fulfilling exactly once, handling refunds, reconciling settlements, testing, and launching.

The other chapters in this volume looked at payments from PayFlow's side — the [gateway](../payment-gateway/README.md), [routing](../payment-routing/README.md), [fraud](../fraud-detection/README.md), the [SDK](../payment-sdk/README.md). Volume 8's [Payment System](../../08-system-design/payment-system/README.md#4-internal-working) covered webhooks and reconciliation conceptually. This chapter takes the merchant's seat: what EduVerse must build around PayFlow, on the backend and in its apps, so that every student who pays gets their course and every rupee is accounted for.

<!-- diagram: diagrams/01-merchant-architecture.mmd -->
```mermaid
flowchart TB
    APP["EduVerse app<br/>PayFlow SDK"] --> OS["order service<br/>prices · coupons · orders"]
    OS --> PS["payment module<br/>calls PayFlow · secret key"]
    PS --> PF["PayFlow"]
    PF --> WH["webhook receiver"]
    WH --> FU["fulfilment<br/>unlock course · receipts"]
    PF --> REC["reconciliation job<br/>settlement reports"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Design a merchant's payment architecture: order service, payment module, webhook receiver, fulfilment, status sync and reconciliation.
* Move from sandbox to live keys, and store and rotate secret keys safely.
* Model merchant orders with states that include fulfilment and refunds.
* Verify webhooks correctly: HMAC over the raw body, constant-time comparison, timestamp tolerance, deduplication.
* Treat webhooks as notifications and re-fetch state, so ordering doesn't matter.
* Fulfil exactly once, catch missed webhooks, and run refunds safely from support tools.
* Reconcile bank payouts with settlement reports and orders.
* Handle payment-return deep links on Android, iOS, Flutter and React Native.

---

## 2. Why Is Merchant Integration Hard?

### The Merchant Owns Half the System

A payment provider guarantees what happens inside its platform. Everything on the merchant's side — what price was charged, whether the course was unlocked, whether a refund was issued once, whether the books match the bank — is the merchant's responsibility. Payment providers publish integration guides precisely because so many problems happen here.

### Two Ledgers Must Agree

EduVerse has its own record of orders and revenue; PayFlow has its record of payments, refunds, fees and payouts; EduVerse's bank has a record of credits. These are separate systems connected by APIs, webhooks and files. They drift apart whenever a message is lost, duplicated, delayed or processed twice — and reconciliation is how the merchant finds out.

### Early Integrations Were Fragile

Older integrations often redirected customers to a payment page and fulfilled orders when the customer's browser came back with "status=success" in the URL. Anyone could type that URL. Modern integrations moved the source of truth to **server-to-server** messages: signed webhooks and authenticated API calls.

### What Modern Providers Expect from Merchants

| Responsibility | Why it's the merchant's |
| -------------- | ----------------------- |
| Prices and order amounts | Only the merchant knows its catalogue and coupons |
| Secret key custody | It lives on the merchant's servers |
| Webhook endpoint | It's the merchant's URL and code |
| Fulfilment | Only the merchant can unlock a course |
| Customer support and refunds | The merchant decides refund policy |
| Reconciliation of its own books | Its accounting is its own |

---

## 3. Problem Statement

> **How does a merchant connect its app, backend and accounting to a payment provider so that every paid order is fulfilled exactly once, every refund is issued exactly once, keys stay secret, and its records reconcile with the provider and the bank every day?**

### EduVerse

EduVerse sells courses, subscriptions and school-fee plans through Android, iOS and web apps. Its backend team is small, its support team issues refunds daily, and its finance team closes the books monthly.

### PayFlow

PayFlow wants EduVerse to integrate correctly the first time: a sandbox that simulates every outcome, clear webhook semantics, reconciliation reports, and a go-live review.

### Engineering Challenge

| Application | Integration need | Hardest part |
| ----------- | ---------------- | ------------ |
| Messaging App | In-chat payments | Mapping payments to conversations and users |
| Video Streaming | Subscription billing | Renewals, failed payments, access control |
| FinTech App | Marketplace payouts | Splitting money between sellers |
| EdTech App | Courses and fees | Parents paying, refunds, exam deadlines |
| AI Assistant | Agent-initiated purchases | Linking each payment to an explicit user approval |

Engineers must decide:

* Where does each piece of truth live — price, payment status, fulfilment status?
* How does the backend learn about payments, and what if it doesn't?
* How are refunds authorized and deduplicated?
* How does finance know the money is all there?

---

## 4. Internal Working

### The Merchant's Components

| Component | Responsibility |
| --------- | -------------- |
| **Order service** | Prices, coupons, taxes; creates merchant orders |
| **Payment module** | The only code holding the PayFlow secret key; creates PayFlow orders, refunds, reads status |
| **Webhook receiver** | Verifies and stores PayFlow events, acknowledges quickly |
| **Event processor** | Re-fetches state, applies transitions, triggers fulfilment |
| **Fulfilment** | Unlocks courses, sends receipts, idempotently |
| **Status sync job** | Catches orders whose events never arrived |
| **Refund service** | Permissioned, idempotent refunds for support tools |
| **Reconciliation job** | Matches payouts, settlement reports and orders |

Keeping the secret key in **one module** limits who can move money and makes rotation simple.

### Onboarding and Environments

<!-- diagram: diagrams/02-onboarding.mmd -->
```mermaid
flowchart TB
    S["sign up"] --> SB["sandbox keys<br/>test cards · simulated UPI"]
    SB --> KYC["business verification<br/>documents · bank account"]
    KYC --> REV["integration review<br/>go-live checklist"]
    REV --> LIVE["live keys issued"]
    LIVE --> MON["monitoring from day one"]
```

Payment providers give every merchant a **sandbox** (test mode) with separate keys, test card numbers and simulated outcomes for UPI, 3DS and declines. Live keys come after business verification (often called KYC — know your customer — for merchants), which payment regulations require. Merchants keep sandbox and live completely separate: different keys, different webhook endpoints or secrets, different databases.

### Key Management

<!-- diagram: diagrams/03-key-rotation.mmd -->
```mermaid
flowchart TB
    K1["key A active"] --> GEN["create key B"]
    GEN --> DEP["deploy B to secrets manager<br/>services pick it up"]
    DEP --> VER["verify traffic uses B"]
    VER --> REVOKE["revoke key A"]
```

* **Where:** a secrets manager or the platform's secret store, injected at runtime — never in source code, mobile apps, logs or tickets.
* **Who:** only the payment module's service identity can read it.
* **Scope:** use restricted keys where the provider offers them (for example a key that can read payments but not refund), and IP allow-lists if available.
* **Rotation:** periodically and immediately after any suspected leak, with an overlap period where both keys work so services can switch without downtime.
* **Webhook secrets** are separate from API keys and rotated the same way.

### Merchant Order States

<!-- diagram: diagrams/04-order-states.mmd -->
```mermaid
flowchart TB
    CR["created"] --> AP["awaiting payment"]
    AP --> PA["paid"]
    AP --> EX["expired · abandoned"]
    PA --> FU["fulfilled<br/>course unlocked"]
    FU --> RF["refunded<br/>access revoked"]
    PA --> RF
```

EduVerse's order isn't PayFlow's order. It mirrors payment state (awaiting payment, paid, refunded) and adds what only EduVerse knows: whether the course was unlocked. Transitions are forward-only and conditional (`WHERE status = 'PAID'`), as in every payment state machine ([Idempotency §4](../idempotency/README.md#4-internal-working)).

The merchant order stores PayFlow's order ID, and PayFlow's order stores EduVerse's reference (`merchant_reference`), so either side can be looked up from the other.

### End-to-End Checkout

<!-- diagram: diagrams/05-checkout-flow.mmd -->
```mermaid
sequenceDiagram
    participant A as App
    participant M as EduVerse backend
    participant P as PayFlow
    A->>M: start checkout(course 42)
    M->>P: create order (secret key)
    P-->>M: order id + client token
    M-->>A: order id + client token
    A->>P: SDK confirms payment
    P->>M: webhook order.paid
    A->>M: get order status
    M-->>A: paid · course unlocked
```

The app talks to EduVerse's backend for anything about *orders* and to PayFlow's SDK only for the *payment step*. When the SDK finishes, the app asks EduVerse's backend — not PayFlow — whether the course is unlocked, because fulfilment is EduVerse's state ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working), [Payment SDK §4](../payment-sdk/README.md#4-internal-working)).

### Verifying Webhooks

<!-- diagram: diagrams/06-webhook-verify.mmd -->
```mermaid
flowchart TB
    R["POST /webhooks/payflow<br/>raw body + headers"] --> SIG{"HMAC over<br/>timestamp.body matches?"}
    SIG -->|"no"| X["401 · log · alert if frequent"]
    SIG -->|"yes"| TS{"timestamp within<br/>5 minutes?"}
    TS -->|"no"| X2["reject · possible replay"]
    TS -->|"yes"| DD{"event id seen?"}
    DD -->|"yes"| OK["200 · nothing to do"]
    DD -->|"no"| Q["store event · enqueue · 200"]
```

PayFlow signs each webhook with an **HMAC** (a keyed hash, here HMAC-SHA256) over the timestamp and the raw request body, using a secret shared with EduVerse. The receiver:

1. Reads the **raw bytes** of the body — before any JSON parsing, because re-serializing can change whitespace or key order and break the signature.
2. Recomputes the HMAC and compares it with the header using a **constant-time comparison**, so response timing doesn't leak how many characters matched.
3. Rejects timestamps outside a tolerance (for example 5 minutes), so a captured webhook can't be replayed later.
4. Deduplicates by event ID ([Idempotency §4](../idempotency/README.md#4-internal-working)).
5. Stores the event and returns `200` quickly; heavy work happens asynchronously. Slow handlers cause provider timeouts and redeliveries.

> **Note:** The exact header names and signed-payload format differ between providers. Follow your provider's documentation and use its official library for verification when one exists.

### Events Are Notifications

<!-- diagram: diagrams/07-refetch.mmd -->
```mermaid
flowchart TB
    E1["event 2: refund.processed<br/>arrives first"] --> F["fetch order from PayFlow API"]
    E2["event 1: order.paid<br/>arrives late"] --> F
    F --> S["current truth:<br/>paid, partially refunded"]
    S --> APPLY["apply forward-only<br/>transitions locally"]
```

Webhooks are delivered at least once and not necessarily in order. If EduVerse applies each payload's state directly, a late `order.paid` arriving after `refund.processed` could move a refunded order back to "paid". A robust pattern is to treat each event as a **notification**: verify it, then fetch the order's current state from PayFlow's API and apply forward-only transitions to reach it. The event tells EduVerse *when* to look; the API tells it *what is true*.

### Status Sync for Missed Webhooks

<!-- diagram: diagrams/08-status-sync.mmd -->
```mermaid
flowchart TB
    J["every few minutes"] --> Q["find orders awaiting payment<br/>older than 10 minutes"]
    Q --> API["GET order from PayFlow"]
    API --> P{"PayFlow status"}
    P -->|"paid"| FU["mark paid · fulfil"]
    P -->|"pending"| W["check again later"]
    P -->|"expired / failed"| EX["mark expired"]
```

Webhooks can be delayed or lost — a misconfigured firewall, an expired TLS certificate on the merchant's endpoint, an outage longer than the provider's retry window. A **status sync job** periodically checks orders that have waited too long and asks PayFlow directly. It's the safety net that turns "parent paid, course locked for two days" into "course unlocked within minutes".

### Idempotent Fulfilment

<!-- diagram: diagrams/09-fulfilment.mmd -->
```mermaid
flowchart TB
    T1["webhook"] --> F{"UPDATE orders SET status = FULFILLED<br/>WHERE id = 7781 AND status = PAID"}
    T2["status sync job"] --> F
    T3["support retry"] --> F
    F -->|"1 row"| DO["grant access · send receipt"]
    F -->|"0 rows"| SKIP["already done · skip"]
```

Fulfilment can be triggered by the webhook, the status sync job or a support agent. A conditional update makes exactly one trigger win; the others see zero rows and do nothing. Side effects that can't be rolled back (emails, SMS) are sent after the state change commits, ideally through an outbox, with their own deduplication.

### Refunds from Support Tools

<!-- diagram: diagrams/10-refund-tool.mmd -->
```mermaid
flowchart TB
    AG["support agent<br/>clicks Refund ₹500"] --> PERM{"has refund<br/>permission and limit?"}
    PERM -->|"no"| ESC["needs approval"]
    PERM -->|"yes"| KEY["create refund record<br/>+ idempotency key"]
    KEY --> PF["POST /refunds to PayFlow"]
    PF --> WH["refund.processed webhook<br/>revoke access if full refund"]
```

Refunds move money out, so they get the strictest controls:

* Only the backend calls PayFlow's refund API; support tools call EduVerse's backend.
* Agents have permissions and limits; large refunds need approval.
* Each refund request creates a refund record with an **idempotency key** first, so double clicks and retries can't refund twice ([Idempotency §6](../idempotency/README.md#6-step-by-step-execution)).
* EduVerse checks its own refundable amount (captured minus prior refunds) before calling PayFlow, and PayFlow checks again.
* Access changes (revoking a course after a full refund) happen when the refund is confirmed.

### Settlement Reconciliation

<!-- diagram: diagrams/11-settlement.mmd -->
```mermaid
flowchart TB
    BANK["bank credit ₹7,879.00<br/>payout po_15"] --> M1{"equals report<br/>net total?"}
    REP["settlement report po_15<br/>gross − fees − refunds"] --> M1
    REP --> M2["match each line to<br/>an EduVerse order"]
    M2 --> OK["matched"]
    M2 --> EXC["exceptions: unknown order,<br/>amount mismatch, missing"]
```

PayFlow pays EduVerse in **payouts** (settlements): one bank credit covering many payments, minus fees and refunds. PayFlow provides a **settlement report** per payout listing every line. EduVerse reconciles at two levels:

1. **Payout ↔ bank:** the report's net total equals the bank credit.
2. **Report lines ↔ orders:** each payment line matches an EduVerse order and amount; each refund line matches a refund record.

Exceptions — a line for an unknown order, an amount mismatch, a paid order missing from every report — go to a queue for finance and engineering. This is the merchant-side mirror of the reconciliation PayFlow runs against banks ([Payment System §4](../../08-system-design/payment-system/README.md#4-internal-working)).

### Testing the Integration

<!-- diagram: diagrams/12-testing.mmd -->
```mermaid
flowchart TB
    U["unit tests<br/>signature, state transitions"] --> C["contract tests<br/>API and webhook shapes"]
    C --> SB["sandbox end-to-end<br/>test cards, UPI outcomes"]
    SB --> CH["failure drills<br/>duplicate, late, missing webhooks"]
    CH --> LV["small live payment<br/>before launch"]
```

Use the sandbox to exercise every outcome: approvals, declines, 3DS challenges, UPI pending and failure, refunds, and webhook redeliveries. Deliberately send duplicate, out-of-order and missing webhooks (providers often offer a "resend event" tool; tunnels expose local endpoints for testing). Before launch, make a small real payment and refund in live mode.

---

## 5. Integration Data Representation

### EduVerse's Tables

| Table | Key columns |
| ----- | ----------- |
| `orders` | `id`, `student_id`, `course_id`, `amount_minor`, `currency`, `status`, `payflow_order_id`, `created_at` |
| `payment_events` | `event_id` (unique), `type`, `received_at`, `processed_at` |
| `refunds` | `id`, `order_id`, `amount_minor`, `idempotency_key` (unique), `status`, `requested_by` |
| `payouts` | `payout_id`, `bank_amount_minor`, `report_net_minor`, `status` |
| `recon_exceptions` | `payout_id`, `line_ref`, `kind`, `resolved_by` |

### A Webhook Request

```
POST /webhooks/payflow
PayFlow-Timestamp: 1796000000
PayFlow-Signature: v1=5f3a…   (HMAC-SHA256 of "1796000000.<raw body>")

{"id":"evt_77","type":"order.paid","data":{"order":"ord_7781","merchant_reference":"edu_9921"}}
```

The header names are illustrative — each provider defines its own.

### A Settlement Report

| Line | Type | Order | Gross | Fee | Net |
| ---- | ---- | ----- | ----: | --: | --: |
| 1 | payment | ord_7781 | 125,000 | 2,500 | 122,500 |
| 2 | payment | ord_7790 | 250,000 | 5,000 | 245,000 |
| 3 | payment | ord_7802 | 480,000 | 9,600 | 470,400 |
| 4 | refund | ord_7700 | −50,000 | 0 | −50,000 |
| | | **Total** | 805,000 | 17,100 | **787,900** |

All amounts in paise. The net total, 787,900 paise (₹7,879.00), must equal the bank credit for this payout.

### On Devices

Mobile apps store nothing payment-sensitive. They hold the EduVerse order ID while checkout is open, and they handle **payment-return links** (`https://eduverse.app/payments/return?order=edu_9921`) that bring the user back after a payment page or link — links that carry only an order reference, never a trusted status.

---

## 6. Step-by-Step Execution

A parent buys a ₹1,250 course on Android; the webhook is lost, then a duplicate arrives later.

**Step 1 — order.** The app calls `POST /checkout {course: 42}`. The order service prices the course (₹1,250), creates EduVerse order `edu_9921` in **created**, and the payment module creates PayFlow order `ord_7781` with `merchant_reference = edu_9921`. Status: **awaiting payment**.

**Step 2 — payment.** The app presents PayFlow's SDK with `ord_7781`'s client token. The parent pays by UPI; the SDK reports "completed".

**Step 3 — webhook lost.** PayFlow sends `order.paid` (`evt_77`), but EduVerse's load balancer is misconfigured after a deploy and returns `502`. PayFlow will retry with backoff.

**Step 4 — app asks.** The app calls `GET /orders/edu_9921`. EduVerse still says awaiting payment, so the app shows "Confirming your payment…".

**Step 5 — status sync.** Ten minutes later, EduVerse's sync job finds `edu_9921` waiting and calls PayFlow's `GET /orders/ord_7781`: **paid**. It applies `AWAITING_PAYMENT → PAID`, then the conditional `PAID → FULFILLED`, granting access and queueing a receipt. The app's next poll shows the course unlocked.

**Step 6 — duplicate webhook.** The load balancer is fixed. PayFlow's retry delivers `evt_77`. The receiver verifies the signature and timestamp, inserts `evt_77` into `payment_events`, returns `200`, and enqueues it. The processor re-fetches `ord_7781` (paid), tries `AWAITING_PAYMENT → PAID` (0 rows: already past it) and `PAID → FULFILLED` (0 rows). Nothing happens twice.

**Step 7 — refund.** Two weeks later, the parent asks for a refund. A support agent clicks **Refund ₹1,250**; the refund service checks permission and refundable amount, creates refund `rf_31` with key `K-R31`, and calls PayFlow. The agent double-clicks; the second request reuses `K-R31` and PayFlow replays the first result. On `refund.processed`, EduVerse re-fetches, marks the order **refunded** and revokes access.

**Step 8 — reconciliation.** The day's payout arrives. The reconciliation job compares the bank credit with the settlement report's net total, matches `ord_7781`'s payment line to `edu_9921`, and later matches the refund line to `rf_31`. No exceptions.

**Step 9 — monitoring.** EduVerse's dashboard shows a spike in orders resolved by the sync job (instead of webhooks) during the misconfiguration — and an alert had fired on webhook delivery failures, which is how the team found the load balancer issue within the hour.

---

## 7. Correctness and Complexity

### Invariants EduVerse Maintains

| Invariant | Enforced by |
| --------- | ----------- |
| One fulfilment per order | Conditional update `PAID → FULFILLED` |
| One processing per webhook event | Unique `event_id` |
| One refund per refund intent | Unique idempotency key |
| Refunds ≤ amount paid | Check against prior refunds, with a row lock |
| No order stuck awaiting payment for long | Status sync job + alert |
| Payout = report net = Σ matched lines | Daily reconciliation |

### Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Signature verification | O(b) | HMAC reads every byte of a *b*-byte body |
| Event dedupe | O(log n) | Unique index over *n* stored events |
| Re-fetch per event | O(1) API call | One round trip to the provider |
| Status sync batch | O(k) | Check *k* stuck orders |
| Reconciliation | O(m + o) | Hash orders by reference (*o*), then scan *m* report lines |

Reconciliation is linear because lines are matched by a hash map from reference to order, not by comparing every line with every order (which would be O(m · o)).

### Webhook Timing

If PayFlow retries webhooks over several hours and EduVerse's sync job runs every 5 minutes for orders older than 10 minutes, the worst-case delay before fulfilment when webhooks fail is about 15 minutes rather than hours — illustrative numbers, but the structure is the point: **two independent paths** to the truth.

---

## 8. Settlement Arithmetic and Cost

### The Payout

From the report in §5:

```
gross payments   = 125,000 + 250,000 + 480,000           = 855,000
fees             = 2,500 + 5,000 + 9,600                 =  17,100
refunds          = 50,000
net payout       = 855,000 − 17,100 − 50,000             = 787,900 paise (₹7,879.00)
```

Finance books gross revenue, fee expense and refunds separately — never just the net — so the income statement shows what students paid and what payments cost.

### Why Payouts Don't Match Daily Sales

* **Settlement timing:** payments settle a day or more later, so today's credit covers earlier days' payments.
* **Fees and taxes on fees** are deducted before payout.
* **Refunds and chargebacks** reduce the payout, sometimes for payments from weeks ago.
* **Reserves or holds**, where the provider's contract keeps a share back.

Each is a line in the report; reconciliation makes them visible instead of mysterious.

### Cost of Getting It Wrong

| Failure | Cost |
| ------- | ---- |
| Lost webhook, no sync job | Paying customers without access; support load; refunds |
| No refund idempotency | Money refunded twice, often unrecoverable |
| Unverified webhooks | Attackers unlock courses for free |
| No reconciliation | Errors discovered at audit time, months later |

---

## 9. Advantages and Risks

**Advantages of a well-built merchant integration:**

* Every paid order is fulfilled, even when webhooks fail.
* Refunds are controlled and never duplicated.
* Out-of-order and duplicate events are harmless.
* Finance can explain every payout line.
* Keys can be rotated without downtime.

**Risks:**

* **Fulfilling on client signals** — "success" in an app callback or return URL.
* **Secret keys in code or apps** — leaked keys can move money.
* **Parsing before verifying** — signature checks on re-serialized JSON fail or get skipped.
* **Applying payloads in arrival order** — refunded orders become "paid" again.
* **No status sync** — lost webhooks mean locked-out customers.
* **Refund buttons without keys or limits** — double refunds and insider risk.
* **Booking only net payouts** — revenue and fees misstated.
* **Mixing sandbox and live** — test events in production data or vice versa.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Verifying a webhook signature on the merchant backend:

```kotlin
import java.security.MessageDigest
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec
import kotlin.math.abs

/** HMAC-SHA256 of [message] with [secret], as lowercase hex. */
fun hmacHex(secret: String, message: String): String {
    val mac = Mac.getInstance("HmacSHA256")
    mac.init(SecretKeySpec(secret.toByteArray(), "HmacSHA256"))
    return mac.doFinal(message.toByteArray()).joinToString("") { "%02x".format(it) }
}

enum class Verdict { OK, BAD_SIGNATURE, STALE }

/** Verifies a webhook over its raw body. Signature first, then freshness. */
fun verifyWebhook(
    secret: String,
    rawBody: String,
    timestampSec: Long,
    signatureHex: String,
    nowSec: Long,
    toleranceSec: Long = 300,
): Verdict {
    val expected = hmacHex(secret, "$timestampSec.$rawBody")
    if (!MessageDigest.isEqual(expected.toByteArray(), signatureHex.toByteArray())) return Verdict.BAD_SIGNATURE
    if (abs(nowSec - timestampSec) > toleranceSec) return Verdict.STALE
    return Verdict.OK
}

fun main() {
    val secret = "whsec_test_123"
    val body = """{"id":"evt_77","type":"order.paid","data":{"order":"ord_7781"}}"""
    val ts = 1_796_000_000L
    val sig = hmacHex(secret, "$ts.$body")

    println(sig.take(16))                                                         // b61a653a94188fca
    println(verifyWebhook(secret, body, ts, sig, nowSec = ts + 30))               // OK
    println(verifyWebhook(secret, body.replace("7781", "7782"), ts, sig, ts + 30)) // BAD_SIGNATURE
    println(verifyWebhook(secret, body, ts, sig, nowSec = ts + 600))              // STALE
    println(verifyWebhook("whsec_wrong", body, ts, sig, ts + 30))                 // BAD_SIGNATURE
}
```

What happens internally:

* `Mac.getInstance("HmacSHA256")` computes a keyed hash: without the secret, nobody can produce a matching signature for a modified body.
* The signed message includes the timestamp, so an attacker can't take an old signed body and attach a fresh timestamp.
* `MessageDigest.isEqual` compares in time that doesn't depend on where the first difference is (since Java 6u17 it's constant-time for equal-length inputs), avoiding timing leaks that `==` on strings could create.
* Changing one character of the body (`7781` → `7782`) changes the HMAC completely, so tampering is detected.
* In a real web framework, the handler must read the **raw request bytes** for verification before any JSON parsing; the parsed object is used only after verification succeeds.

---

## 11. Dart Example

Reconciling a payout with its settlement report and EduVerse's orders:

```dart
class Line {
  const Line(this.type, this.order, this.grossMinor, this.feeMinor);
  final String type; // 'payment' | 'refund'
  final String order;
  final int grossMinor; // negative for refunds
  final int feeMinor;
  int get netMinor => grossMinor - feeMinor;
}

void main() {
  const report = [
    Line('payment', 'ord_7781', 125000, 2500),
    Line('payment', 'ord_7790', 250000, 5000),
    Line('payment', 'ord_7802', 480000, 9600),
    Line('refund', 'ord_7700', -50000, 0),
  ];
  const bankCreditMinor = 787900;

  // EduVerse's records: PayFlow order id → amount EduVerse expects for paid orders.
  const paidOrders = {'ord_7781': 125000, 'ord_7790': 250000, 'ord_7802': 470000, 'ord_7811': 99900};
  const refunds = {'ord_7700': 50000};

  final net = report.fold<int>(0, (sum, l) => sum + l.netMinor);
  print('report net $net, bank $bankCreditMinor, match ${net == bankCreditMinor}');
  // report net 787900, bank 787900, match true

  final seen = <String>{};
  for (final l in report) {
    seen.add(l.order);
    final expected = l.type == 'payment' ? paidOrders[l.order] : refunds[l.order];
    final actual = l.grossMinor.abs();
    if (expected == null) {
      print('EXCEPTION unknown ${l.type} ${l.order}');
    } else if (expected != actual) {
      print('EXCEPTION amount ${l.order}: ours $expected, report $actual');
    }
  }
  final missing = paidOrders.keys.where((o) => !seen.contains(o)).toList();
  print('paid but not yet settled: $missing');
  // EXCEPTION amount ord_7802: ours 470000, report 480000
  // paid but not yet settled: [ord_7811]
}
```

What happens internally:

* All amounts are integer paise; `fold` sums net amounts exactly, so the comparison with the bank credit is exact.
* Lookups in `paidOrders` and `refunds` are hash-map lookups, making the whole reconciliation O(lines + orders).
* `ord_7802` shows an **amount mismatch**: EduVerse expected ₹4,700 but PayFlow captured ₹4,800 — perhaps a coupon applied in the app but not on the server. That's exactly what reconciliation is for.
* `ord_7811` is paid but not in this payout. That's usually just timing — it should appear in the next one — so it's tracked and only escalated if it stays missing.

---

## 12. Android Example

Handling a payment-return App Link without trusting its contents:

```kotlin
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity

/*
 * AndroidManifest.xml (verified App Link):
 * <activity android:name=".PaymentReturnActivity" android:exported="true" android:launchMode="singleTop">
 *   <intent-filter android:autoVerify="true">
 *     <action android:name="android.intent.action.VIEW" />
 *     <category android:name="android.intent.category.DEFAULT" />
 *     <category android:name="android.intent.category.BROWSABLE" />
 *     <data android:scheme="https" android:host="eduverse.app" android:pathPrefix="/payments/return" />
 *   </intent-filter>
 * </activity>
 */
class PaymentReturnActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        handle(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handle(intent)
    }

    private fun handle(intent: Intent?) {
        val orderId = parseOrderId(intent?.data)
        if (orderId != null) {
            // Only the order reference is used; status always comes from EduVerse's backend.
            startActivity(Intent(this, OrderStatusActivity::class.java).putExtra(EXTRA_ORDER_ID, orderId))
        }
        finish()
    }

    companion object {
        const val EXTRA_ORDER_ID = "order_id"
    }
}

class OrderStatusActivity : ComponentActivity()

private val ORDER_ID = Regex("edu_[A-Za-z0-9]{1,32}")

/** Accepts only https://eduverse.app/payments/return?order=edu_… and ignores any "status" parameter. */
fun parseOrderId(uri: Uri?): String? {
    if (uri == null || uri.scheme != "https" || uri.host != "eduverse.app") return null
    if (uri.path != "/payments/return") return null
    return uri.getQueryParameter("order")?.takeIf { ORDER_ID.matches(it) }
}
```

What happens internally:

* `android:autoVerify="true"` makes Android verify, through a Digital Asset Links file hosted on `eduverse.app`, that the app owns the domain; verified App Links open the app directly instead of showing a chooser, and other apps can't claim them.
* `singleTop` plus `onNewIntent` handles a return link arriving while the activity is already on top.
* `parseOrderId` validates scheme, host, path and the order ID's format. Anything else — including a `status=success` parameter someone appended — is ignored.
* The status screen then asks EduVerse's backend for the order, so a forged link can at most open a status page for an order the user can already see.

---

## 13. Flutter Example

An order status screen that shows EduVerse's server state, with pull to refresh:

```dart
import 'package:flutter/material.dart';

enum OrderStatus { awaitingPayment, paid, fulfilled, refunded, expired }

class OrderStatusScreen extends StatefulWidget {
  const OrderStatusScreen({super.key, required this.orderId, required this.fetch});
  final String orderId;
  final Future<OrderStatus> Function(String orderId) fetch; // GET /orders/{id} on EduVerse's backend

  @override
  State<OrderStatusScreen> createState() => _OrderStatusScreenState();
}

class _OrderStatusScreenState extends State<OrderStatusScreen> {
  OrderStatus? _status;
  bool _offline = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final s = await widget.fetch(widget.orderId);
      if (!mounted) return;
      setState(() {
        _status = s;
        _offline = false;
      });
    } on Exception {
      if (mounted) setState(() => _offline = true);
    }
  }

  String get _message => switch (_status) {
        null => 'Loading your order…',
        OrderStatus.awaitingPayment => 'Confirming your payment. This can take a few minutes — please don\'t pay again.',
        OrderStatus.paid => 'Payment received. Unlocking your course…',
        OrderStatus.fulfilled => 'Your course is ready.',
        OrderStatus.refunded => 'This order was refunded.',
        OrderStatus.expired => 'This order expired without payment.',
      };

  @override
  Widget build(BuildContext context) => RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: [
            ListTile(title: Text(_message)),
            if (_offline) const ListTile(title: Text('You\'re offline. Pull to refresh when connected.')),
          ],
        ),
      );
}
```

What happens internally:

* The screen renders **EduVerse's** order states, including `paid` (money received) versus `fulfilled` (course unlocked), because fulfilment is the merchant's responsibility.
* `RefreshIndicator` calls `_load` on pull; `AlwaysScrollableScrollPhysics` lets the gesture work even when the list is short.
* `mounted` checks prevent `setState` after the user leaves the screen while a request is in flight.
* The exhaustive `switch` expression forces a message for every order state, so adding a state later can't leave users with a blank screen.

---

## 14. iOS Example

Routing a payment-return universal link to the order status screen in SwiftUI:

```swift
import SwiftUI

/// Extracts the order reference from https://eduverse.app/payments/return?order=edu_… and nothing else.
func orderId(fromReturnURL url: URL) -> String? {
    guard let parts = URLComponents(url: url, resolvingAgainstBaseURL: false),
          parts.scheme == "https", parts.host == "eduverse.app", parts.path == "/payments/return",
          let value = parts.queryItems?.first(where: { $0.name == "order" })?.value,
          value.range(of: #"^edu_[A-Za-z0-9]{1,32}$"#, options: .regularExpression) != nil
    else { return nil }
    return value
}

struct RootView: View {
    @State private var path: [String] = []   // stack of order IDs

    var body: some View {
        NavigationStack(path: $path) {
            Text("EduVerse")
                .navigationDestination(for: String.self) { id in
                    OrderStatusView(orderId: id)
                }
        }
        .onOpenURL { url in
            if let id = orderId(fromReturnURL: url) { path.append(id) }
        }
    }
}

struct OrderStatusView: View {
    let orderId: String
    var body: some View {
        Text("Checking order \(orderId)…")   // loads status from EduVerse's backend
    }
}
```

What happens internally:

* Universal links require an `apple-app-site-association` file on `eduverse.app` and the Associated Domains entitlement, so iOS opens the app only for links on a domain it has verified.
* `.onOpenURL` receives the URL when the app is opened from the link (cold or warm start) and appends the order ID to the navigation path, pushing the status screen.
* `URLComponents` parses the query safely; the regex check rejects malformed or oversized values, and any `status` parameter is ignored.
* `path` is `@State` value storage owned by SwiftUI; there are no delegates or retain cycles involved.

---

## 15. React Native Example

Handling payment-return deep links on cold start and while running:

```tsx
import { useEffect, useState } from 'react';
import { Linking } from 'react-native';

const RETURN_LINK = /^https:\/\/eduverse\.app\/payments\/return\?(?:.*&)?order=(edu_[A-Za-z0-9]{1,32})(?:&|$)/;

/** Returns the order id from a payment-return link, ignoring every other parameter. */
export function parseReturnLink(url: string | null): string | null {
  const match = url ? RETURN_LINK.exec(url) : null;
  return match ? match[1] : null;
}

/** The order ID most recently opened through a payment-return link. */
export function usePaymentReturn(): string | null {
  const [orderId, setOrderId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Linking.getInitialURL().then((url) => {
      const id = parseReturnLink(url);
      if (active && id) setOrderId(id); // app was launched by the link
    });
    const sub = Linking.addEventListener('url', ({ url }) => {
      const id = parseReturnLink(url);
      if (id) setOrderId(id); // link arrived while the app was running
    });
    return () => {
      active = false;
      sub.remove();
    };
  }, []);

  return orderId;
}
```

What happens internally:

* `getInitialURL` returns the link that launched the app (cold start); the `url` listener receives links while the app is running. Together they cover both cases.
* The cleanup removes the listener and marks the effect inactive, so a late `getInitialURL` result doesn't update an unmounted component.
* Parsing uses a strict regular expression rather than relying on a full `URL` implementation, which may be incomplete in some JavaScript runtimes; only an `order=edu_…` value is extracted.
* The order ID then drives a status fetch from EduVerse's backend; the link itself never decides whether the course unlocks. Native App Links and universal links still need their Android manifest and iOS entitlement configuration.

---

## 16. FinTech Example

### PayFlow's Go-Live Checklist for Merchants

| Area | Check |
| ---- | ----- |
| Keys | Secret key in a secrets manager; never in apps or repositories; restricted keys where possible |
| Amounts | Orders created server-side from the merchant's own prices |
| Webhooks | HTTPS endpoint; signature verified over raw body; timestamp tolerance; event dedupe; fast `200` |
| Ordering | Events treated as notifications; state re-fetched |
| Fallback | Status sync job for stuck orders |
| Fulfilment | Idempotent; only on server-verified status |
| Refunds | Server-side, permissioned, idempotency keys, refundable-amount checks |
| Reconciliation | Daily payout and line-level matching with exception handling |
| Environments | Sandbox and live fully separated |
| Monitoring | Payment success rate, webhook failures, stuck orders, refund volume alerts |

### Merchant Dashboard Support

PayFlow's dashboard shows webhook delivery attempts and responses, lets merchants resend events, rotate keys and webhook secrets, download settlement reports and see payouts — everything a merchant needs to debug its side.

### Marketplaces and Split Payments

Some merchants collect on behalf of others (for example an EdTech marketplace paying individual tutors). Providers offer split or route features that divide a payment between linked accounts. These add onboarding (KYC for each recipient), per-recipient settlement, and refunds that must be allocated across splits — all needing the same reconciliation discipline.

---

## 17. EdTech Example

| EduVerse scenario | Integration design |
| ----------------- | ------------------ |
| Course purchase | Order from catalogue price; fulfil on webhook or sync; status screen shows paid vs unlocked |
| Coupons | Applied only on the server before creating the PayFlow order |
| Parent pays via payment link | Link carries order reference; return link opens status screen |
| School-fee instalments | One merchant order per instalment, each reconciled separately |
| Support refunds | Permissioned tool, limits, idempotency keys, access revoked on confirmation |
| Exam deadline | Orders awaiting payment hold a seat for a fixed window; sync job resolves before deadline |
| Finance month-end | Reconciled payouts; gross revenue, fees and refunds booked separately |

---

## 18. AI Example

* **Reconciliation assistant.** A model can propose matches for reconciliation exceptions (an amount mismatch that equals a coupon value, a missing line that appears in the next payout) and explain them to finance staff, who approve corrections.
* **Support copilot.** When a parent says "I paid but can't access the course", an assistant can look up the EduVerse order, PayFlow status and webhook history and draft a response or trigger a status sync — but refunds still require the agent's explicit action within their permissions.
* **Anomaly detection.** Alerts on unusual refund volumes per agent, sudden drops in webhook success or rising stuck orders catch both bugs and insider misuse.
* **Agent purchases.** If an AI agent buys on a user's behalf, the merchant order should record the approval ID the user confirmed, so support and reconciliation can trace every agent-initiated payment to a human decision.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing merchant tooling, you would provide signed webhooks, an official verification library, event resend and a sandbox that simulates every outcome. |
| **Razorpay** | If designing settlement reporting for Indian merchants, you would give per-payout reports with line-level fees and refunds for reconciliation. |
| **Cashfree** | If designing marketplace payments, you would support split settlements with per-recipient reports and refund allocation. |
| **Juspay** | If designing a merchant-side orchestration layer, you would normalize webhooks from several gateways into one event model for the merchant. |
| **Teachmint** | If designing fee collection for schools, you would reconcile each instalment and give administrators clear paid-versus-pending views. |
| **Physics Wallah** | If designing checkout for large launches, you would rely on status sync jobs so course access never depends on a single webhook. |

---

## 20. Architecture Insight

A Staff Engineer sees merchant integration as **keeping two ledgers in agreement through unreliable channels**, with the merchant's own fulfilment layered on top.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Event handling | Apply payloads — fewer calls | Re-fetch state — order-independent |
| Truth source | Webhooks only — simple | Webhooks + status sync — resilient |
| Key access | Shared across services — convenient | One payment module — contained |
| Refunds | Agents call provider dashboard — fast | Through merchant backend — controlled, auditable |
| Reconciliation | Monthly — less work | Daily — errors found while fixable |

How experienced teams apply this:

* **Server-side prices and orders**, client apps only reference them.
* **Verify, store, acknowledge, then process** every webhook.
* **Two paths to truth**: webhooks and status sync.
* **Conditional transitions** for fulfilment and refunds.
* **Daily reconciliation** with an owned exception queue.
* **Monitoring** on stuck orders and webhook failures from day one.

Experienced engineers ask:

> "If PayFlow's webhooks stopped for a whole day, how many customers would notice — and would our books still balance at month-end?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's webhook handler currently reads the event payload and sets the order status to whatever the payload says (`paid`, `refunded`). After an incident where a refunded order was marked paid again, the team debates a fix.

**Should the team:**

* **Option A** — Keep applying payload states directly, but add timestamps and ignore events older than the last one processed?
* **Option B** — Treat each verified event as a notification: fetch the order's current state from PayFlow's API and apply only forward transitions to reach it?

<!-- diagram: diagrams/13-refetch-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow webhook arrives<br/>for order 7781"] --> A
    Start --> B
    subgraph A["Option A — apply the<br/>payload's state directly"]
        A1["one less API call"] --> A2["out-of-order events<br/>move state backwards"]
    end
    subgraph B["Option B — verify, then<br/>fetch the order from the API"]
        B1["always current truth"] --> B2["order independent ·<br/>extra call per event"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A patches the symptom, but it depends on comparing timestamps from events that may be generated by different systems, and it still trusts each payload as a complete picture. A missed event (lost after retries) leaves state wrong with nothing to correct it, and any new event type needs its own ordering logic.

Option B makes ordering irrelevant: whichever event arrives, EduVerse asks PayFlow what is true *now* and moves forward to it with conditional transitions. The same code path serves the webhook processor, the status sync job and support tools. The cost is one authenticated API call per event, which is small and can be rate-limited or coalesced per order during bursts.

Production systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| RFC 2104, HMAC | Keyed hashing for message authentication |
| Android App Links and Apple universal links documentation | Verified return links |
| [Payment System](../../08-system-design/payment-system/README.md) | Webhooks, ledgers and reconciliation from the system view |

---

## Chapter Summary

* A merchant integration is a system of its own: order service, payment module, webhook receiver, fulfilment, status sync, refunds and reconciliation.
* Build in the sandbox, go live after verification, and keep secret keys in one module, in a secrets manager, rotated with overlap.
* Merchant orders add fulfilment to payment state, with forward-only conditional transitions.
* Verify webhooks over the raw body with HMAC, constant-time comparison, timestamp tolerance and event deduplication; acknowledge fast and process asynchronously.
* Treat events as notifications and re-fetch state; add a status sync job so missed webhooks don't lock out paying customers.
* Fulfil and refund exactly once with conditional updates, idempotency keys, permissions and limits.
* Reconcile payouts with settlement reports and report lines with orders every day; book gross, fees and refunds separately.
* Apps handle return links by extracting only an order reference and always ask the merchant backend for status.

**Next chapters:** [Payment Gateway](../payment-gateway/README.md) · [Payment System](../../08-system-design/payment-system/README.md) · [Idempotency](../idempotency/README.md)

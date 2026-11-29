# Payment System

> **Volume 8 – System Design**
>
> *"In payments, 'it probably worked' is a bug."*

---

## 1. Introduction

A student buys an EduVerse course for ₹1,250 through PayFlow. She taps **Pay**, approves in her UPI app, and the bank debits her account. Then her train enters a tunnel. The app never receives the response.

What should happen next? If the app retries blindly, she might be charged twice. If it shows "Payment failed", she'll try again — and still be charged twice — or give up, and EduVerse keeps her money without giving her the course. If the merchant fulfills orders based on what the app says, a modified app could claim success without paying at all.

A **payment system** moves money between parties — customer, merchant, payment service provider, banks, and card or UPI networks — and keeps a correct record of it, even when networks fail, messages arrive twice, and parties disagree. It's the clearest example of a system where **correctness beats speed**: every rupee must be accounted for, exactly once.

This chapter explains how card and UPI payments flow, how payment state machines, idempotency keys, double-entry ledgers, webhooks, and reconciliation work together, and what mobile apps must and must not do.

<!-- diagram: diagrams/01-the-problem.mmd -->
```mermaid
flowchart TB
    T["user taps Pay ₹1,250"] --> B["bank debits the account"]
    B --> L["response lost · network drops"]
    L --> Q{"what now?"}
    Q --> X["retry blindly → charged twice"]
    Q --> Y["give up → money taken,<br/>order never fulfilled"]
    Q --> Z["idempotency + status check<br/>→ exactly one payment"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe the parties and steps in card and UPI payments.
* Model payments as explicit state machines with allowed transitions.
* Use idempotency keys to make retries safe end to end.
* Record money in a double-entry ledger with integer minor units.
* Handle webhooks, unknown outcomes, refunds, and daily reconciliation.
* Keep apps out of PCI scope with tokenization, and fulfill orders only on server-verified status.

---

## 2. Why Are Payment Systems Hard?

### Many Independent Parties

A single payment involves systems owned by different organizations — the merchant, a payment gateway, an acquiring bank, a card network or NPCI for UPI, and the customer's bank. No single database spans them, so there's no global transaction: each party records its own view, and the views must be reconciled.

### Networks Lose Messages

Any request can time out after the other side acted on it. Distributed systems can't guarantee exactly-once **delivery**, so payment systems build exactly-once **effects** from at-least-once delivery plus idempotency.

### Money Has Rules

Accounting practice developed **double-entry bookkeeping** centuries ago — every movement recorded as equal debits and credits — precisely so errors become visible. Payment systems still rely on it. Regulators add requirements such as PCI DSS for card data, data localization, and dispute and refund rules.

> **Clarification:** A **payment gateway / PSP** (payment service provider) connects merchants to banks and networks. **Authorization** reserves funds; **capture** requests them; **settlement** actually moves money to the merchant's bank, often a day or more later.

---

## 3. Problem Statement

> **How can a system move money between independent parties so that every payment happens exactly once, its state is always known, and every rupee can be traced — despite timeouts, retries, duplicate messages, and fraud?**

### EduVerse

Course purchases, monthly subscriptions, school-fee payments by parents, installment plans, and refunds for cancelled courses.

### PayFlow

Checkout for thousands of merchants via UPI, cards, net banking, and wallets; webhooks to merchants; refunds; settlements and reconciliation.

### Engineering Challenge

| Application     | Payment need | Hardest part |
| --------------- | ------------ | ------------ |
| Messaging App | In-chat transfers | Instant status between two users |
| Video Streaming | Subscriptions | Renewals, failed card retries |
| FinTech App | Checkout for merchants | Unknown outcomes, reconciliation |
| EdTech App | Course and fee payments | Parents paying for children, refunds |
| AI Assistant | Agent-initiated purchases | Explicit user authorization and limits |

Engineers must decide:

* Which states can a payment be in, and who may move it between them?
* How do retries avoid duplicate charges?
* Where is the source of truth for money?
* How are disagreements with banks detected and fixed?

---

## 4. Internal Working

### Card Payments

<!-- diagram: diagrams/02-card-actors.mmd -->
```mermaid
flowchart TB
    C["customer app"] --> M["merchant backend"]
    M --> G["payment gateway / PSP"]
    G --> A["acquirer · merchant's bank"]
    A --> N["card network"]
    N --> I["issuer · customer's bank"]
    I -->|"approve / decline"| N
```

1. The customer enters card details into the PSP's SDK or hosted fields; the PSP returns a **token**.
2. The merchant's backend asks the PSP to authorize the token for an amount.
3. The request travels via the acquirer and card network to the issuing bank, which may require **3-D Secure** authentication (OTP or app approval) and then approves or declines.
4. The merchant **captures** the authorized amount (immediately or later, e.g. on shipping).
5. Funds **settle** to the merchant's account in a batch, minus fees.

### UPI Payments

In India, UPI payments run through NPCI's switch. In an **intent flow**, the merchant app opens the customer's UPI app with the payment details; the customer approves with their UPI PIN; the debit happens at their bank; and the result returns to the PSP through NPCI — while the merchant app learns about it by asking its own backend.

<!-- diagram: diagrams/03-upi-flow.mmd -->
```mermaid
sequenceDiagram
    participant App as Merchant app
    participant BE as PayFlow backend
    participant UPI as Customer UPI app
    participant NPCI as NPCI switch
    participant Bank as Customer bank
    App->>BE: create payment · idempotency key
    BE-->>App: payment id + UPI intent
    App->>UPI: open upi://pay
    UPI->>NPCI: approve with UPI PIN
    NPCI->>Bank: debit
    Bank-->>NPCI: success
    NPCI-->>BE: callback · success
    App->>BE: fetch status
    BE-->>App: succeeded
```

### The Payment State Machine

A payment is a record with an explicit state. Transitions are allowed only along defined edges, recorded with timestamps and the event that caused them. An event that would move a payment backwards (a late "pending" after "succeeded") is ignored.

<!-- diagram: diagrams/04-state-machine.mmd -->
```mermaid
flowchart TB
    Cr["created"] --> P["pending<br/>customer approving"]
    P --> Au["authorized"]
    P --> F["failed"]
    P --> U["unknown · timed out"]
    U --> Au
    U --> F
    Au --> Ca["captured"]
    Ca --> S["settled"]
    Ca --> R["refunded"]
```

### Idempotency Keys

The client generates a unique **idempotency key** when the user starts a payment and sends it with every attempt. The server stores key → payment; a repeated request with the same key returns the original payment instead of creating another ([HashMap §16](../../02-data-structures/09-hashmap/README.md#16-fintech-example)). The same idea applies between PayFlow and banks (using unique transaction references) and to webhooks (event IDs).

<!-- diagram: diagrams/05-idempotency.mmd -->
```mermaid
flowchart TB
    R1["POST /payments · key K1"] --> L{"K1 seen before?"}
    L -->|"no"| C["create payment p-91 · store K1 → p-91"]
    L -->|"yes · same request"| S["return p-91 again"]
    L -->|"yes · different body"| E["422 · key reused"]
```

### The Double-Entry Ledger

Balances are never edited directly. Every money movement is a set of ledger entries — debits and credits across accounts (customer funds, merchant payable, fee revenue) — that sum to zero. Balances are derived by summing entries. Entries are **immutable**: corrections and refunds are new entries, so the history explains every balance.

<!-- diagram: diagrams/06-double-entry.mmd -->
```mermaid
flowchart TB
    P["payment ₹1,250 · fee ₹25"] --> E1["debit customer funds 1,250"]
    P --> E2["credit merchant payable 1,225"]
    P --> E3["credit fee revenue 25"]
    E1 --> Z["debits = credits<br/>sum of entries = 0"]
    E2 --> Z
    E3 --> Z
```

### Webhooks

PSPs and banks tell PayFlow about outcomes asynchronously, and PayFlow tells merchants the same way, through **webhooks**: HTTP callbacks delivered **at least once**, possibly out of order. Receivers verify the signature (an HMAC with a shared secret and a timestamp to block replays), deduplicate by event ID, apply the state transition in a transaction, return 200 quickly, and push heavy work to a queue.

<!-- diagram: diagrams/07-webhooks.mmd -->
```mermaid
flowchart TB
    W["webhook: payment.succeeded"] --> V{"signature valid<br/>and timestamp fresh?"}
    V -->|"no"| X["reject 401"]
    V -->|"yes"| D{"event id processed?"}
    D -->|"yes"| A["return 200 · do nothing"]
    D -->|"no"| T["apply transition in a transaction<br/>record event id"]
    T --> A2["return 200 quickly · heavy work queued"]
```

### Unknown Outcomes

When a call to a bank times out, the payment is neither succeeded nor failed — it's **unknown**. The system marks it as such, shows the user "Confirming your payment…", and resolves it by polling the bank's status API with backoff or waiting for the callback. It never charges again to "find out" ([Reliability §8](../reliability/README.md#8-error-budgets-and-capacity-for-failure)).

<!-- diagram: diagrams/09-unknown.mmd -->
```mermaid
flowchart TB
    T["bank call timed out"] --> U["mark payment UNKNOWN"]
    U --> A["app shows 'confirming payment…'"]
    U --> P["poll bank status API<br/>with backoff"]
    U --> W["or wait for callback"]
    P --> R["final: succeeded or failed"]
    W --> R
    R --> N["notify app · fulfill or release"]
```

### Reconciliation

Every day, banks and PSPs send settlement files listing what they processed. Reconciliation matches them against the internal ledger by reference and amount. Mismatches — a payment PayFlow thinks succeeded but the bank never settled, or money received for a payment still marked pending — are investigated and corrected with new ledger entries.

<!-- diagram: diagrams/08-reconciliation.mmd -->
```mermaid
flowchart TB
    L["internal ledger · 1,204,323 payments"] --> M["match by reference + amount"]
    F["bank / PSP settlement file"] --> M
    M --> OK["matched · 1,204,312"]
    M --> A["only in ledger · 11<br/>investigate missing settlement"]
    M --> B["only in file · 8<br/>money received, status not updated"]
```

---

## 5. Payment Representation

### The Payment Record

| Field | Example | Notes |
| ----- | ------- | ----- |
| `id` | `pay_91f2` | Internal ID |
| `idempotency_key` | client UUID | Unique per merchant |
| `merchant_id`, `order_id` | `m_42`, `ord_7781` | Merchant's reference |
| `amount_minor` | `125000` | ₹1,250.00 as paise |
| `currency` | `INR` | ISO 4217 code |
| `method` | `upi` | upi / card / netbanking / wallet |
| `status` | `succeeded` | From the state machine |
| `bank_reference` | UTR / RRN | For reconciliation |
| `created_at`, `updated_at` | server time | Audit |

### Ledger Entries

| entry_id | payment_id | account | direction | amount_minor |
| -------- | ---------- | ------- | --------- | -----------: |
| e1 | pay_91f2 | customer_funds | debit | 125000 |
| e2 | pay_91f2 | merchant_payable:m_42 | credit | 122500 |
| e3 | pay_91f2 | fee_revenue | credit | 2500 |

Debits (125,000) equal credits (122,500 + 2,500): the entries balance.

### Money as Integers

Floating-point numbers can't represent most decimal amounts exactly — `0.1 + 0.2` is `0.30000000000000004` in binary floating point. Store amounts as **integer minor units** (paise, cents) with a currency code, or use a decimal type (`BigDecimal`, `Decimal`), and round explicitly, documenting the rule.

<!-- diagram: diagrams/12-money-type.mmd -->
```mermaid
flowchart TB
    F["Double: 0.1 + 0.2"] --> X["0.30000000000000004"]
    I["Long paise: 10 + 20"] --> Y["30 paise · exact"]
    Y --> R["store amount_minor + currency<br/>format only for display"]
```

---

## 6. Step-by-Step Execution

The ₹1,250 course purchase over UPI, including the tunnel.

**Step 1 — create:** The app generates idempotency key `K1` and calls `POST /payments {order: ord_7781, amount_minor: 125000, key: K1}`. The backend creates `pay_91f2` in state **created** and returns a UPI intent.

**Step 2 — approve:** The app opens the UPI app; the student approves with her PIN. The payment moves to **pending** when PayFlow submits it.

**Step 3 — lost response:** The bank debits her account, but as the UPI app returns, the merchant app's next request — "what's the status?" — times out in the tunnel.

**Step 4 — app behavior:** The app doesn't show "failed". It shows **"Confirming your payment…"**, and when the network returns it fetches the status of `pay_91f2` — or, if it never received a payment ID, retries `POST /payments` with the **same key K1**, which returns the same `pay_91f2` rather than creating a new payment.

**Step 5 — callback:** Meanwhile, NPCI's callback reaches PayFlow: success, with the bank's reference. PayFlow verifies it, deduplicates by event ID, moves the payment to **succeeded**, and writes the three balanced ledger entries — all in one database transaction.

**Step 6 — merchant webhook:** PayFlow sends a signed `payment.succeeded` webhook to EduVerse's backend, which grants course access. If the webhook is delivered twice, EduVerse's handler sees the event ID again and does nothing.

**Step 7 — client update:** The app's status request now returns **succeeded**, and the course unlocks — because the server said so, not because the UPI app did.

**Step 8 — reconciliation:** The next morning, the bank's settlement file lists the payment's reference and amount; reconciliation matches it to the ledger. Had the callback never arrived, reconciliation (or the status poll) would have caught the payment stuck in pending and corrected it.

---

## 7. Correctness Guarantees

### Exactly-Once Effects

```
at-least-once delivery  +  idempotent processing  =  exactly-once effect
```

Every hop — app → backend, backend → bank, bank → backend (callbacks), backend → merchant (webhooks) — may repeat messages. Each receiver deduplicates by a stable key (idempotency key, bank reference, event ID) inside the same transaction that applies the effect.

### Invariants

| Invariant | Enforced by |
| --------- | ----------- |
| One payment per idempotency key per merchant | Unique constraint |
| Status only moves forward | State machine transition table, checked in the transaction |
| Ledger entries for a payment sum to zero | Write all entries in one transaction; validation |
| Refunds never exceed the captured amount | Check against the sum of prior refund entries, with row locking |
| Every bank-settled payment exists in the ledger | Daily reconciliation |

### Ordering

Callbacks and webhooks can arrive out of order. Handlers compare against the current state: a "pending" event arriving after "succeeded" is ignored because it isn't a valid forward transition.

---

## 8. Throughput and Data

| Quantity | Example |
| -------- | ------: |
| Normal peak | 500 payments/s |
| Festival sale peak | 5,000 payments/s |
| Payments per day | 20 million |
| Ledger entries per day (≈3 per payment) | 60 million |
| Webhook deliveries (incl. retries) | > 20 million |

Payment writes need strong consistency (ACID transactions), so payments and ledgers usually live in relational databases sharded by merchant or account, with hot merchants isolated ([Scalability §16](../scalability/README.md#16-fintech-example)). Non-critical work — receipts, analytics, merchant notifications — moves to queues. Ledger data is append-only and grows forever; old partitions move to cheaper storage but remain queryable for audits and disputes.

---

## 9. Advantages and Risks

**Advantages of a well-designed payment system:**

* Retries are always safe; users can't be double-charged by network failures.
* Every rupee is traceable through immutable ledger entries.
* Unknown outcomes are resolved systematically, not guessed.
* Discrepancies with banks are found within a day.

**Risks:**

* **Double charges** — retries without idempotency keys.
* **Lost payments** — timeouts treated as failures; missed callbacks with no polling or reconciliation.
* **Floating-point money** — rounding errors that add up.
* **Mutable balances** — edits that destroy the audit trail.
* **Trusting the client** — fulfilling orders on a spoofable success callback.
* **Card data exposure** — handling raw card numbers and expanding PCI scope.
* **Unverified webhooks** — attackers forging "payment succeeded" events.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
@JvmInline
value class Paise(val amount: Long) {
    init { require(amount >= 0) { "amounts are non-negative; direction is separate" } }
    operator fun plus(o: Paise) = Paise(Math.addExact(amount, o.amount))   // fail on overflow
    override fun toString() = "₹%d.%02d".format(amount / 100, amount % 100)
}

enum class Direction { DEBIT, CREDIT }
data class Entry(val paymentId: String, val account: String, val direction: Direction, val amount: Paise)

class Ledger {
    private val entries = mutableListOf<Entry>()
    private val postedPayments = mutableSetOf<String>()

    /** Posts a balanced set of entries once per payment ID; repeats are ignored. */
    @Synchronized
    fun post(paymentId: String, batch: List<Entry>): Boolean {
        val debits = batch.filter { it.direction == Direction.DEBIT }.sumOf { it.amount.amount }
        val credits = batch.filter { it.direction == Direction.CREDIT }.sumOf { it.amount.amount }
        require(debits == credits) { "unbalanced: debits $debits ≠ credits $credits" }
        if (!postedPayments.add(paymentId)) return false          // idempotent
        entries += batch
        return true
    }

    fun balance(account: String): Long = entries.filter { it.account == account }
        .sumOf { if (it.direction == Direction.CREDIT) it.amount.amount else -it.amount.amount }
}

fun main() {
    val ledger = Ledger()
    val payment = listOf(
        Entry("pay_91f2", "customer_funds", Direction.DEBIT, Paise(125_000)),
        Entry("pay_91f2", "merchant_payable", Direction.CREDIT, Paise(122_500)),
        Entry("pay_91f2", "fee_revenue", Direction.CREDIT, Paise(2_500)),
    )
    println(ledger.post("pay_91f2", payment))        // true
    println(ledger.post("pay_91f2", payment))        // false — duplicate callback ignored
    println(Paise(ledger.balance("merchant_payable")))   // ₹1225.00
}
```

What happens internally:

* `Paise` is a value class: type-safe money with no runtime allocation, integer arithmetic, and overflow checks.
* `post` refuses unbalanced batches and records each payment ID once, so a duplicate callback can't post twice.
* In production, the same rules are enforced in a database transaction with a unique constraint on the posting key.

---

## 11. Dart Example

```dart
enum PaymentStatus { created, pending, unknown, authorized, captured, settled, failed, refunded }

const _allowed = <PaymentStatus, Set<PaymentStatus>>{
  PaymentStatus.created: {PaymentStatus.pending, PaymentStatus.failed},
  PaymentStatus.pending: {PaymentStatus.authorized, PaymentStatus.failed, PaymentStatus.unknown},
  PaymentStatus.unknown: {PaymentStatus.authorized, PaymentStatus.failed},
  PaymentStatus.authorized: {PaymentStatus.captured, PaymentStatus.failed},
  PaymentStatus.captured: {PaymentStatus.settled, PaymentStatus.refunded},
  PaymentStatus.settled: {PaymentStatus.refunded},
};

class Payment {
  Payment(this.id) : _status = PaymentStatus.created;
  final String id;
  PaymentStatus _status;
  final history = <(PaymentStatus, String)>[];

  PaymentStatus get status => _status;

  /// Applies an event if it's a valid forward transition; stale or invalid events are ignored.
  bool apply(PaymentStatus next, {required String eventId}) {
    if (history.any((h) => h.$2 == eventId)) return false;           // duplicate event
    if (!(_allowed[_status]?.contains(next) ?? false)) return false;  // not allowed from here
    _status = next;
    history.add((next, eventId));
    return true;
  }
}

void main() {
  final p = Payment('pay_91f2');
  print(p.apply(PaymentStatus.pending, eventId: 'e1'));      // true
  print(p.apply(PaymentStatus.unknown, eventId: 'e2'));      // true  (bank timeout)
  print(p.apply(PaymentStatus.authorized, eventId: 'e3'));   // true  (status poll)
  print(p.apply(PaymentStatus.authorized, eventId: 'e3'));   // false (duplicate)
  print(p.apply(PaymentStatus.pending, eventId: 'e4'));      // false (late, out of order)
  print(p.status);                                           // PaymentStatus.authorized
}
```

* The transition table is the single source of truth for which moves are legal; anything else is rejected and can be logged for investigation.
* Duplicate events and late, out-of-order events become harmless no-ops.
* On the server this runs inside the transaction that also writes ledger entries.

---

## 12. Android Example

```kotlin
import android.content.Intent
import android.net.Uri
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts

class CheckoutActivity : ComponentActivity() {
    private val upiLauncher = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        // Whatever the UPI app returns, treat it only as a hint to check the server.
        viewModel.onReturnedFromUpiApp()          // → GET /payments/{id} with backoff
    }

    private val viewModel: CheckoutViewModel by lazy { CheckoutViewModel() }

    /** Opens the customer's UPI app with the intent created by the backend for this payment. */
    fun payWithUpi(upiIntentUri: String) {
        // e.g. upi://pay?pa=merchant@psp&pn=EduVerse&tr=pay_91f2&am=1250.00&cu=INR
        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(upiIntentUri))
        val chooser = Intent.createChooser(intent, "Pay with")
        upiLauncher.launch(chooser)
    }
}

class CheckoutViewModel {
    fun onReturnedFromUpiApp() { /* show "Confirming payment…", poll status, never mark success locally */ }
}
```

* The backend creates the payment (with the idempotency key) and the UPI intent URI, including the transaction reference; the app never builds amounts or references itself.
* The result returned by the UPI app can be missing, wrong, or forged, so it only triggers a status check against PayFlow's backend.
* If the user returns without a clear result, the app keeps polling and shows "Confirming payment…" rather than "Failed".

---

## 13. Flutter Example

```dart
import 'package:flutter/material.dart';

enum ServerStatus { pending, succeeded, failed }

/// Polls the server for a payment's status with backoff; never decides success locally.
class PaymentStatusView extends StatefulWidget {
  const PaymentStatusView({super.key, required this.fetchStatus});
  final Future<ServerStatus> Function() fetchStatus;   // GET /payments/{id}

  @override
  State<PaymentStatusView> createState() => _PaymentStatusViewState();
}

class _PaymentStatusViewState extends State<PaymentStatusView> {
  ServerStatus _status = ServerStatus.pending;
  bool _disposed = false;

  @override
  void initState() {
    super.initState();
    _poll();
  }

  Future<void> _poll() async {
    var delay = const Duration(seconds: 1);
    for (var attempt = 0; attempt < 10 && !_disposed; attempt++) {
      try {
        final s = await widget.fetchStatus();
        if (_disposed) return;
        setState(() => _status = s);
        if (s != ServerStatus.pending) return;          // final state reached
      } catch (_) { /* network error: keep waiting */ }
      await Future<void>.delayed(delay);
      delay = delay * 2 > const Duration(seconds: 16) ? const Duration(seconds: 16) : delay * 2;
    }
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Center(
        child: switch (_status) {
          ServerStatus.pending => const Text('Confirming your payment…'),
          ServerStatus.succeeded => const Text('Payment successful — your course is unlocked.'),
          ServerStatus.failed => const Text('Payment failed. No money was taken.'),
        },
      );
}
```

* Pending stays pending until the server says otherwise — the screen never guesses.
* Exponential backoff (1, 2, 4, 8, 16 s) limits load; a push notification or WebSocket can short-circuit the wait ([Notification System](../notification-system/README.md)).
* If polling ends without a final state, the payment stays visible as "pending" in the order history, which keeps updating.

---

## 14. iOS Example

```swift
import PassKit

/// Builds an Apple Pay request. The resulting token goes to the backend, never card numbers.
func makeCourseRequest(amountMinor: Int) -> PKPaymentRequest {
    let request = PKPaymentRequest()
    request.merchantIdentifier = "merchant.com.eduverse"
    request.countryCode = "IN"
    request.currencyCode = "INR"
    request.supportedNetworks = [.visa, .masterCard]
    request.merchantCapabilities = .threeDSecure
    let amount = NSDecimalNumber(mantissa: UInt64(amountMinor), exponent: -2, isNegative: false)  // exact decimal
    request.paymentSummaryItems = [PKPaymentSummaryItem(label: "EduVerse", amount: amount)]
    return request
}

final class ApplePayCoordinator: NSObject, PKPaymentAuthorizationControllerDelegate {
    func paymentAuthorizationController(_ controller: PKPaymentAuthorizationController,
                                        didAuthorizePayment payment: PKPayment,
                                        handler completion: @escaping (PKPaymentAuthorizationResult) -> Void) {
        // Send payment.token.paymentData to the backend with the idempotency key;
        // report success only after the backend confirms the charge.
        completion(PKPaymentAuthorizationResult(status: .success, errors: nil))
    }

    func paymentAuthorizationControllerDidFinish(_ controller: PKPaymentAuthorizationController) {
        controller.dismiss()
    }
}
```

* Apple Pay returns an encrypted payment token; the backend (via the PSP) charges it. The app never sees card numbers, which keeps it out of PCI DSS scope for card data.
* Amounts are built from integer minor units as exact `NSDecimalNumber`s, avoiding floating point.
* In a real flow, the delegate calls the backend first and completes with `.success` or `.failure` based on the server's answer.

---

## 15. React Native Example

```tsx
import { useRef, useState } from 'react';

type Status = 'idle' | 'submitting' | 'confirming' | 'succeeded' | 'failed';

/** One idempotency key per checkout attempt; retries reuse it. */
export function useCheckout(
  createPayment: (key: string) => Promise<{ id: string }>,
  getStatus: (id: string) => Promise<'pending' | 'succeeded' | 'failed'>,
) {
  const keyRef = useRef<string | null>(null);
  const [status, setStatus] = useState<Status>('idle');

  async function pay() {
    if (status === 'submitting' || status === 'confirming') return;   // block double taps
    keyRef.current ??= crypto.randomUUID();                            // same key on retry
    setStatus('submitting');
    try {
      const { id } = await createPayment(keyRef.current);
      setStatus('confirming');
      for (let i = 0, delay = 1000; i < 8; i++, delay = Math.min(delay * 2, 16000)) {
        const s = await getStatus(id);
        if (s !== 'pending') { setStatus(s); return; }
        await new Promise((r) => setTimeout(r, delay));
      }
    } catch {
      setStatus('confirming');            // unknown outcome: retrying pay() reuses the same key
    }
  }

  return { status, pay };
}
```

* The idempotency key is created once per checkout attempt and reused on every retry, so a timed-out first request can't produce a second payment.
* Double taps are ignored while a payment is in flight.
* A network error leaves the state "confirming" rather than "failed", because the payment may have succeeded.

---

## 16. FinTech Example

### Merchant Integration

PayFlow's merchant SDKs and APIs encode the rules of this chapter so merchants can't easily get them wrong:

* **Hosted card fields and native wallets** keep card data out of merchant apps entirely.
* **Required idempotency keys** on payment creation and refunds.
* **Signed webhooks** with an HMAC over the timestamp and body; merchants reject old timestamps (for example older than 5 minutes) to block replays, and process events idempotently.
* **Status APIs** for polling when webhooks are delayed.
* **Settlement reports** with references so merchants reconcile their own books.

### Refunds

A refund is a new payment-like object with its own idempotency key and state machine, posting reversing ledger entries; the original payment's entries are never changed. The system checks that total refunds never exceed the captured amount.

<!-- diagram: diagrams/11-refund.mmd -->
```mermaid
flowchart TB
    O["original: debit customer 1,250 ·<br/>credit merchant 1,225 · credit fee 25"] --> R["refund ₹1,250"]
    R --> N["new entries: debit merchant 1,225 ·<br/>debit fee 25 · credit customer 1,250"]
    N --> H["history preserved<br/>balances correct"]
```

<!-- diagram: diagrams/10-tokenization.mmd -->
```mermaid
flowchart TB
    C["card number entered in<br/>PSP SDK / hosted fields"] --> P["PSP vault"]
    P --> T["token tok_8Hq…"]
    T --> M["merchant backend charges the token"]
    M ~~~ S["merchant never stores card numbers<br/>→ much smaller PCI DSS scope"]
```

---

## 17. EdTech Example

| EduVerse payment | Design |
| ---------------- | ------ |
| Course purchase | Idempotent checkout; unlock only on server-verified success webhook |
| Monthly subscription | Recurring mandates (UPI AutoPay / card on file) with renewal retries and grace periods |
| School fees paid by parents | Payer differs from beneficiary; receipts to both |
| Installments | Schedule of payments, each with its own state; access tied to schedule status |
| Course cancellation | Refund objects with reversal entries and clear timelines shown to parents |

---

## 18. AI Example

* **Real-time fraud scoring.** Models score payments within a tight latency budget (tens of milliseconds) using device, behavior, and network features. When the model or its feature store is slow, rules take over ([Reliability §21](../reliability/README.md#21-design-decision-lab)).
* **Reconciliation assistance.** Anomaly detection highlights unusual mismatch patterns — a bank whose settlements suddenly lag — for operations teams.
* **AI agents that pay.** If an assistant can purchase on a user's behalf, every payment must still require explicit user confirmation of amount and payee, within limits the user set, through the same idempotent, server-verified flow. The agent must never hold or enter credentials itself.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing a payments API, you would require idempotency keys and resolve timeouts through payment status rather than new charges. |
| **Adyen** | If designing a global acquiring platform, you would reconcile settlement files from many networks against an internal ledger daily. |
| **Razorpay** | If designing merchant webhooks, you would sign each event and expect merchants to process deliveries idempotently. |
| **Juspay** | If designing a UPI checkout SDK, you would treat the UPI app's return value as a hint and confirm status with the backend. |
| **Cashfree** | If designing payouts, you would model each payout as a state machine and post reversing entries for failures. |
| **PhonePe** | If designing peer-to-peer transfers, you would record every transfer as balanced ledger entries. |
| **Paytm** | If designing a wallet, you would derive balances from immutable entries instead of editing a balance column. |

---

## 20. Architecture Insight

A Staff Engineer designs payments around **invariants first** — then performance.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Consistency | Strong (ACID) for payments and ledger | Eventual for analytics, receipts |
| Source of truth | Ledger + bank settlement | Client or PSP callbacks alone |
| Timeouts | Treat as failure — simple, wrong | Treat as unknown — resolve by status |
| Data model | Mutable balances — simple, unauditable | Immutable entries — auditable |
| Card data | Handle directly — full PCI burden | Tokenize — minimal scope |

How experienced teams apply this:

* **Idempotency at every hop**, enforced by unique constraints.
* **Explicit state machines** with forward-only transitions.
* **Double-entry, append-only ledgers** with integer minor units.
* **Server-verified fulfillment** only; clients display status, never decide it.
* **Daily reconciliation** with alerts on unmatched items.

Experienced engineers ask:

> "If every message in this flow were delivered twice, late, and out of order, would the money still be right?"

---

## 21. Design Decision Lab

**Scenario:** After a UPI payment, the customer's UPI app returns to the EduVerse app with a result string such as `Status=SUCCESS`. The team needs to decide when to unlock the purchased course.

**Should the team:**

* **Option A** — Unlock the course as soon as the app receives `SUCCESS` from the UPI app, and tell the backend afterwards?
* **Option B** — Treat the returned result only as a hint: the app asks the backend for status, and the backend unlocks the course only on a verified success (PSP callback or status API), with polling and reconciliation as safety nets?

<!-- diagram: diagrams/13-confirm-decision.mmd -->
```mermaid
flowchart TB
    Start["UPI app returns to merchant app<br/>with 'SUCCESS'"] --> A
    Start --> B
    subgraph A["Option A — trust the client callback"]
        A1["fulfill immediately"] --> A2["spoofable, lost callbacks,<br/>pending shown as success"]
    end
    subgraph B["Option B — server-verified status"]
        B1["callback triggers status check<br/>webhook confirms"] --> B2["fulfill only on verified success"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is fast and simple, but the client is the least trustworthy part of the system. The returned string can be missing (the UPI app was closed), stale (pending payments that later fail), or forged by a modified app — unlocking courses for free. The backend learns about "successes" that never settled.

Option B keeps the decision on the server, where it's based on authenticated callbacks from the PSP and bank. The student usually sees confirmation within seconds anyway, because the app checks status immediately on return and the webhook typically arrives quickly. If anything is lost, polling and daily reconciliation fix it.

Production systems choose **Option B**.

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

* Payments cross independent parties with no global transaction, over networks that lose and repeat messages.
* Card payments authorize, capture, and settle; UPI intent payments are approved in the customer's UPI app and confirmed via NPCI to the PSP.
* Explicit state machines with forward-only transitions make duplicate and late events harmless.
* Idempotency keys, bank references, and event IDs turn at-least-once delivery into exactly-once effects.
* Double-entry, immutable ledgers with integer minor units make every rupee traceable; refunds are new entries.
* Timeouts are unknown outcomes, resolved by status checks, callbacks, and reconciliation — never by charging again.
* Apps tokenize card data, show status, and never decide success; fulfillment happens on server-verified status.

**Next chapters:** [Analytics](../analytics/README.md) · [Video Streaming](../video-streaming/README.md) · [Reliability](../reliability/README.md)

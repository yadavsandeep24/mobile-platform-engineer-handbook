# Payment Gateway

> **Volume 5 – FinTech**
>
> *"A gateway's job is to make a hundred banks look like one honest API."*

---

## 1. Introduction

EduVerse wants to sell a ₹1,250 course. Students pay with debit cards, credit cards, UPI, net banking and wallets. Each of those methods ends at a different set of banks, and each bank speaks its own protocol, has its own error codes, and fails in its own way.

EduVerse doesn't want to integrate with dozens of banks. It wants one API: "charge this student ₹1,250 for order 7781, and tell me reliably whether it worked."

That API is a **payment gateway**. PayFlow is one.

A payment gateway is the software that sits between merchants and the payment networks. It accepts a payment request, collects the customer's payment details safely, sends the request to the right bank or network, turns the many possible answers into a small set of clear outcomes, and tells the merchant what happened.

> **Clarification:** People use "gateway", "payment service provider (PSP)", "payment aggregator" and "processor" loosely and often interchangeably. In this chapter, **gateway** means the technology layer that merchants call. Whether the same company also holds merchants' funds (an aggregator) is a business and regulatory question, covered briefly in §2.

The [Payment System](../../08-system-design/payment-system/README.md) chapter in Volume 8 showed the whole journey of a payment: state machines, idempotency keys, double-entry ledgers, webhooks and reconciliation. This chapter opens the box in the middle of that journey and looks at how a gateway itself is built.

<!-- diagram: diagrams/01-where-gateway-sits.mmd -->
```mermaid
flowchart TB
    App["EduVerse app"] --> MB["EduVerse backend"]
    MB -->|"one API"| GW["PayFlow gateway"]
    GW --> C1["card acquirer A"]
    GW --> C2["card acquirer B"]
    GW --> U["UPI bank / PSP"]
    GW --> NB["net banking"]
    GW --> W["wallets"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what a payment gateway does and how it differs from an acquirer, a card network and a bank.
* Describe the internal components of a gateway: API layer, orchestrator, connectors, vault, router, ledger and webhook dispatcher.
* Model payments as orders with multiple attempts, and prevent an order from being paid twice.
* Design a create-on-server, confirm-on-client flow that keeps secret keys off the phone.
* Normalize bank responses into a small set of outcomes, and handle **next actions** such as 3-D Secure, redirects and UPI.
* Set nested timeouts and resolve unknown outcomes with status inquiries.
* Build mobile checkout screens that react to gateway outcomes correctly on Android, iOS, Flutter and React Native.

---

## 2. Why Were Payment Gateways Invented?

### Before Gateways

Accepting cards used to mean signing a contract with an **acquiring bank** (the merchant's bank for card payments) and connecting to it directly, often over a dedicated link with a binary message format. Each new bank meant a new contract, a new integration, new certification tests and new reconciliation files.

Online shops in the 1990s couldn't do that. They needed a way to take a card number typed into a web page and turn it into an authorization request the bank understood.

### What Gateways Solved

Gateways appeared to do that translation. Over time, they took on more:

| Problem for merchants | What the gateway provides |
| --------------------- | ------------------------- |
| Every bank has a different protocol | One API; **connectors** translate to each bank |
| Card data is dangerous to hold | A **vault** and **tokens**, so merchants never store card numbers |
| Each bank fails differently | Normalized outcomes and retry or fallback rules |
| Customers want many methods | Cards, UPI, net banking, wallets behind one checkout |
| Results arrive asynchronously | **Webhooks** and status APIs |
| Money must be reconciled | Settlement reports with references |

### Gateway, Aggregator, Acquirer

These roles are often bundled, but they're different jobs:

| Role | Job |
| ---- | --- |
| **Gateway** | Technology: accepts requests, routes them, returns outcomes |
| **Payment aggregator** | Business: onboards many small merchants under its own relationship with banks, collects funds and settles them to merchants |
| **Acquirer** | Bank that processes card payments for merchants and receives funds from the card network |
| **Card network / scheme** | Visa, Mastercard, RuPay and others: rules and message routing between acquirers and issuers |
| **Issuer** | The customer's bank: approves or declines |

> **Note:** In India, online payment aggregators are regulated by the Reserve Bank of India, which has published guidelines for them. The rules (licensing, net-worth requirements, how funds are held) change over time, so always read the current text rather than relying on a summary.

---

## 3. Problem Statement

> **How can one API accept many payment methods, send each request to the right bank, translate every possible answer into a clear outcome, and never lose or duplicate a payment — while keeping card data and secret keys away from places they can leak?**

### EduVerse

EduVerse sells courses, monthly subscriptions and exam-prep bundles. Parents pay school fees. Students in small towns often have only UPI or a debit card. EduVerse's backend team is small; it wants one integration and clear answers.

### PayFlow

PayFlow serves thousands of merchants like EduVerse. It connects to several card acquirers, UPI partner banks, net-banking banks and wallets. It must stay up during festival sales, keep one merchant's traffic spike from hurting others, and produce settlement reports every merchant can reconcile.

### Engineering Challenge

| Application | Gateway need | Hardest part |
| ----------- | ------------ | ------------ |
| Messaging App | Peer-to-peer and in-chat payments | Low latency, instant status |
| Video Streaming | Card subscriptions | Recurring charges, card expiry |
| FinTech App | Checkout for many merchants | Normalizing dozens of bank behaviours |
| EdTech App | Course purchases, fees | Cheap devices, flaky networks, parents paying |
| AI Assistant | Agent-initiated purchases | Explicit user confirmation, spending limits |

Engineers must decide:

* What is the unit of payment — an order, a payment, an attempt?
* Who may create a payment, and who may confirm it?
* How are bank-specific responses turned into outcomes the merchant can act on?
* What happens when a bank doesn't answer?

---

## 4. Internal Working

### The Components

A gateway is a group of services arranged around a **payment state machine** (a record whose status can only move along allowed transitions).

<!-- diagram: diagrams/02-gateway-components.mmd -->
```mermaid
flowchart TB
    API["API layer<br/>auth · validation · idempotency"] --> ORC["orchestrator<br/>payment state machine"]
    ORC --> RISK["risk check"]
    ORC --> RT["router"]
    RT --> CON["connectors<br/>one per bank / network"]
    ORC --> LED["ledger"]
    ORC --> WH["webhook dispatcher"]
    VAULT["card vault"] -.->|"token → card"| CON
    LED --> REC["settlement +<br/>reconciliation"]
```

| Component | Responsibility |
| --------- | -------------- |
| **API layer** | Authenticates the merchant's key, validates the request, enforces idempotency keys and rate limits |
| **Orchestrator** | Owns the payment state machine and decides the next step |
| **Risk check** | Scores the payment for fraud before it goes to a bank ([Fraud Detection](../fraud-detection/README.md)) |
| **Router** | Chooses which acquirer or bank to use ([Payment Routing](../payment-routing/README.md)) |
| **Connectors** | One adapter per bank or network: translate requests and responses |
| **Vault** | Stores card numbers encrypted and returns **tokens** (stand-in values that are useless if stolen) ([Cards](../cards/README.md)) |
| **Ledger** | Double-entry record of money owed to merchants and fees earned |
| **Webhook dispatcher** | Tells merchants about state changes, with retries |
| **Settlement and reconciliation** | Matches bank files to the ledger and pays merchants |

### Order, Payment, Attempt

A merchant thinks in **orders**: "course 42 for student S, ₹1,250". A customer may try several times to pay one order — a declined card, then a UPI app they close by accident, then a successful UPI payment. Each try is an **attempt**.

<!-- diagram: diagrams/03-order-payment-attempt.mmd -->
```mermaid
flowchart TB
    O["order ord_7781<br/>₹1,250 · status: paid"] --> A1["attempt 1 · card<br/>declined · insufficient funds"]
    O --> A2["attempt 2 · UPI<br/>user closed app · failed"]
    O --> A3["attempt 3 · UPI<br/>succeeded"]
    A3 --> P["order marked paid<br/>further attempts blocked"]
```

Separating the two matters because:

* The **order** carries the amount and the merchant's reference. It's created once, on the server, and its amount never changes.
* **Attempts** carry the method and the bank's response. There can be many.
* The invariant is: **at most one attempt per order may succeed.** If a late success arrives for an older attempt after a newer one already succeeded, the gateway refunds the extra one automatically.

> **Clarification:** Gateways name these objects differently — "order and payment", "payment intent and charge", "session and transaction". The structure is what matters: one object that fixes *what* is being paid, and child objects for each *try*.

### Keys: Publishable and Secret

A merchant gets two kinds of credentials:

* A **secret key**, used only from the merchant's backend. It can create orders, capture, refund and read everything.
* A **publishable key**, safe to ship inside an app or web page. It can only do narrow things, such as collecting card details into the vault or confirming an order the backend already created.

<!-- diagram: diagrams/04-api-keys.mmd -->
```mermaid
flowchart TB
    subgraph Phone["on the phone"]
        App["app + SDK<br/>publishable key pk_…"]
    end
    subgraph Server["merchant backend"]
        MB["secret key sk_…<br/>creates orders · refunds"]
    end
    App -->|"order id + client token"| GW["gateway"]
    MB -->|"secret key"| GW
    App -->|"asks to create order"| MB
    Phone ~~~ Server
```

Anything shipped in an app binary can be extracted — strings, resources, even obfuscated code. A secret key in an app is a public secret key.

### Create on the Server, Confirm on the Client

The standard flow splits the work:

1. The app asks the **merchant backend** to start checkout for course 42.
2. The backend looks up the price itself and creates an order at the gateway with its secret key and an idempotency key. The gateway returns an order ID and a short-lived **client token** tied to that order.
3. The app passes the order ID and client token to the gateway's SDK, which collects the payment method and **confirms** the attempt.
4. The gateway returns either a final result or a **next action** (see below).
5. The gateway sends a signed **webhook** to the merchant backend when the order is paid. That webhook — not the app — is what unlocks the course.

<!-- diagram: diagrams/05-create-confirm.mmd -->
```mermaid
sequenceDiagram
    participant A as App
    participant M as Merchant backend
    participant G as Gateway
    A->>M: checkout(course 42)
    M->>G: create order ₹1,250<br/>secret key + idem key
    G-->>M: order id + client token
    M-->>A: order id + client token
    A->>G: confirm(method, token)
    G-->>A: next action or result
    G->>M: webhook payment.captured
```

The amount is decided on the server. A modified app can't change ₹1,250 to ₹1, because the client token is bound to an order whose amount the app never controls.

### Connectors

Each bank or network has a **connector**: a small service that speaks that bank's protocol. Card acquirers often use **ISO 8583**, a binary message standard from the 1980s for card transactions, over a dedicated connection; newer banks and UPI partner banks expose HTTPS APIs with JSON or XML.

<!-- diagram: diagrams/06-connector-adapter.mmd -->
```mermaid
flowchart TB
    ORC["orchestrator<br/>authorize(attempt)"] --> IF["Connector interface"]
    IF --> A["Acquirer A adapter<br/>ISO 8583 over a host link"]
    IF --> B["Acquirer B adapter<br/>REST + JSON"]
    IF --> U["UPI adapter<br/>bank / PSP API"]
    A --> N["normalized result<br/>Approved · Declined · Pending · Unknown"]
    B --> N
    U --> N
```

The connector's most important job is **normalization**. Acquirer A might return response code `51` for insufficient funds; acquirer B might return `"INSUFFICIENT_BALANCE"`; a UPI bank might return its own code. The orchestrator should see one thing: `Declined(INSUFFICIENT_FUNDS)`.

> **Real-world caveat:** ISO 8583 response codes such as `00` (approved), `05` (do not honour), `51` (insufficient funds), `54` (expired card) and `91` (issuer unavailable) are widely used, but networks and acquirers add their own codes and interpretations. Every connector needs a mapping table maintained from that partner's documentation, plus an "unrecognized code" path that is monitored.

### Next Actions

Many payments can't finish in one request. The customer has to do something:

* **3-D Secure** — the issuer asks the cardholder to authenticate, for example with an OTP or a banking-app approval ([Cards §4](../cards/README.md#4-internal-working)).
* **Redirect** — net banking sends the customer to the bank's login page.
* **UPI intent** — the app opens the customer's UPI app to approve with their UPI PIN ([UPI](../upi/README.md)).
* **UPI collect** — the customer approves a request that appears inside their UPI app.

The gateway returns a **next action** describing what the client must do. The client performs it, and when the customer comes back, it asks for status.

<!-- diagram: diagrams/07-next-action.mmd -->
```mermaid
flowchart TB
    C["confirm attempt"] --> Q{"result"}
    Q -->|"approved"| OK["done · wait for webhook"]
    Q -->|"declined"| F["show reason ·<br/>offer another method"]
    Q -->|"action required"| AR{"which action?"}
    AR --> R["redirect<br/>3-D Secure · net banking"]
    AR --> U["UPI intent<br/>open UPI app"]
    AR --> W["UPI collect<br/>approve in UPI app"]
    R --> S["customer returns →<br/>app polls status"]
    U --> S
    W --> S
```

### The Attempt State Machine

<!-- diagram: diagrams/08-attempt-states.mmd -->
```mermaid
flowchart TB
    Cr["created"] --> AA["action required<br/>3DS · UPI · redirect"]
    Cr --> Pr["processing"]
    AA --> Pr
    AA --> Ex["expired"]
    Pr --> Su["succeeded"]
    Pr --> De["declined"]
    Pr --> Un["unknown · timeout"]
    Un --> Su
    Un --> De
```

* **action required** waits for the customer; if they never act, the attempt **expires** after a window (for example 10–15 minutes, illustrative; it depends on the method).
* **unknown** is entered when a connector call times out. It is never treated as declined.
* Final states — succeeded, declined, expired — never change. Refunds are separate objects ([Payment System §16](../../08-system-design/payment-system/README.md#16-fintech-example)).

### Timeouts and Status Inquiry

When a connector call times out, the bank may or may not have approved the payment. The gateway marks the attempt **unknown** and asks the bank later with a **status inquiry** (most bank and UPI APIs provide one, keyed by the transaction reference the gateway sent).

<!-- diagram: diagrams/09-status-inquiry.mmd -->
```mermaid
flowchart TB
    T["connector call times out"] --> U["attempt → UNKNOWN"]
    U --> Q1["status inquiry after 5 s"]
    Q1 -->|"still unknown"| Q2["inquiry after 30 s, 2 min, 10 min…"]
    Q1 -->|"final"| F["succeeded / declined"]
    Q2 -->|"final"| F
    Q2 -->|"never resolved"| R["settlement file /<br/>reconciliation decides"]
    F --> W["webhook to merchant"]
```

The schedule shown is illustrative. The rule is not: **a gateway never sends a second authorization to find out whether the first worked.** That's how customers get charged twice. Volume 8's [Reliability](../../08-system-design/reliability/README.md#8-error-budgets-and-capacity-for-failure) chapter introduces unknown outcomes; [Retry](../retry/README.md) covers retry policies for payments in depth.

### Webhook Dispatch

When an order changes state, the orchestrator writes an **outbox** row in the same database transaction as the state change. A separate dispatcher reads the outbox, signs each event, and POSTs it to the merchant's URL, retrying with backoff until it gets a `2xx`.

<!-- diagram: diagrams/11-webhook-dispatch.mmd -->
```mermaid
flowchart TB
    E["state change<br/>payment.captured"] --> OB["outbox row written<br/>in the same transaction"]
    OB --> Q["delivery queue"]
    Q --> D["POST to merchant URL<br/>signed · event id"]
    D -->|"2xx"| OK["delivered"]
    D -->|"error / timeout"| RB["retry later with backoff<br/>1 min, 5 min, 30 min…"]
    RB --> D
    RB -->|"gives up"| DLQ["dead letter + dashboard<br/>merchant polls status API"]
```

The **outbox pattern** guarantees that if the state change committed, an event will eventually be sent; if it rolled back, no event exists. Writing the state and then calling the merchant directly would lose events whenever the process crashed between the two.

Merchant-side handling — signature checks, deduplication by event ID — is in [Payment System §4](../../08-system-design/payment-system/README.md#4-internal-working) and [Merchant Integration](../merchant-integration/README.md).

### Merchant Isolation

A gateway is **multi-tenant**: thousands of merchants share it. One merchant's flash sale must not slow down everyone else.

<!-- diagram: diagrams/12-tenant-isolation.mmd -->
```mermaid
flowchart TB
    R["incoming requests"] --> K["identify merchant<br/>from API key"]
    K --> L{"within merchant's<br/>rate limit?"}
    L -->|"no"| X["429 Too Many Requests<br/>Retry-After"]
    L -->|"yes"| P["shared pool"]
    L -->|"flash-sale merchant"| H["dedicated pool<br/>bulkhead"]
    P --> ORC["orchestrator"]
    H --> ORC
```

Per-merchant rate limits, separate worker pools (**bulkheads**) for very large merchants, and per-connector circuit breakers keep failures local.

---

## 5. Gateway Data Representation

### The Order

| Field | Example | Notes |
| ----- | ------- | ----- |
| `id` | `ord_7781` | Gateway's ID |
| `merchant_id` | `m_eduverse` | From the secret key |
| `merchant_reference` | `course-42-student-S` | The merchant's own ID, used for reconciliation |
| `amount_minor` | `125000` | ₹1,250.00 in paise; never changes |
| `currency` | `INR` | ISO 4217 |
| `status` | `created` / `paid` / `expired` | Derived from attempts |
| `paid_by_attempt` | `att_3` | At most one |
| `idempotency_key` | merchant UUID | Unique per merchant |
| `expires_at` | server time | After this, no new attempts |

### The Attempt

| Field | Example | Notes |
| ----- | ------- | ----- |
| `id` | `att_3` | |
| `order_id` | `ord_7781` | |
| `method` | `upi` / `card` / `netbanking` | |
| `instrument` | `tok_9f…` or VPA | Token, never a raw card number |
| `connector` | `acq_b` | Chosen by the router |
| `gateway_txn_ref` | `PF2412040001` | Sent to the bank; used for inquiry and reconciliation |
| `status` | `succeeded` | From the state machine |
| `normalized_code` | `INSUFFICIENT_FUNDS` | Gateway-wide code |
| `raw_code` | `51` | Bank's code, kept for debugging |
| `bank_reference` | RRN / UTR | Bank's reference for this transaction |

> **Clarification:** The **RRN** (retrieval reference number) is a reference used in card transactions; the **UTR** (unique transaction reference) is used for bank transfers and UPI in India. Both let the gateway match its records to the bank's.

### The Normalized Outcome

Every connector returns exactly one of these, whatever the bank sent:

| Outcome | Meaning | Merchant action |
| ------- | ------- | --------------- |
| `Approved(bankRef)` | Bank approved | Wait for webhook, fulfil |
| `Declined(reason)` | Bank refused | Show reason, offer another method |
| `ActionRequired(action)` | Customer must act | Perform the next action |
| `Unknown` | No answer | Show "confirming", gateway inquires |

### Runtime Caveats

* **JVM (Kotlin backend or Android):** model outcomes as a `sealed interface` so `when` is exhaustive and the compiler forces every caller to handle `Unknown`.
* **Dart VM (Flutter):** a `sealed class` with `switch` expressions gives the same exhaustiveness; avoid `dynamic` JSON maps leaking past the API layer.
* **Swift:** an `enum` with associated values; value semantics mean an outcome passed between threads can't be mutated underneath you.
* **JavaScript / Hermes (React Native):** use a discriminated union (`{ kind: 'declined', reason }`) so TypeScript narrows each case.

---

## 6. Step-by-Step Execution

A student buys the ₹1,250 course. Their card is declined, then UPI times out, then a second UPI attempt succeeds — and a late answer for the timed-out one arrives too.

**Step 1 — create order.** The app calls EduVerse's backend: `POST /checkout {course: 42}`. The backend looks up the price (₹1,250), generates idempotency key `K-81`, and calls PayFlow: `POST /orders {amount_minor: 125000, currency: INR, merchant_reference: course-42-S, idempotency_key: K-81}` with its secret key. PayFlow creates `ord_7781` in state **created** and returns it with a client token.

**Step 2 — first attempt, card.** The app's PayFlow SDK collects the card into the vault (getting `tok_9f`) and confirms. PayFlow creates `att_1`, the risk check passes, the router picks acquirer A, and its connector sends an authorization. The issuer replies with response code `51`. The connector normalizes it to `Declined(INSUFFICIENT_FUNDS)`. `att_1` → **declined**.

**Step 3 — app shows the decline.** The SDK returns the normalized reason. The app shows "Not enough balance on this card — try another method" and keeps the order open. No new order is created.

**Step 4 — second attempt, UPI.** The student picks UPI. PayFlow creates `att_2`, returns a next action `UpiIntent(upi://pay?…)`, and the app opens the student's UPI app. The student approves with their PIN. PayFlow's UPI connector waits for the bank's response — and the call times out. `att_2` → **unknown**.

**Step 5 — app waits honestly.** The app returns from the UPI app and asks for the order's status. The order is still unpaid, with one attempt unknown. The app shows "Confirming your payment…" with an option to try again.

**Step 6 — third attempt.** The student, impatient, taps "Try again" and approves a new UPI request. `att_3` → **succeeded** with UTR `4123…`. PayFlow sets `ord_7781.paid_by_attempt = att_3`, posts ledger entries, writes the `order.paid` outbox event, and blocks further attempts.

**Step 7 — webhook.** The dispatcher sends `order.paid` to EduVerse's backend, which verifies the signature, records the event ID and unlocks the course. The app's next status poll shows **paid**.

**Step 8 — late success.** Two minutes later, the status inquiry for `att_2` returns: approved. The student was debited twice. Because `ord_7781` is already paid by `att_3`, the orchestrator marks `att_2` as **succeeded, refund required** and creates an automatic refund. The student sees a refund notice; EduVerse's books show one sale.

**Step 9 — reconciliation.** The next morning, the UPI bank's settlement file lists both `att_2` and `att_3`, and the refund appears in a later file. All three match the ledger.

> **Note:** Step 8 is why the order/attempt split exists. Without it, the late success would either be lost (the student is never refunded) or would mark the order "paid" a second time.

---

## 7. Latency and Timeout Budgets

### Where the Time Goes

<!-- diagram: diagrams/10-latency-budget.mmd -->
```mermaid
flowchart TB
    APP["app → merchant → gateway<br/>client timeout ≈ 30 s"] --> GWB["gateway internal<br/>auth · idem · risk ≈ 50 ms"]
    GWB --> CON["connector → acquirer<br/>timeout ≈ 20 s"]
    CON --> NET["network → issuer<br/>issuer decision"]
    NET --> RULE["rule: inner timeout <<br/>outer timeout, so the gateway<br/>answers before the app gives up"]
```

All numbers in this diagram are illustrative. What's not illustrative is the rule: **timeouts must nest**. Each inner call must time out sooner than the caller that's waiting for it, with room left for the caller to record the outcome and respond.

If the connector's timeout (20 s) were *longer* than the app's (15 s, say), the app would give up first, show an error, and possibly start a new attempt — while the first attempt might still succeed. That's how duplicate debits happen.

### Why Payment Latency Is Different

A normal API call does all its work in the server's own systems, so it can take milliseconds. A payment authorization crosses the gateway, an acquirer, a card network and an issuer — four organizations, usually in different data centres. Each adds network round trips and its own processing.

* **Best case:** a card approved without 3-D Secure, or a UPI payment approved quickly, completes in a few seconds end to end (approximate).
* **Worst case:** the customer must act (OTP, UPI PIN) — now the time is human time, potentially minutes — or a bank is slow and the call times out, leaving the attempt **unknown** until an inquiry resolves it.

### How Many Attempts Does an Order Need?

If each attempt independently succeeds with probability *p*, the probability an order is paid within *k* attempts is:

```
P(paid within k attempts) = 1 − (1 − p)^k
```

With *p* = 0.80 (illustrative):

| Attempts *k* | P(paid) |
| -----------: | ------: |
| 1 | 80.0% |
| 2 | 96.0% |
| 3 | 99.2% |

> **Simplified model:** Real attempts aren't independent — a customer with no balance will be declined every time, and a bank outage fails every attempt routed to it. That's why the gateway's response must tell the app *why* an attempt failed: "try another method" helps after insufficient funds; "try again in a minute" helps after an issuer outage.

---

## 8. Throughput, Data and Cost

### Throughput

| Quantity | Illustrative value |
| -------- | -----------------: |
| Normal peak | 2,000 attempts/s |
| Festival sale peak | 20,000 attempts/s |
| Attempts per order (average) | 1.3 |
| Webhook deliveries per paid order (incl. retries) | ≈ 1.1 |
| Status inquiries per unknown attempt | 1–5 |

Two things dominate capacity:

* **Connections to banks are the bottleneck**, not the gateway's own CPU. Each connector holds a limited pool of connections and a bank-agreed rate; a burst must queue or be routed elsewhere.
* **Attempts waiting on humans** (3-D Secure, UPI approvals) don't use threads if the orchestrator is asynchronous: an attempt in **action required** is just a database row with an expiry time.

### Data

The order and attempt tables need strong consistency (ACID transactions), so they live in a relational database, typically sharded by merchant ([Scalability §16](../../08-system-design/scalability/README.md#16-fintech-example)). Raw bank requests and responses are logged (with card data removed) for disputes and debugging, and kept for the retention period the gateway's contracts and regulations require.

### Fees

The gateway earns a fee per successful payment, often called the **MDR** (merchant discount rate) — a percentage, sometimes plus a fixed amount, that is deducted before settlement. Different methods carry different fees, and some methods may have regulated or zero MDR in some markets, so fee tables vary by method and change over time.

With an illustrative 2% fee on ₹1,250:

| Item | Paise |
| ---- | ----: |
| Customer pays | 125,000 |
| Gateway fee (2%) | 2,500 |
| Merchant receives | 122,500 |

Fees are always computed in **integer minor units** with an explicit rounding rule ([Payment System §5](../../08-system-design/payment-system/README.md#5-payment-representation)).

---

## 9. Advantages and Risks

**Advantages of using a gateway:**

* One integration for many methods and banks.
* Card data stays in the gateway's vault, so merchants handle far less sensitive data.
* Bank quirks and error codes are normalized into a few clear outcomes.
* Failover across acquirers and banks without merchant changes.
* Webhooks, status APIs and settlement reports come built in.

**Risks and failure modes:**

* **Secret keys in apps** — anyone can extract them and issue refunds or read data.
* **Client-set amounts** — if the app sends the amount, a modified app pays ₹1.
* **Timeouts treated as declines** — customers retry and get debited twice.
* **One order, many successes** — without an "at most one success" check, late approvals become silent double charges.
* **Unmapped bank codes** — a new code falls into "other" and customers see a generic error, or worse, an approval is misread as a decline.
* **Lost webhooks** — calling merchants directly instead of through an outbox loses events on crashes.
* **Noisy neighbours** — one merchant's spike exhausts shared pools without rate limits and bulkheads.
* **Gateway concentration** — a merchant with a single gateway goes down with it ([Payment Routing](../payment-routing/README.md)).

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Normalizing two acquirers' responses into one outcome type:

```kotlin
/** The only outcomes the orchestrator ever sees, whatever the bank sent. */
sealed interface Outcome {
    data class Approved(val bankRef: String) : Outcome
    data class Declined(val reason: Reason) : Outcome
    data object Unknown : Outcome
}

enum class Reason(val message: String, val retryLater: Boolean) {
    INSUFFICIENT_FUNDS("Not enough balance. Try another method.", false),
    DO_NOT_HONOR("Your bank declined this payment.", false),
    EXPIRED_CARD("This card has expired.", false),
    ISSUER_UNAVAILABLE("Your bank is unavailable. Try again shortly.", true),
    OTHER("Payment declined.", false),
}

/** A raw bank response; a null code means the call timed out. */
data class RawResponse(val code: String?, val bankRef: String?)

/** Translates one acquirer's responses into [Outcome]s. */
fun interface Normalizer {
    fun normalize(raw: RawResponse): Outcome
}

/** Acquirer A speaks ISO 8583-style two-digit codes. */
val acquirerA = Normalizer { raw ->
    when (raw.code) {
        null -> Outcome.Unknown
        "00" -> raw.bankRef?.let { Outcome.Approved(it) } ?: Outcome.Unknown
        "51" -> Outcome.Declined(Reason.INSUFFICIENT_FUNDS)
        "05" -> Outcome.Declined(Reason.DO_NOT_HONOR)
        "54" -> Outcome.Declined(Reason.EXPIRED_CARD)
        "91" -> Outcome.Declined(Reason.ISSUER_UNAVAILABLE)
        else -> Outcome.Declined(Reason.OTHER)
    }
}

/** Acquirer B speaks JSON with string codes. */
val acquirerB = Normalizer { raw ->
    when (raw.code) {
        null -> Outcome.Unknown
        "SUCCESS" -> raw.bankRef?.let { Outcome.Approved(it) } ?: Outcome.Unknown
        "INSUFFICIENT_BALANCE" -> Outcome.Declined(Reason.INSUFFICIENT_FUNDS)
        "CARD_EXPIRED" -> Outcome.Declined(Reason.EXPIRED_CARD)
        "BANK_DOWN" -> Outcome.Declined(Reason.ISSUER_UNAVAILABLE)
        else -> Outcome.Declined(Reason.OTHER)
    }
}

fun describe(o: Outcome): String = when (o) {
    is Outcome.Approved -> "approved, ref ${o.bankRef}"
    is Outcome.Declined -> "declined: ${o.reason.message} (retry later: ${o.reason.retryLater})"
    Outcome.Unknown -> "unknown, start status inquiry"
}

fun main() {
    println(describe(acquirerA.normalize(RawResponse("00", "RRN4471"))))       // approved, ref RRN4471
    println(describe(acquirerA.normalize(RawResponse("51", null))))            // declined: Not enough balance. Try another method. (retry later: false)
    println(describe(acquirerB.normalize(RawResponse("BANK_DOWN", null))))     // declined: Your bank is unavailable. Try again shortly. (retry later: true)
    println(describe(acquirerB.normalize(RawResponse(null, null))))            // unknown, start status inquiry
    println(describe(acquirerA.normalize(RawResponse("00", null))))            // unknown, start status inquiry
}
```

What happens internally:

* `Outcome` is a `sealed interface`, so the `when` in `describe` is checked for exhaustiveness at compile time. Add a new outcome and every caller that doesn't handle it stops compiling.
* `Normalizer` is a `fun interface`, so each acquirer's mapping is a lambda. On the JVM each becomes a small object holding the `when` logic; a `when` over strings compiles to a `hashCode` switch plus `equals` checks.
* A timeout (`code == null`) becomes `Unknown`, never `Declined`.
* An "approved" response with no bank reference is also treated as `Unknown`: without a reference, the gateway can't reconcile it, so it inquires rather than trusting it.
* Unrecognized codes fall into `OTHER`. In production that branch also emits a metric tagged with the connector and raw code, so new codes are noticed and mapped.

---

## 11. Dart Example

Enforcing "at most one successful attempt per order":

```dart
enum AttemptStatus { processing, unknown, succeeded, declined }

class Attempt {
  Attempt(this.id, this.method);
  final String id;
  final String method;
  AttemptStatus status = AttemptStatus.processing;

  bool get isFinal =>
      status == AttemptStatus.succeeded || status == AttemptStatus.declined;
}

class Order {
  Order(this.id, this.amountMinor);
  final String id;
  final int amountMinor; // fixed when the order is created, never changed
  final List<Attempt> attempts = [];
  String? paidBy; // the one attempt that paid the order
  final List<String> toRefund = []; // successes that arrived after the order was paid

  /// Starts a new attempt, or returns null if the order is already paid.
  Attempt? startAttempt(String method) {
    if (paidBy != null) return null;
    final attempt = Attempt('${id}_a${attempts.length + 1}', method);
    attempts.add(attempt);
    return attempt;
  }

  /// Applies a bank result. Final attempts never change.
  void onResult(String attemptId, AttemptStatus result) {
    final attempt = attempts.firstWhere((a) => a.id == attemptId);
    if (attempt.isFinal) return;
    attempt.status = result;
    if (result != AttemptStatus.succeeded) return;
    if (paidBy == null) {
      paidBy = attempt.id;
    } else {
      toRefund.add(attempt.id); // second success: refund it automatically
    }
  }
}

void main() {
  final order = Order('ord_7781', 125000);
  final upi = order.startAttempt('upi')!;
  order.onResult(upi.id, AttemptStatus.unknown); // bank call timed out
  final card = order.startAttempt('card')!;
  order.onResult(card.id, AttemptStatus.succeeded);
  order.onResult(upi.id, AttemptStatus.succeeded); // late answer for the first attempt

  print(order.paidBy); // ord_7781_a2
  print(order.toRefund); // [ord_7781_a1]
  print(order.startAttempt('upi')); // null
}
```

What happens internally:

* `Order` keeps a list of `Attempt` objects on the Dart heap; each attempt is a small object with a mutable `status`.
* `onResult` ignores results for attempts already in a final state, so a duplicate bank callback is harmless.
* The first success sets `paidBy`. A later success doesn't overwrite it; it goes into `toRefund`, which a background job turns into refund requests.
* `startAttempt` returns `null` once the order is paid, so the app can't start a fourth attempt.
* On a real server these checks run inside one database transaction, with `paid_by_attempt` updated using a conditional write (`WHERE paid_by_attempt IS NULL`), so two concurrent successes can't both win.

---

## 12. Android Example

A checkout `ViewModel` that creates the order once, performs next actions and never decides success locally:

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.io.IOException
import java.util.UUID
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface NextAction {
    data object None : NextAction
    data class Redirect(val url: String) : NextAction   // 3-D Secure or net-banking page
    data class UpiIntent(val uri: String) : NextAction  // open the customer's UPI app
}

data class CreatedOrder(val orderId: String, val clientToken: String)

enum class OrderStatus { PENDING, PAID, FAILED }

/** Calls to EduVerse's backend and the gateway SDK. The app never holds a secret key. */
interface CheckoutApi {
    suspend fun createOrder(courseId: String, idempotencyKey: String): CreatedOrder
    suspend fun confirm(order: CreatedOrder, method: String): NextAction
    suspend fun status(orderId: String): OrderStatus
}

sealed interface CheckoutUi {
    data object Idle : CheckoutUi
    data object Working : CheckoutUi
    data class PerformAction(val action: NextAction) : CheckoutUi
    data object Confirming : CheckoutUi
    data class Finished(val paid: Boolean) : CheckoutUi
}

class CheckoutViewModel(private val api: CheckoutApi) : ViewModel() {
    private val _ui = MutableStateFlow<CheckoutUi>(CheckoutUi.Idle)
    val ui: StateFlow<CheckoutUi> = _ui.asStateFlow()

    private val idempotencyKey = UUID.randomUUID().toString() // one per checkout screen
    private var order: CreatedOrder? = null

    /** Creates the order (once) and confirms an attempt with the chosen method. */
    fun pay(courseId: String, method: String) {
        if (_ui.value !is CheckoutUi.Idle) return // ignore double taps
        _ui.value = CheckoutUi.Working
        viewModelScope.launch {
            val created = try {
                order ?: api.createOrder(courseId, idempotencyKey).also { order = it }
            } catch (e: IOException) {
                _ui.value = CheckoutUi.Idle // safe to retry: same key returns the same order
                return@launch
            }
            try {
                when (val action = api.confirm(created, method)) {
                    NextAction.None -> confirmWithServer(created.orderId)
                    else -> _ui.value = CheckoutUi.PerformAction(action)
                }
            } catch (e: IOException) {
                confirmWithServer(created.orderId) // the attempt may have gone through
            }
        }
    }

    /** Called when the user returns from the bank page or the UPI app. */
    fun onReturnedFromAction() {
        order?.let { confirmWithServer(it.orderId) }
    }

    private fun confirmWithServer(orderId: String) {
        _ui.value = CheckoutUi.Confirming
        viewModelScope.launch {
            var delayMs = 1_000L
            repeat(8) {
                val status = try { api.status(orderId) } catch (e: IOException) { OrderStatus.PENDING }
                if (status != OrderStatus.PENDING) {
                    _ui.value = CheckoutUi.Finished(paid = status == OrderStatus.PAID)
                    return@launch
                }
                delay(delayMs)
                delayMs = (delayMs * 2).coerceAtMost(16_000L)
            }
            // Still pending: stay in Confirming. Order history updates when the webhook lands.
        }
    }
}
```

What happens internally:

* The `ViewModel` survives configuration changes such as rotation, so the order, idempotency key and in-flight coroutines aren't lost when the Activity is recreated. `viewModelScope` cancels the coroutines when the screen is finally closed.
* `createOrder` is idempotent: a network failure returns the UI to `Idle`, and tapping again sends the same key, so EduVerse's backend returns the same order.
* A failure *after* `confirm` was sent is not shown as an error: the attempt may have reached the bank, so the screen moves to `Confirming` and asks the server.
* The Activity or Compose screen observes `ui`. On `PerformAction(Redirect)` it opens a Custom Tab; on `PerformAction(UpiIntent)` it starts an `Intent.ACTION_VIEW` with the `upi://` URI ([UPI §12](../upi/README.md#12-android-example)). On return it calls `onReturnedFromAction()`.
* `delay` suspends without blocking a thread, so polling costs almost nothing while waiting. `IOException` is caught explicitly instead of using `runCatching`, which would also swallow the `CancellationException` that coroutines use to stop.

---

## 13. Flutter Example

Showing normalized decline reasons and offering the right next step:

```dart
import 'package:flutter/material.dart';

enum DeclineReason { insufficientFunds, expiredCard, issuerUnavailable, other }

/// Holds the checkout state for one order. Only the server decides "paid".
class CheckoutModel extends ChangeNotifier {
  CheckoutModel(this.methods);
  final List<String> methods; // e.g. ['upi', 'card', 'netbanking']
  DeclineReason? lastDecline;
  String? lastMethod;

  void onDeclined(String method, DeclineReason reason) {
    lastMethod = method;
    lastDecline = reason;
    notifyListeners();
  }

  String get message => switch (lastDecline) {
        null => 'Choose a payment method',
        DeclineReason.insufficientFunds => 'Not enough balance. Try another method.',
        DeclineReason.expiredCard => 'This card has expired. Use another card or UPI.',
        DeclineReason.issuerUnavailable => 'Your bank is unavailable. Try again in a minute.',
        DeclineReason.other => 'Payment declined. Try another method.',
      };

  /// After a bank outage, the same method is fine later; otherwise suggest the others first.
  List<String> get suggested {
    final last = lastMethod;
    if (last == null || lastDecline == DeclineReason.issuerUnavailable) return methods;
    return [...methods.where((m) => m != last), last];
  }
}

class MethodPicker extends StatelessWidget {
  const MethodPicker({super.key, required this.model, required this.onPick});
  final CheckoutModel model;
  final void Function(String method) onPick;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: model,
      builder: (context, _) => Column(
        children: [
          Text(model.message),
          for (final m in model.suggested)
            ListTile(title: Text(m.toUpperCase()), onTap: () => onPick(m)),
        ],
      ),
    );
  }
}
```

What happens internally:

* `CheckoutModel` is a `ChangeNotifier`. `onDeclined` updates fields and calls `notifyListeners()`, which marks the `ListenableBuilder` dirty; Flutter rebuilds only that subtree on the next frame.
* The `switch` expression over a nullable enum is exhaustive, so adding a new `DeclineReason` breaks compilation until a message is written for it.
* `suggested` reorders methods using the *reason*, not just the fact of failure: after insufficient funds, a different method is more likely to work; after an issuer outage, the same method may work shortly.
* The model never stores "paid". Success comes from the server's status, as in the Android example.

---

## 14. iOS Example

Performing a redirect next action (3-D Secure or net banking) and returning to the app:

```swift
import AuthenticationServices
import UIKit

/// Opens a bank page and calls back when the bank redirects to eduverse://payment-return.
final class BankRedirect: NSObject, ASWebAuthenticationPresentationContextProviding {
    private var session: ASWebAuthenticationSession?
    private let anchor: ASPresentationAnchor

    init(anchor: ASPresentationAnchor) {
        self.anchor = anchor
    }

    func open(_ url: URL, onReturn: @escaping () -> Void) {
        let session = ASWebAuthenticationSession(url: url, callbackURLScheme: "eduverse") { [weak self] _, _ in
            self?.session = nil
            onReturn() // success, cancel or error: always ask the backend for status
        }
        session.presentationContextProvider = self
        session.prefersEphemeralWebBrowserSession = true
        self.session = session
        session.start()
    }

    func presentationAnchor(for session: ASWebAuthenticationSession) -> ASPresentationAnchor {
        anchor
    }
}
```

What happens internally:

* `ASWebAuthenticationSession` shows the bank page in a system browser sheet and finishes when the page navigates to a URL with the `eduverse` scheme. The app never sees the page's contents, such as an OTP the user types.
* `prefersEphemeralWebBrowserSession` avoids sharing cookies with Safari, so a bank session doesn't linger.
* The completion handler runs whether the user finished, cancelled or the session failed. In every case the app calls `onReturn`, which asks the backend for the order's status; the callback URL itself is only a hint.
* `self.session` keeps a strong reference while the sheet is open (otherwise ARC would release it immediately); the closure captures `self` weakly and clears the reference, so there's no retain cycle.

> **Note:** Gateway SDKs differ in how they present 3-D Secure: some use a native SDK provided for EMV 3-D Secure, some an in-app web view, some `SFSafariViewController`. `ASWebAuthenticationSession` fits flows that end by redirecting to the app's URL scheme. Use whatever your gateway's SDK documents.

---

## 15. React Native Example

Re-checking order status whenever the app returns to the foreground or a return URL arrives:

```tsx
import { useEffect, useRef, useState } from 'react';
import { AppState, Linking } from 'react-native';

type OrderStatus = 'pending' | 'paid' | 'failed';

/** Asks the backend for status on mount, on return to foreground, and on eduverse://payment-return. */
export function useOrderStatus(
  orderId: string | null,
  fetchStatus: (id: string) => Promise<OrderStatus>,
): OrderStatus {
  const [status, setStatus] = useState<OrderStatus>('pending');
  const inFlight = useRef(false);

  useEffect(() => {
    if (!orderId) return;
    let cancelled = false;

    const check = async () => {
      if (inFlight.current) return; // avoid overlapping requests
      inFlight.current = true;
      try {
        const s = await fetchStatus(orderId);
        if (!cancelled) setStatus(s);
      } catch {
        // offline: keep showing 'pending'
      } finally {
        inFlight.current = false;
      }
    };

    check();
    const appSub = AppState.addEventListener('change', (state) => {
      if (state === 'active') check(); // back from the UPI app or bank page
    });
    const urlSub = Linking.addEventListener('url', () => check());

    return () => {
      cancelled = true;
      appSub.remove();
      urlSub.remove();
    };
  }, [orderId, fetchStatus]);

  return status;
}
```

What happens internally:

* `AppState` and `Linking` are native modules; their listeners live on the native side and post events into the JavaScript runtime (Hermes). The cleanup function removes both subscriptions, so an unmounted checkout screen doesn't keep receiving events or call `setStatus` on a dead component.
* The status itself lives in the **JS heap** as a short string; the native side holds only the listener registrations. Nothing payment-sensitive crosses the bridge or JSI.
* `inFlight` is a `useRef`, so it persists between renders without causing re-renders, and stops the foreground event and the URL event from sending two requests at once.
* `fetchStatus` should be stable (wrapped in `useCallback` by the caller); otherwise the effect would resubscribe on every render.

---

## 16. FinTech Example

### PayFlow's Merchant-Facing API Contract

PayFlow designs its API so that the safe path is the easy path:

| Endpoint | Key | Idempotency | Notes |
| -------- | --- | ----------- | ----- |
| `POST /orders` | Secret | Required | Amount, currency, merchant reference |
| `POST /orders/{id}/attempts` | Publishable + client token | SDK-generated | Method and instrument token |
| `GET /orders/{id}` | Secret or client token | n/a (read) | Status, attempts, refunds |
| `POST /orders/{id}/refunds` | Secret | Required | Amount ≤ captured minus prior refunds |
| Webhooks | Signed by PayFlow | Event ID | `order.paid`, `attempt.failed`, `refund.processed` |

### Error Taxonomy

Merchants get a small, stable set of error categories, so their code can react correctly without knowing any bank:

| Category | Example codes | Merchant should |
| -------- | ------------- | --------------- |
| `invalid_request` | missing amount, bad currency | Fix the request; don't retry |
| `authentication` | wrong key | Fix configuration; don't retry |
| `idempotency_conflict` | same key, different body | Investigate a bug; don't retry |
| `card_declined` / `payment_declined` | insufficient funds, expired | Show reason; offer another method |
| `rate_limited` | 429 | Retry after `Retry-After` |
| `gateway_unavailable` | 503, timeout | Retry with the same idempotency key |

### Connector Health

Each connector reports success rate, decline mix and latency per bank. A sudden rise in `ISSUER_UNAVAILABLE` from one bank or an unusual drop in approvals feeds the router, which shifts traffic ([Payment Routing](../payment-routing/README.md)), and alerts on-call engineers.

---

## 17. EdTech Example

| EduVerse scenario | Gateway design |
| ----------------- | -------------- |
| Course purchase | Order created on EduVerse's server with the catalogue price; app only confirms |
| Coupon codes | Discount applied on the server before the order is created; the app never sends an amount |
| Parent pays for a child | Order created by the child's account, payment link shared with the parent; the attempt belongs to the parent's device |
| Exam-season spike | EduVerse pre-warns PayFlow; per-merchant limits raised; checkout shows a queue instead of timing out |
| Low-end Android phones | Next actions as lightweight Custom Tabs instead of embedded web views, to save memory |
| School-fee instalments | One order per instalment, each with its own attempts, linked by a plan ID |

The most common EdTech mistake is fulfilling on the app's word. EduVerse unlocks a course only on the `order.paid` webhook (or a server-side status check) — never because the app said "success".

---

## 18. AI Example

* **Decline-reason explanation.** An assistant inside EduVerse can turn `Declined(INSUFFICIENT_FUNDS)` into a friendly suggestion ("UPI from another bank account usually works"), but it must work from the normalized reason and never see card numbers or raw bank messages that might contain personal data.
* **Smart method ordering.** A model can learn which method a student is most likely to complete (based on past successes, device and bank health) and show it first. The gateway still validates everything; the model only orders the list.
* **Anomaly detection on connectors.** Time-series models watch each connector's approval rate and latency, catching a degrading bank minutes before fixed thresholds would.
* **AI agents that pay.** If an AI agent buys a course for a user, it should use the same create-on-server flow, with explicit user confirmation of amount and merchant and a spending limit enforced by the server — never a stored secret key or card number in the agent's context.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing a developer-first payments API, you would separate the object that fixes the amount from the attempts to pay it, and return explicit next actions for customer authentication. |
| **Adyen** | If designing a gateway that connects directly to many card networks and local methods, you would invest heavily in connector normalization and per-connector health metrics. |
| **Razorpay** | If designing a gateway for Indian merchants, you would treat UPI, cards and net banking as first-class methods behind one order API, with automatic refunds for late duplicate successes. |
| **Juspay** | If designing a layer that sits in front of several gateways, you would normalize each gateway's outcomes the same way a gateway normalizes banks. |
| **Cashfree** | If designing a gateway alongside payouts, you would share the outbox-based webhook dispatcher across both products. |
| **Paytm** | If designing a gateway that also runs a wallet, you would keep the wallet as one connector among many, so routing and normalization stay uniform. |

---

## 20. Architecture Insight

A Staff Engineer sees a gateway as **a translator with a ledger attached**: its value is turning chaotic external behaviour into a small set of trustworthy internal states.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Who confirms | Client confirms with a scoped token | Server confirms everything (simpler, but more round trips for next actions) |
| Normalization | Few outcome categories, easy for merchants | Many detailed codes, more precise but harder to use |
| Timeouts | Short — fast answers, more unknowns | Long — fewer unknowns, slower failures |
| Connector design | Shared generic connector | Bespoke per bank, more code but exact behaviour |
| Tenancy | Fully shared pools | Bulkheads per large merchant |

How experienced teams apply this:

* **One state machine, many connectors.** Bank quirks stop at the connector boundary.
* **Unknown is a first-class state**, resolved by inquiry and reconciliation, with dashboards for unknowns older than a threshold.
* **Server-fixed amounts, scoped client tokens**, no secret keys on devices.
* **Outbox for every event**, so state and notifications never disagree.
* **Mapping tables as monitored configuration**, with alerts on unrecognized codes.

Experienced engineers ask:

> "If this bank answered late, twice, or with a code we've never seen, would the order still end up in exactly one correct state?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's mobile team wants to ship checkout quickly. One developer proposes calling PayFlow's API directly from the app, using the merchant secret key stored in the app's configuration. Another proposes having EduVerse's backend create orders, while the app uses PayFlow's SDK with a publishable key and a per-order client token.

**Should the team:**

* **Option A** — Call the gateway directly from the app with the secret key, sending the amount from the app?
* **Option B** — Create orders on EduVerse's server with the secret key, and let the app confirm attempts with a publishable key and client token?

<!-- diagram: diagrams/13-confirm-decision.mmd -->
```mermaid
flowchart TB
    Start["EduVerse checkout<br/>cards + UPI + net banking"] --> A
    Start --> B
    subgraph A["Option A — app calls gateway<br/>with merchant secret key"]
        A1["fast to build"] --> A2["secret key extractable<br/>from the app binary"]
    end
    subgraph B["Option B — server creates,<br/>SDK confirms with client token"]
        B1["amount fixed on server"] --> B2["app holds only a<br/>publishable key + token"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A saves a backend endpoint, but it ships the most powerful credential EduVerse has inside every copy of the app. Anyone who unpacks the APK or IPA can read it and issue refunds to themselves, list every customer's payments, or create orders for any amount. Because the amount comes from the app, a modified app can pay ₹1 for a ₹1,250 course. Rotating the leaked key breaks every installed copy of the app at once.

Option B costs one extra backend call per checkout. In return, the amount is fixed by EduVerse's server from its own catalogue, the app holds only a publishable key that can't refund or read data, and the client token works only for one order for a short time. Fulfilment happens on the signed webhook, so even a fully compromised app can't unlock courses without paying.

Production systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [Payment System](../../08-system-design/payment-system/README.md) | End-to-end payment design: ledgers, webhooks, reconciliation |
| [Reliability](../../08-system-design/reliability/README.md) | Timeouts, retries, circuit breakers, bulkheads |
| ISO 8583 | The card-message standard most acquirer connectors speak |

---

## Chapter Summary

* A payment gateway gives merchants one API in front of many banks, networks and methods, and turns their varied responses into a few clear outcomes.
* Inside, an orchestrator owns the payment state machine; connectors translate per bank; a vault holds card data; a router picks the path; a ledger and webhook dispatcher record and announce results.
* Model payments as **orders** (fixed amount) with **attempts** (each try); at most one attempt may succeed, and late duplicate successes are refunded automatically.
* Create orders on the server with the secret key; confirm on the client with a publishable key and a scoped client token.
* Next actions — 3-D Secure, redirects, UPI intent and collect — mean many payments finish asynchronously, so clients always end by asking the server for status.
* Timeouts must nest, and a timed-out bank call is **unknown**, resolved by status inquiry and reconciliation, never by charging again.
* Outboxes, per-merchant limits and per-connector health keep events reliable and failures local.

**Next chapters:** [Cards](../cards/README.md) · [UPI](../upi/README.md) · [Idempotency](../idempotency/README.md)

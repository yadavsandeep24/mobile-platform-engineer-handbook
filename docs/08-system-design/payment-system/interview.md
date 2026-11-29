# Payment System — Interview Questions

## Beginner

1. Who are the parties involved in a card payment?
2. What's the difference between authorization, capture, and settlement?
3. What is an idempotency key?
4. Why should money never be stored as a floating-point number?
5. Why shouldn't an app decide on its own that a payment succeeded?

## Intermediate

1. Describe a UPI intent payment flow end to end.
2. Why model payments as a state machine?
3. What is a double-entry ledger, and why use one?
4. How should webhooks be received safely?
5. What is reconciliation, and what problems does it catch?

## Senior

1. How do you handle a payment whose bank call timed out?
2. How do you achieve exactly-once effects when every hop may repeat messages?
3. How do refunds work in a ledger-based system, and what must be checked?
4. How do tokenization and PCI DSS affect mobile app design?
5. How would you design a checkout to survive a festival sale at 10× normal traffic?

## Staff Engineer

1. Design PayFlow's payment platform: APIs, data model, and guarantees.
2. Design subscription billing with recurring payments, retries, and grace periods.
3. Reconciliation shows 0.05% of yesterday's payments unmatched. How do you investigate and prevent recurrence?

---

# Model Interview Answers

## Beginner

### Q1. Who are the parties involved in a card payment?

**Answer**

The customer (cardholder); the merchant selling something; the payment gateway or payment service provider (PSP) that the merchant integrates with; the acquirer (the merchant's bank, which processes card payments for the merchant); the card network (such as Visa, Mastercard, or RuPay), which routes messages; and the issuer (the customer's bank), which approves or declines and later sends the funds. Each keeps its own records, which is why reconciliation is needed.

---

### Q2. What's the difference between authorization, capture, and settlement?

**Answer**

Authorization asks the issuer to approve the payment and reserve the funds on the customer's account. Capture is the merchant's request to actually collect the authorized amount — immediately for digital goods, or later, for example when an order ships. Settlement is the actual movement of money between banks to the merchant's account, usually in batches a day or more later, minus fees. A payment can be authorized but never captured, in which case the hold eventually expires.

---

### Q3. What is an idempotency key?

**Answer**

An idempotency key is a unique value the client generates for one logical operation, such as one checkout attempt, and sends with every retry of that operation. The server records the key with the result of the first request; when the same key arrives again, it returns the original result instead of performing the operation again. It makes retries after timeouts safe, so a customer can't be charged twice because of a network problem.

---

### Q4. Why should money never be stored as a floating-point number?

**Answer**

Binary floating-point numbers can't represent most decimal fractions exactly — 0.1 + 0.2 gives 0.30000000000000004 — so calculations accumulate rounding errors, and comparisons and totals become wrong. Money should be stored as integers in the smallest currency unit (paise, cents) together with a currency code, or in an exact decimal type, with rounding rules applied explicitly and consistently.

---

### Q5. Why shouldn't an app decide on its own that a payment succeeded?

**Answer**

The client is untrusted and unreliable: responses can be lost, results returned by other apps (like a UPI app) can be missing or wrong, a pending payment can still fail, and a modified app can fake a success. If fulfillment depended on the app's claim, customers could get goods without paying or see wrong statuses. The app should ask the backend, which decides based on verified callbacks from the payment provider, and simply display that status.

---

## Intermediate

### Q1. Describe a UPI intent payment flow end to end.

**Answer**

The merchant app asks its backend to create a payment (with an idempotency key); the backend registers it with the PSP and returns a UPI intent URI containing the payee, amount, and transaction reference. The app opens the customer's UPI app with that intent; the customer approves with their UPI PIN; the UPI app's PSP sends the request through NPCI to the customer's bank, which debits the account; the result flows back through NPCI to the merchant's PSP, which notifies the merchant backend by callback. The merchant app, on returning from the UPI app, asks its backend for the payment's status and shows it.

---

### Q2. Why model payments as a state machine?

**Answer**

A payment passes through well-defined stages — created, pending, authorized, captured, settled, failed, refunded — and only some transitions make sense. An explicit transition table makes the rules enforceable: invalid or backward transitions (a late "pending" after "succeeded") are rejected, duplicate events become harmless, and every transition can be recorded with its cause for auditing. It also makes unknown states explicit, so a timeout becomes "unknown" rather than an implicit failure.

---

### Q3. What is a double-entry ledger, and why use one?

**Answer**

In a double-entry ledger, every movement of money is recorded as two or more entries — debits and credits to different accounts — whose totals are equal, so the ledger always sums to zero. Balances are computed from entries rather than stored and edited directly. This makes errors visible (unbalanced postings are rejected), provides a complete, immutable audit trail explaining every balance, and makes corrections and refunds explicit new entries rather than silent edits.

---

### Q4. How should webhooks be received safely?

**Answer**

Verify authenticity: check the HMAC signature computed over the payload and timestamp with the shared secret, and reject timestamps outside a small window to prevent replays. Deduplicate by event ID, because providers deliver at least once. Apply the effect — a state transition plus ledger entries — in one database transaction together with recording the event ID, and ignore events that aren't valid forward transitions. Respond with 2xx quickly and move slow work to a queue, so the sender doesn't time out and resend. Don't trust webhook data beyond what's needed; fetch the object from the API if in doubt.

---

### Q5. What is reconciliation, and what problems does it catch?

**Answer**

Reconciliation compares the internal ledger with external records — settlement files and reports from banks, PSPs, and networks — matching transactions by reference, amount, and date. It catches payments the bank settled but the system still shows as pending or failed (missed callbacks), payments marked successful that never settled, amount mismatches, duplicate settlements, and missing fees or chargebacks. Mismatches are investigated and corrected with new ledger entries. It's the safety net that guarantees books match reality.

---

## Senior

### Q1. How do you handle a payment whose bank call timed out?

**Answer**

Mark it as unknown, not failed, because the bank may have processed it. Show the user "Confirming your payment" rather than an error, and prevent a new payment for the same order (reuse the idempotency key). Resolve the outcome by querying the bank or PSP status API with the original transaction reference, with backoff, and by accepting the eventual callback. Once final, update the state machine and ledger, and notify the user and merchant. Escalate payments that stay unknown beyond a threshold to operations, and ensure reconciliation catches any that slip through. Never send a new debit to "check".

---

### Q2. How do you achieve exactly-once effects when every hop may repeat messages?

**Answer**

Accept at-least-once delivery and make every receiver idempotent. Each operation carries a stable unique key: client idempotency keys for payment creation and refunds, transaction references for bank requests, and event IDs for callbacks and webhooks. The receiver checks and records the key in the same database transaction that applies the effect — with a unique constraint — so a duplicate either finds the existing record or fails the constraint and returns the original result. State machines reject transitions that have already happened. The combination — at-least-once delivery plus idempotent processing — produces exactly-once effects.

---

### Q3. How do refunds work in a ledger-based system, and what must be checked?

**Answer**

A refund is its own object with an idempotency key and state machine, linked to the original payment. When it succeeds at the provider, the system posts new ledger entries reversing the money flow (debit merchant payable and fees as applicable, credit the customer funds account); the original entries are never modified. Checks: the payment must be captured or settled; the sum of all refunds can't exceed the captured amount (enforced under a lock or with a constraint to prevent concurrent over-refunding); currency matches; and partial refunds are tracked. Refunds also have unknown outcomes and need status resolution and reconciliation.

---

### Q4. How do tokenization and PCI DSS affect mobile app design?

**Answer**

PCI DSS imposes strict security requirements on any system that stores, processes, or transmits card numbers. Apps avoid that scope by never handling raw card data: card details go directly from the PSP's SDK or hosted fields to the PSP, which returns a token, and wallets like Apple Pay and Google Pay return encrypted tokens. The app and the merchant backend handle only tokens. The app must not log card fields, must prevent screenshots or caching where required, and must use the PSP's components for 3-D Secure authentication. This dramatically reduces both compliance burden and breach risk.

---

### Q5. How would you design a checkout to survive a festival sale at 10× normal traffic?

**Answer**

Keep the synchronous path minimal: create payment (idempotent), call the PSP, return. Move receipts, notifications, analytics, and merchant webhooks to queues. Pre-scale stateless services and database capacity ahead of the event, shard payments by merchant, and isolate the largest merchants. Protect dependencies with timeouts, circuit breakers, and bulkheads per bank and gateway, with routing that shifts traffic away from degraded banks. Make clients well-behaved: idempotency keys, jittered retries, and "confirming" states for unknown outcomes. Load-test at the target peak, rehearse failovers, prepare load-shedding priorities (payments first), and monitor success rate per bank and method in real time.

---

## Staff Engineer

### Q1. Design PayFlow's payment platform: APIs, data model, and guarantees.

**Answer**

APIs: create payment (requires an idempotency key, amount in minor units, currency, order reference), get payment, capture, refund (idempotent), and signed webhooks with event IDs, plus settlement reports. Data model: payments with explicit states and transition history; refunds as separate objects; a double-entry, append-only ledger with accounts per merchant and internal accounts for fees and funds in transit; idempotency records; and processed-event records. Guarantees: exactly-once effects through idempotency at every hop, forward-only state transitions, balanced ledger postings in the same transaction as state changes, unknown outcomes resolved by status checks, and daily reconciliation with external files. Operationally: per-bank routing with health checks, observability of success rates by method and bank, SLOs on payment success and latency, and audit trails for every change.

---

### Q2. Design subscription billing with recurring payments, retries, and grace periods.

**Answer**

Model subscriptions (plan, status, current period, next billing date) separately from invoices and payments. A scheduler creates an invoice for each period and attempts payment through a stored mandate (UPI AutoPay, card on file) with an idempotency key per invoice attempt, respecting mandate rules such as pre-debit notifications. On failure, classify the decline: retry soft declines on a schedule (for example 1, 3, and 7 days), stop on hard declines, and ask the user to update their payment method. Keep access during a grace period while retries continue, then downgrade or pause. Handle plan changes with proration, cancellations, refunds, and renewal reminders. Every invoice and payment posts to the ledger. Track involuntary churn, recovery rate by decline code, and renewal success.

---

### Q3. Reconciliation shows 0.05% of yesterday's payments unmatched. How do you investigate and prevent recurrence?

**Answer**

Categorize the mismatches: in the ledger but not settled, settled but not in the ledger, amount differences, duplicates, and timing differences (settled in the next file). Look for concentration by bank, method, PSP, time window, or app version — a single bank's outage or a callback endpoint failure usually explains most of it. For each category, fix the data with corrective ledger entries and customer-facing actions (refunds or fulfilling orders), confirm status with the providers' APIs, and find the root cause: missed callbacks, a timeout path that marked payments failed, a parsing bug in the settlement file, or a fee change. Prevent recurrence with status polling for payments stuck in pending, alerts when unmatched rates exceed a threshold per bank, contract tests for settlement file formats, and dashboards showing reconciliation health daily.

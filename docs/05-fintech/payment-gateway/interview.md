# Payment Gateway — Interview Questions

## Beginner

1. What is a payment gateway?
2. How is a gateway different from an acquirer and a card network?
3. Why must the secret key never be shipped inside a mobile app?
4. What is the difference between an order and an attempt?
5. What is a "next action" in a payment flow?

## Intermediate

1. Describe the create-on-server, confirm-on-client checkout flow.
2. What does a connector do, and why is normalization important?
3. Why must timeouts nest across the app, gateway and connector?
4. How does the outbox pattern make webhooks reliable?
5. How does a gateway keep one merchant's spike from hurting others?

## Senior

1. A connector call to a bank times out. What does the gateway do?
2. A late success arrives for an attempt after the order was already paid by another attempt. How do you handle it?
3. How would you design the mobile checkout state handling so that users are never shown a wrong result?
4. How do you manage bank response-code mappings in production?
5. How would you prepare a gateway for a festival sale at 10× normal traffic?

## Staff Engineer

1. Design PayFlow's gateway: components, data model, APIs and guarantees.
2. Design the observability and alerting for a gateway with dozens of connectors.
3. How would you migrate merchants from a legacy "app sends amount" integration to create-on-server without breaking installed apps?

---

# Model Interview Answers

## Beginner

### Q1. What is a payment gateway?

**Answer**

A payment gateway is the software layer merchants call to accept payments. It collects payment details safely, sends the request to the right bank or network, turns the bank's answer into a clear outcome such as approved or declined, and tells the merchant the result through an API response and webhooks. It lets a merchant support many methods and banks through a single integration.

---

### Q2. How is a gateway different from an acquirer and a card network?

**Answer**

The gateway is technology that accepts and routes payment requests. The acquirer is the merchant's bank for card payments: it processes card transactions for the merchant and receives the funds from the network. The card network (Visa, Mastercard, RuPay and others) sets rules and routes messages between acquirers and issuers, the customers' banks. One company can play several roles, but they're different jobs.

---

### Q3. Why must the secret key never be shipped inside a mobile app?

**Answer**

Anything inside an app binary can be extracted, even if obfuscated. The secret key can create orders, issue refunds and read all payment data, so whoever extracts it can act as the merchant. Apps should hold only a publishable key, which can do narrow things like confirming an order the backend created. Rotating a leaked key would also break every installed copy of the app.

---

### Q4. What is the difference between an order and an attempt?

**Answer**

An order fixes what is being paid: the amount, currency and the merchant's reference. It's created once on the server. An attempt is one try to pay that order with a particular method, such as a card or UPI, and an order can have several. The key rule is that at most one attempt per order may succeed.

---

### Q5. What is a "next action" in a payment flow?

**Answer**

A next action is something the customer must do before the gateway knows the result, such as completing 3-D Secure, logging in on a net-banking page, or approving in a UPI app. The gateway returns it to the app instead of a final result. The app performs it, and when the customer comes back, it asks the server for the order's status.

---

## Intermediate

### Q1. Describe the create-on-server, confirm-on-client checkout flow.

**Answer**

The app asks the merchant backend to start checkout. The backend looks up the price itself and creates an order at the gateway with its secret key and an idempotency key, receiving an order ID and a short-lived client token. The app passes these to the gateway SDK, which collects the method (cards go straight into the vault as tokens) and confirms an attempt using only a publishable key. The gateway returns a result or a next action, and later sends a signed webhook that the backend uses to fulfil. The amount is never controlled by the app, and the app never holds the secret key. The cost is one extra backend round trip, a few hundred milliseconds on mobile networks.

---

### Q2. What does a connector do, and why is normalization important?

**Answer**

A connector is an adapter for one bank or network. It translates the gateway's internal request into that bank's protocol — ISO 8583 messages for many card acquirers, HTTPS APIs for others — and translates the response back. Normalization maps every bank's codes (`51`, `INSUFFICIENT_BALANCE`, …) into a small set of outcomes: approved, declined with a reason, action required or unknown. Without it, every merchant and every part of the gateway would need to understand every bank, and a misread code could turn an approval into a decline. Mapping lookup is O(1) per response; the real cost is maintaining the tables.

---

### Q3. Why must timeouts nest across the app, gateway and connector?

**Answer**

Each inner call must give up before its caller does, with time left to record the outcome and answer. If the connector waited longer than the app, the app would time out, show an error and maybe start a new attempt while the first was still succeeding — a double debit. Nesting means the gateway always answers, even if the answer is "unknown", before the app stops listening. On mobile, the app's timeout is also bounded by user patience and by OS background limits.

---

### Q4. How does the outbox pattern make webhooks reliable?

**Answer**

The gateway writes the state change and an outbox row describing the event in the same database transaction. A separate dispatcher reads outbox rows, signs and sends them, and retries with backoff until the merchant returns 2xx. If the transaction commits, the event exists and will be delivered at least once; if it rolls back, there's no event. Calling the merchant directly after committing would lose events whenever the process crashed in between. Merchants still deduplicate by event ID because delivery is at least once.

---

### Q5. How does a gateway keep one merchant's spike from hurting others?

**Answer**

It identifies the merchant from the API key and applies per-merchant rate limits, returning 429 with `Retry-After` beyond them. Very large merchants get dedicated worker pools (bulkheads), so their bursts can only exhaust their own capacity. Per-connector circuit breakers stop one slow bank from tying up shared threads. Asynchronous orchestration means attempts waiting on humans cost only a database row, not a thread.

---

## Senior

### Q1. A connector call to a bank times out. What does the gateway do?

**Answer**

It marks the attempt **unknown** — not declined — and returns that to the client, which shows "Confirming your payment…". A scheduler sends status inquiries to the bank using the transaction reference the gateway sent, with backoff (for example seconds, then minutes). When a final answer arrives, the attempt moves to succeeded or declined, ledger entries and an outbox event are written, and the merchant is notified. If inquiries never resolve it, the next settlement file and reconciliation decide. The gateway never sends a second authorization to find out. Operationally, track the count and age of unknown attempts per connector, alert on growth, and watch it in dashboards alongside connector latency; on the client, verify the flow with Android Studio's network inspector or Charles/Proxyman by dropping responses.

---

### Q2. A late success arrives for an attempt after the order was already paid by another attempt. How do you handle it?

**Answer**

The customer was genuinely debited twice, so the money must go back. The orchestrator keeps the invariant "at most one paid attempt per order" with a conditional update (`SET paid_by = ? WHERE paid_by IS NULL`) inside the transaction that processes results. The losing success is recorded as succeeded-but-refund-required, and an automatic refund object is created with its own idempotency key and reversing ledger entries. The customer is notified, the merchant sees one sale, and reconciliation later matches both debits and the refund. Monitor the rate of such auto-refunds per method — a spike usually means timeouts are too short or the app lets users retry too early.

---

### Q3. How would you design the mobile checkout state handling so that users are never shown a wrong result?

**Answer**

Model the screen as a state machine — idle, working, perform action, confirming, finished — held in a `ViewModel` (Android), `ChangeNotifier`/Riverpod (Flutter), an observable model (iOS) or a hook (React Native), so it survives rotation and backgrounding. Generate one idempotency key per checkout and reuse it. Any network failure after confirm moves to "confirming", never "failed". On return from a bank page or UPI app — detected through the activity result, app foreground events or a return URL — always ask the server. Only the server's status finishes the flow, and fulfilment happens from the webhook. Test it with process death (Android "Don't keep activities"), airplane mode mid-payment and slow networks; profile leaks of retained listeners with LeakCanary or Instruments.

---

### Q4. How do you manage bank response-code mappings in production?

**Answer**

Treat them as versioned configuration per connector, built from each partner's documentation and reviewed like code. Every response passes through the mapping; unrecognized codes go to a safe default (usually a generic decline, or unknown when the meaning is ambiguous) and emit a metric tagged with connector and raw code. Alert when an unrecognized code appears at volume. Keep the raw code on every attempt for support and disputes. Replay historical responses through a new mapping before deploying it, and roll changes out per connector with the ability to revert quickly.

---

### Q5. How would you prepare a gateway for a festival sale at 10× normal traffic?

**Answer**

Start from the bottleneck, which is usually bank-side capacity: agree higher rates with acquirers and UPI partner banks and spread traffic across them. Load-test the gateway with recorded traffic shapes, including the next-action mix. Scale stateless API and orchestrator tiers ahead of time, warm caches and connection pools, and raise per-merchant limits for merchants who pre-announced sales. Put bulkheads around the largest merchants, tune connector circuit breakers, and freeze risky deploys. Prepare runbooks for a failing bank (shift routes) and a growing unknown backlog (scale inquiry workers). Watch success rate, latency p99, unknown count and webhook lag per connector in real time.

---

## Staff Engineer

### Q1. Design PayFlow's gateway: components, data model, APIs and guarantees.

**Answer**

**APIs:** secret-key `POST /orders` (amount, currency, reference, idempotency key), client-token `POST /orders/{id}/attempts`, `GET /orders/{id}`, refunds with idempotency keys, signed webhooks with event IDs.

**Components:** API layer (auth, validation, idempotency, rate limits), orchestrator owning order and attempt state machines, risk service, router, connectors per bank, PCI-scoped vault, double-entry ledger, outbox-based webhook dispatcher, inquiry scheduler, settlement and reconciliation.

**Data:** orders and attempts in a relational store sharded by merchant; unique constraint on (merchant, idempotency key); conditional `paid_by` update; append-only ledger.

**Guarantees:** at most one paid attempt per order; forward-only states; unknown resolved by inquiry or reconciliation; every committed state change produces exactly one event, delivered at least once.

**SLOs:** for example 99.95% availability for order creation and confirm, gateway-added latency p99 under a few hundred milliseconds (excluding bank time), webhook delivery lag p99 under a minute — all illustrative targets set with the business.

**Rollout:** new connectors start with a small traffic share behind the router and expand as their success rate matches existing ones.

---

### Q2. Design the observability and alerting for a gateway with dozens of connectors.

**Answer**

Measure per connector, method, bank and merchant tier: attempt volume, approval rate, decline mix by normalized reason, unrecognized-code count, latency percentiles, timeout and unknown rates, unknown backlog age, inquiry resolution time, and webhook delivery lag and failure rate. Approval rate needs a baseline per bank and time of day, because absolute thresholds misfire; use burn-rate alerts on SLOs and anomaly detection for approval drops. Trace each attempt across API, orchestrator and connector with a correlation ID that also appears in bank references. Client telemetry from the SDK reports confirm latency, next-action abandonment and "confirming" duration, without payment data. Dashboards per connector feed both on-call and the router's health signals. Every alert links to a runbook: shift traffic, raise inquiry capacity, contact the bank.

---

### Q3. How would you migrate merchants from a legacy "app sends amount" integration to create-on-server without breaking installed apps?

**Answer**

Ship the new flow first: the server endpoint, SDK support for client tokens, and documentation. Release app versions that use it, while the gateway keeps accepting the legacy call. Measure legacy traffic by app version and merchant. Immediately add server-side protection for legacy calls: compare the amount against the merchant's catalogue or order records where possible, cap amounts, and restrict what the legacy key can do (no refunds). Rotate any secret key that was ever shipped, issuing a restricted legacy key in its place. Use minimum-supported-version prompts or remote config to push users off old versions, set a deprecation date with merchants, and finally reject legacy calls once traffic falls below an agreed threshold. Track fraud and amount-mismatch signals throughout.

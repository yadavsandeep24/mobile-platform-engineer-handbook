# Merchant Integration — Interview Questions

## Beginner

1. What does a merchant have to build when integrating a payment provider?
2. Why must order amounts be set on the merchant's server?
3. What is a webhook, and why does a merchant need one?
4. Why shouldn't a merchant unlock a purchase when the app reports success?
5. What is a sandbox environment?

## Intermediate

1. How do you verify a webhook correctly?
2. Why treat webhooks as notifications and re-fetch state?
3. What is a status sync job, and why is it needed?
4. How do you make fulfilment idempotent?
5. How should refunds be issued from a support tool?

## Senior

1. A parent paid but the course is still locked two days later. How do you investigate and prevent it?
2. How do you store and rotate payment API keys and webhook secrets?
3. How do you reconcile payouts with settlement reports and orders?
4. How do you test a payment integration before launch?
5. How should mobile apps handle payment-return deep links safely?

## Staff Engineer

1. Design EduVerse's payment integration architecture end to end.
2. What would you monitor and alert on for a merchant payment integration?
3. How would you integrate a second payment provider without duplicating everything?

---

# Model Interview Answers

## Beginner

### Q1. What does a merchant have to build when integrating a payment provider?

**Answer**

An order service that prices items and creates orders, a payment module that calls the provider with the secret key, a webhook endpoint that receives payment events, fulfilment logic that delivers what was bought, refund handling for support, and reconciliation that checks the money received against orders. The provider handles the payment itself; everything around it is the merchant's.

---

### Q2. Why must order amounts be set on the merchant's server?

**Answer**

The app runs on the customer's device, so a modified app could send any amount — for example ₹1 for a ₹1,250 course. The server looks up the price, applies coupons and creates the order with the provider using its secret key. The app only receives an order reference and a client token, so it can't change what is charged.

---

### Q3. What is a webhook, and why does a merchant need one?

**Answer**

A webhook is an HTTP request the payment provider sends to the merchant's server when something happens, such as a payment succeeding or a refund completing. It's how the merchant's backend learns about payment results reliably, server to server, without depending on the customer's app or browser coming back.

---

### Q4. Why shouldn't a merchant unlock a purchase when the app reports success?

**Answer**

The app's report can be lost, delayed or faked on a modified device, and a payment shown as pending in the app can later succeed or fail. The merchant should unlock only when its server has verified the payment — through a signed webhook or an authenticated status check with the provider. The app's result is just for showing progress.

---

### Q5. What is a sandbox environment?

**Answer**

A sandbox (test mode) is a separate environment from the payment provider with its own keys, test card numbers and simulated payment outcomes. Merchants use it to build and test every scenario — approvals, declines, 3DS, pending UPI, refunds, webhook retries — without moving real money. Sandbox and live keys and data are kept completely separate.

---

## Intermediate

### Q1. How do you verify a webhook correctly?

**Answer**

Read the raw request body before parsing JSON. Recompute the HMAC (for example HMAC-SHA256) over the signed payload — typically the timestamp plus the raw body — with the webhook secret, and compare it with the signature header using a constant-time comparison. Reject timestamps outside a tolerance window to block replays. Deduplicate by event ID. Store the event and return 200 quickly, processing asynchronously. Verification is O(body size) and must happen before any business logic.

---

### Q2. Why treat webhooks as notifications and re-fetch state?

**Answer**

Webhooks arrive at least once and possibly out of order, and some may never arrive. Applying each payload's state directly can move an order backwards — a late "paid" after "refunded". Re-fetching the order from the provider's API after verifying the event gives the current truth, and applying only forward transitions makes processing order-independent. The same code path then serves webhooks, the status sync job and support tools.

---

### Q3. What is a status sync job, and why is it needed?

**Answer**

It's a periodic job that finds orders waiting for payment longer than expected and asks the provider for their status directly, then applies the result. Webhooks can be delayed or lost — firewall changes, expired certificates, outages longer than the provider's retry window. The sync job is a second, independent path to the truth, so paying customers get access within minutes even when webhooks fail.

---

### Q4. How do you make fulfilment idempotent?

**Answer**

Use a conditional state transition: `UPDATE orders SET status = 'FULFILLED' WHERE id = ? AND status = 'PAID'`. Only the first trigger — webhook, sync job or support retry — updates a row and performs fulfilment; the others update zero rows and skip. Send non-reversible side effects such as emails after commit, through an outbox with deduplication. Combined with event-ID deduplication, this makes duplicate and parallel triggers harmless.

---

### Q5. How should refunds be issued from a support tool?

**Answer**

The support tool calls the merchant's backend, never the provider directly with a secret key. The backend checks the agent's permissions and limits (larger refunds need approval), checks the refundable amount against prior refunds with a row lock, creates a refund record with an idempotency key, and calls the provider with that key. Double clicks reuse the key and are replayed. Access changes happen when the refund is confirmed, and every refund is audited by agent.

---

## Senior

### Q1. A parent paid but the course is still locked two days later. How do you investigate and prevent it?

**Answer**

Look up the merchant order and the provider order: the provider shows paid. Check webhook delivery logs in the provider's dashboard — failed deliveries point to the endpoint (firewall, TLS, deploy error, signature verification bug). Check the merchant's event table and processor logs for errors. Fix the immediate case by triggering a re-fetch and fulfilment. Prevent recurrence with a status sync job for stuck orders, alerts on webhook delivery failures and on orders awaiting payment beyond a threshold, and tests that exercise lost webhooks in the sandbox. Review why monitoring didn't catch it within minutes.

---

### Q2. How do you store and rotate payment API keys and webhook secrets?

**Answer**

Keep them in a secrets manager, injected at runtime, readable only by the payment module's service identity — never in source code, apps, logs or tickets. Use restricted keys where offered and IP allow-lists if available. Rotate on a schedule and immediately after suspected exposure: create the new key, deploy it, verify traffic uses it, then revoke the old one, relying on an overlap period. Webhook secrets rotate the same way, with the receiver accepting both secrets during the overlap. Scan repositories for leaked keys in CI.

---

### Q3. How do you reconcile payouts with settlement reports and orders?

**Answer**

Daily, for each payout: check that the bank credit equals the settlement report's net total. Then match each report line to merchant records by reference using a hash map — payments to orders, refunds to refund records — and compare amounts. Classify exceptions: unknown references, amount mismatches, paid orders missing from reports beyond the expected settlement delay, refunds without records. Route exceptions to an owned queue with SLAs. Book gross revenue, fees and refunds separately in accounting. The job is O(lines + orders).

---

### Q4. How do you test a payment integration before launch?

**Answer**

Unit-test signature verification, state transitions and refund limits. Contract-test API requests and webhook payload handling. In the sandbox, run end-to-end tests for every outcome: approvals, declines, 3DS challenges, UPI pending then success or failure, refunds, partial refunds. Drill failure modes: duplicate webhooks, out-of-order events, a webhook endpoint returning errors (to exercise the sync job), app process death mid-payment. Test key rotation. Finally, do a small real payment and refund in live mode, and confirm monitoring and alerts fire as expected.

---

### Q5. How should mobile apps handle payment-return deep links safely?

**Answer**

Use verified links — Android App Links with Digital Asset Links, iOS universal links with an apple-app-site-association file — so other apps can't claim them. Parse strictly: accept only the expected scheme, host and path, extract only the order reference, validate its format, and ignore any status parameters. Use the order reference to fetch status from the merchant backend, which decides whether the purchase is complete. Handle both cold starts and links arriving while the app runs (`getInitialURL` and `url` events, `onNewIntent`, `.onOpenURL`).

---

## Staff Engineer

### Q1. Design EduVerse's payment integration architecture end to end.

**Answer**

**Clients:** apps reference orders only; the PayFlow SDK handles the payment step; return links route to status screens.

**Backend:** an order service owns prices and coupons; a payment module is the only holder of the secret key and creates PayFlow orders with idempotency keys; a webhook receiver verifies, deduplicates, stores and acknowledges; an event processor re-fetches state and applies forward-only transitions; fulfilment is conditional and outbox-driven; a status sync job sweeps stuck orders; a refund service enforces permissions, limits and keys; a reconciliation job matches payouts, reports and orders daily.

**Data:** orders, events, refunds, payouts and exceptions tables.

**Operations:** secrets manager with rotation, separate sandbox and live stacks, dashboards and alerts.

**SLOs:** for example 99.9% of paid orders fulfilled within 5 minutes and zero unreconciled payouts after 2 business days (illustrative).

**Rollout:** launch behind a feature flag for a small share of users, watching fulfilment latency and reconciliation before full launch.

---

### Q2. What would you monitor and alert on for a merchant payment integration?

**Answer**

Checkout funnel: orders created, payments started, paid, fulfilled, by platform and method. Webhooks: delivery failures (from the provider dashboard and the merchant's own endpoint metrics), verification failures, processing lag. Orders awaiting payment beyond a threshold, and the share resolved by the sync job rather than webhooks. Fulfilment latency from paid to fulfilled. Refunds: volume and amount per agent and overall, failures. Reconciliation: unmatched lines and payouts. Key usage anomalies. Alert on fast burns of the fulfilment SLO, webhook failure spikes, stuck-order growth, refund anomalies and reconciliation exceptions, each with a runbook.

---

### Q3. How would you integrate a second payment provider without duplicating everything?

**Answer**

Introduce a provider abstraction in the payment module: a common model of provider orders, attempts, refunds and events, with one adapter per provider for API calls, webhook verification and status fetches. Webhook receivers stay provider-specific at the edge (different signatures) but emit normalized events into the same processor, which re-fetches through the adapter and drives the same merchant order state machine, fulfilment and refund logic. Store the provider and provider order ID on each merchant order so follow-ups go to the right provider. Reconciliation runs per provider with a shared exception queue. Routing between providers follows the safe-failover rules from Payment Routing, and saved instruments need portable tokens.

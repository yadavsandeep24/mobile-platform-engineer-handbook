# UPI — Interview Questions

## Beginner

1. What is UPI?
2. What is a UPI ID, and why is it useful?
3. Why should a merchant app never ask for a UPI PIN?
4. What is the difference between a static and a dynamic UPI QR code?
5. Why shouldn't a merchant app trust the result string returned by a UPI app?

## Intermediate

1. Who are the parties in a UPI payment, and what does each do?
2. Compare the intent, QR and collect flows.
3. How does device binding work, and what does it protect against?
4. What is a pending or deemed UPI transaction, and how is it resolved?
5. How do you launch UPI apps on Android versus iOS?

## Senior

1. Design the client-side state handling for a UPI intent payment on Android.
2. A partner bank incident leaves 20,000 UPI payments pending. What happens in your system?
3. How do you reconcile UPI payments, including static QR payments?
4. How would you implement subscriptions with UPI AutoPay?
5. Students report "No UPI app found" after an Android update. How do you investigate?

## Staff Engineer

1. Design PayFlow's UPI payee-PSP platform.
2. Define SLOs and observability for UPI checkout across Android, iOS and web.
3. How would you design the UPI experience for an AI assistant that pays tuition on a parent's behalf?

---

# Model Interview Answers

## Beginner

### Q1. What is UPI?

**Answer**

UPI (Unified Payments Interface) is India's real-time payment system, operated by NPCI and launched in 2016. It moves money directly between bank accounts using addresses like `name@handle` instead of account numbers. Any participating UPI app works with any participating bank, and customers approve payments with a UPI PIN. Merchants can accept it with just a QR code.

---

### Q2. What is a UPI ID, and why is it useful?

**Answer**

A UPI ID, or virtual payment address, looks like `eduverse@payflowbank`. The handle after `@` tells NPCI which payment service provider manages it, and that provider maps it to a real bank account. Payers never need the account number or IFSC code, and they can see the registered name before paying, which helps catch mistakes.

---

### Q3. Why should a merchant app never ask for a UPI PIN?

**Answer**

The UPI PIN is entered only inside the customer's UPI app, on a secure screen provided by NPCI's common library, and is encrypted so only the customer's bank can read it. A merchant app has no legitimate use for it. Any merchant screen that asks for a UPI PIN is a phishing attempt, and anyone who collects PINs could help an attacker steal money.

---

### Q4. What is the difference between a static and a dynamic UPI QR code?

**Answer**

A static QR contains only the payee's details, so the customer types the amount, and the same code is used for every payment. A dynamic QR is generated for one order and includes the amount and a transaction reference. Dynamic QRs prevent wrong amounts and let the merchant match each payment to its order exactly, while static QRs must be matched by amount and time.

---

### Q5. Why shouldn't a merchant app trust the result string returned by a UPI app?

**Answer**

The string comes from another app on a device the merchant doesn't control. Some UPI apps return nothing, formats differ, a payment shown as pending can later succeed or fail, and a modified device could return "SUCCESS" without paying. The merchant app should use it only to choose what to show while it asks its own server, which learns the real outcome from the PSP's callbacks and status checks.

---

## Intermediate

### Q1. Who are the parties in a UPI payment, and what does each do?

**Answer**

The payer PSP runs or sponsors the customer's UPI app. The NPCI UPI switch routes every message and keeps the central record. The remitter bank verifies the UPI PIN and debits the payer. The beneficiary bank credits the payee's account. The payee PSP — for a merchant, usually its gateway through a partner bank — creates requests and receives the final status. Each party records the transaction reference (RRN/UTR), which is what makes reconciliation across five organizations possible.

---

### Q2. Compare the intent, QR and collect flows.

**Answer**

**Intent:** the merchant app opens the customer's UPI app with a pre-filled `upi://pay` URI; one tap plus PIN. Best for mobile checkout on Android.

**QR:** the same URI encoded as a QR code, scanned by the payer's UPI app. Best for web checkout and invoices, ideally dynamic.

**Collect:** the payee sends a request to the payer's UPI ID and the payer approves it in their app. It needs no app switch, but requires typing an ID correctly, finding a notification and approving before expiry; it's also a fraud pattern and NPCI has restricted it.

In all three, the merchant learns the result from its PSP, not from the client.

---

### Q3. How does device binding work, and what does it protect against?

**Answer**

During onboarding, the UPI app sends an SMS from the phone's SIM to the PSP, proving the device holds the mobile number registered with the bank. The PSP binds the UPI profile to that device and number, and discovers the customer's linked accounts. Afterwards, payments must come from that device. It means a stolen UPI PIN alone isn't enough: the attacker also needs the customer's phone and SIM. Re-binding happens when the SIM or device changes, which is a moment fraud systems watch closely.

---

### Q4. What is a pending or deemed UPI transaction, and how is it resolved?

**Answer**

A pending transaction hasn't reached a final state — the payer hasn't approved, or a bank hasn't replied. A deemed (or unknown) transaction is one where the payer's bank debited the money but confirmation of the credit didn't arrive in time. The payee PSP resolves it with UPI's check-status API on a backoff schedule and accepts late callbacks; anything still unresolved is decided by settlement files during reconciliation. If the credit didn't happen, the remitter bank reverses the debit, within turnaround times set by the RBI. The merchant app shows "pending, don't pay again" throughout.

---

### Q5. How do you launch UPI apps on Android versus iOS?

**Answer**

On Android, start an `ACTION_VIEW` intent with the `upi://pay` URI, via the system chooser or a specific package from `queryIntentActivities`; on Android 11+ the manifest must declare a `<queries>` entry for the `upi` scheme. The UPI app can return a result string through the Activity Result API. On iOS, UPI apps publish their own URL schemes, which the merchant app lists in `LSApplicationQueriesSchemes` to check with `canOpenURL`; it opens one and gets no result back, so it polls the server when the scene becomes active again.

---

## Senior

### Q1. Design the client-side state handling for a UPI intent payment on Android.

**Answer**

Keep the order ID, attempt ID and UPI URI in a `ViewModel` backed by `SavedStateHandle`, so they survive both rotation and process death while the UPI app is in front. Register the Activity Result launcher at construction. States: idle → launching → awaiting return → confirming → paid/failed. On return, parse the result string only as a hint (and check its `txnRef` matches), then poll the backend with capped exponential backoff. A network error or missing result keeps the state at "confirming" with clear "don't pay again" copy. If the user starts again, reuse the same order so a late success can be refunded automatically. Test with "Don't keep activities", airplane mode during the switch, and UPI apps that return nothing; check for leaks with LeakCanary.

---

### Q2. A partner bank incident leaves 20,000 UPI payments pending. What happens in your system?

**Answer**

Each attempt sits in pending with its own check-status schedule; the scheduler scales out but respects the partner bank's rate limit, prioritizing the oldest and highest-value attempts. The router stops sending new UPI attempts to the failing bank's path if alternatives exist ([Payment Routing](../payment-routing/README.md)). Clients show "pending" and back off; the status endpoint is protected with caching of each attempt's status for a few seconds. Merchants get no false webhooks. As the bank recovers, check-status and late callbacks resolve most attempts; the rest are settled by the next files and reversals. Alert on pending count and age, publish a status-page notice, and afterwards measure duplicate payments and auto-refunds caused by the incident.

---

### Q3. How do you reconcile UPI payments, including static QR payments?

**Answer**

For intent, collect and dynamic QR payments, match settlement file rows to attempts by RRN and the `tr` reference, then compare amounts; anything only in the file (money received, attempt not marked success) or only in the ledger (marked success, not settled) goes to an exceptions queue. For static QR payments there's no `tr`, so match by payee, amount, time window and payer VPA where available; ambiguous matches go to human review. Run reconciliation at least daily, alert on exception rates per bank, and push merchants with reconciliation needs to dynamic QR.

---

### Q4. How would you implement subscriptions with UPI AutoPay?

**Answer**

Create a mandate request with the amount cap, frequency and validity; the customer approves it once in their UPI app with their PIN. Store the mandate as its own state machine (requested, active, paused, revoked, expired), updated from callbacks. Before each charge, send the required pre-debit notification within NPCI's timing rules, then execute the debit within the mandate's limits as a normal payment attempt with its own idempotency key. Handle failures with limited retries and grace periods in the product, and react immediately to pauses and revocations made by the customer in their UPI app. Monitor mandate success rate, execution failures by bank and churn after failed renewals.

---

### Q5. Students report "No UPI app found" after an Android update. How do you investigate?

**Answer**

Check which Android versions and app versions the reports come from. The classic cause is targeting Android 11+ without a `<queries>` element for the `upi` scheme, which makes `queryIntentActivities` and `canOpenURL`-style checks return nothing. Reproduce on a device with UPI apps installed, inspect the merged manifest in the build output, and check whether a library change removed the declaration. Fix by declaring the query, and as a fallback launch the chooser anyway or show a QR. Add telemetry for "number of UPI apps detected" so a future regression shows up as a sudden drop to zero.

---

## Staff Engineer

### Q1. Design PayFlow's UPI payee-PSP platform.

**Answer**

**Ingress:** order API creates UPI attempts with `tr` = attempt ID; URI and dynamic-QR builders on the server.

**Bank side:** connectors to more than one partner bank, each with rate limits and circuit breakers; callbacks received, verified and deduplicated by reference.

**State:** attempts in a forward-only state machine with pending and deemed states; a check-status scheduler with capped backoff; mandate service for AutoPay with pre-debit notifications.

**Money:** ledger postings only on confirmed success; reconciliation against each bank's settlement files by RRN and `tr`, with exception queues and reversal tracking; dispute handling.

**Clients:** SDKs for Android (intent with correct `<queries>`), iOS (scheme list, foreground polling), web (dynamic QR) — all ending with server status.

**SLOs:** for example 99.95% availability for attempt creation, p95 time from callback to merchant webhook under a few seconds, 99% of pending resolved within minutes (illustrative).

**Rollout:** new partner banks on a small traffic share first.

---

### Q2. Define SLOs and observability for UPI checkout across Android, iOS and web.

**Answer**

User-facing SLIs: checkout success rate (paid orders over started UPI attempts, by platform and flow), time from tap to confirmed paid (p50/p95), and the share of payments resolved within a few minutes. Platform SLIs: attempt API availability and latency, callback-to-webhook latency, pending count and age, check-status resolution rate per bank. Client telemetry: UPI apps detected (zero means a launch bug), app switch → return rate, return → first status latency, "confirming" duration — all without payment details. Segment by bank, UPI app, OS version and app version, because failures cluster. Use burn-rate alerts on SLOs and anomaly alerts on success rate per bank. Dashboards link to runbooks for bank incidents and client regressions, and new client releases roll out in stages with these metrics as gates.

---

### Q3. How would you design the UPI experience for an AI assistant that pays tuition on a parent's behalf?

**Answer**

The assistant can find the invoice, confirm amount and payee with the parent in plain language, and ask EduVerse's backend to create the order and a UPI attempt. Payment authorization stays with the human: the assistant hands off to the parent's UPI app via intent or a dynamic QR, and the parent enters the PIN in the common library. The assistant never sees, asks for or stores a PIN, and can't approve collect requests. For recurring fees, it can propose an AutoPay mandate that the parent approves in their UPI app, with caps they choose. The assistant reports status only from the server and explains pending states honestly. Log every assistant-initiated attempt for audit, apply spending limits server-side, and evaluate the assistant against scenarios like wrong payees and social-engineering prompts before rollout.

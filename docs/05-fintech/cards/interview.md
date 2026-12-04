# Cards — Interview Questions

## Beginner

1. Who are the four parties in a card payment?
2. What is a BIN, and what is it used for?
3. What does the Luhn check detect, and what doesn't it do?
4. What is the difference between authorization and capture?
5. Why must an app never log or store the CVV?

## Intermediate

1. How does EMV 3-D Secure work, and what is the difference between frictionless and challenge flows?
2. Compare gateway tokens, network tokens and device tokens.
3. What decides a merchant's PCI DSS scope, and how do mobile apps keep it small?
4. What is the difference between a refund and a chargeback?
5. What are customer-initiated and merchant-initiated transactions?

## Senior

1. Subscription renewals start failing for cards that were reissued. How do you diagnose and fix it?
2. How would you build card entry in a React Native app without the PAN entering the JS heap?
3. How do you enforce capture and refund limits correctly under concurrency?
4. How would you reduce 3DS challenge drop-off in a mobile checkout?
5. How would you handle chargebacks end to end for a merchant platform?

## Staff Engineer

1. Design PayFlow's card vault and tokenization service.
2. Design the card-acceptance part of a payments SDK used by thousands of merchant apps.
3. A security review finds PANs in application logs from one service. What do you do?

---

# Model Interview Answers

## Beginner

### Q1. Who are the four parties in a card payment?

**Answer**

The cardholder, who owns the card; the merchant, who sells something; the acquirer, the merchant's bank for card payments; and the issuer, the cardholder's bank, which approves or declines. A card network such as Visa, Mastercard or RuPay connects acquirers and issuers and sets the rules. Gateways usually sit between the merchant and the acquirer.

---

### Q2. What is a BIN, and what is it used for?

**Answer**

The BIN (bank identification number), also called the IIN, is the first six to eight digits of the card number. It identifies the issuing bank and tells systems the card brand, whether it's debit or credit, and the issuing country. Apps use it to show the right logo; gateways use it for routing, risk checks and fee calculation.

---

### Q3. What does the Luhn check detect, and what doesn't it do?

**Answer**

The Luhn check is a checksum on the last digit of a card number. It detects all single-digit typing mistakes and most swaps of neighbouring digits, so apps can catch typos instantly before sending anything. It provides no security: anyone can generate numbers that pass it, and a valid Luhn number may not be a real card.

---

### Q4. What is the difference between authorization and capture?

**Answer**

Authorization asks the issuer to approve the payment and places a hold on the cardholder's funds or credit, but no money moves. Capture is the merchant confirming it wants the money; only captured transactions are cleared and settled. Digital goods are usually captured immediately; physical goods may be captured when they ship. An authorization that's never captured is voided or expires.

---

### Q5. Why must an app never log or store the CVV?

**Answer**

The CVV proves the card was present when it was entered, so anyone who has the PAN, expiry and CVV can usually pay online. PCI DSS forbids storing it after authorization. Logs, crash reports and analytics are often copied widely and kept for a long time, so a CVV in a log is effectively leaked. Apps should pass it directly to the gateway and forget it.

---

## Intermediate

### Q1. How does EMV 3-D Secure work, and what is the difference between frictionless and challenge flows?

**Answer**

The app's 3DS SDK collects device data; the gateway's 3DS Server builds an authentication request; the card network's Directory Server routes it to the issuer's Access Control Server (ACS). The ACS assesses risk using the rich data EMV 3DS provides. If risk is low, it authenticates **frictionlessly** with no user step; otherwise it issues a **challenge** — OTP, banking-app approval or biometric. The result then accompanies the authorization request. On mobile, a native 3DS SDK renders challenges in-app, which avoids fragile web redirects; the extra round trips cost roughly a second or two in the frictionless case.

---

### Q2. Compare gateway tokens, network tokens and device tokens.

**Answer**

A **gateway token** is issued by a gateway's vault; it works only at that gateway, and the gateway still uses the underlying PAN, so it can break when the card is reissued. A **network token** is issued through the card network's token service for a specific merchant or requestor; it's a different number, each payment needs a one-time cryptogram, and the network updates the mapping when the card is reissued. A **device token** is a network token provisioned to a device wallet such as Apple Pay or Google Pay, with keys protected by the device's secure hardware. All three keep the PAN out of merchant systems.

---

### Q3. What decides a merchant's PCI DSS scope, and how do mobile apps keep it small?

**Answer**

Scope covers every system that stores, processes or transmits card data, and systems connected to them. The deciding factor is where the PAN is typed and where it goes. Mobile apps keep scope small by using the gateway's SDK card fields or hosted pages, which send card data straight to the vault, or by using Apple Pay and Google Pay. The app and backend then only ever see tokens and last-four digits. Logs and analytics must be scrubbed so no PAN leaks in by accident.

---

### Q4. What is the difference between a refund and a chargeback?

**Answer**

A refund is initiated by the merchant, voluntarily returning some or all of a captured payment. A chargeback is initiated by the cardholder through their issuer, which pulls the money back from the merchant via the network and opens a dispute. The merchant can respond with evidence (representment) within network deadlines. Chargebacks also carry fees and count against the merchant's dispute ratio, so a timely refund is usually better than a chargeback.

---

### Q5. What are customer-initiated and merchant-initiated transactions?

**Answer**

A customer-initiated transaction (CIT) happens with the customer present and able to authenticate, such as a checkout. A merchant-initiated transaction (MIT) happens without the customer, such as a subscription renewal, based on an earlier authenticated agreement. MITs must be flagged as such and reference the original consent; issuers treat them differently and they generally can't be challenged with 3DS. Setting the flag wrong causes declines.

---

## Senior

### Q1. Subscription renewals start failing for cards that were reissued. How do you diagnose and fix it?

**Answer**

Group failures by decline reason, BIN and token type: a cluster of "expired card" or "invalid account" declines on vault tokens points to reissued cards whose stored PAN is stale. Fix by moving saved cards to **network tokens**, which the network updates on reissue, and enabling account-updater services where available for vault tokens. Add pre-renewal checks for expiry dates, notify customers before renewal when their card will expire, and give a grace period with in-app "update card" flows. Monitor renewal success rate by token type and issuer.

---

### Q2. How would you build card entry in a React Native app without the PAN entering the JS heap?

**Answer**

Use a native card component from the gateway's SDK, exposed to React Native as a Fabric native component. The PAN is typed into a native view, validated natively and sent from native code directly to the vault; JavaScript receives only events such as "complete" and finally a token. Never use a JS `TextInput` for the PAN, since each keystroke crosses into the Hermes heap and stays until GC. Disable screenshots on Android with `FLAG_SECURE` from the native side, and verify with a Hermes heap snapshot in React Native DevTools that no PAN-like strings exist.

---

### Q3. How do you enforce capture and refund limits correctly under concurrency?

**Answer**

Keep the limits in the database, not in memory. In a transaction, lock the payment row (`SELECT … FOR UPDATE`), sum prior captures or refunds from the ledger, check the new amount against the authorized or captured total, then insert the new capture or refund with its idempotency key. Two concurrent refunds serialize on the lock, so only one can pass a limit check that both would pass individually. Idempotency keys make retries safe. Alert on any ledger state where refunds exceed captures, which should be impossible.

---

### Q4. How would you reduce 3DS challenge drop-off in a mobile checkout?

**Answer**

Use a native 3DS SDK so challenges render in-app instead of through web redirects that break on app switches. Send complete, accurate data (device info, account age, shipping matching billing, prior successful payments) so issuers can approve more frictionlessly. Request exemptions where the rules allow, such as low-value or trusted-merchant exemptions, accepting liability trade-offs. Handle returns from banking apps robustly, with status polling. Measure challenge rate, completion rate and time by issuer and BIN to find problem banks, using funnel analytics and SDK telemetry.

---

### Q5. How would you handle chargebacks end to end for a merchant platform?

**Answer**

Ingest dispute notifications from acquirers, create a dispute object with reason code and deadline, post ledger entries moving the amount out of the merchant's balance, and send a webhook and dashboard alert to the merchant. Collect evidence automatically where possible: 3DS results, delivery or access logs, IP and device data, customer communication. Submit representment before the deadline and track outcomes. Monitor dispute ratios per merchant against network thresholds and warn early. Feed confirmed fraud chargebacks back into fraud models as labels.

---

## Staff Engineer

### Q1. Design PayFlow's card vault and tokenization service.

**Answer**

**Boundary:** a separate PCI-scoped environment with its own network segment, access controls and audit logging; everything else at PayFlow sees only tokens.

**Ingestion:** SDK fields and hosted pages post PANs directly to vault endpoints over TLS.

**Storage:** PANs encrypted with data keys wrapped by keys in HSMs (envelope encryption), rotated on a schedule; a fingerprint (keyed hash) to detect duplicates without decrypting.

**API:** tokenize, detokenize (only for connectors in scope), network-token provisioning via network token services, cryptogram requests, lifecycle updates from networks.

**Guarantees:** CVV held only transiently for the authorization; no PAN in logs, enforced by scanners.

**SLOs:** tokenization availability at least as high as checkout's (for example 99.99%, illustrative), latency in tens of milliseconds within region.

**Observability:** detokenize calls by caller, anomaly alerts, key usage.

**Rollout:** dual-write during migration from legacy storage, verified by fingerprint comparisons, with annual assessments.

---

### Q2. Design the card-acceptance part of a payments SDK used by thousands of merchant apps.

**Answer**

Provide native card components (Android View/Compose, UIKit/SwiftUI) plus thin Flutter and React Native wrappers, so the PAN never enters merchant code. Components handle formatting, Luhn and BIN display, autofill and screenshot protection, and post to the vault, returning a token. Integrate a certified native 3DS SDK and handle challenge UI and app switching. Offer Apple Pay and Google Pay alongside. The API surface is small and versioned: `confirm(orderId, clientToken)` returning a result or next action. Keep binary size small, support old OS versions as the merchant base needs, and ship with telemetry (field completion, 3DS completion, errors) that contains no card data. Release via staged rollouts with remote kill switches for new flows, and maintain backward compatibility because merchants update slowly.

---

### Q3. A security review finds PANs in application logs from one service. What do you do?

**Answer**

Treat it as an incident. Contain: stop the logging (hotfix or config), restrict access to the affected log stores, and identify every copy — log pipelines, search indices, backups, exports. Assess scope: which cards, what period, who had access; involve security, compliance and the acquirer as your obligations require. Purge or redact the data everywhere, verifying deletion. Find the root cause (often a request object logged in full or a debug flag), then prevent recurrence with structured logging allowlists, PAN-detecting scanners in the log pipeline and CI, and tests that fail if card-like strings appear. Review whether the service should be in scope at all and redesign so it handles only tokens. Write a blameless post-mortem and track follow-ups to completion.

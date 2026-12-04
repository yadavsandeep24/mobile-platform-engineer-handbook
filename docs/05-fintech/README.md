# Volume 5 – FinTech

> *"In payments, the happy path is the easy part. The job is everything that happens when a message is late, lost, repeated or forged."*

Volumes 1–3 explained how computers, data structures and algorithms work, and Volume 8 showed how whole systems — including an end-to-end payment system — are designed. This volume goes deep into **payments as a mobile platform engineer meets them**: the networks money travels on, the platform that moves it, and the apps and SDKs that start every payment.

Every chapter follows **PayFlow**, a payment gateway and SDK, and **EduVerse**, an EdTech merchant that sells courses, subscriptions and school-fee plans through Android, iOS and web apps. Together they cover both sides of a payment: the provider's platform and the merchant's integration.

Real payment networks are described conservatively. Card networks, 3-D Secure, PCI DSS, UPI and the Indian regulations mentioned are real, but their limits, fees and rules change over time — always check the current official documentation. Numbers marked *illustrative* are teaching examples, not real figures.

## Chapters

| Chapter | What you'll learn |
| ------- | ----------------- |
| [Payment Gateway](./payment-gateway/README.md) | Gateway components, orders and attempts, create-on-server / confirm-on-client, connectors, next actions, unknown outcomes |
| [Cards](./cards/README.md) | The four-party model, BINs and Luhn, authorize–capture–settle, EMV 3-D Secure, tokenization, PCI DSS scope, chargebacks |
| [UPI](./upi/README.md) | NPCI's switch, UPI IDs, device binding and the UPI PIN, intent / QR / collect flows, pending and deemed transactions, AutoPay |
| [Idempotency](./idempotency/README.md) | Idempotency keys, fingerprints, concurrent duplicates, recovery points, inbox tables, client-side key handling |
| [Retry](./retry/README.md) | Classifying failures, backoff and jitter, retry budgets, deadlines, retry ownership, soft vs hard declines, dunning |
| [Payment Routing](./payment-routing/README.md) | Eligibility and scoring, success-rate estimation, expected value, exploration, safe failover, sticky operations |
| [Fraud Detection](./fraud-detection/README.md) | Fraud types, layered defences, velocity rules, real-time scoring, labels and thresholds, device attestation, scam warnings |
| [Payment SDK](./payment-sdk/README.md) | SDK layers and modules, checkout state machines, process-death recovery, remote config, budgets, telemetry, wrappers |
| [Merchant Integration](./merchant-integration/README.md) | Keys, merchant order states, webhook verification, re-fetching state, status sync, refunds, settlement reconciliation |

Each chapter comes with interview questions (18, with model answers), homework (5 exercises with solutions), a revision sheet and a cheat sheet.

## How to Read This Volume

* **Read in order** for the full picture. Payment Gateway introduces the vocabulary (orders, attempts, connectors, next actions) that every later chapter uses. Cards and UPI then explain the two payment methods most EduVerse students use.
* **Reliability core:** Idempotency and Retry are the two chapters every payments engineer should know cold; they explain how money moves exactly once over networks that don't cooperate.
* **Platform depth:** Payment Routing and Fraud Detection explain the decisions PayFlow makes on every payment, in milliseconds.
* **Mobile focus:** Payment SDK and Merchant Integration are the chapters closest to day-to-day mobile platform work — the SDK PayFlow ships and the integration EduVerse builds around it.

Every chapter follows the book's structure: concepts and internal working, a step-by-step worked example, complexity and capacity analysis, platform examples in Kotlin, Dart, Android, Flutter, iOS and React Native, applications to FinTech, EdTech and AI, a Company Lens of hypothetical design scenarios, and a Design Decision Lab. Code samples were compiled or type-checked, and their printed outputs and the chapters' numbers were checked by running them.

## Builds On

* [Payment System](../08-system-design/payment-system/README.md) — the end-to-end design: state machines, double-entry ledgers, webhooks and reconciliation
* [Reliability](../08-system-design/reliability/README.md) — timeouts, retries, circuit breakers and bulkheads
* [Offline Sync](../08-system-design/offline-sync/README.md) — outboxes and retries on devices
* [HashMap](../02-data-structures/09-hashmap/README.md) — the structure behind idempotency keys and reconciliation matching
* [SDK Design](../09-interview/sdk-design/README.md) — the public API of PayFlow's checkout SDK, from the interview perspective

# Payment SDK — Homework

## Exercise 1

Using the reducer in §10, trace the state and effects for: Pay("ord_1") → Failed(retryable = true) → Pay("ord_1") → Submitted("att_2") → Status("pending") × 5. What does the merchant receive at the end?

## Exercise 2

Write config rules for: (a) disable `upi_intent` for SDK versions from 4.8.0 up to (not including) 5.0.2; (b) enable `qr_fallback` for all versions; (c) enable `new_sheet` only for 5.3.0 and above. Evaluate them for SDK 4.7.9, 4.9.0, 5.0.2 and 5.3.1.

## Exercise 3

If 15% of remaining devices leave an old SDK version each month, what share remains after 3, 6 and 12 months? How many months until under 5% remain?

## Exercise 4

List what the SDK should save before opening a UPI app, where it should save it on Android and iOS, and what it must never save.

## Exercise 5

Review this SDK design and list at least five problems: "The SDK's `init()` fetches config and warms connections synchronously; it depends on the latest version of a popular JSON library and an image loader; the checkout result is delivered on a background thread; card fields are plain text inputs passed to the merchant's callback; telemetry uploads full request bodies for debugging."

---

# Model Homework Answers

### Exercise 1

| Event | State | Effects |
| ----- | ----- | ------- |
| Pay("ord_1") | Confirming | CallConfirm |
| Failed(true) | Error(retryable) | — |
| Pay("ord_1") | Confirming | CallConfirm (same order, same key) |
| Submitted("att_2") | Polling(0) | PollStatus(0 ms) |
| Status pending #1 | Polling(1) | PollStatus(1,000 ms) |
| #2 | Polling(2) | PollStatus(2,000 ms) |
| #3 | Polling(3) | PollStatus(4,000 ms) |
| #4 | Polling(4) | PollStatus(8,000 ms) |
| #5 | Pending | Deliver("pending") |

The merchant receives **pending**: it should show "confirming" and rely on its server's webhook or status check.

### Exercise 2

Rules: `upi_intent=false` for [4.8.0, 5.0.2); `qr_fallback=true` (no range); `new_sheet=true` for [5.3.0, ∞). Built-in defaults: `upi_intent` true, `qr_fallback` false, `new_sheet` false.

| SDK | upi_intent | qr_fallback | new_sheet |
| --- | ---------- | ----------- | --------- |
| 4.7.9 | true | true | false |
| 4.9.0 | false | true | false |
| 5.0.2 | true | true | false |
| 5.3.1 | true | true | true |

### Exercise 3

0.85³ ≈ **61.4%**, 0.85⁶ ≈ **37.7%**, 0.85¹² ≈ **14.2%**. Under 5% when 0.85ⁿ < 0.05 → n > ln 0.05 / ln 0.85 ≈ 18.4 → **19 months**.

### Exercise 4

Save: order ID, attempt ID, stage, idempotency key, and the time the switch started. Android: the SDK `ViewModel`'s `SavedStateHandle` (saved instance state), with keys prefixed by the SDK's namespace. iOS: a small file or `UserDefaults` entry in the SDK's own namespace, cleared when checkout finishes. Never save: card numbers, CVV, UPI PIN, secret keys, or full API responses containing personal data.

### Exercise 5

1. Synchronous network work in `init()` slows app startup and can cause ANRs — init should only store configuration.
2. Depending on the *latest* JSON library forces upgrades and conflicts in merchant apps — use platform APIs or broad ranges.
3. An image loader is a heavy dependency for little value — avoid or make it optional.
4. Results on a background thread cause UI crashes in merchant code — deliver on the main thread.
5. Plain card fields passed to merchant callbacks put PANs in merchant code and PCI scope — use SDK-owned secure fields that tokenize directly.
6. Uploading full request bodies can leak personal and payment data — send redacted stage events only.

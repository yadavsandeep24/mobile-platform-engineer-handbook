# Payment Gateway — Homework

## Exercise 1

Write a normalization table for a new acquirer C that returns these codes: `APPROVED`, `NSF`, `EXPIRED`, `ISSUER_TIMEOUT`, `SUSPECTED_FRAUD`, and occasionally a code you've never seen. Map each to an outcome, say whether the customer should try another method or retry later, and explain your choice for the unknown code.

## Exercise 2

An order for ₹1,250 has three attempts: a card attempt declined, a UPI attempt that timed out (unknown), and a UPI attempt that succeeded. Ten minutes later, the inquiry for the timed-out attempt returns "approved". What is the final state of each attempt and of the order, and what money movements must follow?

## Exercise 3

The app's HTTP timeout is 15 s, the gateway's total request budget is 25 s, and the connector timeout is 20 s. What can go wrong? Propose a consistent set of timeouts.

## Exercise 4

Each attempt independently succeeds with probability 0.7. What is the probability an order is paid within 1, 2 and 3 attempts? Why is the real number usually lower after a decline for insufficient funds?

## Exercise 5

Review this checkout design and list at least four problems: "The app computes the price after coupons, calls the gateway with the merchant key from `BuildConfig`, shows 'Payment failed' on any network error, and unlocks the course when the gateway's HTTP response says `success`."

---

# Model Homework Answers

### Exercise 1

| Code | Outcome | Customer guidance |
| ---- | ------- | ----------------- |
| `APPROVED` (with bank reference) | Approved | — |
| `NSF` | Declined(INSUFFICIENT_FUNDS) | Try another method |
| `EXPIRED` | Declined(EXPIRED_CARD) | Use another card or method |
| `ISSUER_TIMEOUT` | Declined(ISSUER_UNAVAILABLE) — only if the acquirer documents that the issuer did not process it; otherwise Unknown | Retry later |
| `SUSPECTED_FRAUD` | Declined(OTHER) with a generic message | Try another method; don't reveal fraud logic |
| Unseen code | Declined(OTHER) with an alert, or Unknown if the code might mean approval | Generic message |

An unseen code must be safe: never treated as approved, emitted as a metric with the raw code so it gets mapped, and investigated before it's common. If there's any chance it represents a successful debit, Unknown plus inquiry is safer than Declined.

### Exercise 2

* Attempt 1: declined. Attempt 3: succeeded, and it set `paid_by`. Attempt 2: succeeded, refund required.
* Order: paid by attempt 3.
* Money: two debits of 125,000 paise happened. Attempt 3's posts normally (customer funds → merchant payable and fee). Attempt 2 is refunded in full with a refund object and reversing entries (refund of 125,000 paise to the customer); the merchant never sees it as a sale. Reconciliation will see both debits and the refund.

### Exercise 3

The app gives up at 15 s while the connector may still be waiting until 20 s: the app shows an error and the user may retry while the first attempt succeeds. The gateway's 25 s budget is also longer than the app's wait. Timeouts must nest from the inside out, for example: connector 10 s, gateway request budget 12 s (returns "unknown" if the connector hasn't answered), app 20 s. The app's timeout is the largest, so it always receives an answer.

### Exercise 4

`1 − 0.3^k`: 70.0%, 91.0%, 97.3%. After an insufficient-funds decline, retrying the same instrument is almost certain to fail again — attempts aren't independent. Only switching methods or accounts restores a high success probability, which is why the decline reason must reach the app.

### Exercise 5

1. Price computed in the app — a modified app can pay any amount. Coupons and prices belong on the server.
2. Merchant (secret) key in `BuildConfig` — extractable from the APK; attackers can refund and read data.
3. "Payment failed" on network errors — the payment may have succeeded; users retry and are debited twice. Show "confirming" and ask the server.
4. Unlocking on the client — fulfilment must come from the signed webhook or a server-side status check.
5. No idempotency key — retries create new orders.
6. No order/attempt model — a second success can't be detected and refunded.

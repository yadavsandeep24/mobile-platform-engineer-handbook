# Payment System — Homework

## Exercise 1

A customer pays ₹2,000 for a course. PayFlow charges the merchant a 2% fee plus ₹3 fixed. Write the balanced ledger entries in paise. Then write the entries for a full refund in which PayFlow returns its fee.

## Exercise 2

Using the state machine in this chapter, decide whether each event sequence is valid, and what the final state is: (a) created → pending → authorized → captured → settled; (b) created → pending → failed → authorized; (c) created → pending → unknown → authorized → captured, then a late "pending" event; (d) captured → refunded → refunded (same event ID twice).

## Exercise 3

A client sends `POST /payments` with idempotency key K7 for ₹500. The response times out. It retries with K7. Then a bug sends K7 again with amount ₹5,000. What should the server return in each case?

## Exercise 4

A webhook handler is written as: "parse JSON; mark order paid; send receipt email; return 200". List at least four problems and rewrite the steps correctly.

## Exercise 5

Reconcile this data. Ledger (reference, amount in ₹): R1 500, R2 1,250, R3 300, R4 799. Bank file: R1 500, R2 1,250, R4 699, R5 450. Classify each reference and suggest an action.

---

# Model Homework Answers

### Exercise 1

Fee = 2% × 200,000 paise + 300 paise = 4,000 + 300 = **4,300 paise** (₹43). Merchant receives 200,000 − 4,300 = **195,700 paise**.

| Account | Debit | Credit |
| ------- | ----: | -----: |
| customer_funds | 200,000 | |
| merchant_payable | | 195,700 |
| fee_revenue | | 4,300 |
| **Total** | **200,000** | **200,000** |

Full refund with the fee returned (new entries; the originals stay):

| Account | Debit | Credit |
| ------- | ----: | -----: |
| merchant_payable | 195,700 | |
| fee_revenue | 4,300 | |
| customer_funds | | 200,000 |

---

### Exercise 2

| Sequence | Valid? | Final state |
| -------- | ------ | ----------- |
| (a) | Yes | settled |
| (b) | No — failed has no outgoing transitions; "authorized" is rejected | failed |
| (c) | Yes; the late "pending" isn't a valid transition from captured, so it's ignored | captured |
| (d) | The first refund is valid; the second with the same event ID is a duplicate and ignored | refunded |

---

### Exercise 3

1. **First request (timed out on the client):** the server created the payment (say `pay_55`) and stored K7 → pay_55 with the request fingerprint.
2. **Retry with K7, same ₹500:** return the **same** `pay_55` and its current status — no new payment.
3. **K7 with ₹5,000:** the request body differs from the stored fingerprint → reject with an error such as `422 idempotency key reused with different parameters`. Never create a second payment, and never silently return the ₹500 payment as if it matched.

---

### Exercise 4

Problems:

* No signature verification — anyone can forge "paid" events.
* No deduplication — retried deliveries send multiple receipts and may double-apply.
* No state check — an out-of-order or failure event could mark the order wrongly.
* Slow email sending before returning 200 can cause timeouts and redeliveries.
* No transaction — a crash between steps leaves inconsistent state.

Correct steps:

1. Verify the HMAC signature and reject stale timestamps.
2. In one database transaction: if the event ID was already processed, stop; otherwise check the transition is valid for the current order state, apply it, and record the event ID.
3. Enqueue the receipt email (idempotent by order ID).
4. Return 200 immediately.

---

### Exercise 5

| Reference | Ledger | Bank | Classification | Action |
| --------- | -----: | ---: | -------------- | ------ |
| R1 | 500 | 500 | Matched | None |
| R2 | 1,250 | 1,250 | Matched | None |
| R3 | 300 | — | In ledger only | Check status with the bank: settlement may be in the next file, or the payment may have failed after being marked successful — correct the ledger and refund or follow up |
| R4 | 799 | 699 | Amount mismatch (₹100) | Investigate fees, partial capture, or a data error; post a correcting entry once the cause is known |
| R5 | — | 450 | In bank file only | Money received but no successful payment recorded — likely a missed callback; find the payment and complete it (fulfill the order) |

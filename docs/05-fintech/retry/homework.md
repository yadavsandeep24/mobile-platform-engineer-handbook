# Retry — Homework

## Exercise 1

For each failure, say whether to retry, retry with the same idempotency key, inquire, or stop: (a) DNS lookup failed for a create-payment call without a key; (b) read timeout on create-payment with a key; (c) read timeout on a bank authorization to a bank that doesn't deduplicate references; (d) `429` with `Retry-After: 20`; (e) `422 invalid amount`; (f) `502` on a refund without a key.

## Exercise 2

With base 250 ms, cap 4 s and full jitter, list the ceilings and expected waits for retries 0–5, and the total expected and maximum wait. Will six retries fit inside a 10-second deadline?

## Exercise 3

An app, backend and gateway each make up to 4 attempts. What is the worst-case number of bank requests per user action? Redesign so the bank sees at most 4.

## Exercise 4

A retry budget earns 1 tenth of a token per success, costs 10 tenths per retry, starts full at 50 tenths and caps at 50. A dependency fails 100% for 30 requests, then 40 successes arrive, then 10 more failures. How many retries are allowed in each phase?

## Exercise 5

Design a dunning schedule for EduVerse renewals that fail on 28 February 2027 with (a) `insufficient_funds` and (b) `account_closed`. Give dates, notifications and the end state.

---

# Model Homework Answers

### Exercise 1

(a) Retry — the request was never sent. (b) Retry with the same key. (c) Inquire; never resend without deduplication. (d) Retry after at least 20 s plus jitter, same key. (e) Stop — fix the request. (f) Inquire about the refund's status (or list refunds for the payment); without a key, resending risks a double refund.

### Exercise 2

| Retry | Ceiling | Expected |
| ----: | ------: | -------: |
| 0 | 250 ms | 125 ms |
| 1 | 500 ms | 250 ms |
| 2 | 1,000 ms | 500 ms |
| 3 | 2,000 ms | 1,000 ms |
| 4 | 4,000 ms | 2,000 ms |
| 5 | 4,000 ms (cap) | 2,000 ms |

Total expected wait **5,875 ms**; maximum **11,750 ms**. The expected case fits in 10 s, but the worst case doesn't — plus each attempt's own duration. Check the remaining deadline before each retry and stop when it can't fit.

### Exercise 3

4 × 4 × 4 = **64**. Redesign: the gateway owns bank retries (up to 4 attempts, with budget and breaker); the backend retries the gateway only with the same idempotency key, and the gateway replays rather than re-executing; the app retries only status reads. The bank then sees at most 4 authorizations per payment (fewer with inquiries).

### Exercise 4

* **30 failures:** 50 tenths allow **5** retries; the remaining 25 failures get none.
* **40 successes:** +40 tenths → 40 (no retries needed).
* **10 failures:** 40 tenths allow **4** retries.

### Exercise 5

(a) `insufficient_funds` (soft): notify on 28 Feb; retry on **1 Mar**, **3 Mar** and **7 Mar 2027** (days 1, 3, 7 — 2027 isn't a leap year, so day 1 is 1 March); reminder before the last retry; grace period through 7 Mar; if all fail, pause the subscription (not cancel) and keep an "update payment method" banner.

(b) `account_closed` (hard): no retries; notify immediately asking for a new method; grace period (for example 7 days, to 7 Mar) with access kept; pause if no new method by then.

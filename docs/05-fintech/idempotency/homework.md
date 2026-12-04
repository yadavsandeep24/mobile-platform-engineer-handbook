# Idempotency — Homework

## Exercise 1

Classify each operation as naturally idempotent or not, and rewrite the non-idempotent ones so they become idempotent: (a) `UPDATE users SET email = 'a@b.in' WHERE id = 5`; (b) `UPDATE wallets SET balance = balance + 500 WHERE id = 9`; (c) `INSERT INTO enrolments (student, course) VALUES (3, 42)`; (d) `DELETE FROM carts WHERE id = 11`; (e) send a receipt email.

## Exercise 2

A server receives this sequence for merchant M: (1) K1, refund ₹500 on pay_9; (2) K1, same body, while (1) is still running; (3) K1, same body, after (1) completed; (4) K1, refund ₹700 on pay_9; (5) K2, refund ₹500 on pay_9. What does each request return, and how many refunds exist?

## Exercise 3

PayFlow stores 30 million keys per day with 1.5 KB average records and 2 days of retention. Estimate storage. What changes if retention goes to 7 days?

## Exercise 4

Write the phases and recovery points for a payout operation that (a) checks the merchant's balance, (b) calls a bank transfer API, (c) posts ledger entries. Describe what a retry does after a crash at each point.

## Exercise 5

Review this Android code and list the problems: "On tap, `val key = UUID.randomUUID()`; call `api.pay(order, key)`; on `IOException`, call `pay()` again; on success, show the receipt."

---

# Model Homework Answers

### Exercise 1

* (a) Idempotent — setting a value.
* (b) Not idempotent. Rewrite as an insert of a ledger entry with a unique `posting_id` (e.g. `topup:tp_88`) and derive the balance from entries, or add `WHERE last_posting_id <> 'tp_88'` with an update of that column.
* (c) Not idempotent if duplicates are allowed. Add a unique constraint on `(student, course)` and use `INSERT … ON CONFLICT DO NOTHING`.
* (d) Idempotent — deleting the same row twice leaves it deleted.
* (e) Not idempotent. Record the receipt's event ID in an inbox before sending, or use the email provider's dedupe key if available.

### Exercise 2

| Request | Result |
| ------- | ------ |
| (1) K1, ₹500 | Executes → 201, refund rf_1 |
| (2) K1, same, concurrent | 409 still processing |
| (3) K1, same, after | Replays 201 rf_1 |
| (4) K1, ₹700 | 422 key reused with a different request |
| (5) K2, ₹500 | Executes → 201, refund rf_2 (if ₹500 + ₹500 ≤ captured) |

Two refunds exist: rf_1 and rf_2. Request (5) is a genuine second refund, so business limits still apply.

### Exercise 3

30,000,000 × 1.5 KB = 45 GB per day. With 2 days: **≈ 90 GB**. With 7 days: **≈ 315 GB** — 3.5× more. Partitioning by day keeps expiry cheap either way.

### Exercise 4

| Point | Committed state | Retry after a crash here |
| ----- | --------------- | ------------------------ |
| started | Key claimed | Re-run balance check and continue |
| balance_reserved | Balance hold + payout row with bank ref `po_51` | Bank may or may not have been called: **inquire** `po_51`; send only if the bank says "not found" and it deduplicates by reference |
| bank_done | Bank result stored | Skip bank call; post ledger entries |
| finished | Ledger posted, response stored, key COMPLETED | Replay response |

The bank reference is created before the call and never regenerated.

### Exercise 5

1. A new key per tap — a retry after a timeout creates a second payment.
2. The key isn't persisted — lost on process death.
3. Retrying immediately on `IOException` without backoff or a limit.
4. Treating `IOException` as "safe to repeat" is fine *only* with the same key; here it isn't.
5. No double-tap protection.
6. Showing the receipt on the client's success instead of server-confirmed status.

Fix: create and persist a key per order intent, retry with the same key and capped backoff, move to "confirming" on unknown outcomes, and finish only on server status.

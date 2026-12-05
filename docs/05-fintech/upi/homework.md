# UPI — Homework

## Exercise 1

Build the `upi://pay` URI for payee `fees@payflowbank`, name `EduVerse School`, amount 480,050 paise, reference `inv_2201`, note `Term 2 fees`, currency INR. Percent-encode values and show the amount string.

## Exercise 2

An app polls order status after a UPI payment with waits of 2, 4, 8, 16, 30, 30, 30 … seconds (capped at 30), starting with an immediate poll. How many polls happen in the first 3 minutes? Compare with polling every 2 seconds.

## Exercise 3

Classify each UPI app result as LOOKS_SUCCESSFUL, LOOKS_FAILED or UNKNOWN, given the current attempt is `att_51`: (a) `Status=SUCCESS&txnRef=att_51`; (b) `status=failure&txnRef=att_51`; (c) `Status=SUCCESS&txnRef=att_49`; (d) no result; (e) `responseCode=00`. What does the app do next in every case?

## Exercise 4

Settlement file rows (RRN, tr, ₹): (R1, att_1, 500), (R2, att_2, 1,250), (R3, —, 4,800), (R4, att_4, 799). PayFlow's attempts: att_1 success 500, att_2 pending 1,250, att_3 success 300, att_4 success 699, invoice inv_9 awaiting ₹4,800 by static QR. Classify each and propose actions.

## Exercise 5

Design the EduVerse screen copy and behaviour for a UPI payment that stays pending for 10 minutes. Include what the student sees, what the app does, and what happens if they try to pay again.

---

# Model Homework Answers

### Exercise 1

Amount: 480,050 paise → `4800.50` (480050 / 100 = 4800, remainder 50).

```
upi://pay?pa=fees%40payflowbank&pn=EduVerse%20School&am=4800.50&cu=INR&tr=inv_2201&tn=Term%202%20fees
```

(`@` may also be left unencoded; UPI apps accept both.)

### Exercise 2

Poll times: 0, 2, 6, 14, 30, 60, 90, 120, 150, 180 → **10 polls** in 180 s (counting the poll at exactly 180 s). Polling every 2 s: 0, 2, …, 180 → **91 polls**. Backoff uses about a ninth of the requests while still catching most payments in the first 30 seconds.

### Exercise 3

(a) LOOKS_SUCCESSFUL. (b) LOOKS_FAILED (keys are case-insensitive). (c) UNKNOWN — the reference belongs to another attempt, so it's stale or forged. (d) UNKNOWN. (e) UNKNOWN — no status field. In **every** case the app asks the server for the order's status; the hint only changes the wording while it waits.

### Exercise 4

| Item | Classification | Action |
| ---- | -------------- | ------ |
| R1 / att_1 | Matched | None |
| R2 / att_2 | In file, attempt pending | Mark success (money received), post entries, send webhook |
| R3 (no tr) / inv_9 | Static QR, ₹4,800 | Match to inv_9 by amount, time and payer if unique; else manual review |
| att_3 | Success in ledger, not in file | Investigate: check-status, next file, partner bank query |
| R4 / att_4 | Amount mismatch (799 vs 699) | Exception: investigate before correcting |

### Exercise 5

* **0–30 s:** "Confirming your payment…" with a spinner; polling with backoff.
* **After 30 s:** "Your bank is taking longer than usual. If money was debited, it will either reach EduVerse or be returned to you automatically. Please don't pay again." The order appears in "My orders" as **Pending**.
* **App behaviour:** keep polling with a capped interval while open; stop on background and resume on foreground; a push notification announces the final result.
* **Try again:** the button reuses the same order. If the earlier attempt later succeeds too, PayFlow refunds the extra success automatically and the app shows a refund notice.
* **Exam deadline:** provisional enrolment while pending, released automatically if the payment fails.

# Cards — Homework

## Exercise 1

Apply the Luhn check by hand to `4539 1488 0343 6467` and `4539 1488 0343 6468`. Show the doubled digits and the sum for each.

## Exercise 2

A ₹3,000 authorization is followed by: capture ₹2,500; refund ₹1,000; refund ₹1,600; refund ₹1,500. Which operations succeed, and what is the refundable amount at the end? Work in paise.

## Exercise 3

For each system, say whether it may hold the PAN, the CVV and the last four digits: the merchant's Android app after submission, the merchant's backend, the gateway's vault after authorization, the merchant's analytics pipeline.

## Exercise 4

A course costs ₹4,800 and the fee rate is 1.8%. Compute the fee and the merchant's net in paise. Then write the ledger entries for a full chargeback after settlement, where the merchant has already been paid and the gateway keeps its fee.

## Exercise 5

EduVerse renews subscriptions monthly on saved cards. List what must be recorded at the first payment so that renewals work, and explain what goes wrong if renewals are sent as customer-initiated transactions.

---

# Model Homework Answers

### Exercise 1

`4539148803436467`, from the right, doubling every second digit (positions 2, 4, …):

| Digits (right to left) | 7 | 6 | 4 | 6 | 3 | 4 | 3 | 0 | 8 | 8 | 4 | 1 | 9 | 3 | 5 | 4 |
| ---------------------- | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| After doubling rule | 7 | 3 | 4 | 3 | 3 | 8 | 3 | 0 | 8 | 7 | 4 | 2 | 9 | 6 | 5 | 8 |

Sum = 80 → 80 mod 10 = 0 → **valid**.

`…6468` changes only the last digit from 7 to 8, so the sum becomes 81 → **invalid**. A single wrong digit always changes the sum by a non-multiple of 10, which is why Luhn catches all single-digit errors.

### Exercise 2

| Operation | Check | Result | Refunded so far |
| --------- | ----- | ------ | --------------: |
| Capture 250,000 | ≤ 300,000 authorized | OK | 0 |
| Refund 100,000 | 100,000 ≤ 250,000 | OK | 100,000 |
| Refund 160,000 | 260,000 > 250,000 | **Rejected** | 100,000 |
| Refund 150,000 | 250,000 ≤ 250,000 | OK | 250,000 |

Refundable at the end: **0 paise**. The uncaptured ₹500 of the authorization is released when the authorization is closed.

### Exercise 3

| System | PAN | CVV | Last 4 |
| ------ | --- | --- | ------ |
| Android app after submission | No | No | Yes (display) |
| Merchant backend | No (token only) | No | Yes |
| Gateway vault after authorization | Yes, encrypted | **No** | Yes |
| Analytics pipeline | No | No | Avoid; use a token or fingerprint if needed |

### Exercise 4

Fee = 480,000 × 1.8% = **8,640** paise; net = **471,360** paise.

Chargeback after settlement (the merchant has been paid, so the platform recovers from the merchant):

| Account | Debit | Credit |
| ------- | ----: | -----: |
| merchant_receivable:eduverse | 471,360 | |
| chargeback_loss_pending (or fee absorbed per contract) | 8,640 | |
| card_receivable:acquirer_a (funds pulled back) | | 480,000 |

Debits = credits = 480,000. How the fee is treated depends on the contract; the structure — new balanced entries, originals untouched — doesn't.

### Exercise 5

Record at the first payment: the token (preferably a network token), the customer's explicit consent to recurring charges with amount and frequency, the mandate or agreement reference required in the market (for example an e-mandate in India), the original transaction's network reference, and the 3DS result. Renewals sent as CITs claim the customer is present: the issuer may demand authentication that can't happen, decline them, or flag them as rule violations. Correct MIT flags with the original reference tell the issuer this is an agreed recurring charge.

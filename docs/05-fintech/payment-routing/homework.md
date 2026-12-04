# Payment Routing — Homework

## Exercise 1

Three routes for a ₹2,000 card payment: A (p = 0.90, fee 1.5%), B (p = 0.93, fee 1.9%), C (p = 0.95, fee 2.6%). Compute each route's expected value in paise and rank them. At what approval rate would A match B?

## Exercise 2

A route's EWMA estimate is 0.95 with α = 0.2. It receives five failures, then three successes. Compute the estimate after each result.

## Exercise 3

Classify each situation as "fail over now", "cascade once", "inquire first" or "stop": (a) acquirer A refuses the connection; (b) A times out after sending; (c) A returns a soft decline your allow-list marks as route-related; (d) A returns `lost_or_stolen`; (e) A's breaker is open before sending.

## Exercise 4

A segment has 400 attempts with an observed approval rate of 0.85. What is the approximate standard error? Is a 2-point difference from another route's 0.87 meaningful? What should the router do?

## Exercise 5

Design the checkout-config response EduVerse's app receives, for a moment when UPI partner bank P1 is down, net banking for bank Q is slow and cards are healthy. What does the app show, and what does it not know?

---

# Model Homework Answers

### Exercise 1

Amount 200,000 paise.

| Route | Fee | Net | Expected value |
| ----- | --: | --: | -------------: |
| A | 3,000 | 197,000 | 177,300 |
| B | 3,800 | 196,200 | 182,466 |
| C | 5,200 | 194,800 | 185,060 |

Ranking: **C, B, A**. A matches B when p × 197,000 = 182,466 → p ≈ **0.926**.

### Exercise 2

Each step: rate ← 0.2·result + 0.8·rate.

| After | Estimate |
| ----- | -------: |
| failure 1 | 0.7600 |
| failure 2 | 0.6080 |
| failure 3 | 0.4864 |
| failure 4 | 0.3891 |
| failure 5 | 0.3113 |
| success 1 | 0.4490 |
| success 2 | 0.5592 |
| success 3 | 0.6474 |

### Exercise 3

(a) Fail over now — not sent. (b) Inquire first — A may have approved. (c) Cascade once, within network rules. (d) Stop — hard decline; ask for another method. (e) Fail over now — A was never tried.

### Exercise 4

SE ≈ √(0.85 × 0.15 / 400) ≈ **0.0179**, about 1.8 points. A 2-point difference is barely larger than one standard error, so it isn't reliable evidence. The router should blend with a broader segment's estimate, keep exploring to gather more samples, and avoid switching all traffic on this difference.

### Exercise 5

```json
{
  "methods": [
    { "method": "card", "label": "Credit / debit card", "health": "ok" },
    { "method": "upi", "label": "UPI", "health": "ok" },
    { "method": "netbanking:bank_q", "label": "Bank Q net banking", "health": "degraded",
      "note": "Bank Q is slow right now. UPI or cards may be faster." }
  ]
}
```

UPI stays "ok" because PayFlow can route UPI through another partner bank while P1 is down — the app never learns that P1 exists. The app shows cards and UPI normally and net banking for bank Q with the note. It doesn't know routes, fees, success rates or which partner bank handles its payment.

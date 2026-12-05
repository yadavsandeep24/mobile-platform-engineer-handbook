# Fraud Detection — Homework

## Exercise 1

Out of 200,000 payments, 0.2% are fraud. A model has 85% recall and a 0.5% false-positive rate. How many payments are flagged, and what is the precision? What happens to precision if the fraud rate doubles?

## Exercise 2

For a ₹2,000 purchase with a ₹300 chargeback fee and ₹1,500 margin on genuine sales, compute the fraud probability above which blocking is cheaper than allowing.

## Exercise 3

A device tries cards at these times (minutes): c1 at 0, c2 at 5, c3 at 20, c4 at 50, c1 at 55, c5 at 70, c6 at 75. With a 60-minute window, what is the distinct-cards-per-device count after each attempt? When would a "5 or more" rule trigger?

## Exercise 4

List at least five features you would use to detect promo-code abuse in EduVerse's free-trial flow, and say which you'd avoid for privacy reasons.

## Exercise 5

Fraud losses were ₹1.2 lakh on ₹8 crore of volume last month. Express this in basis points. The team tightened rules and fraud fell to ₹0.8 lakh, but approval rate dropped from 94% to 92% on ₹8 crore of attempted volume with a 30% margin. Was the change worth it?

---

# Model Homework Answers

### Exercise 1

Fraud = 400; genuine = 199,600. True positives = 0.85 × 400 = 340; false positives = 0.005 × 199,600 = 998. Flagged = **1,338**; precision = 340 / 1,338 ≈ **25.4%**.

With 0.4% fraud: fraud 800 → TP 680; genuine 199,200 → FP 996. Precision = 680 / 1,676 ≈ **40.6%**. Precision depends heavily on the base rate.

### Exercise 2

Block if p × (2,000 + 300) > (1 − p) × 1,500 → 2,300p > 1,500 − 1,500p → 3,800p > 1,500 → **p > 0.395**.

### Exercise 3

| Time | Card | Cards seen in last 60 min | Count |
| ---: | ---- | ------------------------- | ----: |
| 0 | c1 | c1 | 1 |
| 5 | c2 | c1, c2 | 2 |
| 20 | c3 | c1, c2, c3 | 3 |
| 50 | c4 | c1–c4 | 4 |
| 55 | c1 | c1–c4 (c1 refreshed) | 4 |
| 70 | c5 | c2 at 5 has expired (70 − 60 = 10 > 5): c1, c3, c4, c5 | 4 |
| 75 | c6 | c1, c3, c4, c5, c6 | 5 |

The rule triggers at **75 minutes**.

### Exercise 4

Use: card fingerprint reuse across trial accounts; device ID reuse; account age; email domain type (disposable providers); number of trials per device and per instrument; time between sign-up and trial start; referral graph links. Avoid: contacts, precise location, other installed apps, anything requiring sensitive permissions — they're intrusive, often restricted by platform policies and privacy law, and unnecessary for this purpose.

### Exercise 5

Before: 1,20,000 / 8,00,00,000 × 10,000 = **15 bps**. After: 80,000 / 8 crore = **10 bps**. Fraud saved: ₹40,000.

Lost approvals: 2% of ₹8 crore = ₹16 lakh of sales; at 30% margin that's **₹4.8 lakh** of lost profit (assuming those customers didn't pay another way). The change cost far more than it saved — a typical false-decline trap. Better: challenge instead of block in the tightened band, and measure again.

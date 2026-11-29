# Observability — Homework

## Exercise 1

Ten requests take 120, 130, 110, 125, 140, 118, 2,900, 122, 135, and 128 ms. Compute the average, p50, and p90 (nearest-rank method). Which number best describes the experience of the slowest users?

## Exercise 2

A metric `checkout_latency` has labels: platform (2 values), app_version (8), bank (40), and method (4). How many time series can it produce? A developer proposes adding `merchant_id` (50,000 values). What happens, and what would you do instead?

## Exercise 3

An SLO allows 0.1% failures over 30 days. In the last hour, 1.44% of requests failed. What is the burn rate, and how long would the full 30-day budget last at this rate?

## Exercise 4

Rewrite this log line as a structured event, removing personal data and adding useful context: `"User Ravi (ravi@example.com, +91 9876543210) payment of Rs 500 to merchant 7781 failed: bank timeout after 30s"`.

## Exercise 5

A payment involves the app (300 ms of on-device work), the API gateway (20 ms), the payment service (80 ms of its own work), a fraud check (150 ms), and the bank (2,100 ms), with the fraud check and bank called sequentially by the payment service. Draw the trace as nested spans and compute the total time the user waits. Which span would you optimize first?

---

# Model Homework Answers

### Exercise 1

Sorted: 110, 118, 120, 122, 125, 128, 130, 135, 140, 2,900.

* Average = 4,028 ÷ 10 = **402.8 ms**
* p50 (5th value) = **125 ms**
* p90 (9th value) = **140 ms**; p100 (max) = 2,900 ms

The average is inflated by one outlier yet still hides it. p50 describes typical users; the slowest user (2.9 s) is only visible at the top percentiles or the maximum — with more traffic, p99 would capture it.

---

### Exercise 2

2 × 8 × 40 × 4 = **2,560 series**.

Adding `merchant_id`: 2,560 × 50,000 = **128 million series** — far too many to store or query, with a large cost increase. Instead, keep the metric's labels as they are, record `merchant_id` in logs and trace attributes for per-merchant investigation, and, if merchants need dashboards, aggregate per merchant in a separate pipeline (or only for the top merchants by volume).

---

### Exercise 3

Burn rate = 1.44% ÷ 0.1% = **14.4×**.

At 14.4×, the 30-day budget lasts 30 ÷ 14.4 ≈ **2.1 days** — 50 hours. This hour alone consumed 1/720 × 14.4 ≈ 2% of the monthly budget. That's a page-worthy fast burn.

---

### Exercise 4

```json
{
  "event": "payment_failed",
  "reason": "bank_timeout",
  "timeout_ms": 30000,
  "amount_bucket": "100-1000",
  "merchant_id": "7781",
  "bank": "HDFX",
  "method": "upi",
  "app_version": "3.8.0",
  "platform": "android",
  "trace_id": "4bf92f3577b34da6",
  "session_id": "s-91f2"
}
```

Removed: name, email, and phone number. The amount is bucketed (or kept only if needed and allowed). Added: reason code, bank, method, version, platform, and trace ID for correlation.

---

### Exercise 5

```
app span                         ────────────────────────────── 2,650 ms
  on-device work                 ███ 300 ms
  API gateway                       ─────────────────────────── 2,350 ms
    payment service (own work)       ██ 80 ms
      fraud check                       ███ 150 ms
      bank                                 ████████████████ 2,100 ms
```

Total = 300 + 20 + 80 + 150 + 2,100 = **2,650 ms**.

The bank span dominates (79% of the wait). It's external, so options include picking faster routes or gateways for that bank, setting user expectations with a progress state, and checking whether the fraud check can run in parallel with steps that don't depend on it. On-device work (300 ms) is the largest part the team controls fully.

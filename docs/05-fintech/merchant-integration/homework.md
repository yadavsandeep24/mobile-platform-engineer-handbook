# Merchant Integration — Homework

## Exercise 1

Events for order `edu_51` arrive in this order: `refund.processed` (evt_3), `order.paid` (evt_1), `order.paid` (evt_1 again), `refund.created` (evt_2). PayFlow's current state for the order is "paid, fully refunded". Describe what EduVerse's processor does for each event (a) if it applies payloads directly and (b) if it re-fetches state and applies forward-only transitions.

## Exercise 2

A settlement report has payments of ₹1,999, ₹4,800 and ₹799 with a 2% fee each (fees rounded to the nearest paisa), and a refund of ₹799 with no fee returned. Compute gross, fees, refunds and net payout in paise.

## Exercise 3

A webhook handler is written as: "parse JSON body; if `type == order.paid`, mark order paid and send receipt; compare `signature` header to HMAC of the re-serialized JSON with `==`; return 200". List the problems and rewrite the steps.

## Exercise 4

EduVerse's sync job runs every 5 minutes and checks orders awaiting payment for more than 10 minutes. If webhooks are completely down, what is the worst-case delay from payment to fulfilment, ignoring processing time? What if the job runs every 15 minutes with a 30-minute threshold?

## Exercise 5

Design the permissions and checks for EduVerse's support refund tool: who can refund how much, what is checked, and what is logged.

---

# Model Homework Answers

### Exercise 1

**(a) Apply payloads directly:** evt_3 sets "refunded"; evt_1 sets "paid" (wrong — moves backwards, may re-grant access); the duplicate evt_1 sets "paid" again (and may send another receipt without dedupe); evt_2 sets "refund pending". Final state is wrong.

**(b) Re-fetch:** evt_3 → fetch "paid, fully refunded" → apply AWAITING → PAID → (FULFILLED if applicable) → REFUNDED, revoke access. evt_1 → fetch same state → no transitions apply. Duplicate evt_1 → rejected by event-ID dedupe. evt_2 → fetch same state → nothing. Final state correct: refunded.

### Exercise 2

| Payment | Gross | Fee (2%) |
| ------- | ----: | -------: |
| ₹1,999 | 199,900 | 3,998 |
| ₹4,800 | 480,000 | 9,600 |
| ₹799 | 79,900 | 1,598 |

Gross payments = 759,800; fees = 15,196; refunds = 79,900. Net payout = 759,800 − 15,196 − 79,900 = **664,704 paise** (₹6,647.04).

### Exercise 3

Problems: signature checked after acting on the payload (and after parsing); HMAC computed over re-serialized JSON instead of raw bytes; non-constant-time `==`; no timestamp check (replays); no event dedupe (duplicate receipts); payload state applied directly (ordering); receipt sent synchronously (slow handler, retries); no conditional transition.

Rewrite: read raw body → verify HMAC over `timestamp.rawBody` with constant-time compare → check timestamp tolerance → insert event ID (skip if duplicate) → store and enqueue → return 200. Asynchronously: fetch the order from PayFlow → apply forward-only conditional transitions → on PAID → FULFILLED, grant access and enqueue the receipt through an outbox.

### Exercise 4

An order paid at t becomes eligible at t + 10 min; the job may have just run, so the next run is up to 5 minutes later: worst case **≈ 15 minutes**. With a 15-minute interval and a 30-minute threshold: up to **≈ 45 minutes**.

### Exercise 5

* **Roles:** tier-1 agents up to a per-refund limit (e.g. one course price) and a daily total; supervisors above that; finance approval for very large or bulk refunds.
* **Checks:** order is paid or fulfilled; refund amount ≤ paid − prior refunds (with a row lock); reason code required; duplicate-intent check via idempotency key created when the agent opens the refund form.
* **Effects:** refund record first, then provider call; access revoked when a full refund is confirmed.
* **Logging:** agent, order, amount, reason, approver, timestamps, provider refund ID; anomaly alerts on unusual refund volume per agent.

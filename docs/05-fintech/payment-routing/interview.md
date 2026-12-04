# Payment Routing — Interview Questions

## Beginner

1. What is payment routing?
2. Why would a merchant or gateway use more than one acquirer?
3. Why might the same card be approved through one acquirer and declined through another?
4. Why must a refund go through the same acquirer as the original payment?
5. Why shouldn't a mobile app decide which acquirer to use?

## Intermediate

1. Describe the stages of a routing pipeline.
2. How do you estimate a route's success rate, and why segment the estimate?
3. How do you combine approval rate and fees into one routing score?
4. What is the exploration–exploitation trade-off in routing?
5. When is it safe to fail over to another route during a checkout?

## Senior

1. An acquirer's approval rate for one large issuer drops overnight. How does your router respond?
2. How do you avoid feedback loops and noise in dynamic routing?
3. How would you evaluate a new routing strategy before rolling it out?
4. How do saved-card tokens affect routing?
5. Design the data path that keeps routing statistics fresh without slowing payments.

## Staff Engineer

1. Design PayFlow's routing platform for cards and UPI.
2. What guardrails and observability does a dynamic router need?
3. A large merchant wants to route between PayFlow and a competitor gateway. How would you design that orchestration layer?

---

# Model Interview Answers

## Beginner

### Q1. What is payment routing?

**Answer**

Payment routing is choosing which path — which gateway, acquirer or partner bank — processes each payment attempt. A router looks at the payment (method, card type, amount, currency) and the current health and performance of each path, then picks the one most likely to approve it at a reasonable cost, while respecting rules such as contracts and regulations.

---

### Q2. Why would a merchant or gateway use more than one acquirer?

**Answer**

With a single acquirer, its outage stops all card payments. Several acquirers give resilience: traffic moves to the others when one fails. They also differ in approval rates and fees, so routing between them can raise approvals and lower costs, and multiple providers give negotiating leverage.

---

### Q3. Why might the same card be approved through one acquirer and declined through another?

**Answer**

Acquirers differ in how they format and enrich authorization messages, which network features they support, their connectivity to issuers, and their own risk rules. They also have their own incidents and configuration problems. The issuer sees slightly different requests and may decide differently, so approval rates vary by acquirer, issuer and card type.

---

### Q4. Why must a refund go through the same acquirer as the original payment?

**Answer**

Only the acquirer that processed the payment knows that transaction: its references, its settlement and its link to the issuer's records. A refund sent to a different acquirer has nothing to refund against. So follow-up operations — captures, voids, refunds, status inquiries and disputes — are "sticky" and use the route stored on the original attempt.

---

### Q5. Why shouldn't a mobile app decide which acquirer to use?

**Answer**

The app doesn't have the data — live success rates, fees, contracts, circuit-breaker states — and routing logic in an app can't change quickly, because users update slowly. Routes can change minute by minute on the server. The app should let the user pick a payment method and show method health from the server; the server picks the route.

---

## Intermediate

### Q1. Describe the stages of a routing pipeline.

**Answer**

First, **eligibility**: filter routes by method, network, currency, merchant configuration, contracts, regulation and circuit-breaker state. Second, **scoring**: estimate each route's approval probability for this segment and combine it with fees (and sometimes latency) into a value. Third, **selection**: pick the best, or occasionally another route for exploration. Fourth, keep an ordered list of **fallbacks** for safe failover. The whole decision costs O(r log r) for *r* routes, a few milliseconds at most, because statistics are read from memory.

---

### Q2. How do you estimate a route's success rate, and why segment the estimate?

**Answer**

Use recent outcomes: a sliding window of the last *N* results or an EWMA updated after each result. Segment by route × method × network × issuer × card type, because a route's overall average hides large per-issuer differences. Narrow segments are noisy with few samples, so require a minimum count and fall back to broader segments below it. Separate technical failures from customer-caused declines, so routes aren't blamed for customers with no balance.

---

### Q3. How do you combine approval rate and fees into one routing score?

**Answer**

Use expected net value: P(approve) × (amount − fee). For ₹1,000, a route with 92% approval and a 1.8% fee is worth 0.92 × 982 = ₹903.44, while 94% and 2.0% is worth 0.94 × 980 = ₹921.20, so the more expensive route wins. Compute fees in integer minor units from basis points; only the probability is floating point. Real scores may add latency and contract terms, and adjust for customers who retry with another method after a decline.

---

### Q4. What is the exploration–exploitation trade-off in routing?

**Answer**

Exploiting means sending traffic to the route currently estimated best. If you only exploit, you stop learning about other routes and miss when one recovers or improves. Exploring sends some traffic to other routes to keep estimates fresh, at a small cost in approvals today. Strategies include ε-greedy (a fixed small fraction), UCB (favour uncertain routes) and Thompson sampling (sample from each route's success distribution). It's the multi-armed bandit problem.

---

### Q5. When is it safe to fail over to another route during a checkout?

**Answer**

When the first attempt definitely didn't reach the bank: connection refused, a "not processed" response, or the route's breaker already open. Then trying another route is safe. After a timeout, the first route may have approved, so failing over risks a double debit; resolve the first attempt's status first, or rely on the order/attempt model to refund a duplicate. Soft declines with route-related codes may be cascaded once, within network rules; hard declines never.

---

## Senior

### Q1. An acquirer's approval rate for one large issuer drops overnight. How does your router respond?

**Answer**

The segment's EWMA or windowed rate for that acquirer and issuer falls as results arrive; once it drops below the alternatives' expected value, scoring sends that issuer's traffic to other acquirers, while other issuers stay unaffected. Exploration keeps a small share flowing so recovery is noticed. If failures are technical (timeouts), the route's breaker trips sooner. Alerts fire on the segment-level drop with decline-code breakdowns, on-call contacts the acquirer, and decision logs show which payments moved and when. After recovery, traffic shifts back gradually as estimates rise.

---

### Q2. How do you avoid feedback loops and noise in dynamic routing?

**Answer**

Feedback loops arise when a route gets worse traffic (riskier customers) and looks worse because of it, then gets even less. Counter with segmentation (compare like with like), measuring technical success separately from approvals, exploration that sends random traffic everywhere, and offline analysis on randomized slices. Noise comes from small samples: enforce minimum sample sizes, fall back to broader segments, use smoothing (lower α) and require differences larger than the standard error before switching. Cap how quickly a route's traffic share can change.

---

### Q3. How would you evaluate a new routing strategy before rolling it out?

**Answer**

Replay first: use decision logs and exploration data to estimate offline how the new strategy would have performed (counterfactual evaluation works only where exploration provides data on alternative routes). Then run an online experiment: randomly assign a slice of traffic, compare approval rate, cost, latency and duplicate rates against control, and wait for enough attempts for statistical significance. Check per-segment results so an overall win doesn't hide a regression for a major issuer. Roll out gradually with a kill switch.

---

### Q4. How do saved-card tokens affect routing?

**Answer**

A gateway vault token can only be charged through that gateway, which locks saved cards to its routes. Network tokens can be used through any acquirer that supports them, so routing stays flexible, and they often improve approval rates. For merchants using several gateways, vault portability or network tokens are needed to route saved-card payments freely. Routers must also respect each route's support for token types and recurring flags, and keep merchant-initiated renewals linked to their original transactions.

---

### Q5. Design the data path that keeps routing statistics fresh without slowing payments.

**Answer**

The payment path only reads: routing nodes keep segment statistics in memory. Each attempt result is published to an event stream (after the attempt is committed). A statistics service consumes the stream, aggregates per segment (counts, windowed counts, EWMAs) and pushes snapshots to routing nodes every few seconds, or nodes update local counters directly from the stream. Breaker state comes from a separate fast health signal on technical errors. If the statistics pipeline lags or fails, nodes keep the last snapshot and, beyond a staleness limit, fall back to static rules. Monitor end-to-end freshness as an SLI.

---

## Staff Engineer

### Q1. Design PayFlow's routing platform for cards and UPI.

**Answer**

**Inputs:** a route registry (capabilities, fees, contracts, merchant enablement) and constraint rules (method, network, currency, regulation).

**Signals:** statistics per segment from an attempt-result stream; health from per-route breakers.

**Decision:** filter → expected-value score (approval model or segment estimates, fees, latency) → selection with bounded exploration → fallbacks, all in-memory within a few milliseconds. UPI routes across partner banks use the same pipeline, with bank health and rate limits.

**Execution:** safe-failover rules based on failure classification; sticky follow-ups from the attempt record.

**Governance:** decision logs, an experiment framework, operator overrides (pin, cap, disable) and a kill switch to static rules.

**SLOs:** for example decision latency p99 under a few milliseconds and statistics freshness under a minute (illustrative), with routing availability matching checkout's.

**Rollout:** shadow mode first (compute decisions, don't act), then small traffic slices per method.

---

### Q2. What guardrails and observability does a dynamic router need?

**Answer**

**Guardrails:** hard constraints as filters; minimum samples and segment fallbacks; limits on how fast a route's share can change; exploration caps; breakers that override scores; allow-listed cascading codes with a maximum count; operator pins and caps; staleness-triggered fallback to static rules; a global kill switch.

**Observability:** approval rate, cost and latency per route and segment; traffic share over time; exploration share; breaker transitions; statistics freshness; failover and cascade counts; duplicate-success refunds; decision-log sampling for audits; experiment dashboards.

Alerts on segment-level approval drops, share swings and statistics staleness, each with runbooks.

---

### Q3. A large merchant wants to route between PayFlow and a competitor gateway. How would you design that orchestration layer?

**Answer**

The orchestration layer sits in the merchant's backend (or with an orchestration provider) and treats each gateway as a route. It needs a normalized model of orders, attempts and outcomes across gateways, the same way a gateway normalizes acquirers. Saved cards must be portable — network tokens or vault-to-vault migration — or routing is limited to new cards. Idempotency keys are per gateway attempt, derived from the order. Failover follows the safe rules: not-sent only, or after status resolution. Webhooks from both gateways are normalized into one event stream, and reconciliation runs per gateway. Routing uses per-gateway success rates per segment, with exploration and a kill switch. As PayFlow, support this openly: clear status APIs, token portability and accurate decline codes make PayFlow a better route.

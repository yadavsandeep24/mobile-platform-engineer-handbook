# Fraud Detection — Interview Questions

## Beginner

1. What is card testing?
2. What are the four common decisions a risk engine can make?
3. Why is accuracy a bad metric for fraud models?
4. What is a velocity rule?
5. Why can't strong authentication stop scams?

## Intermediate

1. Explain precision, recall and false-positive rate for a fraud model.
2. What is the base-rate problem, and how does it affect fraud decisions?
3. Why do fraud labels arrive late, and why does blocking create missing labels?
4. What is a feature store, and why must features be point-in-time correct?
5. How do Play Integrity and App Attest help fraud detection, and why aren't they hard gates?

## Senior

1. Design velocity counters that work across many scoring servers at high volume.
2. How would you detect and stop a card-testing attack in progress?
3. How do you choose a decision threshold?
4. The model scores well offline but performs worse in production. What do you check?
5. How would you design scam warnings in a UPI app without annoying every user?

## Staff Engineer

1. Design PayFlow's real-time risk platform.
2. How do you measure the true cost of your fraud system, including false declines?
3. How should fraud controls change when AI agents make purchases for users?

---

# Model Interview Answers

## Beginner

### Q1. What is card testing?

**Answer**

Card testing is when fraudsters with a list of stolen card numbers make many small payments, often automated, to find out which cards still work. Approved cards are then used for larger fraud elsewhere. It shows up as many different cards from one device or IP, many declines and tiny amounts, and it leaves merchants with chargebacks and fees.

---

### Q2. What are the four common decisions a risk engine can make?

**Answer**

Allow the payment, challenge it by asking for more proof (3-D Secure, an OTP or a biometric check), send it for manual review by an analyst, or block it. Challenges are especially useful for medium-risk payments, because genuine customers usually pass them easily while fraudsters with only stolen details usually can't.

---

### Q3. Why is accuracy a bad metric for fraud models?

**Answer**

Fraud is rare — often a fraction of a percent of payments. A model that never flags anything would still be over 99% accurate while catching no fraud at all. Fraud teams use precision (how many flagged payments are really fraud), recall (how much fraud is caught), false-positive rate and the money involved instead.

---

### Q4. What is a velocity rule?

**Answer**

A velocity rule limits how often something happens within a time window — for example, no more than five different cards from one device in an hour, or no more than three declines per card in ten minutes. Automated attacks produce bursts that normal customers don't, so velocity rules are cheap and effective, especially against card testing.

---

### Q5. Why can't strong authentication stop scams?

**Answer**

In a scam, the genuine customer is tricked into making the payment themselves, using their own phone, PIN or approval. Authentication proves it's really them, which it is. Defences instead focus on context and friction: showing the verified payee name, warning about risky first payments to new payees, and making it easy to stop and report.

---

## Intermediate

### Q1. Explain precision, recall and false-positive rate for a fraud model.

**Answer**

Precision is TP / (TP + FP): of the payments flagged, the share that were fraud. Recall is TP / (TP + FN): of all fraud, the share flagged. False-positive rate is FP / (FP + TN): of genuine payments, the share wrongly flagged. Lowering the threshold raises recall but lowers precision and raises FPR. Computing them is a single O(n) pass over scored, labelled payments; production evaluation also weights by amount.

---

### Q2. What is the base-rate problem, and how does it affect fraud decisions?

**Answer**

When fraud is rare, even an accurate model flags mostly genuine payments. With 0.1% fraud, 90% recall and a 1% false-positive rate, flagging 100,000 payments catches 90 frauds but also 999 genuine ones — precision about 8%. Blocking all flagged payments would turn away eleven good customers per fraud stopped. That's why the flagged zone is usually challenged rather than blocked, and only the highest scores are blocked.

---

### Q3. Why do fraud labels arrive late, and why does blocking create missing labels?

**Answer**

Most labels come from chargebacks and fraud reports, which arrive days to weeks after the payment, so recent payments can't yet be labelled "not fraud"; training uses data old enough for labels to mature. Blocked payments never complete, so their true outcome is never observed — the model can't learn whether it was right to block them. A small random holdout of borderline payments that are allowed or challenged gives unbiased labels.

---

### Q4. What is a feature store, and why must features be point-in-time correct?

**Answer**

A feature store serves the same features two ways: an online store with the latest values for millisecond reads during scoring, and an offline store with history for training. Training features must reflect only what was known at the time of each payment; using later information (for example a velocity count that includes events after the payment) leaks the future into training, so the model looks better offline than it performs live. Sharing feature code between both paths avoids training–serving skew.

---

### Q5. How do Play Integrity and App Attest help fraud detection, and why aren't they hard gates?

**Answer**

Play Integrity returns a signed verdict about whether a request comes from the genuine app on a device passing integrity checks; App Attest lets Apple attest that a Secure Enclave key belongs to a genuine app instance, then signs assertions for later requests. They make scripted and modified clients much easier to detect. But genuine users can fail them — older or unsupported devices, custom ROMs, the Simulator — so they're risk features that usually trigger a challenge, not automatic blocks. Verification always happens on the server with a fresh nonce.

---

## Senior

### Q1. Design velocity counters that work across many scoring servers at high volume.

**Answer**

Keep counters in a shared low-latency store keyed by type, entity and window (for example `cards_per_device:d7:1h`), updated by a stream processor from payment events so scoring only reads. Use time-bucketed counters (one per minute, summed over the window) to bound memory, with TTLs so expired buckets disappear. For distinct counts at scale, use sets with expiry for small cardinalities and HyperLogLog for large ones. Key cards by vault fingerprint, never PAN. Shard by key, replicate for availability, and if the store is slow, fall back to conservative rules. Monitor update lag, since stale counters miss bursts.

---

### Q2. How would you detect and stop a card-testing attack in progress?

**Answer**

Detect it with alerts on per-merchant spikes in small authorizations, decline rates, distinct cards per device/IP/account and new-account creation. Respond in layers: tighten velocity limits on the affected merchant, force 3DS for new devices and accounts, rate-limit the card-entry and confirm endpoints, block identified devices, IP ranges and accounts, and require attestation where possible. Coordinate across merchants, since attackers rotate. Afterwards, refund or void any approved test payments to limit chargebacks, label the attack data for training, and make emergency rules permanent only if they don't hurt genuine conversion.

---

### Q3. How do you choose a decision threshold?

**Answer**

From costs, not model metrics alone. For blocking, compare expected fraud loss — probability × (amount + chargeback fee) — with expected profit from a genuine sale. For challenges, include challenge drop-off and the fact that most fraudsters fail. Use thresholds that can vary by amount and merchant category. Validate on recent label-matured data weighted by amount, then run an online experiment measuring fraud basis points, approval rate, challenge rate and conversion. Revisit thresholds as fraud patterns, models and costs change.

---

### Q4. The model scores well offline but performs worse in production. What do you check?

**Answer**

First, leakage: training features that used information unavailable at decision time, or labels correlated with features in ways production lacks. Second, training–serving skew: different code or data sources for online and offline features, defaults for missing values, stale online features. Third, label definitions and maturity windows. Fourth, distribution shift: new fraud patterns, new merchants, seasonal changes. Fifth, selection bias from the previous model's blocks. Tools: log online features with each decision and compare them with offline recomputation, monitor feature drift, and evaluate on a recent holdout.

---

### Q5. How would you design scam warnings in a UPI app without annoying every user?

**Answer**

Trigger warnings on risk, not on every payment: first payment to a new payee, an unusually high amount for this user, a payee recently reported, keywords in the note, or a collect request from an unknown payee. Make warnings specific ("Receiving money never needs your UPI PIN") and show the payee's verified name. Add friction proportional to risk — a confirm step, a short delay for very large first-time transfers. Measure warning rate, cancel rate after warnings and scam reports, and A/B test wording. Keep a fast "report and block payee" path, and feed reports back into payee risk scores.

---

## Staff Engineer

### Q1. Design PayFlow's real-time risk platform.

**Answer**

**Ingestion:** payment, login and device events into a stream.

**Features:** a stream processor maintains velocity counters and online features in a low-latency store; an offline store with point-in-time joins feeds training.

**Decisioning:** within a tens-of-milliseconds budget, fetch features, evaluate rules (hard limits, merchant rules, emergency rules) and model scores, combine into allow/challenge/review/block with reasons, and fall back to rules if the model is slow.

**Operations:** case management for reviews; a label pipeline from chargebacks, reports and analyst decisions with maturity windows; holdouts.

**Model lifecycle:** training, shadow scoring, canary rollout and drift monitoring.

**Privacy:** data minimization, fingerprints instead of PANs, access controls and retention limits.

**SLOs:** for example p99 decision latency under the budget and availability matching checkout, with fail-safe behaviour defined per merchant.

**Rollout:** new rules and models in shadow mode first, then staged traffic.

---

### Q2. How do you measure the true cost of your fraud system, including false declines?

**Answer**

Total cost = fraud losses + chargeback fees + false declines + challenge drop-off + review costs + infrastructure. Fraud losses come from matured chargeback and report labels, in basis points of volume. False declines are hardest: estimate them with holdouts (allow or challenge a random slice of would-be declines and measure how many turn out genuine), customer-retry data and experiments that vary thresholds. Challenge drop-off comes from funnel analytics by issuer and device. Report all components together per merchant segment, so teams don't optimize fraud losses while silently losing more in genuine sales.

---

### Q3. How should fraud controls change when AI agents make purchases for users?

**Answer**

Treat the agent as a new channel with its own risk profile. Require that every purchase maps to an explicit, server-recorded user approval with amount and payee limits, and check the payment against it. Bind agent sessions to the user's authenticated device and apply per-session and per-day spending limits. Watch for signals of prompt injection or compromise: sudden new payees, purchases outside the user's history, rapid repeated attempts. Use step-up challenges to the human for anything unusual. Log agent context with each decision for investigation, and evaluate controls with adversarial test scenarios before broad rollout.

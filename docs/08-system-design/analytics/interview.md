# Analytics — Interview Questions

## Beginner

1. What is product analytics, and how is it different from observability?
2. What is an event, and what does a good event contain?
3. What is a funnel?
4. What is a retention cohort?
5. Why do analytics SDKs batch events?

## Intermediate

1. What is a tracking plan, and why do teams need one?
2. How do you link anonymous and signed-in activity?
3. How do you handle events that arrive late or twice?
4. How does an A/B test establish causation?
5. What should never be sent in analytics events?

## Senior

1. Design a mobile analytics SDK that is reliable but light on battery and data.
2. What mistakes make A/B test results untrustworthy?
3. How would you estimate the sample size an experiment needs?
4. Why shouldn't revenue dashboards be built from client events?
5. How do you handle consent and deletion requests across the analytics pipeline?

## Staff Engineer

1. Design EduVerse's analytics platform for 2 million daily users across four platforms.
2. Two dashboards report different numbers of weekly active users. How do you investigate and prevent it?
3. How would you evaluate whether an AI tutor feature improves learning outcomes?

---

# Model Interview Answers

## Beginner

### Q1. What is product analytics, and how is it different from observability?

**Answer**

Product analytics records what users do — opening screens, starting quizzes, completing payments — and turns it into answers about the product: funnels, retention, engagement, and experiment results. Observability measures whether the system is working — errors, latency, crashes — to detect and fix problems quickly. Analytics informs product decisions over days and weeks; observability drives operational responses in minutes. They can share infrastructure but differ in accuracy, latency, and retention needs.

---

### Q2. What is an event, and what does a good event contain?

**Answer**

An event is a record that something happened, such as `quiz_submitted`. A good event has a unique event ID (for deduplication), a standardized name from the tracking plan, a schema version, a pseudonymous user or anonymous ID, a session ID, the time it happened (and when it was received), context such as app version and platform, experiment assignments, and a small set of typed properties with clear units. It never contains personal data like names, emails, or card numbers.

---

### Q3. What is a funnel?

**Answer**

A funnel counts how many users complete each step of a process in order — for example, quiz started, question answered, quiz submitted, results viewed — and the conversion rate between steps. It shows where users drop off: if 85% answer a question but only 70% of those submit, the submission step deserves attention. Funnels are usually computed per user within a time window and segmented by platform, version, or experiment group.

---

### Q4. What is a retention cohort?

**Answer**

A cohort is a group of users who started in the same period, such as students who signed up in the same week. Retention analysis measures what share of each cohort returns after a day, a week, or a month. Comparing cohorts shows whether changes — a new onboarding flow, for instance — make newer users stick around better than older ones, which overall active-user counts can hide.

---

### Q5. Why do analytics SDKs batch events?

**Answer**

Sending each event as its own network request would wake the device's radio constantly, wasting battery and data, and would create enormous request volumes for the collector. SDKs instead store events in a local queue and upload them in compressed batches — every few dozen events, every few seconds, or when the app goes to the background. Batching also makes offline use natural: events wait in the queue until the network returns.

---

## Intermediate

### Q1. What is a tracking plan, and why do teams need one?

**Answer**

A tracking plan is a registry of every analytics event: its name, properties, types, units, meaning, and owner. Without one, teams and platforms invent inconsistent names and units, events silently break, and dashboards disagree. The plan makes analytics a contract: new events are reviewed, SDK functions are generated from it (so misspelled events don't compile), and the pipeline validates incoming events against it, rejecting or quarantining mismatches.

---

### Q2. How do you link anonymous and signed-in activity?

**Answer**

On install, the SDK generates a random anonymous ID and attaches it to all events. When the user signs in, the SDK starts attaching the user ID and sends an identify or alias event linking the anonymous ID to the user ID; the pipeline then attributes earlier anonymous events to that user. On sign-out, the SDK generates a new anonymous ID so the next person on a shared device isn't merged with the previous one. Identifiers are pseudonymous — never emails or phone numbers.

---

### Q3. How do you handle events that arrive late or twice?

**Answer**

Late events come from offline devices and delayed uploads; duplicates come from retried batches. Give every event a UUID generated on the device and deduplicate by it in the pipeline. Store both event time and received time, analyze by event time, partition tables by event date, and reprocess recent partitions as late data arrives (for example, recompute the last 3 days nightly). Correct clearly impossible device times using the received time and a recorded clock offset.

---

### Q4. How does an A/B test establish causation?

**Answer**

Users are randomly assigned to control or treatment, so the only systematic difference between groups is the change being tested; differences in outcomes beyond what chance explains can be attributed to the change. Assignment must be stable (hash of user ID and experiment name), the primary metric and sample size must be decided in advance, and a statistical test (such as a two-proportion z-test) quantifies how likely the observed difference would be by chance. Comparing users who chose to use a feature against those who didn't doesn't establish causation, because those groups differ in other ways.

---

### Q5. What should never be sent in analytics events?

**Answer**

Names, emails, phone numbers, addresses, government IDs, card or account numbers, UPI IDs, passwords or tokens, precise locations unless essential and consented, message or note contents, and other free text that might contain any of these. Sensitive values that are useful for analysis, such as payment amounts, should be bucketed. Use pseudonymous identifiers, enforce the rules in the schema, and scrub at ingestion as a safety net.

---

## Senior

### Q1. Design a mobile analytics SDK that is reliable but light on battery and data.

**Answer**

Generated, typed tracking functions write events to a persisted, bounded queue (SQLite or a file) off the main thread, each with an event ID, timestamps, and context. A flush policy uploads gzip-compressed batches when 50 events accumulate, every 30–60 seconds while active, and when the app moves to the background, using the platform scheduler (WorkManager, `BGTaskScheduler`) for retries with exponential backoff, and preferring Wi-Fi for low-priority bulk data. Events are deleted only after the collector acknowledges them. High-frequency signals are aggregated on device. The SDK respects consent before uploading, supports remote configuration for sampling and kill switches, and measures its own CPU, memory, and network overhead.

---

### Q2. What mistakes make A/B test results untrustworthy?

**Answer**

Non-random or unstable assignment (users switching groups across devices or sessions); peeking at results repeatedly and stopping when they look significant; changing the primary metric after seeing data; running too small a sample; sample ratio mismatch (groups not matching their intended split, indicating a bug); novelty effects in short tests; testing many metrics or segments without correcting for multiple comparisons; interference between experiments; and logging differences between variants, such as one variant losing events. Pre-registration, sample ratio checks, guardrail metrics, and fixed durations guard against these.

---

### Q3. How would you estimate the sample size an experiment needs?

**Answer**

Decide the baseline rate, the minimum effect worth detecting, the significance level (usually 5%), and the power (usually 80%). For proportions, a standard approximation is n per group ≈ (z₁₋α/₂ + z₁₋β)² × (p₁(1 − p₁) + p₂(1 − p₂)) ÷ (p₂ − p₁)². Detecting a change from 60% to 61% needs about 37,000 users per group; from 60% to 63%, about 4,100. Smaller effects need far more users, so the minimum detectable effect drives feasibility. Then run the test for at least the computed sample and full weekly cycles.

---

### Q4. Why shouldn't revenue dashboards be built from client events?

**Answer**

Client events are best-effort: they can be lost (app killed before upload, consent denied, ad blockers on web), duplicated (retries without dedupe), delayed, or spoofed, and they reflect what the client saw, not what the payment system settled — a "payment_completed" event can precede a later failure or refund. Revenue and payment counts must come from the authoritative ledger in the backend. Client analytics remains valuable for explaining behavior (where users drop off, which UI they used), and can be joined with ledger data by payment ID.

---

### Q5. How do you handle consent and deletion requests across the analytics pipeline?

**Answer**

Record consent state per user and per purpose, enforce it in the SDK (don't upload without consent; buffer while unknown, discard on denial) and in the pipeline (drop events lacking consent). For deletion, design for it from the start: use pseudonymous IDs mapped to a person in one identity service, propagate deletion requests to raw event tables, derived tables, exports, and third-party tools, and apply retention limits so backups age out. Track requests to completion within legal deadlines, and audit regularly that no personal data entered events.

---

## Staff Engineer

### Q1. Design EduVerse's analytics platform for 2 million daily users across four platforms.

**Answer**

Start with a schema registry holding the tracking plan, from which typed SDK code is generated for Android, iOS, Flutter, and web, and CI checks that new events are registered. SDKs batch and compress events with event IDs, consent gating, and stricter defaults for minors. A collector writes to a stream (about 300 million events a day, peaks of tens of thousands per second), where processing validates, deduplicates, enriches, and quarantines bad events, then lands data in a partitioned columnar warehouse by event date, with late-data reprocessing. Modeled tables provide sessions, funnels, cohorts, and experiment metrics, and an experimentation service handles stable assignment, sample ratio checks, and pre-registered analyses. Data quality checks alert on volume drops per event and platform. Access controls, retention limits, and deletion workflows enforce privacy. Track ingestion lag, invalid-event rates, and cost per million events.

---

### Q2. Two dashboards report different numbers of weekly active users. How do you investigate and prevent it?

**Answer**

Compare definitions first: what counts as "active" (any event, or specific events), which identity (device, anonymous ID, or user ID, and how they're merged), time zone and week boundaries, whether test and internal accounts are excluded, which platforms are included, and whether late data and deduplication are applied. Then compare the underlying queries and data sources, sampling, and refresh times. Usually the cause is a definition or identity difference. Prevent recurrence with a single, documented, version-controlled metric definition in a semantic layer that all dashboards use, data quality tests, and ownership for each core metric.

---

### Q3. How would you evaluate whether an AI tutor feature improves learning outcomes?

**Answer**

Define outcome metrics that reflect learning, not just usage: scores on subsequent quizzes on the same topics, mastery progression, and retention of material over weeks, plus engagement and satisfaction as secondary metrics and guardrails such as time spent and answer accuracy. Run a randomized experiment with stable assignment by student, stratified by grade and baseline performance, for long enough to see learning effects. Watch for confounders like students using the tutor to get answers without learning (compare unassisted assessments), and monitor cost per student. Analyze heterogeneous effects across segments, and combine quantitative results with qualitative teacher feedback before rolling out widely.

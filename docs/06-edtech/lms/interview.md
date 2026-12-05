# Learning Management System — Interview Questions

## Beginner

1. What is a Learning Management System?
2. What is the difference between a course, a module, a lesson and a content item?
3. What is an enrollment, and why is it more than a yes/no flag?
4. Why should progress be keyed by item ID rather than by position?
5. What is a prerequisite, and what does "locked" mean for a lesson?

## Intermediate

1. How would you model roles so a person can be a teacher in one class and a parent in another?
2. How does a mobile app fetch a course outline efficiently?
3. How do you compute lesson lock states from a prerequisite graph, and what is the complexity?
4. How do you make progress events safe against retries and late arrivals?
5. Why must per-student progress never be cached on a shared CDN?

## Senior

1. A teacher reorganises a course mid-term and students' progress breaks. How do you redesign course editing?
2. How would you grant access to a paid course using a payment provider's webhooks?
3. How do you keep progress percentages identical on Android, iOS and web?
4. What changes in your LMS design when most learners are minors?
5. How would you debug "my progress went back to zero" reports from production?

## Staff Engineer

1. Design the LMS core for EduVerse to serve thousands of schools and millions of students.
2. How would you design progress tracking so it scales, stays correct offline, and supports analytics?
3. Build versus integrate: when would you support SCORM, xAPI and LTI, and how would you roll them out?

---

# Model Interview Answers

## Beginner

### Q1. What is a Learning Management System?

**Answer**

A Learning Management System (LMS) is software that stores courses, decides who may access them, delivers the content, and records each learner's progress. Teachers use it to build and publish courses, students use it to learn, and parents or administrators use it to see how learners are doing. In a mobile product, the LMS is mostly a set of data models and APIs that phone, tablet and web clients all share.

---

### Q2. What is the difference between a course, a module, a lesson and a content item?

**Answer**

They form a tree. A course (Class 10 Physics) contains modules (Motion), a module contains lessons (Acceleration), and a lesson contains content items such as a video, a reading or a quiz. Content items are the smallest unit that can be completed. Progress is recorded on items and rolled up into lessons, modules and the course.

---

### Q3. What is an enrollment, and why is it more than a yes/no flag?

**Answer**

An enrollment links a person to a course. It has a state — invited, pending payment, active, completed, withdrawn or expired — and each state controls what the learner can do. For example, a pending-payment student may see a preview, while an expired student keeps their progress history but can't open lessons. A plain boolean can't express these differences, so bugs appear around refunds, expiries and re-enrollment.

---

### Q4. Why should progress be keyed by item ID rather than by position?

**Answer**

Teachers reorder and move lessons. If progress were stored as "lesson 3 is complete", moving a lesson would move or lose everyone's progress. With stable item IDs, the record says "item i17 is complete" no matter where i17 appears in the outline. Stable IDs also let progress carry over between course versions.

---

### Q5. What is a prerequisite, and what does "locked" mean for a lesson?

**Answer**

A prerequisite is a lesson that must be completed before another lesson can be opened. A lesson is locked when at least one of its prerequisites isn't complete yet. Good apps show why a lesson is locked ("Finish Acceleration first") so the learner knows what to do next instead of thinking the app is broken.

---

## Intermediate

### Q1. How would you model roles so a person can be a teacher in one class and a parent in another?

**Answer**

Model permissions as grants: `(person, role, scope)`. The scope is a node such as a tenant, course, section or a single student. Asha can hold `teacher` on section 10-A and `parent` on student Ravi. A check asks whether the person has a grant whose role allows the action on the object or one of its ancestors. With an index on `(person_id)`, a check costs a lookup plus a walk up a few ancestors — O(depth × grants), tiny in practice. On mobile, the server returns the user's effective capabilities per screen, so the app hides buttons it can't use, while the server still enforces every check.

---

### Q2. How does a mobile app fetch a course outline efficiently?

**Answer**

It fetches a compact outline — IDs, titles, order, types, durations, prerequisites — and not lesson bodies or media URLs. The app caches the outline locally and revalidates it with `If-None-Match` and the stored ETag; if nothing changed the server returns 304 with no body. Lesson bodies and signed media URLs load lazily when a lesson opens. The shared outline can sit on a CDN, while the per-student progress rollup is a separate, private response.

---

### Q3. How do you compute lesson lock states from a prerequisite graph, and what is the complexity?

**Answer**

Prerequisites form a directed acyclic graph. Visit lessons in topological order using Kahn's algorithm: start with lessons that have no prerequisites, and add a lesson to the queue once all its parents have been visited. When visiting, mark it locked if any prerequisite isn't complete, otherwise complete or available from its own items. Each lesson and edge is processed once, so it's O(V + E) time and O(V) extra space. If fewer than V lessons are visited, there is a cycle — the editor should reject that on save.

---

### Q4. How do you make progress events safe against retries and late arrivals?

**Answer**

Give each event a client-generated `eventId` and deduplicate on the server, so a retried request has no extra effect. Fold events into a per-item state that only moves forward — not started, in progress, complete — and keep "best score" as a maximum. Then a late "in progress" event from an offline device can't overwrite "complete". Each fold is an O(1) upsert keyed by `(person, item)`. On the device, events go into a transactional outbox so they survive app kills.

---

### Q5. Why must per-student progress never be cached on a shared CDN?

**Answer**

A shared cache serves the same response to everyone who requests the same URL. If progress were cached there, one student could receive another's progress — a privacy breach, and with minors a serious one. Personal responses must use `Cache-Control: private` or `no-store`, and personalisation should never depend only on a URL parameter. Shared data like the outline can be cached publicly; the split between shared and personal data should be designed into the API.

---

## Senior

### Q1. A teacher reorganises a course mid-term and students' progress breaks. How do you redesign course editing?

**Answer**

Move to draft-and-publish with immutable versions. Teachers edit a draft; publishing creates version N+1, and each enrollment pins a version. Students already in the course stay on their version until they migrate (opt-in, or at a term boundary). Migration maps progress by stable item IDs and lists what's new or removed. The ETag changes only when the pinned version changes, so caching remains simple. I'd add an editor warning that shows "38 students are mid-module; they'll stay on version 3", and track migration success and progress-regression reports as signals.

---

### Q2. How would you grant access to a paid course using a payment provider's webhooks?

**Answer**

Create the payment intent with an idempotency key tied to the order, and put the enrollment in pending payment. Grant access only when the server receives and verifies the provider's signed "payment succeeded" webhook — never from the client's success screen. Upsert an entitlement keyed by `orderId`, then activate the enrollment; duplicate webhooks hit the same row and change nothing. Handle refunds and chargebacks by revoking the entitlement. Add a reconciliation job that compares payments with entitlements daily, because webhooks can be delayed or lost, and alert on mismatches.

---

### Q3. How do you keep progress percentages identical on Android, iOS and web?

**Answer**

Define the rule once. Either the server computes the rollup and clients display it, or the rule lives in shared code (for example Kotlin Multiplatform or a shared Rust/TS module) with the same test vectors on every platform. Specify weighting (item count or minutes), rounding (round half up to whole percent) and what counts as complete per item type. Then add cross-platform contract tests that feed the same outline and progress to each client and compare outputs. Divergent percentages look like sync bugs to users, so it's worth monitoring client-reported values against server values.

---

### Q4. What changes in your LMS design when most learners are minors?

**Answer**

Least privilege and minimal collection become defaults. Parents get grants scoped to their own children; teachers see only their sections; support staff access is time-boxed and audited. Collect only data with a clear educational purpose, set retention periods, and avoid detailed behavioural tracking without need. Consent flows must follow applicable law — for example COPPA, GDPR and India's DPDP Act require parental consent in many cases — reviewed by legal counsel. Send external tools and AI services opaque IDs instead of names. Shared family devices need per-profile data partitions and quick, safe profile switching.

---

### Q5. How would you debug "my progress went back to zero" reports from production?

**Answer**

First, gather signals: affected users' platforms, app versions, course versions, and the time of the report. Check whether the course was edited or a new version published around then — position-keyed progress or a migration bug is a classic cause. Inspect the user's progress event log for non-monotonic folds (an older event overwriting newer state) and duplicated or missing events. On the client, check whether a cache clear or profile switch loaded an empty local store before sync finished, and whether the UI shows local state while the server rollup loads. Add a metric for progress regressions per item and an alert, and fix the root cause with monotonic folds and version pinning.

---

## Staff Engineer

### Q1. Design the LMS core for EduVerse to serve thousands of schools and millions of students.

**Answer**

**Model:** tenants (schools) → classes/sections → courses; immutable course versions with stable item IDs; enrollments as state machines pinned to versions; scoped grants for permissions; item-level progress.

**Services:** a catalogue service (drafts, versions, outlines), an enrollment and entitlement service (with PayFlow webhooks), a permission service with cached grant lookups, and a progress service that ingests idempotent events.

**Delivery:** outlines are versioned JSON served through a CDN with ETags; progress rollups are private API responses; lesson bodies and media are fetched lazily with signed URLs.

**Scale:** partition progress by tenant or person; keep active terms hot and archive older terms. Shared courses (national curriculum) are stored once and referenced by many tenants.

**SLOs:** for example, course open p95 under a target on 3G and progress-event acceptance at a high success rate; observe outline 304 ratio, event dedupe rate, progress-regression count and permission-denied rates.

**Rollout:** start with one tenant cohort, migrate in-place courses into versions behind a flag, run old and new progress calculations in shadow mode and compare before switching.

**Privacy:** least-privilege grants, audit logs for staff access, retention policies per tenant, and opaque IDs for third parties.

---

### Q2. How would you design progress tracking so it scales, stays correct offline, and supports analytics?

**Answer**

Separate the **operational** path from the **analytical** path. Clients write progress events (`eventId`, `itemId`, kind, position or score, client time) into an outbox and push them in batches. The progress service deduplicates by `eventId`, folds each event into a monotonic per-item state with an O(1) upsert, and publishes the accepted event to a stream. Clients pull the folded state with a cursor, as in Offline Sync. Analytics consumes the stream into a warehouse for cohort and funnel analysis, with pseudonymised IDs and an aggregation threshold for teacher dashboards. Budgets: batch size and sync frequency tuned for battery and data; server capacity planned on peak events per second (school start times create spikes). Signals: outbox age on clients, duplicate rate, out-of-order rate, fold rejections and lag from event to dashboard. Rollout with dual writes and a comparison job before cutting reads over.

---

### Q3. Build versus integrate: when would you support SCORM, xAPI and LTI, and how would you roll them out?

**Answer**

Support them when the business needs content or tools you don't own. LTI 1.3 is usually first: it lets schools plug in external labs and tools with signed launches, and it costs mostly an OIDC/JWT integration and a grade-passback endpoint. xAPI is useful if partners must report learning events into your system or if schools want data exported to their own learning record store. SCORM matters for corporate and publisher content packages; it requires a web runtime in a WebView on mobile, which is the hardest part (offline, suspend data, small screens). I'd roll out behind tenant-level flags, starting with LTI for one partner, measure launch success, latency and support tickets, and define data-sharing rules (minimum identity, opaque IDs for minors) before any partner goes live.

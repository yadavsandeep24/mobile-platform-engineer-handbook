# Staff Engineer Interviews — Homework

## Exercise 1

Prepare a past project deep dive outline for your most significant project (or a plausible one for practice), using the seven parts from [§4](./README.md#4-how-the-loop-works): context, role, hard decisions, alignment, execution, results and reflection.

## Exercise 2

EduVerse's app has slow builds (about 25 minutes on CI), weekly flaky-test failures and a crash rate that rises after most releases. You have one quarter. Apply the strategy framework: list what you'd diagnose, three options, your decision, a phased plan and success metrics.

## Exercise 3

Write SLIs and SLOs for EduVerse's offline quiz feature, and explain how the error budget would affect release decisions.

## Exercise 4

Write the outline of an RFC (headings plus one or two sentences each) proposing that all new EduVerse Android modules depend on `core:network-api` instead of their own HTTP clients.

## Exercise 5

A staff candidate's answer to "how would you consolidate three design systems?" is: "I'd build one design system with all the best components and tell teams to switch by Q3." List what's missing, and rewrite the answer in five to seven sentences.

---

# Model Homework Answers

### Exercise 1

Example outline — **"Unifying offline sync across EduVerse"**:

1. **Context:** three teams had built separate offline sync; data-loss reports and duplicated bug fixes cost each team time every sprint, and offline mattered for students with poor connectivity.
2. **Role:** I identified the problem, wrote the RFC, led the design and the first integration, and coordinated the migration across three teams; another engineer owned the backend sync protocol.
3. **Hard decisions:** build vs adopt an existing library (built, because conflict policies were domain-specific); per-entity pluggable conflict resolution vs one global policy (pluggable, because attendance and notes needed different rules).
4. **Alignment:** the notes team objected that migration would delay a launch; we agreed they'd migrate last, after the library had proven itself.
5. **Execution:** piloted with quizzes; took two quarters instead of one, because migrating existing local data was harder than expected — I flagged the slip early with a revised plan.
6. **Results:** data-loss reports dropped to near zero; new offline features went from months to weeks; the library had a dedicated owner team within a year.
7. **Reflection:** I'd budget explicitly for data migration from the start, and bring the most sceptical team into the design earlier.

---

### Exercise 2

* **Diagnose:** build scans and profiling (which tasks dominate?), flaky-test history (which tests, why?), crash reports by release (new crashes from what kinds of changes?), and interviews with engineers about release pain.
* **Options:** (A) invest in build speed only; (B) fix release quality only — test stability plus rollout gates; (C) a combined programme: quick build wins, quarantine and fix flaky tests, staged rollout with crash gates.
* **Decision:** C, sequenced so each step pays off: release quality affects users, build speed affects every engineer daily.
* **Plan:** weeks 1–3: baseline metrics, quarantine the top flaky tests, turn on build caching. Weeks 4–8: modularize the slowest module boundaries, add crash-rate gates to staged rollouts. Weeks 9–12: fix quarantined tests with owning teams, add a startup and crash check to release criteria.
* **Metrics:** CI build P50 from about 25 minutes toward a target such as 10; flaky failures per week toward near zero; crash-free users after release no worse than before release; release frequency.

---

### Exercise 3

* **SLI 1 — durability:** fraction of quiz attempts submitted on a device that reach the server within 7 days. **SLO:** 99.99% over 28 days.
* **SLI 2 — sync latency:** fraction of attempts that reach the server within 10 minutes of the device being online. **SLO:** 99% over 28 days.
* **SLI 3 — screen stability:** crash-free sessions on quiz screens. **SLO:** 99.9%.

Error budget use: if the durability budget (0.01% of attempts) is being consumed — any lost submissions — all non-essential changes to sync code stop until the cause is fixed, and the next release's rollout is slowed. If the latency budget is nearly spent, the team prioritizes sync performance work over new quiz features for the rest of the window. With plenty of budget left, changes ship at normal staged-rollout speed.

---

### Exercise 4

* **Title:** All new Android modules use `core:network-api`.
* **Context:** Five feature modules ship their own HTTP setup; we've had two auth-refresh incidents and inconsistent retry behaviour this year.
* **Goals and non-goals:** consistent auth, retries and timeouts for new code; migrating existing modules is out of scope for this RFC.
* **Proposal:** new modules depend only on `core:network-api`; `core:network-impl` is wired in the app module; a lint or dependency check blocks direct HTTP client dependencies in feature modules.
* **Alternatives:** guidelines without enforcement (rejected: they haven't worked); migrating everything now (deferred: high cost, separate RFC).
* **Risks and mitigations:** API too limited for some features → an extension process with the platform owners; build-time impact → measured in a pilot.
* **Rollout:** pilot in one new module, then enforce for all new modules from a stated date.
* **Success metrics:** zero new modules with their own HTTP clients; networking incidents in new code.
* **Open questions:** ownership of `core:network-impl` long-term.

---

### Exercise 5

Missing: diagnosis of why there are three design systems; input from the teams that own them; options and trade-offs; a phased plan; success metrics; ownership; and any acknowledgement that mandates without support rarely work.

> "First I'd find out why there are three — different products, platforms or brand needs — and what each team values in its own. I'd measure the cost of the split: duplicated components, inconsistent UX and time spent on each. If consolidation is worth it, I'd write an RFC proposing a shared foundation (tokens, typography, core components) owned by a small platform team, while product-specific components stay with their teams. We'd pilot it on one product's new screens, measure adoption and development speed, and let feedback shape the components before asking others to migrate. Migration would happen screen by screen as teams touch them, supported by tooling and documentation rather than a hard deadline. Success would be measured by shared component usage, UI consistency issues and time to build new screens, reviewed quarterly."

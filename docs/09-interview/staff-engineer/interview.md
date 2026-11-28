# Staff Engineer Interviews — Interview Questions

## Beginner

1. What is a staff engineer, and how is the role different from a senior engineer?
2. What is a design doc or RFC, and why do staff engineers write so many?
3. What is an SLO?
4. Why do staff engineers prefer incremental migrations to rewrites?
5. What does it mean for a staff engineer to be a "multiplier"?

## Intermediate

1. How would you structure a past project deep dive?
2. What is an error budget, and how does it change team behaviour?
3. How do you get a team you don't manage to adopt your proposal?
4. How do you choose which problems to work on as a staff engineer?
5. What is pre-wiring, and why does it matter?

## Senior

1. Our three apps have separate networking stacks and recurring incidents. What would you do in your first six months?
2. How would you set up performance budgets across many teams sharing one mobile app?
3. Leadership wants to move all apps to a cross-platform framework within a year. How do you respond?
4. Two senior tech leads strongly disagree on an architecture decision that affects both teams. How do you resolve it?
5. How do you make sure an initiative you led keeps working after you move on?

## Staff Engineer

1. Design a reliability strategy for a payments company's mobile apps and SDK, including SLOs, observability and rollout.
2. Every team wants to ship AI features. How do you set the technical strategy?
3. You've joined a company whose mobile engineering is slow and fragile. How do you decide what to fix first, and how do you show progress to leadership?

---

# Model Interview Answers

## Beginner

### Q1. What is a staff engineer, and how is the role different from a senior engineer?

**Answer**

A staff engineer is typically the first level above senior on the individual-contributor track. A senior engineer mostly creates impact through their own strong work and by leading their team's projects. A staff engineer creates impact across teams: setting technical direction, solving problems no single team owns, aligning people around decisions and growing other engineers. The role is less about writing the most code and more about making many engineers more effective.

---

### Q2. What is a design doc or RFC, and why do staff engineers write so many?

**Answer**

A design doc or RFC (request for comments) is a written proposal that describes a problem, the options considered and a recommended approach, and invites feedback. Staff engineers work across teams they don't manage, so writing is how they share reasoning with many people at once, gather objections early and record decisions for the future. A good document lets people who weren't in the meeting understand why a choice was made.

---

### Q3. What is an SLO?

**Answer**

An SLO (service level objective) is a target for a measured indicator of service quality over a time window — for example, "99.9% of checkouts complete without a client error over 28 days". The measured quantity is the SLI (service level indicator). SLOs turn vague goals like "be reliable" into numbers that teams can track, alert on and use to make trade-offs between shipping features and improving reliability.

---

### Q4. Why do staff engineers prefer incremental migrations to rewrites?

**Answer**

Incremental migrations deliver value at each step, limit the damage if something goes wrong, and can be reversed feature by feature, usually behind remote flags. A big-bang rewrite delivers value only at the end, competes with feature work for a long time, and concentrates risk in a single switch-over. On mobile, where a bad release can take weeks to fix through app stores, limiting risk matters even more.

---

### Q5. What does it mean for a staff engineer to be a "multiplier"?

**Answer**

It means their main impact is making other engineers more effective rather than doing all the work themselves. Examples include building tools and guardrails that prevent whole classes of bugs, writing documents that let teams make good decisions independently, mentoring engineers into owners, and removing cross-team blockers. A multiplier's success shows in the team's results, and their initiatives keep working after they move on.

---

## Intermediate

### Q1. How would you structure a past project deep dive?

**Answer**

I'd cover: the business context and why the project mattered; my precise role; the hardest decisions, with the alternatives and why I chose as I did; how I aligned people, including who disagreed; how execution went, including setbacks; measured results; and what I'd do differently. I'd pick a project at the scope of the target level, prepare to go deep on any decision, and be explicit when a decision was someone else's. The interviewer will probe, so I'd know the details, not just the summary.

---

### Q2. What is an error budget, and how does it change team behaviour?

**Answer**

An error budget is the amount of unreliability an SLO allows: with a 99.9% target, 0.1% of requests or sessions may fail in the window. Teams "spend" it on risky changes. When plenty is left, they ship at normal speed; when it's nearly exhausted, they slow rollouts and prioritize reliability work. It turns arguments between product speed and reliability into an agreed, data-driven rule — ideally agreed with product leadership before an incident, not during one.

---

### Q3. How do you get a team you don't manage to adopt your proposal?

**Answer**

Start with their problems, not my solution: show data about a pain they feel, and listen to their constraints. Write a proposal that explains the options and trade-offs, and pre-wire it with their tech lead. Pilot it on my own team or one willing team, measure results, and share them. Make adoption cheap with migration guides, tooling and support. Leave room for their input to change the proposal — ownership increases adoption. If it still doesn't fit them, accept that the proposal may need to change.

---

### Q4. How do you choose which problems to work on as a staff engineer?

**Answer**

I look for problems with high impact on users or the business that no single team owns or can solve alone — for example recurring cross-team incidents, duplicated platforms or performance on the devices most users have. I gather data on cost and frequency, talk to engineering and product leaders about their priorities, and check where my skills and position give leverage. I deliberately keep the list short, two or three at a time, and revisit it each quarter, saying no or "not yet" to the rest.

---

### Q5. What is pre-wiring, and why does it matter?

**Answer**

Pre-wiring means discussing a proposal one-to-one with key stakeholders before the formal review. It surfaces objections early, when they're cheap to address, lets people shape the proposal so they feel ownership, and avoids anyone being surprised or put on the spot in a group meeting. By the time the review happens, the main concerns are already known and handled, so the meeting can focus on remaining questions and a decision.

---

## Senior

### Q1. Our three apps have separate networking stacks and recurring incidents. What would you do in your first six months?

**Answer**

First month: listen to each team and gather data — incident root causes, integration times, and how the stacks differ — and establish baseline metrics. If the diagnosis is inconsistent retries, auth and timeouts with no owner, I'd propose two phases in an RFC: first a shared policy applied in all three stacks, which reduces incidents quickly; then one platform client, piloted in one app on one feature, and migrated incrementally behind remote flags, comparing error rates on both paths. The SDK might keep a dependency-free variant. I'd pre-wire the tech leads and the director, agree success metrics (fewer incidents, faster integrations), and set up ownership so the platform has a team or rotating owners rather than depending on me.

---

### Q2. How would you set up performance budgets across many teams sharing one mobile app?

**Answer**

Pick a few user-centred metrics — cold start P90, slow and frozen frames on key screens, crash and ANR rates, app size and peak memory — measured on reference devices per tier and in production. Set targets from current data and competitive benchmarks. Assign each screen or flow to an owning team with a dashboard. Enforce automatically: CI benchmarks and size checks that fail or warn on regression, and staged rollouts that pause on vitals regressions. Make compliance easy with shared libraries and guidance. Review budgets quarterly and treat breaches as work with an owner and a date.

---

### Q3. Leadership wants to move all apps to a cross-platform framework within a year. How do you respond?

**Answer**

I'd engage with the goal behind it — usually faster delivery or lower cost — rather than accept or reject the plan outright. I'd propose a time-boxed evaluation: build one demanding real feature in the framework and measure startup, frame rates, memory, size, crash rate and developer productivity against native. I'd assess risks: platform integrations, the SDK's constraints, team skills and hiring. Then I'd recommend an incremental path — new features in the framework embedded in existing apps — with explicit go/no-go criteria at milestones, rather than a one-year rewrite. That gives leadership the speed they want with a way to stop if the evidence doesn't support it.

---

### Q4. Two senior tech leads strongly disagree on an architecture decision that affects both teams. How do you resolve it?

**Answer**

I'd meet each separately to understand their reasoning and the constraints behind it; often they're optimizing for different things. Then I'd write a short document framing the decision: the shared goal, each option's trade-offs stated fairly, and the criteria that matter — and get both to agree the framing is accurate. Where facts are disputed, I'd suggest a quick spike or benchmark. If they still disagree, the decision goes to whoever owns it, often me or a director, with the reasoning recorded and dissent noted. Afterwards I'd make sure both commit to the decision, and set a checkpoint to revisit it if the data changes.

---

### Q5. How do you make sure an initiative you led keeps working after you move on?

**Answer**

Design for it from the start: an explicit owning team or rotation, not me; documentation of the reasoning, operations and common problems; guardrails in tooling — lint rules, CI checks and templates — so the right path is the default; metrics and dashboards with alerts that reach the owners; and onboarding so new engineers learn it. I'd grow one or two engineers into experts during the project and hand over gradually, staying available for a while as an advisor. The test is whether the metrics hold steady six months after I leave.

---

## Staff Engineer

### Q1. Design a reliability strategy for a payments company's mobile apps and SDK, including SLOs, observability and rollout.

**Answer**

Define user-centred SLIs per critical journey — for checkout, attempts ending in a definitive outcome without an unrecoverable client error — measured by joining client events from the app and SDK with server outcomes via idempotency keys. Agree SLOs and error budgets with product and leadership, and use budget burn to decide rollout speed and reliability priorities. Observability: crash, ANR and journey SLIs segmented by app and SDK version, OS and device tier, plus server metrics by client version, with alerts on version-segmented regressions. Rollout: every risky change behind remote flags, staged rollouts and phased releases gated automatically on SLIs, kill switches for SDK features, and server-side fixes preferred. Process: blameless incident reviews tied to budget consumption, quarterly SLO reviews, and clear component ownership. For the SDK, add compatibility checks and version-segmented telemetry, since merchants update slowly.

---

### Q2. Every team wants to ship AI features. How do you set the technical strategy?

**Answer**

Start by inventorying planned use cases and risks, then establish shared foundations: an AI gateway that owns provider keys, auth, rate limiting and model routing; shared safety filters with stricter policies for children's products; per-team cost attribution and budgets; shared evaluation sets and quality monitoring, with every prompt or model change evaluated before rollout; and one small mobile SDK for streaming, cancellation and errors. Define an on-device policy by device tier with cloud fallback. Add a lightweight review for new AI features. Pilot with one or two teams, measure quality, cost and incidents, then expand. Keep it a paved road that teams want to use, rather than a gate that slows them down.

---

### Q3. You've joined a company whose mobile engineering is slow and fragile. How do you decide what to fix first, and how do you show progress to leadership?

**Answer**

Spend the first weeks listening and measuring: interview engineers and product leaders, and gather data on build times, release frequency, crash and ANR rates, incident causes, flaky tests and lead time for changes. Identify the few constraints that slow everything — for example a 40-minute build or manual release process — and the biggest sources of fragility. Pick one quick win to build trust and one or two structural investments, each with baseline metrics and targets. Write a short strategy document that ties them to business outcomes such as release speed and user-facing stability. Report progress monthly with the same metrics, explain setbacks honestly, and adjust priorities as data comes in.

# AI Agents — Interview Questions

## Beginner

1. What is an AI agent?
2. What is tool calling?
3. Why must a user confirm some agent actions?
4. Why do agents need a maximum number of steps?
5. What is the difference between a workflow and an agent?

## Intermediate

1. Walk through the agent loop, including what happens when a tool fails.
2. How do you write good tool definitions?
3. How do you make agent actions safe to retry?
4. Why do agent runs get expensive as they get longer, and how do you control it?
5. How do short-term and long-term memory work in an agent?

## Senior

1. How do you defend an agent against prompt injection through tool results?
2. Design permission tiers for an agent in a payments app.
3. How do you evaluate an agent before and after release?
4. How would you run agents that outlive a mobile app session?
5. How do you expose app actions to system assistants on iOS and Android?

## Staff Engineer

1. Design PayFlow's support agent platform.
2. An agent created 40 duplicate reminders for one student overnight. How do you investigate and prevent it?
3. When should a team not build an agent, and how do you make that call?

---

# Model Interview Answers

## Beginner

### Q1. What is an AI agent?

**Answer**

An AI agent is a system where a language model repeatedly decides on an action — usually calling a tool such as "get timetable" — and the application runs it and shows the model the result. The loop continues until the model gives a final answer or a limit stops it. This lets the model use live data and take actions instead of only writing text. The application stays in control of what actually runs.

---

### Q2. What is tool calling?

**Answer**

Tool calling is when an app describes functions to a model — each with a name, a description, and the arguments it accepts — and the model responds with a structured request to call one, such as `get_quiz_scores` with specific arguments. The app then decides whether to run it, runs it, and sends the result back. The model itself never executes code or calls APIs. Tool calling is the building block of agents.

---

### Q3. Why must a user confirm some agent actions?

**Answer**

Some actions change things in the world — creating reminders, sending messages, requesting refunds — and the model can misunderstand a request or be manipulated by text it read. Asking the user to confirm the exact effect before running the action means mistakes are caught before they happen. Read-only actions usually don't need confirmation. The riskier and less reversible the action, the stronger the check should be.

---

### Q4. Why do agents need a maximum number of steps?

**Answer**

A model can get stuck repeating the same tool call, wander between tools, or keep trying a task it can't complete. Without a limit, such a run would keep spending money, time, and API quota. A step limit, together with token and time budgets, stops runaway runs. When a limit is hit, the app shows what was done and lets the user decide what to do next.

---

### Q5. What is the difference between a workflow and an agent?

**Answer**

In a workflow, code defines the steps in order — for example, retrieve passages, generate an answer, check citations — and the model is called at specific points. In an agent, the model decides which step comes next based on what it has seen. Workflows are predictable, cheaper, and easier to test; agents handle open-ended tasks whose path varies. Most features should start as workflows.

---

## Intermediate

### Q1. Walk through the agent loop, including what happens when a tool fails.

**Answer**

The app sends the model the goal, instructions, and tool definitions. The model returns either a final answer or a tool call. For a tool call, the app validates the arguments against the schema and business rules, checks permissions and tier, asks the user if it's a write, then runs the tool and appends the result to the transcript. If the tool fails, the error message is appended as the observation instead of crashing the run, so the model can retry with different arguments, try another tool, or explain the problem. The loop repeats until a final answer or a guard (steps, tokens, time, loop detection) stops it, and every step is logged.

---

### Q2. How do you write good tool definitions?

**Answer**

Give each tool a short, distinct name and a description written like documentation: what it does, when to use it, and what it returns. Define arguments with a strict schema — types, enums, required fields, ranges — so outputs can be validated and constrained. Keep tools narrow and non-overlapping, since similar tools confuse the model, and offer only the tools a task needs, because definitions cost tokens on every step. Return compact, structured results with clear error messages, and attach a tier and limits to each tool on the server side.

---

### Q3. How do you make agent actions safe to retry?

**Answer**

When the model proposes a side-effecting action, the server records it as a pending action with a unique `actionId`. Approval and execution use that ID as an idempotency key: the server stores the outcome the first time and returns the same outcome for any repeat, so network retries, double taps, or a re-run agent step don't execute it twice. Tools that call downstream services pass the key along, as payment APIs do. Clients also guard against double submission in the UI.

---

### Q4. Why do agent runs get expensive as they get longer, and how do you control it?

**Answer**

Each step is a model call that re-sends the whole transcript — instructions, tool definitions, and every previous call and result. Input at step k is roughly B + Δ(k − 1), so total input across K steps grows with K². Control it by capping steps, returning compact tool results, summarising older steps, offering only relevant tools, routing simple steps to cheaper models, running independent tool calls in parallel, and enforcing per-run and per-user token budgets. Monitor steps and tokens per task to catch loops.

---

### Q5. How do short-term and long-term memory work in an agent?

**Answer**

Short-term memory is the run's transcript in the context window: everything the model has seen in this task. It's limited by the window and cost, so old steps get summarised. Long-term memory is information stored outside the model across runs, such as preferred study times or past plans; relevant items are retrieved into the prompt at the start of a run, often using embedding search. Long-term memory is personal data, so it must be scoped per user, visible, editable, and deletable.

---

## Senior

### Q1. How do you defend an agent against prompt injection through tool results?

**Answer**

Assume any text the agent reads — emails, documents, web pages, merchant messages, even tool outputs — can contain instructions, and design so a hijacked model still can't cause harm. Label tool results as untrusted data in the prompt. Keep tools least-privilege and scoped to the current user and task; don't expose dangerous capabilities at all. Validate every tool argument with deterministic rules (allowed recipients, amount limits, same-account checks), require human confirmation of exact effects for writes, and block exfiltration patterns such as links carrying data. Log tool calls with the content that preceded them, alert on anomalies, and red-team with injected content, adding successful attacks to the evaluation set.

---

### Q2. Design permission tiers for an agent in a payments app.

**Answer**

Read tier: payment status, settlement records, ticket history — scoped to the merchant from the session and run automatically, with amounts returned from the ledger. Reversible-write tier: drafting replies, adding internal notes, creating tasks — require the human agent's confirmation and are editable. Money tier: refund requests — the model proposes, a rules engine validates eligibility, amount against the refundable balance, and limits; a human approves; the payments service executes with an idempotency key. Some capabilities, such as issuing payouts or changing bank details, are never exposed. Every tier has rate limits, and every action is logged with its approver.

---

### Q3. How do you evaluate an agent before and after release?

**Answer**

Before release, build a task suite of realistic goals with sandboxed fake tools and success checks, including edge cases, tool failures, ambiguous requests, and injection attempts. Run each task several times, since behaviour varies, and measure task success, steps and tokens, tool error rate, forbidden-action attempts, and guard trips; review trajectories manually for a sample. Gate prompt, model, and tool changes on these results. After release, trace every run, track success signals (approval rate, user satisfaction, escalations), cost per task, and safety incidents, and replay real runs against new versions in the sandbox before rollout.

---

### Q4. How would you run agents that outlive a mobile app session?

**Answer**

Run the loop on the server, which holds credentials and state, and persist each run with an ID, steps, pending actions, and budgets. The app starts a run, then subscribes to progress by `runId` via polling, server-sent events, or push notifications, and can re-attach after being backgrounded or killed. When an approval is needed, the server pauses the run and notifies the user; the approval can come from any device. Tools that must run on the device are returned to the app as requests, executed after confirmation, and their results posted back. Runs have timeouts and expire if approvals never come.

---

### Q5. How do you expose app actions to system assistants on iOS and Android?

**Answer**

On iOS, define App Intents: typed `AppIntent` structs with `@Parameter` properties and a `perform()` method, which makes actions available to Siri, Shortcuts, and Spotlight; the system collects parameters and the app can call `requestConfirmation` before side effects. On Android, expose actions through the platform's shortcut and assistant integration mechanisms with clearly defined parameters. In both cases the principle is the same as a server-side agent: offer narrow, typed actions, confirm side effects, enforce authorisation inside the app, and avoid exposing destructive operations.

---

## Staff Engineer

### Q1. Design PayFlow's support agent platform.

**Answer**

A server-side agent service runs the loop through the model gateway with versioned prompts. A tool registry defines each tool's schema, tier, scope, and rate limits; tools wrap existing services (payments read APIs, ledger, ticketing, the refund-request service), each enforcing the agent's merchant scope and the human agent's permissions. Money actions go through the rules engine and a human approval with server-issued `actionId`s used as idempotency keys; payouts and bank detail changes are never exposed. Inputs are redacted and labelled untrusted. Runs are persisted, bounded by steps, tokens, and time, and traced per step; run records capture approvals for audit. Evaluation uses a sandbox task suite with fake tools and injection cases, gating releases; online metrics include resolution time, approval rate, refund error rate, cost per ticket, and safety incidents, with feature-flag rollouts and rollback.

---

### Q2. An agent created 40 duplicate reminders for one student overnight. How do you investigate and prevent it?

**Answer**

Pull the run records and traces for that student: how many runs, how many `create_reminders` calls, whether each had its own approval, and whether retries reused action IDs. Likely causes: a retry path that re-executed approvals without idempotency, a client resubmitting on reconnect, a scheduled job restarting the same run repeatedly, or a model loop that a missing loop detector didn't stop with writes auto-approved. Clean up the duplicates and notify the student. Prevent recurrence with idempotency keys on every write, per-run and per-day limits on tool calls, loop detection on repeated identical calls, approval required per batch, and alerts on unusual write volumes per user. Add the scenario to the evaluation suite.

---

### Q3. When should a team not build an agent, and how do you make that call?

**Answer**

Don't build an agent when the steps are known in advance (use a workflow), when a single model call suffices, when actions are high-stakes and can't be made reversible or confirmable, when latency must be low and predictable, or when the team can't yet evaluate and observe multi-step behaviour. Decide by writing down the task's possible paths: if they're few and stable, encode them; if they vary widely with the data, an agent may help. Estimate cost per task including step growth, list every tool and its worst-case misuse, and prototype both a workflow and an agent against the same evaluation set. Choose the simplest option that meets the success target.

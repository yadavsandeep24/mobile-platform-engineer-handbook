# AI Agents — Homework

## Exercise 1

An agent's base prompt (instructions, tool definitions, goal) is 2,000 tokens, and each step adds 600 tokens (tool call + result). Compute the total input tokens for an 8-step run. If compact tool results cut each step's addition to 200 tokens, what is the new total?

## Exercise 2

Assign each tool to a tier — **read**, **reversible write**, or **irreversible / money** — and say what control it needs: (a) `get_attendance`; (b) `create_study_plan`; (c) `submit_assignment`; (d) `get_settlement_record`; (e) `create_refund_request`; (f) `send_email_to_parent`; (g) `delete_downloaded_lessons`.

## Exercise 3

Run the Kotlin loop from §10 with this script: `get_timetable`, then `message_teacher` with `{text=extend my deadline}`, then `create_reminders`, then a final answer — with `maxSteps = 3` and a `confirm` function that always answers **no**. Predict the printed output.

## Exercise 4

A student taps **Approve** on "Create 2 reminders". The request times out, and the app retries twice. Describe what happens (a) if the server executes every approval request it receives, and (b) if the server uses the pending action's `actionId` as an idempotency key.

## Exercise 5

For each feature, decide between a **fixed workflow** (code-defined steps calling a model where needed) and a **model-driven agent**, and justify: (a) answer a question from lesson content with citations; (b) "help me figure out why this merchant's payouts keep failing"; (c) generate 10 quiz questions for a lesson; (d) "plan my revision around my timetable and weak topics"; (e) translate a help article.

---

# Model Homework Answers

### Exercise 1

```
total = K × B + Δ × K(K − 1) / 2
      = 8 × 2,000 + 600 × 28 = 16,000 + 16,800 = 32,800 tokens
compact results: 16,000 + 200 × 28 = 16,000 + 5,600 = 21,600 tokens
```

Compact tool results save about a third here, and the saving grows with the number of steps because the transcript term grows quadratically. Trimming tool definitions (part of *B*) helps every step equally.

---

### Exercise 2

| Tool | Tier | Control |
| ---- | ---- | ------- |
| (a) `get_attendance` | Read | Scoped to the student; runs automatically |
| (b) `create_study_plan` | Reversible write | Student confirms; editable and deletable |
| (c) `submit_assignment` | Irreversible | Don't expose to the agent — the student submits themselves |
| (d) `get_settlement_record` | Read | Scoped to the merchant; amounts from the ledger |
| (e) `create_refund_request` | Money | Rules engine validates; human approves; idempotent execution |
| (f) `send_email_to_parent` | Irreversible (communication) | Draft only, or explicit confirmation showing the full message; rate-limited |
| (g) `delete_downloaded_lessons` | Reversible write (re-downloadable, but costly) | Confirm with the size and list; never delete unsynced user data |

---

### Exercise 3

```
step 1: get_timetable -> Biology test Friday; free slots Tue 5pm, Wed 6pm
step 2: message_teacher -> error: unknown tool message_teacher
  ask user: create_reminders {slots=Tue 5pm photosynthesis, Wed 6pm revision}? -> no
step 3: create_reminders -> error: user declined create_reminders
Stopped after 3 steps without finishing.
```

* The unknown tool becomes an error observation — the agent has no `message_teacher` tool, so it can't message anyone, however the model was prompted.
* The declined write is reported back to the model as an observation.
* The step cap stops the run before the scripted final answer. A real product would then show the partial result and offer to continue.

---

### Exercise 4

**(a) Without idempotency:** the first request may actually have succeeded before the timeout, so the two retries create the reminders again — **6 reminders** instead of 2. With a money tool, the same pattern creates duplicate refunds.

**(b) With `actionId` as the idempotency key:** the server records `a-77 → executed, result R` on the first request. Retries with the same `actionId` find the record and return `R` without executing again — **2 reminders**, and the app gets a consistent result. If a retry arrives while the first execution is still running, the server waits for it or returns "in progress" rather than starting a second execution.

---

### Exercise 5

| Feature | Choice | Why |
| ------- | ------ | --- |
| (a) Cited lesson answer | Workflow | Fixed steps: retrieve → re-rank → generate → validate ([RAG](../rag/README.md)) |
| (b) Investigate payout failures | Agent | The path depends on findings: check settlements, bank responses, account status, config — in varying order |
| (c) Generate quiz questions | Workflow | Fixed: render template → generate → validate → repair ([Prompt Engineering](../prompt-engineering/README.md)) |
| (d) Revision planner | Agent (small) | Reads several sources and adapts the plan; writes need confirmation |
| (e) Translate an article | Workflow | One model call plus review |

Workflows are cheaper, faster, and easier to test. Reach for an agent only when the sequence of steps genuinely varies.

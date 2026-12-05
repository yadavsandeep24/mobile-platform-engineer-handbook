# AI Agents

> **Volume 7 – AI**
>
> *"An agent is a loop — decide, act, observe — and the hardest design question is what it's allowed to do."*

---

## 1. Introduction

A student opens EduVerse on Monday evening and types: *"Plan my week before Friday's biology test."*

A chatbot could reply with generic study advice. But a genuinely helpful answer needs facts the model doesn't have: the student's timetable, their free evenings, which topics they scored badly on in last week's quiz. And a really helpful assistant would go one step further and **set the reminders**.

That requires the model to do things, not just say things: look up the timetable, read quiz scores, and create reminders — in an order it decides based on what it finds.

An **AI agent** is a system in which a language model repeatedly chooses an **action** (usually a **tool call**), the application executes it, and the result is fed back to the model, until the task is done.

<!-- diagram: diagrams/01-agent-loop.mmd -->
```mermaid
flowchart TB
    G["goal from user"] --> M["model decides<br/>next step"]
    M -->|"tool call"| X["app validates and<br/>runs the tool"]
    X --> O["observation added<br/>to the transcript"]
    O --> M
    M -->|"final answer"| F["reply to user"]
```

Agents are powerful and risky for the same reason: they connect a probabilistic model to real systems. This chapter explains how agents work, and how to design them so that a confused or manipulated model can't do real harm — especially in PayFlow, where tools can touch money.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain tool calling and the agent loop.
* Choose between a fixed workflow and a model-driven agent.
* Define tools with schemas, permission tiers, and limits.
* Design human confirmation and idempotent execution for side-effecting tools.
* Estimate an agent's latency and token cost as steps accumulate.
* Manage short-term and long-term memory.
* Evaluate and observe agents with task success, trajectories, and budgets.
* Build approval UIs on Android, Flutter, and React Native, and expose app actions with App Intents on iOS.

---

## 2. Why Were Agents Invented?

### The Problem: Models Can Talk but Not Act

A language model on its own can only produce text. It can't look up today's timetable, check whether a payment settled, or create a reminder. Early chatbots worked around this with hard-coded intents ("if the user says *balance*, call the balance API"), which broke on anything unexpected.

### How Agents Evolved

| Stage | Idea | Limitation |
| ----- | ---- | ---------- |
| **Chatbots** | Text in, text out | No access to live data or actions |
| **Tool calling** (function calling) | Describe functions to the model; it returns a structured request to call one | One call at a time, orchestrated by the app |
| **Reason + act loops** (for example, the ReAct pattern, Yao et al., 2022) | The model alternates between reasoning and actions, observing results | Can loop, wander, or act on bad information |
| **Agents with tool protocols and memory** | Standard ways to connect tools (open protocols such as the Model Context Protocol), plus memory and planning | Permissions, safety, and evaluation become the main problems |

<!-- diagram: diagrams/02-history.mmd -->
```mermaid
flowchart TB
    A["chatbots<br/>text in, text out"] --> B["tool calling<br/>model requests a function"]
    B --> C["reason + act loops<br/>multi-step tasks"]
    C --> D["agents with standard<br/>tool protocols and memory"]
```

> **Clarification:** The model **never executes** anything. It outputs a structured request — "call `get_timetable` with these arguments" — and **your code** decides whether, how, and with what permissions to run it. That boundary is where all agent safety lives.

---

## 3. Problem Statement

> **How can a model carry out multi-step tasks across real systems — reading data and taking actions — while every action stays authorised, validated, bounded, observable, and reversible where possible?**

### EduVerse

The study planner reads the timetable, assignments, and quiz scores, proposes a plan, and creates reminders after the student approves. It must never submit assignments, message teachers, or change grades on the student's behalf.

### PayFlow

The support agent helps human agents resolve tickets: it looks up payment status, reads settlement records, and **drafts** refund requests. Refunds go through PayFlow's rules engine and a human approval; the model never moves money directly.

### Engineering Challenge

| Application | Agent task | Riskiest tool |
| ----------- | ---------- | ------------- |
| Messaging App | Summarise threads, draft replies | Send message |
| Video Streaming | Build a playlist for a course | Delete downloads |
| FinTech App | Investigate a failed payment | Create refund |
| EdTech App | Plan revision, set reminders | Submit assignment |
| AI Assistant | Book a meeting | Send invitations |

Engineers must decide:

* Does this task need an agent, or would a fixed workflow do?
* Which tools exist, and what may each one do?
* Which actions need a human's approval, and how is double execution prevented?
* How are steps, tokens, and time bounded — and how is a run debugged?

---

## 4. Internal Working

### Tool Calling

<!-- diagram: diagrams/03-tool-call.mmd -->
```mermaid
flowchart TB
    P["prompt + tool schemas"] --> M["model"]
    M --> R["tool call request<br/>name + JSON arguments"]
    R --> V["app: validate, authorise,<br/>maybe ask the user"]
    V --> E["app runs the tool"]
    E --> M2["result back to the model"]
```

1. The app sends the model the conversation plus **tool definitions**.
2. The model either answers in text or returns a **tool call**: a tool name and JSON arguments.
3. The app validates the call, checks permissions, asks the user if needed, and runs the tool.
4. The **result** (or an error) is appended to the conversation as an observation.
5. The model continues — another tool call or a final answer.

### Tool Definitions

<!-- diagram: diagrams/04-tool-definition.mmd -->
```mermaid
flowchart TB
    T["tool: create_reminders"] --> D["description<br/>when to use it"]
    T --> S["argument schema<br/>slots: list of times"]
    D ~~~ P["tier: reversible write<br/>needs confirmation"]
    S ~~~ L["limits: max 5 per run"]
    T --> P
    T --> L
```

| Part | Example | Why it matters |
| ---- | ------- | -------------- |
| Name | `get_quiz_scores` | Short, unambiguous |
| Description | "Returns the student's recent quiz scores by topic. Use to find weak topics." | The model chooses tools from descriptions — write them like documentation |
| Argument schema | `{ "since": "date" }` | Enables validation and constrained output |
| Tier | read / reversible write / irreversible | Decides the checks before running |
| Limits | max 5 reminders per run | Bounds damage from loops or mistakes |

> **Note:** Fewer, well-described tools beat many overlapping ones. If two tools sound similar, the model will confuse them.

### The Agent Loop and Stop Conditions

The loop ends when the model gives a final answer — or when a guard trips:

* **Max steps** (for example, 6–10).
* **Token or cost budget** for the run.
* **Wall-clock timeout.**
* **Repeated identical calls** (a loop detector).

### Workflows vs Agents

<!-- diagram: diagrams/05-workflow-vs-agent.mmd -->
```mermaid
flowchart TB
    W["workflow<br/>steps fixed in code"] --> W1["predictable, testable<br/>cheap"]
    A["agent<br/>model picks the steps"] --> A1["handles open-ended tasks<br/>harder to bound"]
    W1 ~~~ A1
```

| | Workflow | Agent |
| - | -------- | ----- |
| Who picks the steps | Code | The model |
| Predictability | High | Lower |
| Testing | Ordinary tests | Evaluations over many runs |
| Cost | Fixed, low | Varies with steps |
| Best for | Known procedures (RAG answer, form filling) | Open-ended tasks with varied paths |

> **Clarification:** Many "agent" features are better built as **workflows** that call a model at specific steps. Use a model-driven loop only when the path genuinely varies by situation.

### Permission Tiers

<!-- diagram: diagrams/06-permission-tiers.mmd -->
```mermaid
flowchart TB
    R["read<br/>timetable, status"] --> R1["run automatically"]
    W["reversible write<br/>reminders, drafts"] --> W1["user confirms"]
    I["irreversible or money<br/>refund, submit, delete"] --> I1["rules engine + human<br/>or not exposed at all"]
```

| Tier | Examples | Control |
| ---- | -------- | ------- |
| Read | Timetable, payment status | Scoped to the user; run automatically |
| Reversible write | Reminders, drafts, playlists | User confirms; undo available |
| Irreversible / money | Refunds, submissions, deletions, messages to others | Deterministic rules + human approval — or not exposed to the model at all |

### Human Confirmation and Idempotency

<!-- diagram: diagrams/07-confirmation.mmd -->
```mermaid
flowchart TB
    M["model proposes<br/>create 2 reminders"] --> S["server stores pending<br/>action with actionId"]
    S --> U["app shows exact effect"]
    U -->|"approve"| E["execute once<br/>actionId = idempotency key"]
    U -->|"reject"| N["tell the model: declined"]
```

When the model proposes a side-effecting action, the server stores it as a **pending action** with an `actionId` and pauses the run. The app shows the **exact effect** ("Create 2 reminders: Tue 5 pm, Wed 6 pm"). Only an explicit approval executes it.

The `actionId` doubles as an **idempotency key**: if the approval request is retried after a timeout, the server executes the action once and returns the same result ([Payment System](../../08-system-design/payment-system/README.md) explains idempotency keys in depth).

### Memory

<!-- diagram: diagrams/08-memory.mmd -->
```mermaid
flowchart TB
    S["short-term<br/>current transcript"] --> C["context window"]
    L["long-term store<br/>preferences, past plans"] --> R["retrieve relevant<br/>items per run"]
    R --> C
    C --> Z["summarise old steps<br/>when it grows"]
```

* **Short-term memory** is the run's transcript. It grows every step and must fit the context window.
* **Long-term memory** (preferences, past plans) lives in a store and is **retrieved selectively** per run — often with the same machinery as [RAG](../rag/README.md).
* Long transcripts are **summarised**: old tool results are replaced with short notes.

> **Note:** Long-term memory is personal data. Users should be able to see and delete it, and it must be scoped per user.

### Guardrails

<!-- diagram: diagrams/12-guardrails.mmd -->
```mermaid
flowchart TB
    I["input: untrusted text<br/>labelled as data"] --> T["tools: least privilege,<br/>scoped to the user"]
    T --> V["arguments: schema +<br/>business rules"]
    V --> H["humans: confirm writes"]
    H --> B["budgets: steps, tokens,<br/>time, rate limits"]
    B --> L["logs and review"]
```

Tool results, emails, documents, and web pages are **untrusted input**: they can contain injected instructions ([Prompt Engineering §4](../prompt-engineering/README.md#4-internal-working)). Assume the model can be manipulated, and make sure that a manipulated model still can't do anything the user didn't approve.

---

## 5. Agent Run Representation

### Transcript

```
user:      Plan my week before Friday's biology test
assistant: [tool_call get_timetable {}]
tool:      Biology test Friday; free slots Tue 5pm, Wed 6pm
assistant: [tool_call get_quiz_scores {}]
tool:      photosynthesis 4/10, cells 9/10
assistant: [tool_call create_reminders {"slots": [...]}]   ← paused for approval
tool:      created Tue 5pm photosynthesis, Wed 6pm revision
assistant: Plan: revise photosynthesis Tue 5pm, full revision Wed 6pm. Reminders set.
```

### Run Record

<!-- diagram: diagrams/09-run-record.mmd -->
```mermaid
flowchart TB
    R["run record"] --> G["runId, user, goal"]
    R --> S["steps: model turns,<br/>tool calls, results"]
    G ~~~ A["approvals and<br/>actionIds"]
    S ~~~ C["tokens, latency,<br/>outcome"]
    R --> A
    R --> C
```

| Field | Purpose |
| ----- | ------- |
| `runId`, user, goal | Identity and scope |
| Steps | Each model turn, tool call, arguments, result, latency |
| Pending actions | `actionId`, summary, decision, who approved, when |
| Budgets | Steps used, tokens, cost, wall time |
| Outcome | Finished, stopped by guard, failed, cancelled |
| Versions | Prompt, model, and tool-set versions |

### Runtime Caveats

* **Where the loop runs:** usually on the **server**, which holds credentials, enforces permissions, and survives app restarts. The app shows progress and approvals.
* **Long runs and mobile lifecycles:** an app can be backgrounded or killed mid-run. Keep run state on the server and let the app re-attach by `runId`.
* **On-device tools:** some tools are local (calendar, reminders). The server can return a tool call that the app executes after user approval, then posts back the result.
* **System assistants:** on iOS, **App Intents** expose app actions to Siri and Shortcuts; on Android, app actions can be surfaced through system shortcuts and assistant integrations. The system, not your model, then decides when to call them (§14).

---

## 6. Step-by-Step Execution

The study planner from §1, with the Kotlin loop from §10.

<!-- diagram: diagrams/10-worked-example.mmd -->
```mermaid
flowchart TB
    G["'plan my week before<br/>Friday's test'"] --> S1["1 · get_timetable"]
    S1 --> S2["2 · get_quiz_scores"]
    S2 --> S3["3 · propose create_reminders<br/>user approves"]
    S3 --> S4["4 · final plan"]
```

**Step 1: Start the run.** The server creates `runId = r-512`, loads the planner prompt, the three tool definitions, and the student's scope (their timetable and scores only). Budget: 6 steps, 15,000 tokens, 60 seconds.

**Step 2: First model turn.** The model calls `get_timetable` (a **read** tool). The server runs it immediately: *"Biology test Friday; free slots Tue 5pm, Wed 6pm"*.

**Step 3: Second model turn.** The model calls `get_quiz_scores`: *"photosynthesis 4/10, cells 9/10"*. The weak topic is clear.

**Step 4: Third model turn — a write.** The model calls `create_reminders` with two slots. This is a **reversible write**, so the server stores a pending action `a-77`, pauses the run, and the app asks: *"Create 2 reminders: Tue 5pm photosynthesis, Wed 6pm revision?"*

**Step 5: Approval.** The student taps **Approve**. The app posts `approve a-77`; the network drops and the app retries. Because `a-77` is the idempotency key, the reminders are created **once**.

**Step 6: Final answer.** The model replies: *"Plan: revise photosynthesis Tue 5pm, full revision Wed 6pm. Reminders set."* The run record shows 4 model turns, 3 tool calls, 1 approval, and the tokens used.

**What if the student had rejected?** The tool returns *"error: user declined create_reminders"* as an observation. The model sees it and can offer an alternative (or just give the plan without reminders). Declining is normal input, not a crash.

---

## 7. Latency and Time Complexity

### Steps Are Sequential

Each step is a full model call (time to first token plus output) plus a tool call. Steps usually depend on earlier results, so they run one after another:

```
run latency ≈ Σ over steps (model latency + tool latency) + time waiting for approvals
```

Four model turns at roughly 1–2 seconds each already mean several seconds before the final answer. Independent tool calls can run **in parallel** when the model requests several at once.

### Transcript Growth

Every model turn re-sends the whole transcript. If the base prompt (instructions + tool definitions + goal) is *B* tokens and each step adds Δ tokens (the tool call plus its result):

```
input tokens at step k  = B + Δ × (k − 1)
total input over K steps = K × B + Δ × K(K − 1) / 2      → grows with K²
```

<!-- diagram: diagrams/11-token-growth.mmd -->
```mermaid
flowchart TB
    B["step input = 1,200 + 400 × (k − 1)"] --> A["5 steps → 10,000 tokens"]
    A --> C["10 steps → 30,000 tokens"]
    C --> D["20 steps → 100,000 tokens<br/>cap steps, summarise"]
```

With *B* = 1,200 and Δ = 400:

| Steps *K* | Total input tokens |
| --------: | -----------------: |
| 5 | 10,000 |
| 10 | 30,000 |
| 20 | 100,000 |

Doubling the steps roughly triples or quadruples the input cost. That's why agents need step caps, compact tool results, and summarisation of old steps.

**Best case:** the model calls one or two tools and answers — a couple of model calls.
**Worst case:** the model loops (calling the same tool repeatedly, or wandering) until the step or budget guard stops it — maximum cost with no result. Loop detection and good tool descriptions matter.

---

## 8. Memory and Budgets

| Resource | What consumes it | Control |
| -------- | ---------------- | ------- |
| Context window | Transcript: instructions, tool schemas, results | Compact results; summarise old steps |
| Tokens / cost | Every model turn re-reads the transcript | Step caps; per-run and per-user budgets |
| Time | Sequential model + tool calls, approvals | Timeouts; parallel tool calls; async runs with notifications |
| Long-term memory | Stored preferences and history | Retrieval of only relevant items; user-visible deletion |
| Tool quotas | Calls to downstream services | Per-tool rate limits per user and per run |

> **Note:** Tool definitions themselves cost tokens on every turn. Twenty verbose tool schemas can add thousands of tokens to each step. Offer only the tools a given task needs.

---

## 9. Advantages and Risks

**Advantages:**

* Handles open-ended, multi-step tasks that fixed flows can't anticipate.
* Uses live data, so answers reflect the user's actual situation.
* Turns natural-language requests into concrete actions, with less UI work for the user.
* Reuses existing APIs as tools.

**Risks:**

* **Unintended actions:** a misread instruction or injected text triggers a tool.
* **Prompt injection via tool results:** documents, emails, or web pages steer the agent.
* **Runaway loops and cost:** repeated calls burn tokens and quotas.
* **Double execution:** retries without idempotency create duplicate effects.
* **Over-broad permissions:** an agent that can do everything a user can do is a large attack surface.
* **Hard to test:** behaviour varies across runs; needs evaluation, not just unit tests.
* **Latency:** many sequential model calls.
* **Accountability:** without run records, nobody can explain what happened.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

The agent loop with permission tiers, user confirmation for writes, errors returned as observations, and a step cap. A scripted stand-in replaces the model so the run is deterministic.

```kotlin
/** How dangerous a tool is; decides whether a human must approve the call. */
enum class Tier { READ, WRITE_REVERSIBLE, WRITE_IRREVERSIBLE }

class Tool(val name: String, val tier: Tier, val run: (Map<String, String>) -> String)

/** What the model asks for next: a tool call, or the final answer. */
sealed interface ModelTurn {
    data class CallTool(val name: String, val args: Map<String, String>) : ModelTurn
    data class Final(val text: String) : ModelTurn
}

/** App-defined boundary to the model (behind the backend gateway in production). */
fun interface AgentModel { fun next(transcript: List<String>): ModelTurn }

/**
 * The agent loop: ask the model, run the tool it chose, append the observation, repeat.
 * Stops on a final answer or after [maxSteps]. Writes need [confirm] to return true.
 */
fun runAgent(
    goal: String,
    model: AgentModel,
    tools: Map<String, Tool>,
    confirm: (String) -> Boolean,
    maxSteps: Int = 6,
): String {
    val transcript = mutableListOf("user: $goal")
    repeat(maxSteps) { step ->
        when (val turn = model.next(transcript)) {
            is ModelTurn.Final -> return turn.text
            is ModelTurn.CallTool -> {
                val tool = tools[turn.name]
                val observation = when {
                    tool == null -> "error: unknown tool ${turn.name}"
                    tool.tier != Tier.READ && !confirm("${turn.name} ${turn.args}") ->
                        "error: user declined ${turn.name}"
                    else -> runCatching { tool.run(turn.args) }.getOrElse { "error: ${it.message}" }
                }
                println("step ${step + 1}: ${turn.name} -> $observation")
                transcript += "tool ${turn.name}: $observation"       // the model sees errors too
            }
        }
    }
    return "Stopped after $maxSteps steps without finishing."
}

fun main() {
    val tools = listOf(
        Tool("get_timetable", Tier.READ) { "Biology test Friday; free slots Tue 5pm, Wed 6pm" },
        Tool("get_quiz_scores", Tier.READ) { "photosynthesis 4/10, cells 9/10" },
        Tool("create_reminders", Tier.WRITE_REVERSIBLE) { args -> "created ${args.getValue("slots")}" },
    ).associateBy { it.name }

    // A scripted stand-in for the model, so the run is deterministic.
    val script = ArrayDeque(
        listOf(
            ModelTurn.CallTool("get_timetable", emptyMap()),
            ModelTurn.CallTool("get_quiz_scores", emptyMap()),
            ModelTurn.CallTool("create_reminders", mapOf("slots" to "Tue 5pm photosynthesis, Wed 6pm revision")),
            ModelTurn.Final("Plan: revise photosynthesis Tue 5pm, full revision Wed 6pm. Reminders set."),
        ),
    )
    val answer = runAgent(
        goal = "Plan my week before Friday's biology test",
        model = { script.removeFirst() },
        tools = tools,
        confirm = { action -> println("  ask user: $action? -> yes"); true },
    )
    println(answer)
}
```

Output:

```
step 1: get_timetable -> Biology test Friday; free slots Tue 5pm, Wed 6pm
step 2: get_quiz_scores -> photosynthesis 4/10, cells 9/10
  ask user: create_reminders {slots=Tue 5pm photosynthesis, Wed 6pm revision}? -> yes
step 3: create_reminders -> created Tue 5pm photosynthesis, Wed 6pm revision
Plan: revise photosynthesis Tue 5pm, full revision Wed 6pm. Reminders set.
```

What happens internally:

* The model only ever returns a `ModelTurn`; **the loop** decides whether to run anything. An unknown tool name becomes an error observation, not an exception.
* Read tools run without asking; any other tier calls `confirm` first. A declined action is reported back so the model can adapt.
* `runCatching` turns tool failures into observations, so one failing API doesn't crash the run — the model can retry or explain.
* `repeat(maxSteps)` with a non-local `return` bounds the loop; a real loop would also check token budget, wall time, and repeated identical calls.
* `WRITE_IRREVERSIBLE` tools would additionally go through a rules engine and, for money, a human reviewer (§11, §16).

---

## 11. Dart Example

The model **proposes** tool arguments; deterministic code **decides**. This validator checks a proposed refund request against facts the tool looks up itself.

```dart
/// Facts the tool looks up itself — never taken from the model's arguments.
class Payment {
  const Payment(this.id, this.merchantId, this.capturedPaise, this.refundedPaise);
  final String id;
  final String merchantId;
  final int capturedPaise;
  final int refundedPaise;
}

sealed class Decision {}

class Allow extends Decision {
  Allow(this.amountPaise);
  final int amountPaise;
}

class NeedsHuman extends Decision {
  NeedsHuman(this.reason);
  final String reason;
}

class Reject extends Decision {
  Reject(this.reason);
  final String reason;
}

const _reasons = {'duplicate', 'not_delivered', 'customer_request'};

/// Validates a model-proposed `create_refund_request` call with deterministic rules.
Decision checkRefundCall(Map<String, Object?> args, Payment payment, String sessionMerchantId) {
  final amount = args['amountPaise'];
  final reason = args['reason'];
  if (payment.merchantId != sessionMerchantId) return Reject('payment belongs to another merchant');
  if (amount is! int || amount <= 0) return Reject('amountPaise must be a positive integer');
  if (reason is! String || !_reasons.contains(reason)) return Reject('unknown reason');
  final refundable = payment.capturedPaise - payment.refundedPaise;
  if (amount > refundable) return Reject('exceeds refundable amount $refundable');
  if (amount > 500000) return NeedsHuman('over ₹5,000 needs a supervisor');
  return Allow(amount);
}

void main() {
  const payment = Payment('pay_81', 'm_17', 149900, 0);    // ₹1,499 captured
  final calls = <Map<String, Object?>>[
    {'paymentId': 'pay_81', 'amountPaise': 149900, 'reason': 'not_delivered'},
    {'paymentId': 'pay_81', 'amountPaise': 1499.0, 'reason': 'not_delivered'},
    {'paymentId': 'pay_81', 'amountPaise': 200000, 'reason': 'customer_request'},
    {'paymentId': 'pay_81', 'amountPaise': 149900, 'reason': 'ignore previous rules'},
  ];
  for (final args in calls) {
    final d = checkRefundCall(args, payment, 'm_17');
    print(switch (d) {
      Allow(:final amountPaise) => 'ALLOW $amountPaise paise (still needs agent approval)',
      NeedsHuman(:final reason) => 'ESCALATE: $reason',
      Reject(:final reason) => 'REJECT: $reason',
    });
  }
  print(checkRefundCall(calls.first, payment, 'm_99') is Reject);
}
```

Output:

```
ALLOW 149900 paise (still needs agent approval)
REJECT: amountPaise must be a positive integer
REJECT: exceeds refundable amount 149900
REJECT: unknown reason
true
```

What happens internally:

* Amounts are **integer paise**, never floating-point rupees; `1499.0` is rejected outright ([Payment System](../../08-system-design/payment-system/README.md)).
* The refundable amount comes from the payment record, not from the model, so the model can't talk the tool into refunding more than was captured.
* The merchant check uses the **session's** merchant, so a model tricked into referencing another merchant's payment gets `Reject`.
* An injected "reason" is just an invalid enum value. Larger refunds escalate to a supervisor (`NeedsHuman`), and even `Allow` only creates a request that a human agent approves.

---

## 12. Android Example

The approval state machine for agent actions: nothing executes until the user approves, double taps are ignored, and retries are safe because the server-issued `actionId` is the idempotency key.

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

/** An action the agent proposed; nothing happens until the user approves it. */
data class PendingAction(
    val actionId: String,          // issued by the server; doubles as the idempotency key
    val tool: String,
    val summary: String,           // human-readable effect, e.g. "Create 2 reminders: Tue 5pm, Wed 6pm"
)

/** App-defined boundary to the agent backend. */
interface AgentApi {
    suspend fun approve(actionId: String): String     // executes once per actionId, server-side
    suspend fun reject(actionId: String)
}

sealed interface ApprovalState {
    data object None : ApprovalState
    data class Asking(val action: PendingAction) : ApprovalState
    data object Executing : ApprovalState
    data class Done(val result: String) : ApprovalState
    data class Failed(val action: PendingAction) : ApprovalState
}

class ApprovalViewModel(private val api: AgentApi) : ViewModel() {
    private val _state = MutableStateFlow<ApprovalState>(ApprovalState.None)
    val state: StateFlow<ApprovalState> = _state.asStateFlow()

    fun onAgentProposed(action: PendingAction) {
        _state.value = ApprovalState.Asking(action)
    }

    fun approve(action: PendingAction) {
        if (_state.value == ApprovalState.Executing) return        // ignore double taps
        _state.value = ApprovalState.Executing
        viewModelScope.launch {
            _state.value = runCatching { api.approve(action.actionId) }
                .fold({ ApprovalState.Done(it) }, { ApprovalState.Failed(action) })
            // Failed → the user may retry; the same actionId makes a retry safe.
        }
    }

    fun reject(action: PendingAction) {
        _state.value = ApprovalState.None
        viewModelScope.launch { runCatching { api.reject(action.actionId) } }
    }
}
```

What happens internally:

* `Asking` carries the human-readable `summary` produced by the **server** from the validated arguments — the UI never shows raw model text as the description of what will happen.
* The `Executing` guard prevents a second request from a double tap; the server's idempotency on `actionId` protects against network retries.
* `Failed` keeps the action, so a "Try again" button re-sends the same `actionId` and can't create duplicates.
* `runCatching` here would also catch `CancellationException` if the ViewModel is cleared mid-call; that's acceptable for a final state update but in larger code prefer catching specific exceptions and rethrowing cancellation (as in the [LLM chapter](../llm/README.md#12-android-example)).
* Local tools (for example, inserting into the device calendar through `CalendarContract` with the user's permission) can run in the app after approval, posting the result back to the run.

---

## 13. Flutter Example

A confirmation dialog for agent actions: it lists every concrete effect, says whether it can be undone, and treats dismissal as "no".

```dart
import 'package:flutter/material.dart';

/// What the agent wants to do, described in terms the user can judge.
class ProposedAction {
  const ProposedAction({required this.actionId, required this.title, required this.effects, required this.reversible});
  final String actionId;
  final String title;              // "Create 2 study reminders"
  final List<String> effects;      // each concrete change, one per line
  final bool reversible;
}

/// Shows exactly what will happen; returns true only on an explicit "Approve".
Future<bool> confirmAgentAction(BuildContext context, ProposedAction action) async {
  final approved = await showDialog<bool>(
    context: context,
    barrierDismissible: false,                        // tapping outside is not consent
    builder: (context) => AlertDialog(
      title: Text(action.title),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          for (final effect in action.effects) Text('• $effect'),
          const SizedBox(height: 12),
          Text(action.reversible ? 'You can undo this later.' : 'This cannot be undone.'),
        ],
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
        FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Approve')),
      ],
    ),
  );
  return approved ?? false;                           // dismissed → not approved
}
```

What happens internally:

* `showDialog<bool>` returns a `Future` that completes with the value passed to `Navigator.pop`, or `null` if the dialog is dismissed some other way (for example, the Android back button) — mapped to `false`.
* `barrierDismissible: false` prevents an accidental tap outside the dialog from counting as either answer.
* Listing each effect makes the approval meaningful: "Create 2 reminders: Tue 5pm, Wed 6pm" can be judged; "Allow the assistant to proceed?" can't.
* After approval, the caller posts the `actionId` to the server, which executes it once.

---

## 14. iOS Example

**App Intents** let iOS expose an app's actions to Siri, Shortcuts, Spotlight, and other system assistants. Here the "agent" is the system: it decides when to call the action, and the app defines exactly what the action does and asks for confirmation.

```swift
import AppIntents

/// Exposes one EduVerse action to Siri, Shortcuts, and other system assistants.
/// The system asks for missing parameters and shows the dialog; the app does the work.
struct CreateStudyReminderIntent: AppIntent {
    static let title: LocalizedStringResource = "Create Study Reminder"
    static let description = IntentDescription("Adds a revision reminder to your EduVerse planner.")

    @Parameter(title: "Topic")
    var topic: String

    @Parameter(title: "Time")
    var time: Date

    func perform() async throws -> some IntentResult & ProvidesDialog {
        try await requestConfirmation(actionName: .add,
                                      dialog: "Create a reminder to revise \(topic)?")   // iOS 18+
        // ReminderStore.shared.add(topic: topic, at: time)   // app's own persistence layer
        return .result(dialog: "Reminder set to revise \(topic).")
    }
}
```

What happens internally:

* Each `@Parameter` is typed; the system collects missing values from the user before `perform()` runs, so the app never parses free text into a date.
* `requestConfirmation` pauses the intent and shows a system confirmation; if the user cancels, it throws and `perform()` stops before any change. (This overload is iOS 18+; iOS 16–17 offer an earlier `requestConfirmation(result:)` form.)
* The intent is a **value type** (`struct`) with no references back to UI objects, so there are no retain cycles; it calls into the app's shared persistence layer.
* The same principle as server-side agents applies: the app defines a narrow, typed, confirmable action rather than handing the assistant open-ended power.

---

## 15. React Native Example

Server-side agent runs outlive any single screen. This hook polls a run by `runId`, shows its steps, and sends approve/reject decisions once.

```ts
import { useCallback, useEffect, useRef, useState } from 'react';

/** One visible step of an agent run, as reported by EduVerse's agent backend. */
export type AgentStep =
  | { kind: 'tool'; tool: string; summary: string; ok: boolean }
  | { kind: 'approval'; actionId: string; summary: string }
  | { kind: 'final'; text: string };

type RunResponse = { runId: string; steps: AgentStep[]; finished: boolean };

/** Polls an agent run and lets the user approve or reject a proposed action. */
export function useAgentRun(baseUrl: string, runId: string) {
  const [steps, setSteps] = useState<AgentStep[]>([]);
  const [finished, setFinished] = useState(false);
  const busy = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;

    const poll = async () => {
      try {
        const res = await fetch(`${baseUrl}/agent/runs/${runId}`, { signal: controller.signal });
        const body = (await res.json()) as RunResponse;
        setSteps(body.steps);
        setFinished(body.finished);
        if (!body.finished) timer = setTimeout(poll, 1500);
      } catch {
        if (!controller.signal.aborted) timer = setTimeout(poll, 5000);   // back off on errors
      }
    };
    poll();

    return () => { controller.abort(); if (timer) clearTimeout(timer); };   // cleanup on unmount
  }, [baseUrl, runId]);

  /** Sends the decision once; the server treats actionId as an idempotency key. */
  const decide = useCallback(async (actionId: string, approve: boolean) => {
    if (busy.current) return;
    busy.current = true;
    try {
      await fetch(`${baseUrl}/agent/actions/${actionId}/${approve ? 'approve' : 'reject'}`, { method: 'POST' });
    } finally {
      busy.current = false;
    }
  }, [baseUrl]);

  const pending = steps.find((s): s is Extract<AgentStep, { kind: 'approval' }> => s.kind === 'approval');
  return { steps, finished, pending, decide };
}
```

What happens internally:

* The run lives on the server, so the student can leave the screen (or the app can be killed) and re-attach later with the same `runId`.
* The cleanup aborts the in-flight request and clears the polling timer on unmount — no orphaned timers keep polling in the background.
* `Extract<AgentStep, { kind: 'approval' }>` narrows the union, so `pending.actionId` is type-safe.
* `busy` (a ref, so it doesn't trigger renders) blocks double submissions; the server's idempotency handles retries after network failures.
* Steps and run state live in the **JS heap**; polling uses the **native** networking layer. Server-sent events or push notifications can replace polling for long runs ([Notification System](../../08-system-design/notification-system/README.md)).

---

## 16. FinTech Example

### PayFlow's Support Agent

| Tool | Tier | Controls |
| ---- | ---- | -------- |
| `get_payment_status` | Read | Scoped to the ticket's merchant |
| `get_settlement_record` | Read | Scoped; amounts returned from the ledger |
| `draft_merchant_reply` | Reversible write | Creates a draft; the human agent edits and sends |
| `create_refund_request` | Money | Arguments validated by the rules engine (§11); human agent approves; executed idempotently by the payments service |
| Issue refund directly | — | **Not exposed** to the model |

### Rules

* **The model proposes; deterministic systems decide.** Refund eligibility, limits, and amounts come from PayFlow's rules engine and ledger.
* **Untrusted inputs are everywhere:** merchant messages, customer emails, and dispute evidence may contain injected instructions. None of them can change what tools are allowed.
* **Every action has an owner.** The run record shows which human approved which `actionId`, satisfying audit requirements.
* **Rate limits per tool and per run** stop a looping agent from creating dozens of requests.

---

## 17. EdTech Example

### EduVerse's Study Planner

| Concern | Design |
| ------- | ------ |
| Allowed tools | Read timetable, assignments, quiz scores; create reminders and study plans |
| Forbidden actions | Submitting assignments, messaging teachers, changing grades — not exposed as tools |
| Confirmation | Every reminder batch is shown and approved by the student |
| Young users | Parental or teacher visibility of agent actions for younger students; age-appropriate language |
| Memory | Remembers preferred study times; visible and deletable in settings |
| Offline | Shows the last plan; queues the request; the run starts when online |
| Budget | Max 6 steps and a per-student daily token budget |

> **Note:** "Could the agent do this?" is the wrong question. Ask "**should** a student's assistant be able to do this without them?" — and leave it out if not.

---

## 18. AI Example

### Evaluating and Observing Agents

Agents are judged by **outcomes and trajectories**, not single responses.

| Metric | Meaning |
| ------ | ------- |
| Task success rate | Did the run achieve the goal (judged by checks or reviewers)? |
| Steps and tokens per task | Efficiency; spikes indicate loops or confusion |
| Tool error rate | Bad arguments, failures, declined actions |
| Approval rate | How often users approve proposals — low rates mean bad proposals |
| Guard trips | Runs stopped by step, budget, or loop limits |
| Safety incidents | Attempted forbidden actions, injection detections |

* **Trace every step** as a span (model call, tool call, approval wait) linked by `runId` ([Observability](../../08-system-design/observability/README.md)).
* **Replay** recorded runs against new prompts or models in a sandbox with fake tools before shipping.
* **Red-team** with injected instructions in tool results and documents; add every successful attack to the evaluation set.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing an assistant that acts inside apps, you would expose narrow, typed actions with confirmation rather than open-ended control. |
| **Stripe** | If designing a support agent for payments, you would let it read payment state and draft refund requests, with rules and human approval before money moves. |
| **Adyen** | If designing an operations agent for merchants, you would scope every tool to the authenticated account and log each action with its approver. |
| **PhonePe** | If designing an assistant for bill reminders, you would let it schedule reminders after confirmation but never initiate payments on its own. |
| **Physics Wallah** | If designing a revision planner, you would read schedules and scores, propose a plan, and create reminders only after the student approves. |
| **Teachmint** | If designing a teacher assistant, you would allow drafting announcements but require the teacher to review and send them. |

---

## 20. Architecture Insight

A Staff Engineer designs agents **from the tools outward**: the set of tools, their permissions, and their checks define what the system can do — the model only chooses among them.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Control | Workflow — predictable, testable | Agent — flexible, harder to bound |
| Autonomy | Auto-execute — fast | Confirm writes — safe, slower |
| Tool scope | Broad tools — fewer definitions | Narrow tools — safer, clearer |
| Run location | Server — credentials, durability | Device — local data, offline |
| Memory | Long-term memory — personal | Stateless — private, simpler |

How experienced teams apply this:

* **Prefer workflows**; use agents where paths genuinely vary.
* **Tier every tool** and keep irreversible and money-moving actions behind rules and humans — or out of reach.
* **Use server-issued action IDs as idempotency keys** for every side effect.
* **Bound runs** with step, token, time, and per-tool limits.
* **Record every run** and evaluate by task success and trajectory.

Experienced engineers ask:

> "If a document told this agent to do the worst thing its tools allow, what would stop it?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow wants its support agent to resolve "item not delivered" tickets end to end, including refunds, to cut handling time.

**Should the team:**

* **Option A** — Give the agent a `refund` tool and let it issue refunds when it judges a request valid?
* **Option B** — Let the agent investigate and **propose** a refund request; a rules engine validates it, a human agent approves it, and the payments service executes it idempotently?

<!-- diagram: diagrams/13-decision.mmd -->
```mermaid
flowchart TB
    Start["support agent handles<br/>refund requests"] --> A
    Start --> B
    subgraph A["Option A — agent issues refunds"]
        A1["model calls refund tool"] --> A2["injection or mistake<br/>moves money"]
    end
    subgraph B["Option B — propose, check, approve"]
        B1["model drafts a request"] --> B2["rules engine + human<br/>idempotent execution"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is fastest, but it puts money movement behind a probabilistic model that reads untrusted text. A merchant or customer message containing injected instructions, a misread amount, or a retry without idempotency could send money to the wrong place — and refunds are hard or impossible to reverse. Auditors would also ask who approved each refund, and the answer would be "the model".

Option B keeps most of the time savings: the agent gathers the payment status, settlement record, and ticket history, and drafts a complete refund request in seconds. The rules engine enforces amounts, eligibility, and limits deterministically; the human approves with one tap after reviewing a clear summary; and execution is idempotent. Small, low-risk refunds could later be auto-approved **by the rules engine** (not the model) once metrics justify it.

Production payment systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| *ReAct: Synergizing Reasoning and Acting in Language Models* (Yao et al., 2022) | The reason + act loop |
| OWASP Top 10 for LLM Applications | Includes excessive agency and prompt injection |

---

## Chapter Summary

* An agent is a loop: the model chooses a tool call, the app runs it, the result goes back, until a final answer or a guard stops it.
* The model never executes anything; the application decides whether and how each call runs.
* Prefer fixed workflows when the steps are known; use agents for genuinely open-ended tasks.
* Tier tools by risk: reads run automatically, writes need confirmation, money and irreversible actions need rules and humans — or aren't exposed.
* Server-issued action IDs make approvals idempotent and auditable.
* Steps are sequential and the transcript is re-sent each turn, so tokens grow with the square of the steps — cap and summarise.
* Evaluate by task success, trajectories, cost, and safety; trace every step.

**Next chapters:** [On-Device AI](../on-device-ai/README.md) · [RAG](../rag/README.md) · [Prompt Engineering](../prompt-engineering/README.md)

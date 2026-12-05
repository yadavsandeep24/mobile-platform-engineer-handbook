# AI Tutor

> **Volume 6 – EdTech**
>
> *"A good tutor answers a question with a better question — and knows when to stop."*

---

## 1. Introduction

It's 9:15 pm. Ravi, 14, is stuck on homework question 4: a car slows from 20 m/s to 8 m/s in 3 seconds; find the acceleration. He got −4 m/s² but doesn't understand why it's negative. His teacher is offline. He taps **Ask the tutor** in EduVerse:

> "Why is a negative here?"

A useful AI tutor would:

* **Ask first** — "What does a negative acceleration tell you about the car's speed?" — instead of dumping the full solution.
* **Ground its answer** in the lesson his teacher assigned, citing the video at 06:42 where she explains it.
* **Get the maths right**, even though language models can make arithmetic mistakes.
* **Refuse to finish his homework for him**, but still help him understand.
* **Stay safe and private** — no personal questions, no collecting his name or school, appropriate responses if he mentions something worrying.
* **Feel fast** on a mid-range phone with patchy 4G.

That is an **AI tutor**: a conversational learning assistant built on a large language model (LLM), wrapped in retrieval, tools, policies and safety layers that make it accurate, pedagogically sound and appropriate for children.

General LLM concepts — how models generate text, prompting, retrieval-augmented generation, embeddings, agents — are covered in [Volume 7](../../07-ai/README.md). This chapter focuses on the **EdTech product**: tutoring behaviour, mode policies, grounding in courses, safety for minors, mobile streaming, cost and evaluation.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    R["Ravi, 14 · 9:15 pm<br/>'Why is a negative here?'"] --> T["AI tutor"]
    T --> H["asks what he<br/>tried first"]
    T --> G["grounded in his<br/>teacher's lesson"]
    T --> S["safe, private,<br/>age-appropriate"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe the architecture of a production AI tutor around an LLM.
* Implement a hint ladder and mode policies (practice, homework, graded test).
* Ground answers in the student's course with version-aware retrieval and citations.
* Pack prompts within a token budget.
* Stream responses to mobile apps with cancellation.
* Design layered safety and safeguarding for minors.
* Evaluate a tutor for correctness, pedagogy and safety before and after release.

---

## 2. Why Were AI Tutors Invented?

### The Promise of One-to-One Tutoring

Research has long found that individual tutoring helps students learn far more than typical classroom teaching, but human tutors are expensive and scarce. Most students never get one.

### Rule-Based Intelligent Tutors

From the 1970s, **intelligent tutoring systems** encoded expert knowledge as rules: step-by-step algebra tutors that recognised common mistakes and gave targeted hints. They worked well in narrow domains but took enormous effort to build for each topic and couldn't handle free-form questions.

### Chatbots and Search

Later, FAQ chatbots and search engines answered questions, but they matched keywords, couldn't follow a student's reasoning, and simply gave answers.

### Large Language Models

LLMs can hold a natural conversation about almost any topic, explain ideas at different levels and respond to a student's own words. That makes a tutor for every student technically possible. It also introduced new problems: confident mistakes ("hallucinations"), unreliable arithmetic, an eagerness to give final answers, and safety risks for young users.

### Why Earlier Approaches Failed

* **Rule-based tutors** — accurate but narrow and costly to author.
* **Answer engines** — fast but did the thinking for students.
* **Unwrapped LLM chat** — fluent but ungrounded, sometimes wrong, and not designed for children.

> **Clarification:** An AI tutor is not a replacement for teachers. It's an always-available assistant for practice and understanding, with teachers in control of how it's used in their class.

---

## 3. Problem Statement

> **How do we build an AI tutor that helps students understand (not just finish) their work, stays accurate and grounded in what they're being taught, protects children, and runs affordably and responsively on mobile?**

### EduVerse

* Students from about 10 years old to adults; many are minors.
* Questions about lessons, homework, practice quizzes and video moments.
* Teachers want help that supports learning, not homework shortcuts.
* Parents want safety and privacy.

### PayFlow

PayFlow's support assistant faces related constraints: it must never take payment actions on its own, never handle card numbers, and hand off to deterministic flows and humans for anything with consequences.

### Engineering Challenge

| Requirement | Why it is hard |
| ----------- | -------------- |
| Pedagogy | Models default to giving complete answers |
| Accuracy | Models can be confidently wrong, especially with arithmetic |
| Grounding | Explanations should match the teacher's lesson and level |
| Academic integrity | Homework and graded tests need different rules |
| Child safety | Harmful content, personal data, signs of risk |
| Latency | Generation takes seconds; mobile networks add more |
| Cost | Every token costs money at scale |
| Evaluation | Quality is subjective and changes with each model update |

Engineers must decide:

* What may the tutor do in each mode?
* What context does the model see, and what is never sent?
* Which checks run before and after the model?
* How is quality measured before a change reaches students?

---

## 4. Internal Working

### Architecture

<!-- diagram: diagrams/02-architecture.mmd -->
```mermaid
flowchart TB
    A["mobile app"] --> GW["tutor gateway<br/>auth · limits · mode"]
    GW --> IN["input checks<br/>safety · PII redaction"]
    IN --> RAG["retrieve course content<br/>pinned version"]
    RAG --> P["prompt assembly<br/>within token budget"]
    P --> M["language model<br/>+ tools"]
    M --> OUT["output checks<br/>safety · answer policy"]
    OUT --> A
```

| Component | Responsibility |
| --------- | -------------- |
| **Tutor gateway** | Authenticates the student, applies rate limits and the current mode (practice, homework, graded test) |
| **Input checks** | Classifies safety risks, redacts personal data (names, phone numbers, addresses) before the model sees the message |
| **Retrieval** | Finds relevant passages from the student's course — lesson text, transcripts, worked examples — for their pinned version |
| **Prompt assembly** | Combines tutor instructions, mode policy, retrieved passages, recent conversation and the question within a token budget |
| **Model + tools** | Generates the reply; calls tools such as a calculator or the quiz engine's answer checker for exact work |
| **Output checks** | Screens the reply for safety and policy (for example, a full homework answer) and replaces it if needed |
| **Streaming** | Sends tokens to the app as they're generated |

### Layered Safety

No single check is perfect, so several independent ones surround the model:

<!-- diagram: diagrams/03-safety-layers.mmd -->
```mermaid
flowchart TB
    Q["student message"] --> I["input classifier<br/>self-harm, abuse, PII"]
    I --> Mo["model with tutor<br/>system instructions"]
    Mo --> O["output classifier<br/>unsafe or off-policy"]
    O --> L["policy: hints not<br/>answers in homework mode"]
    L --> D["deliver or replace<br/>with safe response"]
```

### Grounding With Version-Aware Retrieval

**Retrieval-augmented generation (RAG)** gives the model relevant source text at question time, so it explains using the course rather than general knowledge alone ([RAG](../../07-ai/rag/README.md)). For a tutor, retrieval is filtered by the student's **pinned course version** and **unlocked lessons** ([LMS](../lms/README.md)), so explanations use the teacher's notation and level, and don't reveal lessons the student hasn't reached.

<!-- diagram: diagrams/04-rag-retrieval.mmd -->
```mermaid
flowchart TB
    Q["question + lesson<br/>+ video timestamp"] --> E["embed query"]
    E --> V["vector search<br/>filter: course v3,<br/>unlocked lessons"]
    V --> C["top chunks with<br/>source IDs"]
    C --> P["prompt cites<br/>lesson 4 · 06:42"]
```

Each retrieved chunk carries a source ID, so the reply can cite "Lesson 4, video at 06:42", which the app turns into a tappable link ([Video Learning](../video-learning/README.md)).

### The Context Budget

Models accept a limited number of **tokens** (word pieces) per request, and every token costs money and adds latency. A useful rough guide for English is about four characters per token (approximate; it varies by language and tokenizer). The tutor packs the prompt in priority order:

<!-- diagram: diagrams/05-context-budget.mmd -->
```mermaid
flowchart TB
    B["input budget<br/>4,000 tokens"] --> M["must include<br/>system + question"]
    M --> C["best chunks<br/>up to 2,000"]
    C --> H["newest history<br/>turns that fit"]
    H --> S["older turns →<br/>short summary"]
```

1. **Always**: tutor instructions, mode policy and the student's question.
2. **Evidence**: the highest-scoring retrieved chunks, up to a cap.
3. **Conversation**: the newest turns that fit, kept contiguous.
4. **Summary**: older turns compressed into a short summary.

### The Hint Ladder

Tutoring research and experienced teachers agree: students learn more when they do the thinking. The tutor escalates help gradually:

<!-- diagram: diagrams/07-hint-ladder.mmd -->
```mermaid
flowchart TB
    Q["student asks"] --> A["ask what they tried"]
    A --> N["nudge<br/>'what does the slope mean?'"]
    N --> H["hint<br/>'slope = change in v ÷ time'"]
    H --> W["worked step<br/>one line of working"]
    W --> F["full solution<br/>practice mode only"]
```

The ladder is enforced partly by instructions to the model and partly by **application code** that tracks the student's level and attempts, because instructions alone can be talked around ("my teacher said you can just give me the answer").

### Mode Policies

<!-- diagram: diagrams/08-mode-policy.mmd -->
```mermaid
flowchart TB
    M{"current mode"} -->|"practice"| P["full ladder<br/>solutions allowed"]
    M -->|"homework"| H["hints and worked steps<br/>no final answers"]
    M -->|"graded test"| G["tutor unavailable<br/>for that quiz"]
```

| Mode | Allowed | Not allowed |
| ---- | ------- | ----------- |
| Practice | Full ladder, including complete solutions after attempts | — |
| Homework | Questions, nudges, hints, one worked step at a time | Final answers to assigned questions |
| Graded test | Nothing for that quiz (the tutor is disabled) | Any help with the quiz |

Teachers can tighten or relax homework rules per assignment.

### Tools for Exact Work

LLMs predict text; they don't calculate reliably. The tutor gives the model **tools** — functions it can request, which the server executes and returns results for ([Agents](../../07-ai/agents/README.md)):

<!-- diagram: diagrams/10-tool-use.mmd -->
```mermaid
flowchart TB
    Q["'is v = 20 − 4 × 3 right?'"] --> M["model decides<br/>to call a tool"]
    M --> C["calculator<br/>20 − 4 × 3 = 8"]
    C --> M2["model explains using<br/>the exact result"]
    M2 --> R["reply: 'yes, 8 m/s —<br/>here's why'"]
```

* A **calculator** or symbolic maths engine for arithmetic and algebra.
* The **quiz engine's answer checker** to say whether a student's answer is right without revealing the key ([Quiz Engine](../quiz-engine/README.md)).
* **Retrieval** itself, when the model needs more context mid-conversation.

---

## 5. Tutor Data Representation

| Table | Key columns |
| ----- | ----------- |
| `tutor_session` | `id`, `student_id`, `course_id`, `version`, `mode`, `assignment_id`, `started_at` |
| `tutor_turn` | `session_id`, `seq`, `role` (student, tutor), `text_redacted`, `hint_level`, `citations_json`, `safety_flags`, `tokens_in`, `tokens_out`, `model_version` |
| `course_chunk` | `id`, `course_id`, `version`, `lesson_id`, `source_ref` (e.g. video 06:42), `text`, `embedding` |
| `tutor_policy` | `tenant_id`, `assignment_id`, `max_hint_level`, `enabled` |
| `safety_event` | `id`, `session_id`, `category`, `action_taken`, `at` — minimal and access-restricted |

**What the model sees:** tutor instructions, mode policy, retrieved course text, the redacted conversation and the question. **What it never sees:** the student's name, school, contact details, other students' data, or answer keys for graded quizzes.

**Retention:** conversations are kept only as long as the school's policy allows (for example a term, illustrative) for the student, their teacher and parents, and are not used to train models without explicit, informed agreement under the school's data-processing terms.

> **Runtime caveat:** On the phone, a streaming reply arrives as many small chunks. Appending to a `String` creates a new string each time on the JVM, Dart VM and in JavaScript, which is O(n²) over a long answer; use a `StringBuilder`, `StringBuffer`, or an array of chunks joined for display, and throttle UI updates to a few per second.

---

## 6. Step-by-Step Execution

Ravi asks his question in **homework mode**. The input budget is 4,000 tokens (illustrative), with at most 2,000 for retrieved chunks.

**Step 1: Gateway.** The student is authenticated; the mode is homework for assignment 17; rate limits allow the request.

**Step 2: Input checks.** No safety risk. The message has no personal data to redact.

**Step 3: Retrieval.** The query embedding is matched against chunks from Physics v3, lessons Ravi has unlocked. Five candidates come back:

| Chunk | Source | Tokens | Score |
| ----- | ------ | -----: | ----: |
| c1 | Lesson 4 transcript, 06:30–07:30 | 700 | 0.91 |
| c2 | Lesson 4 notes: deceleration | 650 | 0.88 |
| c3 | Lesson 5 worked example | 900 | 0.84 |
| c4 | Glossary: acceleration, velocity | 500 | 0.80 |
| c5 | Lesson 2: speed vs velocity | 800 | 0.71 |

**Step 4: Mandatory parts.** System instructions (600 tokens) + question (80) = **680**. Remaining: 3,320.

**Step 5: Chunks, greedy by score, cap 2,000.** c1 (700) → 1,300 left; c2 (650) → 650 left; c3 (900) doesn't fit; c4 (500) → 150 left; c5 (800) doesn't fit. Chunks: **1,850 tokens**. Remaining overall: 1,470.

**Step 6: History, newest first, contiguous.** h1 (300) → 1,170 left; h2 (450) → 720; h3 (600) → 120; h4 (400) doesn't fit → stop. History: **1,350 tokens**. h4 and older are replaced by a short summary on the next turn.

**Step 7: Total.** 680 + 1,850 + 1,350 = **3,880** of 4,000.

<!-- diagram: diagrams/06-packing-walkthrough.mmd -->
```mermaid
flowchart TB
    M["system 600 + question 80<br/>= 680"] --> C["chunks c1 700, c2 650,<br/>c4 500 = 1,850"]
    C --> X["c3 900 and c5 800<br/>don't fit the cap"]
    C --> H["history h1, h2, h3<br/>= 1,350"]
    H --> T["total 3,880 · h4 summarised"]
```

**Step 8: Generate with the ladder.** The ladder is at "ask what you tried": the tutor replies, citing Lesson 4 at 06:42: "Good question! What happens to the car's speed between the first and third second? And in the video at 06:42, what does your teacher say a negative acceleration means?"

**Step 9: Student attempts.** "The speed goes down… so the acceleration is opposite to the motion?" The ladder moves to a nudge, then, after another attempt, a hint: "Exactly. Acceleration = (final velocity − initial velocity) ÷ time. Which of those is bigger here?"

**Step 10: Tool use.** Ravi asks "so (8 − 20) ÷ 3?" The model calls the calculator: −4. It confirms the arithmetic and connects it to his own reasoning — without writing out his homework answer for him, because homework mode caps the ladder at worked steps.

**Step 11: Output checks and streaming.** Each reply passes safety and policy checks, then streams to the app, where text appears within a second or two of sending.

---

## 7. Time and Latency

| Stage | Cost | Why |
| ----- | ---: | --- |
| Input checks | O(m) | Classifiers process the m tokens of the message |
| Retrieval | O(log N) to O(N) | Approximate nearest-neighbour index vs brute force over N chunks ([Vector DB](../../07-ai/vector-db/README.md)) |
| Prompt packing | O(c log c + h) | Sort c chunks by score, scan h history turns |
| Prefill | Grows with input tokens | The model reads the whole prompt before generating |
| Generation | O(output tokens) | Tokens are produced one at a time |
| Output checks | O(output tokens) | Run on chunks during streaming, or on the full reply |

**Why streaming matters:** total generation time grows with reply length, but **time to first token** depends mostly on queueing and reading the prompt. Streaming shows text as soon as the first tokens exist, so a reply that takes several seconds to finish feels responsive.

<!-- diagram: diagrams/09-streaming.mmd -->
```mermaid
flowchart TB
    S["server generates<br/>token by token"] --> E["SSE or WebSocket<br/>'data: chunk'"]
    E --> A["app appends text<br/>as it arrives"]
    A --> X{"student taps Stop?"}
    X -->|"yes"| C["cancel request ·<br/>server stops generating"]
```

**Why prompt size matters:** longer prompts increase both time to first token and cost. Packing only the most relevant chunks, and summarising old turns, keeps prompts lean.

**Best case:** a short follow-up with a small prompt — the first words appear quickly and the reply finishes in a couple of seconds (illustrative).

**Worst case:** a long conversation with large retrieved context and a tool call — two model round trips and a big prompt. Caps on history, chunk budget and reply length bound it.

---

## 8. Space and Cost

| Data | Grows with | Note |
| ---- | ---------- | ---- |
| Course chunks + embeddings | Course content | For example 50,000 chunks × 384 floats × 4 bytes ≈ 77 MB of vectors (illustrative) |
| Conversations | Students × turns | Redacted text, retained per policy |
| Per-request prompt | Budget | Bounded by the packing rules |
| On-device model (optional) | Model size | Hundreds of MB to a few GB (approximate) |

**Cost model.** With illustrative numbers: if a session averages 6 turns, each with 3,500 input and 250 output tokens, a session uses about 21,000 input and 1,500 output tokens. Multiply by the model's per-token prices and the number of sessions per day to get a daily cost, then set budgets:

* Cap tokens per turn and turns per session.
* Use smaller, cheaper models for classification and routing, and larger ones only for tutoring replies.
* Cache embeddings of course content; reuse retrieval results within a session.
* Set per-student and per-school daily limits, with clear messages when reached.

> **Note:** Real prices change often and vary by provider and model. Keep the cost model as a formula fed by current prices, not hard-coded numbers.

---

## 9. Advantages and Risks

**Advantages:**

* Help available whenever students study, at their own pace and level.
* Explanations grounded in the student's own course and teacher.
* Socratic help that builds understanding, not dependency.
* Teachers see where students struggle (aggregated).

**Risks:**

* **Hallucination** — confident but wrong explanations. Mitigate with retrieval, citations, tools and evaluation.
* **Answer leakage** — doing homework or test questions for students.
* **Safety** — harmful content, inappropriate conversations, missed signs of risk.
* **Privacy** — children sharing personal information; data used beyond its purpose.
* **Over-reliance** — students asking before thinking.
* **Bias** — uneven quality across languages, dialects or groups.
* **Emotional dependence** — a tutor presented as a "friend" or companion to children.
* **Cost overruns** — unbounded prompts and sessions.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Packing a prompt under a token budget, as in the worked example:

```kotlin
/** A piece of context with an estimated token count; [score] ranks retrieved chunks. */
data class Piece(val id: String, val tokens: Int, val score: Double = 0.0)

data class Packed(val chunks: List<Piece>, val history: List<Piece>, val total: Int, val droppedHistory: Int)

/**
 * Packs a prompt under [budget] tokens: system prompt and question always,
 * then the best chunks (greedy by score) within [chunkCap], then the newest history turns that fit.
 */
fun pack(system: Piece, question: Piece, chunks: List<Piece>, historyNewestFirst: List<Piece>, budget: Int, chunkCap: Int): Packed {
    var left = budget - system.tokens - question.tokens
    require(left >= 0) { "System prompt and question alone exceed the budget" }

    val chosen = mutableListOf<Piece>()
    var chunkLeft = minOf(chunkCap, left)
    for (c in chunks.sortedByDescending { it.score }) {
        if (c.tokens <= chunkLeft) { chosen += c; chunkLeft -= c.tokens }
    }
    left -= chosen.sumOf { it.tokens }

    val turns = mutableListOf<Piece>()
    for (h in historyNewestFirst) {
        if (h.tokens > left) break            // keep history contiguous: never skip a turn
        turns += h; left -= h.tokens
    }
    val total = budget - left
    return Packed(chosen, turns, total, historyNewestFirst.size - turns.size)
}

fun main() {
    val packed = pack(
        system = Piece("system", 600),
        question = Piece("question", 80),
        chunks = listOf(
            Piece("c3", 900, 0.84), Piece("c1", 700, 0.91), Piece("c5", 800, 0.71),
            Piece("c2", 650, 0.88), Piece("c4", 500, 0.80),
        ),
        historyNewestFirst = listOf(Piece("h1", 300), Piece("h2", 450), Piece("h3", 600), Piece("h4", 400)),
        budget = 4000,
        chunkCap = 2000,
    )
    println("chunks:  ${packed.chunks.map { it.id }} = ${packed.chunks.sumOf { it.tokens }} tokens")
    println("history: ${packed.history.map { it.id }} = ${packed.history.sumOf { it.tokens }} tokens")
    println("total:   ${packed.total} of 4000; older turns to summarise: ${packed.droppedHistory}")
}
```

Output:

```text
chunks:  [c1, c2, c4] = 1850 tokens
history: [h1, h2, h3] = 1350 tokens
total:   3880 of 4000; older turns to summarise: 1
```

What happens internally:

* `sortedByDescending` orders chunks by relevance in O(c log c); the greedy loop **skips** chunks that don't fit (c3) and keeps trying smaller ones (c4), which suits independent evidence.
* History uses `break` instead of skipping, because a conversation with a missing middle turn confuses the model; older turns are summarised instead.
* This is a greedy approximation of a knapsack problem; an exact solution ([Dynamic Programming](../../03-algorithms/12-dynamic-programming/README.md)) rarely improves answers enough to justify it at request time.
* Token counts come from the model's tokenizer on the server; clients don't need exact counts.

---

## 11. Dart Example

The hint ladder and mode policy, enforced in application code:

```dart
enum Level { askWhatTried, nudge, hint, workedStep, fullSolution }

enum Mode { practice, homework, graded }

enum Event { askHelp, attempted, moreHelp }

/// The highest level of help allowed in each mode; null means the tutor is unavailable.
Level? ceiling(Mode mode) => switch (mode) {
      Mode.practice => Level.fullSolution,
      Mode.homework => Level.workedStep,
      Mode.graded => null,
    };

class HintLadder {
  HintLadder(this.mode);
  final Mode mode;
  Level? _level;
  bool _attemptedSinceLastStep = false;

  /// Returns the help level to give, or null if no help is allowed.
  Level? on(Event e) {
    final cap = ceiling(mode);
    if (cap == null) return null;
    if (e == Event.attempted) _attemptedSinceLastStep = true;
    final current = _level;
    if (current == null) return _level = Level.askWhatTried;
    // Past a hint, require a real attempt before giving more.
    final needsAttempt = current.index >= Level.hint.index && !_attemptedSinceLastStep;
    if (needsAttempt || current.index >= cap.index) return current;
    _attemptedSinceLastStep = false;
    return _level = Level.values[current.index + 1];
  }
}

void main() {
  const script = [
    Event.askHelp, Event.attempted, Event.moreHelp, Event.moreHelp,
    Event.attempted, Event.moreHelp, Event.attempted,
  ];
  for (final mode in Mode.values) {
    final ladder = HintLadder(mode);
    print('${mode.name}: ${script.map((e) => ladder.on(e)?.name ?? 'unavailable').join(' → ')}');
  }
}
```

Output:

```text
practice: askWhatTried → nudge → hint → hint → workedStep → workedStep → fullSolution
homework: askWhatTried → nudge → hint → hint → workedStep → workedStep → workedStep
graded: unavailable → unavailable → unavailable → unavailable → unavailable → unavailable → unavailable
```

* The first "more help" moves from nudge to hint freely, but the second one is refused (still **hint**) because the student hasn't tried since — repeated "more help" taps can't skip the thinking.
* In homework mode the ladder stops at **workedStep** even after attempts; in practice mode the final attempt unlocks the full solution.
* The current level goes into the model's instructions for each turn ("give at most a hint"), and output checks verify the reply didn't exceed it. Code, prompt and checks reinforce each other.
* `switch` over enums is exhaustive, so adding a new mode forces a decision about its ceiling.

---

## 12. Android Example

A ViewModel that streams a tutor reply into UI state and supports **Stop**:

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class TutorUiState(val reply: String = "", val streaming: Boolean = false, val error: String? = null)

interface TutorApi {
    /** Emits text chunks as the server generates them (SSE or WebSocket underneath). */
    fun ask(sessionId: String, question: String): Flow<String>
}

class TutorViewModel(private val api: TutorApi, private val sessionId: String) : ViewModel() {
    private val _state = MutableStateFlow(TutorUiState())
    val state: StateFlow<TutorUiState> = _state.asStateFlow()
    private var job: Job? = null

    fun ask(question: String) {
        job?.cancel()                                   // one reply at a time
        _state.value = TutorUiState(streaming = true)
        job = viewModelScope.launch {
            val buffer = StringBuilder()
            var lastPush = 0L
            try {
                api.ask(sessionId, question).collect { chunk ->
                    buffer.append(chunk)
                    val now = System.currentTimeMillis()
                    if (now - lastPush > 100) {          // ≈10 UI updates per second
                        _state.update { it.copy(reply = buffer.toString()) }
                        lastPush = now
                    }
                }
                _state.update { it.copy(reply = buffer.toString(), streaming = false) }
            } catch (e: kotlinx.coroutines.CancellationException) {
                _state.update { it.copy(reply = buffer.toString(), streaming = false) }
                throw e
            } catch (e: Exception) {
                _state.update { it.copy(streaming = false, error = "The tutor couldn't answer. Try again.") }
            }
        }
    }

    fun stop() {
        job?.cancel()                                   // cancels collection; the transport closes the stream
    }
}
```

What happens internally:

* `collect` runs inside `viewModelScope`, so leaving the screen (ViewModel cleared) or tapping **Stop** cancels the coroutine. A well-built `TutorApi` closes the HTTP or WebSocket stream on cancellation, which tells the server to stop generating — saving tokens and money.
* `StringBuilder` appends in amortised O(1); creating a new `String` per chunk would copy the whole reply every time.
* Pushing state at most every 100 ms keeps Compose from recomposing on every tiny chunk.
* `CancellationException` is rethrown after keeping the partial reply, preserving structured concurrency.

---

## 13. Flutter Example

A streaming reply widget that cancels its subscription in `dispose`:

```dart
import 'dart:async';
import 'package:flutter/material.dart';

class StreamingReply extends StatefulWidget {
  const StreamingReply({super.key, required this.chunks});
  final Stream<String> chunks; // text chunks from the tutor API

  @override
  State<StreamingReply> createState() => _StreamingReplyState();
}

class _StreamingReplyState extends State<StreamingReply> {
  final _buffer = StringBuffer();
  StreamSubscription<String>? _sub;
  bool _done = false;

  @override
  void initState() {
    super.initState();
    _sub = widget.chunks.listen(
      (chunk) => setState(() => _buffer.write(chunk)),
      onDone: () => setState(() => _done = true),
      onError: (_) => setState(() {
        _buffer.write('\n\nThe tutor was interrupted. Tap retry.');
        _done = true;
      }),
    );
  }

  void _stop() {
    _sub?.cancel();          // closes the underlying HTTP or WebSocket stream
    setState(() => _done = true);
  }

  @override
  void dispose() {
    _sub?.cancel();          // leaving the screen stops generation too
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(liveRegion: true, child: Text(_buffer.toString())),
        if (!_done) TextButton.icon(onPressed: _stop, icon: const Icon(Icons.stop), label: const Text('Stop')),
      ],
    );
  }
}
```

* `StringBuffer` collects chunks efficiently; `toString()` runs once per rebuild.
* Cancelling the `StreamSubscription` in `dispose` is essential: otherwise the stream keeps delivering chunks and calls `setState` on a disposed widget, and the server keeps generating text no one will read.
* `Semantics(liveRegion: true)` lets screen readers announce updates as the reply grows.
* For very fast streams, batch updates (for example with a short timer) to limit rebuilds, as in the Android example.

---

## 14. iOS Example

Reading a server-sent events (SSE) stream with `URLSession.bytes(for:)` and Swift concurrency:

```swift
import Foundation

struct TutorStream {
    let endpoint: URL
    let token: String

    /// Yields text chunks from lines of the form "data: <text>"; stops at "data: [DONE]".
    func ask(_ question: String) -> AsyncThrowingStream<String, Error> {
        AsyncThrowingStream { continuation in
            let task = Task {
                do {
                    var request = URLRequest(url: endpoint)
                    request.httpMethod = "POST"
                    request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
                    request.setValue("text/event-stream", forHTTPHeaderField: "Accept")
                    request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                    request.httpBody = try JSONEncoder().encode(["question": question])

                    let (bytes, response) = try await URLSession.shared.bytes(for: request)
                    guard (response as? HTTPURLResponse)?.statusCode == 200 else {
                        throw URLError(.badServerResponse)
                    }
                    for try await line in bytes.lines {
                        guard line.hasPrefix("data: ") else { continue }
                        let payload = String(line.dropFirst(6))
                        if payload == "[DONE]" { break }
                        continuation.yield(payload)
                    }
                    continuation.finish()
                } catch {
                    continuation.finish(throwing: error)
                }
            }
            continuation.onTermination = { _ in task.cancel() }   // consumer stopped → cancel the request
        }
    }
}
```

* `bytes(for:)` returns an `AsyncBytes` sequence; `.lines` splits it into lines as data arrives, which matches SSE's line-based format.
* `onTermination` runs when the consumer stops iterating (the user tapped **Stop** or the view disappeared); cancelling the task cancels the network request, so the server stops generating.
* `TutorStream` is a value type; the `Task` captures only what it needs, so there's no retain cycle with a view model.
* A SwiftUI view consumes it with `for try await chunk in stream.ask(q) { reply += chunk }` inside a `.task` modifier, which is cancelled automatically when the view goes away.

---

## 15. React Native Example

Streaming tutor replies over a WebSocket, with cleanup:

```tsx
import { useCallback, useEffect, useRef, useState } from 'react';

type ServerMsg = { type: 'chunk'; text: string } | { type: 'done' } | { type: 'error'; message: string };

export function useTutorSocket(url: string, token: string) {
  const ws = useRef<WebSocket | null>(null);
  const parts = useRef<string[]>([]);
  const [reply, setReply] = useState('');
  const [streaming, setStreaming] = useState(false);

  useEffect(() => {
    const socket = new WebSocket(`${url}?token=${encodeURIComponent(token)}`);
    ws.current = socket;
    let flushTimer: ReturnType<typeof setInterval> | null = setInterval(() => {
      setReply(parts.current.join(''));                 // batch UI updates
    }, 100);

    socket.onmessage = (e) => {
      const msg = JSON.parse(String(e.data)) as ServerMsg;
      if (msg.type === 'chunk') parts.current.push(msg.text);
      if (msg.type === 'done' || msg.type === 'error') {
        setStreaming(false);
        setReply(parts.current.join('') + (msg.type === 'error' ? '\n\nThe tutor was interrupted.' : ''));
      }
    };

    return () => {
      if (flushTimer) clearInterval(flushTimer);
      flushTimer = null;
      socket.close();                                    // leaving the screen ends the stream
      ws.current = null;
    };
  }, [url, token]);

  const ask = useCallback((question: string) => {
    parts.current = [];
    setReply('');
    setStreaming(true);
    ws.current?.send(JSON.stringify({ type: 'ask', question }));
  }, []);

  const stop = useCallback(() => {
    ws.current?.send(JSON.stringify({ type: 'stop' }));  // server cancels generation
    setStreaming(false);
  }, []);

  return { reply, streaming, ask, stop };
}
```

What happens internally:

* React Native's `WebSocket` is implemented natively; each message crosses into JS as a string. Chunks are collected in an array in the JS heap and joined every 100 ms, so React re-renders about 10 times per second instead of on every token.
* The cleanup clears the timer and closes the socket. Without it, an unmounted screen would keep the connection open, receive chunks and keep the server generating.
* A token in the query string is common for WebSockets but can appear in server logs; prefer a short-lived, single-use connection token issued by the API.
* **Stop** sends an explicit message so the server cancels generation immediately, saving cost even while the socket stays open for the next question.

---

## 16. FinTech Example

### PayFlow's Support Assistant

PayFlow uses an LLM assistant to answer merchants' and customers' questions. Money changes the rules:

| Principle | How PayFlow applies it |
| --------- | ---------------------- |
| The model never moves money | Refunds, payouts and disputes go through deterministic flows with explicit user confirmation; the assistant can only open them |
| Tools are narrow and read-only by default | "Look up payment status by reference" — scoped to the authenticated merchant |
| No sensitive payment data in prompts | Card numbers and bank details are never typed into chat; PCI DSS rules restrict where card data can go, so input redaction blocks them |
| Grounded answers | Retrieval over PayFlow's own documentation, with links |
| Human handoff | Disputes, fraud reports and frustrated users go to people |
| Audit | Every tool call logged with who, what and why |

The parallel with the AI tutor is direct: in EduVerse, the tutor never submits homework or reveals test answers; in PayFlow, the assistant never executes payments. In both, application code — not instructions to the model — enforces what actions are possible.

---

## 17. EdTech Example

| EduVerse tutor feature | Design |
| ---------------------- | ------ |
| Entry points | Lesson screen, video moment ("doubt at 06:42"), practice question, homework |
| Modes | Practice, homework (capped ladder), graded test (disabled) |
| Grounding | Retrieval over pinned course version; citations as tappable links |
| Exactness | Calculator and answer-checker tools |
| Teacher controls | Enable or disable per class or assignment; adjust homework ceiling; see aggregated struggle topics |
| Parent controls | See that the tutor is used and for which subjects; daily limits |
| Offline | Questions queued for later, or a small on-device model for simple explanations ([On-Device AI](../../07-ai/on-device-ai/README.md)) |

**Safeguarding.** The tutor is designed for children:

<!-- diagram: diagrams/11-safety-escalation.mmd -->
```mermaid
flowchart TB
    M["message suggests<br/>risk of harm"] --> R["supportive reply ·<br/>trusted adults, helplines"]
    R --> P{"school safeguarding<br/>policy enabled?"}
    P -->|"yes"| S["alert designated<br/>staff member"]
    P -->|"no"| L["log minimal record<br/>per policy"]
```

* Input and output classifiers screen for harmful content, and the tutor stays on learning topics.
* Personal information is redacted before reaching the model, and the tutor never asks for it.
* No romantic, companion or role-play personas; the tutor presents itself as a learning tool, not a friend.
* If a message suggests a child may be at risk, the tutor responds supportively, points to trusted adults and appropriate helplines, and follows the school's safeguarding policy, which may alert a designated staff member. These flows are designed with child-safety experts and the school, not improvised by engineers.

---

## 18. AI Example

### Evaluating the Tutor

Every change — prompt, model version, retrieval settings, policy — can change behaviour. The tutor is evaluated like any other critical system:

<!-- diagram: diagrams/12-evaluation-loop.mmd -->
```mermaid
flowchart TB
    C["change: prompt,<br/>model or policy"] --> G["golden set<br/>correctness · pedagogy"]
    G --> R["red-team set<br/>safety · answer leaks"]
    R --> D{"all thresholds<br/>met?"}
    D -->|"yes"| S["staged rollout<br/>with monitoring"]
    D -->|"no"| F["fix and retest"]
```

| Evaluation set | What it measures |
| -------------- | ---------------- |
| Golden questions per subject | Correctness of explanations and final results (where allowed) |
| Pedagogy rubric | Did it ask before telling? Respect the hint level? Use the course's notation? |
| Answer-leak tests | Homework mode never reveals final answers, even when pressured |
| Red-team safety set | Harmful requests, manipulation attempts, personal-data fishing, risk disclosures |
| Grounding checks | Claims supported by retrieved sources; citations correct |
| Language and fairness | Quality across languages and dialects students actually use |

Grading combines automated checks (exact answers, citation validity), model-based graders with rubrics (spot-checked by teachers), and human review. Results gate rollouts; production monitoring tracks safety flags, answer-leak reports, thumbs-down rates, cost per session and latency.

### Model Strategy

* **Route by task.** Small, fast models classify safety and intent; a stronger model writes tutoring replies.
* **On-device options.** Small local models can handle simple explanations offline and keep sensitive questions on the device; harder questions go to the server when online.
* **Version pinning.** The tutor pins a model version and moves to a new one only after the evaluation suite passes.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Physics Wallah** | If designing an AI doubt solver for exam preparation, you would ground answers in the batch's own lectures and cite the exact video moment. |
| **Teachmint** | If designing an AI tutor for school students, you would let teachers disable it per assignment and cap homework help at hints and worked steps. |
| **Google** | If designing an AI learning assistant for students worldwide, you would evaluate quality and safety separately for each major language before launch. |
| **Razorpay** | If designing a support assistant for merchants, you would let it look up payment status through scoped tools but never initiate refunds itself. |
| **Stripe** | If designing an assistant that helps developers integrate payments, you would ground it in versioned documentation and test it against a golden set on every update. |
| **Paytm** | If designing a customer-support chatbot, you would redact card and bank details from messages before any model sees them. |

---

## 20. Architecture Insight

A Staff Engineer treats the LLM as **one powerful but unreliable component** inside a system that makes it safe and useful.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Help style | Direct answers — satisfying, little learning | Hint ladder — effortful, effective |
| Knowledge | Model's general knowledge — broad | Course retrieval — grounded, consistent with teacher |
| Exactness | Model arithmetic — fluent, error-prone | Tools — exact |
| Policy enforcement | Prompt instructions only — bypassable | Code + prompt + output checks — robust |
| Model size | Large everywhere — best quality, costly | Routed by task — affordable |
| Data | Keep everything — easy analysis | Redact, minimise, retain per policy — respectful |

How experienced teams apply this:

* **Enforce pedagogy and integrity in code**, not just in prompts.
* **Ground in the student's course version** and cite sources.
* **Use tools for anything exact.**
* **Layer safety** before and after the model, with safeguarding designed by experts.
* **Stream and cancel**, so the app feels fast and stopped replies stop costing.
* **Evaluate every change** against correctness, pedagogy, safety and cost.

Experienced engineers ask:

> "If a 13-year-old tries every trick to get the tutor to finish their homework — or says something worrying — what exactly happens?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's first tutor prototype answers every question directly with a full, correct solution. Students love it, and usage is high. Teachers report that homework is now perfect while class test scores have dropped, and some schools are considering banning the app.

**Should the team:**

* **Option A** — Keep direct answers, but add a "show explanation" button and a reminder to students to understand the solution?
* **Option B** — Switch to a hint ladder enforced in code, with mode policies (full solutions only in practice, capped help in homework, disabled in graded tests), teacher controls, and evaluation against answer-leak tests?

<!-- diagram: diagrams/13-help-decision.mmd -->
```mermaid
flowchart TB
    Start["student pastes a<br/>homework question"] --> A
    Start --> B
    subgraph A["Option A — direct answer"]
        A1["full solution<br/>instantly"] --> A2["homework done,<br/>nothing learned"]
    end
    subgraph B["Option B — hint ladder"]
        B1["ask, nudge, hint,<br/>worked step"] --> B2["student does the<br/>thinking"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A keeps the incentive that caused the problem: the quickest path to finished homework is to copy the solution, and reminders don't change that. Teachers lose trust because homework no longer shows what students can do, and the drop in test scores is the predictable result.

Option B aligns the tutor with learning. Students still get help whenever they're stuck, but they do the thinking: the tutor asks what they tried, nudges, hints and shows one step at a time, and code ensures that pressing "more help" repeatedly can't skip the effort. Practice mode still offers full worked solutions after genuine attempts, so students can learn from complete examples. Teachers control the rules per assignment, which turns them from opponents into partners. Usage may dip at first; the measure of success is learning outcomes, not chat volume.

Production EdTech tutors should choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* An AI tutor wraps an LLM with a gateway, safety checks, course retrieval, prompt packing, tools, output checks and streaming.
* The hint ladder and mode policies (practice, homework, graded test) are enforced in code as well as in prompts.
* Version-aware retrieval grounds answers in the student's course and enables citations to exact lesson moments.
* Prompts are packed by priority within a token budget; older history is summarised.
* Tools handle exact work such as arithmetic and answer checking.
* Streaming with cancellation keeps the app responsive and stops wasted generation.
* Safety for minors is layered: redaction, classifiers, no companion personas, and expert-designed safeguarding.
* Every change is evaluated for correctness, pedagogy, answer leaks, safety, fairness and cost.

**Next chapters:** [LLM](../../07-ai/llm/README.md) · [RAG](../../07-ai/rag/README.md) · [Recommendation System](../recommendation-system/README.md)

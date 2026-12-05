# Large Language Models

> **Volume 7 – AI**
>
> *"A language model doesn't look anything up — it predicts what comes next, one token at a time."*

---

## 1. Introduction

A grade 8 student opens EduVerse at 9 pm, the night before a biology test, and types: *"Explain photosynthesis like I'm 12."*

Two seconds later, words start appearing on the screen. A full, friendly explanation unfolds over the next few seconds, sentence by sentence, as if someone were typing it.

No one wrote that answer in advance. It was generated, piece by piece, by a **large language model (LLM)**: a neural network trained to predict the next piece of text given everything before it.

For a mobile platform engineer, an LLM is a new kind of backend dependency. It is:

* **Slow** compared with a normal API — seconds, not milliseconds.
* **Metered** — every request costs money in proportion to the text it reads and writes.
* **Probabilistic** — the same question can produce different answers.
* **Fallible** — it can state false things confidently.

This chapter explains how an LLM works inside, at a conceptual level, and how to build apps on top of one: streaming answers, budgeting the context window, protecting API keys, and designing for failure.

<!-- diagram: diagrams/01-request-path.mmd -->
```mermaid
flowchart TB
    A["student asks a question<br/>in the EduVerse app"] --> B["EduVerse backend<br/>auth · limits · prompt"]
    B --> M["hosted language model"]
    M -->|"tokens, one at a time"| B
    B -->|"streamed chunks"| A
```

> **Simplified model:** Throughout this volume, "the model" means a hosted model that the app reaches **through its own backend**. [On-Device AI](../on-device-ai/README.md) covers models that run on the phone itself.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain tokens, the context window, and why models are priced and limited in tokens.
* Describe the inference pipeline: tokenizer, embeddings, transformer layers, logits, and sampling.
* Explain attention and the KV cache at a conceptual level.
* Explain how temperature, top-k, and top-p change output.
* Estimate latency (time to first token, per-token time) and memory (weights, KV cache).
* Build streaming chat UIs on Android, iOS, Flutter, and React Native with proper cancellation.
* Design a backend model gateway that keeps keys off devices and controls cost.

---

## 2. Why Were Language Models Invented?

### The Problem: Computers Couldn't Handle Open-Ended Language

For decades, software that dealt with language relied on hand-written rules or narrow models: one system for spam filtering, another for translation, another for spelling. Each needed its own labelled data and its own engineering.

The core idea behind language modelling is old: **assign a probability to the next word given the previous words**. A model that is good at this has to capture grammar, facts, and some reasoning patterns, because all of them help predict text.

### Earlier Approaches and Why They Fell Short

| Approach | Idea | Limitation |
| -------- | ---- | ---------- |
| **N-gram models** | Count how often word sequences appear; predict from the last *n − 1* words | Can't see beyond a few words; most long sequences never appear in training data |
| **Recurrent networks (RNN, LSTM)** | Read text one word at a time, carrying a hidden state | Sequential, so slow to train; long-range information fades |
| **Transformer** (Vaswani et al., *Attention Is All You Need*, 2017) | Every position looks directly at every earlier position via **attention** | Cost grows with the square of sequence length — but it trains in parallel on GPUs |

<!-- diagram: diagrams/02-history.mmd -->
```mermaid
flowchart TB
    N["n-gram models<br/>count word sequences"] --> R["recurrent networks<br/>RNN · LSTM, one word at a time"]
    R --> T["Transformer, 2017<br/>attention, parallel training"]
    T --> P["large pretrained models<br/>predict the next token"]
    P --> I["instruction tuning<br/>and human feedback"]
```

### What Changed

The Transformer could be trained in parallel on huge amounts of text. Researchers found that making models larger and training them on more data kept improving them, which led to **large** language models with billions of **parameters** (the learned numbers inside the network).

A raw pretrained model only continues text. Two further steps made models useful as assistants:

* **Instruction tuning:** further training on examples of instructions and good responses.
* **Preference tuning** (for example, reinforcement learning from human feedback, RLHF): training the model to prefer responses that people rated as more helpful and safe.

> **Clarification:** An LLM is not a database and not a search engine. It stores patterns in its parameters, not documents. That's why it can be fluent and wrong at the same time — and why [RAG](../rag/README.md) exists.

---

## 3. Problem Statement

> **How can a mobile app use a slow, metered, probabilistic text generator to deliver fast, safe, affordable features — without leaking secrets or trusting output it can't verify?**

### EduVerse

The AI tutor explains concepts, generates practice quizzes, summarises video lessons, and gives hints on assignments. Answers must be age-appropriate, grounded in the curriculum, and fast enough that a student doesn't give up.

### PayFlow

PayFlow uses an LLM to help support agents: summarising a dispute thread, drafting replies, and explaining error codes to merchants. The LLM never decides whether money moves; amounts and statuses come from the ledger, not from generated text.

### Engineering Challenge

| Application | LLM feature | Main constraint |
| ----------- | ----------- | --------------- |
| Messaging App | Smart replies | Latency and privacy |
| Video Streaming | Lesson summaries | Long inputs (transcripts) |
| FinTech App | Support assistant | Must never invent amounts or policies |
| EdTech App | AI tutor | Age-appropriate, curriculum-accurate |
| AI Assistant | General chat | Cost per user, abuse |

Engineers must decide:

* What goes into the prompt, and how much of it fits?
* How does the app show progress during a multi-second generation?
* Where do API keys live, and who enforces per-user limits?
* What happens when the model is slow, down, or wrong?

---

## 4. Internal Working

### Tokens

Models don't read characters or words; they read **tokens**. A **tokenizer** splits text into pieces from a fixed **vocabulary** (typically tens of thousands to a few hundred thousand entries). Common words are usually one token; rare words split into several subword pieces.

Most modern tokenizers use a variant of **byte-pair encoding (BPE)**: start from bytes or characters and repeatedly merge the most frequent adjacent pair into a new vocabulary entry.

<!-- diagram: diagrams/04-tokenization.mmd -->
```mermaid
flowchart TB
    W["'Photosynthesis is fun'"] --> A["'Photo'"]
    W --> B["'synthesis'"]
    W --> C["' is'"]
    W --> D["' fun'"]
    A ~~~ N["illustrative split<br/>real tokenizers differ"]
```

Tokens matter to engineers because **everything is measured in them**: context limits, pricing, and speed.

> **Note:** A common rule of thumb for English text is **about 4 characters per token**. It's an approximation: code, numbers, and many non-English scripts (including Hindi) often use noticeably more tokens for the same meaning. Always measure with the model's own tokenizer when it matters.

### The Pipeline

<!-- diagram: diagrams/03-pipeline.mmd -->
```mermaid
flowchart TB
    T["text<br/>'Plants make'"] --> K["tokenizer<br/>token IDs"]
    K --> E["embedding lookup<br/>one vector per token"]
    E --> L["N transformer layers<br/>attention + feed-forward"]
    L --> O["logits<br/>a score per vocabulary token"]
    O --> S["softmax + sampling<br/>pick 'food'"]
```

1. **Tokenize:** text → a list of integer token IDs.
2. **Embed:** each ID selects a learned vector (a list of numbers) from an **embedding table**. Positional information is added so the model knows token order.
3. **Transformer layers:** the vectors pass through a stack of identical layers. Each layer has:
   * **Attention:** each token gathers information from earlier tokens.
   * **Feed-forward network:** each token's vector is transformed independently.
4. **Logits:** the final vector for the last position is turned into one score (**logit**) per vocabulary token.
5. **Sample:** the scores become probabilities, and one token is chosen.

### Attention, Conceptually

**Attention** lets each token decide which earlier tokens are relevant to it. For every token the model computes three vectors: a **query** ("what am I looking for?"), a **key** ("what do I contain?"), and a **value** ("what do I pass on?").

The current token's query is compared with every earlier token's key (a dot product). Those scores become weights via softmax, and the token's new vector is the weighted sum of the values.

<!-- diagram: diagrams/05-attention.mmd -->
```mermaid
flowchart TB
    Q["current token: 'it'"] --> S["score against<br/>every earlier token"]
    S --> W1["'The' · 0.05"]
    S --> W2["'leaf' · 0.80"]
    S --> W3["'absorbs' · 0.15"]
    W1 --> M["weighted mix →<br/>'it' now carries 'leaf'"]
    W2 --> M
    W3 --> M
```

In *"The leaf absorbs light because it is green"*, attention lets *"it"* draw most of its information from *"leaf"*. Real models run many attention **heads** in parallel, each learning different relationships.

> **Simplified model:** The weights in the diagram are invented to show the idea. Real attention patterns are spread across many heads and layers and are not this tidy.

In a text-generating model, attention is **causal**: a token can only look at earlier tokens, never later ones. That's what lets the model generate left to right.

### The Generation Loop

The model produces one token per step. The chosen token is appended to the input, and the model runs again. This is called **autoregressive** generation.

<!-- diagram: diagrams/06-generation-loop.mmd -->
```mermaid
flowchart TB
    P["prompt tokens"] --> F["run the model"]
    F --> N["sample next token"]
    N --> C{"stop token or<br/>max tokens?"}
    C -->|"no"| A["append token<br/>stream it to the app"]
    A --> F
    C -->|"yes"| D["finish"]
```

Generation stops when the model emits a special **stop token**, when a caller-supplied stop sequence appears, or when the **max output tokens** limit is reached.

### Sampling: Temperature, Top-k, Top-p

The logits become probabilities with **softmax**: `p_i = exp(z_i / T) / Σ exp(z_j / T)`, where `T` is the **temperature**.

* **Temperature < 1** sharpens the distribution (more predictable).
* **Temperature > 1** flattens it (more varied, more errors).
* **Temperature → 0** approaches always picking the highest-scoring token (**greedy decoding**).
* **Top-k** keeps only the *k* most likely tokens before sampling.
* **Top-p** (nucleus sampling) keeps the smallest set of tokens whose probabilities add up to at least *p*.

<!-- diagram: diagrams/07-sampling.mmd -->
```mermaid
flowchart TB
    L["logits"] --> T["divide by temperature<br/>low = sharper, high = flatter"]
    T --> S["softmax → probabilities"]
    S --> K["top-k: keep k best<br/>top-p: keep smallest set ≥ p"]
    K --> R["renormalise and sample"]
    T ~~~ G["temperature 0 ≈<br/>always pick the top token"]
```

> **Clarification:** Even at temperature 0, outputs aren't guaranteed to be identical across calls. Batching, hardware, and floating-point ordering on the serving side can change results slightly. Design as if output is non-deterministic.

### Prefill and Decode

Serving has two phases with very different performance:

* **Prefill:** all prompt tokens are processed **in parallel**. This is compute-heavy but efficient on GPUs. It ends with the first output token.
* **Decode:** each output token needs one full pass through the model, **one after another**. This phase is usually limited by how fast weights and cached data can be read from memory.

<!-- diagram: diagrams/08-prefill-decode.mmd -->
```mermaid
flowchart TB
    R["request arrives"] --> P["prefill<br/>all prompt tokens at once<br/>fills the KV cache"]
    P --> F["first token<br/>time to first token"]
    F --> D["decode<br/>one token per step"]
    D --> E["last token<br/>total = TTFT + n × per-token time"]
```

The **KV cache** makes decode practical: the keys and values computed for earlier tokens are stored, so each new token only computes its own and attends to the cached ones.

---

## 5. Context Window Representation

### What the Model Actually Sees

The **context window** is the maximum number of tokens the model can process in one request — **prompt plus output combined**. Everything the model knows about this conversation must fit inside it.

<!-- diagram: diagrams/09-context-window.mmd -->
```mermaid
flowchart TB
    W["context window<br/>fixed token limit"] --> S["system prompt"]
    W --> H["conversation history"]
    S ~~~ D["retrieved documents"]
    H ~~~ Q["new question"]
    W --> D
    W --> Q
    D ~~~ O["reserved for the answer"]
    W --> O
```

| Part | Typical content | Who controls it |
| ---- | --------------- | --------------- |
| System prompt | Role, rules, tone, safety | Backend, versioned |
| History | Earlier turns of this conversation | App / backend, trimmed to fit |
| Retrieved documents | Lesson text, help articles | Retrieval system ([RAG](../rag/README.md)) |
| Question | The user's new message | User |
| Reserved output | Room for the answer | Backend (`max output tokens`) |

> **Note:** A model has **no memory between requests**. A "conversation" is the app re-sending the relevant history every time. Long chats therefore get slower and more expensive per turn unless history is trimmed or summarised.

### Chat Messages Become One Sequence

Chat APIs take a list of messages with **roles** (system, user, assistant, and tool). A **chat template** renders them into one flat token sequence with special role markers, and the model simply continues that sequence as the assistant.

<!-- diagram: diagrams/10-message-rendering.mmd -->
```mermaid
flowchart TB
    M1["system: You are a tutor"] --> R["chat template<br/>adds role markers"]
    M2["user: What is a cell?"] --> R
    M3["assistant: A cell is ..."] --> R
    R --> F["one token sequence<br/>the model continues it"]
```

This is why instructions in user messages can compete with the system prompt: to the model, it's all one stream of tokens. [Prompt Engineering](../prompt-engineering/README.md) covers how to structure prompts and defend against prompt injection.

### Runtime Caveats

* **On the client** (JVM, Dart VM, Swift, Hermes), an LLM feature is just strings, JSON, and a network stream. Token counts are estimates unless the backend reports real usage.
* **On the server**, the model's weights live in GPU memory, and each active request also holds a KV cache. Those two numbers decide how many requests a server can handle at once.
* **Unicode:** a token can end in the middle of a multi-byte character. Streaming clients should decode bytes with a proper UTF-8 decoder rather than converting each chunk on its own.

---

## 6. Step-by-Step Execution

Let's trace one tutor question end to end. The numbers are illustrative.

**Step 1: The app sends the question.** The app posts `{"question": "Explain photosynthesis like I'm 12", "conversationId": "c-91"}` to the EduVerse backend over HTTPS. It sends no API key for the model, only the user's session token.

**Step 2: The backend builds the prompt.** It loads the versioned system prompt, the last few turns of conversation `c-91`, and the relevant lesson excerpt. It estimates tokens and trims history so that prompt + reserved output fit the model's window (the Kotlin example in §10 does exactly this).

**Step 3: Tokenization and prefill.** The model server tokenizes about 1,200 prompt tokens and runs prefill. The first output token is ready after roughly 400 ms — the **time to first token (TTFT)**.

**Step 4: Sampling the first token.** Suppose the top candidate tokens have logits `[3.2, 2.9, 1.5, 0.4, −1.0]` for `"Photo"`, `"Plants"`, `"Imagine"`, `"So"`, `"The"`. At temperature 1.0 softmax gives:

| Token | Logit | p (T = 1.0) | p (T = 0.7) |
| ----- | ----: | ----------: | ----------: |
| "Photo" | 3.2 | 0.500 | 0.568 |
| "Plants" | 2.9 | 0.371 | 0.370 |
| "Imagine" | 1.5 | 0.091 | 0.050 |
| "So" | 0.4 | 0.030 | 0.010 |
| "The" | −1.0 | 0.008 | 0.001 |

At the lower temperature, unlikely tokens almost vanish. The sampler picks `"Photo"`.

**Step 5: Decode and stream.** Each following token takes roughly 20 ms. The backend forwards tokens to the app as **server-sent events** (`data: {"delta":"synthesis"}`), and the app appends each chunk to the visible answer.

**Step 6: Stop.** After about 300 tokens the model emits its stop token. Total time ≈ 0.4 s + 300 × 0.02 s = **6.4 s**, but the student started reading after 0.4 s.

**Step 7: Record usage.** The backend logs prompt tokens, output tokens, latency, model version, and prompt version, and charges the student's daily budget.

> **Note:** If the student taps **Stop** after the first paragraph, the app closes the stream, the backend cancels the generation, and the remaining tokens are never produced or billed. Cancellation is a cost feature, not just a UX one.

---

## 7. Latency and Time Complexity

### What Grows with What

Let *n* be the number of tokens in context, *d* the model's hidden size, and *L* the number of layers.

| Phase | Work | Why |
| ----- | ---: | --- |
| Prefill attention | O(L · n² · d) | Every prompt token compares itself with every earlier token |
| Prefill feed-forward | O(L · n · d²) | Each token is transformed independently |
| One decode step (with KV cache) | O(L · (n · d + d²)) | The new token attends to *n* cached keys, plus its own transforms |
| One decode step (no KV cache) | O(L · n² · d) | All earlier tokens would be recomputed every step |
| Generating *m* tokens | O(m) decode steps | Steps are sequential: token *k + 1* depends on token *k* |

The key engineering fact: **output tokens are generated sequentially**, so latency grows linearly with the length of the answer.

### A Practical Latency Model

```
total latency ≈ TTFT + output_tokens × time_per_output_token
```

* **TTFT** grows with prompt length (prefill) and with server queueing.
* **Time per output token** is mostly set by the model size and the serving hardware.

**Best case:** short prompt, short answer, idle server — well under a second.
**Worst case:** a long prompt (big documents), a long answer, and a busy server — tens of seconds.

> **Real hardware caveat:** Serving systems batch many users' decode steps together and use tricks such as speculative decoding to speed up generation. The formula is a planning model, not a guarantee. Measure TTFT and per-token time in production as separate metrics ([Observability](../../08-system-design/observability/README.md)).

### What This Means for Apps

* **Stream** the answer. Perceived latency is TTFT, not total time.
* **Cap output length** with max output tokens and with instructions such as "answer in under 120 words".
* **Keep prompts lean.** Every extra history turn or document adds prefill time and cost on every request.

---

## 8. Memory and Cost

### Model Weights

```
weight memory ≈ parameters × bytes per parameter
```

| Illustrative model | 16-bit (2 bytes) | 8-bit (1 byte) | 4-bit (0.5 byte) |
| ------------------ | ---------------: | -------------: | ---------------: |
| 3 billion parameters | 6 GB | 3 GB | 1.5 GB |
| 7 billion parameters | 14 GB | 7 GB | 3.5 GB |

This is why large hosted models run on data-centre GPUs, and why phones run small, **quantized** models ([On-Device AI](../on-device-ai/README.md)).

### KV Cache

Each token in context stores one key and one value vector per layer:

```
KV bytes per token = 2 × layers × kv_heads × head_dim × bytes_per_value
```

<!-- diagram: diagrams/11-kv-cache.mmd -->
```mermaid
flowchart TB
    T["each token in context"] --> L["every layer stores<br/>a key and a value vector"]
    L --> B["bytes per token =<br/>2 × layers × kv heads × head dim × bytes"]
    B --> E["illustrative: 128 KiB per token<br/>8,192 tokens ≈ 1 GiB"]
```

For an illustrative configuration with 32 layers, 8 key-value heads, a head dimension of 128, and 16-bit values: 2 × 32 × 8 × 128 × 2 = **131,072 bytes (128 KiB) per token**. A 4,096-token context needs 0.5 GiB; 8,192 tokens need **1 GiB** — per active request.

> **Clarification:** Many models share keys and values across groups of attention heads (grouped-query attention), which is why `kv_heads` can be smaller than the number of query heads. Exact numbers vary by model; the formula is what to remember.

### Cost

Hosted models are usually billed **per token**, often with different rates for input and output tokens.

```
cost per request = input_tokens × input_rate + output_tokens × output_rate
```

Because the full history is re-sent each turn, the input cost of a chat grows with its length. Trimming history, summarising old turns, and caching repeated prefixes (see [Caching §18](../../08-system-design/caching/README.md#18-ai-example)) are the main levers.

---

## 9. Advantages and Risks

**Advantages:**

* One model handles many tasks: explaining, summarising, translating, classifying, drafting.
* Natural-language interfaces lower the barrier for students and merchants.
* New features ship by changing prompts and data, often without new model training.
* Streaming makes multi-second work feel responsive.

**Risks:**

* **Hallucination:** fluent, confident, false statements — invented facts, citations, or policies.
* **Prompt injection:** text in user input or documents that hijacks instructions ([Prompt Engineering](../prompt-engineering/README.md)).
* **Non-determinism:** the same input can produce different output; tests must check properties, not exact strings.
* **Latency and cost:** seconds per answer and a bill that grows with usage and conversation length.
* **Privacy:** prompts may contain personal data that leaves your infrastructure.
* **Stale knowledge:** a model knows nothing after its training data was collected.
* **Bias and unsafe content:** output reflects patterns in training data and needs guardrails, especially for children.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

The backend (or a Kotlin Multiplatform shared module) must decide which history fits in the window. This version keeps the system prompt and the new question, then adds older turns newest-first until the budget is used up.

```kotlin
/** Who wrote a message in the conversation. */
enum class Role { SYSTEM, USER, ASSISTANT }

/** One chat message as the app stores it. */
data class Message(val role: Role, val text: String)

/** Rough estimate: about 4 characters per token for English text (approximate). */
fun estimateTokens(text: String): Int = (text.length + 3) / 4

/**
 * Chooses which messages to send so the request fits [contextWindow] tokens,
 * keeping [reservedForOutput] tokens free for the answer.
 * The system prompt and the new question are always kept; older turns are
 * added newest-first until the budget runs out.
 */
fun fitToContext(
    system: Message,
    history: List<Message>,
    question: Message,
    contextWindow: Int,
    reservedForOutput: Int,
): List<Message> {
    var budget = contextWindow - reservedForOutput -
        estimateTokens(system.text) - estimateTokens(question.text)
    require(budget >= 0) { "System prompt and question alone exceed the window" }

    val kept = ArrayDeque<Message>()
    for (message in history.asReversed()) {          // newest first
        val cost = estimateTokens(message.text)
        if (cost > budget) break                     // keep turns contiguous
        budget -= cost
        kept.addFirst(message)                       // restore chronological order
    }
    return listOf(system) + kept + question
}

fun main() {
    val system = Message(Role.SYSTEM, "You are EduVerse's tutor. Explain simply for a grade 8 student.")
    val history = listOf(
        Message(Role.USER, "What is a cell?"),
        Message(Role.ASSISTANT, "A cell is the smallest unit of life. Plants and animals are made of cells."),
        Message(Role.USER, "What is chlorophyll?"),
        Message(Role.ASSISTANT, "Chlorophyll is the green pigment in plant cells that absorbs light."),
    )
    val question = Message(Role.USER, "So how does photosynthesis work?")

    val request = fitToContext(system, history, question, contextWindow = 100, reservedForOutput = 40)
    request.forEach { println("${it.role} (${estimateTokens(it.text)}): ${it.text.take(24)}") }
    println("tokens sent: ${request.sumOf { estimateTokens(it.text) }}")
}
```

Output:

```
SYSTEM (16): You are EduVerse's tutor
USER (5): What is chlorophyll?
ASSISTANT (17): Chlorophyll is the green
USER (8): So how does photosynthes
tokens sent: 46
```

What happens internally:

* The budget starts at 100 − 40 − 16 − 8 = **36** tokens for history.
* Walking backwards, the chlorophyll answer (17) and question (5) fit, leaving 14. The cell answer needs 19, so the loop stops — the oldest turns are dropped.
* `break` (rather than `continue`) keeps the kept history **contiguous**, so the model never sees an answer without its question.
* `ArrayDeque.addFirst` is O(1), so the whole function is O(h) for *h* history messages.

> **Note:** A tiny window of 100 tokens keeps the example readable. Production code should use the model's real tokenizer (or the token counts the provider returns) and summarise dropped turns instead of discarding them.

---

## 11. Dart Example

LLM answers arrive as a stream of text chunks. Dart's `Stream` models this directly, and cancelling a subscription is how a "Stop" button saves tokens.

```dart
import 'dart:async';

/// The app's own boundary to a hosted model: a stream of text chunks.
abstract interface class ChatModel {
  Stream<String> streamAnswer(String question);
}

/// A stand-in model that emits chunks with a delay, like a real stream.
class FakeModel implements ChatModel {
  int produced = 0;

  @override
  Stream<String> streamAnswer(String question) async* {
    const chunks = ['Photo', 'synthesis', ' is how', ' plants', ' make', ' food.'];
    for (final chunk in chunks) {
      await Future<void>.delayed(const Duration(milliseconds: 10));
      produced++;
      yield chunk;
    }
  }
}

Future<void> main() async {
  final model = FakeModel();
  final answer = StringBuffer();

  // Render progressively: each chunk appends to what the user already sees.
  await for (final chunk in model.streamAnswer('Explain photosynthesis')) {
    answer.write(chunk);
  }
  print(answer);              // Photosynthesis is how plants make food.
  print(model.produced);      // 6

  // The user taps "Stop" after three chunks: cancelling the subscription
  // stops the generator, so no more chunks are produced (or paid for).
  final stopped = FakeModel();
  final partial = await stopped.streamAnswer('Explain photosynthesis').take(3).join();
  print(partial);             // Photosynthesis is how
  print(stopped.produced);    // 3
}
```

What happens internally:

* `async*` creates a **single-subscription stream**; the generator body runs only while someone listens.
* `take(3)` cancels its subscription after the third chunk. The generator is paused at `yield`, sees the cancellation, and exits — so `produced` stops at 3.
* `StringBuffer` appends in amortised O(1) per chunk, avoiding the O(n²) cost of rebuilding a long string on every chunk.
* In a real client, cancelling the stream closes the HTTP connection, which tells the backend to stop generating.

---

## 12. Android Example

A `ViewModel` owns the streaming request so it survives rotation, exposes the growing answer as `StateFlow`, and cancels generation when the user taps Stop or leaves the screen.

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

/** App-defined boundary to EduVerse's backend, which talks to the model. */
interface TutorBackend {
    /** Emits the answer as text chunks; completes when the model stops. */
    fun streamAnswer(question: String): Flow<String>
}

data class TutorUiState(
    val answer: String = "",
    val streaming: Boolean = false,
    val error: String? = null,
)

class TutorViewModel(private val backend: TutorBackend) : ViewModel() {
    private val _state = MutableStateFlow(TutorUiState())
    val state: StateFlow<TutorUiState> = _state.asStateFlow()
    private var job: Job? = null

    /** Starts a new answer, cancelling any answer still streaming. */
    fun ask(question: String) {
        job?.cancel()
        _state.value = TutorUiState(streaming = true)
        job = viewModelScope.launch {
            try {
                backend.streamAnswer(question).collect { chunk ->
                    _state.update { it.copy(answer = it.answer + chunk) }
                }
                _state.update { it.copy(streaming = false) }
            } catch (e: CancellationException) {
                throw e                                   // never swallow cancellation
            } catch (e: Exception) {
                _state.update { it.copy(streaming = false, error = "The tutor is unavailable. Try again.") }
            }
        }
    }

    /** "Stop generating": cancels collection, which closes the network stream. */
    fun stop() {
        job?.cancel()
        _state.update { it.copy(streaming = false) }
    }
}
```

What happens internally:

* `viewModelScope` is cancelled automatically in `onCleared()`, so leaving the screen stops the stream — no leaked connections.
* A cold `Flow` from the networking layer (for example, an OkHttp SSE reader wrapped in `callbackFlow`) closes its HTTP call in `awaitClose` when collection is cancelled.
* Rethrowing `CancellationException` keeps structured concurrency intact; swallowing it would leave the coroutine in a confused state.
* `it.answer + chunk` creates a new string per chunk. For typical answers (a few thousand characters) this is fine; for very long outputs, keep a `StringBuilder` in the ViewModel and publish snapshots.
* Compose collects `state` with `collectAsStateWithLifecycle()` and recomposes only the text as it grows.

---

## 13. Flutter Example

```dart
import 'dart:async';

import 'package:flutter/material.dart';

/// The app's own boundary to EduVerse's backend.
abstract interface class ChatModel {
  Stream<String> streamAnswer(String question);
}

/// Holds the streaming answer; widgets rebuild as chunks arrive.
class TutorController extends ChangeNotifier {
  TutorController(this._model);
  final ChatModel _model;
  StreamSubscription<String>? _sub;
  final _answer = StringBuffer();
  bool streaming = false;

  String get answer => _answer.toString();

  void ask(String question) {
    _sub?.cancel();
    _answer.clear();
    streaming = true;
    notifyListeners();
    _sub = _model.streamAnswer(question).listen(
      (chunk) {
        _answer.write(chunk);
        notifyListeners();
      },
      onError: (Object _) {
        _answer.write('\n\nThe tutor is unavailable. Try again.');
        _finish();
      },
      onDone: _finish,
    );
  }

  /// "Stop generating": cancelling the subscription closes the stream.
  void stop() {
    _sub?.cancel();
    _finish();
  }

  void _finish() {
    streaming = false;
    notifyListeners();
  }

  @override
  void dispose() {
    _sub?.cancel();
    super.dispose();
  }
}

class TutorAnswerView extends StatelessWidget {
  const TutorAnswerView({super.key, required this.controller});
  final TutorController controller;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: controller,
      builder: (context, _) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SelectableText(controller.answer),
          if (controller.streaming)
            TextButton(onPressed: controller.stop, child: const Text('Stop generating')),
        ],
      ),
    );
  }
}
```

What happens internally:

* The controller holds one `StreamSubscription`; asking a new question or disposing cancels the old one, so two answers never interleave.
* `notifyListeners()` per chunk schedules a rebuild of only the `ListenableBuilder` subtree. Flutter coalesces rebuilds to at most one per frame, so fast chunk rates don't cause extra frames.
* The same controller works with Provider or Riverpod by exposing it as a `ChangeNotifierProvider`.

---

## 14. iOS Example

The backend streams server-sent events. `URLSession.bytes(for:)` reads the response incrementally, and `AsyncThrowingStream` turns it into chunks the UI can consume.

```swift
import Foundation

/// One event from EduVerse's own backend: `data: {"delta":"..."}`.
struct AnswerDelta: Decodable { let delta: String }

struct TutorClient: Sendable {
    let endpoint: URL

    /// Streams answer chunks parsed from server-sent events.
    func streamAnswer(to question: String) -> AsyncThrowingStream<String, Error> {
        AsyncThrowingStream { continuation in
            let task = Task {
                do {
                    var request = URLRequest(url: endpoint)
                    request.httpMethod = "POST"
                    request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                    request.httpBody = try JSONEncoder().encode(["question": question])

                    let (bytes, response) = try await URLSession.shared.bytes(for: request)
                    guard (response as? HTTPURLResponse)?.statusCode == 200 else {
                        throw URLError(.badServerResponse)
                    }
                    for try await line in bytes.lines {          // one SSE line at a time
                        guard line.hasPrefix("data: ") else { continue }
                        let payload = line.dropFirst(6)
                        if payload == "[DONE]" { break }
                        let event = try JSONDecoder().decode(AnswerDelta.self, from: Data(payload.utf8))
                        continuation.yield(event.delta)
                    }
                    continuation.finish()
                } catch {
                    continuation.finish(throwing: error)
                }
            }
            continuation.onTermination = { _ in task.cancel() }   // consumer stopped → close the connection
        }
    }
}

@MainActor
final class TutorModel: ObservableObject {
    @Published private(set) var answer = ""
    @Published private(set) var isStreaming = false
    private var task: Task<Void, Never>?
    private let client: TutorClient

    init(client: TutorClient) { self.client = client }

    func ask(_ question: String) {
        task?.cancel()
        answer = ""
        isStreaming = true
        task = Task { [client] in
            do {
                for try await chunk in client.streamAnswer(to: question) {
                    answer += chunk                       // main actor: safe to publish
                }
            } catch is CancellationError {
            } catch {
                answer += "\n\nThe tutor is unavailable. Try again."
            }
            isStreaming = false
        }
    }

    func stop() { task?.cancel() }
}
```

What happens internally:

* `bytes.lines` decodes UTF-8 across chunk boundaries, so a multi-byte character split between network packets is reassembled correctly.
* Cancelling the consumer `Task` terminates the stream; `onTermination` cancels the inner task, and `URLSession` closes the connection.
* `TutorModel` is `@MainActor`, so `answer` is mutated on the main thread. The `Task` inherits the main actor, and only the network wait happens off it.
* `TutorClient` is a value type holding only a `URL`, so it is `Sendable` and can be captured safely.
* **ARC:** the `Task` closure uses `answer` and `isStreaming`, so it retains `self` until the stream ends. That's a temporary retain, not a permanent cycle — but if the screen can go away mid-answer, the owner should call `stop()` on teardown so the model (and the connection) is released promptly.

---

## 15. React Native Example

React Native's built-in `fetch` doesn't expose a streaming response body, but its `XMLHttpRequest` fires `onprogress` with a growing `responseText`. The hook parses new SSE lines on every progress event.

```ts
import { useCallback, useEffect, useRef, useState } from 'react';

/** Streams an answer from EduVerse's backend (server-sent events) over XMLHttpRequest. */
export function useTutorStream(endpoint: string) {
  const [answer, setAnswer] = useState('');
  const [streaming, setStreaming] = useState(false);
  const xhrRef = useRef<XMLHttpRequest | null>(null);

  const stop = useCallback(() => {
    xhrRef.current?.abort();          // closes the connection; the backend stops generating
    xhrRef.current = null;
    setStreaming(false);
  }, []);

  const ask = useCallback((question: string) => {
    xhrRef.current?.abort();
    setAnswer('');
    setStreaming(true);

    const xhr = new XMLHttpRequest();
    xhrRef.current = xhr;
    let parsed = 0;                   // characters of responseText already consumed
    let partial = '';                 // an incomplete last line, kept for the next event

    xhr.open('POST', endpoint);
    xhr.setRequestHeader('Content-Type', 'application/json');
    xhr.onprogress = () => {
      const text = xhr.responseText;
      const lines = (partial + text.slice(parsed)).split('\n');
      parsed = text.length;
      partial = lines.pop() ?? '';
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const payload = line.slice(6);
        if (payload === '[DONE]') continue;
        const { delta } = JSON.parse(payload) as { delta: string };
        setAnswer((prev) => prev + delta);
      }
    };
    xhr.onloadend = () => {
      if (xhrRef.current === xhr) {
        xhrRef.current = null;
        setStreaming(false);
      }
    };
    xhr.send(JSON.stringify({ question }));
  }, [endpoint]);

  useEffect(() => () => xhrRef.current?.abort(), []);   // cleanup: abort on unmount

  return { answer, streaming, ask, stop };
}
```

What happens internally:

* The **native** networking module (OkHttp on Android, `NSURLSession` on iOS) receives bytes and sends incremental text to JavaScript; the bytes live in the **native heap** until they cross the bridge.
* `responseText` and the accumulated `answer` live in the **JS heap** (Hermes). Only the unparsed tail (`text.slice(parsed)`) is split per event, so parsing cost is proportional to new data.
* `partial` holds a line cut in half by a network packet until the rest arrives.
* The `useEffect` cleanup aborts the request on unmount, so a student leaving the screen doesn't keep paying for tokens.
* Functional `setAnswer((prev) => …)` avoids stale closures when many chunks arrive between renders; React batches the updates.

---

## 16. FinTech Example

### PayFlow's Support Assistant

PayFlow lets support agents ask, *"Summarise this dispute and draft a reply to the merchant."*

| Rule | Why |
| ---- | --- |
| The LLM **drafts**; a human sends | Generated text can be wrong; replies carry legal weight |
| Amounts, dates, and statuses are **inserted from the ledger**, not generated | A model can invent or mistype numbers |
| Card numbers, UPI IDs, and phone numbers are **redacted** before the prompt | Minimises personal data sent to the model provider |
| The model never calls payment APIs directly | Money movement stays behind deterministic, audited services ([Agents](../agents/README.md) covers tool permissions) |
| Every generation is logged with prompt and model version | Disputes need an audit trail |

### Explaining Error Codes

Merchants see codes such as `BANK_DECLINED_51`. A low-temperature prompt that contains PayFlow's official error-code table produces a plain-language explanation and next steps. The table, not the model's training data, is the source of truth — the model only rephrases it.

> **Note:** Treat LLM output in a payments flow like user input: validate it, never execute it, and never let it decide whether a payment succeeds.

---

## 17. EdTech Example

### EduVerse's AI Tutor

| Concern | Design |
| ------- | ------ |
| Perceived speed | Stream tokens; show a typing indicator until the first token |
| Accuracy | Ground answers in the lesson text ([RAG](../rag/README.md)); say "I'm not sure" when it's missing |
| Age-appropriateness | System prompt rules plus an output safety filter on the backend |
| Academic honesty | Hint mode for assignments: guide with questions instead of giving final answers |
| Cost | Per-student daily token budget; trim history; cap answer length |
| Offline | Show cached explanations; queue the question; consider a small on-device model ([On-Device AI](../on-device-ai/README.md)) |

### Budget Arithmetic (Illustrative)

If a student asks 20 questions a day, each with about 1,500 input tokens and 300 output tokens, that's 30,000 input and 6,000 output tokens per student per day. Multiply by the number of daily active students and the provider's rates to get the bill. Trimming the average prompt from 1,500 to 1,000 tokens cuts input cost by a third.

---

## 18. AI Example

### A Model Gateway

Every AI feature in this volume calls a model. Instead of each feature calling providers directly, a **model gateway** on the backend handles every call.

<!-- diagram: diagrams/12-gateway.mmd -->
```mermaid
flowchart TB
    App["mobile apps"] --> G["model gateway"]
    G --> A["auth · per-user limits"]
    G --> C["prompt templates · safety"]
    A ~~~ R["route: small or large model<br/>fallback provider"]
    C ~~~ O["usage, latency, cost logs"]
    G --> R
    G --> O
```

| Gateway responsibility | Benefit |
| ---------------------- | ------- |
| Holds provider credentials | Keys never ship in apps |
| Per-user and per-feature limits | Abuse and runaway cost are contained |
| Prompt templates by version | Prompts change without an app release |
| Routing | Easy questions go to a small, cheap model; hard ones to a larger model |
| Fallback | If one provider is down or slow, route to another ([Reliability](../../08-system-design/reliability/README.md)) |
| Caching | Exact and semantic caches for repeated questions ([Caching](../../08-system-design/caching/README.md#18-ai-example)) |
| Logging and evaluation | Token usage, latency, model version, and quality sampling per request |

> **Note:** The gateway should expose a small, app-specific API (`POST /tutor/answer`), not a generic "send any prompt" endpoint. A generic endpoint turns your API key into a free model for anyone who finds it.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing an assistant feature inside a large app, you would stream answers, measure time to first token separately from total time, and route simple requests to a smaller model. |
| **Stripe** | If designing a developer-docs assistant, you would ground answers in the official API reference and keep generated code clearly marked as a suggestion. |
| **Razorpay** | If designing a merchant support assistant, you would redact payment identifiers before prompts and insert amounts from the ledger, not from generated text. |
| **PhonePe** | If designing multilingual help, you would budget for higher token counts in Indic scripts and measure them with the real tokenizer. |
| **Physics Wallah** | If designing a doubt-solving tutor, you would stream answers, cap length per question, and enforce a per-student daily token budget. |
| **Teachmint** | If designing teacher tools such as quiz generation, you would keep a human review step before content reaches students. |

---

## 20. Architecture Insight

A Staff Engineer treats the LLM as an **unreliable, expensive, slow dependency** and designs everything around it to be reliable, cheap, and fast-feeling.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Model size | Larger — better answers, slower, costlier | Smaller — faster, cheaper, more mistakes |
| Temperature | Low — consistent, factual | High — varied, creative, riskier |
| Context | More history and documents — better grounding | Less — faster and cheaper |
| Delivery | Wait for full answer — simple | Stream — fast-feeling, more client code |
| Placement | Hosted — most capable | On device — private, offline, limited |

How experienced teams apply this:

* **Never ship provider keys in apps.** Put a gateway in front of every model call.
* **Stream by default** and treat cancellation as a first-class, cost-saving action.
* **Version prompts and models** together and log both with every response.
* **Budget tokens** per request, per user, and per feature, and alert on spend like any SLO.
* **Validate output** before acting on it; never let generated text move money or change grades.

Experienced engineers ask:

> "If the model is wrong, slow, or down for an hour, what does the user see — and what does it cost us?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse wants to launch the AI tutor quickly. A developer suggests calling the model provider's HTTP API directly from the app, with the API key stored in the app's build config.

**Should the team:**

* **Option A** — Call the provider directly from the app with an embedded key?
* **Option B** — Route every call through an EduVerse backend gateway that holds the key, builds prompts, enforces limits, and streams the answer back?

<!-- diagram: diagrams/13-key-decision.mmd -->
```mermaid
flowchart TB
    Start["AI tutor needs<br/>a hosted model"] --> A
    Start --> B
    subgraph A["Option A — call the model from the app"]
        A1["API key ships in the app"] --> A2["key extracted · no limits<br/>prompts frozen per release"]
    end
    subgraph B["Option B — backend gateway"]
        B1["app calls EduVerse backend"] --> B2["key stays server-side<br/>limits · routing · logs"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is quick to build, but anything shipped in an app binary can be extracted — obfuscation only slows attackers down. Once the key leaks, anyone can run unlimited requests on EduVerse's bill. There's no per-student limit, no way to change the prompt without an app release, no central logging, and no way to switch providers when one is down.

Option B adds one network hop and a backend service. In return, the key never leaves the server, every request is authenticated and rate-limited per student, prompts and models can change instantly, usage is logged for cost and safety review, and the gateway can route, cache, and fail over. The extra hop adds milliseconds to a request that takes seconds.

Production apps choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| *Attention Is All You Need* (Vaswani et al., 2017) | The paper that introduced the Transformer |

---

## Chapter Summary

* An LLM predicts the next token given all previous tokens; generation repeats that one token at a time.
* Text is split into tokens; context limits, cost, and speed are all measured in tokens.
* Transformer layers use attention so each token can draw on relevant earlier tokens; attention is causal in text generation.
* Temperature, top-k, and top-p control how the next token is sampled; outputs should be treated as non-deterministic.
* Latency ≈ time to first token + output tokens × per-token time, so streaming and short answers matter.
* Weights and the KV cache dominate memory; both scale with model size and context length.
* Keep keys on the server behind a model gateway with limits, routing, logging, and fallback.
* Treat output as untrusted: ground it, validate it, and never let it move money on its own.

**Next chapters:** [Prompt Engineering](../prompt-engineering/README.md) · [Embeddings](../embeddings/README.md) · [On-Device AI](../on-device-ai/README.md)

# Large Language Models — Interview Questions

## Beginner

1. What is a large language model?
2. What is a token, and why do engineers care about token counts?
3. What is a context window?
4. What does temperature control?
5. What is a hallucination?

## Intermediate

1. Walk through what happens inside a model from input text to the next token.
2. Explain attention at a conceptual level, and why it is causal in text generation.
3. Why should a mobile app stream LLM responses, and how does it do so?
4. What are prefill and decode, and how do they affect latency?
5. Why does a long chat get slower and more expensive per turn?

## Senior

1. What is the KV cache, and how do you estimate its memory?
2. How would you implement "Stop generating" correctly on Android and iOS?
3. Why must provider API keys never ship in a mobile app, and what replaces them?
4. How do you test and monitor a feature whose output is non-deterministic?
5. How do you control LLM cost in a consumer app with millions of users?

## Staff Engineer

1. Design a model gateway used by every AI feature in EduVerse and PayFlow.
2. Your tutor's p95 time to first token doubled overnight. How do you investigate?
3. How would you roll out a new model version to the AI tutor safely?

---

# Model Interview Answers

## Beginner

### Q1. What is a large language model?

**Answer**

A large language model is a neural network trained on very large amounts of text to predict the next piece of text given everything before it. It generates answers by predicting one token, appending it, and predicting again. Further training on instructions and human preferences makes it behave like a helpful assistant. It stores patterns, not documents, so it can sound confident while being wrong.

---

### Q2. What is a token, and why do engineers care about token counts?

**Answer**

A token is the unit of text a model reads and writes — often a whole common word or a piece of a rarer word. A tokenizer converts text into token IDs before the model sees it. Context limits, pricing, and generation speed are all measured in tokens, so token counts decide whether a prompt fits, what a request costs, and how long an answer takes. Different languages and content (code, numbers, Indic scripts) can use very different numbers of tokens for the same meaning.

---

### Q3. What is a context window?

**Answer**

The context window is the maximum number of tokens a model can handle in one request, counting both the prompt and the generated output. Everything the model knows about the conversation — instructions, history, documents, and the question — must fit inside it. The model has no memory between requests, so apps re-send the relevant history each time. When a conversation grows too long, older turns must be trimmed or summarised.

---

### Q4. What does temperature control?

**Answer**

Temperature controls how random the choice of the next token is. The model's scores are divided by the temperature before being turned into probabilities: a low temperature makes the most likely token even more likely, giving predictable output, while a high temperature spreads probability out, giving more varied but riskier output. Factual tasks use low temperatures; brainstorming uses higher ones. Even at temperature 0, outputs may differ slightly between calls.

---

### Q5. What is a hallucination?

**Answer**

A hallucination is output that sounds fluent and confident but is false — an invented fact, citation, policy, or number. It happens because the model generates likely-sounding text rather than looking facts up. Apps reduce it by grounding answers in trusted documents, asking the model to say when it doesn't know, and validating output. Anything important, such as amounts or grades, should come from a trusted system, not from generated text.

---

## Intermediate

### Q1. Walk through what happens inside a model from input text to the next token.

**Answer**

The tokenizer converts text into token IDs. Each ID selects a vector from an embedding table, with position information added. The vectors pass through a stack of transformer layers; each layer applies attention, which mixes in information from earlier tokens, then a feed-forward network that transforms each token's vector. The final vector at the last position is projected into one logit per vocabulary token. Softmax (with temperature) converts logits into probabilities, and a sampler — possibly limited by top-k or top-p — picks the next token, which is appended to the input for the next step.

---

### Q2. Explain attention at a conceptual level, and why it is causal in text generation.

**Answer**

For each token, the model computes a query, a key, and a value vector. The token's query is compared with the keys of other tokens using dot products; softmax turns those scores into weights, and the token's new representation is the weighted sum of their values. This lets "it" in "the leaf absorbs light because it is green" draw information from "leaf". In generation, attention is causal — each token may only attend to earlier tokens — because when producing token *k* the later tokens don't exist yet, and training must match that. Attention over *n* tokens costs O(n²) during prefill, which is why long prompts are expensive.

---

### Q3. Why should a mobile app stream LLM responses, and how does it do so?

**Answer**

Generation takes seconds because output tokens are produced one at a time, but the first token is ready much sooner. Streaming shows text as it's generated, so perceived latency becomes the time to first token instead of the total time, and users can stop an answer they don't need. The backend forwards tokens as server-sent events or chunked HTTP; the app reads the response incrementally — `URLSession.bytes` on iOS, a `Flow` over an SSE reader on Android, a Dart `Stream` in Flutter, and `XMLHttpRequest.onprogress` in React Native — and appends chunks to the UI. Clients must handle partial lines and UTF-8 characters split across chunks.

---

### Q4. What are prefill and decode, and how do they affect latency?

**Answer**

Prefill processes all prompt tokens in one parallel pass and builds the KV cache; it ends with the first output token, so it largely determines time to first token, which grows with prompt length. Decode then generates tokens one at a time, each step attending to the cached keys and values; its per-token time is mostly set by model size and hardware memory bandwidth. Total latency is roughly TTFT plus output tokens times per-token time. To speed up a feature: shorten prompts to cut TTFT, and cap answer length to cut decode time.

---

### Q5. Why does a long chat get slower and more expensive per turn?

**Answer**

The model has no memory between requests, so each turn re-sends the system prompt and the conversation history. As the conversation grows, every request carries more input tokens: prefill takes longer (raising time to first token), and input-token charges grow with each turn. Eventually the history no longer fits in the context window. Apps trim old turns, summarise them into a short memory, or retrieve only relevant earlier messages, and providers may cache repeated prefixes to reduce the cost.

---

## Senior

### Q1. What is the KV cache, and how do you estimate its memory?

**Answer**

During generation, each layer computes a key and a value vector for every token. The KV cache stores them so each new token only computes its own and attends to the cached ones, reducing a decode step from recomputing O(n²) attention to O(n). Memory per token is `2 × layers × kv_heads × head_dim × bytes_per_value`; for an illustrative 32-layer model with 8 KV heads, head dimension 128, and 16-bit values that's 128 KiB per token, or about 1 GiB at 8,192 tokens. It's held per active request, so on servers it limits concurrency, and on devices it competes with the app for RAM. Grouped-query attention, quantized caches, and shorter contexts reduce it.

---

### Q2. How would you implement "Stop generating" correctly on Android and iOS?

**Answer**

Stopping must cancel the network stream, not just hide the text, so the backend stops generating and billing. On Android, run collection in `viewModelScope.launch`, keep the `Job`, and call `cancel()` on Stop; the SSE `callbackFlow` closes its OkHttp call in `awaitClose`, and `viewModelScope` cancels automatically when the screen's ViewModel is cleared. Always rethrow `CancellationException`. On iOS, keep the consuming `Task`, call `cancel()`, and have the `AsyncThrowingStream` set `onTermination` to cancel the inner task so `URLSession` closes the connection. The backend must detect client disconnects and cancel the upstream model request. Verify with network logs and backend metrics that cancelled requests stop consuming tokens.

---

### Q3. Why must provider API keys never ship in a mobile app, and what replaces them?

**Answer**

Anything in an app binary or its network traffic can be extracted with decompilers or a proxy; obfuscation and certificate pinning only slow attackers down. A leaked provider key gives unlimited access billed to you, with no per-user limits and no way to revoke it without breaking every installed app. The replacement is a backend gateway: the app authenticates with its normal user session, calls a narrow feature endpoint such as `POST /tutor/answer`, and the gateway holds the key, builds prompts, enforces per-user quotas, logs usage, and can rotate keys or switch providers instantly. Avoid exposing a generic "send any prompt" endpoint, which recreates the same problem.

---

### Q4. How do you test and monitor a feature whose output is non-deterministic?

**Answer**

Test properties rather than exact strings. Unit-test the deterministic parts — prompt building, context trimming, parsing, streaming and cancellation — with a fake model behind the app's own interface. Build an evaluation set of representative inputs with expected properties (contains the right fact, under 120 words, refuses unsafe requests, valid JSON) and score each prompt or model change against it, using automated checks and sampled human or model-graded review. In production, log prompt version, model version, token usage, latency, and user feedback (thumbs down, regenerate, stop rates), and sample conversations for quality review. Treat a drop in eval scores or a spike in negative feedback like a failing test.

---

### Q5. How do you control LLM cost in a consumer app with millions of users?

**Answer**

Cost is tokens times rates, so reduce tokens and route wisely. Trim and summarise history, retrieve only relevant documents, keep system prompts lean, and cap output length. Route simple requests to smaller, cheaper models and reserve large models for hard ones. Cache exact repeats and, carefully, semantically similar questions; use provider prefix caching for shared prompts. Enforce per-user and per-feature budgets at the gateway, cancel generations when users stop or leave, and consider on-device models for frequent simple tasks. Track cost per active user and per feature as metrics with alerts, and review the top consumers weekly.

---

## Staff Engineer

### Q1. Design a model gateway used by every AI feature in EduVerse and PayFlow.

**Answer**

The gateway is the only service holding provider credentials. Apps call feature-specific endpoints authenticated with user sessions; each feature has a registered configuration: prompt template version, allowed models, max input and output tokens, temperature, safety policy, and budget. The gateway builds the prompt, redacts personal data according to the feature's policy (strict for PayFlow), routes to a model by feature and difficulty, streams responses, and propagates client cancellation upstream. It enforces per-user, per-feature, and global token budgets, applies timeouts with fallback to another model or provider, and supports exact and semantic caching where safe. Every request emits a trace and a usage record: feature, prompt and model version, tokens, TTFT, total latency, outcome, and cost. SLOs cover availability, p95 TTFT, and error rate per feature; dashboards show spend per feature and per active user. Changes to prompts or models roll out via feature flags with percentage ramps and evaluation gates.

---

### Q2. Your tutor's p95 time to first token doubled overnight. How do you investigate?

**Answer**

First, scope it with traces and metrics: all regions, platforms, and app versions, or a slice? Split TTFT into gateway time, queueing at the provider, and prefill. Then check what changed: a prompt-template deploy (longer system prompt or more retrieved documents raises prefill time — compare prompt-token distributions before and after), a model or provider change, routing rules, cache hit rate (a semantic-cache or prefix-cache regression), or traffic shape (an exam-night spike causing provider queueing or rate limiting). Check provider status and error codes for throttling. Mitigate quickly by rolling back the suspected change via its flag, reducing retrieved context, or shifting traffic to a fallback model. Afterwards, add an alert on p95 TTFT and on prompt-token size per feature, and gate prompt changes on a latency check in evaluation.

---

### Q3. How would you roll out a new model version to the AI tutor safely?

**Answer**

Pin model and prompt versions together, since a prompt tuned for one model may behave differently on another. Run the candidate offline against the evaluation set — accuracy against lesson content, refusal behaviour, age-appropriateness, format compliance, length, latency, and cost per answer — and fix regressions before any traffic. Shadow-test by sending a sample of real (redacted) requests to both models and comparing outputs without showing the new ones. Then ramp through the gateway's feature flag: internal users, 1%, 5%, 25%, 100%, comparing per-cohort metrics — thumbs down, regenerate and stop rates, safety-filter triggers, TTFT, and cost. Define automatic rollback thresholds, keep the old model available during the ramp, and record the version in every log line so incidents can be attributed.

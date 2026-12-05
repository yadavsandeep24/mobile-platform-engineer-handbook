# AI Tutor — Interview Questions

## Beginner

1. What is an AI tutor, and how is it different from a general chatbot?
2. Why shouldn't an AI tutor simply give students the answers?
3. What is a hallucination, and why does it matter for a tutor?
4. Why do AI tutors stream their replies?
5. Why must an AI tutor for children avoid collecting personal information?

## Intermediate

1. How does retrieval-augmented generation make a tutor's answers more reliable?
2. How do you fit instructions, retrieved content and conversation history into a limited context window?
3. How would you implement different tutor behaviour for practice, homework and graded tests?
4. Why give the model tools such as a calculator, and how does tool use work?
5. How do you stream a reply to a mobile app and let the student stop it?

## Senior

1. Design the safety architecture for an AI tutor used by students aged 10–18.
2. How do you stop students from talking the tutor into giving homework answers?
3. How would you evaluate a new model version before switching the tutor to it?
4. How do you control the cost of an AI tutor at scale?
5. How should the tutor behave when a student is offline or on a very slow network?

## Staff Engineer

1. Design EduVerse's AI tutor platform end to end.
2. Define the metrics and SLOs for the AI tutor, and how you'd monitor them.
3. How would you roll out the AI tutor to schools, given teacher, parent and regulatory concerns?

---

# Model Interview Answers

## Beginner

### Q1. What is an AI tutor, and how is it different from a general chatbot?

**Answer**

An AI tutor is a learning assistant built on a large language model that helps students understand their lessons. Unlike a general chatbot, it's grounded in the student's own course content, follows teaching rules such as giving hints before answers, changes behaviour by mode (practice, homework, tests), uses tools for exact maths, and has extra safety and privacy protections for children. The model is one part of a larger system that controls what it sees and what it may do.

---

### Q2. Why shouldn't an AI tutor simply give students the answers?

**Answer**

Students learn by doing the thinking themselves. If the tutor hands over complete solutions, homework gets done but understanding doesn't grow, and tests reveal the gap. Asking what the student tried, then giving nudges and hints step by step, keeps them working while still unblocking them. Full solutions can be useful in practice mode after real attempts, as worked examples to learn from.

---

### Q3. What is a hallucination, and why does it matter for a tutor?

**Answer**

A hallucination is when a language model states something false with confidence — a wrong formula, a made-up fact or an incorrect calculation. For a tutor this is serious, because students trust it and may learn the mistake. Tutors reduce hallucinations by retrieving the course's own content, citing sources, using tools for calculations, and testing answers against known-correct question sets.

---

### Q4. Why do AI tutors stream their replies?

**Answer**

Language models generate text one token at a time, so a full reply can take several seconds. Streaming sends each piece to the app as soon as it's generated, so the student starts reading within a second or two instead of staring at a spinner. It also lets the student stop a reply they don't need, which saves time and cost.

---

### Q5. Why must an AI tutor for children avoid collecting personal information?

**Answer**

Children may share names, schools, addresses or private worries without realising the risks. Collecting or sending that information to a model creates privacy and safety risks if it's stored, leaked or misused, and laws in many countries strictly limit processing children's data. The tutor should never ask for personal details, should redact them before the model sees a message, and should keep conversations only as long as the school's policy allows.

---

## Intermediate

### Q1. How does retrieval-augmented generation make a tutor's answers more reliable?

**Answer**

Before the model answers, the system embeds the question, searches an index of the course's chunks (lesson text, transcripts, worked examples) and adds the most relevant passages to the prompt. The model then explains using that material, in the teacher's notation and at the right level, and can cite the source, such as "Lesson 4 at 06:42". Filtering by the student's pinned course version and unlocked lessons keeps answers consistent with what they've been taught. Retrieval with an approximate nearest-neighbour index is sub-linear in the number of chunks.

---

### Q2. How do you fit instructions, retrieved content and conversation history into a limited context window?

**Answer**

Pack by priority under a token budget. Always include the system instructions, mode policy and the question. Then add retrieved chunks greedily by relevance up to a chunk cap, skipping any that don't fit. Then add conversation turns newest first while they fit, stopping at the first that doesn't so history stays contiguous, and replace older turns with a short summary. In the chapter's example, 680 mandatory tokens, 1,850 of chunks and 1,350 of history use 3,880 of 4,000. Packing costs O(c log c + h).

---

### Q3. How would you implement different tutor behaviour for practice, homework and graded tests?

**Answer**

Make the mode part of the session, set by the app from context (practice screen, an assignment, an active quiz) and verified on the server. Each mode has a policy: practice allows the full hint ladder including full solutions after attempts; homework caps help at worked steps; graded tests disable the tutor for that quiz. Enforce it in three places: application code tracks the hint level and refuses to escalate beyond the cap, the prompt tells the model the current maximum level, and output checks catch replies that exceed it. Teachers can adjust the homework cap per assignment.

---

### Q4. Why give the model tools such as a calculator, and how does tool use work?

**Answer**

Language models predict text and can make arithmetic or algebra mistakes, which a tutor can't afford. With tool use, the system describes available functions (calculator, answer checker, retrieval) to the model; the model returns a structured request to call one; the server executes it and sends the exact result back; the model then explains using that result. The tools run under the server's control with scoped permissions — for example, the answer checker can say right or wrong without revealing the key.

---

### Q5. How do you stream a reply to a mobile app and let the student stop it?

**Answer**

Use server-sent events over HTTP or a WebSocket. The app appends chunks to a buffer (StringBuilder, StringBuffer or an array) and updates the UI a few times per second rather than per token. On Android, collect a `Flow` in `viewModelScope` and cancel the `Job` on Stop; on iOS, iterate `URLSession.bytes(for:).lines` inside a `Task` and cancel it on termination; in Flutter, cancel the `StreamSubscription`; in React Native, close the WebSocket or send a stop message, and clean up in `useEffect`. Cancelling closes the stream so the server stops generating, saving tokens.

---

## Senior

### Q1. Design the safety architecture for an AI tutor used by students aged 10–18.

**Answer**

Layer independent defences. At the gateway: authentication, age-appropriate policy per tenant, rate limits. Before the model: classifiers for self-harm, abuse and other harmful content, and redaction of personal data. In the prompt: a tutor persona restricted to learning, with no companion or romantic role-play. After the model: output classifiers and policy checks, replacing unsafe replies with safe ones. For risk disclosures: a supportive response pointing to trusted adults and helplines, and the school's safeguarding process (for example alerting a designated staff member), designed with child-safety experts. Keep minimal, access-controlled safety logs, red-team regularly, and monitor flag rates.

---

### Q2. How do you stop students from talking the tutor into giving homework answers?

**Answer**

Don't rely on the model's willingness. Track the hint level in application code and only allow escalation after genuine attempts, capped by the mode; pass the current maximum level to the model each turn. Run output checks that detect complete solutions to the assigned question (for example by comparing with the known answer or detecting final-answer patterns) and replace or trim them. Never put homework answer keys in the prompt. Test with an answer-leak red-team set covering pressure tactics ("my teacher said it's fine", role-play, splitting the question), and track leak reports from teachers in production.

---

### Q3. How would you evaluate a new model version before switching the tutor to it?

**Answer**

Run the full evaluation suite with the new model and the current prompt: golden questions per subject for correctness, a pedagogy rubric (asking before telling, respecting hint levels, using course notation), answer-leak tests, a red-team safety set, grounding and citation checks, and quality across languages. Use automated graders and rubric-based model graders, with teacher spot checks. Compare against the current model on cost and latency too. If thresholds pass, roll out gradually — shadow traffic, then a small percentage of sessions — while monitoring safety flags, thumbs-down rates and leak reports, with instant rollback by version pin.

---

### Q4. How do you control the cost of an AI tutor at scale?

**Answer**

Model it per session: turns × (input tokens + output tokens) × price, times sessions per day. Reduce input tokens with lean prompts, capped retrieved context and summarised history; reduce output tokens with length guidance and Stop that actually cancels generation. Route by task: small models for classification and intent, larger ones only for tutoring replies. Cache embeddings and reuse retrieval within a session. Set per-student and per-school daily limits with friendly messages. Monitor cost per session and per active student by tenant, and alert on anomalies such as abuse or runaway loops.

---

### Q5. How should the tutor behave when a student is offline or on a very slow network?

**Answer**

Offline, the app can queue the question in its outbox and show "I'll answer when you're back online", or, on capable devices, use a small on-device model for simple explanations grounded in downloaded lesson text. On slow networks, keep requests small, stream so the first words appear quickly, retry with backoff, and let the student keep reading lesson content while waiting. Never lose the question: it's saved locally first. The app should show clearly whether an answer came from the on-device model or the full tutor.

---

## Staff Engineer

### Q1. Design EduVerse's AI tutor platform end to end.

**Answer**

**Clients:** entry points from lessons, video moments, practice and homework; streaming UI with Stop; offline queue and optional on-device model.

**Gateway:** auth, tenant policy, mode resolution, rate and cost limits.

**Pipeline:** input safety and redaction; version-aware retrieval over course chunks in a vector index; prompt packer with budgets; model router (small for classification, larger for tutoring); tools (calculator, answer checker, retrieval); output safety and policy checks; streaming responses.

**State:** sessions and redacted turns with hint levels and citations; policies per tenant and assignment; minimal safety events.

**Teacher and parent surfaces:** controls and aggregated insights.

**Evaluation and ops:** golden, pedagogy, leak and red-team suites gating every change; dashboards for latency, cost, safety and satisfaction.

**Privacy:** minimal data, retention per school policy, no training on student conversations without explicit agreement.

---

### Q2. Define the metrics and SLOs for the AI tutor, and how you'd monitor them.

**Answer**

**Experience SLOs:** for example time to first token at p95 under a target on 4G, and request success rate above a high threshold, measured from client telemetry and server traces.

**Quality metrics:** golden-set correctness and pedagogy scores per release; thumbs-down rate; citation validity rate.

**Integrity and safety:** answer-leak reports per 1,000 homework sessions (target near zero), safety flag rates by category, time to handle safeguarding alerts.

**Learning outcomes:** improvement on related quiz questions after tutor sessions, compared with similar students who didn't use it.

**Cost:** cost per session and per active student, by tenant.

Monitor with dashboards and alerts on SLO burn rates, sudden changes after model or prompt updates, and per-school anomalies; review a sample of conversations (with appropriate access controls) weekly with teachers.

---

### Q3. How would you roll out the AI tutor to schools, given teacher, parent and regulatory concerns?

**Answer**

Start with a privacy and safety review: data flows, providers and regions, retention, consent and safeguarding processes, reviewed with legal counsel and child-safety experts for each market. Pilot with a few schools where teachers opt in, in practice mode first, then homework with conservative hint caps; graded tests always disabled. Give teachers controls and visibility, and parents clear information and settings. Publish how the tutor works and what data it uses. Measure learning outcomes, leak reports, safety flags and teacher satisfaction before expanding by school, grade and subject. Keep a kill switch per tenant and a version pin for instant rollback, and repeat evaluations whenever models change.

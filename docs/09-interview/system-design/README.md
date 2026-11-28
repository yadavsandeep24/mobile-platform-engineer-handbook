# System Design Interviews

> **Volume 9 – Interview**
>
> *"There is no right design. There's a design whose trade-offs you chose on purpose."*

---

## 1. Introduction

EduVerse is interviewing a senior mobile engineer. The prompt is one line:

> *"Design offline quizzes for EduVerse."*

**Candidate A** goes straight to the whiteboard and draws a load balancer, an API gateway, five microservices, a Kafka queue and a sharded database. Forty minutes later, the phone is a small box in the corner labelled "app", and the question of what happens when a student answers a quiz on a bus with no signal hasn't come up.

**Candidate B** spends the first eight minutes asking questions. How long might students be offline — a train ride, or a week in a village with no coverage? Can a quiz be answered on two devices? Is the score computed on the phone or the server? How many students, on what phones? Then they sketch the **client**: a local database as the source of truth, a repository, a sync engine with an outbox, and an API that accepts idempotent submissions. They spend the deep-dive on what could lose a student's answers, and finish with the metrics that would show the design working in production.

<!-- diagram: diagrams/01-two-approaches.mmd -->
```mermaid
flowchart TB
    Q["Design offline quizzes<br/>for EduVerse"]
    Q --> A["Candidate A<br/>draws load balancers<br/>and microservices"]
    Q --> B["Candidate B<br/>asks who, how many,<br/>offline how long?"]
    A --> AR["Never reaches the phone ·<br/>offline sync unsolved"]
    B --> BR["Client architecture, sync,<br/>conflicts, metrics"]
```

Both candidates know what a load balancer is. Candidate B designed **the system the interviewer asked about** — and showed how they handle ambiguity, which is most of what this round measures.

A **system design interview** gives you an open-ended problem ("design X") and 45–60 minutes to produce a design and defend its trade-offs. For mobile engineers, it's usually a **mobile system design** round: the focus is the client — its architecture, data, offline behaviour, sync, performance and API contract — with enough backend to make the design work.

This chapter builds on [Big O](../../01-computer-science-foundations/04-big-o/README.md) for estimates, [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md) for on-device storage and [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) for sync and retries.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what a system design round measures and how mobile system design differs from backend design.
* Apply a seven-step framework, from requirements to operations.
* Separate functional and non-functional requirements, and state scope out loud.
* Make back-of-the-envelope estimates for traffic and on-device storage.
* Design a local-first client architecture with a sync engine and an outbox.
* Discuss idempotency, retries, pagination, real-time channels and conflict resolution.
* Defend a trade-off clearly and adapt the design when the interviewer changes a constraint.

---

## 2. Why Do Companies Run System Design Rounds?

### Coding Isn't Designing

A coding round has a precise problem and a correct answer. Real engineering work rarely does. A senior engineer's job is to turn a vague goal ("students should be able to take quizzes offline") into a design that a team can build, that survives real-world conditions, and whose costs are understood.

The system design round tests exactly that:

* **Handling ambiguity** — asking the questions that change the design.
* **Breadth** — knowing the building blocks: storage, caching, networking, queues, sync.
* **Trade-offs** — seeing that every choice has a cost and choosing deliberately.
* **Communication** — leading a technical discussion with a stakeholder.

That's why system design rounds usually carry more weight the more senior the role, and many companies don't use them for junior roles at all.

### Mobile System Design Is Its Own Round

Classic system design questions ("design a URL shortener") focus on servers. Mobile system design moves the centre of gravity to the device:

| Backend design focuses on | Mobile design focuses on |
| ------------------------- | ------------------------ |
| Horizontal scaling, sharding, load balancing | Client architecture: layers, state, navigation |
| Database choice and replication | Local storage, caching and the source of truth |
| Throughput and server latency | Perceived latency: what the user sees while waiting |
| Server failures | Offline, flaky networks, process death |
| Deploying instantly | Old app versions in the field for years; API compatibility |
| Server cost | Battery, data usage, memory and app size |

> **Note:** Interviewers vary. Some want an almost purely client design; others want you to sketch the backend too. Ask early: "Should I focus on the mobile client, or do you want me to cover the backend as well?"

---

## 3. Problem Statement

> **How can an engineer turn a one-line, ambiguous prompt into a defended design for a mobile system in under an hour?**

### EduVerse

Students use EduVerse on low-end phones with unreliable networks. Every feature — quizzes, assignments, video lessons, attendance, the AI tutor — must decide what works offline, how data syncs, and what happens when two devices disagree. A design that loses a student's submitted answers is a failure no matter how elegant its server tier is.

### PayFlow

PayFlow's checkout must never charge twice and never lose track of a payment, even if the network drops mid-request, the app is killed, or the bank responds after the client gave up. Its designs revolve around idempotency, state machines and reconciling the client's view with the server's.

### Engineering Challenge

| Prompt | The hard part |
| ------ | ------------- |
| Design a chat app | Ordering, delivery receipts, offline send, sync across devices |
| Design a news or social feed | Pagination, caching, prefetching images, freshness |
| Design offline quizzes or notes | Local-first storage, sync, conflict resolution |
| Design a checkout or payment flow | Idempotency, unknown states, retries, security |
| Design a video lesson player with downloads | Background downloads, storage limits, DRM, resume |
| Design an AI assistant chat | Streaming, cancellation, cost, rate limits, context size |

Candidates must decide:

* Which questions change the design, and which are details?
* How much backend to draw?
* Which one or two areas deserve a deep dive?
* When to commit to a choice and move on?

---

## 4. How the Round Works

### A Typical 60-Minute Round

<!-- diagram: diagrams/02-round-timeline.mmd -->
```mermaid
flowchart TB
    T1["0–8 min · requirements<br/>functional and non-functional"]
    T2["8–12 min · scope and estimates"]
    T3["12–20 min · API contract"]
    T4["20–35 min · client architecture<br/>and data flow"]
    T5["35–52 min · deep dives<br/>sync, offline, performance"]
    T6["52–60 min · operations<br/>metrics, rollout, wrap-up"]
    T1 --> T2 --> T3 --> T4 --> T5 --> T6
```

The interviewer usually plays the role of a product manager or tech lead. They have a list of **deep-dive topics** they'd like to reach, and they'll steer you toward them — or change a constraint mid-way ("now it must work with no network for a week") to see how you adapt.

### The Medium

Most rounds use a virtual whiteboard or a shared drawing tool. Boxes and arrows are enough. What matters:

* **Label everything.** An arrow without a label ("POST /attempts, idempotency key") is a guess.
* **Keep a requirements list visible**, so you and the interviewer can check the design against it.
* **Draw the client in detail**; draw the backend as a few boxes unless asked for more.

### What Interviewers Want to See

| Phase | Signal they're collecting |
| ----- | ------------------------- |
| Requirements | Do you find the questions that change the design? |
| Estimates | Do you know whether this is a small or a large problem? |
| API | Is the contract precise, versionable and safe to retry? |
| Client architecture | Are responsibilities clear, testable and lifecycle-safe? |
| Deep dives | Do you go deep on what's actually hard here? |
| Operations | Will you know if it's broken in production? |

---

## 5. The Framework, Step by Step

<!-- diagram: diagrams/03-framework.mmd -->
```mermaid
flowchart TB
    S1["1 · Requirements<br/>what, who, constraints"]
    S2["2 · Scope and estimates<br/>users, data, traffic"]
    S3["3 · API contract<br/>endpoints, payloads, errors"]
    S4["4 · Client architecture<br/>layers and data flow"]
    S5["5 · Data and sync<br/>storage, offline, conflicts"]
    S6["6 · Deep dives<br/>the 1–2 hardest parts"]
    S7["7 · Operate<br/>metrics, rollout, failure"]
    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7
```

| Step | What you do | Output on the whiteboard |
| ---- | ----------- | ------------------------ |
| **1. Requirements** | Ask who the users are, what they must be able to do, and the constraints | Functional list, non-functional list, out-of-scope list |
| **2. Scope and estimates** | Rough numbers: users, requests, data per device | Three or four numbers with their arithmetic |
| **3. API contract** | Endpoints or messages, payloads, pagination, errors, idempotency | A short list of calls with key fields |
| **4. Client architecture** | Layers from UI to network; where state lives | A box diagram of the app |
| **5. Data and sync** | Local schema, caching policy, how data moves both ways, conflicts | Tables or entities, sync flow |
| **6. Deep dives** | Pick the one or two hardest parts and go deep | Sequence diagrams, state machines |
| **7. Operate** | Metrics, logging, rollout, failure modes | A list of signals and safeguards |

### Requirements Come in Two Kinds

<!-- diagram: diagrams/04-requirements.mmd -->
```mermaid
flowchart TB
    R["Requirements"]
    R --> F["Functional · what it does<br/>download quiz · answer offline ·<br/>submit · see score"]
    R --> N["Non-functional · how well<br/>works offline 7 days · no lost answers ·<br/>low-end phones · small downloads"]
    F --> O["Out of scope, said aloud<br/>authoring quizzes · proctoring"]
```

* **Functional requirements** — what the system does: "a student can download a quiz, answer it offline and submit it later".
* **Non-functional requirements** — how well it must do it: "works for up to 7 days offline", "never loses a submitted answer", "runs on 2 GB phones", "quiz downloads under 1 MB".

Non-functional requirements drive most design decisions. "Never loses an answer" is what forces a local database and an outbox. Say **out of scope** items out loud too ("I'll leave quiz authoring and proctoring out"), so the interviewer can redirect you if they wanted them.

---

## 6. Worked Example

**Prompt:** *"Design offline quizzes for EduVerse."*

**Step 1 — Requirements.** After clarifying:

* Functional: teachers assign quizzes; students download them, answer offline and submit; students see their score once it syncs.
* Non-functional: up to 7 days offline; a submitted answer must never be lost; low-end Android phones and older iPhones; the score is computed on the server (so students can't tamper with it).
* Out of scope: authoring quizzes, live proctoring.

**Step 2 — Scope and estimates.**

<!-- diagram: diagrams/08-estimates.mmd -->
```mermaid
flowchart TB
    U["2 million daily students<br/>× 10 sync requests each"]
    U --> D["20 million requests a day"]
    D --> A["÷ 86,400 s ≈ 230 per second<br/>on average"]
    A --> P["× 5 for the evening peak<br/>≈ 1,200 per second"]
    U ~~~ S
    S["Per device: 30 quizzes × 50 KB<br/>≈ 1.5 MB · small"]
```

These numbers tell you the server load is moderate and per-device storage is small — so the hard part of this problem is **correctness offline**, not scale. Saying that out loud steers the rest of the interview toward the right deep dives.

**Step 3 — API contract.**

```
GET  /v1/students/{id}/quizzes?updatedSince=…&cursor=…   → assigned quizzes, paged
GET  /v1/quizzes/{quizId}                                 → questions (no answers!)
POST /v1/attempts        Idempotency-Key: <attemptId>     → { attemptId, quizId, answers[], startedAt, submittedAt }
GET  /v1/attempts/{attemptId}                             → { status, score? }
```

Key decisions: the client generates `attemptId` (a UUID) and sends it as the idempotency key, so retries are safe; quiz payloads never include correct answers; `updatedSince` lets the client sync only what changed; every path is versioned (`/v1`) because old app versions will call this API for years.

**Step 4 — Client architecture.**

<!-- diagram: diagrams/05-client-architecture.mmd -->
```mermaid
flowchart TB
    UI["UI · Compose / SwiftUI /<br/>Flutter / React Native"]
    UI --> VM["State holder<br/>ViewModel · notifier · hook"]
    VM --> Repo["Repository"]
    Repo --> DB["Local database<br/>source of truth"]
    Repo --> Sync["Sync engine<br/>outbox + pull"]
    Sync --> API["API client<br/>auth, retries"]
    Sync --> DB
    API --> Net["Server"]
```

The **local database is the single source of truth**: the UI always reads from it, and the network only ever writes into it. That one rule makes offline behaviour automatic — with no network, the UI still shows the last synced data — and avoids two competing copies of the truth.

**Step 5 — Data and sync.** Two directions:

* **Pull (server → device):** on app open, on a periodic background job, and on a push notification ("new quiz assigned"), fetch changes since the last sync timestamp and upsert them.
* **Push (device → server):** the **outbox pattern** — when a student submits, the app writes the attempt **and** an outbox row in the same database transaction. A background worker sends outbox rows when the network is available and deletes each one once the server confirms.

<!-- diagram: diagrams/07-outbox.mmd -->
```mermaid
flowchart TB
    U["User action"] --> T["One DB transaction"]
    T --> D["Write the data<br/>quiz attempt"]
    T --> O["Write an outbox row<br/>id · type · payload"]
    O --> W["Sync worker drains oldest first<br/>when the network is up"]
    W --> R{"Server reply"}
    R -->|"ok or duplicate"| Del["Delete the row"]
    R -->|"retryable"| Re["Keep it · back off"]
    R -->|"rejected"| Fail["Delete · tell the user"]
```

**Step 6 — Deep dive: "What could lose a student's answers?"**

| Failure | Defence |
| ------- | ------- |
| App killed between saving and sending | Attempt and outbox row written in one transaction; the worker survives process death |
| Network drops after the server stored the attempt, before the response arrived | Retry with the same idempotency key; the server returns the stored result instead of creating a second attempt |
| Student answers on two devices | Server accepts the first submission per (student, quiz) and returns "already submitted" to the second |
| Quiz changed by the teacher while the student was offline | The attempt carries the quiz version; the server scores against that version |
| Device clock wrong | The server records its own receive time; client timestamps are informational |

<!-- diagram: diagrams/06-offline-submit.mmd -->
```mermaid
sequenceDiagram
    participant App as App + DB
    participant W as Sync worker
    participant API as Server
    App->>App: student submits offline<br/>attempt + outbox row<br/>in one transaction
    W->>API: POST · key a1b2
    API-->>W: timeout · reply lost
    W->>API: retry · same key a1b2
    API-->>W: 200 · already stored
    W->>App: delete outbox row
```

**Step 7 — Operate.** Metrics: outbox size and age per device (P50/P99 time from submit to server receipt), sync failure rate by error type, submissions rejected as duplicates, crash and ANR rates on the quiz screens. Rollout: ship behind a remote flag to one school first, with a kill switch that falls back to online-only submission.

---

## 7. Estimates and Numbers

Estimates aren't about precision. They answer one question: **is this a small problem or a big one, and where?**

### Requests per Second

```
requests per second ≈ daily active users × requests per user per day ÷ 86,400
peak ≈ average × a peak factor (often 2–10×, depending on how bursty usage is)
```

Example: 2 million students × 10 requests a day = 20 million requests a day → about 230 per second on average. If usage concentrates in the evening, a peak factor of 5 gives about 1,200 per second.

> **Simplified model:** Real traffic has spikes — the end of an exam period, a payments festival sale — far above any average. Say which peak you're designing for.

### Numbers Worth Knowing

| Quantity | Approximate value |
| -------- | ----------------- |
| Seconds in a day | 86,400 (~10⁵) |
| Round trip on a good mobile network | Tens of milliseconds; on poor networks, hundreds of milliseconds to seconds |
| A JSON quiz with 20 questions | Tens of KB |
| A compressed thumbnail | Tens of KB |
| One minute of mobile-quality video | Several MB |
| Free storage on a low-end phone | Can be only a few hundred MB |

On mobile, the most important estimates are often **per device**: how much data you cache, how much you download per day, and how many requests a single session makes — because those determine battery, data cost and storage.

---

## 8. Common Mistakes

| Mistake | Why it hurts | What to do instead |
| ------- | ------------ | ------------------ |
| Designing before clarifying | You design the wrong system | Spend 5–8 minutes on requirements |
| Drawing a generic backend | Misses what the round is about | Ask where to focus; default to the client |
| No numbers at all | Can't tell if the design is over- or under-built | A few estimates with arithmetic |
| Vague arrows | "The app talks to the server" says nothing | Label every call: method, path, key fields |
| Ignoring offline and retries | The most common real-world failures | Make "what if the network drops here?" a habit |
| Listing technologies instead of reasons | "Use GraphQL and Redis" isn't a design | Name the requirement each choice serves |
| Never committing | Endless "it depends" | Compare options briefly, then decide and move on |
| Forgetting old app versions | Breaks users who don't update | Version the API; design for backward compatibility |
| No operations | You wouldn't know it's broken | Finish with metrics, alerts and rollout |

---

## 9. Scoring Rubric

<!-- diagram: diagrams/09-rubric.mmd -->
```mermaid
flowchart TB
    S["System design feedback"]
    S --> A["Requirements<br/>clarifies, scopes"]
    S --> B["Architecture<br/>clean layers, data flow"]
    A ~~~ C
    B ~~~ D
    S --> C["Trade-offs<br/>names options, decides"]
    S --> D["Depth<br/>sync, offline, perf"]
    C ~~~ E
    S --> E["Operations<br/>metrics, rollout, failure"]
```

| Dimension | Strong signal | Weak signal |
| --------- | ------------- | ----------- |
| **Requirements** | Finds the constraints that change the design; states scope | Starts drawing immediately |
| **Architecture** | Clear layers, single source of truth, testable, lifecycle-safe | Tangled responsibilities; state in many places |
| **Trade-offs** | Names alternatives, picks one with a reason, revisits when constraints change | One option presented as the only one |
| **Depth** | Goes deep on the genuinely hard parts (sync, idempotency, performance) | Stays shallow everywhere |
| **Operations** | Metrics, failure modes, rollout, backward compatibility | Stops at "and then it works" |
| **Communication** | Drives the session; checks in; easy to follow | Needs constant prompting, or ignores the interviewer |

| Level | What "strong" looks like |
| ----- | ------------------------ |
| Mid-level | A sound client architecture with sensible storage and networking, guided by the interviewer |
| Senior | Drives the round; deep on offline, sync and API design; clear trade-offs and operational thinking |
| Staff | All of the above, plus cross-team and platform concerns: shared sync infrastructure, API evolution across many clients, cost, migration from the current system |

---

## Part II — Platform Examples

In a system design round you rarely write full code. But a few lines of real code for the riskiest part of a design — the outbox, the retry loop, the pager — show you know how it's actually built.

---

## 10. Kotlin Example

The outbox from [§6](#6-worked-example), with Room:

```kotlin
@Entity(tableName = "outbox")
data class OutboxEntry(
    @PrimaryKey val id: String,       // client-generated UUID, also the idempotency key
    val type: String,                 // e.g. "SUBMIT_ATTEMPT"
    val payloadJson: String,
    val createdAt: Long,
    val attempts: Int = 0,
)

@Dao
interface OutboxDao {
    @Insert
    suspend fun add(entry: OutboxEntry)

    @Query("SELECT * FROM outbox ORDER BY createdAt LIMIT :limit")
    suspend fun oldest(limit: Int): List<OutboxEntry>

    @Query("DELETE FROM outbox WHERE id = :id")
    suspend fun remove(id: String)

    @Query("UPDATE outbox SET attempts = attempts + 1 WHERE id = :id")
    suspend fun markAttempt(id: String)
}

class AttemptRepository(
    private val db: AppDatabase,
    private val json: Json,
) {
    /** Saves the attempt and queues it for upload atomically: both rows exist, or neither. */
    suspend fun submit(attempt: QuizAttempt) {
        db.withTransaction {
            db.attemptDao().upsert(attempt.toEntity())
            db.outboxDao().add(
                OutboxEntry(
                    id = attempt.id,
                    type = "SUBMIT_ATTEMPT",
                    payloadJson = json.encodeToString(attempt),
                    createdAt = System.currentTimeMillis(),
                )
            )
        }
    }
}
```

What happens internally:

* `withTransaction` (from `room-ktx`) runs both writes in one SQLite transaction. If the app is killed in between, SQLite rolls back both, so there's never an attempt without its outbox row, or the reverse.
* Using the attempt's own UUID as the outbox ID and idempotency key means a double tap can't queue two uploads: the second `@Insert` fails on the primary key.
* A worker (WorkManager, with a network constraint — see [Mobile Platform Interviews](../mobile-platform/README.md#12-android-example)) reads `oldest(50)`, sends each entry and calls `remove` on success. `json.encodeToString` assumes `QuizAttempt` is `@Serializable` (kotlinx.serialization).

---

## 11. Dart Example

A local-first repository: the UI watches the database; the network only writes into it.

```dart
class Lesson {
  const Lesson(this.id, this.title);
  final String id;
  final String title;
}

abstract interface class LessonDao {
  Stream<List<Lesson>> watchAll();
  Future<void> upsertAll(List<Lesson> lessons);
}

abstract interface class LessonApi {
  Future<List<Lesson>> fetchLessons({DateTime? updatedSince});
}

/// Local-first repository: the database is the single source of truth.
class LessonRepository {
  LessonRepository(this._dao, this._api);

  final LessonDao _dao;
  final LessonApi _api;
  DateTime? _lastSync;

  /// The UI listens here. It works offline and updates whenever a sync writes new rows.
  Stream<List<Lesson>> watchLessons() => _dao.watchAll();

  /// Pulls changes since the last sync. On failure, cached lessons stay on screen.
  Future<bool> refresh() async {
    try {
      final started = DateTime.now().toUtc();
      final changed = await _api.fetchLessons(updatedSince: _lastSync);
      await _dao.upsertAll(changed);
      _lastSync = started;
      return true;
    } on Exception {
      return false;
    }
  }
}
```

What happens internally:

* `watchAll()` returns a stream that the database implementation (for example drift, or a SQLite wrapper) re-emits whenever the table changes, so the UI updates automatically after `upsertAll`.
* `refresh` never returns data to the UI directly — it only writes. That's what keeps one source of truth.
* `_lastSync` is recorded as the time the request **started**, so changes made on the server while the request was in flight are picked up next time. In a real app it would be persisted, and the server's own timestamp or a sync token is safer than the device clock.

---

## 12. Android Example

**Feed pagination with a database cache** — a common deep dive for "design a feed" or "design the lesson catalogue".

<!-- diagram: diagrams/10-paging-mediator.mmd -->
```mermaid
flowchart TB
    L["Lesson list UI"] --> P["Pager"]
    P --> PS["PagingSource<br/>reads Room"]
    P --> RM["RemoteMediator<br/>DB ran out of rows"]
    RM --> API["GET /lessons?cursor=…"]
    API --> DB["Insert page into Room"]
    DB --> PS
```

```kotlin
@OptIn(ExperimentalPagingApi::class)
fun lessonPager(db: AppDatabase, api: LessonApi): Flow<PagingData<LessonEntity>> =
    Pager(
        config = PagingConfig(pageSize = 30, prefetchDistance = 10, enablePlaceholders = false),
        remoteMediator = LessonRemoteMediator(db, api),
        pagingSourceFactory = { db.lessonDao().pagingSource() },
    ).flow
```

What happens internally:

* The `PagingSource` reads pages from Room, so the list works offline and survives process death.
* When the user scrolls near the end of what's in the database (`prefetchDistance`), Paging calls the `RemoteMediator`, which fetches the next page from the API and inserts it into Room. Room invalidates the `PagingSource`, and the new rows appear.
* The API should use **cursor pagination** (`?cursor=…`) rather than page numbers: if new lessons are inserted at the top while the user scrolls, page numbers shift and items repeat or vanish; a cursor marks an exact position.

Design points to say aloud: page size versus request count, how to refresh (pull to refresh clears and reloads from the first page), and how to keep the cache bounded (evict lessons not viewed for 30 days).

---

## 13. Flutter Example

Users must see sync state in an offline-first app — otherwise "Saved" and "Sent" look the same. A small status banner:

```dart
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

class SyncStatus {
  const SyncStatus({required this.online, required this.pending});
  final bool online;
  final int pending; // outbox rows not yet confirmed by the server
}

class SyncBanner extends StatelessWidget {
  const SyncBanner({super.key, required this.status});
  final ValueListenable<SyncStatus> status;

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<SyncStatus>(
      valueListenable: status,
      builder: (context, s, _) {
        if (s.pending == 0) return const SizedBox.shrink();
        final text = s.online
            ? 'Sending ${s.pending} answer(s)…'
            : '${s.pending} answer(s) saved on this phone. They will send when you are online.';
        return ColoredBox(
          color: Theme.of(context).colorScheme.secondaryContainer,
          child: Padding(padding: const EdgeInsets.all(12), child: Text(text)),
        );
      },
    );
  }
}
```

What happens internally: the sync engine updates a `ValueNotifier<SyncStatus>` whenever the outbox count or connectivity changes, and only this banner rebuilds. The design point is **honest UI**: the student knows their answers are safe on the device, and doesn't panic or resubmit.

---

## 14. iOS Example

A sync engine as a Swift **actor**, with exponential backoff and jitter:

<!-- diagram: diagrams/11-backoff-jitter.mmd -->
```mermaid
flowchart TB
    F["Request fails<br/>retryable error"] --> W["Wait random 0…min cap, 2^attempt s"]
    W --> R["Retry"]
    R --> OK{"Success?"}
    OK -->|"yes"| D["Done"]
    OK -->|"no, attempts left"| F
    OK -->|"no, out of attempts"| Q["Stay queued ·<br/>try on next sync"]
```

```swift
import Foundation

struct PendingSubmission: Sendable {
    let id: UUID          // idempotency key
    let quizID: String
    let answers: [String: String]
}

actor SyncEngine {
    private var pending: [PendingSubmission] = []
    private var isDraining = false
    private let send: @Sendable (PendingSubmission) async throws -> Void

    init(send: @escaping @Sendable (PendingSubmission) async throws -> Void) {
        self.send = send
    }

    func enqueue(_ submission: PendingSubmission) {
        pending.append(submission)
    }

    /// Sends queued submissions in order. Safe to call often: only one drain runs at a time.
    func drain(maxAttempts: Int = 5) async {
        guard !isDraining else { return }
        isDraining = true
        defer { isDraining = false }

        while let next = pending.first {
            var attempt = 0
            while true {
                do {
                    try await send(next)
                    break
                } catch {
                    attempt += 1
                    if attempt >= maxAttempts { return } // keep it queued; retry on the next drain
                    let cap = min(30.0, pow(2.0, Double(attempt)))
                    let delay = Double.random(in: 0...cap) // "full jitter"
                    try? await Task.sleep(nanoseconds: UInt64(delay * 1_000_000_000))
                }
            }
            pending.removeFirst()
        }
    }
}
```

What happens internally:

* An **actor** serializes access to its state, so `pending` can't be corrupted by concurrent calls.
* But actors are **re-entrant**: while `drain` is suspended at an `await`, another call to `drain` can start. Without the `isDraining` flag, two drains could send the same submission and then each remove an element — removing the wrong one. Spotting actor re-entrancy is a strong senior signal.
* **Jitter** (a random delay up to the backoff cap) spreads retries out. Without it, thousands of phones that lost connection at the same moment would all retry at the same moment, hammering the server as it recovers.
* In production, `pending` would live in a database (SQLite or Core Data / SwiftData), so it survives termination, and long uploads would use a background `URLSession`.

---

## 15. React Native Example

**Optimistic updates** — showing the result before the server confirms — make an app feel instant. The design question is what happens when the server says no.

```ts
import { useCallback, useState } from 'react';

type LikeRequest = { lessonId: string; liked: boolean };

export function useOptimisticLike(
  lessonId: string,
  initial: boolean,
  send: (req: LikeRequest) => Promise<void>,
) {
  const [liked, setLiked] = useState(initial);
  const [error, setError] = useState<string | null>(null);

  const toggle = useCallback(async () => {
    const next = !liked;
    setLiked(next); // optimistic: update the UI immediately
    setError(null);
    try {
      await send({ lessonId, liked: next });
    } catch {
      setLiked(!next); // roll back to the confirmed state
      setError('Could not save. Check your connection and try again.');
    }
  }, [liked, lessonId, send]);

  return { liked, error, toggle };
}
```

What happens internally:

* The state flips immediately, so the heart icon fills on tap. The request runs afterwards; on failure, the hook restores the previous value and shows an error.
* Optimistic updates suit **low-stakes, reversible** actions (likes, bookmarks). They don't suit payments or quiz submissions, where the UI must show "pending" until the server confirms.
* Two fast taps can race: the second request may arrive first. A production version sends the desired final state (as here, `liked: next`) rather than "toggle", so the last request wins regardless of order — a nice detail to raise.

---

## 16. FinTech Example

**Prompt:** *"Design PayFlow's mobile checkout so it never double-charges."*

The core insight: **a timeout doesn't mean the payment failed.** The request may have reached the bank. So the client needs a state for "unknown".

<!-- diagram: diagrams/12-payment-states.mmd -->
```mermaid
flowchart TB
    C["Created · key k7"] --> P["Pending at bank"]
    P --> S["Succeeded"]
    P --> F["Failed"]
    C -->|"network timeout"| U["Unknown"]
    U -->|"GET status with k7"| P
    U -.- N["Never create a new payment<br/>while the state is unknown"]
```

| Design element | Decision |
| -------------- | -------- |
| Idempotency | The client creates a payment intent ID and sends it as an idempotency key on every retry; the server returns the original result for a repeated key |
| Unknown state | On timeout or app kill mid-request, the client shows "checking payment status" and polls `GET /payments/{id}`, never creating a new payment |
| Source of truth | The server (and ultimately the bank or payment network) — never the client's local state |
| Final status | Delivered by server-to-server webhook to the merchant's backend; the app polls or receives a push for display |
| Security | Card details go directly to a PCI-compliant tokenization endpoint; the app and merchant servers handle tokens, not card numbers |
| Recovery | On next launch, the app checks for payments left in "unknown" and resolves them before allowing a new checkout for the same order |

The strongest answers also mention UPI-style flows, where the user approves the payment in another app: the PayFlow app goes to the background, may be killed, and must recover the payment state on return — process death again ([Mobile Platform Interviews](../mobile-platform/README.md#6-worked-example)).

---

## 17. EdTech Example

**Prompt:** *"Design live quizzes for an EduVerse class of 200 students, with a live leaderboard."*

<!-- diagram: diagrams/13-realtime-choice.mmd -->
```mermaid
flowchart TB
    Q{"How fresh must<br/>updates be?"}
    Q -->|"minutes are fine"| Poll["Polling or sync<br/>on app open"]
    Q -->|"seconds, app open"| WS["WebSocket or SSE<br/>while on screen"]
    Q -->|"app may be closed"| Push["Push notification<br/>FCM / APNs → sync"]
    Poll ~~~ WSN
    WS --> WSN["Reconnect with backoff ·<br/>resume from last event ID"]
```

| Concern | Design |
| ------- | ------ |
| Delivering questions | WebSocket while the quiz screen is open; questions carry a server start time so every device shows the same countdown |
| Answers | Sent over the socket with an idempotency key; if the socket is down, queued and sent over HTTPS |
| Leaderboard | Computed on the server; broadcast as a top-10 list plus each student's own rank, not all 200 scores |
| Late joiners and reconnects | Client sends the last event ID it saw; server replays missed events |
| Fairness | The server records receive time; the client clock is never trusted for scoring |
| Students not in the app | A push notification ("Quiz starting!") brings them in; the push itself carries no quiz content |

Estimates matter here: 200 students answering within a few seconds is a small burst, but 10,000 classes starting at 9:00 is not — the interviewer may push you there to see whether the leaderboard computation and fan-out still hold.

---

## 18. AI Example

**Prompt:** *"Design the EduVerse AI tutor chat."*

<!-- diagram: diagrams/14-ai-chat.mmd -->
```mermaid
sequenceDiagram
    participant App
    participant BE as Backend
    participant LLM as Model API
    App->>BE: question + chat ID
    BE->>BE: auth · rate limit ·<br/>build context
    BE->>LLM: prompt · stream
    LLM-->>BE: tokens…
    BE-->>App: SSE tokens…
    App->>BE: student taps Stop
    BE->>LLM: cancel stream
```

| Concern | Design decision |
| ------- | --------------- |
| Model access | Through EduVerse's backend, never directly from the app, so the API key stays secret and requests can be rate-limited, logged and moderated |
| Latency | Stream tokens (server-sent events or a WebSocket), so the first words appear quickly; show a typing indicator until the first token |
| Cancellation | A "Stop" button closes the stream; the backend cancels the model request to stop paying for unused tokens |
| Context size | Model context windows are limited and cost grows with prompt length, so the backend sends recent turns plus a summary of older ones, or retrieves relevant lesson content |
| Safety | Moderate inputs and outputs for a young audience; ground answers in lesson material |
| Offline | Show past conversations from the local database; queue new questions or disable input with a clear message |
| Cost and abuse | Per-student daily limits, caching of common questions, and a cheaper model for simple requests |
| Quality | Log (with consent) thumbs up/down and track answer quality per model version; roll out new prompts or models behind flags |

The interviewer may ask about on-device models: discuss the trade-offs from [Mobile Platform Interviews](../mobile-platform/README.md#18-ai-example) — privacy and offline use versus memory, heat and device coverage.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual interview process or internal implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a mobile system design round for a maps-style app, you might ask for offline map regions and expect a discussion of download size, storage limits and update strategy. |
| **Stripe** | If designing a round for a payments SDK team, you would expect idempotency keys, an explicit unknown state after timeouts and a clear split between client display and server truth. |
| **Adyen** | If designing a round about in-person and in-app payments, you might ask how a client recovers when connectivity drops between authorization and confirmation. |
| **Cashfree** | If designing a round about payouts, you would probe how the mobile dashboard shows pending, settled and failed states consistently with the server. |
| **Physics Wallah** | If designing a round for a live-class app, you might ask for real-time quizzes at scale and expect reconnection, replay and server-side scoring. |
| **Teachmint** | If designing a round for a school app used offline, you would ask how attendance edited on two teachers' devices is merged without silent data loss. |

---

## 20. Architecture Insight

Mobile system design is mostly about choosing among a small set of recurring trade-offs.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Local-first vs online-first | Works offline; more sync complexity | Simpler; useless without network |
| Push vs pull | Fresh data, more infrastructure | Simple, slightly stale |
| REST vs GraphQL | Simple caching, well-understood | Fewer round trips; flexible queries; more client and server tooling |
| Optimistic vs confirmed UI | Feels instant; needs rollback | Honest; feels slower |
| Logic on client vs server | Works offline, fast | One implementation, fixable without an app release |
| Last-write-wins vs merge | Simple; can lose edits | No silent loss; more complexity |

How experienced engineers approach these rounds:

* **Let non-functional requirements drive.** "Never loses an answer" and "7 days offline" decide more than any technology choice.
* **One source of truth.** On the client, it's usually the local database.
* **Assume every request can fail, time out or arrive twice.** Idempotency keys and retries with backoff are default equipment.
* **Remember the long tail of app versions.** Server-driven logic and versioned APIs let you fix things without waiting for users to update.
* **Finish with operations.** A design you can't observe is a design you can't trust.

Experienced interviewers ask themselves:

> "Would I be comfortable if this person led the design review for our next big feature?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse teachers take attendance on their phones, often offline. Sometimes two teachers (a class teacher and a substitute) both mark attendance for the same class and date while offline, then sync later.

**Should the team:**

* **Option A** — Use **last write wins**: the server keeps whichever version arrives with the latest timestamp?
* **Option B** — **Merge per student**: store each student's mark as its own record with who changed it and when, merge field by field, and show a conflict to a teacher when both changed the same student differently?

<!-- diagram: diagrams/15-conflict-decision.mmd -->
```mermaid
flowchart TB
    Q["Two teachers edit attendance<br/>offline on two devices"]
    Q --> K{"Can edits to the same<br/>record conflict meaningfully?"}
    K -->|"rarely, low stakes"| A["Option A · last write wins<br/>by server timestamp"]
    K -->|"yes, and losing<br/>one matters"| B["Option B · per-field merge<br/>or operation log"]
    A --> AR["Simple · may silently<br/>drop an edit"]
    B --> BR["No silent loss · more code,<br/>conflicts shown to users"]
```

**Discussion:** Option A is simple and works well when conflicts are rare and the cost of losing one edit is low. But here, if the substitute marks 30 students and the class teacher later corrects one, last write wins on the whole class record can silently wipe out 29 marks — or the correction. Device clocks also drift, so "latest" may not be latest.

Option B stores attendance at the granularity of the decision — one student, one date — so most "conflicts" disappear: the two teachers usually edited different students. For true conflicts (both changed the same student differently), the server keeps both and asks a teacher to choose, rather than guessing. It costs more code and a conflict UI.

Attendance affects records, parents and sometimes fees, so silent loss is unacceptable; **Option B** is the better choice. For low-stakes data like "last opened lesson", Option A is fine. The real lesson: **choose the conflict strategy per kind of data, based on what losing an edit costs** — and model data at the granularity people actually edit it.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) | Races, atomicity and why retries need care |
| [SDK Design Interviews](../sdk-design/README.md) | Designing the API other developers build on |

---

## Chapter Summary

* A system design round measures how you handle ambiguity, choose trade-offs and communicate a design — not whether you know a "correct" architecture.
* Mobile system design centres on the client: architecture, local storage, offline, sync, performance, API contracts and old app versions.
* Follow seven steps: requirements, scope and estimates, API, client architecture, data and sync, deep dives, operations.
* Non-functional requirements ("never lose an answer", "7 days offline") drive most decisions.
* Make the local database the single source of truth; write changes through an outbox in the same transaction.
* Assume every request can fail, time out or arrive twice: idempotency keys, retries with backoff and jitter, and explicit unknown states.
* Choose real-time channels and conflict strategies by what the data needs, and finish every design with metrics and rollout.

**Next chapters:** [SDK Design Interviews](../sdk-design/README.md) · [Staff Engineer Interviews](../staff-engineer/README.md) · [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md)

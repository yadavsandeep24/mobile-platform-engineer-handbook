# Idempotency

> **Volume 5 – FinTech**
>
> *"The network will deliver your request twice. Idempotency is how you make sure the money only moves once."*

---

## 1. Introduction

An EduVerse support agent refunds ₹500 to a parent whose child dropped a course. They click **Refund**. The request reaches PayFlow, PayFlow refunds ₹500 — and the response is lost when the agent's office Wi-Fi drops. The dashboard shows a spinner, then "Request failed". The agent clicks **Refund** again.

Did the parent just get ₹1,000?

If PayFlow treats each request as new, yes. If PayFlow can recognize that the second request is a **retry** of the first, it returns the original refund and nothing else happens.

That property is **idempotency**: performing an operation more than once has the same effect as performing it once. It's the single most important correctness tool in payments, because every layer — mobile networks, load balancers, HTTP clients, message queues, webhooks — can repeat messages.

Volume 8's [Payment System](../../08-system-design/payment-system/README.md#4-internal-working) chapter introduced idempotency keys for payment creation. This chapter goes all the way down: what idempotency means precisely, how a production idempotency layer stores keys, handles concurrent and crashed requests, propagates references to banks, deduplicates consumers, and how Android, iOS, Flutter and React Native clients should create and keep keys.

<!-- diagram: diagrams/01-the-problem.mmd -->
```mermaid
flowchart TB
    R1["POST /refunds ₹500<br/>attempt 1"] --> S["server refunds ₹500"]
    S --> L["response lost"]
    L --> R2["client retries<br/>attempt 2"]
    R2 --> Q{"does the server know<br/>it's the same request?"}
    Q -->|"no"| D["second ₹500 refund"]
    Q -->|"yes · same key"| O["returns the first result"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Define idempotency precisely, and say which HTTP methods and database writes are idempotent.
* Design an idempotency-key layer: scope, fingerprint, state, stored response and retention.
* Handle concurrent requests with the same key and crashes in the middle of processing.
* Use recovery points when an operation calls an external system.
* Propagate idempotency from app to merchant to gateway to bank.
* Deduplicate message and webhook consumers with an inbox table.
* Generate, persist and reuse keys correctly on Android, iOS, Flutter and React Native.

---

## 2. Why Was Idempotency Needed?

### Exactly-Once Delivery Doesn't Exist

When a client sends a request and doesn't get a response, there are three possibilities: the request never arrived, it arrived and failed, or it arrived and **succeeded** but the response was lost. The client can't tell which. This is a version of the classic **Two Generals' Problem**: over an unreliable channel, two parties can never be certain they agree.

So the client has two choices:

* **Don't retry** — and sometimes lose operations that never happened (**at-most-once**).
* **Retry** — and sometimes repeat operations that already happened (**at-least-once**).

Payments can't accept either loss or duplication. The solution is to retry (at-least-once delivery) and make the receiver recognize repeats (idempotent processing):

```
at-least-once delivery  +  idempotent processing  =  exactly-once effect
```

### Where the Word Comes From

**Idempotent** comes from mathematics: a function *f* is idempotent if *f(f(x)) = f(x)*. Taking an absolute value is idempotent (|−3| = 3, ||−3|| = 3); adding one is not.

HTTP borrowed the idea. The HTTP semantics specification (RFC 9110) defines `GET`, `HEAD`, `PUT`, `DELETE`, `OPTIONS` and `TRACE` as idempotent methods: sending them several times has the same intended effect as once. `POST` is not idempotent — and creating payments and refunds are `POST`s.

### Why Not Just Use PUT?

`PUT /refunds/rf_123` is idempotent because the client chooses the ID. That works if clients can generate globally unique IDs. Payment APIs usually still use `POST` with a separate **idempotency key** header, because it keeps resource IDs under the server's control and works uniformly for every operation — create, capture, refund, payout.

> **Note:** An IETF draft specification defines an `Idempotency-Key` HTTP request header for exactly this purpose. Many payment APIs used the pattern long before the draft, with similar semantics.

---

## 3. Problem Statement

> **How can every operation that moves money be safely retried by any client, through any number of layers, so that each intended operation takes effect exactly once — even when requests race, servers crash mid-way, and downstream banks have their own retry behaviour?**

### EduVerse

EduVerse's app retries checkout calls on flaky mobile networks; its backend retries calls to PayFlow; its support dashboard retries refunds; and its webhook handler receives the same events more than once.

### PayFlow

PayFlow exposes create-order, confirm, capture, refund and payout APIs to thousands of merchants with varied retry logic. It calls banks that may or may not deduplicate. It consumes events from its own queues, which deliver at least once.

### Engineering Challenge

| Application | Operation | What duplication would cost |
| ----------- | --------- | --------------------------- |
| Messaging App | Send money in chat | Paying a friend twice |
| Video Streaming | Renew subscription | Double-billing a month |
| FinTech App | Refunds and payouts | Losing money directly |
| EdTech App | Enrol after payment | Duplicate enrolments, double receipts |
| AI Assistant | Agent retries a tool call | Repeated purchases without the user knowing |

Engineers must decide:

* Who generates the key, and what is its scope?
* What exactly is stored, and for how long?
* What happens if two identical requests arrive at the same time, or the server crashes halfway?
* How does the guarantee extend to systems that don't support keys?

---

## 4. Internal Working

### Idempotent by Nature vs Idempotent by Design

<!-- diagram: diagrams/02-idempotent-ops.mmd -->
```mermaid
flowchart TB
    subgraph I["idempotent"]
        I1["set status = PAID"] --> I2["twice → still PAID"]
        I3["PUT /profile {name}"] --> I4["twice → same profile"]
    end
    subgraph N["not idempotent"]
        N1["balance += 500"] --> N2["twice → +1000"]
        N3["POST /payments"] --> N4["twice → two payments"]
    end
    I ~~~ N
```

Some operations are **naturally idempotent**: setting a value, deleting a specific item. Others are not: incrementing, appending, creating. There are two ways to make the second kind safe:

1. **Rewrite them as naturally idempotent writes** — conditional updates and unique constraints (below).
2. **Wrap them in an idempotency-key layer** — remember each request and its result.

Production systems use both.

### Making Writes Naturally Idempotent

<!-- diagram: diagrams/10-conditional-update.mmd -->
```mermaid
flowchart TB
    U1["balance = balance + 500"] --> X["retry adds 500 again"]
    X ~~~ U2["INSERT ledger entry<br/>unique posting_id"]
    U2 --> Y["retry hits unique key<br/>no double credit"]
    Y ~~~ U3["SET status = PAID<br/>WHERE status = PENDING"]
    U3 --> Z["retry updates 0 rows<br/>harmless"]
```

* **Unique constraints:** every ledger posting carries a deterministic `posting_id` (for example `refund:rf_123:credit`). A repeat insert fails with a unique violation instead of crediting twice.
* **Conditional updates (compare-and-set):** `WHERE status = 'PENDING'` makes a state transition happen at most once; the second attempt updates zero rows. This is how [state machines](../../08-system-design/payment-system/README.md#7-correctness-guarantees) stay forward-only.
* **Versioned writes:** `WHERE version = 4`, then `version = 5`, prevents two writers from both applying a change based on the same old state.

### The Idempotency Key

An **idempotency key** is a unique value the client generates for one intended operation and sends with every attempt of it, usually in a header:

```
POST /v1/refunds
Idempotency-Key: 5f0c2b9e-8f1d-4d7b-9b0e-3c2a1e4f6a7d
```

The server remembers the key and what happened. A repeat returns the stored result.

**Scope.** Keys are unique per merchant (or per API account), not globally: merchant A's key `K1` and merchant B's key `K1` are unrelated. Many APIs also scope them per endpoint.

**Generation.** A random UUID (version 4, 122 random bits) or another value with enough randomness that collisions are practically impossible. Keys must not be predictable from data another party controls.

### The Key Record

<!-- diagram: diagrams/03-key-lifecycle.mmd -->
```mermaid
flowchart TB
    A["key not seen"] -->|"first request<br/>insert succeeds"| P["IN_PROGRESS<br/>locked by one worker"]
    P -->|"work commits"| C["COMPLETED<br/>response stored"]
    P -->|"worker crashes · lease ends"| A
    C -->|"retention window ends"| E["EXPIRED · deleted"]
```

| Field | Purpose |
| ----- | ------- |
| `(merchant_id, key)` | Unique — the deduplication constraint |
| `fingerprint` | Hash of method, path and body, to detect misuse |
| `state` | `IN_PROGRESS` or `COMPLETED` |
| `locked_until` | Lease, so a crashed worker's claim expires |
| `recovery_point` | How far a multi-step operation got (below) |
| `response_status`, `response_body` | Stored result to replay |
| `created_at` | For retention |

### Handling a Request

<!-- diagram: diagrams/04-request-handling.mmd -->
```mermaid
flowchart TB
    R["request + Idempotency-Key"] --> F["fingerprint = hash of<br/>method + path + body"]
    F --> I{"insert key<br/>IN_PROGRESS"}
    I -->|"inserted"| X["execute · store response<br/>mark COMPLETED"]
    I -->|"exists"| M{"same fingerprint?"}
    M -->|"no"| E422["422 · key reused<br/>with a different request"]
    M -->|"yes · COMPLETED"| RP["replay stored response"]
    M -->|"yes · IN_PROGRESS"| C409["409 · still processing<br/>retry later"]
```

* **Insert first.** The server tries to *insert* the key; it doesn't "check then insert", which would race.
* **Fingerprint.** If the same key arrives with a different body — ₹900 instead of ₹500 — it's a client bug, not a retry. Returning the old ₹500 result would hide it; executing the ₹900 request would break the guarantee. The server returns an error such as `422`.
* **Replay faithfully.** A completed key returns the *same* status code and body as the first time, including errors that were final (a `402 card declined` stays declined). Some APIs add a response header indicating the response was replayed.
* **What isn't stored.** Requests rejected before any work starts — invalid JSON, failed authentication, rate limiting — usually aren't recorded, so the client can fix and retry with the same key.

### Concurrent Requests with the Same Key

A client with an aggressive timeout may send a retry while the first request is still running.

<!-- diagram: diagrams/05-concurrent.mmd -->
```mermaid
sequenceDiagram
    participant A as Request A
    participant D as Database
    participant B as Request B
    A->>D: insert K1
    B->>D: insert K1
    D-->>A: ok, A executes
    D-->>B: unique violation
    B->>D: read K1
    D-->>B: IN_PROGRESS, 409
```

The database's unique constraint decides the winner atomically. The loser sees `IN_PROGRESS` and returns `409 Conflict` (or waits briefly and re-reads). The client retries later and gets the replayed result.

### Key and Effect in One Transaction

<!-- diagram: diagrams/06-same-transaction.mmd -->
```mermaid
flowchart TB
    T["BEGIN"] --> K["update key K1 → COMPLETED<br/>store response"]
    K --> W["insert refund row<br/>post ledger entries"]
    W --> C["COMMIT"]
    C --> OK["both visible"]
    T -.->|"crash before commit"| RB["rollback: neither visible<br/>retry executes cleanly"]
```

When the key record and the business data live in the same database, update them in **one transaction**. A crash then leaves either both (the retry replays) or neither (the retry executes). There's no window where the refund exists but the key says "not done", or vice versa.

> **Real-world caveat:** If keys live in a different store from the business data — say, keys in Redis and payments in PostgreSQL — you lose this atomicity. A crash between the two writes can leave a refund with no completed key (a retry would refund again) or a key with no refund. Keep keys in the same transactional store as the effects they guard, or use recovery points.

### Recovery Points Around External Calls

A refund at PayFlow isn't only a database write; it calls a bank. That call can't be inside a database transaction — the bank won't roll back when PayFlow does.

<!-- diagram: diagrams/07-recovery-points.mmd -->
```mermaid
flowchart TB
    S0["started"] --> S1["recovery point 1<br/>attempt row created<br/>bank ref = att_44"]
    S1 --> EXT["call bank with ref att_44"]
    EXT --> S2["recovery point 2<br/>bank result stored"]
    S2 --> S3["completed<br/>response stored"]
    EXT -.->|"crash or timeout"| RES["retry resumes at point 1:<br/>inquire att_44, never a new ref"]
```

The operation is split into **atomic phases**, each committed with an updated `recovery_point` on the key record:

1. **Phase 1:** create the attempt row with a deterministic bank reference (`att_44`), commit.
2. **External call:** send to the bank using `att_44`.
3. **Phase 2:** store the bank's result, commit.
4. **Phase 3:** post ledger entries, store the response, mark completed, commit.

If the process crashes during the external call, a retry with the same key finds `recovery_point = 1` and knows the bank may have acted. It **inquires** about `att_44` (or resends with the same reference if the bank deduplicates), and never generates a new reference.

### Propagating Idempotency Downstream

<!-- diagram: diagrams/08-propagation.mmd -->
```mermaid
flowchart TB
    APP["app key K1"] --> MB["merchant: order for K1"]
    MB --> GW["gateway: idempotency key<br/>= merchant's key for the order"]
    GW --> AT["attempt att_44"]
    AT --> BANK["bank txn ref = att_44<br/>same ref on every retry"]
    BANK --> Q["bank dedupes by ref,<br/>or gateway inquires by ref"]
```

Idempotency is only as strong as its weakest hop. Each layer derives a stable reference from the layer above:

* The app's key identifies the user's intent.
* EduVerse's backend creates (or finds) one order for that key and calls PayFlow with its own key for that order.
* PayFlow's attempt ID becomes the bank transaction reference.

Some banks and networks reject a duplicate reference; others don't deduplicate at all. Against those, the gateway must never resend a money-moving request whose outcome is unknown — it uses **status inquiry** ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working), [Retry](../retry/README.md)).

### Consumers: The Inbox Pattern

Message queues and webhooks deliver **at least once**. A consumer that grants course access or credits a wallet must deduplicate.

<!-- diagram: diagrams/09-inbox.mmd -->
```mermaid
flowchart TB
    M["message / webhook<br/>event id evt_77"] --> T["BEGIN"]
    T --> I{"insert evt_77 into<br/>processed_events"}
    I -->|"duplicate"| SKIP["rollback · ack · do nothing"]
    I -->|"inserted"| E["apply effect"]
    E --> C["COMMIT · ack"]
```

The **inbox** (or processed-messages) table records each event ID in the same transaction as the effect. A redelivered event hits the unique constraint and is acknowledged without doing anything. This is the mirror image of the producer's **outbox** ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working)).

### Key Scope on the Client

<!-- diagram: diagrams/11-key-scope.mmd -->
```mermaid
flowchart TB
    T["user taps Pay ₹1,250"] --> K1["key K1 created<br/>and persisted"]
    K1 --> R1["request · timeout"]
    R1 --> R2["retry · same K1"]
    R2 --> OK["one payment"]
    OK --> T2["user buys another course"]
    T2 --> K2["new key K2"]
```

The key represents **one user intent**:

* Create it when the intent begins (the user taps Pay, or the checkout screen opens for an order) — not per HTTP attempt.
* **Persist** it before the first request, so it survives app restarts and process death.
* Reuse it for every retry, manual or automatic.
* Discard it only when the operation reaches a final state, or the user deliberately starts a *different* operation.

A new key per retry defeats the whole mechanism; a key reused across different intents makes genuine second purchases fail as "replays".

### Retention

<!-- diagram: diagrams/12-retention.mmd -->
```mermaid
flowchart TB
    S["key K1 stored at t = 0"] --> W["client retry window<br/>e.g. minutes to hours"]
    W --> R["server retention<br/>e.g. 24 h · illustrative"]
    R --> F["after retention: K1 forgotten<br/>a retry would execute again"]
    F --> RULE["rule: retry window <<br/>retention window"]
```

Servers can't keep keys forever; they keep them for a **retention window** and then delete them. A retry after that window would execute again. So clients must stop retrying well before the server forgets — and for longer gaps (an app reopened days later), they must ask for the operation's **status** instead of resending it.

---

## 5. Idempotency Data Representation

### The Key Table

```sql
CREATE TABLE idempotency_keys (
  merchant_id      TEXT        NOT NULL,
  idem_key         TEXT        NOT NULL,
  fingerprint      CHAR(64)    NOT NULL,      -- SHA-256 hex
  state            TEXT        NOT NULL,      -- IN_PROGRESS | COMPLETED
  recovery_point   TEXT        NOT NULL,      -- started | attempt_created | bank_done | finished
  locked_until     TIMESTAMPTZ,
  response_status  INT,
  response_body    JSONB,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (merchant_id, idem_key)
);
```

The primary key is the deduplication constraint. Lookup by `(merchant_id, idem_key)` uses its index. A periodic job deletes rows older than the retention window.

### The Fingerprint

The fingerprint is a cryptographic hash (SHA-256) of a **canonical** form of the request — method, path and body, with JSON keys in a fixed order — so that semantically identical retries match and different requests don't. If clients may reorder JSON fields between retries, canonicalize before hashing.

### The Inbox Table

| Column | Example |
| ------ | ------- |
| `consumer` | `enrolment-service` |
| `event_id` | `evt_77` |
| `processed_at` | server time |

Primary key `(consumer, event_id)`, so different consumers each process the event once.

### On the Device

| Platform | Where the key lives |
| -------- | ------------------- |
| Android | Room table of pending operations, or `SavedStateHandle` for a single screen |
| iOS | Core Data / SwiftData / a small file in Application Support |
| Flutter | A local database (e.g. sqflite or drift) or key-value storage |
| React Native | A persisted store (e.g. MMKV or AsyncStorage) |

In-memory-only keys are lost on process death — exactly when a retry is most likely.

---

## 6. Step-by-Step Execution

The support agent's refund, with a crash for good measure.

**Step 1 — intent.** The agent clicks **Refund ₹500** for payment `pay_9`. EduVerse's dashboard generates key `K-R1`, stores it with the pending refund, and sends `POST /refunds {payment: pay_9, amount_minor: 50000}` with `Idempotency-Key: K-R1`.

**Step 2 — claim.** PayFlow computes the fingerprint `f1` and inserts `(m_eduverse, K-R1, f1, IN_PROGRESS, recovery_point = started)`. The insert succeeds; this worker owns the key.

**Step 3 — phase 1.** In one transaction, PayFlow checks the refundable amount (₹1,250 captured, ₹0 refunded so far), creates refund `rf_31` with bank reference `rfatt_31`, and sets `recovery_point = attempt_created`. Commit.

**Step 4 — bank call.** PayFlow sends the refund to the bank with reference `rfatt_31`. The bank processes it. Before PayFlow records the answer, the worker's container is killed by a deploy.

**Step 5 — client retry.** The agent's dashboard got no response. It retries with the same `K-R1` after a backoff. The key's lease has expired, so a new worker claims it. It reads `recovery_point = attempt_created`.

**Step 6 — resume, not repeat.** The worker doesn't create a new refund. It sends a **status inquiry** for `rfatt_31`. The bank replies: processed. The worker stores the result (`recovery_point = bank_done`), commits.

**Step 7 — finish.** In one final transaction it posts the reversing ledger entries with unique posting IDs, stores the response `201 {refund: rf_31, status: processed}`, and marks the key `COMPLETED`.

**Step 8 — another retry.** The agent, impatient, clicks again; the dashboard sends `K-R1` once more. PayFlow finds `COMPLETED` with matching fingerprint and replays `201 {refund: rf_31}`. Exactly one ₹500 refund exists.

**Step 9 — misuse caught.** A bug in a script later reuses `K-R1` for a ₹900 refund. The fingerprint differs; PayFlow returns `422 key reused with a different request`. Nothing is refunded.

**Step 10 — expiry.** After the retention window, `K-R1` is deleted. The refund `rf_31` and its ledger entries remain forever.

---

## 7. Time and Space Complexity

### Lookup and Insert

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Claim key (insert) | O(log n) | B-tree index insert over *n* stored keys |
| Find existing key | O(log n) | B-tree index lookup; O(1) average with a hash index |
| Fingerprint | O(b) | SHA-256 reads every byte of a *b*-byte request once |
| Replay | O(r) | Return an *r*-byte stored response |
| Expire old keys | O(e) | Delete *e* expired rows, often by dropping time partitions |

The work that grows with traffic is the index: a relational B-tree over millions of keys is a few levels deep, so lookups stay fast. Fingerprinting is linear in the request size, which is small (kilobytes).

* **Best case:** a new key — one index insert, then normal processing.
* **Worst case:** contention — many concurrent retries with the same key all hit the unique constraint; one executes, the rest read and return `409` or the replay.

### Space

Storage grows with **keys per day × retention × record size**:

| Quantity | Illustrative value |
| -------- | -----------------: |
| Keys per day | 20,000,000 |
| Average record (incl. stored response) | 1 KB |
| Retention | 1 day |
| Storage | ≈ 20 GB |

Doubling retention doubles storage. Stored responses dominate record size, so APIs keep them compact.

---

## 8. Correctness Under Failure

### Failure Matrix

| Failure | Without idempotency | With the design in §4 |
| ------- | ------------------- | --------------------- |
| Response lost | Duplicate effect on retry | Retry replays |
| Client retries while first is running | Two effects | One executes, other gets 409 |
| Server crashes before commit | Retry may duplicate partial work | Transaction rolled back; retry executes once |
| Server crashes during bank call | New bank request, double refund | Recovery point → inquiry |
| Key reused with a different body | Silent wrong behaviour | 422 |
| Retry after retention | — | Executes again → client must check status instead |
| Webhook delivered twice | Two enrolments | Inbox drops the duplicate |

### What Idempotency Doesn't Do

* It doesn't make *different* intents safe — two genuine ₹500 refunds need two keys, and business rules (refunds ≤ captured) must still be enforced.
* It doesn't resolve unknown outcomes at banks that don't deduplicate; that's what inquiry and reconciliation are for.
* It doesn't replace authentication: a replay is returned only to the same merchant.

---

## 9. Advantages and Risks

**Advantages:**

* Every client can retry freely, which makes retries the default instead of a risk.
* Duplicate webhooks and queue messages become harmless.
* Crashes and deploys mid-request don't create duplicates.
* Misuse (same key, different request) is detected instead of silently mishandled.

**Risks and mistakes:**

* **New key per attempt** — the most common client bug; nothing is deduplicated.
* **Key generated from guessable data** (order ID + amount) — collides for genuine repeat purchases, or lets others guess keys.
* **Check-then-insert** instead of insert-first — races let two requests through.
* **Keys in a separate store** from the effect — a crash between writes breaks atomicity.
* **Storing transient errors** (a `503` from a dependency) as final replayable responses — retries can never succeed.
* **Retrying past retention** — duplicates return.
* **In-memory client keys** — lost on process death.
* **Not propagating** to banks — the gateway is idempotent, the bank isn't.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

A minimal idempotency layer with claims, fingerprints and replays:

```kotlin
import java.security.MessageDigest
import java.util.concurrent.ConcurrentHashMap

sealed interface KeyRecord {
    val fingerprint: String
    data class InProgress(override val fingerprint: String) : KeyRecord
    data class Completed(override val fingerprint: String, val status: Int, val body: String) : KeyRecord
}

sealed interface Decision {
    data object Execute : Decision
    data class Replay(val status: Int, val body: String) : Decision
    data object Conflict : Decision   // 409: same request still running
    data object Mismatch : Decision   // 422: key reused with a different request
}

/** SHA-256 of method, path and body, as lowercase hex. */
fun fingerprint(method: String, path: String, body: String): String =
    MessageDigest.getInstance("SHA-256")
        .digest("$method $path\n$body".toByteArray())
        .joinToString("") { "%02x".format(it) }

class IdempotencyStore {
    private val records = ConcurrentHashMap<String, KeyRecord>()

    /** Atomically claims [key], or reports what already happened to it. */
    fun begin(key: String, fp: String): Decision {
        val existing = records.putIfAbsent(key, KeyRecord.InProgress(fp)) ?: return Decision.Execute
        if (existing.fingerprint != fp) return Decision.Mismatch
        return when (existing) {
            is KeyRecord.InProgress -> Decision.Conflict
            is KeyRecord.Completed -> Decision.Replay(existing.status, existing.body)
        }
    }

    fun complete(key: String, fp: String, status: Int, body: String) {
        records[key] = KeyRecord.Completed(fp, status, body)
    }
}

fun main() {
    val store = IdempotencyStore()
    var refunds = 0

    fun refund(key: String, body: String): String {
        val fp = fingerprint("POST", "/refunds", body)
        return when (val d = store.begin(key, fp)) {
            Decision.Execute -> {
                refunds++
                val response = """{"refund":"rf_$refunds"}"""
                store.complete(key, fp, 201, response)
                "201 $response"
            }
            is Decision.Replay -> "${d.status} ${d.body} (replayed)"
            Decision.Conflict -> "409 still processing"
            Decision.Mismatch -> "422 key reused with a different request"
        }
    }

    val body = """{"payment":"pay_9","amount_minor":50000}"""
    println(refund("K1", body))                                          // 201 {"refund":"rf_1"}
    println(refund("K1", body))                                          // 201 {"refund":"rf_1"} (replayed)
    println(refund("K1", """{"payment":"pay_9","amount_minor":90000}""")) // 422 key reused with a different request
    store.begin("K3", fingerprint("POST", "/refunds", body))             // another worker holds K3
    println(refund("K3", body))                                          // 409 still processing
    println(refund("K2", body))                                          // 201 {"refund":"rf_2"}
    println("refunds executed: $refunds")                                // refunds executed: 2
    println(fingerprint("POST", "/refunds", "{}").take(16))              // 48999659520d85c4
}
```

What happens internally:

* `ConcurrentHashMap.putIfAbsent` is atomic: if two threads claim `K1` at once, exactly one gets `null` back and executes. It plays the role of the database's unique constraint.
* The fingerprint is computed from the method, path and body; `"%02x".format(byte)` formats each signed `Byte` as two unsigned hex digits.
* `Replay` returns the stored status *and* body, so a client sees exactly what the first attempt would have returned.
* In production, `begin` is an `INSERT … ON CONFLICT DO NOTHING` followed by a read, and `complete` happens in the same transaction as the refund row and ledger entries; keys carry a lease so a crashed worker's `InProgress` claim expires.

---

## 11. Dart Example

An inbox that makes a webhook consumer idempotent, and a conditional transition:

```dart
class Enrolments {
  final Set<String> _processedEvents = {}; // stands in for the inbox table
  final Map<String, String> _status = {}; // orderId → status
  int coursesGranted = 0;

  /// Handles an order.paid event at most once per event id.
  bool onOrderPaid(String eventId, String orderId) {
    if (!_processedEvents.add(eventId)) return false; // duplicate delivery
    // Conditional transition: only PENDING → PAID grants access.
    if (_status[orderId] != 'PENDING') return false;
    _status[orderId] = 'PAID';
    coursesGranted++;
    return true;
  }

  void createOrder(String orderId) => _status[orderId] = 'PENDING';
}

void main() {
  final e = Enrolments()..createOrder('ord_7781');
  print(e.onOrderPaid('evt_77', 'ord_7781')); // true
  print(e.onOrderPaid('evt_77', 'ord_7781')); // false
  print(e.onOrderPaid('evt_78', 'ord_7781')); // false
  print(e.coursesGranted); // 1
}
```

What happens internally:

* `Set.add` returns `false` if the element is already present, giving an atomic-looking "insert if absent" within one isolate. In a database it's an insert into `processed_events` with a primary key on the event ID.
* The second call with `evt_77` is a redelivery of the same event: dropped by the inbox.
* The third call is a *different* event about the same order (for example, the gateway emitted `order.paid` twice under different IDs after a bug). The inbox can't catch it, but the conditional transition `PENDING → PAID` can: the order is already `PAID`.
* Two independent layers — event deduplication and natural idempotency — make the consumer robust even when one layer's assumptions break.

---

## 12. Android Example

Persisting the key before the first request, and attaching it to every attempt with an OkHttp interceptor:

```kotlin
import androidx.room.Dao
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import java.util.UUID
import okhttp3.Interceptor
import okhttp3.Request
import okhttp3.Response

@Entity(tableName = "pending_operations")
data class PendingOperation(
    @PrimaryKey val idempotencyKey: String,
    val orderRef: String,
    val amountMinor: Long,
    val status: String,          // PENDING | DONE
    val createdAtMs: Long,
)

@Dao
interface PendingOperationDao {
    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insert(op: PendingOperation): Long

    @Query("SELECT * FROM pending_operations WHERE orderRef = :orderRef AND status = 'PENDING' LIMIT 1")
    suspend fun pendingFor(orderRef: String): PendingOperation?

    @Query("UPDATE pending_operations SET status = 'DONE' WHERE idempotencyKey = :key")
    suspend fun markDone(key: String): Int
}

/** Returns the existing key for this order's pending payment, or creates and persists a new one. */
class IdempotencyKeys(private val dao: PendingOperationDao) {
    suspend fun keyFor(orderRef: String, amountMinor: Long): String {
        dao.pendingFor(orderRef)?.let { return it.idempotencyKey }
        val op = PendingOperation(UUID.randomUUID().toString(), orderRef, amountMinor, "PENDING", System.currentTimeMillis())
        dao.insert(op) // persisted before any request is sent
        return op.idempotencyKey
    }
}

/** Tag a request with this to send an Idempotency-Key header on every attempt. */
data class IdempotencyKey(val value: String)

class IdempotencyInterceptor : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val request = chain.request()
        val key = request.tag(IdempotencyKey::class.java)?.value
        val withKey = if (key != null && request.header("Idempotency-Key") == null) {
            request.newBuilder().header("Idempotency-Key", key).build()
        } else {
            request
        }
        return chain.proceed(withKey)
    }
}

fun refundRequest(url: String, json: okhttp3.RequestBody, key: String): Request =
    Request.Builder().url(url).post(json).tag(IdempotencyKey::class.java, IdempotencyKey(key)).build()
```

What happens internally:

* Room generates the SQLite implementation of `PendingOperationDao` at build time (via its annotation processor). `keyFor` writes the key to disk **before** the first request, so even if the process dies mid-request, the next app launch finds the same pending key and retries with it.
* `@PrimaryKey` on `idempotencyKey` and `OnConflictStrategy.IGNORE` make the insert itself idempotent.
* `Request.tag(Class, value)` attaches the key to the request object. The interceptor runs for every attempt — including OkHttp's own retries after certain connection failures and any retry logic in higher interceptors — so the header can't be forgotten.
* When the server confirms a final result, `markDone` clears the pending operation; the next purchase gets a new key.

---

## 13. Flutter Example

A checkout session that creates one key per intent and reuses it across retries:

```dart
import 'dart:math';

import 'package:flutter/material.dart';

/// Random version-4 UUID from a cryptographically secure generator.
String uuidV4([Random? rng]) {
  final r = rng ?? Random.secure();
  final b = List<int>.generate(16, (_) => r.nextInt(256));
  b[6] = (b[6] & 0x0f) | 0x40; // version 4
  b[8] = (b[8] & 0x3f) | 0x80; // RFC 4122 variant
  final h = b.map((x) => x.toRadixString(16).padLeft(2, '0')).join();
  return '${h.substring(0, 8)}-${h.substring(8, 12)}-${h.substring(12, 16)}-'
      '${h.substring(16, 20)}-${h.substring(20)}';
}

/// Persists keys so they survive restarts (implemented with a local database).
abstract interface class KeyStore {
  Future<String?> read(String orderRef);
  Future<void> write(String orderRef, String key);
  Future<void> delete(String orderRef);
}

class CheckoutSession extends ChangeNotifier {
  CheckoutSession(this.orderRef, this.store, this.send);
  final String orderRef;
  final KeyStore store;
  final Future<String> Function(String idempotencyKey) send; // returns 'paid' | 'failed' | 'pending'

  bool submitting = false;
  String? result;

  Future<void> pay() async {
    if (submitting) return; // ignore double taps
    submitting = true;
    notifyListeners();
    try {
      final key = await store.read(orderRef) ?? uuidV4();
      await store.write(orderRef, key); // persist before sending
      result = await send(key);
      if (result == 'paid' || result == 'failed') await store.delete(orderRef);
    } on Exception {
      result = 'pending'; // unknown outcome: the same key is reused next time
    } finally {
      submitting = false;
      notifyListeners();
    }
  }
}

class PayButton extends StatelessWidget {
  const PayButton({super.key, required this.session});
  final CheckoutSession session;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: session,
        builder: (context, _) => FilledButton(
          onPressed: session.submitting ? null : session.pay,
          child: Text(session.submitting ? 'Processing…' : 'Pay'),
        ),
      );
}
```

What happens internally:

* `Random.secure()` draws from the operating system's cryptographically secure generator. Setting the version and variant bits makes a standard UUID v4 with 122 random bits.
* `pay()` reads an existing key for the order first, so a retry after a crash or a timeout reuses it. The key is written **before** `send`, so it's on disk even if the app is killed during the request.
* Disabling the button while `submitting` prevents double taps from creating parallel requests; even if they happened, the shared key would deduplicate them on the server.
* The key is deleted only on a final result. A thrown exception means "unknown", so the key stays for the next attempt.

---

## 14. iOS Example

An actor that retries one operation with one key, tested against a server that loses the first response:

```swift
import Foundation

protocol Transport: Sendable {
    func send(_ request: URLRequest) async throws -> (Data, HTTPURLResponse)
}

/// Sends one logical operation with one idempotency key, retrying transient failures.
actor IdempotentClient {
    private let transport: Transport
    init(transport: Transport) { self.transport = transport }

    func post(_ url: URL, body: Data, key: String, maxAttempts: Int = 3) async throws -> (Data, HTTPURLResponse) {
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.httpBody = body
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue(key, forHTTPHeaderField: "Idempotency-Key")

        var attempt = 0
        while true {
            attempt += 1
            do {
                return try await transport.send(request)
            } catch let error as URLError where error.code == .timedOut && attempt < maxAttempts {
                try await Task.sleep(nanoseconds: UInt64(attempt) * 100_000_000) // back off, same key
            }
        }
    }
}

/// Fake server: performs the refund, but the first response is lost.
final class LossyServer: Transport, @unchecked Sendable {
    private let lock = NSLock()
    private var results: [String: String] = [:]
    private var calls = 0
    private(set) var refundsCreated = 0

    func send(_ request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        let key = request.value(forHTTPHeaderField: "Idempotency-Key") ?? ""
        let (body, call): (String, Int) = lock.withLock {
            calls += 1
            if let existing = results[key] { return (existing, calls) }
            refundsCreated += 1
            let created = "{\"refund\":\"rf_\(refundsCreated)\"}"
            results[key] = created
            return (created, calls)
        }
        if call == 1 { throw URLError(.timedOut) } // work done, response lost
        let response = HTTPURLResponse(url: request.url ?? URL(fileURLWithPath: "/"), statusCode: 201,
                                       httpVersion: nil, headerFields: nil) ?? HTTPURLResponse()
        return (Data(body.utf8), response)
    }
}

let server = LossyServer()
let client = IdempotentClient(transport: server)
let url = URL(string: "https://api.payflow.example/v1/refunds") ?? URL(fileURLWithPath: "/")
let (data, response) = try await client.post(url, body: Data("{\"amount_minor\":50000}".utf8), key: "K-R1")
print(response.statusCode)                              // 201
print(String(decoding: data, as: UTF8.self))            // {"refund":"rf_1"}
print(server.refundsCreated)                            // 1
```

What happens internally:

* `IdempotentClient` is an **actor**, so its state is accessed by one task at a time; the request — including the key header — is built once and reused for every attempt.
* The fake server performs the refund on the first call and then throws `URLError(.timedOut)`, simulating a lost response. The client backs off with `Task.sleep` (suspending, not blocking a thread) and retries with the same key, and the server returns the stored result.
* `LossyServer` is a class (a reference type) shared across tasks, so it protects its dictionary with an `NSLock`; `@unchecked Sendable` documents that the class handles its own synchronization.
* In an app, the transport wraps `URLSession.shared.data(for:)`, and the key comes from persistent storage, created when the user started the refund.

---

## 15. React Native Example

A submit hook that keeps one key per intent, times out requests, and cleans up:

```tsx
import { useCallback, useEffect, useRef, useState } from 'react';

type Result = 'idle' | 'submitting' | 'done' | 'unknown';

/**
 * One idempotency key per intent. `newKey` should come from a secure source
 * (for example a native UUID module), and `persist` should write to storage before sending.
 */
export function useIdempotentSubmit(
  url: string,
  newKey: () => string,
  persist: (key: string | null) => Promise<void>,
  initialKey: string | null = null,
) {
  const keyRef = useRef<string | null>(initialKey);
  const controllerRef = useRef<AbortController | null>(null);
  const [result, setResult] = useState<Result>('idle');

  useEffect(() => () => controllerRef.current?.abort(), []); // abort in-flight request on unmount

  const submit = useCallback(async (body: object) => {
    if (controllerRef.current) return; // already in flight
    if (!keyRef.current) {
      keyRef.current = newKey();
      await persist(keyRef.current);
    }
    const controller = new AbortController();
    controllerRef.current = controller;
    const timer = setTimeout(() => controller.abort(), 15_000);
    setResult('submitting');
    try {
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Idempotency-Key': keyRef.current },
        body: JSON.stringify(body),
        signal: controller.signal,
      });
      if (res.status === 409 || res.status >= 500) {
        setResult('unknown'); // retry later with the same key
      } else {
        keyRef.current = null; // final answer: next intent gets a new key
        await persist(null);
        setResult('done');
      }
    } catch {
      setResult('unknown'); // timeout or network error: keep the key
    } finally {
      clearTimeout(timer);
      controllerRef.current = null;
    }
  }, [url, newKey, persist]);

  return { result, submit };
}
```

What happens internally:

* `keyRef` holds the key across renders without re-rendering. It's created once per intent and persisted (via the `persist` callback, for example to MMKV) before the first request; on app restart, the screen passes the stored key back as `initialKey`.
* `AbortController` cancels the `fetch` after 15 seconds. The timer is cleared in `finally`, and the effect's cleanup aborts any in-flight request when the screen unmounts, so no state update happens on an unmounted component.
* A timeout, network error, `409` or `5xx` leaves the key in place: the next `submit` is a retry of the same intent. Only a final response clears it.
* React Native doesn't provide `crypto.randomUUID` in every runtime, so the hook takes `newKey` as a parameter — typically backed by a native module or a library using the platform's secure random source. The key is a short string in the JS heap; nothing sensitive crosses to native besides the request itself.

---

## 16. FinTech Example

### PayFlow's Idempotency Service

| Concern | PayFlow design |
| ------- | -------------- |
| Required on | Create order, confirm, capture, refund, payout, cancel |
| Scope | `(merchant_id, endpoint, key)` |
| Storage | Same relational database and transaction as the business objects; partitioned by day |
| Retention | A fixed window (24 hours illustrative), documented to merchants |
| Fingerprint | SHA-256 of canonical JSON; mismatch → `422` |
| Concurrency | Unique insert + lease; concurrent duplicate → `409` with `Retry-After` |
| Replayed responses | Same status and body, plus a header marking the replay |
| Not stored | Auth failures, validation errors, rate limits, transient `5xx` before work started |
| Downstream | Attempt ID as bank reference; recovery points; inquiry for non-deduplicating banks |
| Consumers | Inbox tables in every service consuming payment events |

### Signals PayFlow Monitors

| Metric | What a change means |
| ------ | ------------------- |
| Replay rate per merchant | Rising: their network or timeouts are flaky |
| Mismatch (`422`) rate | A merchant has a key-reuse bug |
| Conflict (`409`) rate | Client timeouts shorter than server processing time |
| Keys stuck `IN_PROGRESS` past lease | Crashes or bank calls hanging |
| Requests without keys on money endpoints | Should be zero — reject them |

### Multi-Region

If PayFlow runs in two regions, the same key must not be processed independently in both. Keys (and the payments they guard) are **homed** in one region — for example by merchant — and requests that land in the other region are forwarded there. Eventually consistent replication of keys would allow two regions to both "insert first" and both execute.

---

## 17. EdTech Example

| EduVerse operation | Idempotency design |
| ------------------ | ------------------ |
| Checkout | Key per order intent, persisted in the app; backend maps it to one order |
| Enrol after payment | Inbox on `order.paid` event IDs + conditional `PENDING → PAID` |
| Refund from support dashboard | Key per refund intent, shown in the UI so agents can see "already processed" |
| Offline quiz submission | Key per submission stored in the outbox; server dedupes on sync ([Offline Sync](../../08-system-design/offline-sync/README.md)) |
| Certificate issuance | Natural key `(student, course)` with a unique constraint |
| Receipt emails | Event-ID dedupe before sending; email providers may also accept a dedupe key |

---

## 18. AI Example

* **Agents retry tool calls.** LLM agents often re-issue a tool call after a timeout or when they lose track of state. Every money-moving tool exposed to an agent must take an idempotency key derived from the *user-approved intent* (for example, the confirmation ID the user tapped), not generated fresh by the model on each call.
* **Duplicate-intent detection.** A model can flag "you bought this course 2 minutes ago — buy again?" before a new key is created, catching human double-purchases that idempotency correctly allows.
* **Anomaly detection on replay and mismatch rates** helps PayFlow spot merchants with broken retry logic before it causes incidents.
* **Exactly-once for feature pipelines.** Fraud-model feature counters (payments per card per hour) must deduplicate events by ID too, or retries inflate velocity features and cause false declines.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing a public payments API, you would accept an idempotency key on every mutating request and replay the original response for retries. |
| **Adyen** | If designing connections to many acquirers, you would derive each acquirer reference deterministically so retries and inquiries always refer to the same transaction. |
| **Razorpay** | If designing refunds and payouts for merchants, you would require keys and reject reuse with a different body. |
| **Cashfree** | If designing a payouts API, you would combine idempotency keys with recovery points around bank transfer calls. |
| **PhonePe** | If designing a high-volume transfer system, you would make ledger postings naturally idempotent with unique posting IDs. |
| **Teachmint** | If designing fee collection for schools, you would make enrolment updates idempotent on payment event IDs. |

---

## 20. Architecture Insight

A Staff Engineer treats idempotency as a **system property** that must hold across every hop, not a feature of one endpoint.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Key source | Client-generated per intent — exact | Server-derived from content — no client changes, false duplicates |
| Storage | Same DB as effects — atomic | Separate cache — faster, breaks atomicity |
| Retention | Long — safe late retries, more storage | Short — cheaper, clients must check status sooner |
| Concurrent duplicates | 409 immediately — simple | Wait for first to finish — friendlier, holds connections |
| Downstream | Recovery points + inquiry — correct | Re-send and hope — simple, duplicates |

How experienced teams apply this:

* **Mandatory keys** on every money-moving endpoint; requests without them are rejected.
* **Insert-first claims** with leases, in the same transaction as effects.
* **Deterministic downstream references** and recovery points around external calls.
* **Inbox tables** in every consumer; **outbox** in every producer.
* **Client SDKs** that create, persist and reuse keys automatically, so merchants can't get it wrong ([Payment SDK](../payment-sdk/README.md)).

Experienced engineers ask:

> "If every message in this flow were delivered twice, and the process crashed between any two lines, would exactly one payment exist?"

---

## 21. Design Decision Lab

**Scenario:** Merchants complain that their retries sometimes create duplicate refunds. A PayFlow engineer proposes deduplicating automatically by hashing each refund request's body and ignoring identical requests within 10 minutes, so merchants don't need to change anything. Another proposes requiring a client-generated `Idempotency-Key` header, plus a body fingerprint to catch misuse.

**Should the team:**

* **Option A** — Deduplicate by request-body hash within a time window?
* **Option B** — Require client-generated idempotency keys, with fingerprints?

<!-- diagram: diagrams/13-key-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow refunds API<br/>merchants retry on timeouts"] --> A
    Start --> B
    subgraph A["Option A — dedupe by<br/>request body hash"]
        A1["no client changes"] --> A2["two genuine ₹500 refunds<br/>look like one retry"]
    end
    subgraph B["Option B — client key<br/>+ body fingerprint"]
        B1["intent identified exactly"] --> B2["retries safe · misuse<br/>detected as 422"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A guesses intent from content. Two genuinely separate ₹500 refunds on the same payment — a parent refunded for two dropped modules — have identical bodies and would be wrongly merged. Meanwhile a retry that arrives after 10 minutes, or whose JSON fields come in a different order, isn't recognized and executes again. The server can't distinguish "same intent, sent twice" from "two intents that look alike", because only the client knows.

Option B lets the client state its intent explicitly. Retries carry the same key and are replayed; separate refunds carry different keys and both execute; reusing a key with a different body is caught as a bug. It requires merchant changes, which PayFlow eases by generating and persisting keys automatically in its SDKs and making the header mandatory on new API versions.

Production systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| RFC 9110, HTTP Semantics | Definition of idempotent methods |
| IETF draft: The Idempotency-Key HTTP Header Field | Standardization of the header |
| [HashMap](../../02-data-structures/09-hashmap/README.md) | The data structure behind key lookups |

---

## Chapter Summary

* Networks can't deliver exactly once, so payments combine at-least-once delivery with idempotent processing to get exactly-once effects.
* Make writes naturally idempotent where possible: unique constraints, conditional updates, versioned writes.
* An idempotency key identifies one client intent; the server stores it with a fingerprint, state and response, and replays the response for retries.
* Claim keys by inserting first; concurrent duplicates get `409`; reuse with a different body gets `422`.
* Commit the key with its effect in one transaction, and use recovery points with deterministic references around external calls.
* Propagate references downstream, and deduplicate consumers with inbox tables.
* Clients create one key per intent, persist it before sending, reuse it for every retry, and stop retrying before the server's retention window ends.

**Next chapters:** [Retry](../retry/README.md) · [Payment Routing](../payment-routing/README.md) · [Payment SDK](../payment-sdk/README.md)

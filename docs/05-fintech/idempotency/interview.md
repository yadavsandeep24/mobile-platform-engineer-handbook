# Idempotency — Interview Questions

## Beginner

1. What does idempotent mean?
2. Which HTTP methods are idempotent, and why does it matter for payments?
3. What is an idempotency key?
4. Why must a client reuse the same key when it retries?
5. Why can't the network simply guarantee exactly-once delivery?

## Intermediate

1. Walk through how a server handles a request with an idempotency key.
2. Why does the server store a fingerprint of the request?
3. How do you make a database write naturally idempotent?
4. What is the inbox pattern, and when do you need it?
5. Where should a mobile app create and store idempotency keys?

## Senior

1. Two requests with the same key arrive at the same time. What happens?
2. The server crashes in the middle of a refund that calls a bank. How does a retry avoid a double refund?
3. Why should idempotency keys live in the same database as the business data?
4. How long should keys be retained, and what happens after that?
5. A merchant's duplicate-refund complaints continue even though they send keys. How do you investigate?

## Staff Engineer

1. Design PayFlow's idempotency layer for all money-moving APIs.
2. How do you guarantee idempotency across multiple regions?
3. How would you expose payment tools to an AI agent so that agent retries can never double-charge?

---

# Model Interview Answers

## Beginner

### Q1. What does idempotent mean?

**Answer**

An operation is idempotent if doing it several times has the same effect as doing it once. Setting an order's status to "paid" is idempotent; adding ₹500 to a balance is not. In payments, we want operations to be idempotent so that a retry after a network failure can't charge or refund twice.

---

### Q2. Which HTTP methods are idempotent, and why does it matter for payments?

**Answer**

HTTP defines GET, HEAD, PUT, DELETE, OPTIONS and TRACE as idempotent; POST is not. Creating a payment or a refund is usually a POST, so repeating it would normally create a second payment or refund. That's why payment APIs add an idempotency key to POST requests: it makes those specific requests safe to repeat.

---

### Q3. What is an idempotency key?

**Answer**

It's a unique value, usually a random UUID, that the client generates for one intended operation and sends with every attempt of it, typically in an `Idempotency-Key` header. The server remembers the key and the result of the first attempt. If the same key arrives again, the server returns the stored result instead of performing the operation again.

---

### Q4. Why must a client reuse the same key when it retries?

**Answer**

The key is how the server recognizes a retry. If the client generates a new key for each attempt, every retry looks like a brand-new request, and a retry after a lost response creates a duplicate payment. The key must represent the user's intent — "pay for this order" — not each individual HTTP attempt.

---

### Q5. Why can't the network simply guarantee exactly-once delivery?

**Answer**

When a client sends a request and gets no reply, it can't know whether the request was lost, failed, or succeeded with the reply lost. Choosing not to retry risks losing operations; choosing to retry risks repeating them. No protocol over an unreliable network can remove that uncertainty, so systems retry and make the receiver detect repeats.

---

## Intermediate

### Q1. Walk through how a server handles a request with an idempotency key.

**Answer**

It computes a fingerprint of the request, then tries to insert the key as IN_PROGRESS under a unique constraint scoped to the merchant. If the insert succeeds, it executes the operation and stores the response, marking the key COMPLETED — ideally in the same transaction as the business write. If the key exists with a different fingerprint, it returns 422. If it exists and is COMPLETED, it replays the stored status and body. If it's still IN_PROGRESS, it returns 409 so the client retries later. Lookups and inserts cost O(log n) with a B-tree index.

---

### Q2. Why does the server store a fingerprint of the request?

**Answer**

To tell a genuine retry from a bug. If a client reuses key K1 for a ₹900 refund after using it for ₹500, returning the old ₹500 response would hide the mistake, and executing the ₹900 request would break the one-key-one-operation guarantee. Comparing a hash of the method, path and canonical body detects the mismatch and returns an error. SHA-256 over a few kilobytes is negligible cost.

---

### Q3. How do you make a database write naturally idempotent?

**Answer**

Replace increments and blind inserts with writes that can only apply once. Use unique constraints on deterministic IDs, such as a ledger `posting_id` derived from the refund ID, so a repeat insert fails. Use conditional updates like `UPDATE orders SET status='PAID' WHERE id=7 AND status='PENDING'`, which affect zero rows the second time. Use version numbers for optimistic concurrency. These protect even when an idempotency key is missing or misused.

---

### Q4. What is the inbox pattern, and when do you need it?

**Answer**

Any consumer of at-least-once messages — webhooks, queue events — needs it. The consumer inserts each message's event ID into a processed-events table in the same transaction as the effect it applies. A redelivered message violates the unique constraint, so the consumer acknowledges it and does nothing. It's the consumer-side counterpart to the producer's outbox. On mobile backends, it's what stops a duplicate `order.paid` webhook from enrolling a student twice or sending two receipts.

---

### Q5. Where should a mobile app create and store idempotency keys?

**Answer**

Create the key when the user's intent begins — when they tap Pay or open checkout for an order — and persist it before sending the first request: Room on Android, Core Data or a file on iOS, a local database in Flutter, MMKV or similar in React Native. Reuse it for every retry, including after an app restart or process death, and delete it only when the operation reaches a final state. Keys held only in memory vanish when the OS kills the app, which often happens while the user is in a UPI or banking app.

---

## Senior

### Q1. Two requests with the same key arrive at the same time. What happens?

**Answer**

Both try to insert the key; the database's unique constraint lets exactly one succeed. The winner executes. The loser gets a unique violation, reads the existing record, sees IN_PROGRESS with a matching fingerprint and returns 409 with `Retry-After`, or waits briefly and re-reads. When the client retries, it receives the replayed response. Using check-then-insert instead would let both see "not found" and both execute. Monitor 409 rates per merchant: a high rate means client timeouts are shorter than server processing time.

---

### Q2. The server crashes in the middle of a refund that calls a bank. How does a retry avoid a double refund?

**Answer**

Split the operation into atomic phases with recovery points stored on the key record. Phase 1 creates the refund attempt with a deterministic bank reference and commits. Then the bank is called with that reference. Phase 2 records the bank's answer; phase 3 posts ledger entries and the response. If the process dies during the bank call, the key's lease expires, a retry claims it, sees the recovery point after phase 1, and inquires about the existing reference (or resends it if the bank deduplicates by reference). It never creates a new reference. Track keys stuck IN_PROGRESS past their lease as an alert.

---

### Q3. Why should idempotency keys live in the same database as the business data?

**Answer**

So that marking the key completed and writing the effect commit atomically. If keys live in Redis and refunds in PostgreSQL, a crash between the two writes leaves inconsistent state: a refund without a completed key (the retry refunds again) or a completed key without a refund (the retry replays a success that never happened). Same-database transactions remove that window. If separate stores are unavoidable, recovery points and natural idempotency on the business tables are required.

---

### Q4. How long should keys be retained, and what happens after that?

**Answer**

Long enough to cover every automatic and reasonable manual retry — often around a day — and documented to clients. After retention, the key is deleted and a retry would execute as new, so clients must stop retrying before then and switch to querying the operation's status (by order ID or merchant reference). Retention is a storage trade-off: keys per day × record size × days. Partitioning the table by day makes expiry a cheap partition drop.

---

### Q5. A merchant's duplicate-refund complaints continue even though they send keys. How do you investigate?

**Answer**

Pull the duplicate refunds and their request logs. Check whether the two refunds carried different keys — the usual cause is a key generated per HTTP attempt or per retry loop, or a new key after an app restart because it wasn't persisted. Check for retries arriving after the retention window. Check whether their own job queue processed a refund task twice, each generating a key. On PayFlow's side, confirm no store or replication issue let the same key execute twice (there should be a unique constraint violation trail). Share the findings, recommend persisting keys per intent, and consider SDK changes that manage keys for them.

---

## Staff Engineer

### Q1. Design PayFlow's idempotency layer for all money-moving APIs.

**Answer**

**Contract:** `Idempotency-Key` mandatory on create, confirm, capture, refund, payout and cancel; scope `(merchant, endpoint, key)`; documented retention; 422 on fingerprint mismatch; 409 on concurrent duplicates; faithful replay with a replay header.

**Storage:** a key table in the same database and shard as the business objects, partitioned by day.

**Execution:** a shared middleware that claims keys with insert-first and a lease, runs handlers as phases with recovery points, and commits the final response with the effects. Downstream: deterministic references and inquiry for banks.

**Consumers:** inbox tables in every service.

**SDKs:** create and persist keys automatically.

**Observability:** replay, mismatch and conflict rates per merchant; stuck IN_PROGRESS keys; requests without keys rejected and counted.

**SLO:** the middleware adds only milliseconds of p99 latency.

**Rollout:** make keys optional-but-honoured first, measure adoption, then mandatory in a new API version with a migration window.

---

### Q2. How do you guarantee idempotency across multiple regions?

**Answer**

Avoid two regions independently accepting the same key. Home each merchant (or each payment) in one region, store its keys and business data there with strong consistency, and forward requests that arrive elsewhere to the home region. If a region fails over, the standby takes ownership only after replication has caught up, or with a fence, so the old primary can't also execute. Eventually consistent, multi-writer key stores allow both regions to "insert first" and both execute. The cost is cross-region latency for misrouted requests, mitigated by routing clients to their merchant's home region. Track cross-region forwards and failover drills as part of reliability work.

---

### Q3. How would you expose payment tools to an AI agent so that agent retries can never double-charge?

**Answer**

Separate intent approval from execution. The agent proposes a purchase; the user approves it in a confirmation UI, which creates an intent with a server-generated ID bound to amount, payee and user. The payment tool takes that intent ID and uses it as the idempotency key; the model can't mint new keys or change amounts. However many times the agent repeats the call, the server executes once and replays the result. Add server-side spending limits and per-intent expiry, log every tool call with the intent ID, and evaluate agents with scenarios where tools time out, to confirm they check status instead of creating new intents.

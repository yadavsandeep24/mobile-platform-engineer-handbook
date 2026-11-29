# Offline Sync — Interview Questions

## Beginner

1. What does "offline-first" or "local-first" mean?
2. What is an outbox, and why do apps use one?
3. Why should records created offline use client-generated IDs?
4. What is a sync conflict?
5. How is offline storage different from a cache?

## Intermediate

1. How does cursor-based delta sync work?
2. What is last-writer-wins, and what are its problems?
3. Explain a three-way merge.
4. Why do deletes need tombstones?
5. How do you make pushing changes idempotent?

## Senior

1. What is a CRDT? Give two examples and where you'd use them.
2. How would you handle a user who has been offline for three weeks with hundreds of pending changes?
3. Why shouldn't balances or inventory be merged on the client?
4. How do local database schema migrations interact with sync?
5. How do you test an offline sync system?

## Staff Engineer

1. Design offline-capable notes for EduVerse across phone, tablet, and web.
2. Design offline attendance for schools with connectivity only once a day.
3. Build or buy: how would you evaluate a sync framework versus a custom sync engine?

---

# Model Interview Answers

## Beginner

### Q1. What does "offline-first" or "local-first" mean?

**Answer**

It means the app reads and writes data on the device first — in a local database — and synchronizes with the server in the background when the network is available. The UI never waits for the network for ordinary actions, so the app feels instant and keeps working without connectivity. The server is still important for sharing data across devices and users, but it isn't on the critical path of every tap.

---

### Q2. What is an outbox, and why do apps use one?

**Answer**

An outbox is a durable, ordered queue of local changes waiting to be sent to the server. When the user edits something, the app writes the change and an outbox entry in the same database transaction. A sync worker sends entries when online and deletes them once the server acknowledges them. It guarantees that changes survive app restarts, crashes, and long periods offline, and that they're sent in order.

---

### Q3. Why should records created offline use client-generated IDs?

**Answer**

If the server assigned IDs, an offline device couldn't give a new record its permanent identity, and other records couldn't reference it until after sync, requiring ID remapping. With client-generated UUIDs, every record has its final ID from the moment it's created, related records can point to it immediately, and retried uploads can be recognized as the same record, preventing duplicates.

---

### Q4. What is a sync conflict?

**Answer**

A conflict occurs when two replicas — two devices, or a device and the server — change the same data without having seen each other's change. For example, a note's title is edited on a phone and a tablet while both are offline. When they sync, the system must decide what the final value is: keep one, merge them, or ask the user.

---

### Q5. How is offline storage different from a cache?

**Answer**

A cache holds disposable copies of server data; the system can delete it at any time and simply refetch. Offline storage holds data the user depends on — unsynced edits, offline submissions, downloaded content — that may exist nowhere else yet. It must be stored durably (not in cache directories the OS can purge), migrated carefully across app versions, and never cleared without the user's consent.

---

## Intermediate

### Q1. How does cursor-based delta sync work?

**Answer**

The server maintains an ordered change log or a monotonically increasing version per change. The client stores the cursor of the last change it applied and requests changes after it, receiving a page of changes and a new cursor. It applies the page in a database transaction and saves the new cursor only afterwards, repeating until there are no more pages. Because application is idempotent (upsert by ID and version), a crash mid-sync just repeats some work. Only changed data travels over the network.

---

### Q2. What is last-writer-wins, and what are its problems?

**Answer**

Last-writer-wins resolves conflicts by keeping the version written last, by timestamp or by server receive order. It's simple and always produces a single value. Its problems: it silently discards the other edit, even when the two edits touched different fields; and if it uses device timestamps, clock skew or a user changing the clock can make an older edit win. It's acceptable for small, independent values like settings, especially using server order.

---

### Q3. Explain a three-way merge.

**Answer**

A three-way merge compares two changed versions with their common ancestor — the base version both edits started from. For each field: if only one side changed it, take that side's value; if both made the same change, take it; if both changed it differently, it's a true conflict that needs a rule or the user. Without the base, you can't tell whether a difference is a change on one side or the other. It requires storing the base version with each edit.

---

### Q4. Why do deletes need tombstones?

**Answer**

If a device deletes a row by removing it, there's nothing left to sync — other devices never learn about the deletion, and a later sync from a device that still has the record can resurrect it. A tombstone marks the record as deleted (with a version), syncs like any other change, and tells every replica to remove the item. Tombstones are purged after all devices have caught up, or after a retention period beyond which old devices must do a full resync.

---

### Q5. How do you make pushing changes idempotent?

**Answer**

Give every mutation a unique client-generated ID and send it with the change. The server records processed mutation IDs (with an expiry) and, on seeing a repeat, returns the original result without applying it again. Combined with idempotent operations — "set field X to Y at base version 7" rather than "increment" — retries after timeouts or crashes are harmless. The client deletes outbox entries only after the server confirms them, including confirmations of duplicates.

---

## Senior

### Q1. What is a CRDT? Give two examples and where you'd use them.

**Answer**

A conflict-free replicated data type is a data structure whose replicas can be updated independently and merged in any order, any number of times, always converging to the same state — because the merge is commutative, associative, and idempotent. A G-counter keeps a count per replica and merges by taking the maximum per replica; it fits "minutes studied" or like counts across devices. An OR-set (observed-remove set) tracks adds and removes with unique tags, so concurrent add and remove resolve predictably; it fits tags or bookmarks. Text CRDTs power collaborative editing. The costs are metadata size and complexity.

---

### Q2. How would you handle a user who has been offline for three weeks with hundreds of pending changes?

**Answer**

Keep the outbox durable and bounded only by safety limits, and warn the user if changes have been waiting a long time. On reconnect, push in ordered batches with progress shown, using idempotent mutation IDs so interruptions are safe. Expect conflicts: three-way merge where possible and collect true conflicts for review instead of interrupting per item. If the server's change log no longer reaches back to the device's cursor (tombstones purged), the client must first push its pending changes, then perform a full resync of the affected data and re-apply any unpushed edits on top. Monitor outbox age and size distributions to see how common this is.

---

### Q3. Why shouldn't balances or inventory be merged on the client?

**Answer**

They represent constrained, shared resources whose correctness depends on a global order of operations. Two offline devices each spending ₹800 from ₹1,000, or two clerks selling the last seat, can't both be valid, and no merge rule fixes it after the fact. These must be server-authoritative: the client records intents (with idempotency keys), shows them as pending, applies conservative offline limits, and the server accepts or rejects each in a single, ordered ledger. The UI must handle rejections clearly.

---

### Q4. How do local database schema migrations interact with sync?

**Answer**

Devices run many app versions, each with its own local schema, while the server has one API. Local migrations must preserve unsynced data — including outbox entries in old formats — and run reliably on startup, tested from every supported old version. The sync protocol must be versioned and backward compatible: the server must accept mutations from old clients (or translate them), and new fields must be optional so old clients don't break. A failed migration must never delete user data; keep a recovery path, such as pushing the old outbox before migrating.

---

### Q5. How do you test an offline sync system?

**Answer**

Unit test merge functions and CRDTs with property-based tests checking convergence, commutativity, and idempotency. Integration test the sync engine with fake servers that inject latency, timeouts, duplicate responses, and failures mid-batch. Run multi-device scenarios: concurrent offline edits, deletes versus edits, devices offline beyond tombstone retention, and clock changes. Kill the app at random points during sync and verify no data is lost or duplicated. Test migrations from every supported old version with pending outboxes. In production, monitor outbox age, conflict rates, and sync failure reasons.

---

## Staff Engineer

### Q1. Design offline-capable notes for EduVerse across phone, tablet, and web.

**Answer**

Each client keeps notes in a local store (SQLite on mobile, IndexedDB on web) with client UUIDs, server version, dirty flags, and tombstones; the UI observes the local store. Edits write the note and an outbox mutation (field-level patch plus base version and mutation ID) in one transaction. The server applies mutations idempotently, performs three-way merges against the base, records true same-field conflicts as alternate revisions, and appends every change to a per-user change log. Clients pull by cursor, in pages, on foreground, after edits, and via background refresh; pushes and pulls are batched. For long bodies, consider a text CRDT for character-level merging. Surface sync state quietly, and show conflicts with both versions. Track outbox age, conflict rate, and sync errors per platform and version, and test with multi-device chaos scenarios.

---

### Q2. Design offline attendance for schools with connectivity only once a day.

**Answer**

Model attendance as append-only events — (studentId, classSessionId, status, recordedBy, deviceTime, eventId) — so recording never conflicts. Preload rosters and timetables during the daily sync, and record events locally with client UUIDs. During the daily window, push events in batches with idempotent IDs and pull roster updates by cursor. The server computes the final attendance per student and session with clear rules for corrections (a later correction event by the teacher supersedes, ordered by server receipt plus explicit "corrects eventId" references, not device time). Handle multiple devices in one class by deduplicating on student and session. Show teachers what has synced, alert administrators when a school hasn't synced for days, and store everything encrypted on device since it's student data.

---

### Q3. Build or buy: how would you evaluate a sync framework versus a custom sync engine?

**Answer**

Start from requirements: data model and volume, conflict semantics per type, platforms (Android, iOS, web, Flutter, React Native), offline duration, security and data residency, and backend integration. Evaluate frameworks on whether their conflict model fits your data (not just LWW), support for partial sync and permissions, schema evolution, observability, performance with your data sizes, licensing and cost, vendor lock-in, and maturity on every platform you ship. A custom engine gives full control and fits unusual constraints (money, regulatory rules) but costs significant ongoing engineering, especially for testing and migrations. A common middle path is a well-tested open-source local database with a custom sync protocol. Prototype the hardest scenario — multi-device conflicts and long offline periods — before committing.

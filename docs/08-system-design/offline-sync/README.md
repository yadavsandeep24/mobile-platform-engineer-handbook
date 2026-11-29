# Offline Sync

> **Volume 8 – System Design**
>
> *"The network is a feature that is sometimes available."*

---

## 1. Introduction

Priya studies with EduVerse on a bus with no signal and at home on patchy Wi-Fi. On the bus, she renames her note "Cells" to "Cell Biology" on her phone and answers a quiz. At home, before the phone has synced, she opens the same note on her tablet and adds a paragraph to its body.

When both devices reconnect, the system must:

* Never lose the quiz answers she submitted offline.
* Keep **both** edits to the note — the new title and the new paragraph.
* Tell her clearly if two edits truly collide.
* Do all of this without making her wait for the network while she studies.

That's **offline sync**: letting an app work fully on local data and reconciling changes with the server — and with the user's other devices — whenever connectivity allows. It's central to mobile system design because mobile networks are unreliable by nature, and users expect apps to work in lifts, on trains, and in places where the network is slow or expensive.

This chapter covers local-first architecture, outboxes, change feeds, conflict resolution (last-writer-wins, three-way merges, and CRDTs), deletes, and when **not** to merge — such as with money.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    P["phone · offline on the bus<br/>edits note title, answers quiz"] --> S["server"]
    T["tablet · offline at home<br/>edits the same note's body"] --> S
    S --> Q["when both reconnect:<br/>keep both edits? which wins?"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Design a local-first app where the UI reads and writes a local database.
* Queue changes durably in an outbox and push them idempotently.
* Pull server changes incrementally with cursors (delta sync).
* Choose conflict strategies: last-writer-wins, server-authoritative, field-level merge, CRDTs, or user resolution.
* Handle deletes with tombstones and avoid clock-skew bugs.
* Explain why financial data needs server authority rather than merging.

---

## 2. Why Does Offline Sync Matter?

### Networks Fail Constantly on Mobile

A phone moves between Wi-Fi, 4G, 2G, and no signal many times a day. Requests that work in the office fail in a lift. Apps that call the server for every action freeze, show spinners, and lose work when the request fails.

### Offline-First Grew Out of Real Needs

Early mobile apps cached responses and hoped for the best. Systems such as CouchDB with PouchDB (replication between server and device databases), and later mobile sync products, showed that devices could hold a real database and replicate changes. Research on **conflict-free replicated data types (CRDTs)**, formalized by Marc Shapiro and colleagues in 2011, showed how replicas can accept edits independently and still converge.

### Local-First Feels Faster Even Online

When the UI reads and writes local data, every action is instant — even with a perfect connection. Sync becomes a background concern, invisible until something needs the user's attention.

> **Clarification:** Offline sync is not caching. A cache is disposable ([Caching](../caching/README.md)); an offline store holds the user's **unsynced work** and must never be cleared casually.

---

## 3. Problem Statement

> **How can an app let users read and change data without a network, then reconcile those changes with the server and other devices — without losing data, duplicating actions, or silently overwriting edits?**

### EduVerse

Notes edited on several devices; quiz answers submitted offline; lesson progress tracked across phone and tablet; downloaded lessons available without a connection.

### PayFlow

Viewing transaction history offline; drafting payments; offline payment intents with strict limits; never merging balances on the device.

### Engineering Challenge

| Application     | Offline data | Conflict approach |
| --------------- | ------------ | ----------------- |
| Messaging App | Outgoing messages | Append-only, ordered by server |
| Video Streaming | Watch progress | Max progress / latest wins |
| FinTech App | Payment intents | Server-authoritative ledger |
| EdTech App | Notes, quiz answers, progress | Field merge; append-only; counters |
| AI Assistant | Chat history, drafts | Append-only per conversation |

Engineers must decide:

* Which data must be available offline, and how much storage it may use?
* How are local changes recorded and sent reliably?
* How does the client learn about server changes efficiently?
* What happens when two replicas change the same thing?

---

## 4. Internal Working

### Local-First Architecture

The UI talks only to a **local database** (SQLite via Room, Core Data or SwiftData, Drift, WatermelonDB, and so on). A **sync engine** runs in the background: it pushes local changes and pulls remote ones. The UI observes the database, so remote changes appear automatically.

<!-- diagram: diagrams/02-local-first.mmd -->
```mermaid
flowchart TB
    UI["UI"] <-->|"read / write instantly"| DB["local database<br/>source of truth for the UI"]
    DB --> O["outbox · pending changes"]
    O -->|"push when online"| SE["sync engine"]
    SE -->|"pull changes since cursor"| DB
    SE <--> SRV["server"]
```

### Pushing: The Outbox

Every local change writes the new data **and** an outbox entry in a **single transaction**, so neither can exist without the other. Each entry has a unique `mutationId`. The sync worker sends entries in order; the server applies each mutation idempotently, recognizing repeated IDs, so retries after a timeout never duplicate work. This is the durable [queue](../../02-data-structures/07-queue/README.md#16-fintech-example) pattern applied to all edits.

<!-- diagram: diagrams/03-outbox.mmd -->
```mermaid
flowchart TB
    E["user edits note"] --> Tx["one transaction:<br/>update note + insert outbox row"]
    Tx --> W["sync worker · network available"]
    W --> Send["send mutation with mutationId"]
    Send -->|"200 or duplicate"| Del["delete outbox row"]
    Send -->|"error"| Retry["retry with backoff"]
```

### Pulling: Change Feeds and Cursors

The server keeps an ordered log of changes. The client asks for changes **since its last cursor**, applies them in a transaction, and only then saves the new cursor. If the app dies mid-sync, it simply asks again from the old cursor — applying the same changes twice must be harmless (idempotent upserts by ID and version).

<!-- diagram: diagrams/04-pull-cursor.mmd -->
```mermaid
flowchart TB
    C["GET /changes?since=cursor_812"] --> R["server returns changes 813–860<br/>and next cursor 860"]
    R --> A["apply changes in a transaction"]
    A --> S["save cursor 860"]
    S --> M{"more pages?"}
    M -->|"yes"| C
```

### Conflicts

A conflict happens when two replicas change the same data without seeing each other's change. Strategies:

<!-- diagram: diagrams/05-conflict-strategies.mmd -->
```mermaid
flowchart TB
    C["concurrent edits"] --> L["last-writer-wins<br/>simple · loses an edit"]
    C --> SA["server-authoritative<br/>e.g. balances"]
    L ~~~ F["field-level merge<br/>keeps different fields"]
    SA ~~~ CR["CRDT<br/>always converges"]
    C --> F
    C --> CR
    F ~~~ U["ask the user<br/>important text"]
    C --> U
```

| Strategy | How it works | Good for | Risk |
| -------- | ------------ | -------- | ---- |
| Last-writer-wins (LWW) | Keep the version with the latest timestamp or server order | Settings, simple fields | Silently drops the other edit |
| Server-authoritative | Server validates and decides; client re-bases | Money, inventory, permissions | Offline actions can be rejected |
| Field-level (three-way) merge | Compare both versions with their common base, field by field | Records with independent fields | True same-field conflicts remain |
| CRDTs | Data types whose merge always converges | Counters, sets, collaborative text | Complexity, metadata size |
| User resolution | Show both versions | Important free text | Interrupts the user |

### Why Device Timestamps Are Dangerous

Device clocks are often wrong by seconds or minutes, and users can change them. LWW using device time can keep an **older** edit just because its device's clock ran fast. Prefer server-assigned order, version numbers, or hybrid logical clocks.

<!-- diagram: diagrams/06-clock-skew.mmd -->
```mermaid
flowchart TB
    A["phone edits at 10:05 real time<br/>clock 3 min fast → stamps 10:08"] --> X["LWW by device time"]
    B["tablet edits at 10:07 real time<br/>clock correct → stamps 10:07"] --> X
    X --> W["phone wins although tablet<br/>edited later"]
    W --> F["use server order, hybrid clocks,<br/>or versions instead"]
```

### Deletes and Tombstones

If a device simply removes a row, other devices never learn about the deletion — and the next sync may resurrect the item. Instead, record a **tombstone** (`deleted = true`, with a version) that syncs like any other change, and purge tombstones only after every device has caught up.

<!-- diagram: diagrams/09-tombstones.mmd -->
```mermaid
flowchart TB
    D["phone deletes note 9"] --> T["store tombstone<br/>id 9 · deleted · version 12"]
    T --> S["sync to server"]
    S --> O["tablet pulls tombstone → deletes note 9"]
    S --> G["purge tombstones after<br/>all devices have synced"]
```

---

## 5. Sync Data Representation

Each synced table carries metadata:

| Column | Purpose |
| ------ | ------- |
| `id` | Client-generated UUID — records can be created offline without asking the server |
| `version` | Server version the local copy is based on (the merge base) |
| `updated_at` | Display only — not used to resolve conflicts |
| `dirty` | Has local changes not yet pushed |
| `deleted` | Tombstone flag |

The outbox:

| Column | Purpose |
| ------ | ------- |
| `mutation_id` | Unique ID for idempotent processing |
| `entity`, `entity_id` | What changed |
| `op` | create / update / delete |
| `payload` | Changed fields |
| `base_version` | Version the edit was made on |
| `attempts`, `last_error` | Retry state |

And a single **sync cursor** per feed, saved only after changes are applied.

> **Note:** Client-generated UUIDs remove a whole class of problems: records created offline already have their permanent ID, so related records can reference them before the server has ever seen them.

---

## 6. Step-by-Step Execution

Priya's note `n1` is at server version 7: `title = "Cells"`, `body = "Notes A"`.

<!-- diagram: diagrams/07-three-way-merge.mmd -->
```mermaid
flowchart TB
    B["base v7<br/>title: Cells · body: Notes A"] --> L["phone<br/>title: Cell Biology · body: Notes A"]
    B --> R["tablet<br/>title: Cells · body: Notes A + B"]
    L --> M["merge field by field"]
    R --> M
    M --> O["title: Cell Biology · body: Notes A + B<br/>no edit lost"]
```

**Step 1 (phone, offline):** She changes the title to "Cell Biology". The phone writes the note (dirty) and an outbox entry `{mutationId: m1, field: title, base_version: 7}`.

**Step 2 (tablet, offline):** She appends to the body: "Notes A + B". The tablet writes outbox entry `{mutationId: m2, field: body, base_version: 7}`.

**Step 3 (tablet reconnects first):** It pushes m2. The server's note is still at version 7, matching the base → apply → version 8: title "Cells", body "Notes A + B".

**Step 4 (phone reconnects):** It pushes m1 with base 7, but the server is at version 8. The server performs a **three-way merge** using version 7 as the base: the phone changed `title` (Cells → Cell Biology); the server's newer version changed only `body`. Different fields → merge cleanly → version 9: title "Cell Biology", body "Notes A + B".

**Step 5 (both pull):** Both devices pull version 9. Neither edit was lost.

**Step 6 (a true conflict):** Later, offline on both devices, she changes the title to "Biology 1" on the phone and "Cells – Unit 1" on the tablet. Both edit the same field from the same base. The server keeps the first one it receives, records the other as a conflicting revision, and the app shows "This note was edited on another device" with both titles to choose from.

Meanwhile, her offline quiz answers were **append-only** — each answer is a new record with its own ID — so they could never conflict at all.

---

## 7. Sync Cost

### Delta Sync

Sending only changes since the last cursor transfers a tiny fraction of the data. With 2,000 notes of about 2 KB each, a full sync moves about 4 MB; a delta of 20 changed notes moves about 40 KB — 100 times less.

<!-- diagram: diagrams/11-delta-sync.mmd -->
```mermaid
flowchart TB
    F["full sync · 2,000 notes × 2 KB<br/>= 4 MB every time"] --> X["slow · data-hungry"]
    D["delta sync · 20 changed notes × 2 KB<br/>= 40 KB"] --> Y["100× less data"]
```

| Operation | Cost |
| --------- | ---- |
| Push outbox | O(pending changes), batched |
| Pull delta | O(changes since cursor), paginated |
| Full resync | O(total data) — only on first install or cursor loss |
| Three-way merge | O(fields) per conflicting record |
| CRDT merge | O(replicas) for counters; O(elements) for sets |

### Batching and Scheduling

Push in batches (for example 50 mutations per request), pull in pages, and schedule background sync with platform schedulers so it runs when the network is available and the device isn't starving for battery ([Scalability §12](../scalability/README.md#12-android-example)).

---

## 8. Storage on the Device

Offline data competes for limited storage.

| Data | Policy |
| ---- | ------ |
| Unsynced changes (outbox, dirty rows) | Never evict; warn the user if they can't sync for a long time |
| User's own records (notes, history) | Keep, possibly windowed (e.g. last 12 months) |
| Downloaded content (lessons, videos) | User-controlled; evict least recently used with consent |
| Caches | Evictable at any time |

Store offline data in the app's documents or database directory, not in cache directories the OS may purge. Show storage use in settings and let users remove downloads.

---

## 9. Advantages and Risks

**Advantages:**

* Instant UI regardless of network quality.
* Work continues offline; nothing is lost when requests fail.
* Less network traffic with delta sync.
* Natural support for multiple devices per user.

**Risks:**

* **Lost edits** — careless last-writer-wins.
* **Duplicates** — non-idempotent pushes retried after timeouts.
* **Resurrected deletes** — missing tombstones.
* **Clock skew** — device timestamps deciding conflicts.
* **Schema migrations** — local databases on old app versions must upgrade safely.
* **Unbounded backlog** — a device offline for weeks with thousands of pending changes.
* **Merging what shouldn't merge** — balances, stock, seat bookings.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Result of merging one record: merged fields plus any same-field conflicts. */
data class MergeResult(val merged: Map<String, String?>, val conflicts: Map<String, Pair<String?, String?>>)

/**
 * Three-way merge: for each field, keep whichever side changed it from [base].
 * If both sides changed a field differently, prefer [remote] and report a conflict.
 */
fun threeWayMerge(
    base: Map<String, String?>,
    local: Map<String, String?>,
    remote: Map<String, String?>,
): MergeResult {
    val merged = mutableMapOf<String, String?>()
    val conflicts = mutableMapOf<String, Pair<String?, String?>>()
    for (field in base.keys + local.keys + remote.keys) {
        val b = base[field]; val l = local[field]; val r = remote[field]
        merged[field] = when {
            l == r -> l                         // same on both sides
            l == b -> r                         // only remote changed
            r == b -> l                         // only local changed
            else -> r.also { conflicts[field] = l to r }   // both changed differently
        }
    }
    return MergeResult(merged, conflicts)
}

fun main() {
    val base = mapOf("title" to "Cells", "body" to "Notes A")
    val phone = mapOf("title" to "Cell Biology", "body" to "Notes A")
    val tablet = mapOf("title" to "Cells", "body" to "Notes A + B")
    println(threeWayMerge(base, phone, tablet))
    // MergeResult(merged={title=Cell Biology, body=Notes A + B}, conflicts={})

    val phone2 = mapOf("title" to "Biology 1", "body" to "Notes A")
    val tablet2 = mapOf("title" to "Cells – Unit 1", "body" to "Notes A")
    println(threeWayMerge(base, phone2, tablet2).conflicts)
    // {title=(Biology 1, Cells – Unit 1)}
}
```

What happens internally:

* The base version is what makes merging possible: without it, you can't tell which side changed a field.
* Fields changed on only one side merge automatically; only true same-field conflicts are reported for the app to surface.
* The same function can run on the server (when a push arrives with an older `base_version`) or on the client during pull.

---

## 11. Dart Example

```dart
/// Grow-only counter CRDT: each device increments its own slot; merge takes the max per slot.
class GCounter {
  GCounter(this.deviceId, [Map<String, int>? counts]) : counts = {...?counts};
  final String deviceId;
  final Map<String, int> counts;

  void increment([int by = 1]) => counts[deviceId] = (counts[deviceId] ?? 0) + by;

  int get value => counts.values.fold(0, (a, b) => a + b);

  void merge(Map<String, int> other) {
    for (final e in other.entries) {
      final mine = counts[e.key] ?? 0;
      if (e.value > mine) counts[e.key] = e.value;
    }
  }
}

void main() {
  final phone = GCounter('phone')..increment(30);    // 30 minutes studied on the bus
  final tablet = GCounter('tablet')..increment(45);  // 45 minutes at home
  phone.merge(tablet.counts);
  tablet.merge(phone.counts);
  print('${phone.value} ${tablet.value}');           // 75 75
  phone.merge(tablet.counts);                         // merging again is harmless
  print(phone.value);                                 // 75
}
```

* Merge is commutative, associative, and idempotent — the order and number of syncs don't matter, so replicas always converge on 75 minutes.
* A plain "total minutes" field with last-writer-wins would lose one device's minutes; adding both blindly on every sync would double count.
* Counters that also decrease use a PN-counter (two G-counters: increments and decrements).

<!-- diagram: diagrams/08-g-counter.mmd -->
```mermaid
flowchart TB
    P["phone: {phone: 30, tablet: 0}"] --> M["merge = max per device"]
    T["tablet: {phone: 0, tablet: 45}"] --> M
    M --> R["{phone: 30, tablet: 45}<br/>total 75 minutes studied"]
    R --> Rp["merging again changes nothing"]
```

---

## 12. Android Example

```kotlin
import android.content.Context
import androidx.room.*
import androidx.work.*

@Entity
data class Note(
    @PrimaryKey val id: String,          // client-generated UUID
    val title: String,
    val body: String,
    val version: Long,                   // server version this copy is based on
    val dirty: Boolean = false,
    val deleted: Boolean = false,        // tombstone
)

@Entity
data class OutboxEntry(
    @PrimaryKey val mutationId: String,
    val noteId: String,
    val payloadJson: String,
    val baseVersion: Long,
    val createdAt: Long,
)

@Dao
interface NoteDao {
    @Upsert suspend fun upsertNote(note: Note)
    @Insert suspend fun enqueue(entry: OutboxEntry)
    @Query("SELECT * FROM OutboxEntry ORDER BY createdAt LIMIT 50") suspend fun nextBatch(): List<OutboxEntry>
    @Query("DELETE FROM OutboxEntry WHERE mutationId IN (:ids)") suspend fun remove(ids: List<String>)

    /** Writes the note and its outbox entry atomically. */
    @Transaction
    suspend fun saveLocally(note: Note, entry: OutboxEntry) {
        upsertNote(note.copy(dirty = true))
        enqueue(entry)
    }
}

fun requestSync(context: Context) {
    val work = OneTimeWorkRequestBuilder<SyncWorker>()
        .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
        .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, WorkRequest.MIN_BACKOFF_MILLIS, java.util.concurrent.TimeUnit.MILLISECONDS)
        .build()
    WorkManager.getInstance(context).enqueueUniqueWork("sync", ExistingWorkPolicy.KEEP, work)
}

class SyncWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        // 1. push: send nextBatch() with mutation IDs; remove() accepted ones
        // 2. pull: GET /changes?since=cursor; apply in a transaction; then save the new cursor
        return Result.success()   // Result.retry() on transient failures
    }
}
```

* `@Transaction` guarantees the note and its outbox entry are written together — a crash can't leave an edit that never syncs.
* `enqueueUniqueWork(..., KEEP)` ensures only one sync runs at a time; WorkManager persists it across process death and runs it when connected.
* The UI observes notes with a `Flow` from Room, so pulled changes appear without extra code.

---

## 13. Flutter Example

```dart
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

/// Shows sync state from the repository: pending count and last error.
class SyncStatusBar extends StatelessWidget {
  const SyncStatusBar({super.key, required this.pending, required this.lastError});
  final ValueListenable<int> pending;           // outbox size, updated by the sync engine
  final ValueListenable<String?> lastError;

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<int>(
        valueListenable: pending,
        builder: (context, count, _) => ValueListenableBuilder<String?>(
          valueListenable: lastError,
          builder: (context, error, _) {
            if (count == 0) return const SizedBox.shrink();             // synced: show nothing
            final text = error == null
                ? 'Saving $count change${count == 1 ? '' : 's'}…'
                : '$count change${count == 1 ? '' : 's'} will sync when you\'re back online';
            return Material(
              color: error == null ? Colors.blueGrey.shade50 : Colors.amber.shade100,
              child: Padding(padding: const EdgeInsets.all(8), child: Text(text)),
            );
          },
        ),
      );
}
```

* Users trust offline apps when sync state is visible but quiet: nothing when synced, a calm note while pending, and a clear message when changes are waiting for the network.
* `ValueListenableBuilder` rebuilds only the bar when the counts change, not the whole screen.
* `ValueListenable` comes from `package:flutter/foundation.dart`; a `ValueNotifier` in the sync engine implements it.

<!-- diagram: diagrams/10-sync-states.mmd -->
```mermaid
flowchart TB
    S["synced"] -->|"local edit"| P["pending"]
    P -->|"push succeeds"| S
    P -->|"push fails"| R["retrying"]
    R -->|"succeeds"| S
    P -->|"conflict"| C["needs attention"]
    C -->|"resolved"| P
```

---

## 14. iOS Example

```swift
import BackgroundTasks

enum SyncScheduler {
    static let taskId = "com.eduverse.sync"            // also listed in Info.plist

    /// Call once during app launch, before the app finishes launching.
    static func register(sync: @escaping () async -> Bool) {
        BGTaskScheduler.shared.register(forTaskWithIdentifier: taskId, using: nil) { task in
            schedule()                                  // keep the chain going
            let work = Task {
                let ok = await sync()                   // push outbox, pull changes
                task.setTaskCompleted(success: ok)
            }
            task.expirationHandler = { work.cancel() }  // the system is reclaiming time
        }
    }

    static func schedule() {
        let request = BGAppRefreshTaskRequest(identifier: taskId)
        request.earliestBeginDate = Date(timeIntervalSinceNow: 30 * 60)   // no sooner than 30 min
        try? BGTaskScheduler.shared.submit(request)
    }
}
```

* iOS decides when background refresh runs, based on usage patterns, battery, and network — the app only expresses the earliest time.
* The expiration handler must stop work quickly; because the outbox and cursor are saved transactionally, an interrupted sync simply resumes next time.
* The app also syncs on foreground and right after local edits when online, so background refresh is a supplement, not the only path.

---

## 15. React Native Example

```ts
type Mutation = { mutationId: string; entity: string; entityId: string; op: 'create' | 'update' | 'delete'; payload: unknown; baseVersion: number };

interface Store {                                      // backed by SQLite or similar
  loadOutbox(): Promise<Mutation[]>;
  saveOutbox(items: Mutation[]): Promise<void>;
}

export class Outbox {
  private items: Mutation[] = [];
  private flushing = false;

  constructor(private store: Store, private send: (batch: Mutation[]) => Promise<string[]>) {}

  async init() { this.items = await this.store.loadOutbox(); }

  async add(m: Omit<Mutation, 'mutationId'>) {
    this.items.push({ ...m, mutationId: crypto.randomUUID() });
    await this.store.saveOutbox(this.items);            // persist before reporting success
  }

  /** Sends pending mutations in order; the server returns IDs it accepted (or had already seen). */
  async flush(): Promise<void> {
    if (this.flushing || this.items.length === 0) return;
    this.flushing = true;
    try {
      const batch = this.items.slice(0, 50);
      const accepted = new Set(await this.send(batch));
      this.items = this.items.filter((m) => !accepted.has(m.mutationId));
      await this.store.saveOutbox(this.items);
    } finally {
      this.flushing = false;
    }
  }
}
```

* Mutations are persisted before the UI reports success, so an app kill never loses them.
* The server treats `mutationId` as an idempotency key and returns it as accepted even when it's a duplicate, so retried batches are harmless.
* `crypto.randomUUID()` is available in recent Hermes versions; older setups use a UUID library. Call `flush()` on connectivity changes, app foreground, and with backoff after failures.

---

## 16. FinTech Example

### Money Doesn't Merge

Notes can be merged; balances can't. If two offline devices each "spend" ₹800 from a ₹1,000 balance, no merge rule makes both valid. PayFlow treats offline payments as **intents**:

<!-- diagram: diagrams/12-offline-payments.mmd -->
```mermaid
flowchart TB
    I["user pays offline"] --> Q["store payment intent<br/>with idempotency key"]
    Q --> L["show 'pending' · apply offline limits"]
    L --> S["server ledger decides<br/>when online"]
    S --> A["accepted → confirmed"]
    S --> R["rejected → clear message"]
```

* The intent is stored with an idempotency key and shown as **pending**, never as completed.
* Offline limits (amount and count) cap risk; the server ledger is the only authority.
* When online, the server accepts or rejects each intent; the app shows the outcome clearly.

### What Syncs Freely

Transaction history (read-only on device, pulled by cursor), saved payees (field-level merge), and preferences (last-writer-wins by server order) sync with the patterns in this chapter.

---

## 17. EdTech Example

| EduVerse data | Sync pattern |
| ------------- | ------------ |
| Notes | Field-level three-way merge; user resolves same-field conflicts |
| Quiz answers | Append-only records with client UUIDs — no conflicts |
| Study minutes | G-counter per device |
| Lesson progress | Max position wins (progress never goes backwards) |
| Downloaded lessons | Durable storage, user-managed, not a cache |

---

## 18. AI Example

* **On-device models keep AI features working offline.** Summarizing notes, flashcard generation, and handwriting recognition can run locally; results sync like any other user data.
* **Sync AI outputs as data with provenance.** Store which model and version produced a summary, so a later regeneration doesn't silently overwrite a version the student edited.
* **Incremental indexes.** On-device semantic search updates its embedding index from the same change feed — only changed notes are re-embedded.
* **Queue AI requests offline.** Questions for a server-side tutor can wait in the outbox and be answered when the student reconnects, with clear "pending" UI.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a notes app across devices, you would merge independent field edits and surface true conflicts. |
| **Stripe** | If designing terminal payments with poor connectivity, you would store offline payment intents with strict limits and server-side final decisions. |
| **Adyen** | If designing in-store payments, you would cap offline transactions and reconcile them when the terminal reconnects. |
| **PhonePe** | If designing transaction history, you would pull deltas with a cursor and keep history readable offline. |
| **Paytm** | If designing saved payees, you would use client UUIDs so payees added offline sync without duplicates. |
| **Physics Wallah** | If designing offline lectures, you would store downloads durably and sync watch progress with max-position-wins. |
| **Teachmint** | If designing attendance in low-connectivity schools, you would record attendance offline as append-only events. |

---

## 20. Architecture Insight

A Staff Engineer designs sync **per data type**: the right conflict rule depends on what the data means.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Conflict rule | LWW — simple, loses edits | Merge / CRDT — preserves edits, complex |
| Authority | Client-side merging — works offline | Server-authoritative — correct for money |
| Sync scope | Full sync — simple | Delta sync — efficient, needs cursors |
| IDs | Server-assigned — simple | Client UUIDs — offline creation |
| UX | Hide sync entirely | Show quiet, honest sync state |

How experienced teams apply this:

* **Make every mutation idempotent** with client-generated IDs.
* **Write data and outbox in one transaction.**
* **Use server order or versions, never device time, to resolve conflicts.**
* **Prefer append-only models** where possible — they don't conflict.
* **Keep money, inventory, and permissions server-authoritative.**
* **Test sync with chaos**: offline edits on several devices, kills mid-sync, clock changes.

Experienced engineers ask:

> "If two devices change this offline at the same time, what should the user see afterwards?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse students often edit the same note on a phone and a tablet while one or both are offline. Today, sync uses whole-note last-writer-wins, and students report "my changes disappeared".

**Should the team:**

* **Option A** — Keep whole-note last-writer-wins, but use server receive order instead of device timestamps?
* **Option B** — Store the base version with each edit and perform a field-level three-way merge, surfacing only true same-field conflicts to the student?

<!-- diagram: diagrams/13-notes-decision.mmd -->
```mermaid
flowchart TB
    Start["same note edited on<br/>two devices offline"] --> A
    Start --> B
    subgraph A["Option A — whole-note LWW"]
        A1["later save replaces the note"] --> A2["the other device's edit<br/>silently lost"]
    end
    subgraph B["Option B — field-level 3-way merge"]
        B1["merge fields against base"] --> B2["keep both · flag true<br/>same-field conflicts"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A fixes the clock-skew bug but not the real problem: if the phone changed the title and the tablet changed the body, whichever arrives second still replaces the whole note, and one edit vanishes without a trace.

Option B keeps the base version that both edits started from, so the server can tell which side changed each field. Edits to different fields merge automatically — the common case — and only true collisions on the same field reach the student, with both versions shown. For long bodies, the team can go further with a text CRDT or line-based merge, but field-level merge already removes most lost-edit reports.

Production apps choose **Option B**.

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

* Local-first apps read and write a local database; a background sync engine exchanges changes.
* Local changes go into a transactional outbox and are pushed with idempotent mutation IDs.
* Clients pull server changes since a cursor, saving the cursor only after applying them.
* Conflict rules depend on the data: LWW, server-authoritative, three-way merge, CRDTs, or user choice.
* Device clocks are unreliable for ordering; deletes need tombstones.
* Append-only models and client UUIDs avoid many conflicts entirely.
* Money stays server-authoritative: offline payments are pending intents, not merged state.

**Next chapters:** [Caching](../caching/README.md) · [Notification System](../notification-system/README.md) · [Payment System](../payment-system/README.md)

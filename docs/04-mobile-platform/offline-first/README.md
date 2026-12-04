# Offline-First

> **Volume 4 – Mobile Platform**
>
> *"Design for no network. Treat a good connection as a pleasant surprise."*

---

## 1. Introduction

Priya spends the summer holidays at her grandparents' village, where mobile signal comes and goes. Her board exam is in September, so she keeps studying with EduVerse.

On a typical morning, with no signal at all, she:

* Opens the app and checks today's revision timetable.
* Watches a biology lesson she downloaded in the city.
* Writes and submits her chemistry assignment.

Every one of these must just work. Later that day, when she walks to the market and her phone finds a 4G signal for ten minutes, the assignment must reach her teacher — once, not twice — and her timetable should quietly update.

That's an **offline-first** app: one designed so that its core features work from local storage, with the network used to refresh and synchronize in the background. It isn't a special "offline mode"; it's the normal way the app works.

The [Offline Sync](../../08-system-design/offline-sync/README.md) chapter covers the distributed-systems side: outboxes, cursors, conflicts and CRDTs. This chapter covers the **platform side**: how to structure the app around a local source of truth, detect real connectivity, choose and place storage, keep data fresh, migrate schemas safely, manage downloads and storage space, and protect cached data — on Android, iOS, Flutter and React Native.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    S["Priya at her grandparents'<br/>village · no signal"] --> T["opens timetable"]
    S --> L["plays downloaded lesson"]
    S --> A["submits assignment"]
    T --> Q["all must work now ·<br/>sync later"]
    L --> Q
    A --> Q
```

### Learning Objectives

After completing this chapter, you will be able to:

* Structure an app around a local single source of truth.
* Tell "connected" from "online", and react to metered and constrained networks.
* Choose between key-value stores, databases and files, and the right directory for each.
* Apply freshness policies such as stale-while-revalidate.
* Migrate local databases without losing unsynced work.
* Design download state machines and storage eviction policies.
* Cache sensitive data safely.

---

## 2. Why Offline-First?

### Mobile Networks Are Unreliable by Nature

Phones move through lifts, trains, basements and rural areas. Even "connected" phones often have high latency, packet loss or a Wi-Fi network that requires a login page. For many users, especially in smaller towns and villages, intermittent connectivity is the daily norm.

### "Online-First" Apps Fail Badly

Apps that fetch everything on demand show spinners, empty screens and error dialogs whenever the network falters — and lose the user's work when a request fails. Users learn not to trust them.

### Offline-First Feels Faster Everywhere

When reads come from local storage, screens open instantly even on perfect networks. The network becomes a background concern that updates data when it can. This idea grew into the "offline-first" and "local-first" movements in the 2010s, supported by mobile databases (SQLite, Realm, Core Data) and sync engines.

### Platforms Grew the Necessary Pieces

* **Local databases:** SQLite is on every phone; Jetpack **Room**, Apple's **Core Data** and **SwiftData**, Flutter's **Drift** and **sqflite**, and React Native SQLite libraries make it practical.
* **Connectivity APIs:** Android's `ConnectivityManager` network callbacks and iOS's `NWPathMonitor` report not just "connected" but "validated", "metered" and "constrained".
* **Background execution:** WorkManager and `BGTaskScheduler` let sync run when the network returns, even if the app isn't open ([Android](../android/README.md#17-edtech-example), [iOS](../ios/README.md#17-edtech-example)).

> **Clarification:** Offline-first is not caching. A cache holds disposable copies that can be refetched. An offline-first app holds the user's own work — unsent assignments, notes, answers — which must never be thrown away casually ([Caching](../../08-system-design/caching/README.md)).

---

## 3. Problem Statement

> **How can an app let users read and change their data without a network, using local storage as the source of truth, while staying fresh, fitting in limited storage, surviving upgrades and protecting sensitive data?**

### EduVerse

Timetables, downloaded lessons, assignments, notes and quiz answers work offline. Downloads must survive storage pressure and app restarts. App updates must never lose unsent work.

### PayFlow

Transaction history and saved payees are readable offline, encrypted, and wiped on logout. Balances show when they were last updated. Payments made offline are pending intents that only the server can confirm.

### Engineering Challenge

| Application     | Offline need | Platform concern |
| --------------- | ------------ | ---------------- |
| Messaging App | Read and compose messages | Local DB, outbox, push to wake sync |
| Video Streaming | Downloaded episodes | Durable storage, licences, storage space |
| FinTech App | History and payees offline | Encryption, freshness labels, wipe on logout |
| EdTech App | Lessons, timetable, assignments | Downloads, migrations, eviction |
| AI Assistant | Offline answers and drafts | On-device model files, queued requests |

Engineers must decide:

* What is the source of truth for each screen?
* How does the app know it's really online, and what is it allowed to do on metered data?
* Where is each kind of data stored, and what may the OS delete?
* How fresh must each kind of data be?

---

## 4. Internal Working

### The Architecture: A Local Single Source of Truth

<!-- diagram: diagrams/02-architecture.mmd -->
```mermaid
flowchart TB
    UI["UI"] -->|"observe"| DB["local database<br/>single source of truth"]
    UI -->|"write"| DB
    REPO["repository"] -->|"refresh"| DB
    REPO <--> API["server API"]
    DB --> OUT["outbox → sync worker"]
    OUT --> API
```

* **The UI reads only from the local database** and observes it, so it updates automatically when data changes.
* **The network only writes to the database** — the repository fetches fresh data and stores it; it never hands network responses directly to the UI.
* **User writes go to the database first**, together with an outbox entry, and the UI shows them immediately ([Offline Sync](../../08-system-design/offline-sync/README.md#4-internal-working)).
* **A sync worker** pushes the outbox and pulls changes in the background whenever a validated network is available.

This shape — repository plus observable local store — is the same on every platform: Room with `Flow`, SwiftData with `@Query`, Drift with streams, or a React Native SQLite library with observable queries.

### The Read Path

<!-- diagram: diagrams/03-read-path.mmd -->
```mermaid
flowchart TB
    R["screen opens"] --> L["read local DB · instant"]
    L --> S{"stale?"}
    S -->|"no"| D["done"]
    S -->|"yes, online"| F["refresh in background"]
    F --> W["write DB → UI updates"]
    S -->|"yes, offline"| B["show 'last updated' note"]
```

Reads never wait for the network. If data is stale and the device is online, a refresh starts in the background; when it writes to the database, the observing UI updates. If the device is offline, the UI shows what it has, with a quiet note about its age.

### Connected Is Not Online

<!-- diagram: diagrams/04-connectivity.mmd -->
```mermaid
flowchart TB
    C["connected to Wi-Fi"] --> P{"captive portal<br/>or no internet?"}
    P -->|"yes"| N["not validated<br/>treat as offline"]
    P -->|"no"| V["validated"]
    V --> M{"metered or<br/>Low Data Mode?"}
    M -->|"yes"| SM["small requests only"]
    M -->|"no"| BIG["large downloads OK"]
```

| Signal | Android | iOS | Meaning |
| ------ | ------- | --- | ------- |
| Has a network | `NetworkCallback.onAvailable` | `NWPath.status == .satisfied` (roughly) | A network interface is up |
| Validated | `NET_CAPABILITY_VALIDATED` | `.satisfied` after system checks | The system confirmed it reaches the internet (not a captive portal) |
| Metered / expensive | `!NET_CAPABILITY_NOT_METERED`, `isActiveNetworkMetered` | `isExpensive` | Cellular or hotspot — the user may pay per MB |
| Constrained | Data Saver status (`RESTRICT_BACKGROUND_STATUS`) | `isConstrained` (Low Data Mode) | The user asked apps to use less data |

Connectivity signals tell you when it's **worth trying**, not that a request will succeed. A validated network can still fail a request seconds later, so every request needs timeouts and retries ([Reliability](../../08-system-design/reliability/README.md)), and every write goes through the durable outbox regardless of what the connectivity API says.

### Choosing Storage

<!-- diagram: diagrams/05-storage-options.mmd -->
```mermaid
flowchart TB
    D["data to keep"] --> Q1{"small settings?"}
    Q1 -->|"yes"| KV["key-value<br/>DataStore · UserDefaults"]
    Q1 -->|"no"| Q2{"structured records<br/>to query?"}
    Q2 -->|"yes"| DB["database<br/>Room · SwiftData · Drift"]
    Q2 -->|"no"| F["files<br/>lessons · images · models"]
```

| Kind | Android | iOS | Flutter | React Native |
| ---- | ------- | --- | ------- | ------------ |
| Small key-value settings | DataStore | `UserDefaults` | `shared_preferences` | MMKV, AsyncStorage |
| Secrets | Keystore-backed encryption | Keychain | `flutter_secure_storage` | Keychain/Keystore libraries |
| Structured records | Room (SQLite) | SwiftData, Core Data, SQLite | Drift, sqflite | SQLite libraries, WatermelonDB |
| Large blobs (video, models) | Files | Files | Files (`path_provider`) | Files |

Never put large or structured data in key-value stores: they load whole files into memory and have no queries or transactions.

### Where Files Live

<!-- diagram: diagrams/06-storage-locations.mmd -->
```mermaid
flowchart TB
    subgraph AND["Android"]
        AF["filesDir · durable"]
        AC["cacheDir · may be cleared"]
    end
    subgraph IOS["iOS"]
        IA["Application Support · durable"]
        IC["Caches · purged on low storage"]
    end
    AND ~~~ IOS
```

| Directory | Platform | May the OS delete it? | Backed up? | Use for |
| --------- | -------- | --------------------- | ---------- | ------- |
| `filesDir`, databases | Android | No (until uninstall or "Clear storage") | Configurable (Auto Backup rules) | User data, downloads, models |
| `cacheDir` | Android | Yes, when space is low | No | Re-creatable caches |
| Documents | iOS | No | Yes; visible in Files if enabled | User-created documents |
| Application Support | iOS | No | Yes, unless excluded | App data, databases, downloads (excluded from backup) |
| Caches | iOS | Yes, when storage is low | No | Re-creatable caches |
| tmp | iOS | Yes, at any time | No | Short-lived files |

### Freshness

Every cached dataset needs a **freshness policy**:

<!-- diagram: diagrams/07-freshness.mmd -->
```mermaid
flowchart TB
    A["cached data age"] --> F{"≤ max-age?"}
    F -->|"yes"| S["show it"]
    F -->|"no"| O{"online?"}
    O -->|"no"| SB["show with stale banner"]
    O -->|"yes"| MS{"≤ max-stale?"}
    MS -->|"yes"| SR["show + refresh"]
    MS -->|"no"| BF["fetch before showing"]
```

* **max-age:** how long data is considered fresh — show it without refreshing.
* **max-stale:** how long stale data is still acceptable to show while refreshing. Beyond it, fetch before showing (when online).

A timetable might be fresh for an hour and usable for a week; a balance fresh for a minute and usable for ten. The values come from what the data means, as in HTTP's `Cache-Control` directives ([Caching](../../08-system-design/caching/README.md)).

### Schema Migrations

An offline-first app's database outlives app versions. Each update may change the schema while unsynced work sits in it.

<!-- diagram: diagrams/08-migration.mmd -->
```mermaid
flowchart TB
    U["app updated · DB v3 → v4"] --> M["run migration<br/>ALTER TABLE · copy data"]
    M --> K["user's rows and<br/>pending outbox kept"]
    K --> S["sync resumes with<br/>new schema"]
    M -.->|"never"| X["drop and recreate<br/>loses unsynced work"]
```

* Write explicit migrations (Room `Migration`, SwiftData `SchemaMigrationPlan`, Drift `MigrationStrategy`) and test them from every shipped version.
* Never use "drop and recreate on mismatch" (Room's `fallbackToDestructiveMigration`) for databases that hold unsynced user data.
* Keep the outbox format backward compatible, or migrate it too; the server must accept mutations from older app versions that synced late.

---

## 5. Offline Data Representation

### Tables Carry Their Own Metadata

| Column | Purpose |
| ------ | ------- |
| `id` | Client-generated UUID for records created offline |
| `fetched_at` | When this row last came from the server — drives freshness and "last updated" labels |
| `version` / `etag` | Server version for conditional refresh (`If-None-Match`) and merges |
| `dirty`, `deleted` | Local changes and tombstones, as in [Offline Sync §5](../../08-system-design/offline-sync/README.md#5-sync-data-representation) |

### Downloads Are a State Machine

<!-- diagram: diagrams/10-downloads.mmd -->
```mermaid
flowchart TB
    N["not downloaded"] -->|"tap Download"| Q["queued"]
    Q -->|"Wi-Fi · space OK"| D["downloading · resumable"]
    D -->|"verified"| R["ready offline"]
    D -->|"error"| F["failed · retry"]
    F --> Q
    R -->|"expired or removed"| N
```

| Column | Example |
| ------ | ------- |
| `lesson_id` | `bio-07` |
| `state` | queued / downloading / ready / failed |
| `bytes_done`, `bytes_total` | For progress and HTTP range resumption |
| `path` | Where the file lives |
| `checksum` | Verified before marking ready |
| `pinned` | The user asked for it — never evicted silently |
| `last_opened` | For least-recently-used eviction |
| `expires_at` | Licensed content that must be renewed |

The state lives in the database, so the UI is correct after process death, and the platform download mechanism (WorkManager, a background `URLSession`) is reconciled with it on launch.

### Runtime Caveats

* **JVM / ART:** Room refuses main-thread queries by default; observe with `Flow` and write from coroutines.
* **Swift / ARC:** SwiftData's `ModelContext` isn't thread-safe; use one per actor or the main context for UI.
* **Dart VM:** database work in Drift can run in a background isolate so large queries don't block frames.
* **Hermes:** JS-based storage serializes through the JS thread; for large data prefer native SQLite libraries with JSI bindings.

---

## 6. Step-by-Step Execution

Priya, in the village, opens EduVerse at 8:00 with no signal.

<!-- diagram: diagrams/09-worked-example.mmd -->
```mermaid
flowchart TB
    O["open app offline"] --> T["timetable from DB<br/>'updated 5 h ago'"]
    T --> L["lesson plays from file"]
    L --> A["assignment → DB + outbox<br/>'will send when online'"]
    A --> N["validated network returns"]
    N --> W["sync worker uploads<br/>idempotently"]
    W --> C["server confirms · UI shows sent"]
```

**Step 1 — Launch:** The timetable screen observes the local database. The rows are there, fetched at 3:00 the previous night before she lost signal. The UI renders immediately.

**Step 2 — Freshness:** The data is 5 hours old — older than the timetable's 60-minute max-age, within its 1-week max-stale. The connectivity flow reports no validated network, so the app shows the timetable with a small "Last updated 5 h ago" note and doesn't attempt a refresh.

**Step 3 — Lesson:** She opens "Cell Division". Its download row says `ready`, with a file in app-private storage and a verified checksum. The player streams from the local file.

**Step 4 — Assignment:** She submits her chemistry assignment. In one database transaction, the app saves the submission with a client UUID and adds an outbox entry. The screen shows "Saved — will send when you're online". The app also enqueues a unique WorkManager job with a "network connected" constraint.

**Step 5 — Signal returns (13:30):** At the market, her phone joins 4G. The system validates the network; the connectivity flow emits `true`. WorkManager's constraint is satisfied and the sync worker starts.

**Step 6 — Push:** The worker sends the outbox entry with its mutation ID. The server stores the assignment. A moment later the connection drops before the response arrives; the worker retries with backoff, and when it gets through, the server recognizes the mutation ID and replies "already received" — no duplicate submission.

**Step 7 — Pull:** The worker pulls changes since its cursor: a rescheduled class. The timetable rows update in the database with a new `fetched_at`, and the timetable screen redraws itself because it observes the table.

**Step 8 — Outcome:** The assignment shows "Sent", the timetable shows the new class, and the "last updated" note disappears. Priya never saw an error.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Indexed local read | O(log n + rows returned) | B-tree index lookup in SQLite |
| Unindexed local read | O(n) | Full table scan — add indexes for hot queries |
| Local write + outbox (one transaction) | O(log n) | Two indexed inserts, one disk sync |
| Background refresh | O(changed rows) with delta sync | Server sends only changes ([Offline Sync §7](../../08-system-design/offline-sync/README.md#7-sync-cost)) |
| Migration | O(rows in altered tables) | `ALTER TABLE ADD COLUMN` is cheap; table rebuilds copy every row |
| LRU eviction | O(k log k) | Sort k evictable items by last use |

The key property: **the user-facing path is local**. Network latency, which can be seconds, never appears on it. Migrations that copy large tables run at first launch after an update and can take noticeable time — keep them cheap or show progress.

---

## 8. Space Complexity

| Data | Typical size | Policy |
| ---- | -----------: | ------ |
| Settings | KB | Key-value store |
| Records (timetable, notes, history) | MB | Database; window old history (e.g. last 12 months) |
| Thumbnails and response caches | Tens of MB | Cache directory or app-managed LRU |
| Downloaded lessons | Hundreds of MB to GB | App storage; user-visible controls; LRU for prefetched items |
| AI models | Hundreds of MB to GB | App storage, excluded from backup, re-downloadable |

<!-- diagram: diagrams/11-eviction.mmd -->
```mermaid
flowchart TB
    S["space needed"] --> C["evict caches<br/>thumbnails · responses"]
    C --> P["evict prefetched<br/>lessons · LRU"]
    P --> Q{"enough?"}
    Q -->|"yes"| OK["continue"]
    Q -->|"no"| ASK["ask the user<br/>never auto-delete pinned"]
```

Before a large download, check free space (Android `StorageManager.getAllocatableBytes`, iOS `volumeAvailableCapacityForImportantUsage`). Show a storage screen listing what EduVerse uses and let students remove downloads.

---

## 9. Advantages and Risks

**Advantages:**

* Core features work with no network; nothing is lost when requests fail.
* Screens open instantly, even online.
* Less data use: refresh only when stale, delta sync, downloads on Wi-Fi.
* Natural support for intermittent connectivity and multiple devices.

**Risks:**

* **Stale data presented as current** — missing "last updated" labels.
* **Purged data** — downloads stored in cache directories disappear under storage pressure.
* **Destructive migrations** — unsynced work wiped by a schema change.
* **Trusting connectivity APIs** — treating "connected" as "online", or skipping the outbox when "online".
* **Unbounded storage** — prefetching filling the phone.
* **Sensitive data at rest** — financial data cached unencrypted or not wiped on logout.
* **Background limits** — sync that only runs while the app is open on some devices.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

A freshness policy — stale-while-revalidate with limits — as pure Kotlin, runnable on any JVM.

```kotlin
/** What the screen should do with cached data right now. */
enum class Action { SHOW_CACHED, SHOW_CACHED_AND_REFRESH, SHOW_CACHED_STALE_BANNER, BLOCK_AND_FETCH, SHOW_OFFLINE_EMPTY }

/**
 * Stale-while-revalidate with limits:
 * fresh data is shown as is; older data is shown while a refresh runs;
 * data older than maxStale is shown with a warning when offline, or replaced when online.
 */
fun decide(ageMinutes: Long?, online: Boolean, maxAgeMin: Long, maxStaleMin: Long): Action = when {
    ageMinutes == null -> if (online) Action.BLOCK_AND_FETCH else Action.SHOW_OFFLINE_EMPTY
    ageMinutes <= maxAgeMin -> Action.SHOW_CACHED
    !online -> Action.SHOW_CACHED_STALE_BANNER
    ageMinutes <= maxStaleMin -> Action.SHOW_CACHED_AND_REFRESH
    else -> Action.BLOCK_AND_FETCH
}

fun main() {
    // Timetable: fresh for 60 min, usable for a week. Balance: fresh for 1 min, usable for 10.
    val cases = listOf(
        Triple("timetable", 20L, true), Triple("timetable", 300L, true), Triple("timetable", 300L, false),
        Triple("timetable", null, false), Triple("balance", 5L, true), Triple("balance", 30L, true),
    )
    for ((data, age, online) in cases) {
        val action = if (data == "timetable") decide(age, online, 60, 7 * 24 * 60) else decide(age, online, 1, 10)
        println("$data age=${age ?: "none"} online=$online -> $action")
    }
}
```

Output:

```
timetable age=20 online=true -> SHOW_CACHED
timetable age=300 online=true -> SHOW_CACHED_AND_REFRESH
timetable age=300 online=false -> SHOW_CACHED_STALE_BANNER
timetable age=none online=false -> SHOW_OFFLINE_EMPTY
balance age=5 online=true -> SHOW_CACHED_AND_REFRESH
balance age=30 online=true -> BLOCK_AND_FETCH
```

What happens internally:

* The same function serves every dataset; only the limits change. A 5-hour-old timetable is fine to show; a 30-minute-old balance isn't.
* Offline, stale data is still shown — with a banner — because something is better than nothing for a timetable. Offline and empty, the UI explains that the student needs to connect once.
* "Blocking" means showing a loading state for that screen only. Even then, a failure falls back to the cached data with a warning rather than an empty error screen.

---

## 11. Dart Example

A storage eviction policy: free space for a new download by removing re-creatable items, least recently used first, and never silently removing what the student pinned.

```dart
/// A file EduVerse keeps on disk.
class StoredItem {
  StoredItem(this.id, this.sizeMb, this.lastUsedDay, {this.pinned = false});
  final String id;
  final int sizeMb;
  final int lastUsedDay;
  final bool pinned;                 // the student tapped "Download": never evict silently
}

/// Frees space for [neededMb] within [budgetMb]: evicts unpinned items, least recently used first.
/// Returns the evicted ids, or null if even evicting everything evictable isn't enough.
List<String>? makeRoom(List<StoredItem> items, int neededMb, int budgetMb) {
  var used = items.fold(0, (sum, i) => sum + i.sizeMb);
  final candidates = items.where((i) => !i.pinned).toList()
    ..sort((a, b) => a.lastUsedDay.compareTo(b.lastUsedDay));
  final evicted = <String>[];
  for (final item in candidates) {
    if (used + neededMb <= budgetMb) break;
    used -= item.sizeMb;
    evicted.add(item.id);
  }
  return used + neededMb <= budgetMb ? evicted : null;
}

void main() {
  final items = [
    StoredItem('thumbs-cache', 120, 9),
    StoredItem('lesson-bio-1', 300, 2, pinned: true),
    StoredItem('prefetch-chem-3', 250, 4),
    StoredItem('prefetch-phy-2', 200, 7),
    StoredItem('ai-model', 500, 8, pinned: true),
  ];
  print(makeRoom(items, 300, 1500));   // need 300 MB more within a 1.5 GB budget
  print(makeRoom(items, 900, 1500));   // too much: ask the student what to remove
}
```

Output:

```
[prefetch-chem-3]
null
```

* Used space is 1,370 MB. Adding 300 MB would reach 1,670 MB, over the 1,500 MB budget; evicting the least recently used prefetched lesson (250 MB, last used on day 4) brings it to 1,420 MB.
* For 900 MB, evicting all three unpinned items still leaves 800 MB + 900 MB = 1,700 MB, so the function returns `null` and the app asks the student what to remove instead of deleting their downloads.
* Real eviction would weight by size and kind (thumbnails before lessons), but the two rules stay: re-creatable first, user choices never silently.

---

## 12. Android Example

Room as the single source of truth, a repository that refreshes only when stale, validated connectivity as a `Flow`, and a non-destructive migration.

```kotlin
import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import androidx.room.Dao
import androidx.room.Entity
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Upsert
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.distinctUntilChanged

@Entity(tableName = "timetable")
data class TimetableEntry(
    @PrimaryKey val id: String,
    val subject: String,
    val startsAt: Long,
    val room: String,
    val fetchedAt: Long,                    // when this row last came from the server
)

@Dao
interface TimetableDao {
    @Query("SELECT * FROM timetable ORDER BY startsAt")
    fun observeAll(): Flow<List<TimetableEntry>>          // emits again whenever the table changes

    @Upsert suspend fun upsertAll(entries: List<TimetableEntry>)

    @Query("SELECT MIN(fetchedAt) FROM timetable")
    suspend fun oldestFetch(): Long?
}

/** Single source of truth: the UI only ever reads Room; the network only ever writes to Room. */
class TimetableRepository(
    private val dao: TimetableDao,
    private val api: suspend () -> List<TimetableEntry>,
    private val clock: () -> Long = System::currentTimeMillis,
) {
    val timetable: Flow<List<TimetableEntry>> = dao.observeAll()

    /** Refreshes if the cache is older than [maxAgeMs]; failures leave the cached rows in place. */
    suspend fun refreshIfStale(maxAgeMs: Long = 60 * 60 * 1000L): Result<Unit> = runCatching {
        val oldest = dao.oldestFetch()
        if (oldest != null && clock() - oldest < maxAgeMs) return@runCatching
        val now = clock()
        dao.upsertAll(api().map { it.copy(fetchedAt = now) })
    }
}

/**
 * "Online" means a network that the system has validated can reach the internet —
 * not merely connected Wi-Fi behind a captive portal.
 */
fun Context.validatedConnectivity(): Flow<Boolean> = callbackFlow {
    val cm = getSystemService(ConnectivityManager::class.java)
    val callback = object : ConnectivityManager.NetworkCallback() {
        override fun onCapabilitiesChanged(network: Network, caps: NetworkCapabilities) {
            trySend(caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED))
        }
        override fun onLost(network: Network) { trySend(false) }
    }
    trySend(false)
    cm.registerDefaultNetworkCallback(callback)              // follows whichever network apps use now
    awaitClose { cm.unregisterNetworkCallback(callback) }   // stop listening when collection stops
}.distinctUntilChanged()

/** Version 4 adds a column; existing rows and any pending outbox entries are kept. */
val MIGRATION_3_4 = object : Migration(3, 4) {
    override fun migrate(db: SupportSQLiteDatabase) {
        db.execSQL("ALTER TABLE timetable ADD COLUMN room TEXT NOT NULL DEFAULT ''")
    }
}
```

What happens internally:

* `observeAll()` returns a `Flow` backed by Room's invalidation tracker: any write to `timetable` — from a refresh, a sync pull or a local edit — re-runs the query and emits new rows to the UI.
* `refreshIfStale` returns a `Result`. A network failure leaves the database unchanged, so the UI keeps showing cached rows; the caller decides whether to show a "couldn't refresh" note.
* `registerDefaultNetworkCallback` tracks the network apps are actually using right now, switching from Wi-Fi to cellular as the system does. `callbackFlow` unregisters the callback when nobody collects, so there's no leak.
* `MIGRATION_3_4` is passed to `Room.databaseBuilder(...).addMigrations(MIGRATION_3_4)`. Room's `MigrationTestHelper` verifies migrations from exported schemas in tests.
* The sync worker itself — WorkManager with a network constraint — is shown in [Offline Sync §12](../../08-system-design/offline-sync/README.md#12-android-example).

---

## 13. Flutter Example

A timetable that renders whatever is stored, with an honest "last updated" note when the data is old.

```dart
import 'package:flutter/material.dart';

class Lesson {
  const Lesson(this.title, this.startsAt);
  final String title;
  final DateTime startsAt;
}

/// Cached data plus when it was fetched — the UI decides how to present its age.
class Cached<T> {
  const Cached(this.data, this.fetchedAt);
  final T data;
  final DateTime fetchedAt;
}

/// Local store (Drift, sqflite or Isar in a real app) exposed as a stream: the single source of truth.
abstract interface class TimetableStore {
  Stream<Cached<List<Lesson>>?> watch();
}

/// Shows whatever is stored, with a quiet "last updated" note when the data is old.
class TimetableView extends StatelessWidget {
  const TimetableView({super.key, required this.store, required this.now});
  final TimetableStore store;
  final DateTime Function() now;

  @override
  Widget build(BuildContext context) => StreamBuilder<Cached<List<Lesson>>?>(
        stream: store.watch(),
        builder: (context, snapshot) {
          final cached = snapshot.data;
          if (cached == null) {
            return const Center(child: Text('Connect once to download your timetable.'));
          }
          final age = now().difference(cached.fetchedAt);
          return Column(
            children: [
              if (age > const Duration(hours: 1))
                Material(
                  color: Colors.amber.shade100,
                  child: Padding(
                    padding: const EdgeInsets.all(8),
                    child: Text('Last updated ${age.inHours} h ago'),
                  ),
                ),
              Expanded(
                child: ListView(
                  children: [for (final l in cached.data) ListTile(title: Text(l.title))],
                ),
              ),
            ],
          );
        },
      );
}
```

* The view never calls the network. A background refresh writes to the store; the stream emits; the view rebuilds.
* Freshness is presented, not hidden: old data gets a note; no data gets a clear explanation instead of a spinner that never ends.
* `now` is injected so tests can check the banner deterministically. Drift's `watch()` queries and `connectivity_plus` (plus a real reachability check, since it reports interfaces, not internet access) complete the picture in a real app.

---

## 14. iOS Example

SwiftData for cached records, `NWPathMonitor` as an async stream, and durable, backup-excluded storage for downloads.

```swift
import Foundation
import Network
import SwiftData

/// Cached timetable rows, stored with SwiftData in the app's Application Support directory.
@Model
final class TimetableEntry {
    @Attribute(.unique) var id: String
    var subject: String
    var startsAt: Date
    var fetchedAt: Date

    init(id: String, subject: String, startsAt: Date, fetchedAt: Date) {
        self.id = id
        self.subject = subject
        self.startsAt = startsAt
        self.fetchedAt = fetchedAt
    }
}

/// Network path updates as an async stream. `.satisfied` means a usable path exists;
/// `isExpensive` (cellular, hotspot) and `isConstrained` (Low Data Mode) tell the app to hold back.
func networkStatus() -> AsyncStream<NWPath> {
    AsyncStream { continuation in
        let monitor = NWPathMonitor()
        monitor.pathUpdateHandler = { continuation.yield($0) }
        continuation.onTermination = { _ in monitor.cancel() }    // stop monitoring when the consumer stops
        monitor.start(queue: DispatchQueue(label: "net-monitor"))
    }
}

/// Should large lesson downloads start now?
func allowsLargeDownloads(_ path: NWPath) -> Bool {
    path.status == .satisfied && !path.isExpensive && !path.isConstrained
}

/// Downloaded lessons live in Application Support (never purged by iOS) and are excluded
/// from iCloud backup because they can be downloaded again.
func lessonsDirectory() throws -> URL {
    var dir = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                          appropriateFor: nil, create: true)
        .appendingPathComponent("lessons", isDirectory: true)
    try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
    var values = URLResourceValues()
    values.isExcludedFromBackup = true
    try dir.setResourceValues(values)
    return dir
}
```

* `@Model` generates SwiftData persistence for the class; `@Attribute(.unique)` makes refreshes upsert by `id`. SwiftUI views observe it with `@Query(sort: \.startsAt)`, so a background refresh updates the screen.
* `NWPathMonitor` reports path changes on its queue; wrapping it in an `AsyncStream` lets a `.task` in SwiftUI consume it, and `onTermination` cancels the monitor when the view disappears.
* Respecting `isExpensive` and `isConstrained` honours the user's data plan and Low Data Mode; background `URLSession` configurations can express the same with `allowsExpensiveNetworkAccess` and `allowsConstrainedNetworkAccess`.
* Files in Caches can vanish when storage runs low. Durable downloads go in Application Support, excluded from backup because they're re-downloadable; the app's own eviction rules manage their size.

---

## 15. React Native Example

Connectivity with NetInfo, treating "connected but not confirmed reachable" as offline for anything that matters.

```tsx
import NetInfo, { type NetInfoState } from '@react-native-community/netinfo';
import { useEffect, useState } from 'react';

export type Connectivity = 'offline' | 'online-metered' | 'online';

function classify(state: NetInfoState): Connectivity {
  // isInternetReachable is null until NetInfo has checked; treat "unknown" as offline for writes.
  if (!state.isConnected || state.isInternetReachable !== true) return 'offline';
  return state.details !== null && 'isConnectionExpensive' in state.details && state.details.isConnectionExpensive
    ? 'online-metered'
    : 'online';
}

/** Current connectivity; the subscription is removed when the component unmounts. */
export function useConnectivity(): Connectivity {
  const [status, setStatus] = useState<Connectivity>('offline');
  useEffect(() => {
    const unsubscribe = NetInfo.addEventListener((s) => setStatus(classify(s)));
    return unsubscribe;
  }, []);
  return status;
}
```

* `isConnected` reports an active network; `isInternetReachable` adds a reachability check, and is `null` until known. Only `true` counts as online here.
* `isConnectionExpensive` (on cellular and some Wi-Fi details) lets the app hold large downloads for unmetered networks.
* The effect returns NetInfo's unsubscribe function as cleanup. The status drives UI and scheduling hints only — writes still go to the local database and outbox first, whatever the hook says ([Offline Sync §15](../../08-system-design/offline-sync/README.md#15-react-native-example)).
* Large local data belongs in a native SQLite library (JSI-based for speed), not in AsyncStorage, which stores JSON strings.

---

## 16. FinTech Example

### Offline Banking Without Offline Money

<!-- diagram: diagrams/12-sensitive-cache.mmd -->
```mermaid
flowchart TB
    T["transactions from server"] --> E["encrypted local DB<br/>key in Keystore / Keychain"]
    E --> V["offline view with<br/>'as of 10:42' label"]
    V --> L["logout or account switch"]
    L --> W["wipe DB and key"]
```

| PayFlow data | Offline behaviour | Safeguard |
| ------------ | ----------------- | --------- |
| Balance | Shown with "as of 10:42"; never computed on the device | Max-stale of minutes; beyond it, hide the number until refreshed |
| Transaction history | Readable offline, last 12 months | Encrypted database; key in Keystore/Keychain |
| Saved payees | Readable and editable offline | Synced with field-level merge ([Offline Sync](../../08-system-design/offline-sync/README.md)) |
| Payments | Pending intents only, with limits | The server ledger decides ([Payment System](../../08-system-design/payment-system/README.md)) |
| Session tokens | Keychain/Keystore only | Never in the database or logs |
| Everything above | — | Wiped on logout or account switch; excluded from backups |

* Modern devices encrypt storage at the file-system level, but app-level encryption with a hardware-backed key adds protection if the device is unlocked and compromised, and makes "wipe on logout" instant: delete the key.
* Offline screens label every number with its time. A stale balance shown as current can cause a user to overspend.

---

## 17. EdTech Example

EduVerse's offline-first design:

| Feature | Storage | Freshness / policy |
| ------- | ------- | ------------------ |
| Timetable | Room / SwiftData | Fresh 1 h, usable 1 week, "last updated" note |
| Downloaded lessons | App files + download table | Pinned; evicted only by the student; licence expiry checked |
| Prefetched next lessons | App files | Wi-Fi only; LRU-evicted under the storage budget |
| Assignments and quiz answers | Database + outbox | Never evicted; synced idempotently |
| Thumbnails | Cache directory | Re-creatable; OS may purge |
| Teacher announcements | Database | Pulled by cursor; pushed notifications trigger sync |

Licensed video downloads also carry DRM offline licences with expiry dates; the app renews them when online and tells the student before a download expires ([Video Streaming](../../08-system-design/video-streaming/README.md)).

---

## 18. AI Example

* **The model is offline content.** EduVerse's on-device tutor model is a large file downloaded on Wi-Fi into durable app storage, excluded from backup, versioned, and verified by checksum — handled by the same download state machine as lessons.
* **Offline answers, online upgrades.** Without a network, the small on-device model answers; when online, harder questions can go to a server model. The UI says which is answering.
* **Queue what needs the server.** Questions that need the server model are stored like any other outbox entry and answered when the student reconnects, with a clear "pending" state.
* **Local indexes.** On-device semantic search over the student's notes keeps its embeddings in the local database, updated incrementally as notes change.
* **Storage budget.** The model counts against EduVerse's storage budget; if space is short, prefetched lessons go before the model, and the student can remove the model from the storage screen.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing an app for users with intermittent connectivity, you would make local storage the source of truth and refresh only on validated, appropriate networks. |
| **PhonePe** | If designing transaction history for offline viewing, you would encrypt it, label it with its time, and wipe it on logout. |
| **Paytm** | If designing saved payees, you would let users view and edit them offline with client-generated IDs. |
| **Physics Wallah** | If designing offline lectures, you would store downloads in durable app storage with a user-facing storage screen and licence renewal. |
| **Teachmint** | If designing attendance in low-connectivity schools, you would record it locally and sync when a validated network appears. |
| **Razorpay** | If designing a merchant dashboard app, you would show cached settlements with freshness labels rather than blank screens offline. |

---

## 20. Architecture Insight

A Staff Engineer designs offline behaviour **per dataset**: its source of truth, location, freshness and sensitivity.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Source of truth | Network — simple, fragile | Local database — resilient, needs sync |
| Storage location | Cache directory — OS manages space | App storage — durable, app manages space |
| Freshness | Always refetch — current, slow, data-hungry | Stale-while-revalidate — instant, needs labels |
| Connectivity | Trust "connected" — simple | Validated + metered + constrained — correct |
| Migrations | Destructive — easy | Explicit and tested — safe for unsynced work |

How experienced teams apply this:

* **One repository pattern** everywhere: UI observes local data; network writes to it.
* **A data inventory** listing each dataset's storage, freshness, sensitivity and eviction rule.
* **Migration tests** from every shipped schema version, run in CI.
* **Offline testing**: airplane mode, captive portals, flaky networks (network link conditioners), low storage, and app updates with pending outboxes.
* **Metrics**: outbox age at app open, sync success rate, storage used per user, downloads failed, and "offline sessions" counts. See [Observability](../../08-system-design/observability/README.md).

Experienced engineers ask:

> "If the network disappears for a week, what does this screen show — and what work could be lost?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse stores downloaded lessons in the platform cache directory (`cacheDir` on Android, `Caches` on iOS), reasoning that the OS will manage space. Students in rural areas report that lessons they downloaded in town are missing when they open the app on the bus.

**Should the team:**

* **Option A** — Keep lessons in the cache directory, since the OS knows best when to free space, and re-download when a file is missing?
* **Option B** — Move downloads to durable app storage (`filesDir` / Application Support, excluded from backup), track them in the database, and manage space with EduVerse's own eviction rules and a storage screen?

<!-- diagram: diagrams/13-storage-decision.mmd -->
```mermaid
flowchart TB
    Start["store downloaded<br/>lessons"] --> A
    Start --> B
    subgraph A["Option A — cache directory"]
        A1["OS manages space"] --> A2["purged when storage is low ·<br/>missing on the bus"]
    end
    subgraph B["Option B — app storage"]
        B1["filesDir · Application Support<br/>+ own eviction rules"] --> B2["stays until the<br/>student removes it"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is easy, but the OS clears cache directories precisely when storage is low — which on budget phones is often — and it doesn't know that a lesson the student explicitly downloaded is more important than a thumbnail. "Re-download when missing" fails exactly when the student is offline, which is the whole point of downloading.

Option B gives EduVerse control: user-requested downloads stay until the student removes them, prefetched content is evicted by the app's LRU policy under a budget, and a storage screen shows what's using space. Excluding downloads from backup keeps cloud backups small. The cost is owning the eviction logic and checking free space before downloading — small compared with lost trust.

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

* Offline-first apps read and write a local database as the single source of truth; the network refreshes it in the background.
* "Connected" isn't "online": use validated networks, and respect metered and constrained connections.
* Choose storage by kind — key-value, secrets, database, files — and place it where the OS won't purge durable data.
* Freshness policies (max-age, max-stale) decide when to show, refresh or block; old data is labelled.
* Schema migrations must preserve unsynced work and be tested from every shipped version.
* Downloads are a persistent state machine; eviction removes re-creatable data first and never silently deletes the user's choices.
* Sensitive cached data is encrypted, time-stamped and wiped on logout; conflicts and sync protocols are covered in Offline Sync.

**Next chapters:** [SDK Engineering](../sdk-engineering/README.md) · [Offline Sync](../../08-system-design/offline-sync/README.md) · [Performance](../performance/README.md)

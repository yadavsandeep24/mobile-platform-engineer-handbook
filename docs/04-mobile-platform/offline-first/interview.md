# Offline-First — Interview Questions

## Beginner

1. What does offline-first mean?
2. How is offline-first different from caching?
3. Why should the UI read from a local database instead of the network?
4. Where should an app store small settings, secrets and large files?
5. Why should an app show when data was last updated?

## Intermediate

1. What is a single source of truth, and how does the repository pattern implement it?
2. Why isn't "connected" the same as "online", and how do you detect real connectivity?
3. Explain stale-while-revalidate with max-age and max-stale.
4. Which storage directories can the OS clear, and what does that mean for downloads?
5. How do you migrate a local database without losing unsynced data?

## Senior

1. Design a download manager for large offline content.
2. How do you test offline behaviour?
3. How do you cache financial data safely for offline viewing?
4. How do you keep an offline-first app from filling the user's storage?
5. How do background execution limits affect offline-first apps, and how do you design around them?

## Staff Engineer

1. Design EduVerse's offline-first architecture for schools with connectivity once a day.
2. Define the data inventory and policies an offline-first app needs, and how you'd keep them current as the app grows.
3. Build or buy: how would you choose between a sync-capable database product and your own repository-plus-sync layer?

---

# Model Interview Answers

## Beginner

### Q1. What does offline-first mean?

**Answer**

An offline-first app is designed so that its main features work using data stored on the device, with the network used in the background to refresh data and send changes. Users can open screens, read content and make changes with no connection, and the app synchronizes when a connection returns. Offline isn't a special error mode; it's the normal way the app works, and a good connection just makes data fresher.

---

### Q2. How is offline-first different from caching?

**Answer**

A cache keeps copies of server data to make things faster, and those copies can be thrown away and fetched again at any time. An offline-first app also holds the user's own work — unsent assignments, notes, answers — that exists only on the device until it syncs. That data must never be deleted casually, it needs a durable place on disk, and it needs a reliable way to reach the server. Caches can live in directories the OS may clear; offline data can't.

---

### Q3. Why should the UI read from a local database instead of the network?

**Answer**

Reading locally is instant and works without a connection, so screens open immediately and never show endless spinners. The network becomes something that updates the database in the background; because the UI observes the database, new data appears automatically when it arrives. It also means there's only one place the UI gets data from, which avoids inconsistencies between what different screens show.

---

### Q4. Where should an app store small settings, secrets and large files?

**Answer**

Small settings go in a key-value store: DataStore on Android, `UserDefaults` on iOS. Secrets like tokens go in secure storage backed by hardware: the Android Keystore or the iOS Keychain. Structured records go in a database such as Room or SwiftData. Large files like videos go in the app's private files directory on Android or Application Support on iOS — not in the cache directory if the user needs them offline, because the system can delete caches when storage is low.

---

### Q5. Why should an app show when data was last updated?

**Answer**

When the app shows cached data offline, the user can't tell whether it's current unless the app says so. A timetable that changed this morning, or a balance from yesterday, can mislead them if it looks live. A quiet label like "Last updated 5 h ago" keeps the app useful offline while being honest, and it disappears once fresh data arrives.

---

## Intermediate

### Q1. What is a single source of truth, and how does the repository pattern implement it?

**Answer**

A single source of truth means each piece of data has one authoritative place the UI reads it from — in an offline-first app, the local database. The repository is the layer that owns that data: it exposes observable queries (Room `Flow`, SwiftData `@Query`, Drift streams) to the UI, writes user changes to the database (with outbox entries for sync), and fetches from the network only to update the database, never handing network responses straight to the UI. This keeps every screen consistent, makes offline behaviour automatic, and makes the app easy to test by faking the network or the database.

---

### Q2. Why isn't "connected" the same as "online", and how do you detect real connectivity?

**Answer**

A device can be connected to Wi-Fi that requires a login page (a captive portal), or to a network with no route to the internet, or to a link so poor that requests fail. Android exposes `NET_CAPABILITY_VALIDATED` on a network's capabilities, meaning the system has confirmed internet access; iOS's `NWPathMonitor` reports a path's status plus whether it's expensive or constrained; React Native's NetInfo has `isInternetReachable`. Even these signals only mean it's worth trying: requests still need timeouts and retries, and writes always go through a durable outbox. Apps also respect metered networks and the user's data-saving settings for large transfers.

---

### Q3. Explain stale-while-revalidate with max-age and max-stale.

**Answer**

Each dataset gets two limits. Within **max-age**, data is fresh and shown without refreshing. Between max-age and **max-stale**, data is shown immediately while a background refresh runs, and the UI updates when the refresh writes new data. Beyond max-stale, the app fetches before showing if it's online; offline, it shows the old data with a clear warning rather than nothing. The limits come from what the data means: a timetable might be fresh for an hour and acceptable for a week, a balance fresh for a minute and acceptable for ten.

---

### Q4. Which storage directories can the OS clear, and what does that mean for downloads?

**Answer**

On Android, `cacheDir` can be cleared by the system when storage is low, while `filesDir` and databases persist until the app is uninstalled or the user clears its storage. On iOS, `Caches` and `tmp` can be purged when the device is low on space; Documents and Application Support persist. So anything the user explicitly downloaded for offline use must go in durable storage — `filesDir` or Application Support — ideally excluded from cloud backup because it can be downloaded again, with the app managing its size through its own eviction rules and a storage screen.

---

### Q5. How do you migrate a local database without losing unsynced data?

**Answer**

Write explicit, incremental migrations for every schema change (Room `Migration` objects, SwiftData `SchemaMigrationPlan`, Drift `MigrationStrategy`) and never use destructive fallbacks on databases holding user data, because unsynced rows and outbox entries exist only on the device. Additive changes like new nullable or defaulted columns are cheap; renames and type changes may need a table rebuild that copies rows inside the migration's transaction. The outbox format must be migrated or kept backward compatible, and the server must accept mutations from older versions. Export schemas and test migration paths from every shipped version in CI, using databases seeded with pending outbox entries.

---

## Senior

### Q1. Design a download manager for large offline content.

**Answer**

**State:** a database table holds each item's state (queued, downloading, ready, failed, expired), byte progress, file path, checksum, pinned flag, last-opened time and licence expiry. The UI observes it, so state is correct after process death.

**Transfers:** run in system-managed mechanisms that survive the app — WorkManager long-running workers or `DownloadManager` on Android, background `URLSession` on iOS — with HTTP range requests for resumption and checksum verification before marking items ready.

**Policies:**

* Respect network type (Wi-Fi only by default for large files; a cellular option with size warnings) and Low Data Mode.
* Check free space before starting.
* Limit concurrency.

**Storage:** files go in durable app storage, excluded from backup; prefetched items are evicted by LRU under a budget; pinned items are removed only by the user.

**Observability:** success rate, time to ready, bytes over cellular, failures by reason, storage used.

---

### Q2. How do you test offline behaviour?

**Answer**

**Unit tests:** repositories with a fake network that fails, times out or returns stale data, asserting the UI state comes from the database; freshness policies; migrations from every shipped schema version with pending outbox rows.

**Integration tests:** real databases and fake servers — write offline, kill the app, restore the network, and assert exactly-once delivery.

**Manual and automated device tests:**

* Airplane mode, captive-portal Wi-Fi, network link conditioners (high latency, packet loss).
* Switching between Wi-Fi and cellular mid-sync.
* Low storage (fill the device) and app updates with unsynced data.
* Background sync after reboot.

**Production:** monitor outbox age at app open, sync error rates, and support tickets mentioning lost work.

---

### Q3. How do you cache financial data safely for offline viewing?

**Answer**

**Minimize:** cache only what offline users need — for example, the last 12 months of transactions and saved payees — never card numbers or secrets.

**Protect:** store it in an encrypted database whose key lives in the Android Keystore or iOS Keychain (hardware-backed, non-exportable), and exclude it from backups.

**Be honest:** label every number with its time; set short max-stale limits for balances and hide them beyond that. Never compute balances locally from cached transactions.

**Clean up:** wipe the database and its key on logout or account switch.

**Respect authority:** offline payments are pending intents that only the server can confirm ([Payment System](../../08-system-design/payment-system/README.md)).

**Hide sensitive screens:** protect them from screenshots and app-switcher snapshots.

---

### Q4. How do you keep an offline-first app from filling the user's storage?

**Answer**

**Inventory:** classify data by kind and importance — user work (never evicted), user-requested downloads (removed only by the user), prefetched content (evictable), caches (evictable first).

**Budget:** set an overall storage budget and, optionally, per-category budgets. Before large downloads, check free space with the platform APIs. Evict caches and least recently used prefetched content first, and ask the user when that's not enough.

**Bound history:** window old records (for example, a year of history) and purge tombstones once all devices have synced.

**Be visible:** a storage screen shows usage by category with remove buttons.

**Monitor:** storage used per user in production, and outliers.

---

### Q5. How do background execution limits affect offline-first apps, and how do you design around them?

**Answer**

Both platforms restrict background work to save battery: Android has Doze, App Standby buckets and manufacturer-specific restrictions; iOS suspends apps and runs `BGTaskScheduler` tasks only when it chooses. An offline-first app can't count on syncing the instant connectivity returns while it's closed.

So design for opportunistic sync:

* Sync on app foreground and right after local writes when online.
* Use WorkManager with network constraints and background URL sessions for transfers.
* Send push notifications to nudge sync for important server changes.
* Make every sync step idempotent and resumable, so an interrupted run simply continues.

Measure what matters — outbox age at app open and data staleness — rather than how often background tasks run ([Android](../android/README.md), [iOS](../ios/README.md)).

---

## Staff Engineer

### Q1. Design EduVerse's offline-first architecture for schools with connectivity once a day.

**Answer**

**Assumptions:** shared tablets per class, connectivity for minutes a day (for example, when a teacher's phone hotspot is on), attendance, assignments, quizzes and lesson content.

**On device:**

* A local database is the source of truth for rosters, timetable, attendance (append-only events with client UUIDs) and quiz answers (append-only).
* An outbox records every write.
* Lesson packs are pre-downloaded into durable storage.

**Sync window:** when a validated network appears, the sync worker pushes the outbox first (small, critical), then pulls deltas, then downloads content packs by priority, all resumable within short windows. Batch endpoints minimize round trips.

**Server:** accepts mutations idempotently and late — days later, from older app versions.

**Content:** packs are compressed and versioned, with checksums; teachers can pre-load the next week's packs.

**Operations:** dashboards show each school's last sync, outbox sizes and failed packs; devices alert the teacher when unsynced data is older than a threshold. Testing simulates days offline and short windows.

**Rollout:** pilot schools first, measuring data completeness, time to sync and storage use.

---

### Q2. Define the data inventory and policies an offline-first app needs, and how you'd keep them current as the app grows.

**Answer**

**Inventory:** for every dataset, record:

* Source of truth (local or server-authoritative).
* Storage type and location.
* Freshness (max-age, max-stale) and conflict policy ([Offline Sync](../../08-system-design/offline-sync/README.md)).
* Sensitivity (encryption, wipe on logout, backup exclusion).
* Retention and eviction class (never, user-only, LRU, cache).
* Size expectations and an owner.

**Keeping it current:** it lives in the repository next to the code — for example, annotations or a schema file that generates documentation and lint checks. New tables and stores require an inventory entry in code review. CI checks that every table has a migration test, that sensitive tables are encrypted, and that nothing durable is stored in cache directories.

**Review:** periodic reviews compare the inventory with production metrics — storage per category, staleness, sync errors.

This turns offline behaviour from tribal knowledge into an owned, testable contract.

---

### Q3. Build or buy: how would you choose between a sync-capable database product and your own repository-plus-sync layer?

**Answer**

**Criteria:**

* Data model fit (documents versus relational).
* Conflict-resolution flexibility per data type, including server-authoritative rules for money.
* Platform coverage (Android, iOS, Flutter, React Native, web).
* Backend constraints (must it use the vendor's backend?) and data residency.
* Encryption and security reviews.
* Offline query performance, migration story, observability, cost at scale, vendor lock-in and exit plan.
* The team's ability to operate it.

**Buy** when needs match the product's model (mostly document data, standard merging) and time to market matters.

**Build** when data has domain-specific rules (payments, permissions), the backend already exists, or compliance requires control — using standard pieces (SQLite with Room/SwiftData/Drift, an outbox, cursor-based delta APIs).

**De-risk** with a prototype of the hardest flows (multi-device conflicts, long offline periods, schema migrations) under realistic load, and decide on evidence. Either way, keep a repository interface between the UI and the storage, so the choice can be revisited.

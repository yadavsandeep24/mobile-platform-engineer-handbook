# Offline-First — Homework

## Exercise 1

Teacher announcements use max-age 15 minutes and max-stale 2 days (2,880 minutes). Using the `decide` function from the [Kotlin example](./README.md#10-kotlin-example), what should the screen do for: (a) 10 minutes old, offline; (b) 45 minutes old, online; (c) 45 minutes old, offline; (d) 3,000 minutes old, online; (e) 3,000 minutes old, offline?

## Exercise 2

Choose a storage type and location (Android and iOS) for each: (a) the student's "dark mode" setting; (b) a refresh token; (c) 2,000 quiz answers waiting to sync; (d) a 350 MB lesson the student downloaded; (e) 80 MB of course thumbnails; (f) a 600 MB on-device AI model.

## Exercise 3

Using `makeRoom` from the [Dart example](./README.md#11-dart-example) with a 1,600 MB budget and these items — `thumbs` 80 MB (last used day 10), `prefetch-a` 400 MB (day 3), `lesson-pinned` 600 MB (day 1, pinned), `prefetch-b` 300 MB (day 6) — what does it return when the app needs 500 MB, 900 MB and 1,100 MB?

## Exercise 4

EduVerse's database is at version 3 on most phones, but some students haven't updated since version 1. Version 4 adds a `room` column to `timetable` and renames `quiz_answer.text` to `quiz_answer.response`. A teammate suggests `fallbackToDestructiveMigration()` "because the server has everything". What's wrong with that, and what should the team do?

## Exercise 5

Describe what EduVerse should do in each situation: (a) hotel Wi-Fi that shows a login page; (b) good 4G, and the student taps "Download" on a 400 MB lesson; (c) iOS Low Data Mode on, app wants to prefetch tomorrow's lessons; (d) the connectivity API says "online", but the assignment upload times out.

---

# Model Homework Answers

### Exercise 1

```
age=10 online=false -> SHOW_CACHED
age=45 online=true -> SHOW_CACHED_AND_REFRESH
age=45 online=false -> SHOW_CACHED_STALE_BANNER
age=3000 online=true -> BLOCK_AND_FETCH
age=3000 online=false -> SHOW_CACHED_STALE_BANNER
```

(a) Fresh — show it. (b) Stale but within 2 days — show it and refresh in the background. (c) Stale and offline — show it with a "last updated" banner. (d) Older than 2 days and online — fetch before showing (falling back to cached data with a warning if the fetch fails). (e) Very old but offline — still show it with a banner; something is better than nothing.

---

### Exercise 2

| Data | Store | Android location | iOS location |
| ---- | ----- | ---------------- | ------------ |
| (a) Dark mode | Key-value | DataStore (`filesDir`) | `UserDefaults` |
| (b) Refresh token | Secure storage | Keystore-encrypted value | Keychain |
| (c) Quiz answers | Database + outbox | Room in app databases dir | SwiftData / SQLite in Application Support |
| (d) Downloaded lesson | File + download row | `filesDir`, excluded from Auto Backup | Application Support, `isExcludedFromBackup` |
| (e) Thumbnails | Files | `cacheDir` | Caches |
| (f) AI model | File + download row | `filesDir`, excluded from backup | Application Support, excluded from backup |

Only (e) is truly re-creatable and unimportant enough for a cache directory. The model and the lesson can be re-downloaded, but not when offline, so they're durable and excluded from backup instead.

---

### Exercise 3

Used space = 80 + 400 + 600 + 300 = 1,380 MB.

| Needed | Result | Why |
| -----: | ------ | --- |
| 500 MB | `[prefetch-a]` | 1,880 > 1,600; evicting prefetch-a (oldest unpinned) → 980 + 500 = 1,480 ✓ |
| 900 MB | `[prefetch-a, prefetch-b]` | After prefetch-a: 980 + 900 = 1,880 > 1,600; after prefetch-b: 680 + 900 = 1,580 ✓; thumbs kept |
| 1,100 MB | `null` | After evicting all three unpinned items: 600 + 1,100 = 1,700 > 1,600; ask the student |

The pinned lesson is never touched, even when it's the oldest item.

---

### Exercise 4

**What's wrong:** destructive fallback deletes the whole database when no migration path exists. "The server has everything" is false for an offline-first app: unsynced quiz answers, assignments and outbox entries exist **only** on the phone. Students upgrading from version 1 or 3 while offline would lose work. It also forces a full re-download of everything else.

**What to do:**

* Write explicit migrations for every step: 1→2, 2→3, 3→4 (Room chains them), or add direct migrations for large jumps.
* 3→4: `ALTER TABLE timetable ADD COLUMN room TEXT NOT NULL DEFAULT ''`, and `ALTER TABLE quiz_answer RENAME COLUMN text TO response` (SQLite 3.25+, available on modern Android and iOS); on older SQLite, create a new table, copy the rows, drop the old one and rename — inside the migration's transaction.
* Migrate outbox payloads too, or keep the server accepting the old field name from older mutations.
* Export schemas and test every path with Room's `MigrationTestHelper` (or the equivalent) in CI, including databases with pending outbox rows.

---

### Exercise 5

| Situation | Behaviour |
| --------- | --------- |
| (a) Captive portal | The network isn't validated, so treat it as offline: keep working locally, don't start sync. Optionally show "This Wi-Fi needs you to sign in". |
| (b) 4G, user-requested 400 MB download | The student asked for it, so allow it, but warn about cellular data size (or offer "Download on Wi-Fi"), check free space first, and use a resumable, system-managed download. |
| (c) Low Data Mode | Don't prefetch. Defer until an unconstrained, unmetered network (or let the student opt in). |
| (d) "Online" but upload times out | Connectivity APIs only say it's worth trying. The submission stays in the outbox; the worker retries with backoff, and the mutation ID makes retries safe. The UI keeps showing "will send" until the server confirms. |

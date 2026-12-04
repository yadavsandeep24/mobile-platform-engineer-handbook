# Offline Learning

> **Volume 6 – EdTech**
>
> *"For many students, the classroom is a phone that sees Wi-Fi once a week."*

---

## 1. Introduction

Anita lives in a village two hours from the nearest town. Her family shares one 16 GB Android phone with a prepaid data plan. Her school has Wi-Fi in the library, and she can use it for about 30 minutes every Sunday.

For EduVerse to work for her:

* In those 30 minutes, the phone must download **this week's lessons** — videos, notes and quizzes — and nothing she doesn't need.
* A download interrupted when the library closes must **resume** next week, not start over.
* A corrupted or half-downloaded video must **never** be played.
* Downloads must fit on a phone full of family photos, and never fill it completely.
* From Monday to Saturday, everything must work **with no network at all**: lessons, notes, quizzes, progress.
* Next Sunday, her progress syncs and only the **changed** parts of updated lessons download.

How local edits and progress sync with the server — outboxes, cursors, conflict resolution — is covered in [Offline Sync](../../08-system-design/offline-sync/README.md). This chapter covers the **content side** of offline learning: packaging courses for offline use, managing downloads and storage, keeping content intact and licensed, and updating it cheaply.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    W["Sunday · school Wi-Fi<br/>30 minutes"] --> D["download this<br/>week's lessons"]
    D --> O["Mon–Sat offline<br/>watch, read, quiz"]
    O --> S["next Sunday<br/>sync progress, update packs"]
    S --> D
```

### Learning Objectives

After completing this chapter, you will be able to:

* Package course content as signed, hashed, versioned packs.
* Build a download pipeline with queues, resumable Range requests, verification and atomic installs.
* Update packs with manifest diffs instead of full downloads.
* Plan downloads within a storage budget and evict content safely.
* Handle offline licences for protected content.
* Design peer-to-peer content sharing that stays trustworthy.
* Choose a prefetch strategy for students with rare connectivity.

---

## 2. Why Does Offline Learning Matter?

### Connectivity Is Uneven

Many students worldwide have intermittent, slow or expensive internet. Mobile data costs a significant share of income in some regions, and rural coverage is patchy. An app that streams everything excludes exactly the students who could benefit most from digital learning.

### From CDs to Downloads

Before smartphones, offline learning meant CDs, DVDs and preloaded tablets. They worked without a network but couldn't be updated: a mistake in a lesson stayed until the next disc. Phones made it possible to download content when connected and update it later.

### "Download" Is Harder Than It Looks

Early app downloads were a single HTTP request saved to a file. In practice that failed constantly: interrupted downloads restarted from zero, half-written files crashed the player, storage filled up and broke the phone, and updates re-downloaded entire courses for a one-line fix.

### Why Earlier Approaches Failed

* **Streaming-only apps** — useless without a network.
* **Preloaded media** — impossible to update or personalise.
* **Naive downloads** — no resume, no verification, no storage awareness.
* **Caching instead of downloading** — the OS purged "cached" lessons just before the student needed them.

> **Clarification:** A **cache** is a disposable copy the system may delete at any time. A **download** is content the student deliberately keeps for offline use. They belong in different storage locations with different rules; see [Caching](../../08-system-design/caching/README.md).

---

## 3. Problem Statement

> **How do we get the right learning content onto a phone during short, unreliable connectivity windows, keep it intact, licensed and within storage limits, and update it cheaply?**

### EduVerse

* Course packs per module: videos, PDFs, quizzes, images.
* Weekly connectivity windows for some students; daily for others.
* Low-storage phones shared by families.
* Teachers update lessons during the term.

### PayFlow

PayFlow's merchant app in small shops faces the same problem: product catalogues, QR configuration and fee tables must work offline, be verifiably authentic, and expire if the shop doesn't reconnect.

### Engineering Challenge

| Requirement | Why it is hard |
| ----------- | -------------- |
| Short windows | Must download the most useful content first |
| Interruptions | Downloads must resume where they stopped |
| Integrity | Partial or corrupted files must never be used |
| Storage | Small phones, shared with photos and other apps |
| Updates | Re-downloading whole courses wastes data and time |
| Licensing | Paid or protected content must stop working after access ends |
| Peer sharing | Content copied between phones must be trustworthy |

Engineers must decide:

* What is the unit of download — a course, a module, a lesson, a file?
* What runs first when the window is short?
* How does the app know a file is complete and correct?
* What can be deleted when space runs out, and who decides?

---

## 4. Internal Working

### Content Packs

A **pack** is a downloadable unit — usually one module or lesson — described by a **manifest**: a JSON document listing every asset with its path, size and **SHA-256 hash**. The manifest is **signed** by the server, so the app can verify that it came from EduVerse and wasn't altered.

<!-- diagram: diagrams/02-content-pack.mmd -->
```mermaid
flowchart TB
    P["pack · Physics Motion v4"] --> M["manifest.json<br/>signed by server"]
    M --> A1["intro.mp4<br/>size · sha256"]
    M --> A2["notes.pdf<br/>size · sha256"]
    M --> A3["quiz.json<br/>size · sha256"]
```

* The **hash** is a fingerprint of the file's bytes. If even one byte differs, the hash is completely different.
* The **signature** proves who produced the manifest. If the manifest is authentic and each file matches its hash, every file is authentic — no matter where the bytes came from.

### The Download Pipeline

<!-- diagram: diagrams/03-download-pipeline.mmd -->
```mermaid
flowchart TB
    Q["download queue<br/>by priority"] --> C{"Wi-Fi and<br/>enough space?"}
    C -->|"no"| W["wait"]
    C -->|"yes"| F["fetch with<br/>Range requests"]
    F --> V["verify sha256"]
    V -->|"ok"| I["atomic install"]
    V -->|"mismatch"| R["delete · retry"]
```

1. **Queue** — downloads wait in a persistent queue, ordered by priority (this week's lessons first, then optional extras).
2. **Constraints** — run on unmetered networks by default (user can override), with enough free space, and ideally while charging for large packs.
3. **Fetch** — download resumably with HTTP Range requests.
4. **Verify** — compute SHA-256 while writing; compare with the manifest.
5. **Install** — atomically make the file visible to the app, and record it in the local database.

On Android, WorkManager provides persistent, constraint-aware execution; on iOS, a background `URLSession` lets the system continue downloads while the app is suspended.

### Resumable Downloads With Range

HTTP lets a client ask for part of a file: `Range: bytes=75497472-` means "from byte 75,497,472 to the end". A server that supports it replies **206 Partial Content** with just those bytes.

<!-- diagram: diagrams/04-range-resume.mmd -->
```mermaid
flowchart TB
    P["partial file<br/>72 MiB of 160 MiB"] --> R["GET with<br/>Range: bytes=75497472-"]
    R --> S{"server reply"}
    S -->|"206 Partial Content"| A["append remaining<br/>88 MiB"]
    S -->|"200 OK"| X["range ignored ·<br/>restart from zero"]
```

> **Real hardware caveat:** Not every server or proxy honours Range. If the reply is **200 OK** instead of 206, the server is sending the whole file, and the app must discard its partial file and start over — appending a full response to a partial file corrupts it. Also send `If-Range` with the file's ETag, so a file that changed on the server isn't stitched together from two versions.

### Verify, Then Install Atomically

<!-- diagram: diagrams/05-atomic-install.mmd -->
```mermaid
flowchart TB
    T["write to motion.mp4.part"] --> H["hash while writing"]
    H --> C{"hash matches<br/>manifest?"}
    C -->|"yes"| M["rename to motion.mp4<br/>atomic on same volume"]
    C -->|"no"| D["delete .part"]
    M --> U["mark asset installed<br/>in local DB"]
```

Writing to `motion.mp4.part` and renaming to `motion.mp4` only after verification means the app never sees a half-written file: a rename within one filesystem is **atomic** — it either happens completely or not at all. If the app is killed mid-download, the `.part` file is resumed or discarded on next launch.

### Updating Packs With Manifest Diffs

When a teacher fixes a lesson, the server publishes a new pack version. The app downloads the **new manifest** (small), compares it with the installed one by path and hash, and downloads only what changed.

<!-- diagram: diagrams/06-manifest-diff.mmd -->
```mermaid
flowchart TB
    O["installed manifest v3"] --> D["compare by<br/>path and sha256"]
    N["new manifest v4"] --> D
    D --> K["same hash → keep"]
    D --> G["new or changed → download"]
    D --> X["missing in v4 → delete"]
```

> **Simplified model:** File-level diffing re-downloads a whole video even if only a few seconds changed. Finer-grained schemes (chunk-level hashing, binary deltas) save more but add complexity. For video, re-encoding usually changes most bytes anyway, so file-level diffs capture most of the benefit.

### Offline-First Lesson Opening

<!-- diagram: diagrams/12-lesson-open.mmd -->
```mermaid
flowchart TB
    O["open lesson"] --> L{"installed and<br/>verified?"}
    L -->|"yes"| P["play from disk"]
    L -->|"no"| N{"online?"}
    N -->|"yes"| S["stream"]
    N -->|"no"| M["show 'download<br/>next time you're online'"]
```

The app checks local, verified content first; streaming is the fallback. A lesson's progress and quiz answers are recorded locally either way and synced later through the outbox pattern.

---

## 5. Pack Data Representation

### Manifest

```json
{
  "packId": "physics-motion",
  "version": 4,
  "minAppVersion": 212,
  "assets": [
    { "path": "intro.mp4", "size": 120000000, "sha256": "9f2c…" },
    { "path": "motion.mp4", "size": 160000000, "sha256": "a71e…" },
    { "path": "notes.pdf", "size": 4000000, "sha256": "03bd…" },
    { "path": "quiz.json", "size": 120000, "sha256": "5c90…" },
    { "path": "graphs.mp4", "size": 90000000, "sha256": "e44a…" }
  ],
  "signature": "base64…"
}
```

### Local Database

| Table | Key columns |
| ----- | ----------- |
| `pack` | `pack_id`, `installed_version`, `manifest_json`, `state` (queued, downloading, installed, update available), `last_opened_at`, `pinned` |
| `asset` | `pack_id`, `path`, `size`, `sha256`, `state`, `bytes_downloaded` |
| `download_task` | `pack_id`, `priority`, `requires_unmetered`, `attempts`, `last_error` |
| `licence` | `pack_id`, `expires_at`, `last_check_in` |

### Where Files Live

| Platform | Location for downloads | Avoid |
| -------- | ---------------------- | ----- |
| Android | `filesDir` or app-specific external storage (`getExternalFilesDir`) for large media, including SD cards | `cacheDir` (purgeable) |
| iOS | Application Support, with `isExcludedFromBackup` set | `Caches` (purgeable); un-excluded files bloat iCloud backups |
| Flutter | `getApplicationSupportDirectory()` from `path_provider` | Temporary directory |
| React Native | Document or Application Support directory via a file-system library | Cache directory |

> **Runtime caveat:** Never load a whole video or large PDF into memory to hash or copy it. Stream it: read a chunk (for example 64 KB), update the hash, write the chunk. Memory stays constant whatever the file size — on the JVM, Dart VM, Swift and React Native's native side alike.

---

## 6. Step-by-Step Execution

Anita has **Motion v3** installed. On Sunday, the app finds **v4**.

| Asset | v3 (MB, hash) | v4 (MB, hash) |
| ----- | ------------- | ------------- |
| intro.mp4 | 120, h1 | 120, h1 |
| motion.mp4 | 180, h2 | 160, h5 (re-recorded) |
| notes.pdf | 4, h3 | 4, h3 |
| quiz.json | 0.1, h4 | 0.12, h6 (a question fixed) |
| old-worksheet.pdf | 2, h8 | — |
| graphs.mp4 | — | 90, h7 (new) |

**Step 1: Fetch and verify the v4 manifest.** A few KB. The app checks the signature with EduVerse's public key embedded in the app.

**Step 2: Diff by path and hash.**

* Same hash → **keep**: intro.mp4, notes.pdf (124 MB).
* Changed hash → **download**: motion.mp4 (160 MB), quiz.json (0.12 MB).
* New → **download**: graphs.mp4 (90 MB).
* Missing from v4 → **delete after install**: old-worksheet.pdf (2 MB).

**Step 3: Size the work.** Download 250.12 MB instead of the full 374.12 MB — a third less data on a metered or slow connection.

<!-- diagram: diagrams/07-diff-walkthrough.mmd -->
```mermaid
flowchart TB
    V["v4 · 5 assets · 374.1 MB"] --> K["keep intro, notes<br/>124 MB"]
    V --> G["download motion, quiz,<br/>graphs · 250.1 MB"]
    O["v3 only"] --> X["delete old-worksheet<br/>2 MB"]
    G --> S["saves 124 MB<br/>vs full download"]
```

**Step 4: Prioritise.** quiz.json first (tiny, unblocks this week's quiz), then motion.mp4 (this week's lesson), then graphs.mp4 (next week).

**Step 5: Interruption.** The library closes after 72 MiB of motion.mp4. The `.part` file and `bytes_downloaded` are saved.

**Step 6: Resume next window.** `GET motion.mp4` with `Range: bytes=75497472-` and `If-Range: "<etag>"`. The server answers 206; the app appends the remaining 88 MiB, hashing as it goes.

**Step 7: Verify and install.** The SHA-256 of the complete file matches the manifest. Rename `.part` → final name, update the database, then delete old-worksheet.pdf and mark v4 installed. Until this moment, v3's files kept working — the student never had a broken lesson.

> **Note:** Keeping v3 usable until v4 is completely installed requires temporary extra space for changed files. If space is tight, the planner can update one asset at a time, or ask the student.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Manifest diff | O(a) | Put the old manifest's assets in a hash map by path, then look up each new asset |
| Download one asset of size S | O(S) | Each byte transferred once (plus re-sent ranges after failures) |
| Resume | O(S − downloaded) | Only missing bytes are requested |
| SHA-256 | O(S) | Streams over every byte once; done while downloading |
| Signature check | O(manifest size) | One public-key verification |
| Storage plan | O(n) | Walk upcoming lessons in order until the budget is used |
| LRU eviction | O(p log p) | Sort p candidate packs by last opened, or keep them in an ordered structure |

**Why diffing by hash map is O(a):** comparing each new asset against every old asset would be O(a²). A hash map from path to hash makes each comparison O(1) on average; see [HashMap](../../02-data-structures/09-hashmap/README.md).

**Best case:** a manifest check finds nothing changed — one tiny request.

**Worst case:** a first install of a large course on a slow link; Range resumes bound the waste per interruption to the bytes in flight.

---

## 8. Space Complexity

| Data | Grows with | Illustrative size |
| ---- | ---------- | ----------------- |
| Video lessons | Duration × bitrate | Hundreds of MB per hour at mobile-friendly quality (approximate) |
| PDFs and images | Pages | A few MB per lesson |
| Quizzes and metadata | Questions | KB |
| Manifest | Assets | KB |
| Temporary `.part` files | Assets in flight | Up to the size of changed assets during updates |
| Local database | Packs and assets | KB |

The storage planner keeps three numbers in view:

* **Free space** reported by the OS.
* A **reserve** left free for the phone itself (for example 1 GB, illustrative), so downloads never cause "storage full" problems for the family's photos and messages.
* The **user budget** for EduVerse downloads, shown in settings.

<!-- diagram: diagrams/08-storage-budget.mmd -->
```mermaid
flowchart TB
    F["free space 3.2 GB"] --> R["minus reserve<br/>1 GB for the OS"]
    R --> B["user budget 1.5 GB"]
    B --> P["plan next lessons<br/>in course order"]
    P --> S["skip what doesn't fit ·<br/>tell the student"]
```

When space is needed, eviction removes the least recently used **completed** content — never unsynced progress or answers, and never pinned packs:

<!-- diagram: diagrams/09-eviction.mmd -->
```mermaid
flowchart TB
    L["low on space"] --> N["never evict<br/>unsynced progress or answers"]
    L --> C["candidates: completed<br/>lessons, oldest first"]
    C --> A["ask or auto-remove<br/>per user setting"]
    A --> F["space freed ·<br/>re-download any time"]
```

---

## 9. Advantages and Risks

**Advantages:**

* Students learn regardless of connectivity, and families spend less on data.
* Verified, atomic installs mean lessons never fail mid-way because of a bad file.
* Manifest diffs make updates cheap.
* Storage budgets keep the phone usable for everything else.
* Signed packs enable safe sharing between devices.

**Risks:**

* **Purgeable locations** — the OS deletes "cached" lessons.
* **Corrupt installs** — appending a 200 response to a partial file, or using unverified files.
* **Phone full** — downloads consuming the last free space.
* **Data shock** — large downloads on metered connections without consent.
* **Stale content** — offline students using an outdated lesson with a known error.
* **Licence gaps** — paid content playable forever after a refund.
* **Silent eviction** — deleting downloads the student was counting on.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Diffing two manifests to decide what to keep, download and delete:

```kotlin
data class Asset(val path: String, val bytes: Long, val sha256: String)

data class PackDiff(val keep: List<Asset>, val download: List<Asset>, val delete: List<Asset>) {
    val downloadBytes get() = download.sumOf { it.bytes }
    val keepBytes get() = keep.sumOf { it.bytes }
}

/** Compares by path and hash in O(a) using a map of the installed manifest. */
fun diff(installed: List<Asset>, latest: List<Asset>): PackDiff {
    val old = installed.associateBy { it.path }
    val (keep, download) = latest.partition { old[it.path]?.sha256 == it.sha256 }
    val latestPaths = latest.map { it.path }.toSet()
    val delete = installed.filter { it.path !in latestPaths }
    return PackDiff(keep, download, delete)
}

fun mb(x: Double) = (x * 1_000_000).toLong()
fun Long.inMb() = "%.2f MB".format(this / 1_000_000.0)

fun main() {
    val v3 = listOf(
        Asset("intro.mp4", mb(120.0), "h1"), Asset("motion.mp4", mb(180.0), "h2"),
        Asset("notes.pdf", mb(4.0), "h3"), Asset("quiz.json", mb(0.1), "h4"),
        Asset("old-worksheet.pdf", mb(2.0), "h8"),
    )
    val v4 = listOf(
        Asset("intro.mp4", mb(120.0), "h1"), Asset("motion.mp4", mb(160.0), "h5"),
        Asset("notes.pdf", mb(4.0), "h3"), Asset("quiz.json", mb(0.12), "h6"),
        Asset("graphs.mp4", mb(90.0), "h7"),
    )
    val d = diff(v3, v4)
    println("keep:     ${d.keep.map { it.path }} (${d.keepBytes.inMb()})")
    println("download: ${d.download.map { it.path }} (${d.downloadBytes.inMb()})")
    println("delete:   ${d.delete.map { it.path }}")
    println("full pack would be ${v4.sumOf { it.bytes }.inMb()}")
}
```

Output:

```text
keep:     [intro.mp4, notes.pdf] (124.00 MB)
download: [motion.mp4, quiz.json, graphs.mp4] (250.12 MB)
delete:   [old-worksheet.pdf]
full pack would be 374.12 MB
```

What happens internally:

* `associateBy` builds a `LinkedHashMap` from path to asset in O(a); each lookup in `partition` is O(1) on average, so the whole diff is O(a).
* `partition` splits the new manifest into two lists in one pass, preserving manifest order, which the download queue can then reorder by priority.
* Comparing **hashes**, not sizes or timestamps, is what makes the diff trustworthy: a re-encoded file can have the same size, and timestamps change on copies.
* Sizes are `Long`: video files easily exceed `Int.MAX_VALUE` (about 2.1 billion bytes) when courses are summed.

---

## 11. Dart Example

Planning this week's downloads within a storage budget and reserve:

```dart
class Lesson {
  const Lesson(this.id, this.mb, {this.installed = false});
  final String id;
  final int mb;
  final bool installed;
}

class Plan {
  const Plan(this.download, this.blockedBy, this.availableMb);
  final List<String> download;
  final String? blockedBy;
  final int availableMb;
}

/// Downloads upcoming lessons in course order until the budget is used.
/// Stops at the first lesson that doesn't fit, so the student never gets lesson 8 without lesson 7.
Plan planDownloads(List<Lesson> upcoming, {required int freeMb, required int reserveMb, required int budgetMb}) {
  final usedMb = upcoming.where((l) => l.installed).fold<int>(0, (s, l) => s + l.mb);
  final cap = (freeMb - reserveMb) < budgetMb ? freeMb - reserveMb : budgetMb;
  var left = cap - usedMb;
  final picks = <String>[];
  for (final l in upcoming.where((l) => !l.installed)) {
    if (l.mb > left) return Plan(picks, l.id, cap - usedMb);
    picks.add(l.id);
    left -= l.mb;
  }
  return Plan(picks, null, cap - usedMb);
}

void main() {
  const upcoming = [
    Lesson('L4', 200, installed: true), // in progress, already on the phone
    Lesson('L5', 350), Lesson('L6', 420), Lesson('L7', 300), Lesson('L8', 380), Lesson('L9', 250),
  ];
  final plan = planDownloads(upcoming, freeMb: 3200, reserveMb: 1000, budgetMb: 1500);
  print('available for new downloads: ${plan.availableMb} MB');
  print('download: ${plan.download}');
  print('next blocked by: ${plan.blockedBy}');
}
```

Output:

```text
available for new downloads: 1300 MB
download: [L5, L6, L7]
next blocked by: L8
```

* The cap is the smaller of the user's budget (1,500 MB) and free space minus the reserve (3,200 − 1,000 = 2,200 MB). Lesson 4 already uses 200 MB, leaving 1,300 MB.
* L5, L6 and L7 use 1,070 MB; L8 (380 MB) doesn't fit in the remaining 230 MB, so the planner stops and the app tells Anita: "Free up space or raise your limit to get Lesson 8".
* Stopping at the first lesson that doesn't fit is a product choice: skipping ahead to the smaller L9 would leave a gap in the course.
* After this week, completed lessons become eviction candidates, and the window rolls forward.

---

## 12. Android Example

Checking allocatable space, verifying a download's SHA-256 while streaming, and installing atomically:

```kotlin
import android.content.Context
import android.os.storage.StorageManager
import java.io.File
import java.io.InputStream
import java.security.MessageDigest

/** Bytes the app can use on its internal volume, including space the system can free from caches. */
fun allocatableBytes(context: Context): Long {
    val storage = context.getSystemService(StorageManager::class.java)
    val uuid = storage.getUuidForPath(context.filesDir)
    return storage.getAllocatableBytes(uuid)
}

/**
 * Streams [body] into a .part file, hashing as it writes, then renames into place only if the hash matches.
 * Runs on a background thread (for example inside a CoroutineWorker).
 */
fun installVerified(body: InputStream, packDir: File, path: String, expectedSha256: String): Boolean {
    val part = File(packDir, "$path.part")
    val final = File(packDir, path)
    val digest = MessageDigest.getInstance("SHA-256")
    part.outputStream().use { out ->
        val buffer = ByteArray(64 * 1024)
        while (true) {
            val read = body.read(buffer)
            if (read < 0) break
            digest.update(buffer, 0, read)
            out.write(buffer, 0, read)
        }
        out.fd.sync()                                  // make sure bytes are on disk before renaming
    }
    val actual = digest.digest().joinToString("") { "%02x".format(it) }
    if (actual != expectedSha256) {
        part.delete()
        return false
    }
    return part.renameTo(final)                        // atomic within the same directory
}
```

What happens internally:

* `StorageManager.getAllocatableBytes` (API 26+) reports how much the app can allocate, including space the system could free by clearing other apps' caches; it is a better input for the planner than raw free space. Calling `allocateBytes` before a large download asks the system to make that much space available, clearing cached data if needed.
* The 64 KB buffer keeps memory constant: a 160 MB video never sits in the Java heap.
* `MessageDigest` hashes incrementally with `update`, so verification costs no extra pass over the file.
* `fd.sync()` flushes the file to storage before the rename; without it, a power loss could leave a renamed but incomplete file. The rename is atomic because `.part` and the final file are in the same directory on the same filesystem.
* In production this runs inside a WorkManager `CoroutineWorker` with `NetworkType.UNMETERED` and `setRequiresStorageNotLow(true)` constraints, resuming with Range requests from `part.length()`.

---

## 13. Flutter Example

A downloads screen row that shows each pack's state honestly:

```dart
import 'package:flutter/material.dart';

enum PackState { queued, waitingForWifi, downloading, verifying, installed, updateAvailable, failed }

class PackRow extends StatelessWidget {
  const PackRow({
    super.key,
    required this.title,
    required this.state,
    required this.downloadedMb,
    required this.totalMb,
    required this.onAction,
  });

  final String title;
  final PackState state;
  final int downloadedMb;
  final int totalMb;
  final VoidCallback onAction;

  ({String label, IconData icon, String? action}) get _view => switch (state) {
        PackState.queued => (label: 'Queued', icon: Icons.schedule, action: null),
        PackState.waitingForWifi => (label: 'Waiting for Wi-Fi', icon: Icons.wifi_off, action: 'Use mobile data'),
        PackState.downloading => (label: '$downloadedMb of $totalMb MB', icon: Icons.downloading, action: 'Pause'),
        PackState.verifying => (label: 'Checking files…', icon: Icons.verified_outlined, action: null),
        PackState.installed => (label: 'Available offline · $totalMb MB', icon: Icons.offline_pin, action: 'Remove'),
        PackState.updateAvailable => (label: 'Update available', icon: Icons.system_update, action: 'Update'),
        PackState.failed => (label: 'Download failed', icon: Icons.error_outline, action: 'Retry'),
      };

  @override
  Widget build(BuildContext context) {
    final v = _view;
    return ListTile(
      leading: Icon(v.icon),
      title: Text(title),
      subtitle: state == PackState.downloading
          ? LinearProgressIndicator(value: totalMb == 0 ? null : downloadedMb / totalMb)
          : Text(v.label),
      trailing: v.action == null ? null : TextButton(onPressed: onAction, child: Text(v.action!)),
    );
  }
}
```

* A Dart 3 **record** `({String label, IconData icon, String? action})` bundles the view data for each state; the `switch` expression is exhaustive over the enum.
* "Waiting for Wi-Fi" with a **Use mobile data** option respects data costs while letting the student decide.
* **Verifying** is shown as its own state: hashing a large video takes a few seconds on low-end phones, and an unexplained pause looks like a hang.
* Sizes are always visible. On a shared 16 GB phone, families decide what to keep based on megabytes.

---

## 14. iOS Example

Background downloads that land in Application Support and are excluded from iCloud backup:

```swift
import Foundation

final class PackDownloader: NSObject, URLSessionDownloadDelegate {
    static let shared = PackDownloader()

    private lazy var session: URLSession = {
        let config = URLSessionConfiguration.background(withIdentifier: "com.eduverse.packs")
        config.allowsExpensiveNetworkAccess = false     // wait for Wi-Fi unless the user opts in
        config.allowsConstrainedNetworkAccess = false   // respect Low Data Mode
        config.sessionSendsLaunchEvents = true
        return URLSession(configuration: config, delegate: self, delegateQueue: nil)
    }()

    func download(_ url: URL, assetPath: String) {
        let task = session.downloadTask(with: url)
        task.taskDescription = assetPath
        task.resume()
    }

    func urlSession(_ session: URLSession, downloadTask: URLSessionDownloadTask, didFinishDownloadingTo location: URL) {
        guard let path = downloadTask.taskDescription else { return }
        do {
            let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                                      appropriateFor: nil, create: true)
            var destination = support.appendingPathComponent("packs").appendingPathComponent(path)
            try FileManager.default.createDirectory(at: destination.deletingLastPathComponent(),
                                                    withIntermediateDirectories: true)
            if FileManager.default.fileExists(atPath: destination.path) {
                try FileManager.default.removeItem(at: destination)
            }
            try FileManager.default.moveItem(at: location, to: destination)   // must happen before returning

            var values = URLResourceValues()
            values.isExcludedFromBackup = true          // re-downloadable content stays out of iCloud backups
            try destination.setResourceValues(values)
            // next: verify SHA-256 against the manifest, then mark installed in the local database
        } catch {
            print("install failed for \(path): \(error)")
        }
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: Error?) {
        if let error = error as NSError?,
           let resumeData = error.userInfo[NSURLSessionDownloadTaskResumeData] as? Data {
            print("store \(resumeData.count) bytes of resume data for \(task.taskDescription ?? "?")")
        }
    }
}
```

* The temporary file at `location` is deleted as soon as the delegate method returns, so it must be moved first.
* `isExcludedFromBackup` keeps gigabytes of re-downloadable video out of the family's iCloud backup, which Apple's storage guidelines expect for such content.
* `allowsExpensiveNetworkAccess = false` and `allowsConstrainedNetworkAccess = false` make the system wait for Wi-Fi and respect Low Data Mode — the iOS equivalent of an unmetered constraint.
* When a download fails, the error may carry **resume data**; passing it to `downloadTask(withResumeData:)` continues from where it stopped, using Range requests under the hood.

---

## 15. React Native Example

Subscribing to a native download manager's progress events, with cleanup:

```tsx
import { useEffect, useState } from 'react';
import { NativeEventEmitter, NativeModules } from 'react-native';

type PackProgress = { packId: string; downloadedBytes: number; totalBytes: number; state: string };

interface PackDownloaderModule {
  enqueue(packId: string, manifestUrl: string, allowMetered: boolean): Promise<void>;
  getAll(): Promise<PackProgress[]>;
  addListener(eventName: string): void;      // required by NativeEventEmitter on iOS
  removeListeners(count: number): void;
}

const Downloader = NativeModules.PackDownloader as PackDownloaderModule;
const emitter = new NativeEventEmitter(NativeModules.PackDownloader);

export function usePackDownloads() {
  const [packs, setPacks] = useState<Record<string, PackProgress>>({});

  useEffect(() => {
    let active = true;
    Downloader.getAll().then((all) => {
      if (active) setPacks(Object.fromEntries(all.map((p) => [p.packId, p])));
    });
    const sub = emitter.addListener('packProgress', (p: PackProgress) => {
      setPacks((prev) => ({ ...prev, [p.packId]: p }));
    });
    return () => {
      active = false;
      sub.remove();                         // stop receiving events after unmount
    };
  }, []);

  const enqueue = (packId: string, manifestUrl: string, allowMetered = false) =>
    Downloader.enqueue(packId, manifestUrl, allowMetered);

  return { packs, enqueue };
}
```

What happens internally:

* The downloads themselves run in **native code** (WorkManager on Android, a background `URLSession` on iOS). They continue when the JS runtime is paused or the app is closed; JS only enqueues work and displays progress.
* File bytes never touch the Hermes JS heap — only small progress objects cross from native to JS as events.
* The native module should throttle events (for example a few per second per pack); a flood of progress events would keep the JS thread busy and drop frames.
* The cleanup removes the listener, so leaving the downloads screen doesn't leak a subscription that keeps calling `setPacks` on an unmounted component. With the New Architecture, the same module can be a TurboModule with typed events, but the subscribe-and-clean-up pattern is unchanged.

---

## 16. FinTech Example

### PayFlow Merchant Offline Packs

A small shop's PayFlow app must keep working through network outages. It uses the same pack mechanics for **configuration**, not lessons:

| Offline learning | PayFlow merchant app |
| ---------------- | -------------------- |
| Course pack manifest, signed | Merchant config pack: catalogue, prices, QR settings, fee tables — signed |
| SHA-256 per asset | SHA-256 per file |
| Manifest diff on update | Diff on update; only changed price lists download |
| Offline licence expiry | Config expiry: after N days offline, the app requires a check-in before accepting new offline payments |
| Never evict unsynced progress | Never evict unsynced payment intents |

The signature matters even more for money: a tampered price list or QR configuration could redirect payments. The app only accepts packs whose manifest verifies against PayFlow's public key, whichever network or device delivered them.

Offline **payments** themselves are pending intents with limits, decided by the server's ledger when the device reconnects — see [Offline Sync §16](../../08-system-design/offline-sync/README.md#16-fintech-example).

---

## 17. EdTech Example

| EduVerse feature | Design |
| ---------------- | ------ |
| Packs | One per lesson or module; signed manifest with hashes |
| Prefetch | Rolling window of upcoming lessons from the timetable, within budget |
| Downloads | Unmetered by default; resumable; verified; atomic install |
| Updates | Manifest diff; old version stays usable until the new one is installed |
| Storage | Budget + reserve; LRU eviction of completed packs; pinning |
| Licences | Persistent licences with periodic check-in for paid content |
| Offline quizzes | Practice keys in pack; graded tests per [Quiz Engine §17](../quiz-engine/README.md#17-edtech-example) |
| Peer sharing | Packs copied between phones accepted only after signature and hash checks |

**Offline licences.** Paid content downloaded for offline use carries a licence with an expiry. The app renews it when online if the entitlement is still active. If the student stays offline past expiry, protected videos stop playing, but their own notes and progress remain.

<!-- diagram: diagrams/10-offline-licence.mmd -->
```mermaid
flowchart TB
    D["download with<br/>persistent licence"] --> E["licence valid<br/>for 30 days"]
    E --> C{"check-in before<br/>expiry?"}
    C -->|"yes"| R["renew · entitlement<br/>still active"]
    C -->|"no"| X["playback blocked ·<br/>notes still readable"]
```

**Peer sharing.** In a classroom where only the teacher's phone gets Wi-Fi, students can copy packs from it over a local connection. The signed manifest makes this safe: the receiving app verifies the signature and every hash, so a modified or corrupted file is rejected no matter who sent it.

<!-- diagram: diagrams/11-peer-sharing.mmd -->
```mermaid
flowchart TB
    A["classmate's phone<br/>has Motion v4"] --> T["local transfer<br/>no internet"]
    T --> S{"manifest signature<br/>valid?"}
    S -->|"no"| X["reject"]
    S -->|"yes"| H{"each asset hash<br/>matches?"}
    H -->|"yes"| I["install"]
    H -->|"no"| X
```

> **Note:** Peer sharing must respect licences — free school content can be shared freely, while paid content still needs each student's own entitlement and licence.

---

## 18. AI Example

* **On-device model packs.** Small language, speech or translation models can run on recent phones, enabling an offline AI tutor, read-aloud or translation. They are large downloads (hundreds of MB to a few GB, approximate, depending on size and quantisation), so they follow the same rules: optional, Wi-Fi by default, verified by hash, stored outside caches, removable.
* **Capability tiers.** The app checks device RAM and storage before offering an on-device model; lower-end phones keep a smaller model or queue questions for the server tutor when online ([On-Device AI](../../07-ai/on-device-ai/README.md)).
* **Smarter prefetch.** A model can predict which lessons a student will need next (from timetable, pace and quiz results) to fill the weekly window with the most useful content — a direct use of the [Recommendation System](../recommendation-system/README.md).
* **Offline search.** Embedding indexes for pack transcripts ship inside packs, enabling semantic search of lessons without a network.
* **Privacy bonus.** On-device processing means a child's questions and voice can stay on the phone. Make that a design goal where the model is good enough.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Physics Wallah** | If designing offline lectures for students with limited data, you would download upcoming lessons on Wi-Fi within a storage budget and evict completed ones. |
| **Teachmint** | If designing a school app for areas with weekly connectivity, you would package lessons as signed packs that teachers' phones can share with students offline. |
| **Google** | If designing offline content delivery on low-storage Android phones, you would check allocatable space and keep a reserve so downloads never fill the device. |
| **PhonePe** | If designing a merchant app for shops with unreliable networks, you would ship signed configuration packs that verify locally and expire without check-ins. |
| **Paytm** | If designing offline-capable QR configuration, you would reject any configuration whose signature fails, regardless of how it reached the device. |
| **Juspay** | If designing an SDK that updates its assets in the field, you would diff manifests by hash and install verified files atomically. |

---

## 20. Architecture Insight

A Staff Engineer designs offline learning for the **worst connectivity window and the smallest phone**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Download unit | Whole course — simple, huge | Lesson packs — fits budgets |
| Prefetch | User-initiated only — predictable | Automatic window — always ready, needs budget rules |
| Integrity | Trust the transfer — simple | Signed manifest + hashes — safe, enables peer sharing |
| Updates | Full re-download — simple | Manifest diff — cheaper |
| Storage | Cache directory — OS manages | Durable storage + own eviction — reliable |
| Network | Any network — fast | Unmetered by default — respects data costs |

How experienced teams apply this:

* **Make packs the unit**, each with a signed, hashed manifest.
* **Resume with Range and If-Range**, and handle 200 responses correctly.
* **Verify, then rename** — never use unverified bytes.
* **Diff manifests** for updates; keep the old version until the new one is complete.
* **Budget storage with a reserve**, evict completed content, never unsynced work.
* **Respect data costs**: unmetered by default, sizes always visible.

Experienced engineers ask:

> "If the Wi-Fi window ends halfway through, what can the student still do tomorrow, and what happens next Sunday?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's "Download course" button downloads an entire course (about 6 GB for a full-year physics course). Students with 16 GB family phones and one Wi-Fi window a week report that downloads never finish, phones fill up, and parents uninstall the app.

**Should the team:**

* **Option A** — Keep whole-course downloads, but compress videos more aggressively to shrink the course?
* **Option B** — Replace them with a rolling window: automatically download the next lessons from the timetable within a user budget and reserve, evict completed lessons, and let students pin specific lessons?

<!-- diagram: diagrams/13-prefetch-decision.mmd -->
```mermaid
flowchart TB
    Start["16 GB phone · 1.5 GB budget<br/>one Wi-Fi window a week"] --> A
    Start --> B
    subgraph A["Option A — whole course"]
        A1["6 GB course<br/>doesn't fit"] --> A2["download fails ·<br/>phone full"]
    end
    subgraph B["Option B — rolling window"]
        B1["next lessons by<br/>schedule, in budget"] --> B2["evict completed ·<br/>repeat weekly"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A helps a little: halving the bitrate might turn 6 GB into 3 GB, still far beyond a 1.5 GB budget and a 30-minute window, and quality suffers on diagrams and handwriting. Students would still download months of content they won't use for weeks, while this week's lesson waits in the queue behind it.

Option B matches downloads to what students need now. Each window fetches the next few lessons in order, within the budget, with the smallest and most urgent files first. Completed lessons are evicted (with the student's consent setting), so space is recycled week after week. Pinning lets a student keep a lesson for revision. Combined with resumable downloads and manifest diffs, a 30-minute weekly window becomes enough.

Production systems choose **Option B**.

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

* Offline learning gets the right content onto the phone during short windows and keeps it usable for days.
* Packs are described by signed manifests listing each asset's size and SHA-256 hash.
* Downloads are queued, constraint-aware, resumable with Range/If-Range, verified while streaming and installed atomically.
* Manifest diffs by hash update packs in O(a), downloading only what changed.
* Storage planning uses a user budget and an OS reserve; eviction removes completed, least recently used packs, never unsynced work.
* Offline licences expire without check-ins; signed packs make peer sharing safe.
* Downloads live in durable storage (not caches) and respect data costs by default.

**Next chapters:** [Recommendation System](../recommendation-system/README.md) · [Offline Sync](../../08-system-design/offline-sync/README.md) · [Caching](../../08-system-design/caching/README.md)

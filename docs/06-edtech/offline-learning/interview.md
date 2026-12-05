# Offline Learning — Interview Questions

## Beginner

1. What is the difference between caching a lesson and downloading it for offline use?
2. What is a content pack and its manifest?
3. Why should downloaded files be checked with a hash?
4. What does it mean for a download to be resumable?
5. Why should large downloads wait for Wi-Fi by default?

## Intermediate

1. How do HTTP Range and If-Range requests make downloads resumable and safe?
2. How do you install a downloaded file so the app never uses a half-written file?
3. How do you update a pack without re-downloading everything?
4. How would you plan downloads on a phone with little free space?
5. Where should offline content be stored on Android and iOS, and why?

## Senior

1. Design the download manager for a lesson app used by students with weekly connectivity.
2. How do you handle licences for paid content that is downloaded for offline use?
3. How would you let students share lesson packs between phones without internet, safely?
4. What should happen when the phone runs out of space while a student is offline?
5. How do you test an offline-learning app?

## Staff Engineer

1. Design EduVerse's offline content platform for millions of students on low-end phones.
2. How would you decide what to prefetch for each student, and how would you measure success?
3. How do you roll out a new pack format to devices that may stay offline for weeks?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between caching a lesson and downloading it for offline use?

**Answer**

A cache is a temporary copy kept to make things faster; the operating system or the app may delete it at any time, and the app simply fetches it again. A download is content the student deliberately keeps to use without a network, so it must not disappear unexpectedly. Downloads go in durable app storage, are managed by the app's own rules, and are deleted only with the student's consent or by a clear policy.

---

### Q2. What is a content pack and its manifest?

**Answer**

A pack is the unit the app downloads — usually one lesson or module — containing videos, notes, quizzes and images. The manifest is a small file listing every asset in the pack with its path, size and hash, plus the pack version. The server signs the manifest, so the app can check it is genuine. The app uses the manifest to know what to download, verify and update.

---

### Q3. Why should downloaded files be checked with a hash?

**Answer**

Downloads can be cut off, corrupted by bad storage or networks, or tampered with. A hash such as SHA-256 is a fingerprint of the file's bytes; if any byte differs, the hash changes completely. By comparing the downloaded file's hash with the one in the signed manifest, the app knows the file is complete and correct before a student ever opens it.

---

### Q4. What does it mean for a download to be resumable?

**Answer**

A resumable download can continue from where it stopped instead of starting over. The app keeps the partially downloaded file and, when the network returns, asks the server for only the remaining bytes. On slow or interrupted connections, this saves time and data and lets big files finish across several short connectivity windows.

---

### Q5. Why should large downloads wait for Wi-Fi by default?

**Answer**

Mobile data can be expensive and limited, especially for students on prepaid plans. A large lesson pack downloaded over mobile data could use up a family's monthly allowance without warning. Waiting for unmetered networks by default protects users, while an explicit "use mobile data" option lets them decide when the lesson is urgent.

---

## Intermediate

### Q1. How do HTTP Range and If-Range requests make downloads resumable and safe?

**Answer**

`Range: bytes=N-` asks the server for the file from byte N onwards; a server that supports it replies 206 Partial Content with only those bytes, which the app appends. `If-Range` carries the ETag of the version the app started downloading: if the file has changed on the server, the server ignores the range and sends the full new file with 200, so the app never stitches two versions together. The app must check the status: on 200 it discards the partial file and starts again. Resuming costs O(remaining bytes) instead of O(file size).

---

### Q2. How do you install a downloaded file so the app never uses a half-written file?

**Answer**

Download to a temporary name like `motion.mp4.part`, computing SHA-256 as bytes stream in. When the download finishes, flush the file to disk and compare the hash with the manifest. Only if it matches, rename the temporary file to its final name — a rename within the same filesystem is atomic — and then mark it installed in the local database. If the app is killed at any point, the final file either doesn't exist or is complete.

---

### Q3. How do you update a pack without re-downloading everything?

**Answer**

Fetch the new signed manifest and compare it with the installed one. Build a hash map of installed assets by path (O(a)), then for each new asset: same hash → keep; different or missing → download; installed assets absent from the new manifest → delete after the update completes. Keep the old version usable until all new files are verified and installed. In the chapter's example, this downloads 250 MB of a 374 MB pack.

---

### Q4. How would you plan downloads on a phone with little free space?

**Answer**

Compute the space the app may use as the minimum of the user's budget and free space minus a reserve for the phone (for example 1 GB). Subtract what's already installed. Walk upcoming lessons in course order and queue each one that fits; stop at the first that doesn't so the course has no gaps, and tell the student what's blocked and why. Free space by evicting completed, least recently used packs according to the user's setting, never unsynced progress or pinned lessons. On Android, `StorageManager.getAllocatableBytes` gives a better free-space figure than raw disk space.

---

### Q5. Where should offline content be stored on Android and iOS, and why?

**Answer**

On Android, in app-specific storage: `filesDir`, or `getExternalFilesDir` for large media (which can live on an SD card), not `cacheDir`, which the system can clear. On iOS, in Application Support (or Documents if users should see files), not Caches, and with `isExcludedFromBackup` set so re-downloadable content doesn't fill iCloud backups. These locations persist until the app deletes them or is uninstalled, which matches the promise of "available offline".

---

## Senior

### Q1. Design the download manager for a lesson app used by students with weekly connectivity.

**Answer**

A persistent queue in the local database with per-pack priority (this week's lessons, small urgent files like quizzes first). Execution through WorkManager (unique work, unmetered and storage-not-low constraints, backoff) on Android and a background `URLSession` on iOS. Each asset downloads resumably with Range/If-Range, hashes while writing, and installs atomically. A planner fills the queue from the timetable within budget and reserve. Updates use manifest diffs. The UI shows queued, waiting for Wi-Fi, downloading, verifying, installed and failed with sizes. Telemetry (sent when online): bytes per window, completion rate per window, verification failures, time to first playable lesson.

---

### Q2. How do you handle licences for paid content that is downloaded for offline use?

**Answer**

Protected media uses DRM with persistent offline licences (Widevine on Android, FairPlay on iOS) that carry an expiry. The licence server issues them only to entitled users and renews them on check-in. If the device stays offline past expiry, protected playback stops with a clear message, while the student's own notes and progress remain. Refunds and expired subscriptions stop renewals. The expiry period balances student convenience against business risk — for example several weeks for students with rare connectivity. Free school content needs no licence and can be shared freely.

---

### Q3. How would you let students share lesson packs between phones without internet, safely?

**Answer**

Use a local transfer (for example a peer-to-peer Wi-Fi or Bluetooth connection through platform APIs) to copy the pack's manifest and assets. Safety comes from verification, not from trusting the sender: the receiving app checks the manifest's signature with the server's public key embedded in the app, then checks every asset's hash before installing. Anything that fails is rejected. Licensed content still requires each student's own licence. The app also checks the pack version, so an outdated pack can be updated when the student next connects.

---

### Q4. What should happen when the phone runs out of space while a student is offline?

**Answer**

Pause downloads first; they're never worth filling the phone. Protect unsynced work absolutely: progress, quiz answers and notes are tiny but irreplaceable. Then follow the user's eviction setting: suggest or automatically remove completed lessons, least recently used first, never pinned ones, and show how much each frees. Keep the OS reserve so the phone remains usable for the family. If nothing can be evicted, explain clearly what's blocked ("Free up 300 MB to download next week's lesson"). Record these events for telemetry when online.

---

### Q5. How do you test an offline-learning app?

**Answer**

Combine automated and field-like tests. Unit-test the manifest diff, planner and eviction policy with fixtures. Integration-test the downloader against a test server that can drop connections, ignore Range (send 200), change files mid-download (to test If-Range) and corrupt bytes (to test hash verification). Test app kills during download and during rename. Run on real low-end devices with nearly full storage and slow throttled networks, and test SD card removal on Android. Test long offline periods: licence expiry and resuming a queue after weeks. Track field metrics after release, segmented by device class and network.

---

## Staff Engineer

### Q1. Design EduVerse's offline content platform for millions of students on low-end phones.

**Answer**

**Packaging:** a build pipeline that turns published lesson versions into packs with signed manifests (hashes, sizes, min app version), multiple video renditions per pack, and pack transcripts and indexes.

**Delivery:** packs on a CDN with Range support and strong ETags; manifests small and frequently checked.

**Client:** persistent queue; constraint-aware native executors; resumable, verified, atomic installs; manifest diffs; budget and reserve planner; LRU eviction with pinning; DRM licences with check-in; peer sharing with signature checks.

**Personalisation:** prefetch lists from the timetable and recommendation system.

**SLOs and signals:** share of scheduled lessons available offline before their class, bytes per window, download completion rate, verification failures, eviction counts, licence expiries.

**Privacy and cost:** unmetered by default, visible sizes, no tracking beyond what's needed.

**Rollout:** new pack format behind flags with backward-compatible manifests, staged per region.

---

### Q2. How would you decide what to prefetch for each student, and how would you measure success?

**Answer**

Start with deterministic signals: the timetable and course order give the next lessons; teacher assignments add specific packs. Add learning signals: lessons the student is likely to revisit (low quiz scores) and recommended remediation. Rank candidates by expected usefulness per megabyte, fill the budget in priority order, smallest urgent files first, respecting the "no gaps" course-order rule. Measure: offline availability rate (was the lesson on the device when the student opened it?), wasted bytes (downloaded but never opened before eviction), data used per window, and student outcomes such as completion. A/B test prefetch policies on these metrics, segmented by connectivity pattern.

---

### Q3. How do you roll out a new pack format to devices that may stay offline for weeks?

**Answer**

Keep compatibility in both directions for a long window. Version the manifest schema; new fields are optional, and old apps ignore what they don't understand. Each pack declares a `minAppVersion`; the server keeps producing packs in the old format for older apps until their share falls below a threshold. New apps must still read old-format installed packs, because a device may have content from months ago. Migrate installed packs lazily on next update rather than all at once. Roll out the new format by region and device class, monitoring verification failures, install errors and offline availability, with the ability to stop generating new-format packs instantly.

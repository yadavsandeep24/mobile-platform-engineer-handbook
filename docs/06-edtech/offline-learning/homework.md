# Offline Learning — Homework

## Exercise 1

Installed manifest v7: `a.mp4` (200 MB, h1), `b.pdf` (5 MB, h2), `c.json` (1 MB, h3). New manifest v8: `a.mp4` (200 MB, h1), `b.pdf` (6 MB, h9), `d.mp4` (150 MB, h4). What does the app keep, download and delete? How many MB does it download, compared with the full pack?

## Exercise 2

A 240 MiB file has 96 MiB downloaded when the connection drops. (a) What `Range` header resumes it? (b) The server replies `200 OK`. What must the app do, and why? (c) What header prevents stitching together two versions of a changed file?

## Exercise 3

Free space is 2,400 MB, the reserve is 800 MB, and the user's budget is 2,000 MB. 450 MB of lessons are already installed. Upcoming lessons in order: 300, 500, 350, 400, 200 MB. Which are downloaded with the "stop at the first that doesn't fit" rule? Which would be downloaded if skipping were allowed?

## Exercise 4

Packs installed, with last-opened day and status: P1 (day 3, completed, 400 MB), P2 (day 9, in progress, 300 MB), P3 (day 1, completed, pinned, 500 MB), P4 (day 5, completed, 250 MB). The app needs 600 MB. Which packs does LRU eviction of completed, unpinned packs remove, in what order?

## Exercise 5

A team proposes storing downloaded lessons in the cache directory "because the OS will manage space for us". List three problems this causes for students and propose the alternative.

---

# Model Homework Answers

### Exercise 1

* Keep: `a.mp4` (same hash).
* Download: `b.pdf` (hash changed, 6 MB), `d.mp4` (new, 150 MB).
* Delete after install: `c.json`.

Download = 6 + 150 = **156 MB**. Full v8 pack = 200 + 6 + 150 = **356 MB**, so the diff saves 200 MB.

---

### Exercise 2

* (a) 96 MiB = 96 × 1,048,576 = 100,663,296 bytes → `Range: bytes=100663296-`.
* (b) `200 OK` means the server is sending the **whole** file, not the remainder. The app must discard the partial file and write the response from byte 0; appending it would produce a corrupt 336 MiB file that fails verification.
* (c) `If-Range: "<etag of the version being downloaded>"`. If the file changed, the server sends the full new version with 200 instead of a range of the new file.

---

### Exercise 3

Cap = min(2,000, 2,400 − 800 = 1,600) = 1,600 MB. Available = 1,600 − 450 = **1,150 MB**.

* Stop rule: 300 (850 left) → 500 (350 left) → 350 fits exactly (0 left) → 400 doesn't fit → stop. Downloaded: **300, 500, 350**.
* With skipping allowed: same first three; nothing left for 400 or 200. The result is the same here, but with, say, 100 MB more budget, skipping would take the 200 MB lesson and leave a gap at the 400 MB one.

---

### Exercise 4

Candidates (completed, not pinned): P1 (day 3), P4 (day 5). P2 is in progress, P3 is pinned.

LRU order: P1 (oldest, 400 MB) → 400 freed, still need 200 → P4 (250 MB) → 650 freed. **Remove P1, then P4.**

---

### Exercise 5

Problems:

* The OS may delete cached files when storage is low — often exactly when the student is offline and needs them.
* The app can't promise "available offline", and students lose lessons without warning or consent.
* On iOS, cache contents aren't backed up but can be purged at any time; on Android, the cache quota is meant for small, re-creatable data, not gigabytes of video.

Alternative: store downloads in durable app storage (Android `filesDir` or `getExternalFilesDir`; iOS Application Support with `isExcludedFromBackup`), with the app's own budget, reserve and LRU eviction that respects pinning and asks or follows the user's setting.

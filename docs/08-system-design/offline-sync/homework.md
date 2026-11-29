# Offline Sync — Homework

## Exercise 1

A note at base version 3 is `{title: "Algebra", tags: "math", body: "x + y"}`. Device A changes it to `{title: "Algebra I", tags: "math", body: "x + y"}`; device B changes it to `{title: "Algebra", tags: "math,exam", body: "x + 2y"}`. Perform a three-way merge. Then repeat with device B changing the title to "Algebra Basics" as well. What conflicts arise?

## Exercise 2

A client's cursor is 120. It requests changes, receives changes 121–170 with next cursor 170, applies changes 121–150, and then the app is killed. What happens on the next sync if (a) the cursor was saved before applying, or (b) after applying all changes in one transaction?

## Exercise 3

Two devices track "lessons completed" with a G-counter. Phone: `{phone: 4, tablet: 2}`. Tablet: `{phone: 3, tablet: 5}`. What is each device's state after they merge with each other? What is the total? Why is "take the larger total" wrong?

## Exercise 4

A phone deletes note N while offline. A tablet, also offline, edits note N's title. Both sync. Describe what happens (a) without tombstones, and (b) with tombstones and a "delete wins" rule. Propose a friendlier rule.

## Exercise 5

A user's phone clock is 10 minutes fast. Using last-writer-wins with device timestamps, the phone edits a setting at real time 09:00 and the tablet edits it at real time 09:05. Which edit wins, and why is that wrong? Propose two fixes.

---

# Model Homework Answers

### Exercise 1

| Field | Base | A | B | Result |
| ----- | ---- | - | - | ------ |
| title | Algebra | Algebra I | Algebra | **Algebra I** (only A changed) |
| tags | math | math | math,exam | **math,exam** (only B changed) |
| body | x + y | x + y | x + 2y | **x + 2y** (only B changed) |

Merged: `{title: "Algebra I", tags: "math,exam", body: "x + 2y"}` — no conflicts.

With B's title "Algebra Basics": both changed `title` differently from the base → **conflict on title** (Algebra I vs Algebra Basics). Tags and body still merge automatically. The app applies its rule (for example, keep the server's first-received value and offer the other to the user).

---

### Exercise 2

(a) **Cursor saved first (170):** changes 151–170 were never applied, but the client thinks it has them. They're skipped forever — **data loss**.

(b) **Saved after applying, in one transaction:** the kill rolls back the partial application (or, if applied without a transaction, the cursor is still 120). The next sync requests from 120 again and re-applies 121–170. Because application is idempotent (upsert by ID and version), the result is correct.

---

### Exercise 3

Merge = max per slot:

* Phone after merging tablet's state: `{phone: max(4, 3) = 4, tablet: max(2, 5) = 5}`
* Tablet after merging phone's state: `{phone: 4, tablet: 5}`

Both converge to **total 9**.

"Take the larger total" would compare 6 (phone) with 8 (tablet) and keep 8 — losing the phone's latest completions (its own slot went from 3 to 4 since the tablet last saw it). Per-replica slots preserve every device's contribution exactly once.

---

### Exercise 4

(a) **Without tombstones:** the phone's delete leaves nothing to sync. The tablet pushes its edit; the note still exists on the server and comes back to the phone on the next pull — the delete is silently undone.

(b) **With tombstones, delete wins:** the tombstone syncs, the server marks N deleted, and the tablet's edit is discarded — the title change is lost.

Friendlier: "edit after delete restores", or keep the delete but move the note to a recoverable "Recently deleted" area with the tablet's edit applied, and tell the user that a note they edited elsewhere was deleted, with an undo option.

---

### Exercise 5

Phone stamp: 09:00 + 10 min = **09:10**. Tablet stamp: **09:05**. LWW keeps the **phone's** edit, even though the tablet edited 5 minutes later in real time — the user's most recent choice is lost.

Fixes:

1. Order by **server receipt** (or a server-assigned version) instead of device time.
2. Use **hybrid logical clocks** or per-record version numbers so ordering doesn't depend on wall-clock accuracy.
3. (Also) For settings, use three-way merge against the base version so concurrent edits to different settings don't conflict at all.

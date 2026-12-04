# Android — Homework

## Exercise 1

Compute the frame budget at 60 Hz, 90 Hz and 120 Hz. A main-thread message blocks for 70 ms. At each refresh rate, how many vsync deadlines pass while it runs (at least)? Why does a higher refresh rate make the same bug look worse?

## Exercise 2

Fill in the table: for each event, does the data survive?

| Data | Rotation | Process death in background | User swipes app from Recents |
| ---- | -------- | --------------------------- | ---------------------------- |
| `var answers` field in the Activity | | | |
| `answers` in the ViewModel | | | |
| `index` in `SavedStateHandle` | | | |
| Answers in Room | | | |

## Exercise 3

Using the `MiniLooper` from the [Kotlin example](./README.md#10-kotlin-example), predict the output for this schedule, where every message costs 5 ms except `readPrefsFromDisk`, which costs 30 ms:

```kotlin
looper.postDelayed("frame#1", 0)
looper.postDelayed("readPrefsFromDisk", 2)
looper.postDelayed("frame#2", 16)
looper.postDelayed("frame#3", 33)
looper.postDelayed("frame#4", 50)
```

Which frames are late, and by how much?

## Exercise 4

A teammate proposes saving the full list of 40 quiz answers, each with up to 2 KB of free text, in `onSaveInstanceState`. Estimate the size, explain the risks, and propose a better design.

## Exercise 5

Choose an Android mechanism for each EduVerse task and justify it: (a) fetching the leaderboard for the open screen; (b) uploading a recorded oral-exam answer of 20 MB; (c) refreshing the course catalogue once a day; (d) downloading a lesson the student tapped "Download" on; (e) rescheduling local reminders after the phone reboots.

---

# Model Homework Answers

### Exercise 1

| Refresh rate | Frame budget | Deadlines passed in 70 ms |
| ------------ | -----------: | ------------------------: |
| 60 Hz | 1000 / 60 ≈ 16.67 ms | 4 (70 / 16.67 ≈ 4.2) |
| 90 Hz | 1000 / 90 ≈ 11.11 ms | 6 (70 / 11.11 ≈ 6.3) |
| 120 Hz | 1000 / 120 ≈ 8.33 ms | 8 (70 / 8.33 ≈ 8.4) |

The block is the same 70 ms, but a higher refresh rate has more frames inside it, so more frames are missed and the stutter stands out against otherwise very smooth motion. Depending on where the block starts relative to vsync, one more deadline may pass.

---

### Exercise 2

| Data | Rotation | Process death | Swipe-away |
| ---- | :------: | :-----------: | :--------: |
| Activity field | No | No | No |
| ViewModel | **Yes** | No | No |
| `SavedStateHandle` | Yes | **Yes** | No |
| Room | Yes | Yes | **Yes** |

Swipe-away tells the system the user deliberately closed the task, so the saved-state Bundle is discarded as well; only disk remains.

---

### Exercise 3

```
t=0ms run frame#1 (due 0ms, late 0ms)
t=5ms run readPrefsFromDisk (due 2ms, late 3ms)
t=35ms run frame#2 (due 16ms, late 19ms)
t=40ms run frame#3 (due 33ms, late 7ms)
t=50ms run frame#4 (due 50ms, late 0ms)
```

`frame#2` is 19 ms late (more than a whole frame) and `frame#3` is 7 ms late. By `frame#4` the queue has caught up. One 30 ms disk read cost a visible stutter. Moving it to `Dispatchers.IO` keeps every frame on time.

---

### Exercise 4

40 × 2 KB ≈ **80 KB** of text, plus Bundle and Parcel overhead. Risks:

* The Bundle travels through Binder, whose ~1 MB buffer is shared by all the process's in-flight transactions. Combined with other screens' state it can throw `TransactionTooLargeException`, crashing the app as it goes to the background.
* Saved state is discarded on swipe-away and reboot, so answers can still be lost.
* Serialization runs on the main thread around `onStop`.

Better: write each answer to Room when chosen (off the main thread) with an outbox row for sync, and keep only `quizId` and `index` in `SavedStateHandle`.

---

### Exercise 5

| Task | Mechanism | Why |
| ---- | --------- | --- |
| (a) Leaderboard | Coroutine in `viewModelScope` | Only useful while the screen is open; cancelled on exit |
| (b) 20 MB oral answer | WorkManager with network constraint (long-running worker with a notification if large) | Must complete even if the app closes; retried with backoff |
| (c) Daily catalogue | Periodic WorkManager, unmetered network and charging constraints | Deferrable; the system batches it to save battery |
| (d) Tapped download | Long-running WorkManager worker with `setForeground`, or a `dataSync` foreground service | User-visible, must start now, needs a notification |
| (e) Reboot reminders | `BroadcastReceiver` for `BOOT_COMPLETED` that enqueues WorkManager to reschedule | Receivers must finish quickly; WorkManager does the work |

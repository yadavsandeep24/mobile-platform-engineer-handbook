# iOS — Homework

## Exercise 1

A student's 12-megapixel photo is 4032 × 3024 pixels. EduVerse shows it in a 390 × 293 point thumbnail on a 3× screen. How much memory does the decoded image take at full size (4 bytes per pixel), and at display size? What should the app do, and why does this matter for jetsam?

## Exercise 2

Which of these leak the `QuizViewModel` after the quiz screen closes? Explain each.

```swift
// (a)
timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { _ in self.tick() }
// (b)
player.delegate = self          // declared as: weak var delegate: PlayerDelegate?
// (c)
loadTask = Task { await self.loadQuestions() }   // finishes after about 1 second
// (d)
cancellable = $answers.sink { self.save($0) }    // cancellable is a property of self
```

## Exercise 3

Priya reads a lesson, pulls down Control Center, closes it, presses Home, waits two minutes, then plays a game until jetsam terminates EduVerse. List the app states in order, and say which `scenePhase` values SwiftUI reports. When is the last moment EduVerse can save state?

## Exercise 4

Choose an iOS mechanism for each: (a) uploading a 15 MB recorded oral exam right after the student submits it; (b) refreshing the leaderboard every morning; (c) compacting the local database weekly; (d) continuing an audio lesson with the screen locked; (e) finishing a 2 KB "quiz submitted" request when the student presses Home.

## Exercise 5

Trace the reference counts. A `Course` object is created and assigned to `let a`. Then `let b = a`. Then a `weak var w = a` is created. Then `b` goes out of scope. Then a closure stored in a global array captures `a` strongly. Then `a` goes out of scope. Then the global array is emptied. Give the strong count after each step, and say when `deinit` runs and what `w` is at the end.

---

# Model Homework Answers

### Exercise 1

* Full size: 4032 × 3024 × 4 ≈ **48.8 MB** (about 46.5 MiB).
* Display size: 390 × 3 = 1170 and 293 × 3 = 879 pixels → 1170 × 879 × 4 ≈ **4.1 MB**.

That's about 12 times less. The app should downsample while decoding (for example with ImageIO's thumbnail options, or `UIImage.preparingThumbnail(of:)`), so the full bitmap is never created. Decoded pixels are dirty memory, so they count fully toward the footprint. A screen of 20 full-size thumbnails would need nearly 1 GB, enough for a foreground termination on many devices, and a large suspended footprint makes background termination more likely.

---

### Exercise 2

| Case | Leaks? | Why |
| ---- | ------ | --- |
| (a) Repeating timer capturing `self` | **Yes** | The run loop keeps the repeating timer alive, and the timer's closure keeps `self` alive. Capture `[weak self]` and `invalidate()` the timer when the screen goes away. |
| (b) Weak delegate | No | `weak` doesn't increase the count. |
| (c) Short `Task` capturing `self` | No lasting leak | The task holds `self` until it finishes (about 1 s), then releases it. It delays `deinit` but doesn't leak. A task that never ends (an infinite `for await` loop) would leak, so cancel long tasks in cleanup. |
| (d) Combine sink stored on `self` | **Yes** | `self` → `cancellable` → closure → `self`. Use `[weak self]`. |

---

### Exercise 3

| Event | App state | `scenePhase` |
| ----- | --------- | ------------ |
| Reading | Active | `.active` |
| Control Center open | Inactive | `.inactive` |
| Control Center closed | Active | `.active` |
| Home pressed | Inactive → Background | `.inactive` → `.background` |
| A few seconds later | Suspended | (no change reported) |
| Jetsam | Not running | (no callback) |

The last reliable moment to save is the transition to `.background` (plus any time obtained with `beginBackgroundTask`). Suspension and termination run no code.

---

### Exercise 4

| Task | Mechanism | Why |
| ---- | --------- | --- |
| (a) 15 MB oral exam upload | Background `URLSession` upload task from a file | Survives suspension and termination |
| (b) Morning leaderboard | `BGAppRefreshTask` + refresh on foreground | System-scheduled; not guaranteed, so foreground is the backup |
| (c) Weekly database compaction | `BGProcessingTask` with `requiresExternalPower` | Heavy, deferrable |
| (d) Audio with screen locked | `audio` background mode + `AVAudioSession` | Continuous playback is a declared activity |
| (e) 2 KB submit request | `beginBackgroundTask` around the request | Seconds of finishing work |

---

### Exercise 5

| Step | Strong count | Notes |
| ---- | -----------: | ----- |
| `let a = Course()` | 1 | |
| `let b = a` | 2 | |
| `weak var w = a` | 2 | Weak references don't count |
| `b` out of scope | 1 | |
| Closure in global array captures `a` | 2 | |
| `a` out of scope | 1 | The closure still owns it |
| Array emptied | 0 | `deinit` runs now |

At the end, `w` is `nil`: weak references are zeroed when the object is freed.

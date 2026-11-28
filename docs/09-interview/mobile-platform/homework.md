# Mobile Platform Interviews — Homework

## Exercise 1

Write a five-layer answer (what, how it works inside, how it fails, how you detect it, how you fix and prevent it) to: *"What is an ANR?"* Keep each layer to two or three sentences.

## Exercise 2

For each event, say whether each state holder survives it: `ViewModel` field, `SavedStateHandle` value, Room database row.

1. The user rotates the phone.
2. The system kills the app while it's in the background.
3. The user swipes the app away from recents.
4. The user force-stops the app from settings.

## Exercise 3

Find the problems in this Android code and rewrite it.

```kotlin
object PaymentEvents {
    val listeners = mutableListOf<(String) -> Unit>()
}

class CheckoutActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        PaymentEvents.listeners += { status -> findViewById<TextView>(R.id.status).text = status }
        val receipt = File(filesDir, "last_receipt.json").readText()
        showReceipt(receipt)
    }
}
```

## Exercise 4

Estimate the memory needed to hold 20 decoded thumbnails of 400 × 400 pixels in ARGB_8888, and 20 full-resolution 4000 × 3000 photos. What does this tell you about image loading in an EduVerse photo-submission screen?

## Exercise 5

Pick a concept you know on your main platform — for example, lifecycle-aware cancellation — and write a one-paragraph mapping to the other three platforms (Android, iOS, Flutter, React Native), flagging any detail you'd need to verify.

---

# Model Homework Answers

### Exercise 1

* **What it is.** An ANR ("Application Not Responding") is Android's response when an app's main thread is blocked too long — for example, an input event not handled within about 5 seconds.
* **How it works inside.** The system dispatches input and lifecycle events to the main thread and tracks how long each takes. If the deadline passes, it records the main thread's stack and shows a dialog offering to close the app.
* **How it fails.** The UI freezes; the user sees the dialog and often kills the app. ANR rate is a core Android vitals metric, and a high rate can affect Play Store visibility.
* **How you detect it.** StrictMode in debug builds flags disk and network access on the main thread; Android vitals and crash reporting tools collect ANR traces in production; traces show what the main thread was waiting on.
* **How you fix and prevent it.** Move I/O and heavy work to coroutines on background dispatchers or WorkManager, remove lock contention with background threads, keep `onCreate` and receivers light, and track ANR rate per release with a rollout gate.

---

### Exercise 2

| Event | `ViewModel` field | `SavedStateHandle` | Room row |
| ----- | :---------------: | :----------------: | :------: |
| Rotation | ✓ | ✓ | ✓ |
| Killed in background | ✗ | ✓ | ✓ |
| Swiped from recents | ✗ | ✗ (usually) | ✓ |
| Force-stopped | ✗ | ✗ | ✓ |

Swiping from recents typically clears the task, and with it the saved state; behaviour can vary slightly by manufacturer, so treat saved state as a convenience for background kills and the database as the source of truth.

---

### Exercise 3

Problems:

1. **Leak.** The lambda captures the Activity (via `findViewById`) and is stored in a global `object`. It's never removed, so every `CheckoutActivity` ever created stays reachable — and the list grows on every rotation.
2. **Updating a destroyed view.** Events delivered after the Activity is destroyed touch a dead view hierarchy.
3. **Main-thread disk I/O.** `readText()` in `onCreate` blocks the main thread and delays the first frame; StrictMode would flag it.
4. **Unhandled missing file.** `readText()` throws if the file doesn't exist.

Rewrite, using a lifecycle-aware flow and a ViewModel:

```kotlin
object PaymentEvents {
    private val _status = MutableSharedFlow<String>(extraBufferCapacity = 16)
    val status: SharedFlow<String> = _status
    fun publish(status: String) { _status.tryEmit(status) }
}

class CheckoutViewModel(private val receipts: ReceiptRepository) : ViewModel() {
    val receipt: StateFlow<String?> = flow { emit(receipts.lastReceiptOrNull()) } // suspend, on Dispatchers.IO inside
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)
}

class CheckoutActivity : AppCompatActivity() {
    private val viewModel: CheckoutViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val statusView = findViewById<TextView>(R.id.status)
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                launch { PaymentEvents.status.collect { statusView.text = it } }
                launch { viewModel.receipt.collect { it?.let(::showReceipt) } }
            }
        }
    }
}
```

`repeatOnLifecycle` starts collecting when the Activity is started and cancels when it's stopped, so nothing outlives the screen. The repository's `lastReceiptOrNull()` reads the file with `withContext(Dispatchers.IO)` and returns `null` if it's missing. (The ViewModel needs a factory or Hilt to receive the repository.)

---

### Exercise 4

ARGB_8888 uses 4 bytes per pixel.

* Thumbnail: 400 × 400 × 4 = 640,000 bytes ≈ 0.64 MB. Twenty: **≈ 12.8 MB**.
* Photo: 4000 × 3000 × 4 = 48,000,000 bytes = 48 MB. Twenty: **≈ 960 MB** — more than many apps can use at all.

Lesson: never decode full-resolution photos for display. Decode at the displayed size (image loaders do this when given the target view size, or with `inSampleSize` / downsampling APIs), keep a bounded memory cache, and upload the original file from disk as a stream rather than holding it decoded in memory.

---

### Exercise 5

Model mapping for **lifecycle-aware cancellation**:

> On **Android**, work started in `viewModelScope` is cancelled in `onCleared()`, and `repeatOnLifecycle(STARTED)` stops UI collection when the screen goes to the background. On **iOS**, a SwiftUI `.task` modifier is cancelled when the view disappears, and stored `Task` handles should be cancelled in `deinit` or `onDisappear`; cancellation is cooperative, so the work must check `Task.isCancelled` or call cancellable APIs. In **Flutter**, `State.dispose` and `ChangeNotifier.dispose` are where timers, stream subscriptions and controllers are cancelled; `Future`s can't be cancelled, so results are ignored with a flag or counter. In **React Native**, the function returned from `useEffect` runs on unmount or dependency change, where you clear timers, remove listeners and abort fetches with `AbortController`. *To verify:* the exact point a SwiftUI `.task` is cancelled in navigation stacks, and how `AbortController` behaves with the specific networking library in use.

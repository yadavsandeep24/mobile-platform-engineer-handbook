# SDK Design Interviews — Homework

## Exercise 1

Write the integration snippet (the first ten lines a developer writes) for an EduVerse lesson player SDK on Android or iOS, then list the public types your snippet requires.

## Exercise 2

Review this SDK API and list at least five problems:

```kotlin
object PayFlow {
    var activity: Activity? = null
    var listener: ((String, Double, Boolean) -> Unit)? = null

    fun init(activity: Activity, secretKey: String) {
        this.activity = activity
        val config = File(activity.filesDir, "payflow.json").readText()
        // …
    }

    fun pay(amount: Double, callback: (Boolean) -> Unit) { /* calls back on a network thread */ }
}

data class PayFlowOptions(val timeoutMs: Int, val retries: Int)
```

## Exercise 3

For each change to a published Kotlin SDK, say whether it is source-compatible, binary-compatible, and which semantic version part it needs:

1. Adding a new public function `PayFlow.prefetch()`.
2. Adding a `currency: String = "INR"` parameter to `CheckoutRequest`'s constructor.
3. Adding a `Refunded` subtype to the public sealed interface `CheckoutResult`.
4. Fixing a bug where `Failed.message` was sometimes empty.

## Exercise 4

Design the error model for an analytics SDK: which situations are exceptions, which are logged, and which are silently handled? Justify each.

## Exercise 5

Write a one-page "contract" section for a feature-flag SDK's documentation, covering threading, initialization, caching, defaults when offline and data collection.

---

# Model Homework Answers

### Exercise 1

```kotlin
// Application.onCreate — stores config only, no I/O.
EduVerseLessons.initialize(this, LessonsConfig.Builder(partnerKey = "pk_school_…").build())

// Lesson screen (Compose).
@Composable
fun LessonScreen(lessonId: String, sessionToken: String) {
    LessonPlayer(
        lessonId = lessonId,
        sessionToken = sessionToken,               // short-lived token from the school's server
        theme = LessonTheme.fromMaterialTheme(),
        onEvent = { event -> analytics.log(event) }, // typed events to the host's analytics
    )
}
```

Public types required: `EduVerseLessons`, `LessonsConfig` (+ `Builder`), `LessonPlayer` (a composable), `LessonTheme`, and a sealed `LessonEvent` hierarchy (`Started`, `Completed`, `Failed`). Everything else — player internals, downloads, networking — stays internal.

---

### Exercise 2

1. **Leaks the Activity:** a singleton holds `activity` forever.
2. **Secret key in the app:** `secretKey` must never ship in client code; use a publishable key.
3. **Disk I/O on the main thread in `init`:** `readText()` slows host startup and can throw.
4. **Money as `Double`:** use integer minor units, or better, pass an order ID created server-side.
5. **Callback on a network thread:** integrators updating UI will crash; deliver on the main thread.
6. **`Boolean` result:** can't express pending, cancelled or the reason for failure; use a sealed result type.
7. **Mutable global listener with positional `(String, Double, Boolean)`:** unclear meaning, lost on process death, leaks captured objects.
8. **Public `data class` options:** adding an option later breaks binary compatibility; use a builder.
9. **Everything public and mutable** (`var activity`, `var listener`): integrators can change SDK state directly, and the team can never change it.

---

### Exercise 3

| Change | Source | Binary | Version |
| ------ | :----: | :----: | ------- |
| 1. New public function | ✓ | ✓ | MINOR |
| 2. New defaulted constructor parameter | ✓ (Kotlin callers) | ✗ (the constructor's signature changes) | MAJOR — or keep the old constructor as a secondary constructor, which makes it MINOR |
| 3. New sealed subtype | ✗ (exhaustive `when` stops compiling) | Can fail at runtime for compiled `when` without `else` | MAJOR, unless the docs always required an `else` branch |
| 4. Bug fix, same API | ✓ | ✓ | PATCH |

---

### Exercise 4

| Situation | Handling | Why |
| --------- | -------- | ---- |
| `track` called before `initialize` | Throw in debug builds; log and drop (or buffer) in release | Fail fast during integration, but never crash a production app over analytics |
| Invalid event name or property type | Log a warning; drop the property | A typo shouldn't crash the host |
| Network failure while sending | Silent: keep events queued, retry with backoff | Expected on mobile; not the integrator's problem |
| Disk full | Silent: drop the oldest events, record a counter | Analytics must never threaten the host's stability |
| Invalid API key | Log an error once, stop sending | Actionable for the developer, harmless to users |

The principle: analytics is never worth crashing the host app. Exceptions are only for misuse caught in debug builds.

---

### Exercise 5

> **Contract**
>
> * **Threading.** All methods are safe to call from any thread. Listener callbacks are delivered on the main thread.
> * **Initialization.** `Flags.initialize(context, config)` stores configuration and loads cached flags from disk on a background thread. It performs no network request and returns immediately.
> * **Reading flags.** `Flags.isEnabled(key, default)` never blocks and never throws. Before cached values load, and for unknown keys, it returns the `default` you pass.
> * **Caching.** The last successful flag set is cached on disk and used on the next launch, so flags are stable across cold starts. Updates are fetched at most every 15 minutes while the app is in the foreground.
> * **Offline.** With no network and no cache, every flag returns its `default`. Choose defaults that are safe — usually "feature off".
> * **Consistency.** Values don't change during a session unless you call `Flags.refreshAndApply()`, so a screen doesn't change behaviour while the user is on it.
> * **Data collection.** The SDK sends the app version, SDK version, OS version and an anonymous installation ID to evaluate targeting rules. It collects no personal data unless you pass attributes to `Flags.setUserAttributes`.

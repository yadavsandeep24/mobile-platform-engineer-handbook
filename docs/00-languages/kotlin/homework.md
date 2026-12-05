# Kotlin — Homework

## Exercise 1

Predict each line of output, then explain each one.

```kotlin
data class Course(val id: String, val tags: List<String>)

fun describe(x: Any?): String = when (x) {
    null -> "nothing"
    is String -> "text of ${x.length}"
    is Course -> "course ${x.id}"
    else -> "other"
}

fun main() {
    val a = Course("k1", listOf("kotlin"))
    val b = a.copy()
    val c: String? = null
    println(a == b)
    println(a === b)
    println(a.tags === b.tags)
    println(c?.length ?: -1)
    println(describe(c))
    println(describe("UPI"))
    println(describe(b))
}
```

## Exercise 2

PayFlow's status poller should stop when its screen closes, but crash reports and battery complaints suggest it keeps running. Predict what this prints, explain why, and fix it.

```kotlin
import kotlinx.coroutines.*

fun main() = runBlocking {
    var polls = 0
    val poller = launch {
        while (true) {
            runCatching { delay(30) }      // "ignore errors and keep polling"
            polls++
            if (polls >= 10) break
        }
    }
    delay(100)
    poller.cancel()
    poller.join()
    println("polls = $polls")
}
```

## Exercise 3

PayFlow's legacy client has a Java-style callback API:

```kotlin
interface StatusCallback {
    fun onSuccess(status: String)
    fun onError(error: Exception)
}
interface Cancellable { fun cancel() }

class LegacyClient {
    fun fetchStatus(paymentId: String, callback: StatusCallback): Cancellable { /* … */ }
}
```

Write a `suspend fun LegacyClient.status(paymentId: String): String` extension that returns the status, throws on error, and cancels the underlying request if the calling coroutine is cancelled.

## Exercise 4

For each piece of EduVerse work, choose the coroutine scope (or tool) and justify it: (a) loading the course list for the visible screen; (b) collecting a `Flow` of download progress to update a progress bar; (c) uploading a recorded assignment video that must complete even if the user closes the app; (d) refreshing a process-wide feature-flag cache every 15 minutes while the app is running.

## Exercise 5

Predict the output, and explain the difference between the two pipelines.

```kotlin
fun main() {
    val log = mutableListOf<String>()
    val result = listOf(1, 2, 3, 4)
        .asSequence()
        .map { log += "m$it"; it * 10 }
        .filter { log += "f$it"; it > 15 }
        .first()
    println(result)
    println(log)

    log.clear()
    val eager = listOf(1, 2, 3, 4)
        .map { log += "m$it"; it * 10 }
        .filter { log += "f$it"; it > 15 }
        .first()
    println(eager)
    println(log)
}
```

---

# Model Homework Answers

### Exercise 1

```text
true
false
true
-1
nothing
text of 3
course k1
```

* `a == b` → **true**: `==` calls the generated `equals`, which compares `id` and `tags`.
* `a === b` → **false**: `copy()` creates a new object; `===` compares identity.
* `a.tags === b.tags` → **true**: `copy` is **shallow** — it copies the reference to the same list. If the list were mutable, changing it through `a` would change `b` too.
* `c?.length ?: -1` → **-1**: the safe call yields `null`, so Elvis supplies the default.
* `describe(c)` → **nothing**: the `null` branch matches first.
* `describe("UPI")` → **text of 3**: `is String` smart casts `x`, so `x.length` compiles.
* `describe(b)` → **course k1**: smart cast to `Course`.

---

### Exercise 2

Output:

```text
polls = 10
```

`poller.cancel()` at 100 ms happens after about 3 polls, but the loop keeps going. When a coroutine is cancelled, `delay` throws `CancellationException` immediately — and `runCatching` catches it, because it catches every `Throwable`. The loop then spins instantly through the remaining iterations; without the `break` it would spin forever, burning CPU in a cancelled coroutine that never ends. In an app, this is a poller that outlives its screen and drains the battery.

Fix: don't catch cancellation. Catch only the exceptions you expect, or rethrow `CancellationException`:

```kotlin
val poller = launch {
    while (true) {
        try {
            delay(30)
            // pollStatus()
        } catch (e: IOException) {
            // log and keep polling
        }
        polls++
        if (polls >= 10) break
    }
}
delay(100)
poller.cancelAndJoin()
println("polls = $polls")          // polls = 2 or 3, depending on timing
```

Now cancellation propagates out of `delay` and ends the coroutine after the polls completed before 100 ms.

---

### Exercise 3

```kotlin
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

/** Suspends until the callback fires. Cancelling the coroutine cancels the request. */
suspend fun LegacyClient.status(paymentId: String): String =
    suspendCancellableCoroutine { cont ->
        val request = fetchStatus(paymentId, object : StatusCallback {
            override fun onSuccess(status: String) = cont.resume(status)
            override fun onError(error: Exception) = cont.resumeWithException(error)
        })
        cont.invokeOnCancellation { request.cancel() }
    }
```

* `suspendCancellableCoroutine` suspends the caller and hands you a continuation to resume exactly once.
* `resume` returns the value to the caller; `resumeWithException` makes the call throw.
* `invokeOnCancellation` connects structured cancellation to the legacy API: if the caller's scope is cancelled (screen closed, `withTimeout` expired), the underlying request is cancelled too.
* Prefer it over `suspendCoroutine`, which can't be cancelled and would leave the request running.

Usage: `client.status("pay_1")` returns `"CAPTURED"`; `withTimeoutOrNull(10) { client.status("pay_2") }` returns `null` and cancels the request.

---

### Exercise 4

| Work | Scope / tool | Why |
| ---- | ------------ | --- |
| (a) Load course list | `viewModelScope` | Survives rotation (no duplicate load) and is cancelled when the screen is closed for good |
| (b) Collect download progress | `lifecycleScope` + `repeatOnLifecycle(STARTED)` (or `collectAsStateWithLifecycle` in Compose) | Only update the UI while it's visible; stop collecting in the background |
| (c) Upload assignment video | WorkManager `CoroutineWorker` with a network constraint | Must survive the app closing and process death; WorkManager persists and retries |
| (d) Refresh feature flags | An application-level `CoroutineScope(SupervisorJob() + Dispatchers.Default)`, injected | Lives as long as the process; `SupervisorJob` so one failed refresh doesn't kill future ones; injected so tests can control it |

`GlobalScope` is wrong for all four: it has no owner, can't be cancelled as a group and can't be replaced in tests.

---

### Exercise 5

```text
20
[m1, f10, m2, f20]
20
[m1, m2, m3, m4, f10, f20, f30, f40]
```

* The **sequence** pushes one element at a time through every step: 1 is mapped to 10 and fails the filter; 2 is mapped to 20, passes, and `first()` stops. Elements 3 and 4 are never touched. Work is proportional to how far it scans.
* The **list** pipeline is eager: `map` processes all four elements into a new list, then `filter` processes all four into another list, then `first()` takes one. Work and extra memory are O(n) per step.

For large inputs with early termination (`first`, `take`, `any`), sequences win. For small lists rendered on screen, plain lists are usually faster because sequences add per-element overhead.

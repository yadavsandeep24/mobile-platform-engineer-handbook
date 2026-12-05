# Kotlin Coroutines — Homework

## Exercise 1

Predict the exact output (the program uses `runTest`, so timing is deterministic). Explain the difference between the two halves.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.test.*

suspend fun widget(name: String, ms: Long, fail: Boolean = false): String {
    try {
        delay(ms)
        if (fail) throw IllegalStateException("$name failed")
        println("$name done")
        return name
    } finally {
        println("$name finally")
    }
}

fun main() = runTest {
    try {
        coroutineScope {
            launch { widget("A", 100) }
            launch { widget("B", 50, fail = true) }
        }
    } catch (e: IllegalStateException) {
        println("caught: ${e.message}")
    }
    println("---")
    supervisorScope {
        val c = async { widget("C", 100) }
        val d = async { widget("D", 50, fail = true) }
        println("C = ${c.await()}")
        val dResult = try { d.await() } catch (e: IllegalStateException) { "error: ${e.message}" }
        println("D = $dResult")
    }
}
```

## Exercise 2

A price feed emits every 50 ms; the UI takes 200 ms to render each price. Predict the values seen and the total virtual time for each strategy.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.test.*

fun prices() = flow { for (p in 1..4) { delay(50); emit(p) } }

fun main() = runTest {
    for ((label, f) in listOf("plain" to prices(), "buffer" to prices().buffer(), "conflate" to prices().conflate())) {
        val start = currentTime; val seen = mutableListOf<Int>()
        f.collect { delay(200); seen += it }
        println("$label $seen ${currentTime - start}")
    }
    val start = currentTime; val seen = mutableListOf<Int>()
    prices().collectLatest { delay(200); seen += it }
    println("latest $seen ${currentTime - start}")
}
```

## Exercise 3

Write `suspend fun <T> retryIo(times: Int, initialDelayMs: Long = 100, factor: Double = 2.0, block: suspend () -> T): T`. It must retry only `IOException`s with exponential backoff, let every other exception (including cancellation) propagate immediately, and rethrow the last `IOException` when attempts run out.

## Exercise 4

Find at least five coroutine problems in this EduVerse screen and fix each one.

```kotlin
class LessonActivity : AppCompatActivity() {
    private val repository = LessonRepository()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        GlobalScope.launch(Dispatchers.Main) {
            val lessons = runBlocking { repository.loadLessons() }
            showLessons(lessons)
        }
        lifecycleScope.launch {
            repository.liveAttendance().collect { showAttendance(it) }
        }
        lifecycleScope.launch {
            while (true) {
                runCatching { repository.sync() }
                Thread.sleep(30_000)
            }
        }
    }
}
```

## Exercise 5

Write `suspend fun <T, R> List<T>.mapConcurrently(limit: Int, transform: suspend (T) -> R): List<R>`, which runs at most `limit` transforms at once, returns results in the original order, and fails fast (cancelling the rest) if any transform fails. For inputs that take 300, 100, 200, 100 and 100 ms with `limit = 2`, how long does it take?

---

# Model Homework Answers

### Exercise 1

```text
B finally
A finally
caught: B failed
---
D finally
C done
C finally
C = C
D = error: D failed
```

* **`coroutineScope`**: at 50 ms, B throws; its `finally` runs as it unwinds. B's failure cancels the scope, which cancels A while it's suspended in `delay(100)` — A never prints "done", but its `finally` runs. Once both children have finished, the scope rethrows B's exception to the caller.
* **`supervisorScope`**: D fails at 50 ms (its `finally` runs), but the failure doesn't cancel C. C completes at 100 ms. D's exception is held in its `Deferred` and thrown only by `d.await()`, where it's caught.
* The lesson: `finally` always runs, on success, failure and cancellation, and the scope type decides whether one failure takes down the siblings.

---

### Exercise 2

```text
plain [1, 2, 3, 4] 1000
buffer [1, 2, 3, 4] 850
conflate [1, 4] 450
latest [4] 400
```

* **plain**: each price costs 50 ms to produce plus 200 ms to render, sequentially: 4 × 250 = 1000 ms.
* **buffer**: production overlaps rendering. The first price arrives at 50 ms; then four renders back-to-back: 50 + 4 × 200 = 850 ms.
* **conflate**: price 1 renders from 50 to 250 ms. Meanwhile 2, 3 and 4 arrive (at 100, 150, 200) and each overwrites the last, so only 4 is waiting; it renders 250–450 ms.
* **collectLatest**: each new price cancels the render in progress; only price 4 (arriving at 200 ms) finishes, at 400 ms.

For a price ticker, `conflate` or `collectLatest` is right — stale prices are worthless. For payment events, every value matters, so use plain collection or `buffer`.

---

### Exercise 3

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.test.*
import java.io.IOException

/** Retries only IOExceptions, with exponential backoff; everything else (including cancellation) propagates. */
suspend fun <T> retryIo(times: Int, initialDelayMs: Long = 100, factor: Double = 2.0, block: suspend () -> T): T {
    var wait = initialDelayMs
    repeat(times - 1) {
        try {
            return block()
        } catch (e: IOException) {
            delay(wait)
            wait = (wait * factor).toLong()
        }
    }
    return block()                                     // last attempt: let the exception escape
}

fun main() = runTest {
    var calls = 0
    val v = retryIo(times = 4) { calls++; if (calls < 3) throw IOException("flaky") else "ok" }
    println("$v after $calls calls at t=$currentTime")
    calls = 0
    val failed = runCatching { retryIo(times = 3) { calls++; throw IOException("down") } }
    println("${failed.exceptionOrNull()?.message} after $calls calls at t=$currentTime")
    calls = 0
    val other = runCatching { retryIo(times = 3) { calls++; error("bad request") } }
    println("${other.exceptionOrNull()?.message} after $calls call")
}
```

Output:

```text
ok after 3 calls at t=300
down after 3 calls at t=600
bad request after 1 call
```

* Two failures cost 100 + 200 = 300 ms of backoff before the third call succeeds.
* When every attempt fails, the last call is made outside the `try`, so its `IOException` escapes to the caller.
* `error("bad request")` throws `IllegalStateException`, which isn't caught, so there's no retry: retrying a client error is pointless.
* Because only `IOException` is caught, a `CancellationException` from `delay` or `block` propagates — the retry loop stops as soon as its scope is cancelled. Production versions add jitter to the delay so many clients don't retry in lockstep.

---

### Exercise 4

| Problem | Why it's wrong | Fix |
| ------- | -------------- | --- |
| `GlobalScope.launch` | No owner: survives `Activity` destruction, leaks it, runs twice after rotation | Load in a `ViewModel` with `viewModelScope` |
| `runBlocking` on the main thread | Blocks the UI thread until loading finishes — jank or ANR | Call the suspend function directly: `val lessons = repository.loadLessons()` (main-safe) |
| Collecting `liveAttendance()` in `lifecycleScope.launch` | Keeps collecting while the app is in the background, until `onDestroy` | `repeatOnLifecycle(Lifecycle.State.STARTED) { … collect … }` |
| `Thread.sleep(30_000)` in a coroutine on Main | Freezes the UI for 30 s at a time | `delay(30_000)` |
| `runCatching { repository.sync() }` | Swallows `CancellationException`, so the loop keeps running after cancellation | Catch only `IOException` (or rethrow cancellation) |
| Periodic sync tied to an `Activity` | Stops when the screen goes away and restarts on rotation | `PeriodicWorkRequest` with a `CoroutineWorker` (minimum interval 15 minutes) |

A fixed version:

```kotlin
class LessonViewModel(private val repository: LessonRepository) : ViewModel() {
    val lessons: StateFlow<List<Lesson>> = flow { emit(repository.loadLessons()) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
    val attendance: StateFlow<Attendance?> = repository.liveAttendance()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)
}

// Activity
lifecycleScope.launch {
    repeatOnLifecycle(Lifecycle.State.STARTED) {
        launch { viewModel.lessons.collect(::showLessons) }
        launch { viewModel.attendance.collect { it?.let(::showAttendance) } }
    }
}
// Sync: WorkManager.getInstance(context).enqueueUniquePeriodicWork(...) with a CoroutineWorker
```

---

### Exercise 5

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit
import kotlinx.coroutines.test.*

/** Maps every element concurrently, with at most [limit] transforms in flight, preserving order. */
suspend fun <T, R> List<T>.mapConcurrently(limit: Int, transform: suspend (T) -> R): List<R> = coroutineScope {
    val permits = Semaphore(limit)
    map { item -> async { permits.withPermit { transform(item) } } }.awaitAll()
}

fun main() = runTest {
    val sizes = listOf(300L, 100L, 200L, 100L, 100L)
    val result = sizes.mapConcurrently(limit = 2) { ms -> delay(ms); "lesson-$ms" }
    println("$result at t=$currentTime")
    val failing = runCatching { listOf(1, 2, 3).mapConcurrently(2) { if (it == 2) error("lesson 2 missing") else it } }
    println(failing.exceptionOrNull()?.message)
}
```

Output:

```text
[lesson-300, lesson-100, lesson-200, lesson-100, lesson-100] at t=400
lesson 2 missing
```

* All transforms start as `async` children, but the `Semaphore` lets only two hold a permit. Timeline: 300 and 100 run from 0; at 100 the 200 starts; at 300 both the 300 and the 200 finish, so the last two 100s run 300–400. Total **400 ms**, versus 800 ms sequentially.
* `awaitAll` returns results in list order regardless of completion order.
* `coroutineScope` gives fail-fast behaviour: when one transform throws, the scope cancels all the others (including those waiting for a permit) and rethrows.

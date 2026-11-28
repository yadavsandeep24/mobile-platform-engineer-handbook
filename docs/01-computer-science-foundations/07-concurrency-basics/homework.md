# Concurrency Basics — Homework

## Exercise 1

Classify each scenario as **concurrency without parallelism**, **parallelism**, or **neither**, and explain why.

1. A Dart app awaits three network requests with `Future.wait`.
2. An Android app decodes four images on `Dispatchers.Default` on an 8-core phone.
3. A function sums an array in one loop on the main thread.
4. A Kotlin app runs 1,000 suspended network coroutines on `Dispatchers.IO`.

## Exercise 2

Two threads each run this loop 1,000 times on a shared counter starting at 0:

```kotlin
var count = 0
repeat(1_000) { count++ }
```

What are the possible final values of `count`, and why? Give two different fixes.

## Exercise 3

Find the race condition in this EduVerse code, and fix it.

```kotlin
class LessonCache {
    private val cache = HashMap<String, Lesson>()

    suspend fun get(id: String): Lesson = withContext(Dispatchers.IO) {
        cache[id] ?: api.fetchLesson(id).also { cache[id] = it }
    }
}
```

## Exercise 4

A task is 75% parallelizable. Using Amdahl's law, compute the maximum speedup on 2, 4, and 8 cores, and with unlimited cores.

## Exercise 5

This Dart code is supposed to submit a quiz only once, even if the student taps Submit twice. Explain why it can still submit twice, and fix it.

```dart
bool _submitted = false;

Future<void> submit(Quiz quiz) async {
  final ok = await validator.check(quiz);
  if (ok && !_submitted) {
    await api.submit(quiz);
    _submitted = true;
  }
}
```

---

# Model Homework Answers

### Exercise 1

1. **Concurrency without parallelism.** The three requests overlap in time, but Dart runs them on one thread — the waiting happens in the network, not on extra cores.
2. **Parallelism.** `Dispatchers.Default` has a thread per core, so four decodes can run at the same instant on four cores.
3. **Neither.** One task, one thread.
4. **Concurrency, mostly without parallelism.** 1,000 tasks are in progress at once, but while suspended they occupy no thread; the few threads that run them may execute some in parallel when responses arrive.

---

### Exercise 2

Any value from **2 to 2,000** is possible, and anything below 2,000 means increments were lost. Each `count++` is read-add-write; when the threads interleave, both can read the same value and write the same result. (The theoretical minimum is 2, from a pathological interleaving; in practice, results are usually somewhat below 2,000 and vary between runs.)

Fixes:

1. `val count = AtomicInteger(0)` and `count.incrementAndGet()` — lock-free and atomic.
2. Protect the increment with a lock: `synchronized(lock) { count++ }`, or a coroutine `Mutex` if the code runs in coroutines.

(Or avoid sharing: each thread counts locally, and the totals are added after both finish.)

---

### Exercise 3

`Dispatchers.IO` runs many coroutines on many threads, and `HashMap` is not thread-safe. Concurrent `get` calls can read and write the map at the same time, which can corrupt it or lose entries. There's also a check-then-act race: two callers can both miss the cache for the same ID and fetch the lesson twice.

```kotlin
class LessonCache(private val api: EduApi) {
    private val mutex = Mutex()
    private val cache = HashMap<String, Lesson>()    // guarded by mutex

    suspend fun get(id: String): Lesson {
        mutex.withLock { cache[id] }?.let { return it }
        val lesson = withContext(Dispatchers.IO) { api.fetchLesson(id) }
        return mutex.withLock { cache.getOrPut(id) { lesson } }   // keep the first one stored
    }
}
```

The map is only touched while holding the mutex, and the network call happens outside the lock, so one slow fetch doesn't block other lookups. Two callers may still fetch the same lesson at the same moment; if that matters, store in-flight `Deferred<Lesson>` values in the map instead, so later callers await the same fetch (single-flight).

---

### Exercise 4

speedup = 1 / ((1 − p) + p / n) with p = 0.75:

* 2 cores: 1 / (0.25 + 0.375) = 1 / 0.625 = **1.6×**
* 4 cores: 1 / (0.25 + 0.1875) = 1 / 0.4375 ≈ **2.29×**
* 8 cores: 1 / (0.25 + 0.09375) = 1 / 0.34375 ≈ **2.91×**
* Unlimited: 1 / 0.25 = **4×**

Even with infinite cores, the 25% serial part caps the speedup at 4×.

---

### Exercise 5

Dart is single-threaded, but other events run at every `await`. Both taps call `submit`; each awaits `validator.check`, and while the first is waiting, the second starts. Both reach `if (ok && !_submitted)` before either sets `_submitted`, because the flag is only set after `await api.submit`. Both submit.

Fix: claim the operation **before** the first `await`, and release it on failure.

```dart
bool _submitting = false;
bool _submitted = false;

Future<void> submit(Quiz quiz) async {
  if (_submitting || _submitted) return;
  _submitting = true;                       // set synchronously, before any await
  try {
    if (await validator.check(quiz)) {
      await api.submit(quiz);
      _submitted = true;
    }
  } finally {
    _submitting = false;
  }
}
```

The server should also deduplicate submissions by quiz attempt ID, in case of retries or a second device.

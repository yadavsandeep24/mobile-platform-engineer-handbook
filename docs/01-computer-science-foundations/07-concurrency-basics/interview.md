# Concurrency Basics — Interview Questions

## Beginner

1. What is the difference between concurrency and parallelism?
2. What is the difference between a process, a thread, and a coroutine?
3. Why must slow work stay off the main thread?
4. What is a race condition?
5. Why isn't `count++` safe when several threads call it?

## Intermediate

1. What do atomicity, visibility, and ordering mean, and why does each matter?
2. What does `@Volatile` guarantee, and what doesn't it?
3. What is a deadlock, and how do you prevent one?
4. Why use a coroutine `Mutex` instead of `synchronized` inside coroutines?
5. Can a single-threaded Dart or JavaScript program have race conditions?

## Senior

1. What is structured concurrency, and what problems does it solve?
2. How would you prevent a double payment when a user taps Pay twice?
3. Explain Amdahl's law and what it means for parallelizing work on a phone.
4. How would you size thread pools for CPU-bound vs I/O-bound work?
5. What are Swift actors, and what is actor re-entrancy?

## Staff Engineer

1. Design token refresh for an SDK that makes many concurrent requests.
2. How would you make a large mobile codebase systematically safer against concurrency bugs?
3. A concurrency bug appears in 0.1% of production sessions and never locally. How do you find and fix it?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between concurrency and parallelism?

**Answer**

Concurrency means structuring a program as multiple tasks whose execution overlaps in time — they take turns and all make progress, even on one core. Parallelism means tasks actually run at the same instant on different cores. A phone app downloading data while the UI stays responsive is concurrent; decoding four images on four cores at once is parallel.

---

### Q2. What is the difference between a process, a thread, and a coroutine?

**Answer**

A process has its own virtual address space, isolated from other processes. A thread runs inside a process with its own stack and registers but shares the process's heap with other threads, and it's scheduled by the OS. A coroutine is a lightweight task managed by the language runtime: when it suspends, its state is saved in a small heap object, and many coroutines share a few threads. Threads cost about a megabyte of stack each; coroutines cost bytes to kilobytes.

---

### Q3. Why must slow work stay off the main thread?

**Answer**

The main thread processes touch input and draws every frame — about every 16.7 ms at 60 Hz. While it's busy with a network call, disk read, or heavy computation, it can't draw or respond, so the UI stutters or freezes. If it's blocked for around 5 seconds on Android, the system shows an "App Not Responding" dialog; iOS's watchdog can terminate a hung app.

---

### Q4. What is a race condition?

**Answer**

A race condition is a bug where the result depends on the timing or interleaving of concurrent operations. For example, two threads incrementing a shared counter can both read the same old value and both write the same new value, losing an increment. Race conditions are intermittent — they depend on scheduling — which makes them hard to reproduce and test.

---

### Q5. Why isn't `count++` safe when several threads call it?

**Answer**

`count++` is three steps: read `count`, add one, write it back. The scheduler can switch threads between any of them. If two threads both read 41 before either writes, both write 42, and one increment is lost. Fixes include `AtomicInteger.incrementAndGet()`, a lock around the increment, or confining the counter to a single thread.

---

## Intermediate

### Q1. What do atomicity, visibility, and ordering mean, and why does each matter?

**Answer**

Atomicity: a multi-step operation appears as one indivisible step, so no one sees it half-done and concurrent updates aren't lost. Visibility: a write by one thread becomes visible to others; without it, a thread may keep reading a stale value from a register or its core's cache. Ordering: other threads observe writes in the intended order; compilers and CPUs otherwise reorder independent instructions. Locks provide all three; `@Volatile` provides visibility and ordering for one variable; atomics provide all three for single-variable operations.

---

### Q2. What does `@Volatile` guarantee, and what doesn't it?

**Answer**

`@Volatile` guarantees that writes to the field are visible to all threads that later read it, and that it isn't reordered with surrounding reads and writes in ways that break happens-before. It does not make compound operations atomic: `count++` on a volatile field still loses updates, and check-then-act on a volatile flag is still racy. Use it for simple flags written by one thread and read by others; use atomics or locks for read-modify-write.

---

### Q3. What is a deadlock, and how do you prevent one?

**Answer**

A deadlock happens when tasks each hold a resource and wait for another held by the next, in a cycle, so none can proceed — for example, A holds lock 1 and waits for lock 2 while B holds lock 2 and waits for lock 1. It requires mutual exclusion, hold-and-wait, no preemption, and circular wait. Prevent it by always acquiring locks in the same global order, by holding only one lock at a time, by using timeouts (`tryLock`), or by avoiding locks through confinement and message passing.

---

### Q4. Why use a coroutine `Mutex` instead of `synchronized` inside coroutines?

**Answer**

`synchronized` blocks the thread while waiting for the lock. In coroutines, that wastes a thread from a small pool (such as `Dispatchers.Default`), and you can't call suspending functions inside a `synchronized` block. A coroutine `Mutex` suspends the waiting coroutine instead, freeing the thread to run other coroutines, and `withLock` can contain suspending calls. `synchronized` is still fine for very short, non-suspending critical sections.

---

### Q5. Can a single-threaded Dart or JavaScript program have race conditions?

**Answer**

Yes. There are no data races, because only one piece of code runs at a time, but other code runs at every `await`. If you check a condition, `await`, and then act on it, the condition may have changed in between — two taps can both pass a "not submitting" check if the flag is set after the `await`. Async responses can also arrive out of order, so an older request can overwrite newer results. Set guards before the first `await`, and cancel or ignore stale requests.

---

## Senior

### Q1. What is structured concurrency, and what problems does it solve?

**Answer**

Structured concurrency means every concurrent task belongs to a scope, the scope doesn't finish until its children finish, cancelling the scope cancels its children, and a child's failure propagates to the parent. In Kotlin that's `coroutineScope`, `viewModelScope`, and `lifecycleScope`; in Swift, task groups and `async let`. It solves leaked background work (tasks outliving their screen), lost errors from fire-and-forget tasks, and wasted work after a sibling fails or the user leaves.

---

### Q2. How would you prevent a double payment when a user taps Pay twice?

**Answer**

Defend at every layer. In the UI, disable the button while a payment is in flight. In client logic, make the "in progress" check-and-set atomic — `AtomicBoolean.compareAndSet(false, true)`, or confine the flag to the main thread and set it before launching the network call. On the network, send the same idempotency key on every attempt for that order. On the server, reject a second payment with an already-used key. Client-side guards stop accidental double taps; idempotency keys stop duplicates from retries, timeouts, or other devices.

---

### Q3. Explain Amdahl's law and what it means for parallelizing work on a phone.

**Answer**

If a fraction p of the work can run in parallel, the best speedup on n cores is 1 / ((1 − p) + p/n). With p = 0.9 and 8 cores, that's about 4.7×, and no number of cores can exceed 10×. On phones, it means splitting work across all cores gives diminishing returns, especially since efficiency cores are slower and thermal limits reduce clock speeds. Reducing serial portions — shared locks, sequential I/O, main-thread handoffs — often matters more than adding threads.

---

### Q4. How would you size thread pools for CPU-bound vs I/O-bound work?

**Answer**

CPU-bound work should use about as many threads as there are cores; more just adds context switching and cache contention. Kotlin's `Dispatchers.Default` does this. I/O-bound work spends most of its time waiting, so more threads than cores are useful — `Dispatchers.IO` allows up to 64 by default — or better, use coroutines and non-blocking I/O so waiting doesn't occupy threads at all. In both cases, bound the concurrency against the downstream resource (`limitedParallelism`, `Semaphore`), so you don't overload the network, disk, or server.

---

### Q5. What are Swift actors, and what is actor re-entrancy?

**Answer**

An actor is a reference type that protects its mutable state by processing one call at a time; outside code must `await` to call it, and the compiler enforces that its state isn't accessed concurrently. Re-entrancy means that when an actor method suspends at an `await`, other calls to the actor can run before it resumes. So state checked before the `await` may have changed after it. Re-check state after each `await`, or update state synchronously before suspending.

---

## Staff Engineer

### Q1. Design token refresh for an SDK that makes many concurrent requests.

**Answer**

Centralize it in a single `TokenManager`. Requests attach the current token; on a 401, they call `refreshIfNeeded(expiredToken)`. That method takes a `Mutex`, re-checks whether the stored token still equals the expired one (if not, another caller already refreshed — return the new token), and otherwise performs one refresh and stores the result. All waiters reuse the one new token and retry once. Add proactive refresh shortly before expiry, a timeout and limited retry for the refresh call itself, a clear logout path when the refresh token is invalid, and metrics on refresh frequency and 401 rates. Test it with many concurrent 401s under coroutine test schedulers.

---

### Q2. How would you make a large mobile codebase systematically safer against concurrency bugs?

**Answer**

Set architecture rules: immutable state objects, one owner per piece of mutable state (ViewModel, store, actor), UI state confined to the main thread, and structured concurrency only — no `GlobalScope` or raw threads. Enforce them with lint rules (banning `GlobalScope`, flagging mutable shared collections), Swift 6 strict concurrency, StrictMode, and Main Thread Checker. Provide vetted building blocks — single-flight helpers, bounded executors, an atomic state store. Test with Thread Sanitizer in CI for iOS, stress tests that hammer shared components from many coroutines, and deterministic coroutine tests. Track ANRs, crashes, and data-integrity metrics in production.

---

### Q3. A concurrency bug appears in 0.1% of production sessions and never locally. How do you find and fix it?

**Answer**

Gather evidence: crash and log data, device models, core counts, OS versions, and app state around the failure; correlate with load conditions such as background resume, slow networks, or many simultaneous requests. Form hypotheses about shared state touched by multiple threads and check them by code review against the happens-before rules. Reproduce by amplifying timing: stress tests running the operation thousands of times from many coroutines, injected delays at suspension points, Thread Sanitizer, and low-end devices with different core counts. Fix by removing the sharing (confinement, immutability) rather than adding locks ad hoc, add the stress test to CI, and add production metrics to confirm the rate drops to zero.

# Sliding Window — Interview Questions

## Beginner

1. What is the sliding window technique?
2. What is the difference between a fixed-size and a variable-size window?
3. How do you compute a 7-day rolling average efficiently?
4. Give three examples of sliding windows in mobile apps.
5. Why is a sliding window faster than recomputing every window?

## Intermediate

1. Why is the variable-size window O(n) even though it has a loop inside a loop?
2. Why does the "shortest subarray with sum ≥ k" window fail when values can be negative?
3. How do you find the longest run of items with no repeats?
4. How do you implement a time-based window, and which clock should it use?
5. How do you track the maximum of a sliding window efficiently?

## Senior

1. Compare fixed-window, sliding-log and sliding-window-counter rate limiters.
2. What goes wrong with floating-point running sums, and how do you prevent it?
3. Design a client-side rate limiter for a payment SDK on Android. What are the threading and clock concerns?
4. How would you build a jank monitor in Flutter or Android using a sliding window?
5. How do you keep an AI chat within the model's context window?

## Staff Engineer

1. Design velocity-based fraud rules that run both on the device and on the server.
2. Design observability for a mobile app's payment success rate using windows. What windows, what alerts?
3. A sliding-window limiter is causing legitimate users to be blocked. How do you investigate and redesign it?

---

# Model Interview Answers

## Beginner

### Q1. What is the sliding window technique?

**Answer**

A sliding window is a way to answer questions about consecutive items, such as the last 7 days or the last 60 seconds, without recomputing each stretch from scratch. You keep two positions marking the window's edges and a summary of what's inside, such as a sum or a count. When the window moves, you add the item that entered and remove the item that left, so each update is cheap. This turns many O(n·k) or O(n²) problems into O(n).

---

### Q2. What is the difference between a fixed-size and a variable-size window?

**Answer**

A fixed-size window always contains the same number of items, such as the last 7 days, so both edges move together one step at a time. A variable-size window grows and shrinks to satisfy a condition, such as "the shortest run of payments totalling at least ₹1,500": the right edge grows the window, and the left edge shrinks it when it can. Fixed windows answer "what's the summary of each stretch of size k?"; variable windows answer "what's the best stretch that satisfies this rule?".

---

### Q3. How do you compute a 7-day rolling average efficiently?

**Answer**

Keep a running sum of the last 7 days. For each new day, add its value and subtract the value from 7 days earlier, then divide by 7. Each day costs one addition and one subtraction instead of seven additions, so a year of averages takes about 723 operations instead of 2,513. Store the values in integer units (minutes, paise) so the running sum stays exact.

---

### Q4. Give three examples of sliding windows in mobile apps.

**Answer**

A rate limiter on a "Resend OTP" button that allows 3 taps in any 60 seconds. A jank monitor that tracks what share of the last 120 frames missed their deadline. A rolling average of download speed used to choose video quality. Others include fraud velocity checks, rolling study-time statistics and keeping an AI chat within its context window.

---

### Q5. Why is a sliding window faster than recomputing every window?

**Answer**

Neighbouring windows overlap almost entirely: the window for days 2–8 shares six days with the window for days 1–7. Recomputing re-reads all k items for each window, which costs O(n·k). Sliding reuses the previous summary and only processes the one item that entered and the one that left, which costs O(n). In a Node test with a window of 1,000 over 100,000 values, that was about 91 ms versus 0.18 ms.

---

## Intermediate

### Q1. Why is the variable-size window O(n) even though it has a loop inside a loop?

**Answer**

The inner loop moves the left edge forward, and the left edge never moves backwards or past the right edge. So over the entire run, the left edge moves at most n times in total, not n times per outer iteration. The right edge moves n times. That's at most 2n window updates overall, so the algorithm is O(n) amortized. Counting the total work across the whole run, instead of the worst single iteration, is amortized analysis.

---

### Q2. Why does the "shortest subarray with sum ≥ k" window fail when values can be negative?

**Answer**

The algorithm assumes that growing the window increases the sum and shrinking it decreases the sum, so once shrinking makes the window invalid, there's no point shrinking further. With negative values that's false: removing a negative item increases the sum. For `[84, −37, 32, 40, 95]` with k = 167, the window stops shrinking after removing 84 (sum 130) and returns length 5, but removing −37 too gives `32 + 40 + 95 = 167`, length 3. For inputs with negative values, use prefix sums with a monotonic deque, which handles non-monotonic sums in O(n).

---

### Q3. How do you find the longest run of items with no repeats?

**Answer**

Use a variable window and a hash map from each item to the last index where it appeared. Move the right edge one item at a time; if the item was last seen at or after the left edge, jump the left edge to just past that earlier occurrence. Update the item's last index and record the window length. Each item is processed once with O(1) average map operations, so it's O(n) time and O(d) space for d distinct items. For merchants `A, B, A, C, D, B, C`, the answer is 4 (`B, A, C, D`).

---

### Q4. How do you implement a time-based window, and which clock should it use?

**Answer**

Store event timestamps in a queue. On each new event at time `now`, remove timestamps at the front that are older than `now − T`, then the queue's size is the number of events in the window; append the new event if it's allowed. Each timestamp is added once and removed once, so it's O(1) amortized per event. Use a **monotonic** clock: `SystemClock.elapsedRealtime()` on Android, `ContinuousClock` or `DispatchTime` on iOS, `performance.now()` in JavaScript. Wall-clock time (`System.currentTimeMillis()`, `Date()`, `Date.now()`) can jump when the user or the network changes the time, which can empty or overfill the window instantly.

---

### Q5. How do you track the maximum of a sliding window efficiently?

**Answer**

Use a monotonic deque of indexes whose values decrease from front to back. When a new value arrives, pop indexes from the back whose values are less than or equal to it, since they can never be the maximum while the new value is in the window; then push the new index. If the front index has left the window, pop it from the front. The front is always the current maximum. Every index is pushed and popped at most once, so it's O(n) total and O(k) space, versus O(n·k) for rescanning each window. It's useful for "peak latency in the last minute" style metrics.

---

## Senior

### Q1. Compare fixed-window, sliding-log and sliding-window-counter rate limiters.

**Answer**

A fixed-window counter counts events per calendar interval and resets at the boundary; it needs two numbers per key but allows up to twice the limit across a boundary (5 at 0:59 and 5 at 1:00). A sliding log stores the timestamp of every allowed event in the window and counts those within the last T; it's exact but uses O(limit) memory per key. A sliding-window counter keeps the current and previous interval's counts and estimates `current + previous × (fraction of the previous interval still in the window)`; it uses three numbers per key and smooths the boundary, but assumes events were spread evenly, so it's approximate. On a device, where there's one key and small limits, the sliding log is cheap and exact. On servers with millions of keys, the sliding-window counter (or a token bucket) is a common compromise.

---

### Q2. What goes wrong with floating-point running sums, and how do you prevent it?

**Answer**

Every floating-point addition and subtraction rounds, so a running sum drifts from the true sum. Usually the drift is tiny: a test over a million updates stayed within about 3 × 10⁻⁸. But it breaks exact comparisons at boundaries, which matters for money ("total ≥ ₹50,000"). In bad cases it's catastrophic: when a huge value enters a window, smaller values are absorbed by rounding, and when the huge value leaves, they're gone. A window of four 1.5s with one 10¹⁷ spike ends with a running sum of 0 instead of 6. Prevent it by using integer units (paise, milliseconds, bytes) in `Long`s, which are exact; if floating point is unavoidable, recompute the sum from the window's contents periodically or whenever an outlier leaves. Add a test that compares the running sum against a fresh recomputation on random data, including outliers.

---

### Q3. Design a client-side rate limiter for a payment SDK on Android. What are the threading and clock concerns?

**Answer**

Use a sliding log per key (for example per checkout session or per endpoint): an `ArrayDeque<Long>` of timestamps from `SystemClock.elapsedRealtime()`, which is monotonic and keeps counting during deep sleep. Wrap `tryAcquire` in a lock (`@Synchronized` or a `Mutex` for coroutines), because OkHttp interceptors and coroutines run on multiple threads, and a check-then-add race would let two calls through at the limit. Inject the clock so tests can control time, and define whether an event exactly T old is in the window. When blocked, return a synthetic 429 or a typed SDK error with a retry-after time (when the oldest timestamp leaves the window), so host apps can show a sensible message. Store only allowed events, cap the number of keys so the limiter's own memory is bounded, and remember that this protects against honest bugs; the server must enforce its own limits.

---

### Q4. How would you build a jank monitor in Flutter or Android using a sliding window?

**Answer**

Collect per-frame durations (Flutter's `SchedulerBinding.addTimingsCallback`, Android's JankStats or `FrameMetrics`), and keep a fixed-count window of the last N frames, such as 120, in a ring buffer or queue, with a running count of frames over the budget. Each frame updates the count by at most one on entry and one on exit, so it's O(1) per frame. Report the janky share, and optionally the window maximum via a monotonic deque. Use the display's real refresh rate to set the budget (16.7 ms at 60 Hz, about 8.3 ms at 120 Hz). Unregister the callback on dispose to avoid leaks, notify listeners per batch rather than per frame, and sample or aggregate before sending to analytics, since raw per-frame data is too much to upload. In production, compare janky share across releases and device tiers rather than looking at single sessions.

---

### Q5. How do you keep an AI chat within the model's context window?

**Answer**

Treat the conversation as a sliding window over turns measured in tokens. Always keep the system prompt and any pinned facts, then add turns from newest to oldest until the next one would exceed the token budget, leaving room for the model's reply. Count tokens once per turn when it's added (with the model's own tokenizer) so building the window is cheap. Turns that slide out can be dropped or condensed into a running summary that stays inside the window, which preserves long-term context at a fraction of the tokens. Watch for edge cases: a single turn larger than the budget, tool outputs that are huge, and summaries that drift. Some models apply a similar idea internally with sliding window attention, but the app still has to fit its prompt into the context limit.

---

## Staff Engineer

### Q1. Design velocity-based fraud rules that run both on the device and on the server.

**Answer**

The server is authoritative: it evaluates rules such as "≤ 5 attempts per card per 60 s" and "≤ ₹50,000 per user per 24 h" over sliding windows keyed by card, user and device, using sliding-window counters or token buckets in a shared store for memory efficiency, and exact logs for small, high-value keys. The device runs a subset as a fast pre-check (a sliding log per checkout on a monotonic clock) to give instant feedback and avoid pointless requests, but never as the only defence, since client code can be modified. Rules are versioned config shared by both sides, amounts are integer minor units, and windows use server timestamps for server rules. SLOs: rule evaluation within a few milliseconds at p99 on the payment path, and false-positive blocks below an agreed rate. Observability: blocks by rule, by merchant and by app version, plus appeals and successful retries after a block. Roll out new rules in shadow mode (log decisions without blocking), compare against fraud outcomes, then enforce for a small percentage before going wide.

---

### Q2. Design observability for a mobile app's payment success rate using windows. What windows, what alerts?

**Answer**

Use several windows, each tied to a decision. A short window (1–5 minutes) catches outages quickly: alert if success rate drops well below its baseline with enough volume to be significant, so a handful of failures at 3 a.m. doesn't page anyone. A medium window (1 hour) drives routing decisions, such as shifting traffic away from a bank whose success rate is degrading. Long windows (1–7 days) measure the SLO and burn rate, for example 99.5% success over 28 days, with multi-window burn-rate alerts (fast burn over 1 hour and slow burn over 6 hours). On the device, keep counts in windows and batch them, and do percentiles server-side from histograms rather than raw samples. Slice by app version, platform, bank, payment method and region so a regression in one release is visible. Release changes with staged rollouts and compare windows between the new version's cohort and the old one before widening.

---

### Q3. A sliding-window limiter is causing legitimate users to be blocked. How do you investigate and redesign it?

**Answer**

Start with data: block events by key type, app version, device and time, and sample sessions of blocked users to see their real attempt patterns. Common causes are counting blocked attempts in the log (so impatient tapping extends the block forever), keys that are too coarse (a shared NAT IP, or one key for every endpoint), wall-clock time jumps, retries from the SDK's own network layer counting as user attempts, and limits set from guesses rather than usage percentiles. Redesign: key on the narrowest meaningful identity, store only allowed events, use a monotonic clock, exclude automatic retries with the same idempotency key, set limits from observed p99 legitimate usage with headroom, and return a clear retry-after time so the UI can explain the wait. Validate in shadow mode against real traffic, roll out gradually, and track the block rate, conversion and support tickets as success metrics.

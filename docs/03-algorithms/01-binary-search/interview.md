# Binary Search — Interview Questions

## Beginner

1. What is binary search, and what does it require?
2. Why is binary search faster than linear search?
3. How many probes does binary search need, at most, for 1,000,000 sorted elements?
4. Why can't you binary-search an unsorted array?
5. What does Kotlin's `binarySearch` return when the element is missing?

## Intermediate

1. What is the difference between lower bound and upper bound, and how do you count duplicates with them?
2. Why is `(lo + hi) / 2` dangerous, and how do you fix it?
3. Why doesn't binary search on a linked list run in O(log n) time?
4. What is the loop invariant of the half-open lower-bound template?
5. When is a linear scan faster than binary search?

## Senior

1. Explain "binary search on the answer" with a mobile example.
2. How do you find the oldest entry in a sorted ring buffer that has wrapped around?
3. Sorted data arrives from a server and is binary-searched on the client. What can go wrong, and how do you protect against it?
4. How do you choose between a sorted array with binary search, a hash map, a tree map and a database index?
5. How would you find which commit or feature flag introduced a crash spike?

## Staff Engineer

1. Design the timestamp lookup layer for a video player SDK used by many apps: seeking, captions and chapter markers.
2. Design a process to calibrate the maximum on-device AI context length across a fleet of device tiers.
3. A tiered fee table is served by remote config and searched on device. Design it for correctness, rollout and observability.

---

# Model Interview Answers

## Beginner

### Q1. What is binary search, and what does it require?

**Answer**

Binary search finds a value in sorted data by checking the middle element and discarding the half that can't contain the value, then repeating on the half that's left. It requires two things: the data must be sorted by the key you're searching for, and you must be able to read any position quickly, as with an array. If either is missing, it's either wrong or no faster than checking every element.

---

### Q2. Why is binary search faster than linear search?

**Answer**

A linear search checks one element per step, so it may need to look at every element. Binary search uses the ordering: each comparison tells it whether the answer is to the left or the right, so one comparison eliminates half of the remaining candidates. Doubling the data adds one extra step to binary search but doubles the work for a linear search. That's O(log n) versus O(n).

---

### Q3. How many probes does binary search need, at most, for 1,000,000 sorted elements?

**Answer**

At most 20. Each probe halves the remaining candidates, and 2²⁰ is 1,048,576, which is more than a million, so after 20 halvings at most one candidate is left. The general formula is ⌊log₂ n⌋ + 1. A billion elements need only 30.

---

### Q4. Why can't you binary-search an unsorted array?

**Answer**

Binary search decides which half to keep by comparing with the middle element: if the middle is smaller than the target, it assumes everything to its left is smaller too. That's only true if the array is sorted. On unsorted data the target might be in the half it throws away, so it returns "not found" or the wrong position, without any error to warn you.

---

### Q5. What does Kotlin's `binarySearch` return when the element is missing?

**Answer**

It returns a negative number that encodes where the element would go: `−(insertionPoint) − 1`. For example, if the missing value belongs at index 9, it returns −10. A negative result always means "not found", and you can recover the insertion point with `−result − 1`. The extra `− 1` is needed so that a missing value that belongs at index 0 returns −1 rather than 0, which would look like "found at index 0". Java's `Collections.binarySearch` uses the same convention.

---

## Intermediate

### Q1. What is the difference between lower bound and upper bound, and how do you count duplicates with them?

**Answer**

The lower bound of x is the first index whose element is `>= x`; the upper bound is the first index whose element is `> x`. In code they differ only in the comparison that moves `lo` right: `a[mid] < x` for lower bound, `a[mid] <= x` for upper bound. In `[5, 10, 25, 25, 25, 40]`, the lower bound of 25 is 2 and the upper bound is 5, so the copies of 25 occupy indexes 2 until 5, and there are 5 − 2 = 3 of them. Both searches are O(log n), so counting is O(log n) no matter how many duplicates exist, compared with O(k) for walking the run of k duplicates.

---

### Q2. Why is `(lo + hi) / 2` dangerous, and how do you fix it?

**Answer**

On a 32-bit `Int`, such as JVM array indexes, `lo + hi` can exceed 2,147,483,647 and wrap to a negative number, giving a negative `mid` and a crash or wrong result. Joshua Bloch reported in 2006 that the JDK's own binary search had this bug. The fix is `lo + (hi - lo) / 2`, which never exceeds the range, or an unsigned shift such as Kotlin's `(lo + hi) ushr 1`. On mobile it rarely matters for array indexes, but it matters for binary search over values like timestamps or amounts, which is why those searches should use `Long` and the subtraction form. In JavaScript, `>>> 1` is only safe below 2³², so large value ranges need `Math.floor((lo + hi) / 2)`.

---

### Q3. Why doesn't binary search on a linked list run in O(log n) time?

**Answer**

Binary search makes O(log n) comparisons, but each probe must reach the middle element. In an array that's one address calculation; in a linked list it means following `next` pointers from the head, which is O(n). Across all probes the walking adds up to about n/2 + n/4 + … ≈ n steps, so the total time is O(n), no better than a linear scan, and the pointer chasing is also cache-unfriendly. Java's `Collections.binarySearch` still accepts a `LinkedList`, but documents that it does O(n) link traversals. If you need ordered lookups over changing data, use a sorted array, a tree map or a skip list instead.

---

### Q4. What is the loop invariant of the half-open lower-bound template?

**Answer**

With `lo = 0`, `hi = n` and `while (lo < hi)`, the invariant is: every index before `lo` holds a value less than x, and every index from `hi` onwards holds a value greater than or equal to x. It starts out true because both regions are empty. If `a[mid] < x`, everything up to `mid` is less than x, so `lo = mid + 1` preserves it; otherwise everything from `mid` is at least x, so `hi = mid` preserves it. Since `mid` is always strictly less than `hi`, the window shrinks every iteration, and when `lo == hi` the unknown region is empty, so `lo` is the answer. Reasoning from the invariant is what makes `hi = mid` (not `mid − 1`) obviously correct.

---

### Q5. When is a linear scan faster than binary search?

**Answer**

In three situations. First, for tiny arrays: in a Node benchmark the two were tied up to about 32 elements, because a sequential scan is very cache- and branch-friendly. Second, for a single search on unsorted data, because sorting first costs O(n log n), more than the O(n) scan. Third, when the access is sequential anyway, for example a video player advancing through cues during normal playback, where the next answer is usually the current cue or the one after it. Binary search wins when data is large, already sorted, and searched many times; at a million elements it was about 5,000× faster in the same benchmark.

---

## Senior

### Q1. Explain "binary search on the answer" with a mobile example.

**Answer**

When you're looking for the smallest (or largest) value that satisfies a condition, and the condition is monotonic (false below some threshold, true at and above it), you can binary-search over the candidate values instead of over an array. Example: EduVerse wants the largest on-device context length whose first-token latency stays under 800 ms. Latency grows with context length, so "is length L too slow?" flips exactly once. Searching 256..8,192 tokens takes at most 13 benchmark runs instead of thousands. Because each probe is an expensive measurement, the log factor matters, and because measurements are noisy, you average several runs per probe or keep a margin so the test stays monotonic. Use `Long` and `lo + (hi − lo) / 2` for wide ranges, and write the search once as a tested `firstTrue(lo, hi, test)` helper.

---

### Q2. How do you find the oldest entry in a sorted ring buffer that has wrapped around?

**Answer**

A ring buffer of timestamps that wrapped looks like a rotated sorted array, for example `[50, 60, 70, 10, 20, 30, 40]`, and the oldest entry is the minimum. Binary search still works because the array has a monotonic property: compare `a[mid]` with `a[hi]`. If `a[mid] > a[hi]`, the wrap point is to the right of `mid`, so `lo = mid + 1`; otherwise it's at `mid` or to its left, so `hi = mid`. When `lo == hi`, that's the oldest entry (index 3 here) in O(log n). With duplicate values, `a[mid] == a[hi]` gives no information, so you shrink `hi` by one, and the worst case degrades to O(n). In practice, if you own the ring buffer, store its head index and you won't need to search for it at all.

---

### Q3. Sorted data arrives from a server and is binary-searched on the client. What can go wrong, and how do you protect against it?

**Answer**

The main risk is that the data isn't sorted the way the client assumes, and binary search fails silently. Causes include a server change in sort key or direction, a locale-dependent or case-sensitive string sort that differs from the client's comparator, duplicates where the client expects unique keys, and paged data merged out of order. Protections: validate ordering once on load (an O(n) check that's cheap compared with wrong answers) and report a metric or non-fatal error if it fails; sort on the client when the contract is weak; compare with the same comparator the server used, preferably on numeric or normalized keys; and cover the contract with tests on both sides. For financial data such as fee slabs, reject an invalid table and keep the last known good one rather than computing fees from it.

---

### Q4. How do you choose between a sorted array with binary search, a hash map, a tree map and a database index?

**Answer**

Choose by the operations and where the data lives. A hash map gives O(1) average exact-match lookups but no ordering, nearest-match or range queries. A sorted array with binary search gives O(log n) lookups, range and nearest-match queries, compact memory and good locality, but inserts are O(n), so it suits data that's read often and changed rarely, like cue lists or fee tables. A tree map (`TreeMap`, a balanced tree) gives O(log n) for both lookups and inserts with ordering, at the cost of a node object per entry. Data that's too big for memory, or already in SQLite or Room, belongs behind an index, which is a B-tree doing the searching for you. On Android, small int-keyed maps can use `SparseArray`, which is a sorted array with binary search, to save memory.

---

### Q5. How would you find which commit or feature flag introduced a crash spike?

**Answer**

Treat it as binary search on a monotonic question: "is the crash present at this point?". With a known good build and a known bad build 512 commits apart, `git bisect` tests the middle commit, keeps the half that contains the change, and finds the first bad commit in about 9 builds. The same applies to feature flags (enable half of the suspect flags in a test cohort) or config values. Preconditions: a reliable reproduction or a strong signal from crash reporting per build, and a bug that stays present once introduced. Flaky crashes break monotonicity, so repeat each test or use crash rates from staged rollout cohorts instead of single runs. Afterwards, fix the cause and add a regression test so the bisect isn't needed again.

---

## Staff Engineer

### Q1. Design the timestamp lookup layer for a video player SDK used by many apps: seeking, captions and chapter markers.

**Answer**

Model every timed track (keyframes, caption cues, chapters, ad markers) as an immutable, sorted array of start times in a primitive type (milliseconds as `Long`), with a parallel array of payloads. Validate and sort when a track is loaded, and report invalid tracks as a metric rather than crashing the host app. Expose one tested search primitive, an upper-bound search returning "last item starting at or before t", and build seek, current caption and current chapter on top of it, so every lookup is O(log n) with no extra memory. During normal playback, cache the last result and check whether it's still valid before searching, which makes most ticks O(1); fall back to binary search on seeks and edits. Budget: lookups well under a millisecond on the slowest supported device, zero allocations per tick, and the main thread untouched by parsing (done in the background). Observability: count invalid tracks, seek latency percentiles and caption drift reports. Roll out behind a flag, comparing caption timing and seek latency between cohorts before making it the default.

---

### Q2. Design a process to calibrate the maximum on-device AI context length across a fleet of device tiers.

**Answer**

The target is the largest context length that meets a first-token latency SLO (say 800 ms at p90) and a memory budget on each device tier. Both latency and memory grow with context length, so "does length L violate the budget?" is monotonic, and a binary search on the answer over a range like 256..8,192 tokens needs about 13 probes per tier instead of hundreds. Each probe runs a benchmark several times on reference devices for each tier, reports p90 rather than one run to control noise, and checks memory headroom so the OS doesn't kill the app. Results become a remote-config table keyed by tier, with a safety margin below the measured limit. In production, collect real first-token latency and out-of-memory signals per tier, and if p90 exceeds the SLO, lower the limit through config without shipping a release. Re-run calibration for every model or runtime update, and roll new limits out gradually, watching latency and crash dashboards.

---

### Q3. A tiered fee table is served by remote config and searched on device. Design it for correctness, rollout and observability.

**Answer**

Correctness: represent slabs as strictly ascending lower bounds in integer minor units (paise) with one rate per slab, starting at zero, and look them up with an upper-bound search, so a boundary amount always belongs to the higher slab. Validate on the server before publishing and again on the device at load (sorted, no gaps, rates within allowed ranges); if validation fails, keep the last known good table, and never compute fees from an invalid one. Version every table, and send the version with each payment so the server can recompute and verify the fee; the server remains the source of truth, and the client result is only for display. Rollout: publish new tables to a small percentage of devices first, compare client-quoted fees with server-computed fees, and widen only when the mismatch rate is zero. Observability: track validation failures, table version distribution across the fleet, and client/server fee mismatches, with alerts on any mismatch. Unit tests should cover every boundary amount, one paisa below and above each boundary, and the largest supported amount.

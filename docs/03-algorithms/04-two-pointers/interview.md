# Two Pointers — Interview Questions

## Beginner

1. What is the two pointers technique?
2. How do you reverse an array in place?
3. How do you find two numbers in a sorted array that add up to a target?
4. How do you merge two sorted lists?
5. Why does two pointers usually need sorted data?

## Intermediate

1. Prove that the converging pair search can't miss a valid pair.
2. How do you remove elements from an array in place in O(n)?
3. Compare two pointers with a hash set for the pair-sum problem.
4. How do you find the elements common to two sorted lists, and what about duplicates?
5. Why is `removeAt` inside a loop slow on an `ArrayList`, and what should you use instead?

## Senior

1. How would you diff local and server data for offline sync using two pointers? What can go wrong?
2. How do you find all distinct triples that sum to a target, and what's the complexity?
3. Explain the three-way partition (Dutch national flag) and where it applies in a mobile app.
4. How would you merge pending local items with confirmed server items in a chat or payments timeline?
5. What are the risks of in-place two-pointer algorithms in UI code on Android, iOS, Flutter and React Native?

## Staff Engineer

1. Design a sync protocol that lets clients reconcile large catalogs in O(1) memory.
2. Design a reconciliation pipeline that merges and matches multiple sorted transaction sources.
3. How would you introduce "sorted by key" as a contract across client, server and data teams?

---

# Model Interview Answers

## Beginner

### Q1. What is the two pointers technique?

**Answer**

Two pointers means keeping two indexes into data and moving them in a coordinated way, so you can solve a problem in one pass instead of comparing every pair. The pointers can start at both ends and move inwards, move in the same direction (one reading, one writing), or walk two different lists side by side. Each move uses something you know about the data, often that it's sorted, to skip work. It typically turns O(n²) into O(n) with O(1) extra memory.

---

### Q2. How do you reverse an array in place?

**Answer**

Put one pointer at the first element and one at the last. Swap the two elements, move the left pointer right and the right pointer left, and repeat until they meet or cross. Each element is swapped once, so it takes n/2 swaps: O(n) time and O(1) extra space, with no second array.

---

### Q3. How do you find two numbers in a sorted array that add up to a target?

**Answer**

Start with one pointer at the smallest number and one at the largest, and add them. If the sum is too small, move the left pointer right to get a bigger number; if it's too big, move the right pointer left to get a smaller number; if it matches, you're done. Each step rules out one number for good, so it takes at most n − 1 steps, O(n), instead of checking all n²/2 pairs.

---

### Q4. How do you merge two sorted lists?

**Answer**

Keep a pointer at the front of each list. Compare the two front elements, copy the smaller one to the output and advance that list's pointer. When one list runs out, copy the rest of the other list. Every element is copied once, so merging lists of sizes n and m takes O(n + m) time. Taking from the first list on ties keeps the merge stable.

---

### Q5. Why does two pointers usually need sorted data?

**Answer**

The technique works by deciding which pointer to move based on a comparison, and that decision is only safe if the order tells you something. In a sorted array, if a sum is too big, every pair using the larger element is also too big, so you can skip it. In unsorted data, the next element could be anything, so skipping could miss the answer. The exceptions are in-place filtering and reversing, which don't depend on order.

---

## Intermediate

### Q1. Prove that the converging pair search can't miss a valid pair.

**Answer**

Suppose `a[left] + a[right] > target`. Any remaining partner for `a[right]` is `a[k]` with `left ≤ k < right`, and because the array is sorted, `a[k] ≥ a[left]`. So `a[k] + a[right] ≥ a[left] + a[right] > target`: no remaining pair containing `a[right]` can equal the target, and discarding it loses nothing. Symmetrically, if the sum is too small, no remaining pair containing `a[left]` works, since every partner is at most `a[right]`. Each step therefore removes an element that can't be in any solution, so if a solution exists, both of its elements are still in range when the pointers reach them. The search runs at most n − 1 steps.

---

### Q2. How do you remove elements from an array in place in O(n)?

**Answer**

Use a reader and a writer. The reader visits every element; when an element should be kept, copy it to the writer's position and advance the writer. At the end, the first `write` elements are the result, in their original order, and you truncate the rest. Each element is read once and written at most once: O(n) time, O(1) space. This is what Kotlin's `removeAll { }` on an `ArrayList`, Dart's `removeWhere` and Swift's `removeAll(where:)` do internally. Deduplicating a sorted array is the same pattern with the test "different from the last kept element".

---

### Q3. Compare two pointers with a hash set for the pair-sum problem.

**Answer**

A hash set solves it on unsorted data in O(n) average time: for each value v, check whether `target − v` was seen, then add v. It needs O(n) extra memory. Two pointers needs sorted data and runs in O(n) with O(1) memory; if the data isn't sorted, sorting first makes it O(n log n). In a Node benchmark on sorted data, two pointers was about 40× faster than the hash set, because it reads memory sequentially and allocates nothing. So: if the data is already sorted, or must be sorted anyway, use two pointers; if it's unsorted and memory is fine, use a hash set; if you need the original indexes, remember that sorting loses them unless you sort index pairs.

---

### Q4. How do you find the elements common to two sorted lists, and what about duplicates?

**Answer**

Walk both lists with one pointer each: if the elements are equal, output it and advance both; otherwise advance the pointer at the smaller element. That's O(n + m) time and O(1) extra space. With duplicates, decide the semantics first. Advancing both pointers on a match gives a multiset intersection (two 7s in each list produce two 7s). For a set intersection, skip over runs of equal values after each match. For a sync diff between ID lists, duplicates usually indicate a bug, so validate that IDs are unique.

---

### Q5. Why is `removeAt` inside a loop slow on an `ArrayList`, and what should you use instead?

**Answer**

An `ArrayList` stores elements in a contiguous array, so `removeAt(i)` shifts every later element one slot left to close the gap, which is O(n − i). Removing many elements one at a time repeats that shift, adding up to O(n²). On a laptop JVM, removing half of 100,000 elements this way took about 110 ms, versus about 0.3 ms for `removeIf`. Use `removeAll { predicate }` or `removeIf`, which compact the list with a reader/writer pass and truncate once, or build a new filtered list if the original must not change. The same applies to `splice` in JavaScript and `removeAt` in Dart.

---

## Senior

### Q1. How would you diff local and server data for offline sync using two pointers? What can go wrong?

**Answer**

Get both ID lists in the same sorted order: the local query uses `ORDER BY id` (free on an integer primary key), and the server returns IDs in ascending order. Walk them together: equal IDs exist on both sides (compare versions or update timestamps to find changed items), a smaller local ID is local-only, and a smaller server ID is server-only. It's O(n + m) with O(1) extra memory, and because it only needs the current element of each list, it can stream paged results. In a Node test with about 20,000 IDs per side, it took about 43 µs versus about 2.2 ms for a hash-set diff. What can go wrong: the two sides sort differently (string versus numeric IDs, or collation), duplicate IDs, data changing between pages (use a snapshot token or version), and deleted items that are absent rather than tombstoned. Guard with an explicit ordering contract, debug-build assertions that both lists are ascending, and metrics on sync anomalies.

---

### Q2. How do you find all distinct triples that sum to a target, and what's the complexity?

**Answer**

Sort the array. For each index `k`, run converging pointers on the part after `k`, looking for pairs that sum to `target − a[k]`. To avoid duplicate triples, skip a `k` whose value equals the previous one, and after each match move `left` and `right` past runs of equal values. Sorting is O(n log n) and the n inner walks are O(n) each, so the total is O(n²), versus O(n³) for checking every triple, with O(1) extra space beyond the output. For `[2, 3, 3, 4, 5, 6, 7]` and target 12, it finds (2, 3, 7), (2, 4, 6), (3, 3, 6) and (3, 4, 5). Use `Long` sums if values can be large.

---

### Q3. Explain the three-way partition (Dutch national flag) and where it applies in a mobile app.

**Answer**

It groups elements into three categories in one pass using three indexes: `low` (end of the first group), `mid` (next element to examine) and `high` (start of the last group). If `a[mid]` belongs to the first group, swap it with `a[low]` and advance both; if it belongs to the middle group, advance `mid`; if it belongs to the last group, swap it with `a[high]` and decrement `high` without advancing `mid`, because the swapped-in element hasn't been examined. It's O(n) time and O(1) space but not stable. Uses: grouping a payment batch into failed, pending and succeeded for a retry screen, ordering an upload queue as urgent, normal and background, and quicksort with many duplicate keys. If the UI needs the original order within groups, use a stable approach (three lists, or a stable sort by category) instead.

---

### Q4. How would you merge pending local items with confirmed server items in a chat or payments timeline?

**Answer**

Keep two sorted lists: pending items created on the device and confirmed items from the server, each ordered by time with a unique tie-breaker. Merge them with two pointers into the visible list in O(n + m) rather than concatenating and re-sorting. Remove a pending item as soon as its confirmed copy (matched by a client-generated ID or idempotency key) arrives, which needs a set of confirmed client IDs or a map. Be careful with clocks: device time and server time can disagree, so many apps place pending items after all confirmed ones, or use an estimated server time. Produce a new list for UI state instead of mutating in place, and let `DiffUtil`, SwiftUI or Flutter compute the minimal UI change. Test reordering, duplicates, retries and failed sends.

---

### Q5. What are the risks of in-place two-pointer algorithms in UI code on Android, iOS, Flutter and React Native?

**Answer**

In-place algorithms mutate the input, which conflicts with how UI frameworks detect changes. In React, mutating a state array means `setState` sees the same reference and may skip rendering; always copy and return a new array. Flutter's `ValueNotifier` compares values, so mutating the list it holds doesn't notify. On Android, mutating a list after handing it to `ListAdapter.submitList` corrupts `DiffUtil`'s comparison. In Swift, arrays are copy-on-write values, so in-place changes are safe for other owners but trigger a full copy if the buffer is shared, which hides an O(n) cost. Also beware of threading: an in-place compaction while another thread iterates the list causes crashes or `ConcurrentModificationException`. Use in-place algorithms on data the code exclusively owns (inside a ViewModel, a repository, or a background job), then publish an immutable snapshot.

---

## Staff Engineer

### Q1. Design a sync protocol that lets clients reconcile large catalogs in O(1) memory.

**Answer**

Make sorted order part of the protocol: every list endpoint returns items in ascending key order with a precisely defined comparison (numeric IDs, or byte-wise for strings), paged with a cursor that is the last key seen, and each item carries a version. The client keeps its local copy indexed by the same key, so it can stream local rows in order and walk them alongside server pages, classifying each key as unchanged, updated (version differs), server-only (download) or local-only (delete or upload, depending on ownership), holding only the current page in memory. Deletions are represented as tombstones for a retention period so clients that were offline can learn about them. Consistency comes from a snapshot token so all pages reflect one point in time. Budgets: sync of a 100,000-item catalog within a few seconds on a mid-range device, using bounded memory. Observability: items processed per sync, anomalies (out-of-order keys, duplicates), sync duration and failure rates. Roll out behind a flag with shadow comparison against the existing full-download sync.

---

### Q2. Design a reconciliation pipeline that merges and matches multiple sorted transaction sources.

**Answer**

Normalize every source (PayFlow ledger, acquirer reports, bank settlement files, UPI switch reports) into a common record with a canonical match key, integer amounts and currency. Sort each source by the match key, using an external merge sort when files exceed memory. Then do a k-way merge with a min-heap over the heads of all sources, grouping records with the same key, and classify each group: fully matched, amount mismatch, missing in some source, or duplicate. That's O(N log k) for N records across k sources, in bounded memory. Keep runs idempotent (keyed by settlement date and input checksums), checkpoint progress, and store unmatched items for a second fuzzy-matching pass (for example by amount and time window, using two pointers on amount). SLOs: completion before the settlement cut-off, and unexplained mismatches below a threshold. Observability: match rates per source, value of unmatched money, run time. Roll out by running in shadow mode beside the existing process until outputs agree.

---

### Q3. How would you introduce "sorted by key" as a contract across client, server and data teams?

**Answer**

Start with the cost of not having it: client-side re-sorting, O(n²) or memory-heavy diffs, and subtle bugs from mismatched ordering. Write a short standard: lists that clients diff or merge are returned in ascending key order, with the comparison rule specified (numeric, or byte-wise UTF-8 for strings, never locale-dependent), a unique tie-breaker, cursor-based pagination on the key, and version fields for change detection. Provide shared building blocks: a server pagination library that enforces ordering, client helpers for the sorted walk and merge on each platform, and contract tests that feed the same fixture to every implementation. Enforce it with API review checklists and automated checks that endpoint responses are sorted in staging. Migrate incrementally, starting with the sync endpoints that have the largest payloads, and measure sync time, memory and bug rates before and after.

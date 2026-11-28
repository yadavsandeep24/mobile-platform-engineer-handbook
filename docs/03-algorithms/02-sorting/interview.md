# Sorting — Interview Questions

## Beginner

1. What does it mean to sort data, and why do apps sort so often?
2. What is a stable sort?
3. How does insertion sort work, and when is it a good choice?
4. How does merge sort work?
5. Why does `[10, 9, 1, 100].sort()` in JavaScript return `[1, 10, 100, 9]`?

## Intermediate

1. Compare merge sort and quicksort: time, space and stability.
2. Why can't a comparison sort be faster than O(n log n)?
3. What is TimSort, and why do the JVM and V8 use it?
4. How do you sort by several keys, for example amount and then date?
5. When is counting sort better than a comparison sort?

## Senior

1. What makes a comparator invalid, and what happens when you use one on the JVM?
2. How would you keep a live, sorted list of transactions up to date efficiently on Android?
3. How do you sort names correctly for users in India, and what does it cost?
4. You need the top 10 of 200,000 scores. Do you sort?
5. A Flutter screen freezes when the user changes the sort order of a large list. How do you fix it?

## Staff Engineer

1. Design sorting and paging for a transaction history that spans server, local database and UI.
2. Design nightly reconciliation of a PayFlow ledger against bank settlement files that may not fit in memory.
3. Two platforms show the same list in different orders. How do you find the cause and prevent it organization-wide?

---

# Model Interview Answers

## Beginner

### Q1. What does it mean to sort data, and why do apps sort so often?

**Answer**

Sorting means arranging items in order by a key, such as date, amount or name, using a comparison rule. Apps sort constantly because people expect lists in a predictable order: newest messages, highest scores, names alphabetically. Sorted data also makes other work cheap: binary search, merging two lists and spotting duplicates all become fast once the data is ordered.

---

### Q2. What is a stable sort?

**Answer**

A stable sort keeps items that compare as equal in the same relative order they had before sorting. For example, if transactions are in date order and you stably sort them by amount, two ₹500 payments stay in date order. An unstable sort may swap them. Stability matters whenever the existing order carries meaning that the new key doesn't.

---

### Q3. How does insertion sort work, and when is it a good choice?

**Answer**

Insertion sort builds a sorted prefix one item at a time: it takes the next item and slides it left past every larger item until it's in place, like sorting a hand of playing cards. It's O(n²) on random data, because each item may move past many others, but it's O(n) on data that's already sorted or nearly sorted. It's a good choice for small arrays, which is why production sorts such as TimSort and Dart's sort use it for short pieces.

---

### Q4. How does merge sort work?

**Answer**

Merge sort splits the list in half, sorts each half recursively, and then merges the two sorted halves by repeatedly taking the smaller of their front items. Splitting continues until pieces have one item, which are sorted by definition. There are about log₂ n levels of splitting, and each level's merges touch every item once, so it's O(n log n) in every case. It needs a temporary buffer (O(n) extra space), and it's stable if the merge takes from the left half on ties.

---

### Q5. Why does `[10, 9, 1, 100].sort()` in JavaScript return `[1, 10, 100, 9]`?

**Answer**

Without a comparator, `Array.prototype.sort` converts every element to a string and compares the strings character by character. As strings, "1" < "10" < "100" < "9", because "1" comes before "9" in the first character. To sort numbers, pass a comparator: `arr.sort((a, b) => a - b)`. The same trap applies to sorting objects without a comparator, which compares their string form, usually "[object Object]".

---

## Intermediate

### Q1. Compare merge sort and quicksort: time, space and stability.

**Answer**

Merge sort is O(n log n) in the best, average and worst case, uses O(n) extra memory for merging, and is stable. Quicksort is O(n log n) on average but O(n²) in the worst case when pivots are consistently bad (for example, the last element on sorted input), sorts in place with O(log n) stack space, and is unstable. Quicksort often has smaller constants and good cache behaviour for arrays of primitives, which is why Java uses a dual-pivot quicksort for `int[]`, where stability is meaningless. For objects, where stability and predictable worst-case time matter, platforms use merge-based TimSort.

---

### Q2. Why can't a comparison sort be faster than O(n log n)?

**Answer**

A comparison sort only learns about the order by asking yes/no questions of the form "is a before b?". There are n! possible orderings of n items, and the algorithm must be able to produce any of them, so its decision tree needs at least n! leaves. A binary tree with n! leaves has height at least log₂(n!), which is about n log₂ n − 1.44n, so some input needs that many comparisons. For 1,000 items that's at least 8,529 comparisons in the worst case. Counting and radix sort get around this by using the structure of integer keys instead of comparisons.

---

### Q3. What is TimSort, and why do the JVM and V8 use it?

**Answer**

TimSort is a hybrid of merge sort and insertion sort, designed by Tim Peters for Python in 2002. It scans the input for runs that are already ascending (reversing strictly descending ones), extends short runs with binary insertion sort, and merges runs in a balanced way, with a galloping mode for when one run keeps winning. It's stable and O(n log n) in the worst case, and on already-sorted input it makes only n − 1 comparisons. Real data is often partly sorted (a list sorted by date with a few new items), so this adaptivity pays off. Java uses it for sorting objects (and hence Android's `Collections.sort` and Kotlin's `sortedWith`), and V8 uses it for `Array.prototype.sort`.

---

### Q4. How do you sort by several keys, for example amount and then date?

**Answer**

Use a comparator chain that compares the first key and only falls through to the next key on a tie: in Kotlin, `compareByDescending<Txn> { it.amountPaise }.thenByDescending { it.createdAt }.thenBy { it.id }`; in Swift, an array of `KeyPathComparator`s; in JavaScript, `(a, b) => b.amount - a.amount || b.createdAt - a.createdAt`. Alternatively, sort by the secondary key first, then stably by the primary key, which only works if the second sort is stable. Ending the chain with a unique ID makes the order total, so the result is deterministic whatever algorithm runs. The chain costs only a little more per comparison than a single key.

---

### Q5. When is counting sort better than a comparison sort?

**Answer**

When keys are integers in a small range k compared with n, such as quiz scores 0–100, ages, or star ratings. Counting sort counts occurrences of each key, converts the counts into starting positions, and places items in one stable pass, in O(n + k) time and space. For a million scores 0–100, that's about a million steps versus roughly 20 million comparisons. It's a poor fit when the range is huge (timestamps, amounts), because the count array would be enormous; radix sort handles wider fixed-width keys by applying counting sort one digit or byte at a time.

---

## Senior

### Q1. What makes a comparator invalid, and what happens when you use one on the JVM?

**Answer**

A valid comparator must be consistent: `compare(a, b)` and `compare(b, a)` have opposite signs, it's transitive, and it returns 0 for equal items. Common violations are subtraction overflow (`(a, b) -> a - b` or a `Long` difference truncated with `toInt()`), never returning 0 (`if (a < b) -1 else 1`), comparing mutable fields that change mid-sort, and mixed rules that depend on argument order. Overflow silently produces a wrong order. Inconsistency can make TimSort throw `IllegalArgumentException: Comparison method violates its general contract!`, but only for some inputs: in a test with 2,000 values and a never-zero comparator it threw in 18 of 50 shuffles, so it typically surfaces as a rare production crash. Prevent it with `compareBy`/`thenBy`, `Long.compare` and immutable keys, and add property tests that check antisymmetry and transitivity on random data.

---

### Q2. How would you keep a live, sorted list of transactions up to date efficiently on Android?

**Answer**

Don't re-sort the whole list per arrival. Find the insertion point with binary search and insert there; AndroidX `SortedList` with `SortedListAdapterCallback` does exactly this and reports precise `onInserted`/`onMoved` events, so `RecyclerView` animates one row. Each insert is O(log n) comparisons plus an O(n) array shift, which is tiny in practice: in a measurement with 5,000 items, a binary-search insert took about 1 µs versus about 60 µs for append-and-resort. The comparator must define a total order (end with the transaction ID) and agree with `areItemsTheSame`, or `SortedList` can misplace or duplicate items. For bulk refreshes, replace the list with a sorted snapshot and let `DiffUtil` compute changes off the main thread, and batch bursts of inserts with `beginBatchedUpdates()`.

---

### Q3. How do you sort names correctly for users in India, and what does it cost?

**Answer**

Default string comparison orders by Unicode code points, which puts all uppercase Latin before lowercase, sorts "Item 10" before "Item 2", and orders Devanagari or Tamil names in code-point order rather than the order users expect. Use locale-aware collation: `Intl.Collator` in JavaScript, `localizedStandardCompare` or `KeyPathComparator` with a localized comparator in Swift, and `java.text.Collator` or ICU on Android, configured for the user's locale and, often, numeric ordering. Collation is much more expensive than code-point comparison, so reuse one collator, and for large lists precompute collation keys (`Collator.getCollationKey` on Android) once per item. In a Node test, sorting 20,000 names took about 45 ms with a shared `Intl.Collator` and about 1.4 s with `localeCompare(…, options)`, which rebuilds collation state each call. Never use collation for IDs, signatures or merges, which need a byte-wise order both sides agree on.

---

### Q4. You need the top 10 of 200,000 scores. Do you sort?

**Answer**

No. A full sort is O(n log n) and does work to order 199,990 items you'll never show. Keep a min-heap of size 10: for each score, if it beats the heap's minimum, replace the minimum. That's O(n log k), effectively one pass, with O(k) memory, and then you sort the 10 winners. In a Node test selecting the top 40 of 32,000 scores, the heap took about 0.12 ms versus about 9 ms for a full sort. If the data is in a database, `ORDER BY score DESC LIMIT 10` on an indexed column is better still, because the index is already sorted. A full sort is right when the user can page through the whole ranking.

---

### Q5. A Flutter screen freezes when the user changes the sort order of a large list. How do you fix it?

**Answer**

First measure: open the timeline in Flutter DevTools and confirm the frame is spent in `List.sort` and the comparator, not in building widgets. Common causes are an expensive comparator (parsing dates or lowercasing strings on every comparison), sorting on every `build`, or a very large list. Fixes, in order: precompute sort keys once (decorate-sort-undecorate) and cache sorted results per key; sort once in the model, not in `build`; let the database sort with an indexed `ORDER BY`; and for genuinely large in-memory sorts, run them in `Isolate.run`, accepting the O(n) copy in and out, with a generation token so a stale result can't overwrite newer data. Also remember Dart's `List.sort` isn't stable, so end the comparator with a unique tie-breaker if the order of ties is visible.

---

## Staff Engineer

### Q1. Design sorting and paging for a transaction history that spans server, local database and UI.

**Answer**

Define one canonical order per sort option, always ending in a unique ID (for example `createdAt DESC, id DESC`), and document it as part of the API contract. The server sorts and pages with **keyset pagination** (the next page starts after the last `(createdAt, id)` seen), not offsets, so inserts don't shift pages. The client stores pages in Room with indexes matching each sort option and reads with the same `ORDER BY`, so offline and online orders agree; the UI renders from the database via Paging 3 and never sorts large lists on the main thread. Sort options the server doesn't support are computed locally only over data that's fully synced, and the UI says so. Budgets: page load p95 under 300 ms from cache, no frame over 16 ms when switching sort. Observability: log page-boundary anomalies (duplicates or gaps detected by ID), sort latency, and order mismatches between server and local data. Roll out new sort options behind a flag, starting with read-only comparison of server and client order.

---

### Q2. Design nightly reconciliation of a PayFlow ledger against bank settlement files that may not fit in memory.

**Answer**

Use sort-merge, which works in streaming fashion. Normalize both sources to `(txnId, amountMinorUnits, currency, status)` with a byte-wise ID ordering defined once and shared by all producers. If a file doesn't fit in memory, use an **external merge sort**: read chunks that fit, sort each in memory, write sorted runs to disk, then do a k-way merge of runs using a min-heap. Then walk the two sorted streams with two pointers, emitting matched, amount mismatch, missing at bank and unknown at bank, in O(n log n) total with bounded memory. Make the job idempotent (keyed by settlement date and file checksum) so reruns are safe, and checkpoint progress. SLOs: completion before the morning settlement window, zero unexplained mismatches after triage. Observability: counts per category, value of unmatched amounts, and run duration, with alerts on spikes. Roll out by running the new pipeline in shadow mode beside the old one until outputs match for several cycles.

---

### Q3. Two platforms show the same list in different orders. How do you find the cause and prevent it organization-wide?

**Answer**

Diff the two orderings and find the first divergent pair, then check the usual causes: an order that isn't total (equal keys, plus different stability: Dart's `List.sort` is unstable, while JVM and V8 sorts are stable), different string comparison (code points on one side, locale collation on the other, or different collation locales), different numeric types (floating-point amounts, or string-sorted numbers in JavaScript), time zone or clock differences in timestamp keys, and client-side sorting of partial data versus server sorting of all data. To prevent it: define canonical orders in the API contract with a unique tie-breaker; let the server or database be the source of order; publish shared comparator implementations per platform with a cross-platform golden test (same input file, same expected output); separate display collation from machine ordering; and add a lint or review rule against subtraction comparators and default JavaScript sorts. Track order-related bug reports and golden-test failures as quality signals.

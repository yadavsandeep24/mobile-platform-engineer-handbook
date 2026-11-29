# Prefix Sum — Interview Questions

## Beginner

1. What is a prefix sum array?
2. How do you compute the sum of a range using prefix sums?
3. Why does the prefix array usually start with 0 and have n + 1 entries?
4. What is the time complexity of building a prefix array and of each query?
5. Give two examples of prefix sums in mobile apps.

## Intermediate

1. How do you count subarrays whose sum equals k, and why does it work with negative numbers?
2. What is a difference array, and when would you use it?
3. How do 2D prefix sums (summed-area tables) work?
4. What happens to a prefix array when one value changes, and what are the alternatives?
5. What numeric pitfalls affect prefix sums?

## Senior

1. Compare prefix sums with a sliding window. When must you use prefix sums?
2. How would you implement weighted random selection, and what's the complexity?
3. How do you give `FlatList` or `RecyclerView` precise item offsets for variable-height rows?
4. How would you find the peak number of concurrent sessions from a day of start and end times?
5. When would you choose a Fenwick tree over a prefix array?

## Staff Engineer

1. Design the data pipeline behind a merchant dashboard that supports arbitrary date ranges.
2. Design a running balance system for a wallet that must stay correct under late and out-of-order transactions.
3. Design document chunking for an on-device RAG feature with strict token budgets.

---

# Model Interview Answers

## Beginner

### Q1. What is a prefix sum array?

**Answer**

A prefix sum array stores running totals of another array: entry i is the sum of the first i values. For daily study minutes `[30, 45, 0, 60]`, the prefix array is `[0, 30, 75, 75, 135]`. It's built in one pass, and once you have it, you can find the total of any range without adding the values again.

---

### Q2. How do you compute the sum of a range using prefix sums?

**Answer**

The sum of values from index l up to (but not including) index r is `prefix[r] − prefix[l]`. `prefix[r]` covers everything before r and `prefix[l]` covers everything before l, so subtracting leaves exactly the values in between. For example, with prefix `[0, 30, 75, 75, 135, 155]`, the sum of indexes 1 until 5 is `155 − 30 = 125`. It's one subtraction no matter how long the range is.

---

### Q3. Why does the prefix array usually start with 0 and have n + 1 entries?

**Answer**

The leading 0 represents the sum of zero elements. With it, the formula `prefix[r] − prefix[l]` works for every range, including ranges that start at index 0, where you subtract `prefix[0] = 0`. Without it, ranges starting at 0 need a special case, and special cases are where off-by-one bugs appear. The cost is one extra slot.

---

### Q4. What is the time complexity of building a prefix array and of each query?

**Answer**

Building it is O(n): one addition per value in a single pass. Each range query is O(1): two array reads and a subtraction. So q queries cost O(n + q) in total, compared with O(q × range length) if you add up each range separately. The array uses O(n) extra memory.

---

### Q5. Give two examples of prefix sums in mobile apps.

**Answer**

A dashboard with a draggable date range shows the total for the selected range on every drag; prefix sums of daily totals make each update a single subtraction. A payments statement shows a running balance next to each transaction, which is the prefix sum of signed amounts. Others include item offsets for lists with variable row heights, weighted random choices, and splitting documents into chunks by token count.

---

## Intermediate

### Q1. How do you count subarrays whose sum equals k, and why does it work with negative numbers?

**Answer**

A subarray from l to r sums to k exactly when `prefix[r] − prefix[l] = k`, that is, when some earlier prefix equals `prefix[r] − k`. So walk the array once, keeping a running prefix and a hash map from each prefix value to how many times it has occurred, starting with `{0: 1}`. At each step, add `seen[prefix − k]` to the count, then increment `seen[prefix]`. It's O(n) average time and O(n) space. It works with negative numbers because it never assumes anything about how the sum changes as a range grows; it only compares prefix values, unlike a sliding window, which needs sums to grow monotonically.

---

### Q2. What is a difference array, and when would you use it?

**Answer**

A difference array records changes instead of values: to add `delta` to every position in `[start, end)`, do `diff[start] += delta` and `diff[end] −= delta`. After all updates, a single prefix sum over `diff` gives the final value at every position. Each range update is O(1) and reading everything is O(n), versus O(range length) per update if you touched each position. Use it when you have many range updates followed by a read of all values: concurrent live classes per minute, active subscriptions per day, or seat bookings per row.

---

### Q3. How do 2D prefix sums (summed-area tables) work?

**Answer**

`S[r][c]` stores the sum of the rectangle from the top-left corner to row r and column c (exclusive), built as `S[r+1][c+1] = grid[r][c] + S[r][c+1] + S[r+1][c] − S[r][c]`. Any rectangle's sum is then `S[r2][c2] − S[r1][c2] − S[r2][c1] + S[r1][c1]`: subtract the strip above and the strip to the left, and add back the corner that was subtracted twice. Building is O(rows × columns) and each query is O(1). They're used for image filters (integral images, made famous by the Viola–Jones face detector), heatmaps and any grid with many rectangle queries.

---

### Q4. What happens to a prefix array when one value changes, and what are the alternatives?

**Answer**

Every prefix after the changed index includes that value, so all of them must be updated: O(n) per change. That's fine when changes are rare or n is small. When updates and queries are both frequent and n is large, use a Fenwick tree (binary indexed tree), which supports point updates and prefix queries in O(log n), or a segment tree, which also supports range updates and other aggregates such as minimum or maximum. A simple alternative for append-only data is to extend the prefix array at the end, which is O(1) per append.

---

### Q5. What numeric pitfalls affect prefix sums?

**Answer**

Overflow: running totals grow much faster than individual values, so a 32-bit `Int` of paise overflows at about ₹2.1 crore, which a busy merchant passes quickly. On the JVM it wraps silently to a negative number, and in Swift it traps; use `Long` or 64-bit `Int`. Floating-point cancellation: `prefix[r] − prefix[l]` subtracts two large, nearly equal doubles, so the result loses precision as the totals grow, even for short ranges. Use integer units (paise, minutes, milliseconds) and convert only for display. In JavaScript, integers are exact only up to 2⁵³, which is fine for paise but worth knowing.

---

## Senior

### Q1. Compare prefix sums with a sliding window. When must you use prefix sums?

**Answer**

Both handle contiguous ranges. A sliding window moves two pointers in one pass and keeps a running summary; it's O(n) with O(1) memory, works on streams, and is ideal for "every window of size k" or "shortest/longest window satisfying a condition" when sums grow monotonically, which means non-negative values. Prefix sums precompute running totals; they answer arbitrary range queries in O(1) after O(n) build and O(n) memory, and with a hash map they count or find runs with a given sum even when values are negative. You must use prefix sums when ranges are arbitrary queries (from a UI, an API), when values can be negative (refunds, score changes), or when you need counts of all qualifying ranges. Use a sliding window for streaming, fixed-size windows, and memory-constrained single passes.

---

### Q2. How would you implement weighted random selection, and what's the complexity?

**Answer**

Build prefix sums of the weights, where `prefix[i]` is the total weight of items 0 through i. Draw a random integer r in `0 until totalWeight`, and binary-search for the first index whose prefix is greater than r; that item is selected with probability `weight / total`. Building is O(n) and each pick is O(log n), with O(n) memory. Zero-weight items occupy empty slices and are never chosen; validate that weights are non-negative and the total is positive, and use 64-bit sums. If weights change often, a Fenwick tree supports both updates and sampling in O(log n); for many picks from fixed weights, the alias method gives O(1) per pick after O(n) setup. Inject the random generator so tests are deterministic.

---

### Q3. How do you give `FlatList` or `RecyclerView` precise item offsets for variable-height rows?

**Answer**

If row heights are known up front (from a fixed height per row type), build a prefix array of heights once per data change: `offsets[i]` is the total height of rows before i. In React Native, `getItemLayout(data, index)` returns `{ length: offsets[i + 1] − offsets[i], offset: offsets[i], index }`, which is O(1) and lets `scrollToIndex` jump without rendering earlier rows. Compute the array in `useMemo` and wrap the callback in `useCallback`. To go from a pixel offset back to a row, binary-search the prefix array: O(log n). On Android, `RecyclerView` measures rows itself, but the same prefix array helps restore exact scroll positions or implement custom layout managers. The approach only works if heights are truly known; if text wrapping makes heights unpredictable, measure them first or the list will jump.

---

### Q4. How would you find the peak number of concurrent sessions from a day of start and end times?

**Answer**

Use a difference array over the time buckets of the day (for example, 1,440 minutes): for each session, add 1 at its start minute and subtract 1 at its end minute (end exclusive). One prefix sum over the array gives the number of active sessions in each minute, and the maximum is the peak. That's O(s + T) for s sessions and T buckets, with O(T) memory. If timestamps are too fine-grained for buckets, sort all start and end events (with ends before starts at the same time, if ends are exclusive) and sweep with a running counter, which is O(s log s). This is how you size concurrent stream capacity for live classes, or payment session capacity for a sale.

---

### Q5. When would you choose a Fenwick tree over a prefix array?

**Answer**

When both updates and range queries are frequent and n is large enough that an O(n) rebuild per update shows up in a profile. A prefix array gives O(1) queries but O(n) updates; a Fenwick tree gives O(log n) for both, with the same O(n) memory. For example, a leaderboard where scores change constantly and you need "how many students scored between 70 and 80" uses a Fenwick tree over score buckets. For a dashboard of 730 daily totals with a few corrections per day, a prefix array is simpler and faster in practice. If you also need range updates or aggregates other than sums (minimum, maximum), use a segment tree.

---

## Staff Engineer

### Q1. Design the data pipeline behind a merchant dashboard that supports arbitrary date ranges.

**Answer**

Precompute at write time: as transactions settle, the server updates daily rollups per merchant (gross volume, refunds, fees, net) in integer minor units, and stores cumulative totals so any range is a subtraction of two rows. The API returns either rollups for the visible period or cumulative totals at the range boundaries; the client keeps a prefix array of daily values for the chart so every drag is O(1) locally, without network calls. Late corrections update the affected day's rollup and the cumulative totals after it (or the client rebuilds its prefix array when it receives a changed day), with a version number so clients know to refresh. Time zones are explicit: days are defined in the merchant's settlement time zone. SLOs: dashboard range updates under 16 ms on device, API p95 under 300 ms. Observability: rollup lag behind settlement, mismatches between rollups and raw ledger (checked nightly), and client errors. Roll out by computing rollups in shadow mode and comparing with raw-ledger queries before switching the dashboard over.

---

### Q2. Design a running balance system for a wallet that must stay correct under late and out-of-order transactions.

**Answer**

The ledger is the source of truth: an append-only list of signed entries in integer minor units, each with an idempotency key, an event time and a ledger sequence number assigned on commit. The balance shown to users is the prefix sum of committed entries in sequence order, maintained incrementally (`balance += amount` in the same database transaction as the insert), so it's never recomputed from scratch on the hot path. Late or out-of-order events don't rewrite history: they're appended with a new sequence number, and statements that order by event time compute running balances at read time with a window function, labelled as such. Periodic reconciliation recomputes balances from the full ledger and alerts on any difference. On the client, show the server's balance and mark pending local transactions separately, rather than computing a balance locally. Observability: reconciliation mismatches (target zero), duplicate idempotency keys rejected, and statement generation latency. Changes to balance logic roll out behind flags with dual computation and comparison.

---

### Q3. Design document chunking for an on-device RAG feature with strict token budgets.

**Answer**

Parse course notes into paragraphs (and sentences, for long paragraphs), and count tokens per unit once with the model's own tokenizer, at download or indexing time rather than at query time. Build a prefix array of token counts; each chunk boundary is a binary search for the last prefix within `start + budget`, so chunking a document is O(n log n) or O(n) with a moving pointer. Split units that exceed the budget on their own, and optionally overlap chunks by a few sentences to preserve context, budgeting for the overlap. Store chunk boundaries and embeddings, so retrieval at query time only fetches chunks, and the prompt builder uses the same token counts to fill the context window without re-tokenizing. Budgets: indexing in the background with bounded memory, and prompt assembly within a few milliseconds. Observability: chunk size distribution, retrieval hit rates and answer quality ratings. Roll out new chunking parameters with A/B tests on answer quality and latency.

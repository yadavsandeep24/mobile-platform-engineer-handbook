# Dynamic Programming — Interview Questions

## Beginner

1. What is dynamic programming?
2. Why is plain recursive Fibonacci slow, and how does DP fix it?
3. What is the difference between memoization and tabulation?
4. What is edit distance, and where is it used in apps?
5. Give two examples of dynamic programming in mobile development.

## Intermediate

1. What two properties does a problem need for DP to apply?
2. Walk through how you would design a DP solution from scratch.
3. How does the 0/1 knapsack DP work, and why does the loop direction matter?
4. How do you reduce the memory of a 2D DP table, and what do you lose?
5. Why can greedy fail on coin change while DP succeeds?

## Senior

1. How do list-diffing APIs such as `DiffUtil` and `CollectionDifference` relate to DP, and what makes them slow?
2. How would you implement typo-tolerant search that runs on every keystroke?
3. What does "pseudo-polynomial" mean, and why does it matter for payment amounts?
4. How do you test a DP implementation?
5. How would you decide between DP, greedy and backtracking for a new feature?

## Staff Engineer

1. Design auto-grading of short text answers with typo tolerance across many subjects and languages.
2. Design a "what changed" feature for documents and lists that works for both small and very large content.
3. Design a feature that optimizes a user's choices under a budget (storage, time or money) on device.

---

# Model Interview Answers

## Beginner

### Q1. What is dynamic programming?

**Answer**

Dynamic programming is a way to solve problems by breaking them into smaller subproblems, solving each subproblem once, storing its answer, and building bigger answers from the stored ones. It's useful when the same subproblems would otherwise be solved again and again. For example, the edit distance between two words is built from the distances between their shorter prefixes, which are stored in a table. It often turns an exponential-time recursion into a polynomial-time algorithm.

---

### Q2. Why is plain recursive Fibonacci slow, and how does DP fix it?

**Answer**

Plain recursion computes fib(n) by calling fib(n − 1) and fib(n − 2), and each of those calls their own two, so the same values are recomputed many times: fib(30) makes 2,692,537 calls even though there are only 31 distinct values. DP stores each value the first time it's computed (memoization), or computes them in order from fib(0) upwards in an array or two variables (tabulation). Either way each value is computed once, so the time becomes O(n).

---

### Q3. What is the difference between memoization and tabulation?

**Answer**

Memoization is top-down: you write the natural recursive function and add a cache, so each subproblem is computed the first time it's needed and looked up afterwards. Tabulation is bottom-up: you fill a table with loops, starting from the base cases, in an order where every value's inputs are already computed. Memoization computes only the states actually needed but uses recursion (which can overflow on long inputs); tabulation avoids recursion and makes it easy to keep only the parts of the table you still need.

---

### Q4. What is edit distance, and where is it used in apps?

**Answer**

Edit distance (Levenshtein distance) is the minimum number of single-character insertions, deletions and replacements needed to turn one string into another; "recieve" to "receive" is 2. It's computed with a DP table over prefixes of the two strings in O(n × m) time. Apps use it for typo-tolerant search, spell-check suggestions ("did you mean…?"), accepting near-miss answers in quizzes, and, at the word level, measuring speech recognition accuracy (word error rate).

---

### Q5. Give two examples of dynamic programming in mobile development.

**Answer**

When a `RecyclerView`'s `ListAdapter` receives a new list, `DiffUtil` computes the minimal insertions and removals between the old and new lists, solving a shortest-edit problem related to edit distance, so only changed rows animate; Swift's `difference(from:)` does the same. Typo-tolerant search uses edit distance to match "fotosynthesis" to "Photosynthesis". Others include choosing the most valuable downloads for limited storage (knapsack) and the fewest vouchers for a payment (coin change).

---

## Intermediate

### Q1. What two properties does a problem need for DP to apply?

**Answer**

Optimal substructure: an optimal solution is built from optimal solutions to its subproblems, so you can compute answers for small subproblems and combine them. Overlapping subproblems: the same subproblems appear many times, so storing their answers saves work. Edit distance has both: the best way to transform two strings uses the best ways to transform their prefixes, and the same prefix pairs come up repeatedly. Merge sort has optimal substructure but not overlap, so plain recursion (divide and conquer) is already efficient there.

---

### Q2. Walk through how you would design a DP solution from scratch.

**Answer**

First define the state: what information identifies a subproblem, such as "the first i letters of a and the first j letters of b", and check how many states there are. Second, write the recurrence: how a state's answer follows from smaller states, considering every possible last decision. Third, set base cases, such as empty prefixes. Fourth, choose an evaluation order in which every state is computed after the states it depends on (a topological order of the state graph), or use memoization to get it automatically. Fifth, decide how to recover the actual solution, not just its value, by storing choices or keeping the full table. Then estimate time (states × work per state) and memory, and test against brute force on small inputs.

---

### Q3. How does the 0/1 knapsack DP work, and why does the loop direction matter?

**Answer**

Let `best[w]` be the best total value achievable within capacity w using the items processed so far. For each item of size s and value v, update every capacity: `best[w] = max(best[w], best[w − s] + v)`, either skipping the item or taking it plus the best for the remaining capacity. It's O(n × W) time and O(W) space with one row. The inner loop must go from W down to s, so that `best[w − s]` still refers to the state before this item was considered; going upwards lets the same item be counted repeatedly, which solves the unbounded knapsack instead and gives values that are too high. To list which items were taken, keep the full 2D table or a table of choices.

---

### Q4. How do you reduce the memory of a 2D DP table, and what do you lose?

**Answer**

If each row only depends on the previous row, as in edit distance, LCS and knapsack, keep just two rows (or one, updated carefully) and swap them, reducing memory from O(n × m) to O(m). For two 5,000-character strings, that's about 40 KB instead of about 100 MB of 32-bit integers. What you lose is the ability to reconstruct the solution, because the choices made in earlier rows are gone. If you need the actual edits or items, keep the full table, a compact table of choices (one byte per cell), or use a divide-and-conquer approach such as Hirschberg's algorithm, which recovers the alignment in linear space at about twice the time.

---

### Q5. Why can greedy fail on coin change while DP succeeds?

**Answer**

Greedy always takes the largest coin that fits, which is optimal only for canonical coin systems like the rupee denominations. With coins 1, 7 and 10, greedy pays 14 as 10 + 1 + 1 + 1 + 1 (five coins), because taking 10 first leaves an awkward remainder. DP computes the fewest coins for every amount from 0 up: `best[a] = 1 + min(best[a − c])` over all coins c, so it considers taking 7 first and finds 7 + 7. It's O(k × amount) time and O(amount) space, and a second array of choices reconstructs which coins to use.

---

## Senior

### Q1. How do list-diffing APIs such as `DiffUtil` and `CollectionDifference` relate to DP, and what makes them slow?

**Answer**

Both compute a shortest edit script (insertions and removals) between two sequences, the same problem as edit distance or LCS. A plain DP table costs O(n × m), which is too much for long lists, so `DiffUtil` uses Eugene Myers' algorithm, which explores far fewer states when the lists are similar; its cost grows with the number of differences, and move detection adds extra work. Swift documents `difference(from:)` as O(n × m) worst case, faster when the collections share many elements. They get slow when lists are very different (a re-sort or a full replacement), when lists are long, and when comparison callbacks are expensive, since they're called many times. Mitigations: compare stable IDs in `areItemsTheSame`, run diffs off the main thread (`ListAdapter` does), avoid diffing wholesale changes, and page long lists.

---

### Q2. How would you implement typo-tolerant search that runs on every keystroke?

**Answer**

Define tolerance by word length (for example 0 edits for very short words, 1 for medium, 2 for long), and use Damerau–Levenshtein if swapped letters should count as one typo. Then avoid full edit distance: filter by length difference first, and compute a bounded distance that only fills a diagonal band of width 2k + 1 and stops when a whole row exceeds k. In a test over 5,000 lesson titles, that took about 1.4 ms per query versus about 8 ms for full edit distance, with identical results. For larger catalogs, add an index (words grouped by length or by character n-grams) so most words are never compared, debounce input, and run in a background isolate or thread. Rank exact and prefix matches above fuzzy ones, and measure search latency on low-end devices.

---

### Q3. What does "pseudo-polynomial" mean, and why does it matter for payment amounts?

**Answer**

An algorithm is pseudo-polynomial if its running time is polynomial in the numeric value of an input, not in the input's size in digits. Knapsack and subset-sum DPs are O(n × W) or O(n × amount): fast when amounts are small, but the work grows linearly with the amount's magnitude, so adding precision multiplies the cost. For payments, the same check over ₹1,00,000 needs about 100,000 table entries in rupees but about 10 million in paise, 100 times more. That's why such DPs often run in coarser units (rupees, or MB rather than KB for storage), sometimes followed by an exact verification, and why these problems remain NP-hard in general despite the DP.

---

### Q4. How do you test a DP implementation?

**Answer**

Compare it against a brute-force implementation (recursion over all choices) on many small random inputs: wrong states, wrong base cases, wrong loop order (like an upward knapsack loop) and off-by-one indexes all show up as mismatches. Add hand-worked examples with known answers (edit distance of "recieve" and "receive" is 2), edge cases (empty inputs, zero capacity, impossible amounts) and property checks (edit distance is symmetric, never exceeds the longer length, and is 0 only for equal strings). If the DP reconstructs a solution, verify the solution itself (the chosen items fit and sum to the reported value; applying the edits produces the target). Finally, benchmark at the maximum realistic size to confirm time and memory fit the device.

---

### Q5. How would you decide between DP, greedy and backtracking for a new feature?

**Answer**

Start with the objective and input sizes. If a greedy rule can be proven optimal (an exchange argument, or a known result like earliest-finish scheduling), use it: it's the simplest and fastest. If not, look for a DP: define the state and count the states; if the table fits the time and memory budget at realistic sizes (including the units of any numeric dimension), DP gives exact answers predictably. If the state space is too large or constraints don't decompose (complex scheduling), use backtracking with pruning and budgets for small inputs, or a solver or heuristic for large ones. Whichever you pick, test it against brute force on small inputs, and define what happens at the size limits.

---

## Staff Engineer

### Q1. Design auto-grading of short text answers with typo tolerance across many subjects and languages.

**Answer**

Normalize answers first (case, whitespace, Unicode normalization, optional accent folding per language), then check exact matches and teacher-provided alternatives. For near-misses, use Damerau–Levenshtein distance with a tolerance that scales with answer length and is configurable per question, computed with bounded DP for speed. Guard against accepting a different valid term by checking candidates against a course glossary: if the student's answer is itself a known term, it's wrong, not a typo. For languages with complex scripts, compute distance over grapheme clusters, not bytes. Return a confidence (exact, near-miss, rejected) so near-misses can show the correct spelling and borderline cases can go to teacher review. Metrics: override rates by teachers, appeal rates and grading latency. Roll out tolerance changes per subject with teacher feedback before making them defaults.

---

### Q2. Design a "what changed" feature for documents and lists that works for both small and very large content.

**Answer**

For ordered lists with stable IDs (lessons, transactions), diff by ID: a keyed comparison is linear, and moves are detected directly. For text without IDs, use a line-level diff based on Myers' algorithm, whose cost depends on the number of differences, with a prefix/suffix trim first to shrink the input. For very large documents, diff on the server or in a background worker, chunk by sections, and cap work, falling back to "section changed" summaries when differences are huge. Within changed lines, run a word or character diff to highlight edits. Store versions so diffs can be computed on demand rather than precomputed for every pair. Budgets: interactive diffs within a few hundred milliseconds; large diffs asynchronous with progress. Observability: diff sizes and latencies, and fallback rates. Ship the keyed path first, then text diffs for content types that need them.

---

### Q3. Design a feature that optimizes a user's choices under a budget (storage, time or money) on device.

**Answer**

Pin down the objective with product owners (maximize count, total value, or something else), because it determines the algorithm: count often has a provable greedy solution, while total value under a hard budget is a 0/1 knapsack. Choose units that keep the DP small (MB rather than KB, minutes rather than seconds, rupees rather than paise), keep the full table or a choices table so the selection can be explained, and run it off the main thread; for hundreds of items and a few thousand capacity units it takes well under a millisecond. Handle uncertainty explicitly, for example reserving headroom for storage estimates. Explain the result to the user ("these 5 lessons give the most value in 1 GB") and let them adjust. Test against brute force on small inputs and log chosen-versus-available metrics, and roll out with an experiment measuring whether users keep or override the suggestions.

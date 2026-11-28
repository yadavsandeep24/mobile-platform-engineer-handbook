# Backtracking — Interview Questions

## Beginner

1. What is backtracking?
2. What are the "choose, explore, unchoose" steps?
3. How is backtracking different from brute force?
4. How many subsets and permutations does a set of n items have?
5. Give two examples of backtracking in mobile apps.

## Intermediate

1. What is pruning, and what kinds of pruning are there?
2. How do you generate all subsets that sum to a target, and avoid duplicate results?
3. Why does the order in which you make choices matter so much?
4. What is the time and space complexity of backtracking?
5. When would you use dynamic programming instead of backtracking?

## Senior

1. How do you run a potentially long search safely in a mobile app?
2. Explain exam scheduling as graph coloring and how you'd solve it.
3. What common bugs appear in backtracking code, and how do you prevent them?
4. A feature that matches payments to invoices sometimes hangs. How do you fix it?
5. How would you combine an LLM with a backtracking solver for planning tasks?

## Staff Engineer

1. Design timetable generation for schools of very different sizes.
2. Design invoice-matching for a payments product at scale.
3. How do you decide whether a combinatorial feature should ship on device, on a server, or not at all?

---

# Model Interview Answers

## Beginner

### Q1. What is backtracking?

**Answer**

Backtracking is a way to search for solutions by building them one choice at a time. After each choice, it checks whether the partial solution can still lead somewhere valid; if not, it undoes the last choice and tries the next option. It explores the tree of possible choices depth-first and abandons whole branches as soon as they fail. It's used for puzzles, schedules and combinations that must satisfy constraints.

---

### Q2. What are the "choose, explore, unchoose" steps?

**Answer**

Choose means adding an option to the partial solution, such as including an invoice. Explore means recursively continuing the search with that choice in place. Unchoose means removing the option again after the recursive call returns, so the partial solution is back to how it was before trying the next option. Undoing changes on one shared structure is what keeps backtracking memory small.

---

### Q3. How is backtracking different from brute force?

**Answer**

Brute force generates every complete candidate and then checks whether it's valid. Backtracking checks partial candidates as it builds them, and discards a partial candidate (and every completion of it) as soon as it breaks a constraint. For example, if the first two exams already clash, it doesn't generate any schedule containing that clash. Both have exponential worst cases, but backtracking usually explores far fewer candidates.

---

### Q4. How many subsets and permutations does a set of n items have?

**Answer**

There are 2ⁿ subsets, because each item is either included or not: 5 items have 32 subsets, 20 items about a million, 30 items about a billion. There are n! permutations (orderings): 5! = 120, 10! = 3,628,800. These numbers explain why exhaustive search only works for small inputs and why backtracking needs pruning and limits.

---

### Q5. Give two examples of backtracking in mobile apps.

**Answer**

An EdTech app scheduling exams so that no student has two at the same time searches assignments of exams to slots and backtracks on clashes. A payments dashboard matching a lump-sum transfer to a combination of open invoices searches subsets of invoices that add up to the amount. Others include timetables, assembling a quiz with exact marks, and finding words that can be made from letter tiles.

---

## Intermediate

### Q1. What is pruning, and what kinds of pruning are there?

**Answer**

Pruning means stopping the exploration of a branch as soon as you can prove no solution lies below it. Feasibility pruning rejects choices that break a constraint right away, such as an invoice larger than the remaining amount or an exam slot already used by a conflicting exam. Bound pruning rejects branches that can't succeed even in the best case, such as when all remaining invoices together can't reach the target (cheap to check with precomputed suffix sums). Sorting the input, for example largest first, makes both kinds trigger earlier. In a test with 24 invoices, pruning cut the search from about 33.5 million nodes to about 139,000.

---

### Q2. How do you generate all subsets that sum to a target, and avoid duplicate results?

**Answer**

Sort the values, then recurse with a start index and the remaining amount: at each node, try each value from the start index onwards, recurse on the next index with the remaining amount reduced, and undo. Record a copy of the partial solution when the remaining amount is 0. Prune values larger than the remaining amount and branches whose remaining values can't reach it. To avoid duplicates when values repeat, skip a value at a node if it equals the previous value tried at that same node; equal values can still be combined from deeper nodes. The worst case is O(2ⁿ), and the number of solutions itself can be exponential, so cap the output.

---

### Q3. Why does the order in which you make choices matter so much?

**Answer**

A bad choice near the top of the tree can leave a huge subtree with no solution, and backtracking will explore all of it before it backs up to fix the early mistake. Choosing the most constrained variable first (the one with the fewest valid options) detects dead ends while the tree is still shallow, where a failure cuts away the most work, and trying the most promising values first finds solutions sooner. In a test, scheduling 50 exams in list order explored 50 million nodes without finding a schedule, while most-constrained-first found one in 51 nodes. Ordering doesn't change the worst case, but it often changes typical running time by orders of magnitude.

---

### Q4. What is the time and space complexity of backtracking?

**Answer**

Time is proportional to the number of nodes explored, which in the worst case is the size of the whole choice tree: O(2ⁿ) for subsets, O(n · n!) for permutations, O(kⁿ) for assigning n variables k values, times the cost of the checks at each node. Pruning reduces the typical count but not the worst-case bound. Space is O(depth) for the recursion and the shared partial solution, which is O(n), plus whatever the recorded solutions take, which can itself be exponential if you keep all of them.

---

### Q5. When would you use dynamic programming instead of backtracking?

**Answer**

When the problem has overlapping subproblems that can be indexed compactly. Subset sum with integer amounts is the classic case: instead of exploring combinations, a DP table records which totals are reachable using the first i items, in O(n × target) time, independent of how many combinations exist. Backtracking is better when you need the actual combinations (all or several of them), when constraints don't decompose into a small table (scheduling with many interacting rules), or when the target is too large for a table, such as amounts in paise. Often the best design uses DP to answer "is there a solution?" and backtracking guided by the table to list solutions.

---

## Senior

### Q1. How do you run a potentially long search safely in a mobile app?

**Answer**

Never on the UI thread: use `Dispatchers.Default` on Android, a Swift `Task`, `Isolate.run` in Flutter, or a native module or server in React Native. Make it cancellable: check `ensureActive()` or `Task.checkCancellation()` every few thousand nodes, and cancel when the screen closes or a new request arrives. Bound it: cap the input size in the product, add a node or time budget (for isolates, a node budget is the only way to stop), and decide what happens when it runs out (best solution so far, partial result, or a clear message). Use pruning and good ordering so the typical case is fast. Measure on low-end devices with realistic worst-case inputs, and log searches that hit their budgets.

---

### Q2. Explain exam scheduling as graph coloring and how you'd solve it.

**Answer**

Make each exam a node and connect two exams with an edge if any student takes both; then a schedule is an assignment of a slot (a color) to each node so connected nodes differ. Solve it with backtracking: repeatedly pick the unplaced exam with the fewest valid slots (ties broken by most conflicts), try each valid slot, recurse, and undo on failure, pruning immediately if any unplaced exam has no valid slot left. Graph coloring is NP-hard, so add a node or time budget and a fallback, such as reporting which exams couldn't be placed. For large instances, use a constraint solver on the server, and pre-check simple impossibilities, such as a group of exams that all conflict with each other and outnumber the slots.

---

### Q3. What common bugs appear in backtracking code, and how do you prevent them?

**Answer**

Forgetting to undo every piece of state changed on "choose" (a counter, a used flag, a set of diagonals), which leaks state into later branches. Recording the shared partial solution instead of a copy, so all recorded solutions end up identical or empty. Producing duplicate solutions when the input has equal values. Off-by-one start indexes that allow reusing an item or skip combinations. Missing base cases that let the recursion run past the end. Prevent them by writing choose and unchoose as a matched pair, copying on record, skipping equal options at the same node, and testing against a brute-force implementation on small random inputs, which catches nearly all of these.

---

### Q4. A feature that matches payments to invoices sometimes hangs. How do you fix it?

**Answer**

It's subset sum, which is exponential, and the hang appears when a customer has many open invoices. First, reproduce with the real input size and measure. Then fix it in layers: narrow the candidates (same customer, date window, invoices not larger than the payment), and enforce a maximum candidate count in the product. Sort descending and prune with suffix-sum bounds. Return only the first few matches. Run the search in the background with a time budget and cancellation, and show "too many possibilities, narrow the date range" when it's exceeded. Where amounts and totals allow, use a DP check for existence first. Log searches that hit limits to tune them, and prefer exact reference matching whenever the payment includes a reference.

---

### Q5. How would you combine an LLM with a backtracking solver for planning tasks?

**Answer**

Use each for what it's good at. The model turns a natural-language request into structured constraints (tasks, durations, blocked times, rules) and later explains the result. A deterministic backtracking solver, exposed as a tool, finds an assignment that provably satisfies the constraints, or reports which constraints conflict, which the model can then ask the user about. This avoids the model "hallucinating" a schedule that double-books a slot. Validate the model's structured output before solving, give the solver strict budgets because the model can produce large problems, and log the constraints and solver outcomes so failures can be traced to extraction or to genuinely impossible requests.

---

## Staff Engineer

### Q1. Design timetable generation for schools of very different sizes.

**Answer**

Model the problem explicitly: lessons with teachers, groups, durations and room requirements; hard constraints (no clashes, availability) and soft ones (spread subjects across the week). For small schools or single classes, an on-device backtracking solver with most-constrained-first ordering, forward checking and a time budget gives instant, offline results. Larger schools go to a server-side constraint solver with longer budgets, run as an asynchronous job with progress updates. Both report unsatisfiable constraints clearly ("Mr Rao is assigned 32 periods but available for 28"), and allow incremental changes without regenerating everything. Budgets: on-device results within a few seconds, server jobs within minutes. Observability: solve rates, time to solution and unsatisfiable-constraint reports by school size. Roll out the solver to a pilot group of schools, compare against existing timetables, and widen gradually.

---

### Q2. Design invoice-matching for a payments product at scale.

**Answer**

Most payments should be matched without search: require or extract references (virtual account numbers, UPI notes, invoice IDs) and match exactly, which is O(1) per payment. For the remainder, generate candidates by customer and date window, and score single-invoice matches first. Use bounded subset search (sorted, pruned, capped candidates and results, time budget) or DP for existence on server workers, producing a short ranked list of suggested combinations for a human to confirm, never auto-applying ambiguous matches to money. Record decisions to learn customer patterns, such as always paying the oldest invoices first, which can turn search into a greedy rule. SLOs: suggestions within seconds for the vast majority of payments. Observability: auto-match rate, suggestion acceptance, searches hitting limits. Roll out search suggestions in a read-only mode before letting users apply them.

---

### Q3. How do you decide whether a combinatorial feature should ship on device, on a server, or not at all?

**Answer**

Start with input size and the cost of failure. Measure the search on realistic and worst-case inputs, on the slowest supported device. If the product can cap inputs at a size that is consistently fast (with budgets as a safety net), ship on device for offline use and instant feedback. If inputs can be large or results must be optimal, use a server with specialized solvers, asynchronous jobs and progress reporting. If no approach is reliable within acceptable time, change the product: restrict the problem (fewer choices, simpler constraints), switch to a greedy or heuristic method with clear expectations ("a good schedule, not the best possible"), or keep a human in the loop. Whatever the choice, define the behaviour when the budget is exhausted before launch, and monitor how often it happens.

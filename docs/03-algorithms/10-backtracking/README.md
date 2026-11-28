# Chapter 34 – Backtracking

> **Volume 3 – Algorithms**
>
> *"Try something. If it can't work, undo it and try the next thing — and stop trying as early as you can."*

---

## 1. Introduction

A school pays PayFlow's merchant dashboard a single bank transfer of **₹1,000**, with no reference. The school has five open invoices: ₹500, ₹300, ₹200, ₹700 and ₹100. Which invoices does this payment cover?

<!-- diagram: diagrams/01-which-invoices.mmd -->
```mermaid
flowchart TB
    P["Bank transfer · ₹1,000"] --> Q["Open invoices<br/>₹500 · ₹300 · ₹200 · ₹700 · ₹100"]
    Q --> A["700 + 300"]
    Q --> B["700 + 200 + 100"]
    Q --> C["500 + 300 + 200"]
```

There's no formula for this. You have to **search**: pick an invoice, see what amount is still unaccounted for, pick another, and so on. When a choice leads nowhere (the remaining amount is negative, or the invoices left can't add up to it), you **undo** it and try a different one.

Doing that systematically finds every answer: ₹700 + ₹300, ₹700 + ₹200 + ₹100, and ₹500 + ₹300 + ₹200. The dashboard shows all three candidates, and the finance team picks the right one.

That's **backtracking**: build a solution step by step, and as soon as a partial solution can't be completed, back up and try the next option. It's a depth-first search ([Chapter 31](../07-dfs/README.md)) over a tree of **choices**, not over data.

With five invoices there are only 32 possible combinations, so even checking all of them is instant. But each extra invoice **doubles** the count. With 24 invoices, checking every combination meant visiting about 33.5 million nodes in a test; backtracking with good **pruning** found the same answers in about 139,000.

Backtracking is the standard tool for problems where you must choose a combination that satisfies constraints: timetables, exam schedules, quiz assembly, seating plans, puzzle solvers, word games and invoice matching. This chapter shows how it works, how to prune, how to order choices, and how to ship an exponential algorithm safely on a phone.

### Learning Objectives

After completing this chapter, you will be able to:

* Model a problem as a tree of choices and explore it with choose, explore, unchoose.
* Generate subsets, combinations and permutations, and constrained versions of each.
* Prune with feasibility checks and bounds, and order choices to fail fast.
* Explain why backtracking is exponential, and estimate how big inputs can get.
* Ship searches safely: input caps, node and time budgets, cancellation and background threads.
* Recognize when to use dynamic programming, greedy algorithms or a solver instead.

---

## 2. Why Was Backtracking Invented?

### The Problem: Combinatorial Search

Many problems ask you to pick a combination from a huge space: which subset of invoices sums to a payment, which assignment of exams to time slots avoids clashes, which arrangement of queens on a chessboard avoids attacks. The number of candidates grows exponentially: 2ⁿ subsets of n items, n! orderings, kⁿ ways to assign n exams to k slots.

### Origins

The term **backtrack** is attributed to the mathematician D. H. Lehmer in the 1950s. Robert Walker described backtracking as a general programming technique in 1960, and Solomon Golomb and Leonard Baumert's 1965 paper "Backtrack Programming" helped popularize it. Puzzles such as the **eight queens problem** (place eight queens on a chessboard so none attacks another), studied since the 19th century, became the classic teaching examples.

### Why Brute Force Fails

Brute force generates every complete candidate and then checks it. Backtracking checks **partial** candidates: as soon as a partial assignment breaks a constraint, every completion of it is discarded at once. If the first two exams already clash, there's no need to try the 6⁴⁸ ways to schedule the remaining 48.

Backtracking doesn't change the worst case (many of these problems are **NP-hard**, meaning no known algorithm solves every instance quickly), but good pruning and ordering often make real instances fast.

> **Clarification:** "Backtracking" describes the search strategy (extend, check, undo), not a data structure. Its implementation is almost always recursive DFS with a mutable partial solution.

---

## 3. Problem Statement

> **How do we search a huge space of combinations for ones that satisfy constraints, without generating every candidate?**

### EduVerse

* Generate a weekly timetable: teachers, rooms and classes without clashes.
* Schedule exams so no student has two at once (graph coloring).
* Assemble a quiz totalling exactly 20 marks, with at most two questions per topic.
* Spelling practice: find all words that can be made from a set of letter tiles.

### PayFlow

* Match a lump-sum transfer to a combination of open invoices.
* Find combinations of refunds that explain a settlement difference.
* Choose a set of payout batches that fits a daily limit exactly.
* Generate test combinations of payment options for QA.

### Engineering Challenge

| Application     | Choices | Constraint |
| --------------- | ------- | ---------- |
| Messaging App   | Group members per breakout room | Balanced sizes, no blocked pairs together |
| Video Streaming | Episodes for a playlist | Total length within a time limit |
| FinTech App     | Invoices for a payment | Sum equals the transferred amount |
| EdTech App      | Exam slots | No student has two exams at once |
| AI Assistant    | Study-plan sessions | Fit the student's calendar and rules |

Engineers must decide:

* How large can the input get, and is exhaustive search feasible at that size?
* Do we need all solutions, the first one, or the best one?
* What pruning rules and choice ordering make the search fail fast?
* What happens if the search runs too long: time limit, best-so-far, or a different algorithm?

---

## 4. Internal Working

### The Tree of Choices

Each level of the tree makes one decision. For invoice matching, level i decides whether invoice i is included:

<!-- diagram: diagrams/02-decision-tree.mmd -->
```mermaid
flowchart TB
    R["Start"] --> I1["Include 700"]
    R --> E1["Skip 700"]
    I1 --> I2["Include 500"]
    I1 --> E2["Skip 500"]
    E1 --> I3["Include 500"]
    E1 --> E3["Skip 500"]
    I2 --> X["… 2ⁿ leaves in total"]
```

A **partial solution** is a path from the root; a **complete solution** is a path to a leaf that satisfies every constraint.

### The Template: Choose, Explore, Unchoose

```
search(partial):
    if partial is complete:
        record it (or return it)
        return
    for each option for the next decision:
        if option is consistent with partial:     // prune early
            partial.add(option)                   // choose
            search(partial)                       // explore
            partial.removeLast()                  // unchoose
```

<!-- diagram: diagrams/03-choose-explore-unchoose.mmd -->
```mermaid
flowchart TB
    C["Choose · add an option to the partial solution"] --> E["Explore · recurse on what remains"]
    E --> U["Unchoose · remove it again"]
    U --> N["Try the next option"]
```

| Component | Role |
| --------- | ---- |
| Partial solution | The choices made so far (a list, an assignment array) |
| Options | What can be chosen next |
| Consistency check | Does this choice break a constraint already? |
| Goal test | Is the partial solution complete and valid? |
| Unchoose | Restores the state so the next option starts clean |

Using one mutable partial solution and undoing changes (rather than copying it at every step) keeps memory at O(depth).

### The Three Classic Shapes

| Shape | Tree | Count for n items |
| ----- | ---- | ----------------: |
| **Subsets** | Include or exclude each item | 2ⁿ |
| **Combinations** of size k | Choose items in increasing index order | n! / (k! (n − k)!) |
| **Permutations** | Choose any unused item for each position | n! |
| **Assignments** (k values per variable) | Choose a value for each variable | kⁿ |

### Pruning

**Pruning** cuts a branch as soon as it's certain no solution lies below it.

<!-- diagram: diagrams/04-pruning.mmd -->
```mermaid
flowchart TB
    B["Partial solution"] --> Q{"Can it still succeed?"}
    Q -->|"no · constraint broken<br/>or bound exceeded"| X["Cut the whole subtree"]
    Q -->|"yes"| K["Keep exploring"]
```

<!-- diagram: diagrams/08-bounds.mmd -->
```mermaid
flowchart TB
    P["Pruning"] --> C["Feasibility<br/>next item exceeds what remains"]
    P --> B["Bound<br/>everything left can't reach the target"]
    C --> S["Sort input so cuts happen early"]
    B --> S
```

For invoice matching:

* **Feasibility:** don't include an invoice larger than the amount still unaccounted for.
* **Bound:** if all remaining invoices together are less than the amount still needed, stop: precompute suffix sums so this check is O(1).
* **Ordering the input:** sorting invoices from largest to smallest makes both checks fire earlier, because big numbers exhaust the remaining amount quickly.

### Ordering Choices: Fail First

In constraint problems like scheduling, the order in which variables are assigned matters enormously. The **most constrained variable** heuristic (also called "minimum remaining values") always assigns next the variable with the fewest valid options left. If something is going to fail, it fails near the top of the tree, where a dead end cuts away the most work.

<!-- diagram: diagrams/09-ordering.mmd -->
```mermaid
flowchart TB
    Q{"Which exam to place next?"}
    Q -->|"in list order"| N["50 exams: no answer within<br/>50 million nodes"]
    Q -->|"fewest valid slots first"| M["50 exams: solved in 51 nodes"]
```

### How a Search Proceeds

<!-- diagram: diagrams/05-sequence.mmd -->
```mermaid
sequenceDiagram
    participant S as Search
    participant P as Partial solution
    S->>P: choose 700 (rem 300)
    S->>P: 500 too big, skip
    S->>P: choose 300 (rem 0)
    Note over P: solution 700 + 300
    S->>P: unchoose 300
    S->>P: choose 200 (rem 100)
    S->>P: choose 100 (rem 0)
    Note over P: solution 700 + 200 + 100
```

---

## 5. Search State Representation

### The Partial Solution

| Problem | Partial solution | Undo |
| ------- | ---------------- | ---- |
| Subsets / combinations | `ArrayList` of chosen items | `removeLast()` |
| Permutations | Array + `used` flags | Clear the flag |
| Assignments (scheduling) | Array `slot[exam]`, −1 for unassigned | Set back to −1 |
| Word building | `StringBuilder` | `deleteCharAt(length − 1)` |

Mutate one shared structure and undo, instead of creating a new list at each level: copying would add O(n) work and garbage per node, and backtracking visits many nodes. Copy only when **recording** a solution, because the shared structure keeps changing afterwards.

### Depth and the Stack

Recursion depth equals the number of decisions (n items, n exams), which is small: backtracking is only feasible for small n anyway. So stack overflow isn't the risk here ([DFS](../07-dfs/README.md#5-graph-representation)). The risk is **time**: the number of nodes can be astronomically larger than the depth.

### Output Size

Sometimes the answer itself is exponential. With 24 invoices in the test below, **21,686** different subsets matched the target. Returning all of them would be expensive no matter how good the pruning was. Production code usually returns the first solution, the best one, or a capped number of candidates.

### Runtime Caveats

| Runtime | Note |
| ------- | ---- |
| JVM / Android | Run on `Dispatchers.Default`; check `ensureActive()` periodically so cancellation works |
| Dart | A search on the UI isolate blocks frames; use `Isolate.run`, and pass a node budget because isolates can't be interrupted mid-computation |
| Swift | Use `Task` with `Task.checkCancellation()` in the loop |
| JavaScript / Hermes | One JS thread: a long search freezes the UI; cap nodes, chunk the work, or move it native |

---

## 6. Step-by-Step Execution

Match the ₹1,000 transfer to invoices ₹500, ₹300, ₹200, ₹700 and ₹100.

**Setup.** Sort descending: **[700, 500, 300, 200, 100]**. Suffix sums (everything from position i onwards): 1,800, 1,100, 600, 300, 100, 0.

**Step 1:** Root: remaining **1,000**. Option: take 700.

**Step 2:** Take **700** → remaining **300**. Next is 500: larger than 300, so it can't be taken. Skipping it is allowed (300 + 200 + 100 = 600 ≥ 300).

**Step 3:** Take **300** → remaining **0**. **Solution: 700 + 300.** Unchoose 300.

**Step 4:** Skip 300 (200 + 100 = 300 ≥ 300, still possible). Take **200** → remaining 100. Take **100** → remaining 0. **Solution: 700 + 200 + 100.** Unchoose back to the root.

**Step 5:** Skip 700 (500 + 300 + 200 + 100 = 1,100 ≥ 1,000). Take **500** → remaining **500**. Take **300** → remaining 200. Take **200** → remaining 0. **Solution: 500 + 300 + 200.**

**Step 6:** Pruned branches. With 500 and 300 taken (remaining 200), skipping 200 leaves only 100: **pruned**. With 500 taken (remaining 500), skipping 300 leaves 200 + 100 = 300 < 500: **pruned**. At the root, skipping both 700 and 500 leaves 300 + 200 + 100 = 600 < 1,000: **pruned**.

<!-- diagram: diagrams/06-trace.mmd -->
```mermaid
flowchart TB
    R["rem 1000"] --> A["take 700 · rem 300"]
    A --> A1["skip 500, take 300 · rem 0 ✓"]
    A1 --> A2["back: take 200, 100 · rem 0 ✓"]
    A2 --> B["back to root: skip 700"]
    B --> B1["take 500, 300, 200 · rem 0 ✓"]
    B1 --> B2["skip 500: the rest sums to 600 · pruned"]
```

**Result:** all **3** solutions, after visiting **11** nodes. Generating every subset of 5 invoices visits 63 nodes (2⁶ − 1), checking 32 complete subsets. A brute-force check of all 32 gives the same three solutions.

---

## 7. Time Complexity

| Problem | Worst-case nodes | Why |
| ------- | ---------------: | --- |
| All subsets of n | O(2ⁿ) | Two choices per item |
| All permutations of n | O(n · n!) | n! leaves, O(n) work to build or copy each |
| Combinations of size k | O(C(n, k) · k) | Each combination built and copied |
| Assign n variables k values | O(kⁿ) | k choices per variable |
| With pruning | Same worst case | Pruning helps typical inputs, not the theoretical bound |

### Why It's Exponential

The work grows with the number of nodes in the tree of choices, and that tree has a branching factor of at least 2 for n levels. Every item added multiplies the work rather than adding to it. That's the defining difference from the polynomial algorithms in earlier chapters.

### Measured

**Invoice matching** (all subsets summing to a target; Node 24, laptop):

| Invoices | Brute force: nodes, time | Pruned: nodes, time | Solutions |
| -------: | -----------------------: | ------------------: | --------: |
| 16 | 131,071 · ~0.9 ms | 3,155 · ~0.2 ms | 138 |
| 20 | 2,097,151 · ~13 ms | 39,510 · ~0.4 ms | 3,749 |
| 24 | 33,554,431 · ~201 ms | 138,591 · ~0.9 ms | 21,686 |

<!-- diagram: diagrams/07-growth.mmd -->
```mermaid
flowchart TB
    N16["16 items · 131,071 nodes"] --> N20["20 items · 2,097,151 nodes"]
    N20 --> N24["24 items · 33,554,431 nodes"]
    N24 --> P["Pruning: 3,155 · 39,510 · 138,591 nodes<br/>still exponential in the worst case"]
```

**Exam scheduling** (random conflict graphs, 6 slots):

| Exams | Assign in list order | Most constrained first |
| ----: | -------------------: | ---------------------: |
| 30 | 31 nodes | 31 nodes |
| 40 | 39,255 nodes · ~7 ms | 41 nodes · ~0.6 ms |
| 50 | no solution within a 50-million-node budget (~4.7 s) | 51 nodes · ~1 ms |

What this shows, honestly:

* Brute force grows 16× for every 4 extra invoices, exactly as 2ⁿ predicts.
* Pruning reduced the work by roughly 40× to 240× on these inputs, but it's still growing exponentially. Adversarial inputs can defeat it.
* For scheduling, the order of choices mattered more than anything else: on the 30-exam instance both found a solution immediately, but at 50 exams, list order got lost in a dead-end subtree, while most-constrained-first went almost straight to a solution.

> **Note:** These are single runs on random instances. Other instances can be much easier or much harder; that unpredictability is itself the lesson.

---

## 8. Space Complexity

| Part | Space | Notes |
| ---- | ----: | ----- |
| Partial solution | O(depth) | One shared, mutable structure |
| Recursion stack | O(depth) | depth = number of decisions (small) |
| Precomputed bounds (suffix sums) | O(n) | Make pruning O(1) |
| Recorded solutions | O(solutions × size) | Can be exponential: cap it |

---

## 9. Advantages and Risks

**Advantages:**

* Finds exact answers (all, first or best) for constraint problems with no clever formula.
* Simple, general template; constraints plug in as checks.
* Pruning and ordering can make real-world instances fast.
* O(depth) memory with a shared partial solution.

**Risks:**

* **Exponential worst case**: a small increase in input size can turn milliseconds into hours.
* **Unpredictable running time** across instances of the same size.
* **UI freezes** if run on the main thread or JS thread.
* **Exponential output** if all solutions are requested.
* **Bugs from missing "unchoose" steps**, which leak state between branches.
* **Duplicate solutions** when the input has duplicate values, unless equal options are skipped.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/**
 * Lazily yields every combination of [amounts] (in paise) that sums exactly to [target].
 * Prunes with a sorted order and suffix sums. Worst case exponential: take only what you need.
 */
fun invoiceMatches(amounts: List<Long>, target: Long): Sequence<List<Long>> = sequence {
    val sorted = amounts.sortedDescending()
    val suffix = LongArray(sorted.size + 1)
    for (i in sorted.indices.reversed()) suffix[i] = suffix[i + 1] + sorted[i]
    searchMatches(sorted, suffix, 0, target, ArrayList())
}

private suspend fun SequenceScope<List<Long>>.searchMatches(
    sorted: List<Long>, suffix: LongArray, i: Int, remaining: Long, chosen: ArrayList<Long>,
) {
    if (remaining == 0L) {
        yield(chosen.toList())                  // copy: chosen keeps changing afterwards
        return
    }
    if (i == sorted.size || suffix[i] < remaining) return   // bound: can't reach the target
    if (sorted[i] <= remaining) {               // feasibility
        chosen += sorted[i]                     // choose
        searchMatches(sorted, suffix, i + 1, remaining - sorted[i], chosen)   // explore
        chosen.removeAt(chosen.lastIndex)       // unchoose
    }
    searchMatches(sorted, suffix, i + 1, remaining, chosen)   // skip this invoice
}

fun main() {
    val invoices = listOf(500_00L, 300_00L, 200_00L, 700_00L, 100_00L)
    invoiceMatches(invoices, 1_000_00L).forEach { println(it.map { p -> p / 100 }) }
    // [700, 300]  [700, 200, 100]  [500, 300, 200]

    val firstOnly = invoiceMatches(invoices, 1_000_00L).firstOrNull()   // stops searching after one
    println(firstOnly)
}
```

What happens internally:

* `sequence { }` builds a lazy `Sequence`: the search runs only as far as the consumer pulls values. `firstOrNull()` stops the search after the first match, so callers choose "first", "first 10" or "all" without changing the algorithm.
* `searchMatches` is a `suspend` extension on `SequenceScope`, which is what lets a recursive function call `yield` from deep inside the search. The suspension is a cheap state-machine step, not a thread switch.
* Each yielded solution is a **copy** (`toList()`), because `chosen` is reused and will be modified by later branches.
* Amounts are `Long` paise; the suffix array makes the bound check O(1).

---

## 11. Dart Example

Scheduling exams so no student has two at once is **graph coloring**: exams are nodes, an edge joins exams that share a student, and slots are colors.

<!-- diagram: diagrams/10-exam-coloring.mmd -->
```mermaid
flowchart TB
    M["Maths"] ---|"shared students"| P["Physics"]
    P --- C["Chemistry"]
    M --- C
    C --- B["Biology"]
    B --> R["Slots: Maths 1, Physics 2,<br/>Chemistry 3, Biology 1"]
```

```dart
/// Assigns each exam a slot in 0..slots-1 so conflicting exams differ. Returns null if impossible.
/// Picks the most constrained exam next (fewest valid slots, then most conflicts).
List<int>? scheduleExams(List<Set<int>> conflicts, int slots) {
  final n = conflicts.length;
  final slotOf = List<int>.filled(n, -1);

  List<int> validSlots(int exam) => [
        for (var s = 0; s < slots; s++)
          if (conflicts[exam].every((other) => slotOf[other] != s)) s,
      ];

  bool search(int placed) {
    if (placed == n) return true;
    int? best;
    List<int> bestOptions = const [];
    for (var e = 0; e < n; e++) {
      if (slotOf[e] != -1) continue;
      final options = validSlots(e);
      if (options.isEmpty) return false; // dead end: prune this branch now
      if (best == null ||
          options.length < bestOptions.length ||
          (options.length == bestOptions.length && conflicts[e].length > conflicts[best].length)) {
        best = e;
        bestOptions = options;
      }
    }
    final exam = best!;
    for (final s in bestOptions) {
      slotOf[exam] = s; // choose
      if (search(placed + 1)) return true; // explore
      slotOf[exam] = -1; // unchoose
    }
    return false;
  }

  return search(0) ? slotOf : null;
}

void main() {
  // 0 Maths, 1 Physics, 2 Chemistry, 3 Biology
  final conflicts = [
    {1, 2}, // Maths shares students with Physics and Chemistry
    {0, 2},
    {0, 1, 3},
    {2},
  ];
  print(scheduleExams(conflicts, 3)); // [1, 2, 0, 1]
  print(scheduleExams(conflicts, 2)); // null: Maths, Physics and Chemistry all clash
}
```

* The most constrained exam (Chemistry, with three conflicts) is placed first; with 3 slots the result `[1, 2, 0, 1]` gives Maths slot 1, Physics 2, Chemistry 0 and Biology 1.
* "Any unplaced exam with no valid slot" is checked at every node, which prunes a branch the moment it becomes hopeless, not when the search finally reaches that exam.
* With 2 slots there's no solution, because Maths, Physics and Chemistry form a triangle of conflicts, each needing a different slot. The search proves it and returns `null`.
* The `!` on `best` is safe: when `placed < n`, at least one exam is unplaced, so the loop sets `best`.

---

## 12. Android Example

Generating a timetable can take milliseconds or minutes depending on the input. On Android, run it on a background dispatcher, make it cancellable, and give it a deadline:

<!-- diagram: diagrams/11-cancellation.mmd -->
```mermaid
flowchart TB
    S["Search on a background thread"] --> C{"Every N nodes:<br/>cancelled or over budget?"}
    C -->|"no"| S
    C -->|"yes"| R["Stop · return best so far<br/>or 'no answer in time'"]
```

```kotlin
class TimetableViewModel(private val solver: TimetableSolver) : ViewModel() {
    private val _state = MutableStateFlow<TimetableState>(TimetableState.Idle)
    val state: StateFlow<TimetableState> = _state
    private var job: Job? = null

    fun generate(input: TimetableInput) {
        job?.cancel()                                    // a new request replaces the old one
        job = viewModelScope.launch {
            _state.value = TimetableState.Working
            val result = withContext(Dispatchers.Default) {
                withTimeoutOrNull(3_000) { solver.solve(input) }   // null if it took too long
            }
            _state.value = when (result) {
                null -> TimetableState.TimedOut
                else -> TimetableState.Done(result)
            }
        }
    }
}

class TimetableSolver {
    private var nodes = 0L

    suspend fun solve(input: TimetableInput): Timetable? {
        nodes = 0
        return search(input, PartialTimetable.empty(input))
    }

    private suspend fun search(input: TimetableInput, partial: PartialTimetable): Timetable? {
        if (++nodes % 1_000 == 0L) currentCoroutineContext().ensureActive()   // honour cancellation
        if (partial.isComplete) return partial.toTimetable()
        val lesson = partial.mostConstrainedUnplacedLesson() ?: return null
        for (slot in partial.validSlotsFor(lesson)) {
            partial.place(lesson, slot)                   // choose
            search(input, partial)?.let { return it }     // explore
            partial.unplace(lesson)                       // unchoose
        }
        return null
    }
}
```

* `withTimeoutOrNull` cancels the coroutine after 3 seconds, but cancellation is cooperative: CPU-bound code must check. `ensureActive()` every 1,000 nodes throws `CancellationException` once the job is cancelled, unwinding the whole search.
* `viewModelScope` cancels the job when the screen is closed, so an abandoned search doesn't keep burning battery.
* `Dispatchers.Default` runs the search on a background thread pool sized for CPU work, keeping the main thread free.
* `PartialTimetable`, `TimetableInput` and `TimetableState` are app types; the pattern (background dispatcher, periodic `ensureActive()`, timeout, replace-on-new-request) is the reusable part.

---

## 13. Flutter Example

EduVerse assembles a quiz from a question bank: exactly 20 marks, at most two questions per topic. The search runs in a background isolate with a **node budget**, since an isolate can't be interrupted mid-computation:

```dart
import 'dart:isolate';

import 'package:flutter/foundation.dart';

class Question {
  const Question(this.id, this.topic, this.marks);
  final String id;
  final String topic;
  final int marks;
}

/// First set of questions totalling [target] marks with at most [perTopic] per topic,
/// or null if none was found within [budget] search nodes.
List<Question>? assembleQuiz(List<Question> bank, int target, {int perTopic = 2, int budget = 200000}) {
  final sorted = [...bank]..sort((a, b) => b.marks.compareTo(a.marks));
  final chosen = <Question>[];
  final topicCount = <String, int>{};
  var nodes = 0;

  bool search(int i, int remaining) {
    if (++nodes > budget) return false;
    if (remaining == 0) return true;
    if (i == sorted.length) return false;
    final q = sorted[i];
    if (q.marks <= remaining && (topicCount[q.topic] ?? 0) < perTopic) {
      chosen.add(q);
      topicCount[q.topic] = (topicCount[q.topic] ?? 0) + 1;
      if (search(i + 1, remaining - q.marks)) return true;
      chosen.removeLast();
      topicCount[q.topic] = topicCount[q.topic]! - 1;
    }
    return search(i + 1, remaining);
  }

  return search(0, target) ? chosen : null;
}

class QuizBuilder extends ChangeNotifier {
  List<Question>? quiz;
  bool busy = false;

  Future<void> build(List<Question> bank) async {
    busy = true;
    notifyListeners();
    quiz = await Isolate.run(() => assembleQuiz(bank, 20));
    busy = false;
    notifyListeners();
  }
}
```

* `Isolate.run` copies the question bank to a new isolate, runs the search there and copies the result back, so the UI isolate keeps rendering frames.
* The **node budget** is the only way to stop a runaway search in an isolate, so `assembleQuiz` returns `null` when it's exceeded, and the UI can offer to relax the constraints.
* Two pieces of state (`chosen` and `topicCount`) are changed on "choose" and both must be restored on "unchoose". Forgetting the second is a classic backtracking bug: later branches would see phantom topic counts.

---

## 14. iOS Example

EduVerse's spelling practice shows every word that can be made from a set of letter tiles. Backtracking builds candidate words letter by letter and prunes any prefix that no dictionary word starts with:

<!-- diagram: diagrams/12-prefix-prune.mmd -->
```mermaid
flowchart TB
    T["Tiles: A, E, T, R"] --> P1["'TE' is a prefix of 'TEAR' · continue"]
    T --> P2["'RT' starts no word · prune"]
    P1 --> W["'TEAR', 'RATE' … found"]
```

```swift
struct WordFinder {
    private let words: Set<String>
    private let prefixes: Set<String>

    init(dictionary: [String]) {
        let upper = dictionary.map { $0.uppercased() }
        words = Set(upper)
        var p = Set<String>()
        for w in upper {
            var prefix = ""
            for ch in w { prefix.append(ch); p.insert(prefix) }
        }
        prefixes = p
    }

    /// Words of at least `minLength` letters that can be built from `tiles` (each tile used once).
    func words(from tiles: [Character], minLength: Int = 3) -> [String] {
        var found = Set<String>()
        var used = [Bool](repeating: false, count: tiles.count)
        var current = ""

        func search() {
            if current.count >= minLength, words.contains(current) { found.insert(current) }
            for i in tiles.indices where !used[i] {
                current.append(tiles[i])                            // choose
                if prefixes.contains(current) {                     // prune dead prefixes
                    used[i] = true
                    search()                                        // explore
                    used[i] = false
                }
                current.removeLast()                                // unchoose
            }
        }

        search()
        return found.sorted()
    }
}

let finder = WordFinder(dictionary: ["rate", "tear", "tare", "art", "rat", "tea", "eat", "treat", "ear"])
print(finder.words(from: ["A", "E", "T", "R"]))
// ["ART", "EAR", "EAT", "RAT", "RATE", "TARE", "TEA", "TEAR"]
```

* Without pruning, 4 tiles give 64 ordered arrangements of 1 to 4 letters, and 8 tiles over 100,000; the prefix set stops each branch as soon as no word can start that way.
* `found` is a `Set`, because duplicate tiles (two E's) can build the same word along different paths.
* `search` is a nested function that captures `current`, `used` and `found`, mutating them in place. They're local to one call, so there are no threading concerns. "TREAT" isn't found: it needs two T's.
* A **trie** stores prefixes more compactly than a set of strings and walks one letter at a time without re-hashing the whole prefix ([Trie](../../02-data-structures/15-trie/README.md)).

---

## 15. React Native Example

A student books several tutoring sessions at once and wants to see possible combinations of non-overlapping slots. The hook enumerates combinations with backtracking, capped so the JS thread never stalls:

```ts
import { useMemo } from 'react';

export type Slot = { id: string; start: number; end: number }; // minutes since midnight

/** Up to `limit` combinations of `k` non-overlapping slots (start < end, end exclusive). */
export function slotCombinations(slots: readonly Slot[], k: number, limit = 50): Slot[][] {
  const sorted = [...slots].sort((a, b) => a.start - b.start);
  const out: Slot[][] = [];
  const chosen: Slot[] = [];

  const search = (i: number): void => {
    if (out.length >= limit) return; // cap the output: the count can be exponential
    if (chosen.length === k) {
      out.push([...chosen]); // copy, because chosen keeps changing
      return;
    }
    if (sorted.length - i < k - chosen.length) return; // not enough slots left: prune
    for (let j = i; j < sorted.length && out.length < limit; j++) {
      const last = chosen[chosen.length - 1];
      if (last && sorted[j].start < last.end) continue; // overlaps the previous choice
      chosen.push(sorted[j]); // choose
      search(j + 1); // explore
      chosen.pop(); // unchoose
    }
  };

  search(0);
  return out;
}

export function useSlotCombinations(slots: readonly Slot[], k: number): Slot[][] {
  return useMemo(() => slotCombinations(slots, k), [slots, k]);
}
```

* Sorting by start time means each new slot only has to be checked against the **last** chosen slot to rule out overlaps.
* Two prunes: stop when not enough slots remain, and stop everything once `limit` combinations are found.
* JavaScript has one thread for the UI logic; an uncapped search over many slots could freeze the app for seconds. The cap bounds the work for typical inputs. For heavy searches, run the solver in native code (a Turbo Module) or on the server.
* `useMemo` reruns only when the slots or k change; the results are plain arrays in the JS heap.

---

## 16. FinTech Example

### Invoice Matching in Production

Matching payments to invoices is **subset sum**, an NP-hard problem: no known algorithm is fast for every input. PayFlow's dashboard ships it safely with layers of limits:

* **Narrow the input first.** Only consider open invoices for that customer, within a date window, and exclude invoices larger than the payment. Twenty candidate invoices are tractable; two thousand are not.
* **Prune and order.** Sort descending and use suffix-sum bounds, as in the Kotlin example.
* **Cap results and time.** Return the first few matches (the dashboard shows at most five candidates) and stop after a time budget, telling the user "too many possibilities, please narrow the date range".
* **Prefer exact matches by reference** when available; search is the fallback.

<!-- diagram: diagrams/13-np-hard.mmd -->
```mermaid
flowchart TB
    H["NP-hard problem"]
    subgraph O["Practical options"]
        direction TB
        S["Small input · exact backtracking"]
        D["Small numeric totals · DP"]
        G["Large input · heuristics or solvers"]
        U["Product limits · cap the input"]
        S ~~~ D ~~~ G ~~~ U
    end
    H --> O
```

### When DP Is Better

If amounts are in whole rupees and the total is moderate (say up to ₹1,00,000), **dynamic programming** solves subset sum in O(n × total) time, independent of how many combinations exist ([Dynamic Programming](../12-dynamic-programming/README.md)). That's often faster and more predictable than backtracking, at the cost of memory proportional to the total. In paise, the total is 100× larger, so the choice depends on the units.

---

## 17. EdTech Example

| EduVerse situation | Backtracking model |
| ------------------ | ------------------ |
| Exam schedule without clashes | Graph coloring: exams = nodes, shared students = edges, slots = colors |
| Weekly timetable | Assignment: lesson → (slot, room), with teacher and room constraints |
| Quiz with exact marks and topic limits | Subset search with two pieces of state to undo |
| Spelling tiles | Permutations with prefix pruning |
| Seating plan keeping certain students apart | Assignment with "not adjacent" constraints |

For timetables, the techniques that matter most in practice are: place the **most constrained** lessons first (a teacher available only on Monday mornings), check constraints incrementally after every placement, and give the search a deadline with a clear fallback ("couldn't place 2 lessons; here's the rest"). Large schools usually need a dedicated constraint solver on a server; a phone can handle a class or a small department.

---

## 18. AI Example

### Let the Solver Solve

A student asks EduVerse's AI tutor: "Plan my revision for next week. I have exams on Tuesday and Friday, football on Wednesday evening, and I want at least two sessions per subject." A language model is good at understanding that request, but bad at guaranteeing every constraint holds: it may double-book Wednesday or forget a subject.

<!-- diagram: diagrams/14-llm-solver.mmd -->
```mermaid
flowchart TB
    U["Student: plan my exam week"] --> L["AI tutor gathers constraints"]
    L --> S["Backtracking solver<br/>exact, verifiable"]
    S --> L2["AI explains the schedule"]
```

The robust design splits the work:

* The model **extracts constraints** into a structured form (sessions needed, blocked times, deadlines).
* A deterministic **backtracking solver** (a tool the model calls) finds a schedule that provably satisfies them, or reports which constraints conflict.
* The model **explains** the result in friendly language and asks follow-up questions if the solver found no solution.

This pattern, "the model proposes and explains, exact algorithms verify", applies wherever correctness is checkable: timetables, budgets, invoice matches. The solver needs the same guardrails as any backtracking code (budgets, caps), because a model can pass it an unexpectedly large problem.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a calendar assistant that finds meeting times for several people, you would search slot combinations with pruning and a time budget, and fall back to "best partial" suggestions. |
| **Stripe** | If designing payment-to-invoice matching for business accounts, you would narrow candidates first, cap the search, and present a handful of candidate matches for a human to confirm. |
| **Razorpay** | If designing reconciliation of settlement differences, you would search for combinations of refunds and fees that explain a gap, with strict limits on candidate count and time. |
| **Nimbbl** | If designing QA tooling for checkout, you would generate combinations of payment methods, offers and devices by backtracking with constraints that skip invalid pairs. |
| **Paytm** | If designing a split-bill feature that suggests who paid for which items, you would use backtracking only for small groups and switch to simpler heuristics beyond them. |
| **Physics Wallah** | If designing exam scheduling for large batches, you would model it as graph coloring and assign the most constrained exams first. |
| **Teachmint** | If designing timetable generation for schools, you would run a constraint search on a server with deadlines and show which constraints couldn't be satisfied. |

---

## 20. Architecture Insight

Backtracking is the one algorithm in this volume that can take forever on inputs that look small. Architecture is about **containing** it.

<!-- diagram: diagrams/15-guardrails.mmd -->
```mermaid
flowchart TB
    G["Guardrails"]
    subgraph L["Limits"]
        direction TB
        A["Cap input size"]
        B["Node and time budget"]
        C["Background thread, cancellable"]
        D["Return best so far"]
        A ~~~ B ~~~ C ~~~ D
    end
    G --> L
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Exact vs fast | Backtracking: exact answers, unpredictable time | Heuristics or greedy: predictable time, maybe not optimal |
| All vs first solution | All: complete picture, exponential output | First or best: bounded output |
| Device vs server | Device: offline, instant for small inputs | Server: bigger budgets, specialized solvers |
| Hand-written vs solver | Own backtracking: small, no dependency | Constraint or ILP solver: far stronger pruning |

<!-- diagram: diagrams/16-alternatives.mmd -->
```mermaid
flowchart TB
    Q{"Overlapping subproblems?"}
    Q -->|"yes"| DP["Dynamic programming"]
    Q -->|"no"| G{"Greedy choice provably safe?"}
    G -->|"yes"| GR["Greedy"]
    G -->|"no"| BT["Backtracking with pruning<br/>or a constraint solver"]
```

How experienced teams apply this:

* **Cap the input** at a size you've measured, and enforce it in the product ("up to 20 invoices").
* **Budget the work** (nodes or time), make it cancellable, and keep it off the UI thread.
* **Order choices to fail fast** and prune with cheap bounds; these matter more than micro-optimizations.
* **Define the fallback** for when the budget runs out: best-so-far, partial results, or a server-side solver.
* **Check whether DP or greedy applies** before reaching for exhaustive search.

Experienced engineers ask:

> "What's the largest input this will ever see — and what happens when the search doesn't finish?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse lets a head teacher schedule up to 50 exams into 6 slots on a tablet, offline. Exams that share students can't be in the same slot. The first version assigns exams in list order with backtracking. It's instant for small schools, but a larger school reports that "Generate schedule" spins forever.

**Should the team:**

* **Option A** — Keep assigning exams in list order, and move the computation to a background thread so the UI doesn't freeze?
* **Option B** — Assign the most constrained exam first (fewest valid slots, ties broken by most conflicts), check for dead ends at every step, and add a node budget with a clear "couldn't find a schedule" fallback?

<!-- diagram: diagrams/17-scheduling-decision.mmd -->
```mermaid
flowchart TB
    S["Schedule 50 exams into 6 slots<br/>on the teacher's tablet"] --> D{"Search strategy?"}
    D -->|"Option A"| A["Assign exams in list order"]
    D -->|"Option B"| B["Most constrained exam first<br/>plus a node budget"]
    A --> AR["40 exams: 39,255 nodes<br/>50 exams: nothing in 50 million"]
    B --> BR["40 exams: 41 nodes<br/>50 exams: 51 nodes · ~1 ms"]
```

**Discussion:** Option A fixes the frozen screen but not the search. On random instances in a test, list order found a 30-exam schedule instantly, needed 39,255 nodes for 40 exams, and for 50 exams explored a 50-million-node budget (about 4.7 seconds on a laptop, longer on a tablet) without finding any schedule. A schedule existed: the search had made a bad early choice and was exhaustively exploring the dead subtree under it.

Option B places the hardest exams while they still have options, and notices immediately when any exam has none left. On the same instances it needed 41 nodes for 40 exams and 51 nodes for 50, about a millisecond. It doesn't change the worst case (graph coloring is NP-hard), so the node budget and the fallback message remain essential, but the typical case went from hopeless to instant.

Production teams choose **Option B**, and keep Option A's background thread too: the improvements are complementary. The broader lesson is that in backtracking, *which* choice you make next often matters far more than how fast you make it.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* Backtracking builds solutions step by step (choose, explore, unchoose) and abandons partial solutions that can't be completed.
* It's DFS over a tree of choices: 2ⁿ subsets, n! permutations, kⁿ assignments in the worst case.
* Pruning with feasibility checks and bounds cut invoice matching from ~33.5 million to ~139,000 nodes (24 invoices), but growth stays exponential.
* Ordering choices (most constrained first) mattered most: 50 exams went from no answer in 50 million nodes to 51 nodes.
* Use one mutable partial solution and undo changes; copy only when recording a solution; cap the number of solutions.
* Ship it with guardrails: input caps, node or time budgets, cancellation, background threads and a defined fallback.
* Consider DP, greedy algorithms or solvers before exhaustive search.

**Next chapters:** [Greedy](../11-greedy/README.md) · [Dynamic Programming](../12-dynamic-programming/README.md) · [DFS](../07-dfs/README.md)

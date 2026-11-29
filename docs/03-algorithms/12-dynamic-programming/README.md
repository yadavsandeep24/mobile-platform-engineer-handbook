# Chapter 36 – Dynamic Programming

> **Volume 3 – Algorithms**
>
> *"Never solve the same problem twice. Write the answer down, and build bigger answers from smaller ones."*

---

## 1. Introduction

EduVerse's quiz asks: "What process do plants use to make food from sunlight?" A student types **fotosynthesis**.

Marking that wrong would be harsh: the student clearly knows the answer. Marking every misspelling right would be too generous. EduVerse's rule is: accept an answer that's at most **two single-letter edits** away from the correct one, and show the correct spelling.

<!-- diagram: diagrams/01-typo.mmd -->
```mermaid
flowchart TB
    S["Student types 'fotosynthesis'"] --> D["Edit distance to 'photosynthesis' = 2<br/>replace f with p · insert h"]
    D --> A["Within the allowed 2 edits<br/>accept, and show the correct spelling"]
```

How many edits turn "fotosynthesis" into "photosynthesis"? Replace **f** with **p**, insert **h**: two. But a program needs to find the **minimum** number of edits between any two words, and there are many ways to line two words up.

A recursive definition is natural: the distance between two words depends on the distances between their shorter prefixes. But the plain recursion recomputes the same prefixes over and over. For two 12-letter words, a direct recursive implementation made about **377 million** calls and took about **1.9 seconds** in a test.

There are only 13 × 13 = 169 distinct pairs of prefixes. If each prefix pair's answer is computed **once** and written into a table, the whole computation is 169 small steps, and it took about **0.04 ms**.

That's **dynamic programming (DP)**: break a problem into overlapping subproblems, solve each subproblem once, store the answers, and build larger answers from smaller ones.

DP runs inside tools mobile engineers use daily: the list differ behind `RecyclerView`'s `DiffUtil` and Swift's `CollectionDifference`, typo-tolerant search, spell checking, text diffs, the "fewest vouchers" and knapsack problems where greedy fails ([Greedy](../11-greedy/README.md#21-design-decision-lab)), and the way speech-recognition accuracy is scored.

### Learning Objectives

After completing this chapter, you will be able to:

* Recognize the two properties that make DP work: optimal substructure and overlapping subproblems.
* Turn a problem into a DP: state, recurrence, base cases, evaluation order and reconstruction.
* Write DP top-down (memoization) and bottom-up (tabulation), and shrink memory with rolling rows.
* Solve edit distance, longest common subsequence, coin change and 0/1 knapsack.
* Explain how list-diffing APIs work and what makes them slow.
* Choose between DP, greedy algorithms and backtracking for a given problem.

---

## 2. Why Was Dynamic Programming Invented?

### The Problem: Multistage Decisions

Many problems are sequences of decisions, where each decision's best choice depends on later ones: which item to pack next, which letter to edit next, which route to take at each junction. Trying every sequence is exponential ([Backtracking](../10-backtracking/README.md)). Choosing greedily is fast but often wrong ([Greedy](../11-greedy/README.md)).

### Origins

Richard Bellman developed dynamic programming in the 1950s at the RAND Corporation, for optimizing multistage decision processes. His **principle of optimality** says that an optimal policy's remaining decisions must themselves be optimal for the state they start from, which is exactly optimal substructure. Bellman later wrote that he chose the name partly because "programming" then meant planning, and "dynamic" sounded impressive and hard to object to.

Many classic algorithms are dynamic programs:

* **Edit distance** was defined by Vladimir Levenshtein in 1965; the standard table algorithm is usually credited to Robert Wagner and Michael Fischer (1974).
* The **Viterbi algorithm** (Andrew Viterbi, 1967) finds the most likely sequence of hidden states, and is used in decoding and speech recognition.
* **Eugene Myers' difference algorithm** (1986), a refined search over the edit-distance problem, is the basis of tools like `diff` and of Android's `DiffUtil`.

### Why Plain Recursion Fails

<!-- diagram: diagrams/02-overlap.mmd -->
```mermaid
flowchart TB
    F5["fib(5)"] --> F4["fib(4)"]
    F5 --> F3a["fib(3)"]
    F4 --> F3b["fib(3) again"]
    F4 --> F2a["fib(2)"]
    F3a --> X["fib(30) by plain recursion:<br/>2,692,537 calls for 31 distinct values"]
```

The Fibonacci numbers are the standard demonstration: fib(n) = fib(n − 1) + fib(n − 2). Plain recursion calls fib(30) once, fib(29) once, fib(28) twice, fib(27) three times, and so on, for **2,692,537** calls in total, although there are only 31 distinct values to compute. Storing each value once turns exponential time into linear time.

> **Clarification:** "Dynamic programming" has nothing to do with dynamic languages or writing programs at runtime. It means solving a problem by systematically filling a table of subproblem answers.

---

## 3. Problem Statement

> **How do we solve optimization and counting problems whose subproblems overlap, without recomputing the same subproblem many times?**

### EduVerse

* Accept quiz answers within two typos (edit distance).
* Typo-tolerant search over thousands of lesson titles, on every keystroke.
* Choose the most valuable set of lessons for limited storage (0/1 knapsack).
* Show what changed between two versions of a lesson list (longest common subsequence).

### PayFlow

* Pay a loyalty amount with the fewest vouchers when denominations aren't canonical.
* Decide whether some subset of invoices can exactly match a payment (subset sum).
* Choose offers to apply within a cap to maximize the discount.
* Animate updates to a transaction list efficiently (list diffing).

### Engineering Challenge

| Application     | DP problem | Subproblem |
| --------------- | ---------- | ---------- |
| Messaging App   | List diff on new messages | LCS of prefixes of old and new lists |
| Video Streaming | Bitrate plan for a download | Best quality for the first k segments within a data budget |
| FinTech App     | Fewest vouchers / exact-match check | Best answer for every smaller amount |
| EdTech App      | Typo tolerance, download planning | Distance between prefixes; best value per capacity |
| AI Assistant    | Speech accuracy, sequence decoding | Edit distance over words; best path to each state |

Engineers must decide:

* What exactly is a subproblem (the **state**), and how many are there?
* Is the table small enough for the device's memory?
* Do we need only the best value, or the actual solution (which may need the full table)?
* Is there a simpler greedy rule that's provably optimal, making DP unnecessary?

---

## 4. Internal Working

### When DP Applies

<!-- diagram: diagrams/03-two-properties.mmd -->
```mermaid
flowchart TB
    P["Dynamic programming fits when"]
    subgraph B["both hold"]
        direction TB
        O["Optimal substructure<br/>the answer is built from<br/>answers to smaller subproblems"]
        V["Overlapping subproblems<br/>the same subproblems<br/>come up many times"]
        O ~~~ V
    end
    P --> B
```

* **Optimal substructure:** an optimal solution is built from optimal solutions to subproblems. The cheapest way to turn "recieve" into "receive" includes the cheapest way to turn some prefix of one into a prefix of the other.
* **Overlapping subproblems:** the same subproblems recur many times, so storing their answers pays off. (If subproblems never repeat, as in merge sort, plain recursion is already efficient: that's divide and conquer, not DP.)

### The DP Recipe

<!-- diagram: diagrams/05-recipe.mmd -->
```mermaid
flowchart TB
    S1["1 · Define the state"] --> S2["2 · Write the recurrence"]
    S2 --> S3["3 · Set base cases"]
    S3 --> S4["4 · Choose the evaluation order"]
    S4 --> S5["5 · Rebuild the answer from the table"]
```

| Step | Edit distance example |
| ---- | --------------------- |
| **State** | `D[i][j]` = edits to turn the first i letters of `a` into the first j letters of `b` |
| **Recurrence** | `D[i][j] = min(D[i−1][j] + 1, D[i][j−1] + 1, D[i−1][j−1] + (a[i] ≠ b[j]))` |
| **Base cases** | `D[i][0] = i` (delete everything), `D[0][j] = j` (insert everything) |
| **Order** | Row by row, left to right: every cell's inputs are above or to the left |
| **Answer** | `D[n][m]`; follow the choices back from it to recover the edits |

<!-- diagram: diagrams/06-edit-cell.mmd -->
```mermaid
flowchart TB
    U["D[i−1][j] + 1<br/>delete"] --> C["D[i][j] = minimum"]
    L["D[i][j−1] + 1<br/>insert"] --> C
    G["D[i−1][j−1] + 0 or 1<br/>match or replace"] --> C
```

The three options correspond to the three edits: **delete** a letter of `a`, **insert** a letter of `b`, or **replace** (free if the letters already match).

### Top-Down vs Bottom-Up

<!-- diagram: diagrams/04-memo-vs-tab.mmd -->
```mermaid
flowchart TB
    T["Top-down memoization"] --> TR["Recursion + cache<br/>computes only needed states"]
    B["Bottom-up tabulation"] --> BR["Loops fill a table<br/>no recursion, easy to shrink memory"]
    TR --> S["Same answers, same Big O"]
    BR --> S
```

| | Top-down (memoization) | Bottom-up (tabulation) |
| - | ---------------------- | ---------------------- |
| How | Write the recursion; cache each result the first time it's computed | Fill a table with loops, in dependency order |
| Computes | Only states actually needed | Every state in the table |
| Stack | Recursion depth (can overflow on long inputs) | No recursion |
| Memory savings | Hard | Easy: keep only the rows still needed |
| Best for | Sparse or irregular state spaces | Dense tables (strings, capacities) |

### DP as a Graph

Each state is a node, and "this state uses that state" is an edge. For DP to work, that graph must have **no cycles** (a DAG), and the table must be filled in a **topological order** of it ([Topological Sort](../09-topological-sort/README.md)). The critical-path calculation in that chapter is a DP over the dependency graph.

<!-- diagram: diagrams/09-dag-view.mmd -->
```mermaid
flowchart TB
    S["Each state = a node"] --> E["Each 'uses' relation = an edge"]
    E --> D["The graph must be acyclic"]
    D --> O["Evaluate in topological order<br/>each state after the states it uses"]
```

### Four Classic DPs

| Problem | State | Recurrence |
| ------- | ----- | ---------- |
| Edit distance | `D[i][j]` for prefixes | min of delete, insert, replace |
| Longest common subsequence | `L[i][j]` for prefixes | `L[i−1][j−1] + 1` if equal, else `max(L[i−1][j], L[i][j−1])` |
| Coin change (fewest coins) | `best[a]` for each amount | `1 + min(best[a − c])` over coins c |
| 0/1 knapsack | `best[w]` for each capacity | `max(best[w], best[w − size] + value)`, w descending |

<!-- diagram: diagrams/12-coin-change.mmd -->
```mermaid
flowchart TB
    A["best[0] = 0"] --> B["best[14] = 1 + min(best[13], best[7], best[4])"]
    B --> C["= 1 + min(4, 1, 4) = 2"]
    C --> R["Vouchers 7 + 7 · greedy would use 5"]
```

<!-- diagram: diagrams/11-knapsack.mmd -->
```mermaid
flowchart TB
    I["For each lesson (size s, value v)"] --> W["For w from capacity down to s"]
    W --> U["best[w] = max(best[w], best[w − s] + v)"]
    U --> R["Going downwards uses each lesson once<br/>O(n × capacity)"]
```

### How a Table Is Filled

<!-- diagram: diagrams/07-sequence.mmd -->
```mermaid
sequenceDiagram
    participant B as Base cases
    participant T as Table
    participant A as Answer
    B->>T: row 0 and column 0
    T->>T: fill row 1, left to right
    T->>T: fill row 2, using row 1
    T->>T: … each row uses the previous one
    T->>A: bottom-right cell = distance 2
```

---

## 5. DP Table Representation

### Choosing the Table

| State space | Representation |
| ----------- | -------------- |
| Dense grid (two strings) | 2D array, or a flat `IntArray` indexed `i × (m + 1) + j` |
| One dimension (amounts, capacities) | `IntArray` / `LongArray` |
| Sparse or irregular | `HashMap` memo keyed by the state |

Flat primitive arrays are compact and cache-friendly ([CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md)); a `HashMap<Pair<Int, Int>, Int>` memo is convenient but allocates an object per key.

### Rolling Rows

Edit distance's row i only reads row i − 1. Keeping just two rows reduces memory from O(n × m) to O(m), which matters when comparing long texts on a phone.

<!-- diagram: diagrams/10-rolling-rows.mmd -->
```mermaid
flowchart TB
    F["Full table · (n + 1) × (m + 1) cells"] --> O["Row i only reads row i − 1"]
    O --> R["Keep two rows and swap them"]
    R --> M["Memory O(m)<br/>the alignment can't be rebuilt from two rows"]
```

The trade-off: with only two rows you get the **distance**, but not the sequence of **edits**, because the choices are gone. Either keep the full table (or a table of choices) when you need the edits, or use a divide-and-conquer technique (Hirschberg's algorithm) to recover them in linear space.

### Table Size Is the Real Limit

DP replaces exponential time with time and memory proportional to the number of states:

| Problem | States | Example size |
| ------- | -----: | ------------ |
| Edit distance of two words | (n + 1)(m + 1) | 13 × 15 = 195 |
| Diff of two 10,000-line texts | ~10⁸ (full table) | Too big: use Myers' algorithm, which explores far fewer states when the texts are similar |
| Knapsack, 200 lessons, 2,000 MB | 200 × 2,001 (or 2,001 with one row) | Tiny |
| Knapsack in paise up to ₹1 lakh | 10⁷ per item | Large: use rupees or coarser units |

The units of the state matter: a knapsack over megabytes has 1,024 times fewer capacities than one over kilobytes.

### Runtime Caveats

| Runtime | Note |
| ------- | ---- |
| JVM / Android | `Array<IntArray>` is an array of row objects; a flat `IntArray` is one allocation |
| Dart | `List.filled` / `Int32List` for tables; deep recursive memoization can overflow the stack |
| Swift | `[[Int]]` rows are separate buffers; a flat `[Int]` with index arithmetic is faster |
| JavaScript / Hermes | `Int32Array` / `Float64Array` for tables; plain object memos are slow for large state spaces |

---

## 6. Step-by-Step Execution

Compute the edit distance from **recieve** (a common misspelling) to **receive**.

**Step 1: Base cases.** Row 0 is 0, 1, 2, … 7 (insert each letter of "receive"); column 0 is 0, 1, 2, … 7 (delete each letter of "recieve").

**Step 2: Fill row by row.** Each cell is the minimum of: the cell above + 1 (delete), the cell to the left + 1 (insert), the diagonal cell + 0 if the letters match or + 1 if not (match or replace).

**Step 3: The full table** (rows: prefixes of "recieve"; columns: prefixes of "receive"):

| | ε | r | e | c | e | i | v | e |
| - | -: | -: | -: | -: | -: | -: | -: | -: |
| **ε** | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| **r** | 1 | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| **e** | 2 | 1 | 0 | 1 | 2 | 3 | 4 | 5 |
| **c** | 3 | 2 | 1 | 0 | 1 | 2 | 3 | 4 |
| **i** | 4 | 3 | 2 | 1 | 1 | 1 | 2 | 3 |
| **e** | 5 | 4 | 3 | 2 | 1 | 2 | 2 | 2 |
| **v** | 6 | 5 | 4 | 3 | 2 | 2 | 2 | 3 |
| **e** | 7 | 6 | 5 | 4 | 3 | 3 | 3 | 2 |

**Step 4: Read the answer.** The bottom-right cell is **2**.

**Step 5: Rebuild the edits.** Walk back from the bottom-right, at each cell moving to whichever neighbour produced its value:

* "ve" matches "ve" (diagonal moves, cost 0).
* The 5th letter: "e" in "recieve" versus "i" in "receive": **replace** (cost 1).
* The 4th letter: "i" versus "e": **replace** (cost 1).
* "rec" matches "rec" (cost 0).

<!-- diagram: diagrams/08-trace.mmd -->
```mermaid
flowchart TB
    A["Prefix 'rec' matches · cost 0"] --> B["'i' vs 'e' · replace · cost 1"]
    B --> C["'e' vs 'i' · replace · cost 2"]
    C --> D["'ve' matches · total 2"]
    D --> N["With transpositions allowed<br/>swapping 'ie' would cost 1"]
```

So the minimum is two replacements: swap the "i" and "e". The table has 64 cells, each computed once from three neighbours.

> **Note:** Levenshtein distance counts a swap of adjacent letters as two edits. The **Damerau–Levenshtein** variant adds transposition as a single edit, giving 1 here, which suits typo tolerance better, because swapped letters are one of the most common typing mistakes.

---

## 7. Time Complexity

| Problem | Time | Space | Why |
| ------- | ---: | ----: | --- |
| Fibonacci (memoized) | O(n) | O(n), or O(1) with two variables | n states, O(1) each |
| Edit distance | O(n × m) | O(n × m), or O(m) with two rows | One cell per prefix pair, 3 inputs each |
| LCS | O(n × m) | O(n × m) | Same table shape |
| Coin change (k coins, amount A) | O(k × A) | O(A) | A states, k choices each |
| 0/1 knapsack (n items, capacity W) | O(n × W) | O(W) | Each item updates every capacity once |
| Bounded edit distance (≤ k) | O(k × n) | O(n) | Only a diagonal band of width 2k + 1 |

### Why DP Is Polynomial

The running time is **number of states × work per state**. The plain recursion's time grows with the number of **paths** through the subproblems, which is exponential; the DP's time grows with the number of **distinct** subproblems, which is polynomial here.

> **Note:** O(n × W) for knapsack is called **pseudo-polynomial**: it's polynomial in the numeric value W, not in the number of digits needed to write W. Doubling the capacity's precision (rupees → paise) multiplies the work by 100. That's why knapsack is still NP-hard in general, despite this DP.

### Measured

Two-word edit distance in Node 24 on a laptop:

| Input | Plain recursion | DP table |
| ----- | --------------: | -------: |
| "recieve" vs "receive" | 72,958 calls · ~0.8 ms | 64 cells · ~0.06 ms |
| Two 12-letter words | ~377 million calls · ~1.9 s | 169 cells · ~0.04 ms |

Adding five letters to each word multiplied the plain recursion's work about 5,000 times, while the DP's table grew from 64 to 169 cells.

---

## 8. Space Complexity

| Technique | Space |
| --------- | ----: |
| Full 2D table | O(n × m) |
| Two rolling rows | O(m) |
| 1D table (coins, knapsack) | O(A) or O(W) |
| Memoization map | O(states visited) plus recursion depth |
| Choices table for reconstruction | Same size as the full table, but can be bytes instead of ints |

Memory is usually what limits DP on mobile. A full table for two 5,000-character texts has 25 million cells: 100 MB as 32-bit integers. Two rows of the same need 40 KB.

---

## 9. Advantages and Risks

**Advantages:**

* Turns exponential recursion into polynomial time when subproblems overlap.
* Exact: gives the true optimum where greedy fails (knapsack, non-canonical coins).
* Systematic: state, recurrence, base cases, order, reconstruction.
* Tables can be reused for many queries (all amounts, all prefixes).

**Risks:**

* **Large tables**: time and memory grow with the state space; fine units (paise, kilobytes) blow them up.
* **Wrong state definition**: missing information in the state gives wrong answers that look plausible.
* **Wrong evaluation order**: reading a cell before it's computed.
* **0/1 vs unbounded mix-ups**: in knapsack, iterating capacity upwards lets an item be used many times.
* **Deep recursion** in top-down memoization on long inputs.
* **Over-engineering**: using DP where a provable greedy rule would do.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Levenshtein distance using two rolling rows. O(n·m) time, O(m) memory. */
fun editDistance(a: String, b: String): Int {
    var prev = IntArray(b.length + 1) { it }        // row 0: insert j letters
    var cur = IntArray(b.length + 1)
    for (i in 1..a.length) {
        cur[0] = i                                   // column 0: delete i letters
        for (j in 1..b.length) {
            val replace = prev[j - 1] + if (a[i - 1] == b[j - 1]) 0 else 1
            cur[j] = minOf(prev[j] + 1, cur[j - 1] + 1, replace)
        }
        val t = prev; prev = cur; cur = t            // the current row becomes the previous one
    }
    return prev[b.length]
}

/** Fewest vouchers that make [amount], and which ones; null if impossible. O(k × amount). */
fun fewestVouchers(denominations: IntArray, amount: Int): List<Int>? {
    val inf = Int.MAX_VALUE
    val best = IntArray(amount + 1) { if (it == 0) 0 else inf }
    val last = IntArray(amount + 1)                  // which voucher achieved best[a]
    for (a in 1..amount) {
        for (d in denominations) {
            if (d <= a && best[a - d] != inf && best[a - d] + 1 < best[a]) {
                best[a] = best[a - d] + 1
                last[a] = d
            }
        }
    }
    if (best[amount] == inf) return null
    val used = mutableListOf<Int>()
    var a = amount
    while (a > 0) { used += last[a]; a -= last[a] }  // rebuild the answer
    return used
}

/** Maximum total value of items fitting in [capacity] (each item at most once). O(n × capacity). */
fun knapsack(sizes: IntArray, values: IntArray, capacity: Int): Int {
    val best = IntArray(capacity + 1)
    for (i in sizes.indices) {
        for (w in capacity downTo sizes[i]) {        // downwards: item i used at most once
            best[w] = maxOf(best[w], best[w - sizes[i]] + values[i])
        }
    }
    return best[capacity]
}

fun main() {
    println(editDistance("recieve", "receive"))                         // 2
    println(editDistance("fotosynthesis", "photosynthesis"))            // 2
    println(fewestVouchers(intArrayOf(1, 7, 10), 14))                   // [7, 7]
    println(knapsack(intArrayOf(600, 500, 500, 300, 250, 200, 50, 20),
                     intArrayOf(60, 45, 45, 20, 18, 12, 5, 3), 1000))   // 90
}
```

What happens internally:

* `editDistance` allocates two `IntArray` rows once and swaps them, so a comparison allocates O(m) memory regardless of `a`'s length.
* `fewestVouchers` keeps a second array, `last`, recording the choice that produced each best value. Following it back from `amount` rebuilds the actual vouchers, which is the reconstruction step of the recipe. For {1, 7, 10} and 14 it finds 7 + 7, where greedy gives five vouchers.
* `knapsack` iterates capacities **downwards**, so `best[w − size]` still holds the value from before item i was considered, meaning each item is used at most once. Iterating upwards would solve the **unbounded** knapsack instead (items reusable), a classic bug. The example reproduces the Greedy chapter's download plan: 90 points.

---

## 11. Dart Example

EduVerse shows teachers what changed between two versions of a course outline. The **longest common subsequence** (LCS) identifies the lessons that stayed; everything else was inserted or removed:

```dart
/// Edit script turning [oldList] into [newList] via the longest common subsequence.
/// Lines start with '=' (kept), '-' (removed) or '+' (added). O(n·m) time and space.
List<String> diffLists(List<String> oldList, List<String> newList) {
  final n = oldList.length, m = newList.length;
  // lcs[i][j] = LCS length of oldList[i..] and newList[j..] (suffixes, filled from the end).
  final lcs = List.generate(n + 1, (_) => List<int>.filled(m + 1, 0));
  for (var i = n - 1; i >= 0; i--) {
    for (var j = m - 1; j >= 0; j--) {
      lcs[i][j] = oldList[i] == newList[j]
          ? lcs[i + 1][j + 1] + 1
          : (lcs[i + 1][j] >= lcs[i][j + 1] ? lcs[i + 1][j] : lcs[i][j + 1]);
    }
  }
  final script = <String>[];
  var i = 0, j = 0;
  while (i < n && j < m) {
    if (oldList[i] == newList[j]) {
      script.add('= ${oldList[i]}');
      i++;
      j++;
    } else if (lcs[i + 1][j] >= lcs[i][j + 1]) {
      script.add('- ${oldList[i++]}');
    } else {
      script.add('+ ${newList[j++]}');
    }
  }
  while (i < n) {
    script.add('- ${oldList[i++]}');
  }
  while (j < m) {
    script.add('+ ${newList[j++]}');
  }
  return script;
}

void main() {
  final before = ['Intro', 'Cells', 'Mitosis', 'Quiz 1', 'Summary'];
  final after = ['Intro', 'Cells', 'Meiosis', 'Mitosis', 'Summary', 'Quiz 1'];
  diffLists(before, after).forEach(print);
}
```

Output:

```
= Intro
= Cells
+ Meiosis
= Mitosis
- Quiz 1
= Summary
+ Quiz 1
```

* The table is filled over **suffixes**, from the bottom-right corner, so the edit script can then be produced by walking forwards from the start.
* The LCS has length 4 (Intro, Cells, Mitosis, Summary). "Quiz 1" moved, which a plain LCS reports as a removal plus an insertion; list-diffing APIs add a separate step to detect moves.
* O(n × m) memory is fine for course outlines with dozens of lessons. For long documents, production diff tools use Myers' algorithm, which does far less work when the two versions are similar.

---

## 12. Android Example

### What DiffUtil Is Doing

When a `ListAdapter` receives a new list, `DiffUtil` computes the minimal set of insertions and removals that turns the old list into the new one, so `RecyclerView` can animate just those rows. Its documentation says it uses **Eugene Myers' difference algorithm**, an efficient way to solve the same shortest-edit-script problem as the edit-distance and LCS tables above.

<!-- diagram: diagrams/13-diffutil.mmd -->
```mermaid
flowchart TB
    O["Old list"] --> D["Diff: longest common subsequence"]
    N["New list"] --> D
    D --> K["Kept items stay"]
    D --> R["Removed and inserted items animate"]
```

```kotlin
object TxnDiff : DiffUtil.ItemCallback<Txn>() {
    override fun areItemsTheSame(old: Txn, new: Txn) = old.id == new.id          // same row?
    override fun areContentsTheSame(old: Txn, new: Txn) = old == new             // needs rebinding?
}

class TxnAdapter : ListAdapter<Txn, TxnViewHolder>(TxnDiff) {
    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int) = TxnViewHolder.create(parent)
    override fun onBindViewHolder(holder: TxnViewHolder, position: Int) = holder.bind(getItem(position))
}

// adapter.submitList(newTransactions)   // the diff runs on a background thread
```

* `ListAdapter` (via `AsyncListDiffer`) runs the diff on a background thread and applies the result on the main thread.
* The documentation describes the cost as depending mainly on the **number of differences** (it's fast when the lists are similar), plus extra work if move detection is enabled. The comparison callbacks run many times, so `areItemsTheSame` must be cheap: compare stable IDs, not whole objects.
* Submitting a completely different list (for example, after changing the sort order) is the worst case for a diff. For such wholesale changes, it can be cheaper to submit the list and accept a full refresh.

---

## 13. Flutter Example

Typo-tolerant search over lesson titles runs on every keystroke. A **bounded** edit distance answers "is the distance at most k?" much faster than computing the exact distance: only cells within k of the diagonal can matter, and the computation can stop as soon as a whole row exceeds k.

<!-- diagram: diagrams/16-bounded.mmd -->
```mermaid
flowchart TB
    F["Full table: every cell"] --> B["Band of width 2k + 1 around the diagonal"]
    B --> E["Stop early when a whole row exceeds k"]
    E --> S["Same answers for 'is it within k?'<br/>far less work"]
```

```dart
import 'dart:math' as math;

import 'package:flutter/foundation.dart';

/// Returns the edit distance if it is at most [k], otherwise k + 1. O(k·n) time.
int boundedDistance(String a, String b, int k) {
  if ((a.length - b.length).abs() > k) return k + 1; // length alone rules it out
  final m = b.length;
  var prev = List<int>.generate(m + 1, (j) => j);
  var cur = List<int>.filled(m + 1, 0);
  for (var i = 1; i <= a.length; i++) {
    final lo = math.max(1, i - k), hi = math.min(m, i + k);
    cur.fillRange(0, m + 1, k + 1);
    cur[0] = i <= k ? i : k + 1;
    var rowMin = cur[0];
    for (var j = lo; j <= hi; j++) {
      final replace = prev[j - 1] + (a[i - 1] == b[j - 1] ? 0 : 1);
      final v = math.min(math.min(replace, prev[j] + 1), cur[j - 1] + 1);
      cur[j] = v > k + 1 ? k + 1 : v;
      if (cur[j] < rowMin) rowMin = cur[j];
    }
    if (rowMin > k) return k + 1; // every path already costs more than k
    final t = prev;
    prev = cur;
    cur = t;
  }
  return math.min(prev[m], k + 1);
}

class LessonSearch extends ChangeNotifier {
  LessonSearch(this._titles);
  final List<String> _titles;
  List<String> results = const [];

  void query(String text, {int maxTypos = 2}) {
    final q = text.toLowerCase().trim();
    results = q.isEmpty
        ? const []
        : [
            for (final t in _titles)
              if (t.toLowerCase().split(' ').any((w) => boundedDistance(q, w, maxTypos) <= maxTypos)) t,
          ];
    notifyListeners();
  }
}
```

* The length check rejects most words instantly: two words whose lengths differ by more than k can't be within k edits.
* The band (`lo` to `hi`) limits each row to 2k + 1 cells, and the early exit stops at the first row where every cell exceeds k.
* In a Node test over 5,000 titles, the bounded check took about **1.4 ms** per query versus about **8 ms** for full edit distance, with identical matches (and 20,000 random word pairs gave the same "within 2?" answer both ways).
* Calling it from a `TextField`'s `onChanged` is fine at this size; for much larger catalogs, debounce the input or move the search into an isolate.

---

## 14. iOS Example

Swift's standard library includes a list differ: `difference(from:)` returns a `CollectionDifference` of insertions and removals. Its documentation gives a worst case of O(n × m), with faster execution when the collections share many elements, the same behaviour as the DP and Myers-style diffs above.

```swift
let before = ["Intro", "Cells", "Mitosis", "Quiz 1", "Summary"]
let after = ["Intro", "Cells", "Meiosis", "Mitosis", "Summary", "Quiz 1"]

let diff = after.difference(from: before)
for change in diff {
    switch change {
    case let .insert(offset, element, _): print("+ \(element) at \(offset)")
    case let .remove(offset, element, _): print("- \(element) at \(offset)")
    }
}
print(before.applying(diff) == after)   // true

/// Most valuable lessons within a storage budget (0/1 knapsack), and which ones. O(n × capacity).
func planDownloads(sizesMB: [Int], values: [Int], capacityMB: Int) -> (value: Int, chosen: [Int]) {
    let n = sizesMB.count
    var best = [[Int]](repeating: [Int](repeating: 0, count: capacityMB + 1), count: n + 1)
    for i in 1...n {
        for w in 0...capacityMB {
            best[i][w] = best[i - 1][w]                                   // skip lesson i
            if sizesMB[i - 1] <= w {
                best[i][w] = max(best[i][w], best[i - 1][w - sizesMB[i - 1]] + values[i - 1])
            }
        }
    }
    var chosen: [Int] = []
    var w = capacityMB
    for i in stride(from: n, to: 0, by: -1) where best[i][w] != best[i - 1][w] {
        chosen.append(i - 1)                                              // lesson i was taken
        w -= sizesMB[i - 1]
    }
    return (best[n][capacityMB], chosen.reversed())
}

let plan = planDownloads(sizesMB: [600, 500, 500, 300, 250, 200, 50, 20],
                         values: [60, 45, 45, 20, 18, 12, 5, 3], capacityMB: 1000)
print(plan)   // (value: 90, chosen: [1, 2])
```

* `difference(from:)` requires `Equatable` elements; `inferringMoves()` on the result pairs removals and insertions of the same element into moves, like `DiffUtil`'s move detection.
* `planDownloads` keeps the **full** table (one row per lesson), because reconstruction needs to know, row by row, whether a lesson was taken. That's (n + 1) × (capacity + 1) integers: 9 × 1,001 here. With a single row you'd get the value 90 but not which lessons produce it.
* `[[Int]]` stores each row as a separate array buffer. For large tables, a flat `[Int]` indexed by `i * (capacity + 1) + w` is more cache-friendly.

---

## 15. React Native Example

PayFlow's loyalty checkout pays an amount with point vouchers of 1, 7 and 10. Greedy would pay 14 points with five vouchers; DP finds two. The table for every amount up to the user's balance is computed once and reused as the amount changes:

```ts
import { useMemo } from 'react';

/** best[a] = fewest vouchers for amount a (Infinity if impossible); last[a] = a voucher used. */
export function voucherTable(denoms: readonly number[], maxAmount: number) {
  const best = new Float64Array(maxAmount + 1).fill(Infinity);
  const last = new Int32Array(maxAmount + 1);
  best[0] = 0;
  for (let a = 1; a <= maxAmount; a++) {
    for (const d of denoms) {
      if (d <= a && best[a - d] + 1 < best[a]) {
        best[a] = best[a - d] + 1;
        last[a] = d;
      }
    }
  }
  return { best, last };
}

export function useVoucherPlan(denoms: readonly number[], balance: number, amount: number): number[] | null {
  const table = useMemo(() => voucherTable(denoms, balance), [denoms, balance]); // once per balance
  return useMemo(() => {
    if (amount < 0 || amount > balance || !Number.isFinite(table.best[amount])) return null;
    const used: number[] = [];
    for (let a = amount; a > 0; a -= table.last[a]) used.push(table.last[a]);
    return used;
  }, [table, amount, balance]);
}
```

* The table answers every amount from 0 to the balance, so changing the amount (as the user edits the cart) is a cheap reconstruction, not a new DP. `useMemo` recomputes the table only when the denominations or balance change.
* Typed arrays (`Float64Array` for `Infinity`, `Int32Array` for choices) keep the table compact in the JS heap. For a balance of 10,000 points and 3 denominations, building it is 30,000 steps.
* Using `Infinity` for "impossible" makes `best[a − d] + 1` work without special cases, since `Infinity + 1` is still `Infinity`.

---

## 16. FinTech Example

### Where Greedy Fails, DP Is Exact

* **Fewest vouchers or tokens** with non-canonical denominations: coin-change DP, as in the React Native example.
* **Can a payment be explained by some subset of invoices?** Subset-sum DP over the amount: `reachable[x]` is true if some subset sums to x. For amounts in whole rupees up to a few lakh, it's fast and gives a definite yes or no, which backtracking can then use to list candidates ([Backtracking](../10-backtracking/README.md#16-fintech-example)).
* **Maximizing discount from offers with a cap**: a knapsack where the cap is the capacity and each offer has a "cost" against it.

### Mind the Units

DP tables are indexed by amounts, so their size depends on the units. The same subset-sum check over ₹1,00,000 needs 100,001 entries in rupees but 10,000,001 in paise. Since invoices are usually whole rupees, or can be checked first in rupees and then verified exactly, choosing the coarser unit makes the DP 100 times smaller and faster.

### Reconciliation Diffs

Comparing two versions of a settlement report row by row (which rows were added, removed, unchanged) is the LCS/diff problem from the Dart example. For large files keyed by transaction ID, the sorted two-pointer diff ([Two Pointers](../04-two-pointers/README.md#4-internal-working)) is simpler and linear; LCS is for ordered data without unique keys.

---

## 17. EdTech Example

| EduVerse situation | DP |
| ------------------ | -- |
| Accept answers within 2 typos | Edit distance (Damerau–Levenshtein for swapped letters) |
| Search lessons tolerant to typos | Bounded edit distance per word |
| Most valuable lessons for storage | 0/1 knapsack over megabytes |
| Most study value in a 60-minute session | Knapsack over minutes |
| What changed in a course outline | Longest common subsequence |
| Earliest finish of a dependency chain | DP over a DAG in topological order |

**A note on fairness.** Typo tolerance should depend on word length: allowing 2 edits on a 4-letter answer accepts many wrong words ("cell" → "call", "bell", "tell"). A common rule is 0 edits for very short words, 1 for medium and 2 for long ones, and for short answers, accepting only near-matches that aren't themselves valid answers to the question.

---

## 18. AI Example

### Word Error Rate

Speech recognition (on-device dictation, a spoken-answer feature) is commonly evaluated with **word error rate**: the edit distance between the recognized words and a reference transcript, counted over **words** instead of letters, divided by the number of reference words.

<!-- diagram: diagrams/14-wer.mmd -->
```mermaid
flowchart TB
    R["Reference<br/>the mitochondria is the<br/>powerhouse of the cell"] --> E["Word-level edit distance"]
    H["Heard<br/>the mitochondria is a<br/>powerhouse of cell"] --> E
    E --> W["2 edits ÷ 8 words<br/>= 25% word error rate"]
```

For the reference "the mitochondria is the powerhouse of the cell" (8 words) and the recognized "the mitochondria is a powerhouse of cell", the word-level edit distance is 2 (replace "the" with "a", delete "the"), so the WER is 2 / 8 = **25%**. The same `editDistance` code works with lists of words instead of characters.

### Decoding Sequences

The **Viterbi algorithm** finds the most likely sequence of hidden states (for example, words given audio frames, or tags given words) with a DP over time steps: the best path to each state at time t is built from the best paths at time t − 1. It's a classic DP, used historically in speech recognition with hidden Markov models and still common in sequence labelling and error-correcting codes.

### Spelling Correction for Prompts

Before a student's question goes to the tutor model, EduVerse can correct obvious misspellings of course terms using bounded edit distance against the course glossary, which improves retrieval of the right notes, at a cost of microseconds per word.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing typo-tolerant search inside an app, you would combine a length filter with bounded edit distance so each keystroke stays within a frame budget. |
| **Stripe** | If designing a "can these invoices explain this payment?" check, you would run a subset-sum DP in whole currency units before listing candidate combinations. |
| **Razorpay** | If designing a transaction list that updates live, you would rely on a list diff keyed by stable IDs, so only changed rows animate. |
| **PhonePe** | If designing loyalty redemptions with arbitrary voucher values, you would use coin-change DP instead of largest-first, which fails for non-canonical sets. |
| **Juspay** | If designing offer stacking with a total cap, you would model it as a knapsack and choose units that keep the table small. |
| **Physics Wallah** | If designing auto-graded short answers, you would accept near-misses by Damerau–Levenshtein distance scaled to answer length. |
| **Teachmint** | If designing a "what changed" view for curriculum edits, you would compute an LCS-based diff of the ordered lesson list. |

---

## 20. Architecture Insight

Dynamic programming is caching with a plan: decide what the subproblems are, store each answer once, and reuse it. The architectural questions are about the **state space**.

<!-- diagram: diagrams/15-choose-technique.mmd -->
```mermaid
flowchart TB
    Q{"Is a greedy choice provably safe?"}
    Q -->|"yes"| G["Greedy"]
    Q -->|"no"| O{"Overlapping subproblems<br/>with a small state space?"}
    O -->|"yes"| D["Dynamic programming"]
    O -->|"no"| B["Backtracking or a solver"]
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Exact vs fast | DP: exact, O(states) | Greedy: faster, maybe wrong |
| Memory vs reconstruction | Two rows: O(m) memory, value only | Full table: the actual solution |
| Precompute vs per query | Table for all amounts, reused | Compute per query, less memory |
| Fine vs coarse units | Exact to the paisa | Coarser units: 100× smaller tables |

How experienced teams apply this:

* **Count the states first.** If the table is too large for the device, change the units, bound the problem (banded edit distance), or move it to a server.
* **Use the platform's diffing** (`DiffUtil`, `CollectionDifference`) with cheap, ID-based comparisons rather than writing your own.
* **Test DP against brute force** on small inputs; wrong states and wrong evaluation orders give plausible-looking answers.
* **Prefer a proven greedy rule** when one exists; reach for DP when greedy fails or can't be proven.

Experienced engineers ask:

> "What is the state, how many states are there — and does each one depend only on smaller ones?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's lesson search must tolerate up to 2 typos per word. The catalog has 5,000 lesson titles of 2–4 words. Search runs on every keystroke on mid-range phones, where a frame is about 16 ms.

**Should the team:**

* **Option A** — Compute the full edit distance between the query and every word in every title, and keep titles with a word at distance ≤ 2?
* **Option B** — Reject words whose length differs by more than 2, and compute a **bounded** edit distance (a band of width 5 around the diagonal) that stops as soon as a row exceeds 2?

<!-- diagram: diagrams/17-search-decision.mmd -->
```mermaid
flowchart TB
    S["Search 5,000 lesson titles<br/>on every keystroke, up to 2 typos"] --> D{"Approach?"}
    D -->|"Option A"| A["Full edit distance per word"]
    D -->|"Option B"| B["Length filter + banded DP<br/>stop when a row exceeds 2"]
    A --> AR["~8 ms per keystroke measured"]
    B --> BR["~1.4 ms · identical matches"]
```

**Discussion:** Both options return exactly the same results, because the question is only "is the distance at most 2?", not "what is the exact distance?". In a Node test on a laptop, Option A took about **8 ms** per keystroke and Option B about **1.4 ms**, both finding 726 matching titles; a separate check on 20,000 random word pairs found no disagreement between them.

8 ms on a laptop is roughly half a frame. On a phone several times slower, Option A would take a few frames per keystroke, so typing would stutter, especially while the list re-renders. Option B stays well under a frame because most words are rejected by the length check or by the first rows of the band.

Production teams choose **Option B**, often adding a short debounce and, for larger catalogs, an index (such as grouping words by length or by letter n-grams) so that most words are never compared at all. The lesson extends beyond edit distance: when you only need to know whether an answer is below a threshold, a DP can usually skip most of its table.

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

* Dynamic programming solves problems with optimal substructure and overlapping subproblems by computing each subproblem once and storing it.
* The recipe: state, recurrence, base cases, evaluation order (a topological order of the state graph) and reconstruction.
* Top-down memoization computes only needed states; bottom-up tabulation avoids recursion and allows rolling rows (O(m) memory, but no reconstruction).
* Edit distance and LCS are O(n × m); coin change is O(k × A); 0/1 knapsack is O(n × W), pseudo-polynomial, so units matter.
* Measured: plain recursion made ~377 million calls for two 12-letter words; the DP table had 169 cells.
* List-diffing APIs (`DiffUtil`, `CollectionDifference`) solve the same shortest-edit problem; keep comparisons cheap and ID-based.
* Bounded edit distance answered "within 2 typos?" in ~1.4 ms versus ~8 ms for the full table over 5,000 titles, with identical results.

**Next chapters:** [Greedy](../11-greedy/README.md) · [Backtracking](../10-backtracking/README.md) · [Topological Sort](../09-topological-sort/README.md) · [Volume 3 overview](../README.md)

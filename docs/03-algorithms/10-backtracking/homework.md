# Backtracking — Homework

## Exercise 1

A ₹600 payment arrives; open invoices are `[400, 300, 300, 200]` (already sorted, descending). Using the "choose the next invoice from index i onwards" template with suffix-sum pruning, find every **distinct** combination summing to ₹600. Show every node visited. How do you stop the two ₹300 invoices from producing the same combination twice?

## Exercise 2

In a benchmark, brute-force subset search over 20 invoices took about 13 ms. Estimate the time for 30 and for 40 invoices, assuming the same per-node cost. What does this tell you about the product's input limit?

## Exercise 3

This quiz-assembly search sometimes rejects valid quizzes. Find the bug.

```kotlin
fun search(i: Int, remaining: Int): Boolean {
    if (remaining == 0) return true
    if (i == bank.size) return false
    val q = bank[i]
    if (q.marks <= remaining && (topicCount[q.topic] ?: 0) < 2) {
        chosen += q
        topicCount[q.topic] = (topicCount[q.topic] ?: 0) + 1
        if (search(i + 1, remaining - q.marks)) return true
        chosen.removeAt(chosen.lastIndex)
    }
    return search(i + 1, remaining)
}
```

## Exercise 4

Schedule five exams into 3 slots using "most constrained first" (fewest valid slots; ties broken by most conflicts, then lowest number). Conflicts: English–History, English–Geography, History–Geography, History–Economics, Geography–Economics, Economics–Art. Number the exams English 0, History 1, Geography 2, Economics 3, Art 4. Show the order of placements and the final schedule.

## Exercise 5

To discourage copying, an exam hall seats 6 students on a 6 × 6 grid so that no two share a row, a column or a diagonal. How many arrangements are there? Describe the backtracking search and its pruning, and give one arrangement.

---

# Model Homework Answers

### Exercise 1

Suffix sums: from index 0: 1,200; 1: 800; 2: 500; 3: 200.

| Node | Start index | Remaining | Chosen | What happens |
| ---: | ----------: | --------: | ------ | ------------ |
| 1 | 0 | 600 | [] | try 400; try 300 (index 1); skip the duplicate 300 (index 2); try 200 |
| 2 | 1 | 200 | [400] | 300 > 200: skip both; take 200 |
| 3 | 4 | 0 | [400, 200] | **solution** |
| 4 | 2 | 300 | [300] | take the second 300; then try 200 |
| 5 | 3 | 0 | [300, 300] | **solution** |
| 6 | 4 | 100 | [300, 200] | no invoices left: dead end |
| 7 | 4 | 400 | [200] | no invoices left: dead end |

Distinct solutions: **[400, 200]** and **[300, 300]**, in 7 nodes.

**Avoiding duplicates:** at any one node, never start a branch with a value equal to the previous option tried at that same node (`if (j > i && v[j] == v[j − 1]) continue`). The root tries 300 only once, so "the first 300" and "the second 300" can't each start a branch that leads to the same [300, 200]-style combination. Both 300s can still appear together, because the second is chosen from a deeper node.

---

### Exercise 2

Brute force visits about 2ⁿ⁺¹ nodes, so each extra invoice doubles the time.

* **30 invoices:** 2¹⁰ = 1,024 times more than 20: 13 ms × 1,024 ≈ **13 seconds**.
* **40 invoices:** 2²⁰ ≈ 1 million times more: 13 ms × 1,048,576 ≈ 13,600 seconds ≈ **3.8 hours**.

Pruning moves these numbers down, but not the doubling. The product needs a **hard input limit** (for example, at most 20 candidate invoices after filtering by customer and date), a time budget, and a message asking the user to narrow the search when the limit is hit. Phones are also several times slower than a laptop.

---

### Exercise 3

The "unchoose" step restores `chosen` but **not `topicCount`**. After a failed branch, the topic's count stays incremented, so later branches think the topic already has one more question than it does. Eventually a topic looks "full" when it isn't, and valid quizzes are rejected.

Fix: undo every piece of state changed by "choose".

```kotlin
        if (search(i + 1, remaining - q.marks)) return true
        chosen.removeAt(chosen.lastIndex)
        topicCount[q.topic] = topicCount.getValue(q.topic) - 1     // undo this too
```

A useful habit: write the "unchoose" lines immediately after the "choose" lines, in reverse order, before writing the recursive call between them.

---

### Exercise 4

Conflict counts: English 2, History 3, Geography 3, Economics 3, Art 1.

| Step | Valid slots per unplaced exam | Chosen exam | Slot |
| ---: | ----------------------------- | ----------- | ---: |
| 1 | all have 3; most conflicts: History, Geography, Economics → lowest number | History (1) | 0 |
| 2 | English {1, 2}, Geography {1, 2}, Economics {1, 2}, Art {0, 1, 2} → Geography and Economics have 3 conflicts | Geography (2) | 1 |
| 3 | English {2}, Economics {2}, Art {0, 1, 2} → English and Economics have 1 option; Economics has more conflicts | Economics (3) | 2 |
| 4 | English {2}, Art {0, 1} | English (0) | 2 |
| 5 | Art {0, 1} | Art (4) | 0 |

**Schedule:** History 0, Art 0, Geography 1, English 2, Economics 2. No backtracking was needed: placing the most constrained exams first meant no exam ever ran out of options. English and Economics share slot 2 because they have no students in common.

---

### Exercise 5

Place one student per row. In row r, try each column c, and prune immediately if column c, the diagonal (r − c) or the anti-diagonal (r + c) is already used. Keep three sets for used columns and diagonals, so each check is O(1); add to them on "choose" and remove on "unchoose".

There are **4** arrangements for a 6 × 6 hall. One of them, giving the column for rows 0 to 5: **[1, 3, 5, 0, 2, 4]**.

Without pruning there would be 6⁶ = 46,656 ways to choose a column per row (or 720 permutations if only columns are checked); the diagonal checks cut almost all of them early. This is the classic **N-Queens** puzzle; for an 8 × 8 hall there are 92 arrangements.

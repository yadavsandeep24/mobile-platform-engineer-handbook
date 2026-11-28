# Dynamic Programming — Homework

## Exercise 1

A student types **mitosis** when the answer is **meiosis**. Fill in the full edit-distance table (rows: prefixes of "mitosis"; columns: prefixes of "meiosis") and give the distance. With EduVerse's "2 edits" rule, would the answer be accepted? Should it be?

## Exercise 2

How many different ways can PayFlow give ₹10 using ₹1, ₹2 and ₹5 coins, if the order doesn't matter? Define the state, the recurrence and the loop order, and show the table. What changes if order **does** matter?

## Exercise 3

A student has 6 hours to revise. Sessions (each taken whole or not at all):

| Session | Hours | Value |
| ------- | ----: | ----: |
| Algebra drill | 3 | 8 |
| Essay | 2 | 5 |
| Physics lab | 4 | 9 |
| Flashcards | 1 | 3 |
| Past paper | 3 | 7 |

Fill the 0/1 knapsack table (one row per session, capacities 0–6), give the best total value, and reconstruct which sessions to do.

## Exercise 4

Two versions of a playlist contain lesson IDs `[3, 1, 4, 1, 5, 9, 2]` and `[1, 4, 5, 9, 2, 6]`. Find the length of their longest common subsequence and one LCS. How many items were removed and added?

## Exercise 5

A developer writes this knapsack and gets values that are too high. Explain the bug with an example, and fix it.

```kotlin
for (i in sizes.indices) {
    for (w in sizes[i]..capacity) {
        best[w] = maxOf(best[w], best[w - sizes[i]] + values[i])
    }
}
```

---

# Model Homework Answers

### Exercise 1

| | ε | m | e | i | o | s | i | s |
| - | -: | -: | -: | -: | -: | -: | -: | -: |
| **ε** | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| **m** | 1 | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| **i** | 2 | 1 | 1 | 1 | 2 | 3 | 4 | 5 |
| **t** | 3 | 2 | 2 | 2 | 2 | 3 | 4 | 5 |
| **o** | 4 | 3 | 3 | 3 | 2 | 3 | 4 | 5 |
| **s** | 5 | 4 | 4 | 4 | 3 | 2 | 3 | 4 |
| **i** | 6 | 5 | 5 | 4 | 4 | 3 | 2 | 3 |
| **s** | 7 | 6 | 6 | 5 | 5 | 4 | 3 | 2 |

Distance **2** (for example, replace "i" with "e" and "t" with "i").

By the simple "2 edits" rule it would be **accepted**, and it **shouldn't** be: mitosis and meiosis are different biological processes, and confusing them is exactly what the question tests. Typo tolerance must not accept a different valid term. Production rules check whether the student's answer is itself a known term in the course glossary (then it's a wrong answer, not a typo), and scale the allowed edits with word length.

---

### Exercise 2

**State:** `ways[a]` = number of ways to make amount a using the coins processed so far. **Base:** `ways[0] = 1` (one way to make 0: no coins). **Recurrence:** for each coin c, for a from c to 10: `ways[a] += ways[a − c]`.

Processing **coins in the outer loop** counts each combination once, in coin order, so order doesn't matter:

| Amount | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| ------ | - | - | - | - | - | - | - | - | - | - | -- |
| After ₹1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| After ₹2 | 1 | 1 | 2 | 2 | 3 | 3 | 4 | 4 | 5 | 5 | 6 |
| After ₹5 | 1 | 1 | 2 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | **10** |

**10 ways.** If order mattered (1 + 2 and 2 + 1 counted separately), you'd swap the loops: amounts outer, coins inner, which counts sequences instead of combinations. The two loop orders compute different things from the same recurrence, a common source of bugs.

---

### Exercise 3

`B[i][w]` = best value using the first i sessions within w hours:

| Sessions considered | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| ------------------- | - | - | - | - | - | - | - |
| none | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| + Algebra drill (3h, 8) | 0 | 0 | 0 | 8 | 8 | 8 | 8 |
| + Essay (2h, 5) | 0 | 0 | 5 | 8 | 8 | 13 | 13 |
| + Physics lab (4h, 9) | 0 | 0 | 5 | 8 | 9 | 13 | 14 |
| + Flashcards (1h, 3) | 0 | 3 | 5 | 8 | 11 | 13 | **16** |
| + Past paper (3h, 7) | 0 | 3 | 5 | 8 | 11 | 13 | **16** |

Best value: **16**.

**Reconstruction** from `B[5][6]`, walking up: the value doesn't change when Past paper is added (16 = 16), so it isn't taken. It changes at Flashcards (14 → 16), so take Flashcards; 5 hours remain. At `B[3][5]` = `B[2][5]` = 13, Physics lab isn't taken. Essay changes `B[2][5]` from 8 to 13: take it; 3 hours remain. Algebra drill changes `B[1][3]` from 0 to 8: take it.

Sessions: **Algebra drill, Essay, Flashcards** (3 + 2 + 1 = 6 hours, value 8 + 5 + 3 = 16). Greedy by value per hour would pick Flashcards (3/h), Algebra drill (2.67/h), Essay (2.5/h): the same answer here, but as the Greedy chapter showed, that isn't guaranteed.

---

### Exercise 4

The LCS has length **5**: **[1, 4, 5, 9, 2]**.

* Removed from the first list: the **3** and one of the **1**s (2 items).
* Added in the second list: the **6** (1 item).

So the edit script is: remove 3, keep 1, keep 4, remove the second 1, keep 5, 9 and 2, add 6. (Removing the first 1 and keeping the second gives an equally short script; LCS solutions aren't always unique.) The table has 8 × 7 cells, O(n × m).

---

### Exercise 5

Iterating capacities **upwards** lets an item be used repeatedly: when computing `best[w]`, the value `best[w − size]` may already include the same item from earlier in the same pass. That's the **unbounded** knapsack.

Example: one lesson of size 2 and value 3, capacity 6. Upwards: `best[2] = 3`, `best[4] = best[2] + 3 = 6`, `best[6] = best[4] + 3 = 9`, as if the lesson were downloaded three times. The correct 0/1 answer is **3**.

Fix: iterate capacities downwards, so `best[w − size]` still refers to the row before this item:

```kotlin
for (i in sizes.indices) {
    for (w in capacity downTo sizes[i]) {
        best[w] = maxOf(best[w], best[w - sizes[i]] + values[i])
    }
}
```

Testing against a brute-force search over all subsets on small random inputs catches this bug immediately.

# Two Pointers — Homework

## Exercise 1

PayFlow refunds come in sorted amounts `[100, 250, 300, 450, 500, 700]`. Use converging pointers to find two refunds that sum to **₹750**, then try **₹1,300**. Show every step. How many steps can the search take at most for n amounts?

## Exercise 2

EduVerse's scanner recorded present students `[3, 7, 8, 11, 12, 15]` (roll numbers, sorted). The enrolled class is `[1, 3, 5, 7, 8, 10, 12, 14, 15]`. In one two-pointer walk, find the **absent** students and any **unexpected** scans. What is the complexity?

## Exercise 3

Upload statuses are `[OK, FAIL, OK, OK, FAIL, FAIL, OK]`. Remove every `FAIL` in place with a reader and a writer, showing `read` and `write` after each step. Then explain what's wrong with this code and give its complexity:

```kotlin
var i = 0
while (i < statuses.size) {
    if (statuses[i] == Status.FAIL) statuses.removeAt(i) else i++
}
```

## Exercise 4

EduVerse builds quiz sets of **3 questions** worth exactly **12 points** in total. The question point values are `[2, 3, 3, 4, 5, 6, 7]`. Find every **distinct** set of three values, using sorting plus two pointers. What's the complexity, and how do you avoid duplicate sets?

## Exercise 5

A user edits a payment note from `"Pay ₹500 to Asha"` to `"Pay ₹1,500 to Asha"`. Find the common prefix length, the common suffix length, and the changed span. Why must the suffix scan be limited by the prefix length?

---

# Model Homework Answers

### Exercise 1

**Target ₹750:**

| Step | left | right | Sum | Action |
| ---: | ---: | ----: | --: | ------ |
| 1 | 0 (100) | 5 (700) | 800 | too big → `right--` |
| 2 | 0 (100) | 4 (500) | 600 | too small → `left++` |
| 3 | 1 (250) | 4 (500) | **750** | found |

**Target ₹1,300:**

| Step | left | right | Sum | Action |
| ---: | ---: | ----: | --: | ------ |
| 1 | 0 (100) | 5 (700) | 800 | too small → `left++` |
| 2 | 1 (250) | 5 (700) | 950 | too small → `left++` |
| 3 | 2 (300) | 5 (700) | 1,000 | too small → `left++` |
| 4 | 3 (450) | 5 (700) | 1,150 | too small → `left++` |
| 5 | 4 (500) | 5 (700) | 1,200 | too small → `left++` |

`left` meets `right`: **no pair**. The two largest refunds sum to only ₹1,200, so no pair could reach ₹1,300. Each step discards one element, so the search takes at most **n − 1** steps (5 here).

---

### Exercise 2

Walk both sorted lists. Equal → present and enrolled. Present value smaller → unexpected scan. Enrolled value smaller → absent.

| present[i] | enrolled[j] | Result |
| ---------: | ----------: | ------ |
| 3 | 1 | 1 absent |
| 3 | 3 | match |
| 7 | 5 | 5 absent |
| 7 | 7 | match |
| 8 | 8 | match |
| 11 | 10 | 10 absent |
| 11 | 12 | **11 unexpected** |
| 12 | 12 | match |
| 15 | 14 | 14 absent |
| 15 | 15 | match |

Absent: **1, 5, 10, 14**. Unexpected: **11** (perhaps a student from another class, or a mistyped roll number). The walk took 10 steps; in general it's at most n + m steps: **O(n + m)** time and O(1) extra space beyond the results.

---

### Exercise 3

| read | Value | Kept? | write after |
| ---: | ----- | ----- | ----------: |
| 0 | OK | yes → `a[0] = OK` | 1 |
| 1 | FAIL | no | 1 |
| 2 | OK | yes → `a[1] = OK` | 2 |
| 3 | OK | yes → `a[2] = OK` | 3 |
| 4 | FAIL | no | 3 |
| 5 | FAIL | no | 3 |
| 6 | OK | yes → `a[3] = OK` | 4 |

Result: the first 4 slots, `[OK, OK, OK, OK]`; truncate the list to size 4. Each element was read once: **O(n)**, O(1) space.

The `removeAt` loop is **correct** (it doesn't advance `i` after a removal, so it doesn't skip elements), but each `removeAt(i)` shifts every later element left. Removing k elements from a list of n costs up to O(k·n), which is **O(n²)** when many elements are removed. Use `statuses.removeAll { it == Status.FAIL }`, which does the reader/writer pass internally.

---

### Exercise 4

Sort the values (already sorted). For each index `k`, find pairs after it summing to `12 − a[k]` with converging pointers.

* `k = 0` (2): need 10 from `[3, 3, 4, 5, 6, 7]` → **(2, 3, 7)** and **(2, 4, 6)**.
* `k = 1` (3): need 9 from `[3, 4, 5, 6, 7]` → **(3, 3, 6)** and **(3, 4, 5)**.
* `k = 2` (3): skipped, because it equals `a[1]`; it would produce the same sets again.
* `k = 3` (4): need 8 from `[5, 6, 7]` → 5 + 7 = 12 > 8, then 5 + 6 = 11 > 8: none.
* Later `k`: no pairs.

Distinct sets: **(2, 3, 7), (2, 4, 6), (3, 3, 6), (3, 4, 5)**. A brute-force check of all 35 combinations gives the same four.

**Avoiding duplicates:** skip a `k` whose value equals the previous `k`'s value, and after recording a match, move `left` past equal values and `right` past equal values.

**Complexity:** sorting is O(n log n); the outer loop runs n times and each inner walk is O(n), so **O(n²)** overall, against O(n³) for checking every triple. Space is O(1) beyond the output (plus whatever the sort uses).

---

### Exercise 5

* **Prefix:** `"Pay ₹"` matches, then `'5'` versus `'1'` differ. Prefix length **5**.
* **Suffix:** scanning from the right, `"500 to Asha"` matches. Suffix length **11**.
* **Changed span:** in the old string, characters 5 until `16 − 11 = 5`: the empty string. In the new string, characters 5 until `18 − 11 = 7`: **`"1,"`**.

So the edit is a pure **insertion** of `"1,"` at position 5. The UI can highlight just those two characters.

The suffix scan must stop at `length − prefix` on each string, or it would re-match characters the prefix already claimed. Without that limit, `"aaa"` → `"aa"` would find a prefix of 2 and a suffix of 2, overlapping, and compute an impossible negative-length span. With the limit, the result is: prefix 2, suffix 0, `"a"` removed.

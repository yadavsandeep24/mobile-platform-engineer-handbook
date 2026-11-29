# Prefix Sum — Homework

## Exercise 1

PayFlow's daily refund totals for a week are `[200, 0, 150, 300, 50, 0, 400]` (₹). Build the prefix array (with `prefix[0] = 0`) and answer: (a) refunds on days 1 until 4, (b) the whole week, (c) days 3 until 6. How many additions does each query cost?

## Exercise 2

EduVerse tracks a student's score changes across quiz attempts: `[3, 4, −7, 1, 3, 3, 1, −4]`. How many contiguous runs of attempts have a total change of exactly **7**? Use prefix sums and a hash map, and show the map after each step. Why can't a sliding window solve this?

## Exercise 3

Four PayFlow payment mandates are active over these day ranges (start inclusive, end exclusive): `[0, 4)`, `[2, 7)`, `[3, 5)`, `[6, 10)`. Using a difference array, find how many mandates are active on each of days 0–9, and the peak.

## Exercise 4

A quiz screen is divided into a 3 × 4 grid, and EduVerse counts taps per cell:

```
2 0 1 3
1 4 0 2
0 1 5 1
```

Build the summed-area table, then find the taps in (a) rows 0–1, columns 1–2 and (b) rows 1–2, columns 2–3, using four lookups each.

## Exercise 5

For PayFlow's signed amounts `[+500, −200, −300, +400, −400, +100]`, find the **longest** run of consecutive transactions with a net of zero. What do you store in the hash map, and why the first index rather than the last?

---

# Model Homework Answers

### Exercise 1

Prefix array:

| i | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| - | - | - | - | - | - | - | - | - |
| prefix[i] | 0 | 200 | 200 | 350 | 650 | 700 | 700 | 1,100 |

* (a) Days 1 until 4: `prefix[4] − prefix[1] = 650 − 200 = **450**` (0 + 150 + 300).
* (b) Whole week: `prefix[7] − prefix[0] = **1,100**`.
* (c) Days 3 until 6: `prefix[6] − prefix[3] = 700 − 350 = **350**` (300 + 50 + 0).

Building took 7 additions once. Each query costs **one subtraction**, regardless of range length.

---

### Exercise 2

Start with `seen = {0: 1}`. At each step, add `seen[prefix − 7]` to the count, then record the prefix.

| Value | Prefix | `seen[prefix − 7]` | Count | Prefix recorded |
| ----: | -----: | -----------------: | ----: | --------------- |
| 3 | 3 | 0 | 0 | 3 |
| 4 | 7 | `seen[0]` = 1 | 1 | 7 |
| −7 | 0 | 0 | 1 | 0 (now 2) |
| 1 | 1 | 0 | 1 | 1 |
| 3 | 4 | 0 | 1 | 4 |
| 3 | 7 | `seen[0]` = 2 | 3 | 7 (now 2) |
| 1 | 8 | `seen[1]` = 1 | 4 | 8 |
| −4 | 4 | 0 | 4 | 4 (now 2) |

**4 runs**: indexes 0–1 (3 + 4), 0–5 (3 + 4 − 7 + 1 + 3 + 3), 3–5 (1 + 3 + 3) and 4–6 (3 + 3 + 1). A brute-force check of all 36 runs finds the same four.

A sliding window assumes that adding a value grows the sum and removing one shrinks it. The −7 and −4 break that: removing a negative value **increases** the sum, so the window can't know when to shrink. Prefix sums don't depend on the sign of the values.

---

### Exercise 3

Mark `+1` at each start and `−1` at each end:

| Day | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | - | - | - | - | - | - | - | - | - | - | -- |
| diff | +1 | 0 | +1 | +1 | −1 | −1 | +1 | −1 | 0 | 0 | −1 |

Prefix sum of `diff` (days 0–9):

| Day | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | - | - | - | - | - | - | - | - | - | - |
| Active | 1 | 1 | 2 | **3** | 2 | 1 | 2 | 1 | 1 | 1 |

**Peak: 3 mandates on day 3.** Each mandate cost two O(1) updates, and reading all days was one O(n) pass. For a million mandates, that's about two million updates plus one pass over the days, instead of touching every active day of every mandate.

---

### Exercise 4

Summed-area table `S` (one extra row and column of zeros; `S[r][c]` = taps in rows 0 until r, columns 0 until c):

```
0  0  0  0  0
0  2  2  3  6
0  3  7  8 13
0  3  8 14 20
```

* (a) Rows 0–1, columns 1–2 → `S[2][3] − S[0][3] − S[2][1] + S[0][1] = 8 − 0 − 3 + 0 = **5**` (0 + 1 + 4 + 0).
* (b) Rows 1–2, columns 2–3 → `S[3][4] − S[1][4] − S[3][2] + S[1][2] = 20 − 6 − 8 + 2 = **8**` (0 + 2 + 5 + 1).

The `+ S[r1][c1]` term adds back the top-left block that was subtracted twice. Building the table is O(rows × columns); each rectangle query is O(1).

---

### Exercise 5

Store the **first index** at which each prefix value appears, starting with `first[0] = −1` (the empty prefix, before index 0). When a prefix value repeats at index i, the run `first[prefix] + 1 .. i` nets to zero, and its length is `i − first[prefix]`.

| i | Value | Prefix | Seen before? | Run length |
| -: | ----: | -----: | ------------ | ---------: |
| 0 | +500 | 500 | no → `first[500] = 0` | — |
| 1 | −200 | 300 | no → `first[300] = 1` | — |
| 2 | −300 | 0 | yes, at −1 | 2 − (−1) = 3 |
| 3 | +400 | 400 | no → `first[400] = 3` | — |
| 4 | −400 | 0 | yes, at −1 | 4 − (−1) = **5** |
| 5 | +100 | 100 | no → `first[100] = 5` | — |

The longest zero-net run is **indexes 0–4, length 5**.

Keep the **first** index because the earliest occurrence gives the longest possible run ending at any later index. If you overwrote it with later indexes, at i = 4 you'd compare with index 2 and find only the run 3–4 (length 2). O(n) time, O(n) space.

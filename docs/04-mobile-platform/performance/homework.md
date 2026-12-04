# Performance — Homework

## Exercise 1

App-level startup work before the first frame takes 2,000 ms, all on the critical path. Task A takes 400 ms and could be made 2× faster. Task B takes 1,200 ms and could be moved entirely after the first frame. Use Amdahl's law to compute the new time for each change separately. Which is worth more?

## Exercise 2

Startup tasks (ms) and dependencies: A = 50; B = 200 (after A); C = 120 (after A); D = 90 (after C); F = first frame = 100 (after B and D). Independent tasks can run in parallel. What is the critical path and when does F finish? A teammate halves B. Another cuts C from 120 to 60 ms. What does each change achieve?

## Exercise 3

Twenty cold-start samples (ms) from the field for one device tier:

```
1180 950 1010 990 1500 1005 970 2900 1020 995
980 1000 1040 1015 960 1100 985 1030 1060 1250
```

Compute the mean and the nearest-rank p50, p90 and p99. Which number would you put on the dashboard, and why?

## Exercise 4

EduVerse wants an on-device tutor with 3 billion parameters. How large is the model at INT4, INT8 and FP16? Which could reasonably run on a phone with 4 GB of RAM, and what else must the team consider?

## Exercise 5

An app sends 30 small analytics requests during a 1-hour lesson, spread evenly. Assume each transfer keeps the cellular radio in its high-power state for 1 s of transfer plus a 10 s tail (illustrative). Alternatively, the app batches all events and sends them in one 5-second upload at the end. Compare high-power radio time. What does this suggest about network design?

---

# Model Homework Answers

### Exercise 1

**Speed up A by 2×:** p = 400 ÷ 2000 = 0.2, s = 2. Speedup = 1 ÷ (0.8 + 0.1) ≈ 1.11, so the new time is 2000 × 0.9 = **1,800 ms** (200 ms saved).

**Move B after the first frame:** B leaves the critical path entirely: 2000 − 1200 = **800 ms** (1,200 ms saved). In Amdahl terms, p = 0.6 and s → ∞, giving a speedup of 1 ÷ 0.4 = 2.5×.

Moving B is worth six times more. Removing large work from the critical path beats making small work faster.

---

### Exercise 2

| Path | Time |
| ---- | ---: |
| A → B → F | 50 + 200 + 100 = 350 ms |
| A → C → D → F | 50 + 120 + 90 + 100 = **360 ms** |

The critical path is **A → C → D → F**, and F finishes at **360 ms**.

* **Halving B** (200 → 100 ms): A → B → F becomes 250 ms, but A → C → D → F is still 360 ms. **No gain** — B wasn't on the critical path.
* **Cutting C** (120 → 60 ms): A → C → D → F becomes 300 ms, so now A → B → F (350 ms) is the critical path. F finishes at **350 ms** — only 10 ms saved, because the other path was close behind.

Lesson: after each optimization, the critical path can switch. Re-measure rather than assuming.

---

### Exercise 3

Sorted: 950, 960, 970, 980, 985, 990, 995, 1000, 1005, 1010, 1015, 1020, 1030, 1040, 1060, 1100, 1180, 1250, 1500, 2900.

* Mean = 22,940 ÷ 20 = **1,147 ms**
* p50 = 10th value = **1,010 ms**
* p90 = 18th value = **1,250 ms**
* p99 = 20th value = **2,900 ms**

Put **p50 and p90** (and p99 with enough samples) on the dashboard. The mean is pulled up by one 2,900 ms start and describes no actual user; p50 shows the typical experience, p90 shows the experience of the slowest tenth. With only 20 samples, p99 is just the maximum, so it needs far more data to be meaningful.

---

### Exercise 4

Size = parameters × bits ÷ 8:

| Precision | Size |
| --------- | ---: |
| INT4 | 3 × 10⁹ × 4 ÷ 8 = **1.5 GB** |
| INT8 | **3 GB** |
| FP16 | **6 GB** |

Only INT4 is plausible on a 4 GB phone, and even then it's risky: the OS, other apps and EduVerse itself share that memory, and a 1.5 GB process is a prime target for background kills ([Android §8](../android/README.md#8-memory-budgets)). The team must also consider download size (on demand, Wi-Fi only, resumable), time to load and time to first token on budget chips, thermal throttling over long sessions, battery use, and a fallback to a smaller model or a server model on devices that can't cope.

---

### Exercise 5

* **Spread out:** 30 × (1 s + 10 s tail) = **330 s** of high-power radio time. (With 2-minute gaps, the tails never overlap.)
* **Batched:** 1 × (5 s + 10 s) = **15 s**.

That's 22× less high-power radio time for the same data. Non-urgent network work should be batched and deferred (WorkManager, `BGTaskScheduler`, piggybacking on other requests), and large transfers prefetched on Wi-Fi or while charging. Urgent requests (payments) still go immediately.

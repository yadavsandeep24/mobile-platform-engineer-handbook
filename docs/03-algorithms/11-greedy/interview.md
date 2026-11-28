# Greedy — Interview Questions

## Beginner

1. What is a greedy algorithm?
2. How do you schedule the most non-overlapping meetings in one room?
3. Why doesn't a greedy algorithm always give the best answer?
4. How does a greedy algorithm make change, and when does it work?
5. Give two examples of greedy algorithms in mobile apps.

## Intermediate

1. What two properties make a greedy algorithm optimal?
2. What is an exchange argument? Use it to justify earliest finish first.
3. How do you find the minimum number of rooms for a set of bookings?
4. Why is greedy optimal for fractional knapsack but not for 0/1 knapsack?
5. What is the time complexity of typical greedy algorithms, and why?

## Senior

1. How do you decide whether a greedy heuristic is good enough to ship?
2. What can go wrong with greedy decisions in a system that reacts to them, such as payment routing?
3. Compare greedy decoding with sampling and beam search for an on-device language model.
4. How would you batch uploads under a per-request size limit?
5. When would you choose dynamic programming over a greedy algorithm, even if greedy is usually close?

## Staff Engineer

1. Design a scheduling feature for live classes across many studios, with changing requests.
2. Design a payment router that balances success rate, cost and learning.
3. How do you make sure heuristics stay understood and monitored as a codebase grows?

---

# Model Interview Answers

## Beginner

### Q1. What is a greedy algorithm?

**Answer**

A greedy algorithm builds a solution step by step, always taking the option that looks best at that moment and never undoing a choice. Usually that means sorting the candidates by some rule and then scanning them once, accepting each candidate that still fits. It's simple and fast, typically O(n log n). It gives the best possible answer only for problems with the right structure; for others it's a heuristic.

---

### Q2. How do you schedule the most non-overlapping meetings in one room?

**Answer**

Sort the meetings by their end time, then go through them in that order, accepting each meeting that starts no earlier than the end of the last accepted one. Taking the meeting that finishes earliest leaves the most room for everything else, and this rule is provably optimal. It takes O(n log n) for the sort and O(n) for the scan. Rules like "earliest start" or "shortest meeting" sound similar but can schedule fewer meetings.

---

### Q3. Why doesn't a greedy algorithm always give the best answer?

**Answer**

Because it never looks ahead or reconsiders. A choice that looks best now can rule out a better combination later. For example, with coins of 1, 3 and 4, paying 6 by always taking the biggest coin gives 4 + 1 + 1, three coins, while 3 + 3 uses only two. Greedy works only when you can prove that the locally best choice is always part of some best overall solution.

---

### Q4. How does a greedy algorithm make change, and when does it work?

**Answer**

It repeatedly gives the largest note or coin that doesn't exceed the remaining amount, until nothing is left. For the Indian rupee denominations (1, 2, 5, 10, 20, 50, 100, 200, 500), this always uses the fewest pieces; the chapter verified it for every amount up to ₹5,000 against an exact algorithm. It doesn't work for every coin system: with 1, 7 and 10, greedy pays 14 as 10 + 1 + 1 + 1 + 1 instead of 7 + 7. Systems where it always works are called canonical.

---

### Q5. Give two examples of greedy algorithms in mobile apps.

**Answer**

An EdTech app filling a recording studio with the most live classes accepts requests in order of earliest finish time. A download planner that fits the most lessons into free storage takes the smallest lessons first. Other examples include giving change in rupees largest-note first, uploading queued jobs in order of earliest deadline, and packing files into upload batches with first-fit decreasing.

---

## Intermediate

### Q1. What two properties make a greedy algorithm optimal?

**Answer**

The greedy-choice property: there is always an optimal solution that includes the choice the greedy rule makes, so committing to it never rules out the best answer. Optimal substructure: after making that choice, the remaining problem is a smaller instance of the same problem, and solving it optimally and adding the greedy choice gives an optimal solution overall. When both hold, induction shows the whole greedy sequence is optimal. If the greedy-choice property fails, as in 0/1 knapsack or non-canonical coins, greedy can be arbitrarily wrong.

---

### Q2. What is an exchange argument? Use it to justify earliest finish first.

**Answer**

An exchange argument takes an arbitrary optimal solution and shows it can be transformed, step by step, into the greedy solution without getting worse, which proves greedy is optimal too. For interval scheduling: take any optimal schedule and let X be its first interval. Let E be the interval that finishes earliest overall; E ends no later than X. Replacing X with E keeps the schedule valid, because every other interval in it starts after X ends and therefore after E ends, and it keeps the same size. So an optimal schedule starts with the greedy choice; apply the same argument to the intervals after E. The same style of proof justifies earliest deadline first and smallest-first for maximizing count.

---

### Q3. How do you find the minimum number of rooms for a set of bookings?

**Answer**

The minimum equals the maximum number of bookings that overlap at any moment. To compute it, sort all start and end times and sweep: add 1 at each start, subtract 1 at each end (processing ends before starts at the same time if touching is allowed), and track the peak. To actually assign rooms, process bookings by start time with a min-heap of room end times: if the room that frees up earliest is free by this booking's start, reuse it; otherwise open a new room. Both are O(n log n). For the chapter's eight studio requests, the answer was 3.

---

### Q4. Why is greedy optimal for fractional knapsack but not for 0/1 knapsack?

**Answer**

In fractional knapsack you may take part of an item, so taking items in order of value per unit weight, and a fraction of the last one, fills the capacity with the most valuable material possible; an exchange argument shows any other choice can be improved by shifting weight toward higher ratios. In 0/1 knapsack, items are all or nothing, so a high-ratio but large item can leave awkward leftover space that nothing fits into. In the chapter's example, value-per-MB greedy got 86 points by taking a 600 MB lesson first, while two 500 MB lessons gave 90. 0/1 knapsack needs dynamic programming (or search).

---

### Q5. What is the time complexity of typical greedy algorithms, and why?

**Answer**

Most are O(n log n): the sort by the greedy rule dominates, followed by an O(n) scan where each candidate is considered once and accepted or rejected. Algorithms that repeatedly need the current best (interval partitioning, Huffman coding, Dijkstra) use a heap, adding O(log n) per operation, so still O(n log n) or O((V + E) log V). Change-making with k denominations is O(k). Space is usually O(1) beyond the sort, or O(n) for a heap. There's no backtracking or table, which is why greedy algorithms are so cheap.

---

## Senior

### Q1. How do you decide whether a greedy heuristic is good enough to ship?

**Answer**

First, define the objective precisely and look for a proof (an exchange argument or a known result); if one exists, it isn't a heuristic. Otherwise, measure: build an exact solver (brute force, DP or an off-the-shelf solver) for small inputs, run both on thousands of random and real-world-shaped instances, and record how often and by how much greedy falls short, as the chapter did for interval rules (0, 48 and 375 failures in 2,000). Then judge against the cost of being wrong: prefetching a slightly worse set of thumbnails is fine; under-refunding a customer or double-booking a room is not. If greedy ships, label it as a heuristic in code and docs, monitor outcomes in production, and revisit if inputs change shape.

---

### Q2. What can go wrong with greedy decisions in a system that reacts to them, such as payment routing?

**Answer**

A greedy router sends each payment to the gateway with the best recent success rate. But its decisions change the data: the favourite gateway receives all the traffic, its load and latency rise and its success rate can drop, while alternatives stop getting traffic, so their estimates go stale and the router can't notice when one improves. That causes oscillation and missed opportunities. Mitigations come from bandit algorithms and control systems: smooth estimates over time windows, cap each gateway's traffic share, reserve a small exploration fraction for alternatives, and include cost and latency in the score, not just success. Monitor per-gateway traffic share and success rate, and roll out routing changes gradually with comparisons against the previous policy.

---

### Q3. Compare greedy decoding with sampling and beam search for an on-device language model.

**Answer**

Greedy decoding picks the most likely token at each step: it's the cheapest per token, deterministic (good for tests and structured outputs like extracting a date), but it can miss sequences that are better overall and tends to fall into repetition on longer outputs. Sampling with temperature, top-k or top-p picks randomly among likely tokens: similar cost per token, more varied and natural text, but not deterministic unless seeded. Beam search keeps several candidate sequences, which can improve quality for tasks with a single correct answer, but multiplies compute and memory by the beam width, which matters on a phone. A practical design uses greedy (or low temperature) for short, structured extractions and sampling for explanations, with repetition penalties and length limits either way.

---

### Q4. How would you batch uploads under a per-request size limit?

**Answer**

It's bin packing, which is NP-hard in general, so use a proven heuristic: first-fit decreasing (sort files from largest to smallest and place each into the first batch with room, opening a new batch when none fits), which uses close to the optimal number of batches in practice and has a known worst-case guarantee. Reject or split files larger than the limit up front, because no packing can fix them. Make ties deterministic so retries produce the same batches, which matters for idempotency keys per batch. Consider other constraints before packing tightly: a batch failing means retrying all its files, so smaller batches may be better on poor networks. Measure batch counts and retry rates in production.

---

### Q5. When would you choose dynamic programming over a greedy algorithm, even if greedy is usually close?

**Answer**

When the greedy-choice property isn't proven, the exact answer is cheap enough, and a wrong answer is visible or costly. Download planning by priority is an example: value-per-MB greedy was within 0.9% on a random 200-lesson test, but on a small, realistic set it gave 86 points instead of 90, and DP over megabytes took about half a millisecond. Similarly, voucher systems that aren't canonical, payouts that must match amounts exactly, and anything involving money or user-visible promises deserve the exact method if it fits the time and memory budget. Greedy remains the right choice when it's provably optimal, when exact methods are too expensive at the input size, or when small suboptimality has no real cost.

---

## Staff Engineer

### Q1. Design a scheduling feature for live classes across many studios, with changing requests.

**Answer**

Model requests as intervals with priorities and constraints (teacher availability, studio equipment). For a fixed set of equal-priority requests, interval partitioning with a min-heap gives the minimum number of studios, and earliest finish first maximizes classes per studio. Real systems have priorities and changes, so the scheduler runs incrementally: new requests are placed greedily into the studio that frees up earliest (or rejected with suggested alternative times), and a nightly batch reoptimizes the next week using an exact or solver-based method when priorities make greedy suboptimal. Changes after confirmation are minimized, because moving a confirmed class has a real cost to people. Metrics: studio utilization, rejected requests, reschedules. Rollout: run the new scheduler in shadow mode beside the current process and compare outcomes before switching.

---

### Q2. Design a payment router that balances success rate, cost and learning.

**Answer**

Score each eligible gateway for a payment by expected value: predicted success probability (per method, bank, amount band and time, from a smoothed recent window), minus cost (fees), with latency as a constraint. Route most traffic greedily to the best score, but keep exploration (a small percentage spread across alternatives, or a bandit method such as Thompson sampling) so estimates stay fresh, and cap each gateway's share to avoid overloading it. Add guardrails: circuit breakers that drop a failing gateway quickly, and gradual recovery. Failover retries reuse the same idempotency key. Metrics: overall success rate, cost per successful payment, per-gateway share and estimate error. Changes roll out as experiments with holdout traffic, comparing against the current policy before full rollout.

---

### Q3. How do you make sure heuristics stay understood and monitored as a codebase grows?

**Answer**

Make the distinction explicit in code: name and document functions as heuristics, with the objective, the known failure cases and the evidence (link to the test comparing against an exact solver). Keep those comparison tests in CI with realistic input generators, so a change that worsens the heuristic is caught. Expose production metrics that reveal heuristic quality (unfilled capacity, extra batches, rejected requests, routing regret estimates), with dashboards and alerts. Review heuristics when input shapes change: a heuristic tuned for 20 items may behave badly at 2,000. And keep an exact or higher-quality fallback path for cases where the heuristic's output is visibly poor, so improvements can be rolled out per segment.

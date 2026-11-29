# Scalability — Homework

## Exercise 1

A messaging feature has 5 million daily active users, each sending 40 messages a day. Estimate the average messages per second. If the evening peak is 4× the average, what is the peak? Each message triggers 2 database writes — what is the peak write rate?

## Exercise 2

An API has average latency 150 ms and peaks at 6,000 requests per second. How many requests are in flight at peak? Each server handles at most 400 concurrent requests. How many servers are needed at 100% and at a 70% target?

## Exercise 3

A server processes a request in 20 ms of work. Using latency = service time ÷ (1 − utilization), compute the average latency at 50%, 75%, 90%, and 95% utilization. What does this suggest about target utilization?

## Exercise 4

1 million devices run a sync job scheduled "every day at 02:00". Each sync takes 1 request. What is the peak request rate if all start within the same second? If each device instead adds a random delay of 0–60 minutes, what is the average rate during that hour?

## Exercise 5

A team uses `shard = hash(userId) % 8` and wants to add 2 shards. Explain what happens to existing keys with plain modulo hashing and with consistent hashing, and estimate the fraction of keys that move in each case.

---

# Model Homework Answers

### Exercise 1

5,000,000 × 40 = 200,000,000 messages a day. ÷ 86,400 ≈ **2,315 messages per second** on average.

Peak = 4 × 2,315 ≈ **9,260 messages per second**. With 2 writes each: ≈ **18,500 writes per second** at peak.

---

### Exercise 2

Little's law: L = λ × W = 6,000 × 0.15 = **900 requests in flight**.

At 400 concurrent requests per server: 900 ÷ 400 = 2.25 → **3 servers** at 100%. At a 70% target: 900 ÷ (400 × 0.7) = 900 ÷ 280 ≈ 3.2 → **4 servers**, plus at least one more so a single failure or deploy doesn't push the rest past the target.

---

### Exercise 3

| Utilization | Latency = 20 ÷ (1 − ρ) |
| ----------: | ---------------------: |
| 50% | 40 ms |
| 75% | 80 ms |
| 90% | 200 ms |
| 95% | 400 ms |

Going from 75% to 95% utilization multiplies latency by 5 while adding only about a quarter more throughput. Target 60–70% at peak, leaving headroom for bursts and failures.

---

### Exercise 4

All in the same second: **1,000,000 requests per second** for that second — almost certainly an outage, followed by retry storms.

With a random 0–60-minute delay: 1,000,000 ÷ 3,600 s ≈ **278 requests per second** on average across the hour — about 3,600 times lower peak for the same total work.

---

### Exercise 5

**Plain modulo:** going from `% 8` to `% 10` changes the shard for most keys. A key keeps its shard only when `h % 8 == h % 10`, which holds for about 8 of every 40 hash values (h mod 40 < 8) — so about **80% of keys move**, requiring massive data migration.

**Consistent hashing:** adding 2 nodes to 8 means each new node takes over a share of the ring — together about 2/10 = **20% of keys move**, only from the neighbors of the new nodes. With virtual nodes, the moved keys come evenly from all existing shards.

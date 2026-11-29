# Scalability — Interview Questions

## Beginner

1. What is scalability?
2. What's the difference between vertical and horizontal scaling?
3. What does a load balancer do?
4. Why do stateless services scale more easily?
5. What is a CDN, and how does it help scalability?

## Intermediate

1. How do read replicas help, and what is replication lag?
2. What is sharding, and what is a hot shard?
3. What is consistent hashing, and why is it used?
4. What is Little's law, and how do you use it?
5. Why do mobile clients need exponential backoff with jitter?

## Senior

1. Why does latency grow sharply as a server approaches full utilization?
2. How would you estimate capacity for a push-triggered traffic spike?
3. What is a thundering herd, and how do you prevent it from mobile clients?
4. When should work be asynchronous, and how do you communicate results back to the app?
5. Why is cursor pagination more scalable than offset pagination?

## Staff Engineer

1. Design EduVerse's results-day architecture for 2 million students.
2. How would you prepare a payments platform for a festival sale ten times larger than normal peak?
3. How would you scale an AI feature whose cost is dominated by GPU inference?

---

# Model Interview Answers

## Beginner

### Q1. What is scalability?

**Answer**

Scalability is a system's ability to handle more load — more users, requests, or data — by adding resources rather than redesigning it. A scalable system's capacity grows roughly in proportion to the resources you add. It differs from performance: a system can be fast for one user but collapse at ten times its normal traffic. For mobile products, scalability matters most during spikes such as sales, results announcements, or live events.

---

### Q2. What's the difference between vertical and horizontal scaling?

**Answer**

Vertical scaling makes one machine bigger — more CPU, memory, or faster disks. It needs no code changes but hits a ceiling at the largest available machine and leaves a single point of failure. Horizontal scaling adds more machines and spreads work across them, which allows nearly unlimited growth and survives individual failures, but the software must be designed for it — usually stateless servers behind a load balancer, with partitioned data.

---

### Q3. What does a load balancer do?

**Answer**

A load balancer sits in front of a group of servers and distributes incoming requests among them using a policy such as round robin, least connections, or hashing on a key. It health-checks the servers and stops sending traffic to unhealthy ones, and lets new servers join as capacity is added. To clients, the whole group looks like one endpoint.

---

### Q4. Why do stateless services scale more easily?

**Answer**

A stateless service keeps no per-user data in its own memory between requests: sessions live in tokens or a shared store, and data lives in databases or caches. Because any server can handle any request, you can add or remove servers freely, the load balancer can send each request anywhere, and a server crash loses no user state. Stateful servers tie users to particular machines, which complicates scaling and failover.

---

### Q5. What is a CDN, and how does it help scalability?

**Answer**

A content delivery network is a set of servers in many locations that cache responses close to users. When a user requests a cached file — an image, a video segment, a configuration file — the nearest edge serves it, so the request never reaches the origin servers. This cuts origin load dramatically (often by 90% or more for cacheable content) and lowers latency for users far from the data center.

---

## Intermediate

### Q1. How do read replicas help, and what is replication lag?

**Answer**

Read replicas are copies of a primary database that receive its changes continuously. Reads can be spread across replicas while all writes go to the primary, so read capacity grows by adding replicas. Replication is usually asynchronous, so replicas trail the primary by milliseconds to seconds — replication lag. A user who just wrote something might not see it if their next read hits a replica, so systems route "read your own write" requests to the primary or wait for the replica to catch up.

---

### Q2. What is sharding, and what is a hot shard?

**Answer**

Sharding partitions data across independent databases by a key, such as user ID or merchant ID; each shard stores and serves only its part, so storage and write capacity grow with the number of shards. A hot shard happens when the key distributes load unevenly — one huge merchant, one celebrity account, or a time-based key where all new writes go to "today" — so one shard is overloaded while others idle. Remedies include higher-cardinality keys, splitting hot keys, caching hot reads, and dedicated capacity for the biggest tenants.

---

### Q3. What is consistent hashing, and why is it used?

**Answer**

With plain `hash(key) mod N`, changing N remaps almost every key, forcing massive data movement or cache misses. Consistent hashing places both nodes and keys on a hash ring; each key belongs to the next node clockwise. Adding or removing a node moves only the keys in one arc — about 1/N of them. Virtual nodes (several ring positions per server) even out the distribution. It's used in distributed caches, databases, and load balancers that need stable key-to-node mapping.

---

### Q4. What is Little's law, and how do you use it?

**Answer**

Little's law states that in a stable system, the average number of items in the system equals the arrival rate times the average time each spends there: L = λ × W. At 40,000 requests per second with 0.2 s latency, 8,000 requests are in flight at any moment. Use it to size connection pools, thread pools, and concurrent streams, and to see that cutting latency directly cuts the concurrency — and resources — needed for the same throughput.

---

### Q5. Why do mobile clients need exponential backoff with jitter?

**Answer**

When a server struggles, millions of clients may fail at the same moment. If they all retry immediately, or after the same fixed delay, the retries arrive as another synchronized spike that keeps the server down. Exponential backoff increases the wait after each failure (500 ms, 1 s, 2 s …, capped), giving the server room to recover; jitter randomizes each client's delay so retries spread out over time. Clients should also cap attempts and respect `Retry-After` headers.

---

## Senior

### Q1. Why does latency grow sharply as a server approaches full utilization?

**Answer**

Requests arrive randomly, so even below full capacity they sometimes bunch up and wait in a queue. In the simplest queueing model, average time in the system is service time ÷ (1 − utilization): double the service time at 50% busy, five times at 80%, ten times at 90%, and a hundred times at 99%. Real systems differ, but the curve always bends sharply upward near saturation. That's why capacity plans target around 60–70% utilization at peak, and why monitoring tail latency (p95, p99) gives early warning before a service saturates.

---

### Q2. How would you estimate capacity for a push-triggered traffic spike?

**Answer**

Start with the audience and the response curve: users notified, the fraction who open, and how fast — push spikes concentrate in the first minute. Convert to opens per second, multiply by requests per open, and you have peak requests per second. Apply Little's law with expected latency for concurrency, divide by measured per-instance throughput, and add headroom (for example, plan for 70% utilization). Check every dependency — database queries per second, cache throughput, third-party limits — not just the API tier. Then reduce the number: stagger notifications, precompute, serve from a CDN. Validate with a load test at the estimated peak.

---

### Q3. What is a thundering herd, and how do you prevent it from mobile clients?

**Answer**

A thundering herd is a burst caused by many clients acting at the same moment: every device syncing at midnight, all apps refreshing after a push, or clients retrying in lockstep after an outage, or an expired cache entry that many clients request at once. Prevent it by randomizing schedules (initial delays and flex windows in WorkManager, `BGTaskScheduler` earliest dates), adding jitter to retries and polling, staggering push notifications, caching on the device, and on the server using request coalescing so only one request regenerates an expired cache entry. Rate limits and load shedding protect the server if clients misbehave anyway.

---

### Q4. When should work be asynchronous, and how do you communicate results back to the app?

**Answer**

Make work asynchronous when it's slow, bursty, or not needed to complete the user's immediate action: video transcoding, receipt generation, analytics, settlement, AI summaries. The API validates the request, enqueues a job, and returns `202 Accepted` with a job ID; workers process jobs at a steady rate so spikes wait in the queue rather than overloading downstream systems. Communicate results by push notification, a WebSocket or server-sent events channel, or polling a status endpoint with backoff. The app shows a pending state and must handle jobs that fail or take longer than expected.

---

### Q5. Why is cursor pagination more scalable than offset pagination?

**Answer**

Offset pagination (`LIMIT 30 OFFSET 30000`) makes the database find and discard 30,000 rows before returning 30, so deep pages get slower and costlier, and items shift when new rows arrive, causing duplicates or gaps. Cursor (keyset) pagination asks for rows after the last seen key (`WHERE (createdAt, id) < (?, ?) ORDER BY … LIMIT 30`), which an index answers with a direct seek: every page costs the same. It's stable under inserts, and it works naturally with infinite scroll on mobile.

---

## Staff Engineer

### Q1. Design EduVerse's results-day architecture for 2 million students.

**Answer**

Results don't change after publication, so precompute each student's result the night before into a small signed JSON file in object storage, served through a CDN with long cache lifetimes, and access-controlled with signed URLs or tokens. The app fetches its result from the CDN; the origin API handles only authentication, misses, and edge cases, sized from a capacity model (about 2,000 requests per second after a 95% hit rate). Stagger push notifications over several minutes, and have the app retry with exponential backoff and jitter, showing cached data where possible. Pre-warm the CDN, load-test the origin at the estimated peak, and add a kill switch to slow notifications. Monitor edge hit rate, origin latency, error rates, and app-reported failures in real time, with an incident runbook ready.

---

### Q2. How would you prepare a payments platform for a festival sale ten times larger than normal peak?

**Answer**

Build a capacity model per dependency — API tier, databases, caches, queues, fraud services, and bank or network partners, whose limits are often the real ceiling. Keep the payment path stateless and lean: move receipts, notifications, analytics, and reconciliation onto queues. Give the largest merchants isolated capacity so a hot tenant can't degrade others, pre-scale ahead of the event rather than relying on reactive autoscaling, and warm caches. Ensure every client retry is idempotent and jittered. Load-test at the target peak with production-like traffic, rehearse failover, and define load-shedding priorities (payments first, history and analytics later). During the event, watch success rates, latency percentiles, partner errors, and queue depths, with feature flags to switch off non-essential features.

---

### Q3. How would you scale an AI feature whose cost is dominated by GPU inference?

**Answer**

Measure capacity in tokens per second, not requests, and model cost per user. Reduce work first: cache answers for repeated questions, share cached prompt prefixes, trim context, route simple requests to smaller models, and run lightweight tasks on device. On the server, queue requests with per-user and per-tier rate limits, batch requests per GPU pass, and stream tokens so perceived latency stays low. Under overload, degrade gracefully — smaller model, shorter answers, or a "try again soon" message — rather than timing out. Autoscale GPU capacity on queue depth, and track tokens per user, cache hit rate, queue wait, and cost per successful answer.

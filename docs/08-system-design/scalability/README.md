# Scalability

> **Volume 8 – System Design**
>
> *"A system scales when a tenfold spike is a capacity question, not an outage."*

---

## 1. Introduction

At 10:00 on results day, EduVerse sends a push notification: "Your exam results are out." Two million students tap it. About 40% of them open the app within the first minute.

On a normal evening, EduVerse's backend handles about 1,200 requests per second. In that first minute, it receives about **40,000** — more than thirty times its usual load. Servers run out of threads, the database slows down, requests time out, the app retries, and the retries make it worse. Students see a spinner, then an error, on the one day they care most.

**Scalability** is a system's ability to handle more load — more users, more requests, more data — by adding resources, without being redesigned. A scalable design turns "40,000 requests per second" into a question of how many machines to run, or better, how to avoid most of that work entirely.

For a mobile engineer, scalability isn't only a backend topic. The **app is part of the system**: how often it polls, whether it retries with jitter, whether it batches requests, and whether it can use cached or precomputed data decide how much load millions of devices generate.

<!-- diagram: diagrams/01-results-day.mmd -->
```mermaid
flowchart TB
    N["10:00 · push: results are out"] --> S["2 million students<br/>40% open in the first minute"]
    S --> R["≈ 40,000 requests per second"]
    R --> X["normal evening: ≈ 1,200 per second"]
    X ~~~ F["33× the usual load<br/>servers time out · app shows errors"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Distinguish vertical and horizontal scaling, and explain why stateless services scale out.
* Use load balancers, read replicas, sharding, consistent hashing, queues, and CDNs.
* Estimate capacity with back-of-the-envelope numbers and Little's law.
* Explain why latency explodes as utilization approaches 100%.
* Design mobile clients that don't overload servers: jitter, backoff, batching, pagination, conditional requests.
* Choose between "add more servers" and "do less work" for traffic spikes.

---

## 2. Why Does Scalability Matter?

### From One Machine to Many

Early systems ran on one large computer. When load grew, you bought a bigger one — **vertical scaling**. That works until you reach the largest machine money can buy, and it leaves a single point of failure.

In the late 1990s, web companies hit that ceiling. Instead of bigger machines, they ran **many ordinary machines** behind a load balancer — **horizontal scaling** — and designed software so any machine could handle any request. Distributed databases, caches, and queues followed.

### Mobile Made Load Spikier

Mobile apps changed the shape of traffic. A single push notification can wake millions of devices at once. Every device that syncs at midnight, or retries immediately after an error, contributes to synchronized bursts. Sale days, salary days, exam results, and live classes create predictable but extreme peaks.

### Two Ways to Scale

1. **Add capacity** — more servers, bigger databases, more shards.
2. **Reduce work** — cache, precompute, batch, deduplicate, and smooth out demand.

The best designs do both, and lean on the second wherever possible, because work you avoid costs nothing and never fails.

> **Clarification:** **Performance** is how fast a system serves one request; **scalability** is how its capacity grows as load grows. A fast system can still fall over at ten times its normal traffic.

---

## 3. Problem Statement

> **How can a system serve ten or a hundred times its normal load — reliably and economically — and how should mobile clients behave so they don't create that load unnecessarily?**

### EduVerse

Results day (millions open the app in minutes); live classes where 50,000 students join at the start time; nightly offline-content sync from millions of devices.

### PayFlow

Salary-day and festival-sale payment peaks; one very large merchant generating a disproportionate share of traffic; settlement batches at the end of the day.

### Engineering Challenge

| Application     | Spike | Main scaling lever |
| --------------- | ----- | ------------------ |
| Messaging App | New Year's midnight messages | Partitioned message stores, queues |
| Video Streaming | Live match start | CDN, adaptive bitrate |
| FinTech App | Salary day, sales | Stateless APIs, sharding, idempotent retries |
| EdTech App | Results day, class start | Precompute + CDN, jittered clients |
| AI Assistant | Viral feature launch | Request queues, batching, rate limits, on-device models |

Engineers must decide:

* Which parts must scale with traffic, and which can be precomputed?
* Where is state, and can the request path be stateless?
* What are the peak numbers — requests per second, data size, concurrency?
* How do clients behave under errors — do they amplify or absorb the spike?

---

## 4. Internal Working

### Vertical vs Horizontal

<!-- diagram: diagrams/02-vertical-horizontal.mmd -->
```mermaid
flowchart TB
    subgraph V["Vertical · scale up"]
        v1["4 cores"] --> v2["64 cores"]
        v2 --> v3["hard ceiling<br/>single point of failure"]
    end
    subgraph H["Horizontal · scale out"]
        h1["1 server"] --> h2["N identical servers"]
        h2 --> h3["needs stateless design<br/>and a load balancer"]
    end
    V ~~~ H
```

| | Vertical (scale up) | Horizontal (scale out) |
| --- | --- | --- |
| How | Bigger machine | More machines |
| Limit | Largest available machine | Mostly cost and coordination |
| Failure | One machine down = outage | One machine down = less capacity |
| Software change | None | Must be stateless or partitioned |

### Stateless Services and Load Balancers

If an API server keeps no per-user state in memory — sessions live in a token or a shared store — then any server can handle any request. A **load balancer** spreads requests across servers (round robin, least connections, or by hash), removes unhealthy ones, and new servers can join under load (**autoscaling**).

<!-- diagram: diagrams/03-stateless-lb.mmd -->
```mermaid
flowchart TB
    C["Mobile clients"] --> LB["Load balancer"]
    LB --> A1["API server 1"]
    LB --> A2["API server 2"]
    LB --> A3["API server N"]
    A1 --> S["Shared state<br/>database · cache · token service"]
    A2 --> S
    A3 --> S
```

### Scaling the Database

The database is usually the hardest part to scale, because it holds the state.

* **Read replicas** copy the primary database; reads spread across replicas, writes go to the primary. Replication lag means a user may not immediately see their own write on a replica — route "read your own write" to the primary.
* **Sharding** (partitioning) splits data by a key — merchant ID, user ID — so each shard holds and serves only part of it. A key that's too popular creates a **hot shard**.
* **Consistent hashing** places shards on a hash ring so adding or removing one moves only about 1/N of the keys, instead of reshuffling everything ([HashMap](../../02-data-structures/09-hashmap/README.md) explains plain hashing).

<!-- diagram: diagrams/04-read-replicas.mmd -->
```mermaid
flowchart TB
    W["writes"] --> P["Primary"]
    P -->|"replicate · lag ~ms to s"| R1["Replica 1"]
    P --> R2["Replica 2"]
    Rd["reads"] --> R1
    Rd --> R2
    R2 ~~~ L["read-your-own-write:<br/>route the author to the primary"]
```

<!-- diagram: diagrams/05-sharding.mmd -->
```mermaid
flowchart TB
    K["merchantId"] --> H["shard = hash(merchantId) mod 4"]
    H --> S0["shard 0"]
    H --> S1["shard 1"]
    H --> S2["shard 2"]
    H --> S3["shard 3"]
    S3 ~~~ Hot["one huge merchant →<br/>hot shard"]
```

<!-- diagram: diagrams/06-consistent-hashing.mmd -->
```mermaid
flowchart TB
    R["hash ring 0 … 2³²"] --> N1["node A owns arc up to A"]
    R --> N2["node B owns arc up to B"]
    R --> N3["node C owns arc up to C"]
    N3 --> Add["add node D between B and C"]
    Add --> M["only keys from B to D move<br/>≈ 1/N of keys, not all"]
```

### Asynchronous Work

Not every request needs its work done immediately. Accepting a job into a [queue](../../02-data-structures/07-queue/README.md) and returning `202 Accepted` keeps the request fast; workers drain the queue at a steady rate, and spikes wait instead of overloading downstream systems.

<!-- diagram: diagrams/07-async-queue.mmd -->
```mermaid
flowchart TB
    App["app: submit assignment"] --> API["API · validate · enqueue"]
    API -->|"202 Accepted · 50 ms"| App
    API --> Q["queue"]
    Q --> W1["worker"]
    Q --> W2["worker"]
    W2 ~~~ Note["workers drain at a steady rate<br/>spikes wait in the queue"]
```

### CDNs and Caching

A **content delivery network (CDN)** caches responses at edge locations close to users. Static files — images, videos, app configuration, even precomputed JSON — can be served almost entirely from the edge. The [Caching](../caching/README.md) chapter covers this in depth.

<!-- diagram: diagrams/08-cdn.mmd -->
```mermaid
flowchart TB
    U["40,000 requests/s"] --> E["CDN edge caches"]
    E -->|"95% hits"| Done["served at the edge"]
    E -->|"5% misses<br/>≈ 2,000 requests/s"| O["origin servers"]
```

---

## 5. Capacity Model Representation

Scalability decisions start with numbers. A **capacity model** is the handful of figures that describe the load:

| Quantity | Meaning | Example (results day) |
| -------- | ------- | --------------------- |
| Users | People active in the window | 2,000,000 |
| Peak arrival rate | Requests per second at the worst moment | 40,000 |
| Latency (W) | Time a request spends in the system | 0.2 s |
| Concurrency (L) | Requests in flight at once | 8,000 |
| Per-instance capacity | Requests/s one server sustains | 500 |
| Target utilization | Planned load as a share of capacity | 70% |
| Payload | Bytes per response | 2 KB |

### Approximate Numbers Worth Knowing

These are well-known orders of magnitude; real values vary by hardware and network.

| Operation | Approximate time |
| --------- | ---------------: |
| Read from memory | ~100 ns |
| SSD random read | ~0.1 ms |
| Round trip within a data center | ~0.5 ms |
| Mobile network round trip (4G) | ~50–100 ms |
| Seconds in a day | 86,400 |

> **Note:** "Average requests per second" hides peaks. Daily traffic ÷ 86,400 gives the average; multiply by a peak factor (often 3–10×, far more for push-triggered events) to size systems.

---

## 6. Step-by-Step Execution

Let's estimate results-day capacity, then see how much a better design saves.

<!-- diagram: diagrams/12-capacity-estimate.mmd -->
```mermaid
flowchart TB
    S1["2,000,000 students × 40% in minute one"] --> S2["13,333 app opens per second"]
    S2 --> S3["× 3 requests per open<br/>= 40,000 requests/s"]
    S3 --> S4["÷ 500 per instance<br/>= 80 instances at 100%"]
    S4 --> S5["÷ 0.7 target utilization<br/>≈ 115 instances"]
```

**Step 1: Peak opens.** 2,000,000 students × 40% in the first minute = 800,000 opens in 60 seconds ≈ **13,333 opens per second**.

**Step 2: Requests.** Each open makes 3 requests (profile, results, config) → **40,000 requests per second**.

**Step 3: Concurrency.** With 0.2 s per request, Little's law gives 40,000 × 0.2 = **8,000 requests in flight** — enough to exhaust default connection pools and thread limits.

**Step 4: Instances.** At 500 requests per second per instance, that's 80 instances running at 100% — which no one should do. At a 70% target utilization: 80 ÷ 0.7 ≈ **115 instances**, and the database behind them must survive 40,000 queries per second.

**Step 5: Precompute.** Results don't change once published. Generate one small JSON file per student ahead of time (2 million × 2 KB ≈ 4 GB) and serve it from a CDN. With a 95% edge hit rate, the origin sees 5% of 40,000 = **2,000 requests per second** — about **6 instances** at 70% utilization.

**Step 6: Smooth the spike.** Instead of notifying everyone at 10:00:00, send notifications spread over 5 minutes. The same 800,000 opens now arrive at about 2,667 per second instead of 13,333 — five times lower peak.

**Step 7: Client behavior.** The app shows cached results if it already has them, and retries failures with exponential backoff and jitter rather than immediately — so a brief error doesn't multiply load.

The redesigned system needs roughly 20 times fewer origin servers, and the riskiest component — the database — barely notices the event.

---

## 7. Throughput and Latency

### Little's Law

For any stable system, **L = λ × W**: requests in flight equal the arrival rate times the time each spends inside. It holds regardless of the distribution of arrivals and is the quickest way to size connection pools, worker threads, and instance counts.

<!-- diagram: diagrams/09-littles-law.mmd -->
```mermaid
flowchart TB
    L["L = λ × W"] --> A["λ = 40,000 requests/s"]
    L --> B["W = 0.2 s per request"]
    A --> C["L = 8,000 requests in flight"]
    B --> C
    C --> D["size connection pools,<br/>threads, and instances for this"]
```

### Why Latency Explodes Near Full Utilization

In the simplest queueing model (one server, random arrivals), the average time in the system is **service time ÷ (1 − utilization)**. A request that takes 10 ms of work takes 20 ms at 50% utilization, 50 ms at 80%, 100 ms at 90%, and 1 s at 99%. Real systems differ in detail, but the shape is universal: the last 20% of capacity costs a disproportionate amount of latency.

<!-- diagram: diagrams/10-utilization.mmd -->
```mermaid
flowchart TB
    U["simple queue model:<br/>latency = service time ÷ (1 − utilization)"] --> A["50% busy → 2×"]
    A --> B["80% busy → 5×"]
    B --> C["90% busy → 10×"]
    C --> D["99% busy → 100×"]
    D --> R["run at ~60–70%<br/>leave headroom"]
```

That's why capacity plans target 60–70% utilization at peak, leaving headroom for bursts, failures, and deploys.

### Amdahl's Law

If part of each request is serialized — a single lock, a single primary database row, one slow downstream call — adding servers stops helping once that part dominates. Scaling means finding and removing the serial bottleneck, not just adding instances.

### Scaling Shapes

| Component | Scales by | Cost grows with |
| --------- | --------- | --------------- |
| Stateless API | Adding instances | Requests/s |
| CDN-served content | Edge caching | Bytes delivered (cheaply) |
| Database reads | Replicas, caches | Reads/s |
| Database writes | Sharding | Writes/s and hot keys |
| Queue workers | Adding workers | Backlog and processing time |

---

## 8. Data Growth and Storage

Traffic is one dimension; **data volume** is another.

| Data | Estimate | Strategy |
| ---- | -------- | -------- |
| Results files | 2 M × 2 KB ≈ 4 GB | Object storage + CDN |
| Payment records | Grows forever | Shard by merchant/account; archive old partitions |
| Analytics events | Billions per day | Append-only, partitioned by time |
| Media uploads | Large and growing | Object storage, lifecycle rules |

### Hot Keys and Hot Partitions

Sharding spreads load only if the key spreads evenly. A single celebrity account, one enormous merchant, or "today's date" as a partition key concentrates traffic on one shard. Remedies include splitting hot keys (appending a suffix and aggregating), caching hot reads, and choosing keys with high cardinality.

---

## 9. Advantages and Risks

**Advantages of a scalable design:**

* Spikes become capacity planning, not incidents.
* Cost grows roughly linearly with load.
* Failures of individual machines reduce capacity instead of causing outages.
* Precomputation and caching make most traffic nearly free.

**Risks:**

* **Hidden state** — in-memory sessions or caches that break when requests move between servers.
* **The database bottleneck** — stateless APIs scale; the shared database may not.
* **Hot shards** — uneven keys defeat partitioning.
* **Retry storms** — clients retrying immediately multiply load during incidents.
* **Synchronized clients** — scheduled jobs and pushes that fire at the same instant.
* **Over-engineering** — sharding before it's needed adds complexity that slows teams down.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
import kotlin.random.Random

/**
 * Exponential backoff with "full jitter": a random delay between 0 and
 * min(cap, base × 2^attempt). Spreads retries from many devices over time.
 */
fun backoffDelayMillis(
    attempt: Int,
    baseMillis: Long = 500,
    capMillis: Long = 30_000,
    random: Random = Random.Default,
): Long {
    val ceiling = (baseMillis shl attempt.coerceIn(0, 16)).coerceAtMost(capMillis)
    return random.nextLong(0, ceiling + 1)
}

fun main() {
    val rng = Random(42)
    for (attempt in 0..6) {
        val ceiling = (500L shl attempt).coerceAtMost(30_000)
        val samples = List(1_000) { backoffDelayMillis(attempt, random = rng) }
        println("attempt $attempt: up to $ceiling ms, average ${samples.average().toLong()} ms")
    }
}
```

What happens internally:

* The ceiling doubles each attempt (500 ms, 1 s, 2 s …) until it reaches the 30 s cap, so repeated failures back off quickly.
* The actual delay is uniformly random below the ceiling. A million devices that failed at the same moment retry spread across the whole window instead of all at once.
* In an app, the loop calls `delay(backoffDelayMillis(attempt))` between attempts, stops after a maximum number of attempts, and honors a server's `Retry-After` header when present.

---

## 11. Dart Example

```dart
/// Token bucket: allows bursts up to [capacity], refilling at [ratePerSecond].
class TokenBucket {
  TokenBucket({required this.capacity, required this.ratePerSecond, DateTime Function()? clock})
      : _clock = clock ?? DateTime.now,
        _tokens = capacity.toDouble() {
    _last = _clock();
  }

  final int capacity;
  final double ratePerSecond;
  final DateTime Function() _clock;
  double _tokens;
  late DateTime _last;

  /// Returns true if a request may be sent now.
  bool tryAcquire() {
    final now = _clock();
    final elapsed = now.difference(_last).inMicroseconds / 1e6;
    _last = now;
    _tokens = (_tokens + elapsed * ratePerSecond).clamp(0, capacity).toDouble();
    if (_tokens < 1) return false;
    _tokens -= 1;
    return true;
  }
}

void main() {
  var t = DateTime(2026, 1, 1);
  final bucket = TokenBucket(capacity: 3, ratePerSecond: 1, clock: () => t);
  print([for (var i = 0; i < 5; i++) bucket.tryAcquire()]);   // [true, true, true, false, false]
  t = t.add(const Duration(seconds: 2));
  print([bucket.tryAcquire(), bucket.tryAcquire(), bucket.tryAcquire()]);   // [true, true, false]
}
```

* A token bucket lets a client (or server) allow short bursts while capping the sustained rate — here, three immediate requests, then one per second.
* EduVerse uses it on the client to cap "refresh" taps and background polling, so a stuck UI or a bug can't flood the API.
* The injectable clock makes the limiter deterministic in tests.

---

## 12. Android Example

```kotlin
import android.content.Context
import androidx.work.*
import java.util.concurrent.TimeUnit
import kotlin.random.Random

/** Schedules daily content sync at a random time in a 6-hour window, never all devices at once. */
fun scheduleDailySync(context: Context) {
    val request = PeriodicWorkRequestBuilder<SyncWorker>(
        repeatInterval = 24, repeatIntervalTimeUnit = TimeUnit.HOURS,
        flexTimeInterval = 6, flexTimeIntervalUnit = TimeUnit.HOURS,     // run anywhere in the last 6 h
    )
        .setInitialDelay(Random.nextLong(0, 6 * 60), TimeUnit.MINUTES)  // per-device random offset
        .setConstraints(
            Constraints.Builder()
                .setRequiredNetworkType(NetworkType.UNMETERED)
                .setRequiresCharging(true)
                .build(),
        )
        .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS)
        .build()

    WorkManager.getInstance(context)
        .enqueueUniquePeriodicWork("daily-sync", ExistingPeriodicWorkPolicy.KEEP, request)
}

class SyncWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result = Result.success()   // fetch and store content here
}
```

* A random initial delay plus a flex window spreads millions of devices across hours instead of a single midnight spike.
* Constraints (unmetered network, charging) shift work to times that are cheap for the user and naturally staggered.
* `BackoffPolicy.EXPONENTIAL` makes failed syncs back off instead of hammering a struggling server.

<!-- diagram: diagrams/11-thundering-herd.mmd -->
```mermaid
flowchart TB
    subgraph Herd["no jitter"]
        h1["every device syncs<br/>at 00:00:00"] --> h2["one-second spike<br/>errors → retries → bigger spike"]
    end
    subgraph Jit["with jitter"]
        j1["each device waits<br/>random 0–300 s"] --> j2["same total work<br/>spread evenly"]
    end
    Herd ~~~ Jit
```

---

## 13. Flutter Example

```dart
import 'package:flutter/material.dart';

typedef HistoryPage = ({List<String> items, String? nextCursor});

class PaymentHistory extends StatefulWidget {
  const PaymentHistory({super.key, required this.fetch});
  final Future<HistoryPage> Function(String? cursor) fetch;   // GET /payments?after=<cursor>&limit=30

  @override
  State<PaymentHistory> createState() => _PaymentHistoryState();
}

class _PaymentHistoryState extends State<PaymentHistory> {
  final _items = <String>[];
  String? _cursor;
  bool _loading = false, _done = false;

  Future<void> _loadMore() async {
    if (_loading || _done) return;
    setState(() => _loading = true);
    final page = await widget.fetch(_cursor);
    if (!mounted) return;
    setState(() {
      _items.addAll(page.items);
      _cursor = page.nextCursor;
      _done = page.nextCursor == null;
      _loading = false;
    });
  }

  @override
  void initState() {
    super.initState();
    _loadMore();
  }

  @override
  Widget build(BuildContext context) => ListView.builder(
        itemCount: _items.length + (_done ? 0 : 1),
        itemBuilder: (context, i) {
          if (i >= _items.length) {
            _loadMore();                                   // reached the end: fetch the next page
            return const Center(child: CircularProgressIndicator());
          }
          return ListTile(title: Text(_items[i]));
        },
      );
}
```

* **Cursor pagination** asks for "30 items after this cursor". The server seeks directly via an index, so page 1,000 costs the same as page 1 — unlike `OFFSET`, which scans and discards rows.
* Loading only what the user scrolls to keeps both device memory and server load proportional to actual use.

---

## 14. iOS Example

```swift
import Foundation

/// Fetches a resource with a conditional request; a 304 response means "use your copy".
final class ConditionalFetcher {
    private var etags: [URL: String] = [:]
    private var bodies: [URL: Data] = [:]

    func fetch(_ url: URL) async throws -> Data {
        var request = URLRequest(url: url)
        request.cachePolicy = .reloadIgnoringLocalCacheData        // we manage validation ourselves
        if let etag = etags[url] { request.setValue(etag, forHTTPHeaderField: "If-None-Match") }

        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else { return data }

        if http.statusCode == 304, let cached = bodies[url] { return cached }   // unchanged
        if let etag = http.value(forHTTPHeaderField: "ETag") {
            etags[url] = etag
            bodies[url] = data
        }
        return data
    }
}
```

* The server compares `If-None-Match` with the current ETag and replies `304 Not Modified` with an empty body when nothing changed — a cheap response for both the server and the user's data plan.
* For config and catalog endpoints that change rarely, conditional requests cut bandwidth and server work dramatically. `URLCache` can also handle validation automatically when responses carry proper `Cache-Control` and `ETag` headers.

---

## 15. React Native Example

```ts
/** Collects lookups made within `windowMs` into one batched request (like a DataLoader). */
export function createBatcher<K, V>(
  fetchMany: (keys: K[]) => Promise<Map<K, V>>,
  windowMs = 10,
) {
  let pending = new Map<K, { resolve: (v: V | undefined) => void; reject: (e: unknown) => void }[]>();
  let timer: ReturnType<typeof setTimeout> | null = null;

  const flush = async () => {
    const batch = pending;
    pending = new Map();
    timer = null;
    try {
      const results = await fetchMany([...batch.keys()]);
      batch.forEach((waiters, key) => waiters.forEach((w) => w.resolve(results.get(key))));
    } catch (e) {
      batch.forEach((waiters) => waiters.forEach((w) => w.reject(e)));
    }
  };

  return (key: K): Promise<V | undefined> =>
    new Promise((resolve, reject) => {
      const waiters = pending.get(key) ?? [];
      waiters.push({ resolve, reject });
      pending.set(key, waiters);
      if (!timer) timer = setTimeout(flush, windowMs);
    });
}
```

* A feed with 30 rows, each asking for its merchant's logo URL, makes **one** request for 30 IDs instead of 30 requests; duplicate keys share a single entry.
* Fewer, larger requests reduce per-request overhead on the server and radio wake-ups on the phone.

---

## 16. FinTech Example

### Salary Day and Sales

PayFlow's payment API is stateless behind load balancers and scales out with autoscaling. Payment records are sharded by merchant ID. Every payment request carries an idempotency key ([HashMap](../../02-data-structures/09-hashmap/README.md#16-fintech-example)), so clients can retry safely — with backoff and jitter — without double charges.

### The Hot Merchant

One national retailer can generate a large share of all payments during a sale. With merchant-based sharding, its shard runs hot while others idle. PayFlow gives very large merchants dedicated capacity (their own shard or cell), caches their configuration aggressively, and moves non-urgent work — receipts, analytics, settlement — onto queues processed after the peak.

---

## 17. EdTech Example

| EduVerse event | Scaling approach |
| -------------- | ---------------- |
| Results day | Precomputed results on a CDN, staggered notifications |
| Live class start | Join tokens issued ahead; video via CDN; chat partitioned by class |
| Nightly content sync | Randomized WorkManager / BGTask scheduling |
| Assignment deadline rush | Uploads to object storage via pre-signed URLs; processing on queues |
| Leaderboards | Batched updates every few seconds, not per answer |

---

## 18. AI Example

* **GPU capacity is the bottleneck.** LLM inference is expensive and capacity is limited, so AI features scale with request queues, per-user rate limits, and batching several requests per GPU pass.
* **Tokens, not requests.** Capacity is measured in tokens per second: a request with a 6,000-token prompt costs far more than a short one. Trimming context and caching shared prompt prefixes increase effective capacity.
* **On-device offload.** Running small models on the phone — summaries, classification, autocomplete — removes that traffic from servers entirely, the ultimate "reduce work" strategy.
* **Graceful degradation.** Under overload, fall back to a smaller model or a cached answer rather than failing.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a global photo backup service, you would schedule device uploads with jitter and constraints to avoid synchronized peaks. |
| **Stripe** | If designing a payments API for flash sales, you would keep the request path stateless and require idempotency keys so clients can retry safely. |
| **Razorpay** | If designing for festival peaks, you would give the largest merchants isolated capacity so one hot merchant can't slow others. |
| **PhonePe** | If designing salary-day traffic handling, you would queue non-urgent work such as notifications and analytics until after the peak. |
| **Paytm** | If designing a passbook, you would page with cursors and cache recent pages on the device. |
| **Physics Wallah** | If designing results announcements, you would precompute results, serve them from a CDN, and stagger notifications. |
| **Teachmint** | If designing live classes, you would issue join tokens ahead of time and serve video from a CDN. |

---

## 20. Architecture Insight

A Staff Engineer approaches scale by asking **what work can disappear** before asking how many servers to add.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Scale strategy | Add capacity — simple, costly | Reduce work — precompute, cache, batch |
| State | Stateful servers — simple code | Stateless — scales out, survives failures |
| Database | Single primary — simple | Replicas and shards — capacity, complexity |
| Timing | Synchronous — immediate | Asynchronous queues — absorbs spikes |
| Clients | Naive retries and polling | Jitter, backoff, batching, conditional requests |

How experienced teams apply this:

* **Estimate peaks before launches** with a capacity model, and load-test at the estimated peak.
* **Make clients good citizens**: jittered schedules, capped retries, batching, and caching.
* **Precompute anything that doesn't change per request.**
* **Shard only when needed**, and pick high-cardinality keys when you do.

Experienced engineers ask:

> "What happens when every device does this at the same second?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse publishes board exam results for 2 million students at 10:00. The team expects 40% to open the app within a minute.

**Should the team:**

* **Option A** — Autoscale the API to about 115 instances and compute each result from the database when requested?
* **Option B** — Precompute each student's result as a static file served from a CDN, stagger notifications over 5 minutes, and have the app retry with backoff and jitter?

<!-- diagram: diagrams/13-results-decision.mmd -->
```mermaid
flowchart TB
    Start["results day<br/>40,000 requests/s peak"] --> A
    Start --> B
    subgraph A["Option A — scale the API"]
        A1["≈ 115 instances<br/>compute per request"] --> A2["database becomes<br/>the bottleneck"]
    end
    subgraph B["Option B — precompute + CDN + jitter"]
        B1["static result files<br/>at the edge"] --> B2["≈ 6 origin instances"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A can work, but it scales the wrong thing. Every request still hits the database — 40,000 queries per second in the first minute — and autoscaling reacts in minutes while the spike lasts seconds. Any slowdown triggers client retries, and the load grows further.

Option B recognizes that results don't change after publication. Static files on a CDN serve 95% of requests at the edge; the origin handles about 2,000 requests per second with roughly 6 instances. Staggered notifications cut the peak fivefold, and jittered retries prevent storms. The database only handles the precompute job, run calmly the night before.

Production systems choose **Option B**: reduce the work, then size what's left.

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

* Scalability is handling more load by adding resources without redesigning the system.
* Stateless services scale horizontally behind load balancers; databases scale with replicas, sharding, and consistent hashing.
* Queues absorb spikes; CDNs and caches remove most traffic from origin servers.
* Little's law (L = λW) sizes concurrency; latency grows sharply as utilization nears 100%.
* Back-of-the-envelope capacity models turn users into requests per second and instances.
* Mobile clients shape load: jitter, backoff, batching, pagination, and conditional requests prevent self-inflicted spikes.
* Prefer reducing work (precompute, cache, smooth) over adding capacity.

**Next chapters:** [Reliability](../reliability/README.md) · [Caching](../caching/README.md) · [Observability](../observability/README.md)

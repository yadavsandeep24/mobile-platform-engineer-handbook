# Scalability — Revision Sheet

## Remember These Concepts

* Scalability = handling more load by adding resources; performance = speed per request.
* Vertical scaling has a ceiling; horizontal scaling needs stateless services or partitioned data.
* Load balancers spread requests and remove unhealthy servers.
* Databases scale reads with replicas (watch replication lag) and writes with sharding (watch hot keys).
* Consistent hashing moves only ~1/N of keys when nodes change.
* Queues absorb spikes; CDNs and caches remove most traffic.
* Little's law: L = λ × W.
* Latency ≈ service time ÷ (1 − utilization): target 60–70% at peak.
* Mobile clients: jitter, exponential backoff, batching, cursor pagination, conditional requests.
* Prefer reducing work over adding capacity.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Horizontal / vertical scaling | More machines / bigger machine |
| Stateless service | Keeps no per-user state between requests |
| Load balancer | Distributes requests across servers |
| Read replica | Copy of the database for reads |
| Sharding | Partitioning data by key |
| Hot shard | Overloaded partition from uneven keys |
| Consistent hashing | Ring-based mapping stable under node changes |
| CDN | Edge caches near users |
| Thundering herd | Synchronized burst of clients |
| Jitter | Random delay that spreads clients out |
| Little's law | L = λW |

## Key Formulas / Rules

```
average rps   = daily requests ÷ 86,400
peak rps      = average × peak factor
in flight     = rps × latency            (Little's law)
instances     = peak rps ÷ (per-instance rps × target utilization)
latency       ≈ service time ÷ (1 − utilization)
backoff delay = random(0, min(cap, base × 2^attempt))
modulo resharding N → M moves most keys; consistent hashing moves ≈ (M − N)/M
```

## Related Chapters

* [Reliability](../reliability/README.md) — staying up when parts fail
* [Caching](../caching/README.md) — removing work at every layer
* [Observability](../observability/README.md) — seeing load and saturation
* [Queue](../../02-data-structures/07-queue/README.md) — the structure behind async work

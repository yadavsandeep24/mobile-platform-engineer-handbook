# Scalability — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Scale out | Stateless servers + load balancer |
| Database reads | Replicas + caches |
| Database writes | Sharding by high-cardinality key |
| Spikes | Queues, CDN, precompute, staggering |
| Sizing | Little's law + target utilization |
| Client duties | Jitter, backoff, batching, pagination, ETags |

## Capacity Quick Reference

| Formula | Use |
| ------- | --- |
| rps = daily ÷ 86,400 × peak factor | Peak request rate |
| L = λ × W | Concurrency, pool sizes |
| instances = rps ÷ (capacity × 0.7) | Server count with headroom |
| latency ≈ S ÷ (1 − ρ) | Why headroom matters |

| Utilization | Latency multiple |
| ----------: | ---------------: |
| 50% | 2× |
| 80% | 5× |
| 90% | 10× |
| 99% | 100× |

## Client-Side Scaling Tools

| Platform | Tool |
| -------- | ---- |
| Android | WorkManager initial delay + flex, backoff criteria |
| iOS | `BGTaskScheduler` earliest begin date, `URLCache`, ETags |
| Flutter | Cursor pagination, token-bucket limiter |
| React Native | Request batching, debounced refresh |
| All | Exponential backoff with full jitter, `Retry-After` |

## Production Checklist

- [ ] Capacity model for every launch and known peak
- [ ] Request path stateless; sessions in tokens or shared stores
- [ ] Hot keys identified; largest tenants isolated
- [ ] Non-urgent work moved to queues
- [ ] Cacheable responses served from a CDN
- [ ] Clients jitter schedules and retries, cap attempts
- [ ] Load test at estimated peak before the event

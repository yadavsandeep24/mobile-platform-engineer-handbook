# Vector Databases — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Job | Nearest vectors among millions, with filters |
| Default index | HNSW (fast, RAM-hungry) |
| Compact index | IVF-PQ (small, more tuning) |
| Quality metric | Recall@k vs exact search |
| Filters | During search or partitioned; never trust client tenant |
| Source of truth | Main database; index is rebuildable |

## Complexity Quick Reference

| Operation | Cost | Why |
| --------- | ---: | --- |
| Exact search | O(N · d) | Scores every vector |
| HNSW search | ~O(log N · M · d) typical | Few hops per layer |
| IVF search | O(nlist · d + nprobe/nlist · N · d) | Centroids + probed lists |
| PQ distance | O(m) | Table lookups |
| Delete | O(1) tombstone | Space reclaimed at compaction |

## Tuning Knobs

| Knob | Up | Down |
| ---- | -- | ---- |
| HNSW `M` | Better recall, more memory | Less memory |
| HNSW `efSearch` | Better recall, slower | Faster, lower recall |
| IVF `nprobe` | Better recall, slower | Faster, lower recall |
| PQ code size `m` | Better accuracy, bigger | Smaller, less accurate |

## Which Store?

| Scale | Choice |
| ----- | ------ |
| Thousands (device or server) | Brute force in memory or memory-mapped |
| Low millions, existing database | Vector extension in that database |
| Tens of millions+, high QPS | Dedicated vector database or search engine, sharded |

## Production Checklist

- [ ] One embedding model per index; `modelId` recorded
- [ ] Recall@k measured against exact search on real queries
- [ ] Filters applied during search; tenants as server-enforced namespaces
- [ ] Deletes propagate to index, replicas, and backups; compaction scheduled
- [ ] Memory planned for vectors + links + metadata + replicas
- [ ] Index freshness (publish → searchable) tracked as an SLO
- [ ] Index can be rebuilt from the source of truth

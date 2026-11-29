# Offline Sync — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Architecture | Local DB + outbox + sync engine |
| Push | Ordered, batched, idempotent mutation IDs |
| Pull | Delta by cursor, transactional apply |
| IDs | Client-generated UUIDs |
| Deletes | Tombstones |
| Ordering | Server order / versions, not device time |

## Conflict Strategy by Data Type

| Data | Strategy |
| ---- | -------- |
| Settings | LWW by server order |
| Records with fields | Three-way merge |
| Counters | G-counter / PN-counter |
| Sets, tags | OR-set |
| Collaborative text | Text CRDT / OT |
| Events, answers, messages | Append-only |
| Money, stock, seats | Server-authoritative intents |

## Platform Tools

| Platform | Local store | Background sync |
| -------- | ----------- | --------------- |
| Android | Room | WorkManager unique work |
| iOS | Core Data / SwiftData / SQLite | `BGTaskScheduler` |
| Flutter | Drift / sqflite | `workmanager` plugin |
| React Native | SQLite / WatermelonDB | Headless tasks, foreground sync |

## Production Checklist

- [ ] Data + outbox written in one transaction
- [ ] Mutation IDs deduplicated on the server
- [ ] Cursor saved only after applying changes
- [ ] Base version stored with each edit
- [ ] Tombstones with a retention policy
- [ ] No device timestamps in conflict resolution
- [ ] Offline data outside cache directories; migrations tested with pending outboxes
- [ ] Quiet, honest sync-state UI
- [ ] Monitoring: outbox age, conflict rate, sync errors

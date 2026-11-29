# Offline Sync — Revision Sheet

## Remember These Concepts

* Local-first: UI ↔ local database; sync engine in the background.
* Outbox: data + outbox row in one transaction; idempotent mutation IDs.
* Delta pull: changes since cursor; save cursor only after applying.
* Client UUIDs let records be created offline.
* Conflict rules per data type: LWW, server-authoritative, three-way merge, CRDT, user choice.
* Never resolve conflicts with device timestamps; use server order or versions.
* Deletes need tombstones; purge after all devices sync.
* Append-only data (answers, events) avoids conflicts.
* Money and inventory stay server-authoritative: offline actions are pending intents.
* Offline data is durable storage, not a cache.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Local-first | App works on local data, syncs later |
| Outbox | Durable queue of local changes |
| Cursor | Position in the server's change log |
| Delta sync | Transfer only changes |
| LWW | Last writer wins |
| Three-way merge | Merge using the common base version |
| CRDT | Data type whose merges always converge |
| G-counter | Per-replica counts, merge by max |
| Tombstone | Marker for a deleted record |
| Clock skew | Disagreement between device clocks |

## Key Formulas / Rules

```
three-way merge per field:
  local == remote → local
  local == base   → remote
  remote == base  → local
  else            → conflict
G-counter: merge(slot) = max(a[slot], b[slot]); value = Σ slots
pull: apply page in a transaction → then save cursor
push: delete outbox row only after the server confirms (duplicates count as confirmed)
```

## Related Chapters

* [Queue](../../02-data-structures/07-queue/README.md) — the outbox pattern
* [Caching](../caching/README.md) — disposable copies vs durable data
* [Reliability](../reliability/README.md) — idempotency and retries
* [Payment System](../payment-system/README.md) — server-authoritative ledgers

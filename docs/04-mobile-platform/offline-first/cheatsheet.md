# Offline-First — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Source of truth | Local database, observed by the UI |
| Writes | Database + outbox, one transaction |
| Connectivity | Validated, unmetered, unconstrained for big transfers |
| Freshness | max-age / max-stale + "last updated" labels |
| Storage | Durable app storage for anything needed offline |
| Upgrades | Explicit, tested migrations |

## Storage Choices

| Data | Android | iOS | Flutter | React Native |
| ---- | ------- | --- | ------- | ------------ |
| Settings | DataStore | `UserDefaults` | `shared_preferences` | MMKV |
| Secrets | Keystore | Keychain | `flutter_secure_storage` | Keychain/Keystore libs |
| Records | Room | SwiftData / Core Data | Drift / sqflite | SQLite libraries |
| Downloads | `filesDir` | Application Support | `path_provider` support dir | App documents dir |
| Caches | `cacheDir` | Caches | temporary dir | Caches dir |

## Connectivity Signals

| Meaning | Android | iOS | React Native |
| ------- | ------- | --- | ------------ |
| Internet confirmed | `NET_CAPABILITY_VALIDATED` | `NWPath.status == .satisfied` | `isInternetReachable === true` |
| Metered | not `NOT_METERED` | `isExpensive` | `details.isConnectionExpensive` |
| Data saver | Data Saver status | `isConstrained` | — |

## Costs

| Operation | Cost |
| --------- | ---: |
| Indexed local read | O(log n + rows) |
| Local write + outbox | O(log n), one transaction |
| Delta refresh | O(changed rows) |
| Table-rebuild migration | O(rows) |
| LRU eviction | O(k log k) |

## Production Checklist

- [ ] Every screen reads local data; network writes to the database
- [ ] Writes + outbox in one transaction; idempotent sync
- [ ] Validated connectivity; big transfers only on unmetered or with consent
- [ ] Freshness policy and "last updated" labels per dataset
- [ ] Downloads in durable storage, excluded from backup, with a state table
- [ ] Free-space checks, storage budget, storage screen
- [ ] Explicit migrations tested from every shipped version
- [ ] Sensitive caches encrypted and wiped on logout
- [ ] Metrics: outbox age, sync errors, storage per user, failed downloads

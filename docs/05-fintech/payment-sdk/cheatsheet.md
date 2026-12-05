# Payment SDK — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Public API | Small, typed, versioned |
| Card data | Only in SDK views |
| State | Reducer + effects, serializable |
| App switch | Save snapshot first |
| Behaviour changes | Remote config + kill switches |
| Dependencies | Few, broad ranges, optional modules |
| Threads | Work off main; callbacks on main |
| Telemetry | Stages and codes, redacted |
| Wrappers | Flutter/RN wrap native |

## Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Reducer step | O(1) | Match state and event |
| Snapshot save/restore | O(1) | Few small fields |
| Config evaluation | O(R) | *R* rules |
| Redaction | O(L) | Scan *L* characters |
| Batching | O(1) amortized | Append; flush every *B* |

## Release Gates

| Gate | Check |
| ---- | ----- |
| API | Compatibility check passes |
| Size | Per-module budget |
| Startup | No work in app launch |
| Tests | Device farm incl. process death |
| Flags | New flows default-off remotely |

## Production Checklist

- [ ] Optional modules with a BOM
- [ ] Snapshot before every app switch; restore resumes polling
- [ ] Remote config with defaults, cache and version targeting
- [ ] Consumer R8 rules; size tracked per build
- [ ] Main-thread callback contract documented
- [ ] Telemetry schema reviewed; redaction at source; opt-out
- [ ] Sandbox, test cards and sample apps per platform
- [ ] Support and deprecation policy published

# Learning Management System — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Content model | Tenant → course → module → lesson → item |
| Permissions | (person, role, scope) grants |
| Enrollment | State machine, pinned to a course version |
| Outline delivery | Small versioned JSON, ETag/304, CDN-cacheable |
| Progress | Item-level, idempotent events, monotonic fold |
| Locks | Prerequisite DAG, topological pass |
| Editing | Draft → publish immutable version |
| Paid access | Verified webhook → idempotent entitlement |

## Complexity

| Operation | Complexity |
| --------- | ---------: |
| Permission check | O(depth × grants) |
| Compute locks | O(V + E) |
| Cycle check on save | O(V + E) |
| Progress rollup | O(items) |
| Fold one event | O(1) |
| Outline revalidation (304) | O(1) |

## Standards

| Standard | Use it for |
| -------- | ---------- |
| LTI 1.3 | Launching external tools with signed identity |
| xAPI | Recording learning events from anywhere |
| SCORM | Running packaged third-party content |
| QTI | Importing and exporting questions |

## Production Checklist

- [ ] Progress keyed by stable item IDs
- [ ] Event IDs deduplicated; folds monotonic
- [ ] Published versions immutable; enrollments pinned
- [ ] Prerequisite cycle check in the editor
- [ ] Outline public-cacheable; progress `Cache-Control: private`
- [ ] Grants scoped; parent access limited to own children
- [ ] Entitlements granted only from verified webhooks; daily reconciliation
- [ ] One progress formula and rounding rule across platforms
- [ ] Minimal data about minors; retention and audit logs in place
- [ ] Monitoring: 304 ratio, duplicate rate, progress regressions, permission denials

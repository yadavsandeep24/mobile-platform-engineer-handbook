# Learning Management System — Revision Sheet

## Remember These Concepts

* An LMS stores courses, controls access, delivers content and records progress.
* Courses are trees: course → module → lesson → content item.
* Progress is keyed by stable item IDs, never by position or title.
* Permissions are grants: (person, role, scope); parents are scoped to a student.
* Enrollment is a state machine: invited, pending payment, active, completed, withdrawn, expired.
* Outlines are small, versioned and cacheable (ETag + 304); lesson bodies load lazily.
* Personal progress is private and never cached on shared CDNs.
* Prerequisites form a DAG; topological order computes locks in O(V + E).
* Progress events are idempotent (event IDs) and monotonic (never un-complete).
* Published courses are immutable versions; enrollments pin a version.
* Paid access comes from verified payment webhooks via idempotent entitlements.
* Minors' data: least privilege, minimal collection, retention limits, legal review.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Tenant | An organisation with its own users and data |
| Enrollment | A person's membership of a course, with a state |
| Grant | A role held within a scope |
| Outline | Compact course structure without lesson bodies |
| ETag | Version tag used for conditional requests |
| Prerequisite DAG | Lessons and "must finish first" edges, with no cycles |
| Entitlement | Right to access, usually granted by a purchase |
| SCORM | Packaging standard for launchable content |
| xAPI | Standard for recording learning events |
| LTI 1.3 | Signed launch of external tools from an LMS |
| QTI | Standard for exchanging test questions |

## Key Formulas / Rules

```
progress by count   = items done / items total
progress by minutes = Σ minutes of done items / Σ minutes of all items
lesson locked       ⇔ some prerequisite is not complete
lock computation    = Kahn's topological order, O(V + E); visited < V ⇒ cycle
fold(event):  if seen(eventId) → ignore
              state = max(state, event.state)   // not started < in progress < complete
              bestScore = max(bestScore, event.score)
```

## Related Chapters

* [Topological Sort](../../03-algorithms/09-topological-sort/README.md) — computing prerequisite order
* [Graph](../../02-data-structures/16-graph/README.md) — representing prerequisite edges
* [Caching](../../08-system-design/caching/README.md) — ETags and shared vs private caches
* [Offline Sync](../../08-system-design/offline-sync/README.md) — outboxes for progress events
* [Student ERP](../student-erp/README.md) — schools, sections and timetables around the LMS

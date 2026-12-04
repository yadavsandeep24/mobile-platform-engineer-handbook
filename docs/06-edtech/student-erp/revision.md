# Student ERP — Revision Sheet

## Remember These Concepts

* The ERP (SIS) is the school's system of record; the LMS handles learning content.
* One student ID is referenced by every module and never copied.
* Section enrollments are scoped by academic year; promotion adds rows.
* Guardians are relationships with explicit rights; `restricted` overrides everything.
* Admissions is a pipeline; only the final step creates a student record.
* Timetable clashes: group, sort by start, scan with the latest end — O(n log n).
* Money is integer paise; installments split exactly; payments allocated oldest-first.
* Invoices are state machines; allocations are rows; reconcile nightly.
* Tenant isolation is enforced in the database (row-level security).
* Devices get role-shaped, minimal data; sensitive reads are audited.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| SIS | Student Information System |
| Tenant | One school (or group) with isolated data |
| Section enrollment | Student in a section for a given year |
| Guardian flag | An explicit right such as pickup or fee payment |
| Timetable entry | Section + subject + teacher + room + slot |
| Clash | Overlapping entries sharing a teacher or room |
| Allocation | Part of a payment applied to one invoice |
| Reconciliation | Matching ERP payments with the provider's settlement |
| RLS | Row-level security in the database |
| Audit log | Append-only record of sensitive actions |

## Key Formulas / Rules

```
clash scan (sorted by start):  clash if next.start < latestEnd
installments:  base = total ~/ m ; first (total % m) parts get +1 paisa
late fee (bp): (amount × bp + 5000) ~/ 10000      // round half up
allocation:    for invoices by due date: take = min(left, outstanding)
time:          minutes since midnight, school's local time zone
```

## Related Chapters

* [Learning Management System](../lms/README.md) — courses and progress built on ERP sections
* [Attendance](../attendance/README.md) — marking against section rosters
* [Sorting](../../03-algorithms/02-sorting/README.md) — the O(n log n) step in clash detection
* [HashMap](../../02-data-structures/09-hashmap/README.md) — grouping entries by key
* [Payment System](../../08-system-design/payment-system/README.md) — idempotency, ledgers and reconciliation

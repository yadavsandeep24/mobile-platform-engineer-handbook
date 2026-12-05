# Student ERP — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Core | Students, guardians, year-scoped section enrollments |
| Modules | Admissions, timetable, fees, exams, transport, communication |
| Guardians | Relationship rows with rights flags |
| Timetable | Entries keyed by section, teacher, room, slot |
| Fees | Integer paise, invoices, payments, allocations |
| Tenancy | Shared DB + row-level security; dedicated DB for exceptions |
| Privacy | Role-shaped APIs, audit log, retention schedules |

## Complexity

| Operation | Complexity |
| --------- | ---------: |
| Clash check (sorted scan) | O(n log n) |
| Clash check (naive) | O(n²) |
| Guardian right check | O(1) |
| Installment split | O(m) |
| Payment allocation | O(k log k) |

## Who Sees What

| Role | Sees | Never sees |
| ---- | ---- | ---------- |
| Parent | Own children's records and fees | Other students |
| Teacher | Own timetable, own sections | Fees, unrelated medical notes |
| Gate staff | Today's pickup permissions | Marks, fees |
| Admin | School-wide records, audited | Other schools |

## Production Checklist

- [ ] `tenant_id` on every row, index and unique key; RLS enforced
- [ ] Cross-tenant leak tests in CI
- [ ] Enrollments scoped by year; promotion adds rows
- [ ] Guardian rights explicit; `restricted` checked on the server, two-person changes
- [ ] Money in integer paise; installments sum exactly
- [ ] Payments unique on provider reference; allocations as rows; nightly reconciliation
- [ ] Applicant data purged on schedule
- [ ] Device data role-filtered, encrypted, cleared on logout
- [ ] Sensitive reads and all writes audited; alerts on unusual access

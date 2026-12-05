# Student ERP — Interview Questions

## Beginner

1. What is a Student ERP or Student Information System?
2. Why should a student's enrollment in a section be scoped by academic year?
3. Why are guardians modelled as relationships with flags instead of a single "parent" field?
4. Why should fees be stored as integers in paise rather than as decimal rupees?
5. What is a timetable clash?

## Intermediate

1. How would you detect timetable clashes efficiently, and what is the complexity?
2. How do you split an annual fee into installments that add up exactly?
3. What data should a teacher's app receive, and what should it not receive?
4. How would you model admissions so that rejected applicants' data can be deleted safely?
5. How do you allocate a payment that covers several invoices?

## Senior

1. How do you enforce isolation between schools in a multi-tenant ERP?
2. How would you design the gate pickup feature with custody restrictions?
3. How do you design fee collection so that every payment reaches the right invoice exactly once?
4. How do you handle a parent with children in two different schools on the same platform?
5. What would you audit in a student ERP, and how would you store the audit log?

## Staff Engineer

1. Design the Student ERP for EduVerse to serve thousands of schools with parent, teacher and admin apps.
2. How would you migrate 2,000 single-tenant school databases to a shared multi-tenant database without downtime?
3. Define the data-protection architecture for an ERP whose users are mostly children.

---

# Model Interview Answers

## Beginner

### Q1. What is a Student ERP or Student Information System?

**Answer**

It is a school's system of record. It stores students, guardians, classes and sections, timetables, fees, exams and transport, all linked by one student ID. Parents, teachers and office staff each see the part they need through apps or the web. Because every module shares one record, changing a guardian's phone number updates it everywhere.

---

### Q2. Why should a student's enrollment in a section be scoped by academic year?

**Answer**

A student moves sections every year: 8-B this year, 9-A next year. If the system just edited a "section" field, last year's report cards and attendance would suddenly point at the wrong class. Storing one enrollment row per year keeps history true. Promotion adds a new row instead of overwriting the old one.

---

### Q3. Why are guardians modelled as relationships with flags instead of a single "parent" field?

**Answer**

Children often have several adults in their lives with different rights. A mother might pay fees and collect the child, a grandmother might only collect, and a parent under a court order might not be allowed contact at all. Separate flags such as `can_pickup`, `is_fee_payer` and `restricted` make each right explicit and checkable. A single "parent" field can't express these differences safely.

---

### Q4. Why should fees be stored as integers in paise rather than as decimal rupees?

**Answer**

Computers store decimal fractions like 0.1 in binary floating point, which can't represent them exactly, so sums drift: 0.1 + 0.2 becomes 0.30000000000000004. Over many invoices, the totals stop matching. Storing integer paise (₹1 = 100 paise) makes every addition exact. Formatting as rupees happens only when displaying.

---

### Q5. What is a timetable clash?

**Answer**

A clash is when two timetable entries overlap in time and share something that can't be in two places at once. A teacher clash means one teacher is booked for two classes at the same time. A room clash means two classes are booked into the same room at the same time. Back-to-back periods, where one ends exactly when the next starts, are not clashes.

---

## Intermediate

### Q1. How would you detect timetable clashes efficiently, and what is the complexity?

**Answer**

Group entries by (teacher, day) and separately by (room, day) using a hash map — O(n). Sort each group by start time and scan it, tracking the entry with the latest end so far; if the next entry starts before that end, it's a clash. Sorting dominates, so the total is O(n log n), versus O(n²) for comparing every pair. For 5,000 weekly entries, that's roughly 61,000 comparisons instead of 12.5 million. Store times as minutes since midnight so comparisons are integer comparisons.

---

### Q2. How do you split an annual fee into installments that add up exactly?

**Answer**

Work in integer paise. Divide the total by the number of installments using integer division to get a base amount, and compute the remainder. Give one extra paisa to the first `remainder` installments. For ₹50,000 in three parts: 5,000,000 ÷ 3 = 1,666,666 remainder 2, so the installments are ₹16,666.67, ₹16,666.67 and ₹16,666.66, summing exactly to ₹50,000. It's O(m) for m installments, and the rule should be identical on server and clients.

---

### Q3. What data should a teacher's app receive, and what should it not receive?

**Answer**

It should receive the teacher's own timetable and the rosters of their own sections: names, roll numbers, and attendance and assignment status for their subjects. It should not receive fee status, other classes' data, guardian contact details beyond what messaging needs, or medical notes unless they are relevant for that class (for example, an allergy for a lab session). Filtering happens on the server, because anything on a phone can be extracted. On mobile, the local database is encrypted and cleared on logout.

---

### Q4. How would you model admissions so that rejected applicants' data can be deleted safely?

**Answer**

Keep applications in their own tables — inquiry, application, documents, offer — separate from student records. Only the final step, after the admission fee is paid, creates a student record and copies the needed fields. Rejected or withdrawn applications then have a clear retention period, after which a scheduled job deletes their documents and personal data without touching any student tables. This is a direct application of data minimisation.

---

### Q5. How do you allocate a payment that covers several invoices?

**Answer**

Sort the student's open invoices by due date and apply the payment oldest-first: take the smaller of the remaining payment and each invoice's outstanding amount until the payment is used up. Any leftover becomes account credit. Store each step as an allocation row `(payment_id, invoice_id, amount)` instead of editing invoices, so history and refunds are traceable. It's O(k log k) for k open invoices, which is tiny.

---

## Senior

### Q1. How do you enforce isolation between schools in a multi-tenant ERP?

**Answer**

Put `tenant_id` on every row and include it in every index and unique constraint. Enforce filtering in the database with row-level security: the API sets a session variable from the authenticated token, and policies only expose rows for that tenant, so a forgotten `WHERE` can't leak data. Add automated cross-tenant tests in CI that try to read another tenant's IDs. Cache keys and object storage paths must also include the tenant. Monitor for any query that runs without a tenant context, and have a path to dedicated databases for tenants with contractual or residency needs.

---

### Q2. How would you design the gate pickup feature with custody restrictions?

**Answer**

The gate app fetches today's pickup list for its students: each child with allowed guardians, their photos, and a prominent warning for any `restricted` relationship. The final check is a server call when staff scan or select a guardian, so stale offline data can't release a child to a restricted person; if offline, the app shows a "call the office" fallback instead of approving. Changes to restrictions need two staff approvals and are audited. Every release is logged with time and staff ID, and guardians can be notified. Data on the gate device is limited to today and cleared daily.

---

### Q3. How do you design fee collection so that every payment reaches the right invoice exactly once?

**Answer**

Create the payment intent with an idempotency key tied to the invoice and attempt. Treat the provider's signed webhook as the source of truth: verify it, insert the payment with a unique constraint on the provider reference (duplicates become no-ops), and allocate it to invoices in the same transaction. Issue receipts from a gap-free per-school sequence. The app refreshes status when the parent returns from the payment app but never marks an invoice paid itself. A nightly reconciliation compares the provider's settlement file with ERP payments and alerts on mismatches; refunds reverse specific allocations.

---

### Q4. How do you handle a parent with children in two different schools on the same platform?

**Answer**

The parent has one platform identity (login) and a guardian record in each school's tenant, linked to that identity. On login, the app gets the list of linked guardian records across tenants and shows a combined child switcher. Each request carries the tenant of the selected child, so data access is still isolated per school; the platform never joins data across schools on the server. Local storage on the device is partitioned per tenant and child. Unlinking in one school (say, the child leaves) removes that tenant from the parent's view without affecting the other.

---

### Q5. What would you audit in a student ERP, and how would you store the audit log?

**Answer**

Audit writes to any student, guardian, mark, fee or custody record, and **reads** of sensitive records such as medical notes, custody orders and scholarship data. Each event records actor, action, entity, entity ID, time, source (app, web, API) and, for sensitive reads, a reason. Store it append-only — no updates or deletes for application roles — partitioned by month, and move old partitions to cheaper storage for the retention period. Build alerts for unusual patterns, like a staff account reading many records outside working hours, and give school admins a report.

---

## Staff Engineer

### Q1. Design the Student ERP for EduVerse to serve thousands of schools with parent, teacher and admin apps.

**Answer**

**Data model:** tenant → academic year → class → section; students with year-scoped section enrollments; guardians as relationships with rights flags; timetable entries; fee plans, invoices, payments and allocations in integer paise; append-only audit log.

**Services:** an identity and grants service; an SIS core; timetable (editor with clash checks, solver integration); fees (PayFlow integration, reconciliation); communication (via the notification platform). All modules reference the student ID from the core.

**Tenancy:** shared Postgres-style database with row-level security, `tenant_id` in every key, sharded by tenant as it grows; dedicated databases for exceptional tenants.

**Clients:** parent app with child switcher and fees; teacher app with timetable and rosters; admin web. APIs are role-shaped so devices only get what the role needs; local stores are encrypted and cleared on logout.

**SLOs and signals:** for example, availability during school morning peaks, fee webhook processing latency, reconciliation mismatch count, cross-tenant access attempts (should be zero), audit-alert volume.

**Rollout:** school by school, with data-import tooling and parallel runs of fee calculations against the old system before cut-over.

---

### Q2. How would you migrate 2,000 single-tenant school databases to a shared multi-tenant database without downtime?

**Answer**

First, make the shared schema a superset with `tenant_id` everywhere and RLS policies, and remap any IDs that could collide (or use globally unique IDs). Build a per-tenant migration pipeline: snapshot copy, then change-data capture to keep the shared copy in sync. For each tenant, verify row counts and checksums, then run read comparisons (shadow reads) between old and new. Cut over tenant by tenant during low-usage windows (evenings, holidays) by flipping a routing flag; keep the old database read-only for a rollback window. Start with small, friendly schools, then batches. Signals: migration lag, verification mismatches, error rates per tenant after cut-over, support tickets. Avoid fee-heavy dates like term starts.

---

### Q3. Define the data-protection architecture for an ERP whose users are mostly children.

**Answer**

**Collect less:** each field needs a stated purpose; avoid behavioural tracking; separate applicants from students so rejected data can be purged.

**Restrict access:** scoped grants for every role, guardian rights per relationship, row-level tenant isolation, role-shaped APIs, time-boxed and audited support access.

**Protect storage:** encryption at rest and in transit, field-level encryption for medical and custody data, encrypted device databases cleared on logout, no sensitive data in logs or analytics.

**Retain and delete:** retention schedules per data type, deletion jobs with verification, export tools for guardians' access requests.

**Third parties and AI:** data-processing agreements, minimum fields, opaque IDs, approved regions; no children's records in general-purpose prompts.

**Govern:** consent records that follow applicable law (for example DPDP, GDPR, COPPA, FERPA where relevant), reviewed by legal counsel; audit alerts; incident response with parent communication plans; privacy reviews for every new feature.

# Student ERP — Homework

## Exercise 1

Find all teacher clashes for Mr. Das on Tuesday: (a) 08:00–08:45, (b) 08:45–09:30, (c) 09:15–10:00, (d) 09:50–10:30, (e) 10:30–11:15. Show the sorted scan with the latest end at each step.

## Exercise 2

Split an annual fee of ₹37,000.00 into 4 installments in integer paise so they add up exactly. Then compute an illustrative 1.5% late fee on the last installment, rounded half up to whole paise.

## Exercise 3

A parent pays ₹10,000.00. Open invoices: library fee ₹1,200.00 due 10 June; tuition ₹8,500.00 due 1 June; bus ₹2,000.00 due 15 June. Allocate the payment oldest-first. What remains outstanding?

## Exercise 4

Ravi has guardians: mother (fees, messages, pickup), father (messages, restricted), uncle (pickup). For each, may they (a) collect Ravi from school, (b) receive his report card, (c) pay fees?

## Exercise 5

A developer writes `SELECT * FROM invoice WHERE state = 'OVERDUE'` for a reminder job and forgets the tenant filter. Describe what happens (a) with application-level filtering only, and (b) with row-level security keyed on a session tenant variable. What should the reminder job do instead?

---

# Model Homework Answers

### Exercise 1

Sorted by start: a, b, c, d, e.

| Entry | Start | Latest end before | Clash? | Latest end after |
| ----- | ----- | ----------------- | ------ | ---------------- |
| a | 08:00 | — | — | 08:45 |
| b | 08:45 | 08:45 | No (08:45 is not < 08:45) | 09:30 |
| c | 09:15 | 09:30 | **Yes — b and c** | 10:00 |
| d | 09:50 | 10:00 | **Yes — c and d** | 10:30 |
| e | 10:30 | 10:30 | No | 11:15 |

Two clashes: b–c and c–d.

---

### Exercise 2

3,700,000 paise ÷ 4 = 925,000 exactly, remainder 0. Installments: ₹9,250.00 × 4 = ₹37,000.00.

Late fee at 1.5% = 150 basis points: (925,000 × 150 + 5,000) ÷ 10,000 = (138,750,000 + 5,000) ÷ 10,000 = 13,875 (integer division) paise = **₹138.75**.

---

### Exercise 3

Order by due date: tuition (1 June), library (10 June), bus (15 June).

* Tuition: take ₹8,500.00 → payment left ₹1,500.00.
* Library: take ₹1,200.00 → left ₹300.00.
* Bus: take ₹300.00 → left ₹0.

Outstanding: bus ₹1,700.00. Allocations are three rows; tuition and library are paid, bus is partially paid.

---

### Exercise 4

| Guardian | Collect | Report card | Pay fees |
| -------- | ------- | ----------- | -------- |
| Mother | Yes | Yes (receives messages / academics) | Yes |
| Father | **No** — restricted overrides other flags | Depends on the order; restricted means the school follows the documented restriction, by default no | No |
| Uncle | Yes | No | No |

The `restricted` flag always wins, and the decision is checked on the server and audited.

---

### Exercise 5

(a) Application-level filtering only: the query returns overdue invoices from **every school**, and the job may send reminders with one school's data to another school's families — a serious data breach.

(b) With row-level security: if the session has no tenant set, the policy returns no rows (or errors), so nothing leaks; if a tenant is set, only that school's rows return.

The job should iterate over tenants explicitly: for each tenant, set the tenant context, query that tenant's overdue invoices, and send reminders, logging the tenant ID for each batch.

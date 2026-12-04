# Student ERP

> **Volume 6 – EdTech**
>
> *"A school runs on records: who the child is, who may collect them, where they should be, and what is owed."*

---

## 1. Introduction

It's 7:30 on a Monday at Green Valley School, which runs on EduVerse.

* **Meena**, a parent, opens the app. She has two children in the school. She wants Ravi's timetable for today and needs to pay the second fee installment before Friday.
* **Asha**, a science teacher, checks her timetable. Something is wrong: she is booked for two classes at 09:00.
* **Mr. Iyer**, the office administrator, is processing twelve new admissions and a refund for a family that moved away.
* At 3:15 pm, Ravi's grandmother arrives to collect him. The gate staff must know whether she is **allowed** to.

All of these depend on one system: the **Student ERP** (Enterprise Resource Planning for schools), also called a **Student Information System (SIS)**. It stores the school's operational records — students, guardians, classes, timetables, fees, exams and transport — and gives each person the slice they need.

The [LMS](../lms/README.md) answers "what is the student learning?". The ERP answers "who is this student, where should they be, and what does the school owe or expect?".

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    E["Student ERP<br/>Green Valley School"] --> P["parent app<br/>two children · fees due"]
    E --> T["teacher app<br/>today's timetable"]
    E --> A["admin web<br/>admissions · invoices"]
    P ~~~ T
    T ~~~ A
```

### Learning Objectives

After completing this chapter, you will be able to:

* Model a school's academic structure: years, terms, classes, sections and enrollments.
* Represent guardians and their permissions safely, including custody restrictions.
* Design an admissions pipeline as a state machine.
* Detect timetable clashes in O(n log n) time.
* Model fee invoices, installments and payments with exact money arithmetic.
* Choose a multi-tenancy model and enforce isolation in the database.
* Apply audit logging and data minimisation to children's records.

---

## 2. Why Was the Student ERP Invented?

### Paper Registers and Ledgers

Schools have always kept records: admission registers, attendance books, fee ledgers and mark sheets. On paper, each record lived in one office. Copying a student's details into five registers produced five slightly different versions.

### Spreadsheets Made Copies Faster, Not Fewer

The first digital step was spreadsheets. They were quick to start, but a spreadsheet has no permissions per row, no history of who changed what, and no link between "fee paid" in one file and "admission confirmed" in another.

### Integrated Systems

Universities and school groups adopted student information systems that put every module on **one database** with one student ID. Changing a guardian's phone number changed it everywhere. Later, cloud SaaS made these systems affordable for single schools, and parent mobile apps turned the ERP from an office tool into something families use daily.

### Why Earlier Approaches Failed

* **Duplicated records** — the fee office and the class teacher disagreed about a child's guardian.
* **No access control** — anyone with the spreadsheet saw medical notes and custody orders.
* **No history** — when a mark changed, nobody could say who changed it or why.
* **Floating-point money** — spreadsheet rounding produced invoices that didn't add up to the annual fee.

> **Clarification:** "ERP" comes from business software, where it means one integrated system for finance, inventory and HR. A student ERP applies the same idea — one integrated record — to a school.

---

## 3. Problem Statement

> **How do we keep one accurate, private record of each student and the school's operations around them, and give parents, teachers and staff exactly the parts they need, on any device?**

### EduVerse

* Thousands of schools, each with its own academic calendar, fee structure and timetable.
* Parents with several children, sometimes at different schools on the same platform.
* Teachers who use the app between classes on a phone.
* Sensitive records: medical needs, custody arrangements, scholarship status.

### PayFlow

* School fees are paid in installments, partially, late, or with scholarships.
* Each payment must reach exactly the right invoice, produce a receipt, and reconcile with the bank settlement.
* Refunds must be traceable to the original payment.

### Engineering Challenge

| Requirement | Why it is hard |
| ----------- | -------------- |
| One record per student | Admissions, fees, exams and transport all want to "own" it |
| Year-scoped data | Ravi is in 8-B this year and 9-A next year; both must stay true |
| Guardian permissions | Pickup, fee payment and messaging are different rights |
| Timetable without clashes | Hundreds of entries, teachers shared across sections |
| Exact money | Installments must add up to the paisa |
| Tenant isolation | One school must never see another's data |
| Children's privacy | Strict access, audit and retention rules |

Engineers must decide:

* Which entity is the core, and how do modules reference it?
* How do we scope records by time without duplicating them?
* How is isolation between schools enforced — in code or in the database?
* What does each role see on mobile, and what is never sent to the device?

---

## 4. Internal Working

### Modules Around One Core

<!-- diagram: diagrams/02-modules.mmd -->
```mermaid
flowchart TB
    SIS["student information core<br/>students · guardians · sections"] --> AD["admissions"]
    SIS --> TT["timetable"]
    SIS --> FE["fees"]
    SIS --> EX["exams and report cards"]
    SIS --> TR["transport"]
    SIS --> CM["communication"]
    AD ~~~ TT
    FE ~~~ EX
    TR ~~~ CM
```

The **student information core** owns identity: students, guardians, and their membership of sections. Every other module references the student by ID and never copies the student's name or guardian details into its own tables.

| Module | Owns | References |
| ------ | ---- | ---------- |
| Admissions | Applications, documents | Creates the student record at the end |
| Timetable | Slots, entries, rooms | Sections, teachers |
| Fees | Fee plans, invoices, payments | Student, payer guardian |
| Exams | Assessments, marks, report cards | Student, section, subject |
| Transport | Routes, stops, assignments | Student, guardians allowed to receive |
| Communication | Announcements, messages | Guardians, staff |

### Academic Structure

Time is part of the key. A student isn't "in 8-B"; they are "in 8-B **during 2026–27**".

<!-- diagram: diagrams/03-academic-structure.mmd -->
```mermaid
flowchart TB
    Y["academic year 2026–27"] --> T1["term 1"]
    Y --> T2["term 2"]
    Y --> C["class 8"]
    C --> S1["section 8-A"]
    C --> S2["section 8-B"]
    S2 --> E["student enrollment<br/>Ravi · roll no 14"]
```

A **section enrollment** row records `(student, section, academic_year, roll_no, from, to)`. Promotion to the next class creates a new row; the old one stays, so last year's report card still points at the right section.

### Guardians Are Relationships With Flags

<!-- diagram: diagrams/04-guardian-relations.mmd -->
```mermaid
flowchart TB
    R["student · Ravi"] --> M["guardian · mother<br/>fees · messages · pickup"]
    R --> F["guardian · father<br/>messages · no pickup"]
    R --> G["guardian · grandmother<br/>pickup only"]
    M ~~~ F
    F ~~~ G
```

Each `student_guardian` row stores the relationship and **explicit rights**:

| Flag | Meaning |
| ---- | ------- |
| `can_pickup` | Gate staff may release the child to this person |
| `receives_messages` | Gets school announcements about this child |
| `is_fee_payer` | Receives invoices; can pay |
| `can_view_academics` | Sees marks and report cards |
| `restricted` | A court order or school decision limits contact; overrides other flags |

> **Note:** Custody restrictions are safety-critical. They must be checked on the **server** and shown clearly to gate staff, and changes to them should require two staff approvals and leave an audit trail.

### Admissions Is a Pipeline

<!-- diagram: diagrams/05-admissions.mmd -->
```mermaid
flowchart TB
    I["inquiry"] --> A["application"]
    A --> D["documents verified"]
    D --> O["offer made"]
    O --> P["admission fee paid"]
    P --> S["student record created<br/>section assigned"]
    A -.-> X["rejected or withdrawn"]
    O -.-> X
```

Applicants aren't students. Keeping applications in their own tables means rejected applicants' documents can be deleted on schedule without touching student records — an important data-minimisation step.

### Timetable

<!-- diagram: diagrams/06-timetable-model.mmd -->
```mermaid
flowchart TB
    E["timetable entry"] --> S["section · 8-B"]
    E --> J["subject · Science"]
    E --> T["teacher · Asha"]
    S ~~~ R["room · Lab 2"]
    J ~~~ W["slot · Mon<br/>09:40–10:20"]
    E --> R
    E --> W
```

A timetable is a set of entries. Two kinds of clashes matter:

* **Teacher clash** — one teacher in two places at once.
* **Room clash** — two sections in one room at once.

Building a full timetable from constraints is a hard search problem (it generalises graph colouring), so schools usually use a solver or build it semi-manually. **Checking** a timetable for clashes is easy and fast, and that is what the editor runs on every change.

<!-- diagram: diagrams/07-clash-detection.mmd -->
```mermaid
flowchart TB
    A["all entries for a week"] --> G["group by teacher + day<br/>and by room + day"]
    G --> S["sort each group<br/>by start time"]
    S --> C["scan: start < latest end<br/>so far → clash"]
    C --> R["report clashes to<br/>the timetable editor"]
```

### Isolation Between Schools

Every row carries `tenant_id`. The safest systems enforce the filter in the **database** with row-level security (RLS), not only in application code, so a forgotten `WHERE` clause can't leak another school's data.

<!-- diagram: diagrams/11-tenant-isolation.mmd -->
```mermaid
flowchart TB
    Q["API request<br/>token: tenant = school 7"] --> S["session sets<br/>app.tenant_id = 7"]
    S --> D["row-level security policy<br/>tenant_id = current tenant"]
    D --> R["only school 7 rows<br/>returned"]
    D -.-> X["school 9 rows<br/>invisible"]
```

---

## 5. ERP Data Representation

### Core Tables

| Table | Key columns |
| ----- | ----------- |
| `student` | `id`, `tenant_id`, `name`, `date_of_birth`, `admission_no` |
| `guardian` | `id`, `tenant_id`, `name`, `phone`, `user_id` (app login) |
| `student_guardian` | `student_id`, `guardian_id`, `relation`, `can_pickup`, `is_fee_payer`, `restricted` |
| `section_enrollment` | `student_id`, `section_id`, `academic_year`, `roll_no`, `from`, `to` |
| `timetable_entry` | `id`, `section_id`, `subject_id`, `teacher_id`, `room_id`, `day`, `start_min`, `end_min` |
| `invoice` | `id`, `student_id`, `payer_guardian_id`, `amount_paise`, `due_date`, `state` |
| `payment` | `id`, `provider_ref`, `amount_paise`, `received_at` |
| `allocation` | `payment_id`, `invoice_id`, `amount_paise` |
| `audit_event` | `actor_id`, `action`, `entity`, `entity_id`, `at`, `reason` |

### Money as Integer Minor Units

Amounts are stored as **integers in paise** (₹1 = 100 paise), never as floating-point rupees. Binary floating point can't represent 0.1 exactly, so repeated additions drift. Integer paise add exactly. See [PayFlow's money rules](../../08-system-design/payment-system/README.md).

### Time as Minutes Since Midnight

Timetable times are stored as `start_min` and `end_min` (09:40 → 580). Comparing integers is simpler and faster than parsing strings, and a school's timetable is in the school's local time zone, which is stored once on the tenant.

### What Goes to the Phone

| Role | Sent to device | Never sent |
| ---- | -------------- | ---------- |
| Parent | Own children's timetable, invoices, announcements, report cards | Other students, staff notes, other guardians' contact details |
| Teacher | Own timetable, own sections' rosters (names, roll numbers) | Fee status, medical notes unless needed for their class |
| Gate staff | Today's pickup permissions for students in their gate list | Marks, fees |

> **Runtime caveat:** Anything sent to a phone can be extracted from it. The device cache is a convenience, not a security boundary: filter on the server, encrypt local databases where the platform allows (Android Keystore-backed keys, iOS Data Protection), and clear data on logout or profile switch.

---

## 6. Step-by-Step Execution

Asha's Monday entries, plus one other entry in Lab 2:

| # | Teacher | Section | Room | Time |
| - | ------- | ------- | ---- | ---- |
| 1 | Asha | 8-A Science | Lab 2 | 08:00–08:40 |
| 2 | Asha | 9-B Science | Lab 2 | 08:40–09:20 |
| 3 | Asha | 7-C Science | Room 7C | 09:00–09:40 |
| 4 | Asha | 8-B Science | Lab 2 | 09:40–10:20 |
| 5 | Vikram | 6-A Maths | Lab 2 | 09:40–10:20 |

**Step 1: Group by teacher and day.** Asha/Monday has entries 1–4. Vikram/Monday has entry 5.

**Step 2: Sort each group by start time.** Asha's are already in order: 08:00, 08:40, 09:00, 09:40.

**Step 3: Scan Asha's group.** Track the latest end time seen so far.

* Entry 1 ends 08:40. Latest end = 08:40.
* Entry 2 starts 08:40. Is 08:40 < 08:40? No — back-to-back periods are fine. Latest end = 09:20.
* Entry 3 starts 09:00. Is 09:00 < 09:20? **Yes → teacher clash between entries 2 and 3.** Latest end = 09:40.
* Entry 4 starts 09:40. Is 09:40 < 09:40? No. Latest end = 10:20.

<!-- diagram: diagrams/08-clash-walkthrough.mmd -->
```mermaid
flowchart TB
    A["08:00–08:40 · 8-A Science"] --> B["08:40–09:20 · 9-B Science<br/>starts at 08:40, ok"]
    B --> C["09:00–09:40 · 7-C Science<br/>starts before 09:20 → clash"]
    C --> D["09:40–10:20 · 8-B Science<br/>ok"]
```

**Step 4: Group by room and day.** Lab 2/Monday has entries 1, 2, 4, 5. Room 7C has entry 3.

**Step 5: Scan Lab 2.** Sorted: 08:00 (1), 08:40 (2), 09:40 (4), 09:40 (5). Entry 5 starts at 09:40, before entry 4 ends at 10:20 → **room clash between entries 4 and 5.**

**Step 6: Report.** The editor highlights two clashes: Asha is double-booked at 09:00, and Lab 2 is double-booked at 09:40.

> **Clarification:** Comparing each entry only with the one holding the latest end so far finds every overlapping pair where the earlier entry is that one. To list **all** overlapping pairs when three or more entries overlap, keep the set of entries still "open" instead of a single latest end. For a timetable editor, reporting at least one clash per problem slot is usually enough.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Clash check (n entries) | O(n log n) | Grouping is O(n) with a hash map; sorting dominates; the scan is O(n) |
| Naive clash check | O(n²) | Compares every pair of entries |
| Guardian permission check | O(1) | Indexed lookup on `(student_id, guardian_id)` |
| Parent home screen | O(children × items) | One query per module, filtered by the parent's children |
| Allocate one payment | O(k log k) | Sort the student's k open invoices by due date, then walk them |
| Installment split | O(m) | m installments |

**Why sorting helps:** once entries are in start-time order, any entry that overlaps an earlier one must start before the latest end seen so far. That turns a pairwise comparison into a single pass.

**Best case:** a teacher has 6 entries a day; sorting 6 items is trivial, so the whole week checks in microseconds.

**Worst case:** a large school with 5,000 entries a week (illustrative) needs about 5,000 × log₂ 5,000 ≈ 61,000 comparisons for sorting — still instant, compared with about 12.5 million pairs for the naive check.

---

## 8. Space Complexity

| Data | Grows with | Note |
| ---- | ---------- | ---- |
| Student and guardian records | Students × guardians | Small; kept for years per retention policy |
| Section enrollments | Students × years | One row per student per year |
| Timetable | Sections × periods per week | Rebuilt each term |
| Invoices and payments | Students × installments × years | Financial retention rules often require keeping these for years |
| Audit log | Every sensitive action | Append-only; usually the fastest-growing table |
| Clash check | O(n) | Grouping map plus sorted copies |

The audit log needs its own plan: partition by month, move old partitions to cheaper storage, and keep them for the period your policy and law require.

On the device, a parent's data is small: two children's timetables, a few invoices and recent announcements fit in a few hundred KB of local database (illustrative). Report-card PDFs are downloaded on demand.

---

## 9. Advantages and Risks

**Advantages:**

* One student ID across every module removes copies and disagreements.
* Year-scoped enrollments keep history accurate.
* Explicit guardian flags make safety-critical decisions (pickup) checkable.
* Integer money and invoice state machines make fees auditable.
* Database-enforced tenant isolation prevents cross-school leaks.

**Risks:**

* **Leaking across tenants** — a missing filter in one query.
* **Over-sharing to devices** — teachers' apps receiving medical or fee data they don't need.
* **Stale guardian data** — an old phone number receiving a child's report card.
* **Custody mistakes** — a restricted guardian allowed to collect a child.
* **Floating-point fees** — installments that don't sum to the total.
* **Overwriting history** — promoting a student by editing their section instead of adding a new enrollment.
* **Unlimited retention** — keeping rejected applicants' documents forever.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Timetable clash detection, by teacher and by room:

```kotlin
/** One timetable entry; times are minutes since midnight in the school's time zone. */
data class Entry(
    val id: Int, val teacher: String, val section: String,
    val room: String, val day: String, val start: Int, val end: Int,
)

data class Clash(val kind: String, val first: Int, val second: Int)

/**
 * Finds overlapping entries that share a key (teacher or room) on the same day.
 * Sorting each group costs O(n log n); the scan is O(n).
 */
fun findClashes(entries: List<Entry>, kind: String, key: (Entry) -> String): List<Clash> {
    val clashes = mutableListOf<Clash>()
    for ((_, group) in entries.groupBy { key(it) to it.day }) {
        val sorted = group.sortedBy { it.start }
        var latest = sorted.first()
        for (e in sorted.drop(1)) {
            if (e.start < latest.end) clashes += Clash(kind, latest.id, e.id)
            if (e.end > latest.end) latest = e
        }
    }
    return clashes
}

fun hhmm(h: Int, m: Int) = h * 60 + m

fun main() {
    val monday = listOf(
        Entry(1, "Asha", "8-A", "Lab 2", "Mon", hhmm(8, 0), hhmm(8, 40)),
        Entry(2, "Asha", "9-B", "Lab 2", "Mon", hhmm(8, 40), hhmm(9, 20)),
        Entry(3, "Asha", "7-C", "Room 7C", "Mon", hhmm(9, 0), hhmm(9, 40)),
        Entry(4, "Asha", "8-B", "Lab 2", "Mon", hhmm(9, 40), hhmm(10, 20)),
        Entry(5, "Vikram", "6-A", "Lab 2", "Mon", hhmm(9, 40), hhmm(10, 20)),
    )
    val clashes = findClashes(monday, "teacher") { it.teacher } + findClashes(monday, "room") { it.room }
    clashes.forEach(::println)
}
```

Output:

```text
Clash(kind=teacher, first=2, second=3)
Clash(kind=room, first=4, second=5)
```

What happens internally:

* `groupBy` builds a `LinkedHashMap` keyed by `(teacher, day)` pairs; Kotlin `Pair` and data classes provide `equals`/`hashCode`, so grouping is O(n).
* `sortedBy` copies each group into a new list and sorts it (TimSort on the JVM, O(k log k) for a group of k).
* `latest` holds the entry with the latest end so far. Back-to-back entries (`start == end`) aren't clashes, which is why the comparison is strict `<`.
* Running this on every edit in the timetable editor gives instant feedback; the full week is only a few thousand entries.

---

## 11. Dart Example

Splitting an annual fee into installments in integer paise, with an illustrative late fee:

```dart
/// Splits [totalPaise] into [count] installments that add up exactly.
/// Earlier installments absorb the remainder, one paisa each.
List<int> splitInstallments(int totalPaise, int count) {
  final base = totalPaise ~/ count;
  final remainder = totalPaise % count;
  return List.generate(count, (i) => base + (i < remainder ? 1 : 0));
}

/// Late fee in basis points (1% = 100 bp), rounded half up to whole paise.
int lateFee(int amountPaise, int basisPoints) => (amountPaise * basisPoints + 5000) ~/ 10000;

String rupees(int paise) {
  final r = paise ~/ 100;
  final p = (paise % 100).toString().padLeft(2, '0');
  return '₹$r.$p';
}

void main() {
  final parts = splitInstallments(5000000, 3); // ₹50,000.00 annual fee
  print(parts.map(rupees).join(' + '));
  print('sum = ${rupees(parts.reduce((a, b) => a + b))}');

  // Illustrative policy: 2% late fee on an overdue installment.
  final fee = lateFee(parts[1], 200);
  print('late fee on installment 2: ${rupees(fee)}');

  print('float sum: ${0.1 + 0.2}');           // why money is never a double
}
```

Output:

```text
₹16666.67 + ₹16666.67 + ₹16666.66
sum = ₹50000.00
late fee on installment 2: ₹333.33
float sum: 0.30000000000000004
```

* `~/` is Dart's integer division; `%` gives the remainder. The first two installments get one extra paisa, so the parts sum to exactly ₹50,000.00.
* Basis points keep percentage rates as integers too. 2% of 1,666,667 paise is 33,333.34 paise, which rounds to 33,333 paise (₹333.33).
* Dart `int` on the native VM is a 64-bit integer, plenty for fee amounts. On Flutter **web**, `int` is backed by JavaScript numbers, exact only up to 2⁵³ — still far beyond any school fee.
* In the UI, format with `intl`'s `NumberFormat.currency(locale: 'en_IN')` to get Indian digit grouping (₹16,666.67).

---

## 12. Android Example

A parent home screen that switches between children, backed by Room relations:

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import androidx.room.Dao
import androidx.room.Embedded
import androidx.room.Entity
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Relation
import androidx.room.Transaction
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.flow.stateIn

@Entity
data class Student(@PrimaryKey val id: String, val name: String, val sectionName: String)

@Entity
data class Invoice(
    @PrimaryKey val id: String,
    val studentId: String,
    val amountPaise: Long,
    val dueDateEpochDay: Long,
    val state: String,          // ISSUED, PARTIALLY_PAID, PAID, OVERDUE, WAIVED
)

data class StudentWithInvoices(
    @Embedded val student: Student,
    @Relation(parentColumn = "id", entityColumn = "studentId")
    val invoices: List<Invoice>,
)

@Dao
interface ParentDao {
    @Query("SELECT * FROM Student ORDER BY name")
    fun children(): Flow<List<Student>>

    @Transaction
    @Query("SELECT * FROM Student WHERE id = :studentId")
    fun childWithInvoices(studentId: String): Flow<StudentWithInvoices?>
}

class ParentHomeViewModel(private val dao: ParentDao) : ViewModel() {
    private val selectedId = MutableStateFlow<String?>(null)

    val children: StateFlow<List<Student>> =
        dao.children().stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    /** Switching child cancels the previous child's query and starts the new one. */
    @OptIn(ExperimentalCoroutinesApi::class)
    val selected: StateFlow<StudentWithInvoices?> = selectedId
        .flatMapLatest { id -> if (id == null) flowOf(null) else dao.childWithInvoices(id) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)

    fun select(studentId: String) {
        selectedId.value = studentId
    }
}
```

What happens internally:

* `@Relation` makes Room run a second query for invoices and stitch them onto each student. `@Transaction` runs both queries in one transaction, so the student and their invoices are a consistent snapshot.
* `flatMapLatest` cancels the previous child's database observation when the parent switches child, so stale results from the old child can never overwrite the new screen.
* The local database holds **only** this parent's children, because the server filtered the sync. Showing "all students" from a local table is safe only because the server never sent anyone else.
* On logout or profile switch, the app clears these tables; on shared family phones, that matters.

---

## 13. Flutter Example

A child switcher for parents using a `ChangeNotifier`:

```dart
import 'package:flutter/material.dart';

class Child {
  const Child(this.id, this.name, this.section);
  final String id;
  final String name;
  final String section;
}

class ParentHome extends ChangeNotifier {
  ParentHome(this.children) : _selected = children.isEmpty ? null : children.first;
  final List<Child> children;
  Child? _selected;
  Child? get selected => _selected;

  void select(Child child) {
    if (child.id == _selected?.id) return;
    _selected = child;
    notifyListeners();
  }
}

class ChildSwitcher extends StatelessWidget {
  const ChildSwitcher({super.key, required this.home});
  final ParentHome home;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: home,
      builder: (context, _) {
        final selected = home.selected;
        if (selected == null) return const Text('No children linked to this account');
        return SegmentedButton<String>(
          segments: [
            for (final c in home.children)
              ButtonSegment(value: c.id, label: Text('${c.name} · ${c.section}')),
          ],
          selected: {selected.id},
          onSelectionChanged: (ids) =>
              home.select(home.children.firstWhere((c) => c.id == ids.first)),
        );
      },
    );
  }
}
```

* `SegmentedButton` takes a `Set` of selected values; with the default single-selection mode it always holds exactly one.
* The child's name **and section** appear in each segment, so a parent with two children never pays the wrong child's fee by mistake.
* `select` ignores re-selecting the current child, avoiding needless rebuilds and refetches.
* Screens below the switcher listen to `home` and reload timetable and invoices for `selected`.

---

## 14. iOS Example

A teacher's day view with the `@Observable` macro (iOS 17+):

```swift
import SwiftUI
import Observation

struct Period: Identifiable {
    let id: Int
    let section: String
    let room: String
    let startMinute: Int
    let endMinute: Int
}

@Observable
final class TeacherDay {
    var periods: [Period] = []

    /// Periods that overlap the previous one; the editor should never publish these.
    var clashes: Set<Int> {
        var result = Set<Int>()
        var latestEnd = Int.min
        for p in periods.sorted(by: { $0.startMinute < $1.startMinute }) {
            if p.startMinute < latestEnd { result.insert(p.id) }
            latestEnd = max(latestEnd, p.endMinute)
        }
        return result
    }
}

struct TeacherDayView: View {
    let day: TeacherDay

    private func clock(_ minute: Int) -> String {
        String(format: "%02d:%02d", minute / 60, minute % 60)
    }

    var body: some View {
        List(day.periods.sorted { $0.startMinute < $1.startMinute }) { p in
            HStack {
                Text("\(clock(p.startMinute))–\(clock(p.endMinute))").monospacedDigit()
                Text("\(p.section) · \(p.room)")
                if day.clashes.contains(p.id) {
                    Label("Clash", systemImage: "exclamationmark.triangle.fill")
                        .foregroundStyle(.red)
                }
            }
        }
    }
}
```

* `@Observable` tracks which properties a view reads. `TeacherDayView` reads `periods`, so it re-renders when `periods` changes and ignores other properties.
* `TeacherDay` is a `final class` (a reference type) because several views share and observe one instance; `Period` is a struct, so each period is an immutable value.
* `clashes` is computed each time it is read. For a day of 6–8 periods that is trivial; for large lists, cache it when `periods` changes.
* No closures capture `self` here, so there is no retain cycle risk. If the model later starts a `Task` that refers to `self`, use `[weak self]` or cancel the task when the view disappears.

---

## 15. React Native Example

A fee-dues hook that refreshes when the app returns to the foreground:

```tsx
import { useCallback, useEffect, useState } from 'react';
import { AppState } from 'react-native';

type Invoice = { id: string; label: string; amountPaise: number; dueDate: string; state: string };

const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' });
export const formatPaise = (paise: number) => inr.format(paise / 100);

export function useFeeDues(studentId: string, load: (id: string) => Promise<Invoice[]>) {
  const [dues, setDues] = useState<Invoice[]>([]);

  const refresh = useCallback(async () => {
    const all = await load(studentId);
    setDues(all.filter((i) => i.state === 'ISSUED' || i.state === 'OVERDUE' || i.state === 'PARTIALLY_PAID'));
  }, [studentId, load]);

  useEffect(() => {
    let active = true;
    const run = () => { refresh().catch(() => { /* keep showing the last good list */ }); };
    run();
    const sub = AppState.addEventListener('change', (state) => {
      if (active && state === 'active') run();       // parent returns from the UPI app
    });
    return () => {
      active = false;
      sub.remove();                                   // no listener leak after unmount
    };
  }, [refresh]);

  const totalPaise = dues.reduce((sum, i) => sum + i.amountPaise, 0);
  return { dues, total: formatPaise(totalPaise), refresh };
}
```

What happens internally:

* After paying, parents often switch to a UPI app and come back. The `AppState` listener refreshes dues when the app becomes active again, so the paid invoice disappears.
* The cleanup removes the listener. Without it, every visit to the screen would add another listener, and each foreground would trigger several refreshes.
* Amounts stay as integer paise in the JS heap; only formatting divides by 100. JavaScript numbers are exact for integers up to 2⁵³, far beyond fee amounts.
* `Intl.NumberFormat` runs inside Hermes; with the `en-IN` locale it groups digits the Indian way (₹16,666.67) where the engine's Intl data supports it.

---

## 16. FinTech Example

### Collecting Fees With PayFlow

<!-- diagram: diagrams/09-invoice-lifecycle.mmd -->
```mermaid
flowchart TB
    I["issued"] -->|"part payment"| PP["partially paid"]
    I -->|"full payment"| P["paid"]
    PP -->|"remaining paid"| P
    I -->|"due date passes"| O["overdue"]
    O -->|"paid with late fee"| P
    I -->|"scholarship"| W["waived"]
    P -->|"refund"| R["refunded"]
```

<!-- diagram: diagrams/10-fee-payment.mmd -->
```mermaid
flowchart TB
    P["parent taps Pay ₹16,666.67"] --> I["PayFlow intent<br/>key: inv-881-attempt-1"]
    I --> U["UPI or card<br/>authorisation"]
    U --> W["verified webhook"]
    W --> A["allocate to invoice 881"]
    A --> R["receipt number issued<br/>push to parent"]
```

1. The parent taps **Pay** on installment 2. The app asks the ERP for a PayFlow payment intent; the idempotency key includes the invoice and attempt (`inv-881-attempt-1`).
2. The parent authorises with UPI or a card in PayFlow's checkout.
3. PayFlow sends a signed webhook. The ERP verifies the signature, records the `payment` row (unique on `provider_ref`) and **allocates** it to invoices.
4. The invoice moves to **paid** (or **partially paid**), a receipt number is issued from a gap-free sequence per school, and the parent gets a notification.
5. A nightly job reconciles PayFlow's settlement report with ERP payments and flags mismatches.

### Allocating a Payment

When a parent pays a round amount that covers several invoices, the ERP allocates **oldest due first**:

```kotlin
data class OpenInvoice(val id: String, val dueEpochDay: Long, val outstandingPaise: Long)
data class Allocation(val invoiceId: String, val paise: Long)

/** Applies [paymentPaise] to invoices in due-date order; returns allocations and any unapplied credit. */
fun allocate(paymentPaise: Long, open: List<OpenInvoice>): Pair<List<Allocation>, Long> {
    var left = paymentPaise
    val result = mutableListOf<Allocation>()
    for (inv in open.sortedBy { it.dueEpochDay }) {
        if (left == 0L) break
        val take = minOf(left, inv.outstandingPaise)
        result += Allocation(inv.id, take)
        left -= take
    }
    return result to left
}

fun main() {
    val open = listOf(
        OpenInvoice("transport-apr", 20_560, 300_000),
        OpenInvoice("tuition-q2", 20_545, 1_666_667),
    )
    println(allocate(2_000_000, open))
}
```

Output:

```text
([Allocation(invoiceId=tuition-q2, paise=1666667), Allocation(invoiceId=transport-apr, paise=300000)], 33333)
```

* Tuition (due earlier) is cleared first, then transport. The remaining 33,333 paise (₹333.33) becomes **credit** on the account rather than vanishing.
* Allocations are rows, not edits to the invoice amount, so the history of which payment paid what is never lost.
* Refunds reverse specific allocations and reference the original payment — essential for reconciliation and for the parent's trust.

> **Note:** Fee status is sensitive. Classmates and teachers should not see which families have overdue fees, and an overdue fee should never block a child's access to learning content.

---

## 17. EdTech Example

| EduVerse feature | ERP design |
| ---------------- | ---------- |
| Parent app | Server-filtered to own children; child switcher with name and section |
| Teacher app | Own timetable and rosters; clash warnings from the editor |
| Gate pickup | Today's pickup list with guardian photos and `restricted` flags, checked on the server |
| Promotions | New section enrollment per year; old rows kept |
| Admissions | Separate application tables; rejected documents purged on schedule |
| Fees | Integer paise, installment splits, allocations, nightly reconciliation |
| Multi-school groups | Each school a tenant; group admins get cross-tenant grants explicitly |
| Sensitive records | Audit log on every read and write |

<!-- diagram: diagrams/12-audit-log.mmd -->
```mermaid
flowchart TB
    U["staff opens Ravi's<br/>medical notes"] --> C["permission check"]
    C --> L["append audit event<br/>who · what · when · why"]
    L --> V["record shown"]
    L --> R["weekly review of<br/>unusual access"]
```

The ERP feeds other chapters: attendance is taken against section rosters ([Attendance](../attendance/README.md)), assignments are set per section ([Assignments](../assignments/README.md)), and absence messages reach guardians who have `receives_messages` set ([Notification System](../../08-system-design/notification-system/README.md)).

---

## 18. AI Example

* **Report-card comments as drafts.** A model can draft a comment from marks and attendance ("Ravi has improved steadily in science…"), but the teacher edits and approves it. Store that the comment was AI-assisted.
* **Early-warning flags need care.** Models that flag students "at risk" from attendance and marks can help counsellors, but they can encode bias and label children unfairly. Use them only as prompts for a human conversation, explain which signals triggered them, never make automated decisions about a child, and evaluate error rates across groups before use.
* **Timetabling is a solver problem, not a chatbot problem.** Constraint solvers (integer programming, local search) build timetables; an AI assistant can explain clashes or propose swaps, and the clash checker in this chapter validates every suggestion.
* **Office automation with guardrails.** Extracting fields from admission documents speeds up data entry, but staff confirm every field, and documents are processed under the school's data-processing agreement.
* **No children's records in general-purpose prompts.** Send only the fields a task needs, use opaque IDs, and keep processing within approved providers and regions.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Teachmint** | If designing a school ERP for many small schools, you would use a shared multi-tenant database with row-level security and tenant-scoped indexes. |
| **Google** | If designing classroom rosters synced from a school's records, you would treat the school's SIS as the source of truth and sync section memberships by stable IDs. |
| **Razorpay** | If designing school fee collection, you would allocate each verified payment to invoices oldest-first and keep allocations as separate rows for reconciliation. |
| **Cashfree** | If designing installment fee plans, you would store money in integer paise and split totals so installments always add up exactly. |
| **PhonePe** | If designing UPI fee payments from a parent's phone, you would refresh invoice status from the server when the parent returns from the payment app. |
| **Physics Wallah** | If designing a coaching centre's batch management, you would scope enrollments by session and keep past batches' records intact on promotion. |

---

## 20. Architecture Insight

A Staff Engineer sees the ERP as the school's **system of record**: it must be correct, private and boring.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Tenancy | DB per school — strong isolation, costly ops | Shared DB + RLS — efficient, needs discipline |
| Student data on devices | Rich offline cache — fast | Minimal, role-filtered — safer |
| Timetable | Auto-generated — fast to build | Semi-manual + clash checker — trusted by schools |
| Money | Decimal/float — easy | Integer minor units — exact |
| History | Update in place — simple | Year-scoped rows + audit log — explainable |
| Guardian rights | One "parent" role | Per-relationship flags — precise |

How experienced teams apply this:

* **One student ID, referenced everywhere**, never copied.
* **Time-scope enrollments** and promote by adding rows.
* **Enforce tenant isolation in the database**, and test it with cross-tenant queries in CI.
* **Store money as integers** and model payments, invoices and allocations separately.
* **Send devices only what the role needs**, and clear it on logout.
* **Audit sensitive reads**, not just writes.

Experienced engineers ask:

> "If a developer forgets a `WHERE tenant_id = ?` tomorrow, what stops one school from seeing another's children?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's ERP started with 20 schools, each in its own database. It now has 2,000 schools, and growth continues. Schema migrations take a whole night, connection pools are exhausted, and small schools cost almost as much to run as large ones.

**Should the team:**

* **Option A** — Keep one database per school and invest in automation for migrations, backups and connection pooling?
* **Option B** — Move to a shared multi-tenant database where every row has `tenant_id`, enforced with row-level security, and keep the option of a dedicated database for the few very large tenants that need it?

<!-- diagram: diagrams/13-tenancy-decision.mmd -->
```mermaid
flowchart TB
    Start["ERP grows from 20<br/>to 2,000 schools"] --> A
    Start --> B
    subgraph A["Option A — DB per school"]
        A1["strong isolation"] --> A2["2,000 migrations,<br/>backups, pools"]
    end
    subgraph B["Option B — shared DB + RLS"]
        B1["one schema,<br/>tenant_id everywhere"] --> B2["database enforces<br/>isolation"]
    end
    A ~~~ B
    B --> Pick["Choose B · isolate<br/>very large tenants"]
```

**Discussion:** Option A gives the strongest isolation: a bug in one query can't cross schools because the data isn't in the same database. But costs scale with the number of tenants, not with usage. Two thousand mostly idle databases each need migrations, backups, monitoring and connections, and every new feature must be rolled out 2,000 times.

Option B scales with usage. One schema, one migration, one pool, and small schools cost little. Its danger — a forgotten tenant filter — is addressed by enforcing isolation in the database (RLS policies keyed on a session variable set from the authenticated token), adding `tenant_id` to every index and unique constraint, and running automated cross-tenant leak tests in CI. A hybrid keeps a path to dedicated databases for tenants with contractual or data-residency requirements.

Production systems at this scale usually choose **Option B**, with dedicated isolation for the exceptions.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* A student ERP is the school's system of record: students, guardians, sections, timetables, fees, exams and transport.
* One student ID is referenced by every module; enrollments are scoped by academic year and never overwritten.
* Guardians are relationships with explicit rights; custody restrictions are checked on the server and audited.
* Timetable clashes are found by grouping, sorting and one scan: O(n log n) instead of O(n²).
* Fees use integer paise, exact installment splits, separate allocations and nightly reconciliation.
* Shared databases with row-level security scale to thousands of schools while keeping them isolated.
* Devices receive only role-appropriate data, and sensitive reads are audited.

**Next chapters:** [Attendance](../attendance/README.md) · [Assignments](../assignments/README.md) · [Payment System](../../08-system-design/payment-system/README.md)

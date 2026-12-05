# Learning Management System

> **Volume 6 – EdTech**
>
> *"A course is a contract: the same content, the same rules, and an honest record of progress for every learner."*

---

## 1. Introduction

Mrs. Asha Rao teaches Class 10 Physics at a school that uses EduVerse. On Sunday evening she publishes a new module, "Motion", with five lessons. Each lesson holds a short video, a reading and a quiz.

On Monday morning, 180 students open the course on Android phones, shared iPads and the school's web lab. Each of them must see:

* The **same outline** — no student sees half-published changes.
* **Their own progress** — Ravi finished two lessons on his phone last night; his tablet must agree.
* **Correct locks** — "Equations of motion" stays locked until "Acceleration" and "Graphs of motion" are both done.
* **Only what they're allowed to see** — a parent sees their child's progress, not the whole class.

The system that holds all of this is a **Learning Management System (LMS)**: software that stores courses, decides who can access them, delivers content, and records each learner's progress.

The LMS is the backbone of every other EdTech feature in this volume. Attendance, assignments, quizzes, video lessons, recommendations and the AI tutor all hang off its core objects: **courses, enrollments and progress**.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    T["teacher publishes<br/>Class 10 Physics"] --> L["LMS"]
    L --> P["phone · Android"]
    L --> I["tablet · iPad"]
    L --> W["web · school lab"]
    P ~~~ I
    I ~~~ W
    P --> Q["same outline everywhere?<br/>which lessons are unlocked?<br/>how much is done?"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Model a course as a hierarchy of modules, lessons and content items.
* Design roles and permissions as **role + scope** grants.
* Implement an enrollment state machine, including paid enrollments.
* Deliver a course outline to mobile apps efficiently with ETags and lazy loading.
* Compute progress and prerequisite locks correctly across devices.
* Explain why published courses should be **versioned** rather than edited in place.
* Recognise the main interoperability standards: SCORM, xAPI, LTI and QTI.

---

## 2. Why Was the LMS Invented?

### Teaching Moved Onto Computers Long Before Phones

Computer-based teaching is older than the personal computer. The **PLATO** system at the University of Illinois delivered lessons to terminals from the 1960s onward. Each early system stored its own lessons in its own format, so content written for one system couldn't move to another.

### Universities Needed One Place for Every Course

By the late 1990s, universities ran hundreds of courses online. Teachers emailed files, kept marks in spreadsheets, and posted announcements on personal web pages. Products such as Blackboard (1997) and the open-source Moodle (2002) gathered these jobs into one system: a course page, a gradebook, enrollments, and discussion boards.

### Content Needed to Be Portable

Organisations bought content from publishers and wanted it to run in any LMS. That pushed the industry towards standards:

| Standard | Year (approx.) | What it solves |
| -------- | -------------- | -------------- |
| **SCORM** | 2001 / 2004 | Packages content as a zip that any compliant LMS can launch and track |
| **QTI** | 2000s | Exchanges quiz and test questions between systems |
| **xAPI** | 2013 | Records learning events ("Ravi completed Lesson 2") from anywhere, including apps |
| **LTI 1.3** | 2019 | Launches an external tool from the LMS with a signed identity token |

### Why Earlier Approaches Failed

* **Files on shared drives** had no progress tracking and no access control.
* **Per-course websites** had no shared identity, so students logged in everywhere.
* **Mutable course pages** changed under students' feet and broke their progress records.

> **Clarification:** Today's mobile-first LMS is less about the "course page" and more about the **data model and APIs** behind it. The phone app is just one client among several, all reading the same courses, enrollments and progress.

---

## 3. Problem Statement

> **How do we deliver structured courses to many learners on many devices, control who can see and do what, and record progress that is correct, consistent and private?**

### EduVerse

EduVerse runs courses for schools (Class 6–12) and for adult learners preparing for entrance exams.

* A school has many classes; each class has sections (10-A, 10-B); each section takes many courses.
* Students use low-cost Android phones, often shared with siblings, and sometimes school iPads.
* Parents have a separate view of their children's progress.
* Teachers reorganise courses during the term.

### PayFlow

Paid courses on EduVerse use **PayFlow** for checkout.

* A course purchase must grant access exactly once, even when PayFlow's webhook arrives twice.
* A refund must revoke access cleanly.
* Access may be time-limited (for example, a one-year subscription).

### Engineering Challenge

| Requirement | Why it is hard |
| ----------- | -------------- |
| Consistent outline | Teachers edit while students read |
| Fast course open on 3G | The outline must be small and cacheable |
| Correct progress on every device | Events arrive late, twice, or out of order |
| Prerequisite locks | Depend on the student's state **and** the course graph |
| Fine-grained permissions | The same person is a teacher in one class and a parent in another |
| Minors' privacy | Progress data about children needs strict access and retention rules |

Engineers must decide:

* How is a course modelled so that it can change without breaking progress?
* How are permissions expressed so that they stay understandable?
* How does a phone learn about outline changes cheaply?
* When is a lesson "complete", and who decides?

---

## 4. Internal Working

### The Core Objects

| Object | What it is | Example |
| ------ | ---------- | ------- |
| **Tenant** | An organisation with its own users and data | "Green Valley School" |
| **Course** | A structured set of learning content | "Class 10 Physics" |
| **Module** | A group of lessons | "Motion" |
| **Lesson** | One sitting of learning | "Acceleration" |
| **Content item** | One video, reading, quiz or assignment | "Acceleration — video" |
| **Enrollment** | A link between a person and a course, with a state | Ravi → Physics, active |
| **Grant** | A role in a scope | Asha is *teacher* of *section 10-A* |
| **Progress record** | One learner's state for one content item | Ravi, video 17, complete |

### The Content Hierarchy

A course is a **tree**: each node has exactly one parent. This makes ordering, numbering ("Lesson 2.3") and rolling progress upwards simple.

<!-- diagram: diagrams/02-content-hierarchy.mmd -->
```mermaid
flowchart TB
    O["tenant · school or institute"] --> C["course · Class 10 Physics"]
    C --> M1["module · Motion"]
    C --> M2["module · Electricity"]
    M1 --> L1["lesson · Speed and velocity"]
    M1 --> L2["lesson · Acceleration"]
    L1 --> V["video item"]
    L1 --> R["reading item"]
    L1 --> Q["quiz item"]
```

> **Simplified model:** Real systems often let one content item appear in several courses (a shared video). They store the item once and reference it from several tree positions. The tree describes **placement**; the item is shared data.

### Roles Are Grants in a Scope

A simple "role" column on the user table fails quickly. Asha is a teacher of 10-A, a parent of Ravi (who is in 8-B), and a student in a teacher-training course.

So permissions are **grants**: `(person, role, scope)`. A scope is a node: tenant, course, section, or a single student (for parents).

<!-- diagram: diagrams/03-roles-scopes.mmd -->
```mermaid
flowchart TB
    U["person · Asha"] --> G1["grant: teacher<br/>scope: Physics 10-A"]
    U --> G2["grant: parent<br/>scope: student Ravi"]
    U --> G3["grant: student<br/>scope: Teacher PD course"]
    G1 --> A1["can grade 10-A work"]
    G2 --> A2["can view Ravi's progress"]
    G3 --> A3["can take PD lessons"]
```

A permission check asks: *does this person hold a grant whose role allows this action, on this object or any ancestor of it?* This is **role-based access control (RBAC)** with **scoping**.

> **Note:** Parent access is a grant scoped to a **student**, not to a course. That keeps a parent from seeing classmates' data even when they share a course.

### Enrollment Is a State Machine

An enrollment is not a yes/no flag. It moves through states, and each state decides what the student can do.

<!-- diagram: diagrams/04-enrollment-lifecycle.mmd -->
```mermaid
flowchart TB
    I["invited"] -->|"accepts"| A["active"]
    P["pending payment"] -->|"payment confirmed"| A
    A -->|"finishes course"| C["completed"]
    A -->|"drops or is removed"| W["withdrawn"]
    A -->|"access window ends"| E["expired"]
    E -->|"renews"| A
    W -->|"re-enrolled"| A
```

| State | Can open lessons? | Shows in roster? | Keeps progress? |
| ----- | ----------------- | ---------------- | --------------- |
| invited | No | Yes (greyed) | — |
| pending payment | Preview only | No | — |
| active | Yes | Yes | Yes |
| completed | Yes (review) | Yes | Yes, frozen |
| withdrawn | No | No | Yes, retained per policy |
| expired | No | No | Yes |

### Delivering the Outline to the App

Opening a course should take one small request. The server returns a compact **outline**: IDs, titles, order, item types, durations and prerequisite IDs — but not the lesson bodies or video URLs.

The response carries an **ETag** (a version tag). Next time, the app sends `If-None-Match`. If nothing changed, the server returns **304 Not Modified** with no body. This is standard HTTP caching, covered in [Caching](../../08-system-design/caching/README.md).

<!-- diagram: diagrams/05-outline-manifest.mmd -->
```mermaid
flowchart TB
    O["open course"] --> C{"outline cached?"}
    C -->|"no"| G["GET /courses/42/outline"]
    C -->|"yes"| R["GET with If-None-Match: v17"]
    R -->|"304 Not Modified"| U["use cached outline"]
    R -->|"200 + ETag v18"| S["store new outline"]
    G --> S
    S --> U
    U --> Lz["fetch lesson bodies<br/>only when opened"]
```

### Step-by-Step: Opening a Course

1. The app reads the cached outline from its local database and renders it immediately.
2. In the background, it revalidates the outline with the ETag.
3. It fetches the student's **progress rollup** for the course (a separate, per-user response).
4. It computes lock states locally from the outline's prerequisites and the progress.
5. When the student opens a lesson, it fetches that lesson's body and signed media URLs.

The outline is **shared** by every student on the same course version, so it caches well on CDNs. Progress is **per student** and must never be cached on a shared CDN.

---

## 5. Course Representation

### Outline Document

```json
{
  "courseId": "c42",
  "version": 3,
  "title": "Class 10 Physics",
  "modules": [
    {
      "id": "m1",
      "title": "Motion",
      "lessons": [
        { "id": "L1", "title": "Speed", "prereqs": [], "items": [
          { "id": "i1", "type": "video", "minutes": 8 },
          { "id": "i2", "type": "reading", "minutes": 5 },
          { "id": "i3", "type": "quiz", "minutes": 6, "passMark": 0.6 }
        ]},
        { "id": "L4", "title": "Equations of motion", "prereqs": ["L2", "L3"], "items": [] }
      ]
    }
  ]
}
```

### Relational Model on the Server

| Table | Key columns |
| ----- | ----------- |
| `course_version` | `course_id`, `version`, `published_at`, `outline_json` |
| `lesson_prereq` | `course_id`, `version`, `lesson_id`, `prereq_lesson_id` |
| `enrollment` | `id`, `person_id`, `course_id`, `pinned_version`, `state`, `expires_at` |
| `grant` | `person_id`, `role`, `scope_type`, `scope_id` |
| `item_progress` | `person_id`, `item_id`, `state`, `best_score`, `updated_at` |

Two design choices matter most:

* **Progress is keyed by item ID, not by position.** Moving a lesson from position 2 to 4 must not move anyone's progress.
* **Item IDs are stable across versions.** Version 3 and version 4 of a course share IDs for unchanged items, so progress carries over.

Teachers never edit a published version. They edit a **draft**; publishing freezes it as a new immutable version, and each enrollment records the version it is pinned to.

<!-- diagram: diagrams/06-versioned-publish.mmd -->
```mermaid
flowchart TB
    D["draft · editable"] -->|"publish"| V1["version 1 · immutable"]
    D -->|"publish again"| V2["version 2 · immutable"]
    V1 --> S1["cohort A pinned to v1"]
    V2 --> S2["new cohort B on v2"]
    S1 -.->|"opt-in migrate<br/>progress mapped by item ID"| V2
```

### On the Device

| Platform | Typical store |
| -------- | ------------- |
| Android | Room tables for outline and progress; `Flow` for observation |
| iOS | SwiftData or Core Data, or a `Codable` JSON file for the outline |
| Flutter | Drift or sqflite; outline JSON cached as a blob |
| React Native | SQLite or AsyncStorage for the outline; SQLite for progress |

> **Runtime caveat:** On the JVM (Android) and the Dart VM, a parsed outline with a few hundred lessons is a graph of many small objects. Parse it once, keep it in a repository, and expose immutable snapshots, rather than re-parsing JSON on every screen. On iOS, decode into Swift **structs** (value types): copies are cheap to reason about and can't be mutated behind a view's back.

---

## 6. Step-by-Step Execution

Ravi is enrolled in the "Motion" module. Its prerequisite graph is:

<!-- diagram: diagrams/08-prerequisite-dag.mmd -->
```mermaid
flowchart TB
    S["L1 Speed"] --> A["L2 Acceleration"]
    S --> G["L3 Graphs of motion"]
    A --> E["L4 Equations of motion"]
    G --> E
    E --> Q["L5 Module test"]
```

| Lesson | Prerequisites | Items | Ravi has completed |
| ------ | ------------- | ----: | ------------------ |
| L1 Speed | — | 3 | 3 of 3 |
| L2 Acceleration | L1 | 2 | 2 of 2 |
| L3 Graphs of motion | L1 | 2 | 1 of 2 (video only) |
| L4 Equations of motion | L2, L3 | 3 | 0 of 3 |
| L5 Module test | L4 | 1 | 0 of 1 |

**Step 1: Order the lessons topologically.** A **topological order** lists every lesson after all of its prerequisites: L1, L2, L3, L4, L5. Kahn's algorithm produces it in O(V + E) time ([Topological Sort](../../03-algorithms/09-topological-sort/README.md)).

**Step 2: Visit L1.** No prerequisites, so it is not locked. All 3 items are done → **complete**.

**Step 3: Visit L2.** Its only prerequisite, L1, is complete → not locked. 2 of 2 done → **complete**.

**Step 4: Visit L3.** L1 is complete → not locked. 1 of 2 done → **available** (started but unfinished).

**Step 5: Visit L4.** Prerequisites L2 (complete) and L3 (not complete) → **locked**.

**Step 6: Visit L5.** Its prerequisite L4 is not complete → **locked**.

**Step 7: Roll up progress.** Completed items: 3 + 2 + 1 = 6. Total items: 3 + 2 + 2 + 3 + 1 = 11. Progress = 6 / 11 ≈ **55%**.

<!-- diagram: diagrams/09-unlock-walkthrough.mmd -->
```mermaid
flowchart TB
    L1["L1 · complete"] --> L2["L2 · complete"]
    L1 --> L3["L3 · available"]
    L2 --> L4["L4 · locked<br/>waits for L3"]
    L3 --> L4
    L4 --> L5["L5 · locked"]
```

Because we visit in topological order, each lesson's prerequisites already have their final state when we reach it. One pass is enough.

> **Clarification:** "Progress = items done ÷ items total" treats a 2-minute reading the same as a 20-minute video. Many products weight by estimated minutes instead. Section 11 shows the weighted version; pick one rule and show it consistently on every device.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Permission check | O(d · g) | Walk up to `d` ancestors of the object, checking the person's `g` grants (usually a handful); an index on grants makes each check a lookup |
| Compute locks | O(V + E) | Each lesson (V) and each prerequisite edge (E) is visited once in topological order |
| Detect a prerequisite cycle | O(V + E) | Kahn's algorithm ends with unvisited lessons if there is a cycle |
| Progress rollup | O(I) | Each content item (I) is counted once |
| Outline revalidation | O(1) server work on 304 | The server compares one ETag; no outline is serialised |
| Fold one progress event | O(1) | One upsert keyed by `(person, item)` |

**Best case:** opening a cached course with an unchanged ETag costs one tiny 304 response plus O(V + E + I) local work — microseconds for a course of a few hundred lessons.

**Worst case:** the first open on a new device downloads the outline and the full progress rollup. Both grow with course size, so very large courses (thousands of items) should paginate progress by module.

> **Note:** The teacher-side check that a new prerequisite doesn't create a cycle also costs O(V + E). Run it when saving the draft, not on students' devices.

---

## 8. Space Complexity

| Data | Size grows with | Illustrative size |
| ---- | --------------- | ----------------- |
| Outline | Lessons and items in one course version | Tens of KB of JSON for a few hundred items (illustrative) |
| Progress rollup | Items × one small record | A few bytes to tens of bytes per item |
| Server progress table | Learners × items they touched | The largest table in most LMSs |
| Course versions | Number of publishes | Each version stores an outline snapshot |

The server-side `item_progress` table is the one to plan for. With 1 million learners each touching 500 items (illustrative), it holds 500 million rows. It is partitioned by tenant or by person, and only recent, active rows stay in hot storage.

On the device, the outline plus progress for a dozen courses is small. Media (videos, PDFs) is what consumes storage; that is covered in [Offline Learning](../offline-learning/README.md).

---

## 9. Advantages and Risks

**Advantages of a well-designed LMS core:**

* One source of truth for courses, enrollments and progress across every client.
* Clear, auditable permissions through scoped grants.
* Cheap course opens through cacheable, versioned outlines.
* Progress that survives reorganisation because it is keyed by stable item IDs.

**Risks:**

* **Editing published content in place** — students' progress points at items that moved or vanished.
* **Role flags instead of scoped grants** — a "teacher" can suddenly see every class in the school.
* **Caching per-student data on a CDN** — one student's progress served to another.
* **Non-idempotent progress events** — retries double-count attempts or minutes.
* **Un-completing items** — a late, older event overwrites a newer "complete".
* **Prerequisite cycles** — a course nobody can finish.
* **Over-collection** — storing detailed behavioural data about minors without a clear purpose or retention limit.

> **Note:** Laws such as FERPA (US student records), COPPA (US, children under 13), the GDPR (EU) and India's Digital Personal Data Protection Act 2023 (which requires verifiable parental consent for children's data) shape what an LMS may collect and share. Treat this as a reason to collect less and to involve legal review — not as a checklist this book can complete for you.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Computing lock states in one topological pass, with cycle detection:

```kotlin
/** A lesson with its prerequisite lesson IDs and item counts. */
data class Lesson(val id: String, val prereqs: List<String>, val itemsTotal: Int, val itemsDone: Int)

enum class LessonState { COMPLETE, AVAILABLE, LOCKED }

/**
 * Returns each lesson's state, visiting lessons in topological order (Kahn's algorithm).
 * Throws if the prerequisites contain a cycle, because such a course can never be finished.
 */
fun computeStates(lessons: List<Lesson>): Map<String, LessonState> {
    val byId = lessons.associateBy { it.id }
    val indegree = lessons.associate { it.id to it.prereqs.size }.toMutableMap()
    val children = mutableMapOf<String, MutableList<String>>()
    for (lesson in lessons) for (p in lesson.prereqs) children.getOrPut(p) { mutableListOf() }.add(lesson.id)

    val ready = ArrayDeque(lessons.filter { it.prereqs.isEmpty() }.map { it.id })
    val states = linkedMapOf<String, LessonState>()
    while (ready.isNotEmpty()) {
        val lesson = byId.getValue(ready.removeFirst())
        val unlocked = lesson.prereqs.all { states[it] == LessonState.COMPLETE }
        states[lesson.id] = when {
            !unlocked -> LessonState.LOCKED
            lesson.itemsDone >= lesson.itemsTotal -> LessonState.COMPLETE
            else -> LessonState.AVAILABLE
        }
        for (child in children[lesson.id].orEmpty()) {
            val left = indegree.getValue(child) - 1
            indegree[child] = left
            if (left == 0) ready.addLast(child)
        }
    }
    require(states.size == lessons.size) { "Prerequisite cycle among: ${lessons.map { it.id } - states.keys}" }
    return states
}

fun main() {
    val motion = listOf(
        Lesson("L1", emptyList(), 3, 3),
        Lesson("L2", listOf("L1"), 2, 2),
        Lesson("L3", listOf("L1"), 2, 1),
        Lesson("L4", listOf("L2", "L3"), 3, 0),
        Lesson("L5", listOf("L4"), 1, 0),
    )
    println(computeStates(motion))
    val done = motion.sumOf { it.itemsDone }
    val total = motion.sumOf { it.itemsTotal }
    println("progress: $done/$total = ${done * 100 / total}%")

    val broken = listOf(Lesson("A", listOf("B"), 1, 0), Lesson("B", listOf("A"), 1, 0))
    println(runCatching { computeStates(broken) }.exceptionOrNull()?.message)
}
```

Output:

```text
{L1=COMPLETE, L2=COMPLETE, L3=AVAILABLE, L4=LOCKED, L5=LOCKED}
progress: 6/11 = 54%
Prerequisite cycle among: [A, B]
```

What happens internally:

* `indegree` counts unmet prerequisite edges. A lesson enters the `ready` queue only when all its parents have been visited, so their states are final.
* `linkedMapOf` keeps insertion order, which is the topological order — handy for rendering.
* Integer division prints 54%; the UI would round 6/11 = 54.5% to 55%. Decide on one rounding rule, because two devices showing 54% and 55% looks like a sync bug.
* If a cycle exists, some lessons never reach indegree 0, `states` ends up short, and `require` throws. The teacher's editor should run this check on save.

---

## 11. Dart Example

Weighting progress by estimated minutes instead of item count:

```dart
class Item {
  const Item(this.id, this.minutes, {this.done = false});
  final String id;
  final int minutes;
  final bool done;
}

/// Share of estimated learning time completed, from 0.0 to 1.0.
double weightedProgress(List<Item> items) {
  final total = items.fold<int>(0, (sum, i) => sum + i.minutes);
  if (total == 0) return 0;
  final done = items.where((i) => i.done).fold<int>(0, (sum, i) => sum + i.minutes);
  return done / total;
}

void main() {
  const lesson3 = [
    Item('video', 12, done: true),
    Item('quiz', 6),
  ];
  const course = [
    Item('L1-video', 8, done: true), Item('L1-reading', 5, done: true), Item('L1-quiz', 6, done: true),
    Item('L2-video', 10, done: true), Item('L2-quiz', 5, done: true),
    ...lesson3,
    Item('L4-video', 15), Item('L4-reading', 6), Item('L4-quiz', 8),
    Item('L5-test', 20),
  ];
  final byCount = course.where((i) => i.done).length / course.length;
  print('by count:   ${(byCount * 100).toStringAsFixed(1)}%');
  print('by minutes: ${(weightedProgress(course) * 100).toStringAsFixed(1)}%');
}
```

Output:

```text
by count:   54.5%
by minutes: 45.5%
```

* Ravi has done 6 of 11 items, but those items add up to 46 of 101 estimated minutes. The remaining items include the long module test, so time-weighted progress is lower.
* `const` lists and `const` constructors create compile-time constants: the Dart VM canonicalises them, so identical outlines share one object.
* Whichever rule the product picks belongs on the **server** (or in shared code), so Android, iOS and web compute the same number.

---

## 12. Android Example

A Room-backed outline and progress, combined into UI state with `StateFlow`:

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import androidx.room.Dao
import androidx.room.Entity
import androidx.room.Query
import androidx.room.Upsert
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.stateIn

@Entity(primaryKeys = ["courseId", "lessonId"])
data class LessonRow(
    val courseId: String,
    val lessonId: String,
    val position: Int,
    val title: String,
    val prereqCsv: String,      // "L2,L3"; a join table is also fine
    val itemsTotal: Int,
)

@Entity(primaryKeys = ["lessonId"])
data class LessonProgressRow(val lessonId: String, val itemsDone: Int)

@Dao
interface CourseDao {
    @Query("SELECT * FROM LessonRow WHERE courseId = :courseId ORDER BY position")
    fun lessons(courseId: String): Flow<List<LessonRow>>

    @Query("SELECT * FROM LessonProgressRow")
    fun progress(): Flow<List<LessonProgressRow>>

    @Upsert
    suspend fun upsertProgress(row: LessonProgressRow)
}

data class LessonUi(val id: String, val title: String, val locked: Boolean, val done: Int, val total: Int)

class CourseViewModel(dao: CourseDao, courseId: String) : ViewModel() {
    /** Recomputes locks whenever the outline or the progress table changes. */
    val lessons: StateFlow<List<LessonUi>> =
        combine(dao.lessons(courseId), dao.progress()) { rows, progress ->
            val doneById = progress.associate { it.lessonId to it.itemsDone }
            val complete = rows.filter { (doneById[it.lessonId] ?: 0) >= it.itemsTotal }
                .map { it.lessonId }.toSet()
            rows.map { row ->
                val prereqs = row.prereqCsv.split(',').filter { it.isNotBlank() }
                LessonUi(
                    id = row.lessonId,
                    title = row.title,
                    locked = !complete.containsAll(prereqs),
                    done = doneById[row.lessonId] ?: 0,
                    total = row.itemsTotal,
                )
            }
        }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
}
```

What happens internally:

* Room re-runs each query when its table changes and emits a new list on the `Flow`. A progress event pulled by sync updates `LessonProgressRow`, and the outline re-renders with new locks — no manual refresh.
* `combine` waits for both flows to emit once, then recomputes on every change of either.
* Here lock state depends only on direct prerequisites being complete, which needs no topological order. Section 10's pass is needed when locks cascade, such as "locked if any ancestor is locked".
* `WhileSubscribed(5_000)` keeps the upstream alive for 5 seconds after the screen stops collecting, so a rotation doesn't restart the database queries.

---

## 13. Flutter Example

An outline screen driven by a `ChangeNotifier`:

```dart
import 'package:flutter/material.dart';

class LessonView {
  const LessonView(this.id, this.title, {required this.locked, required this.done, required this.total});
  final String id;
  final String title;
  final bool locked;
  final int done;
  final int total;
}

class CourseOutline extends ChangeNotifier {
  List<LessonView> _lessons = const [];
  List<LessonView> get lessons => _lessons;

  /// Called by the repository after it recomputes locks from outline + progress.
  void update(List<LessonView> lessons) {
    _lessons = List.unmodifiable(lessons);
    notifyListeners();
  }
}

class OutlineScreen extends StatelessWidget {
  const OutlineScreen({super.key, required this.outline, required this.onOpen});
  final CourseOutline outline;
  final void Function(String lessonId) onOpen;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: outline,
      builder: (context, _) => ListView.builder(
        itemCount: outline.lessons.length,
        itemBuilder: (context, i) {
          final l = outline.lessons[i];
          final complete = l.done >= l.total;
          return ListTile(
            leading: Icon(l.locked ? Icons.lock : complete ? Icons.check_circle : Icons.play_circle),
            title: Text(l.title),
            subtitle: Text(l.locked ? 'Finish earlier lessons to unlock' : '${l.done} of ${l.total} done'),
            enabled: !l.locked,
            onTap: l.locked ? null : () => onOpen(l.id),
          );
        },
      ),
    );
  }
}
```

* `ListenableBuilder` rebuilds only the list when `notifyListeners()` fires, not the scaffold around it.
* `ListView.builder` builds tiles lazily as they scroll into view, so a 300-lesson course doesn't create 300 widgets up front.
* A locked tile explains **why** it is locked. A silent grey row generates support tickets ("the app is broken").
* `List.unmodifiable` stops a widget from mutating shared state by accident; the repository is the only writer.

---

## 14. iOS Example

Decoding the outline into value types and rendering it in SwiftUI:

```swift
import SwiftUI

struct Outline: Decodable {
    struct Lesson: Decodable, Identifiable {
        let id: String
        let title: String
        let prereqs: [String]
        let itemCount: Int
    }
    let courseId: String
    let version: Int
    let lessons: [Lesson]
}

struct OutlineView: View {
    let outline: Outline
    let doneByLesson: [String: Int]          // from the progress rollup

    private func isComplete(_ id: String) -> Bool {
        guard let lesson = outline.lessons.first(where: { $0.id == id }) else { return false }
        return (doneByLesson[id] ?? 0) >= lesson.itemCount
    }

    var body: some View {
        List(outline.lessons) { lesson in
            let locked = !lesson.prereqs.allSatisfy(isComplete)
            HStack {
                Image(systemName: locked ? "lock.fill" : isComplete(lesson.id) ? "checkmark.circle.fill" : "play.circle")
                VStack(alignment: .leading) {
                    Text(lesson.title)
                    Text(locked ? "Finish earlier lessons first" : "\(doneByLesson[lesson.id] ?? 0) of \(lesson.itemCount) done")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }
            .opacity(locked ? 0.5 : 1)
            .accessibilityLabel(locked ? "\(lesson.title), locked" : lesson.title)
        }
    }
}
```

* `Outline` and `Lesson` are **structs**, so the view receives an immutable copy; no other code can change the outline while it renders. Swift copies arrays lazily (copy-on-write), so passing the outline around is cheap.
* `first(where:)` is a linear search, fine for a short module. For long courses, build a `[String: Lesson]` dictionary once.
* There are no reference cycles here: the view holds plain values. Cycles appear when a view model's closure captures `self` strongly — see [References](../../01-computer-science-foundations/06-references/README.md).
* The accessibility label says "locked" out loud, because the lock icon alone means nothing to a screen-reader user.

---

## 15. React Native Example

A hook that shows the cached outline instantly and revalidates it with an ETag:

```tsx
import { useEffect, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';

type Outline = { courseId: string; version: number; lessons: { id: string; title: string; prereqs: string[] }[] };
type Cached = { etag: string; outline: Outline };

export function useCourseOutline(courseId: string, baseUrl: string) {
  const [outline, setOutline] = useState<Outline | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    const key = `outline:${courseId}`;
    let cancelled = false;

    (async () => {
      const raw = await AsyncStorage.getItem(key);
      const cached: Cached | null = raw ? JSON.parse(raw) : null;
      if (cached && !cancelled) setOutline(cached.outline);        // render instantly

      try {
        const res = await fetch(`${baseUrl}/courses/${courseId}/outline`, {
          headers: cached ? { 'If-None-Match': cached.etag } : {},
          signal: controller.signal,
        });
        if (res.status === 304) return;                             // cached copy is current
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const fresh = (await res.json()) as Outline;
        const etag = res.headers.get('ETag') ?? '';
        await AsyncStorage.setItem(key, JSON.stringify({ etag, outline: fresh }));
        if (!cancelled) setOutline(fresh);
      } catch (e) {
        if (!cancelled && !controller.signal.aborted) setError(String(e));
      }
    })();

    return () => {                                                  // screen left or courseId changed
      cancelled = true;
      controller.abort();
    };
  }, [courseId, baseUrl]);

  return { outline, error };
}
```

What happens internally:

* The cleanup function aborts the in-flight request and sets `cancelled`, so a response that arrives after the user navigates away never calls `setOutline` on an unmounted component.
* `JSON.parse` builds the outline in the **JS heap** managed by Hermes. The network bytes and AsyncStorage's storage live on the **native** side; only the parsed objects count against the JS heap. Keep outlines compact, because large parsed objects slow Hermes's garbage collector.
* With the New Architecture, AsyncStorage calls cross into native code through a TurboModule (JSI), but they are still asynchronous, which is why the first render shows nothing until the cache read resolves.
* Revalidating on every open is cheap: a 304 has no body.

---

## 16. FinTech Example

### Paid Enrollment Through PayFlow

A paid course must grant access **exactly once**, and only after the money is confirmed.

<!-- diagram: diagrams/11-entitlement-flow.mmd -->
```mermaid
flowchart TB
    B["student taps Buy"] --> PI["PayFlow payment intent<br/>key: enrol-ravi-c42"]
    PI --> W["payment succeeded webhook"]
    W --> G["grant entitlement<br/>upsert by orderId"]
    G --> E["enrollment → active"]
    W -.->|"duplicate webhook"| G
```

1. The app creates a PayFlow payment intent with an idempotency key derived from the order (`enrol-ravi-c42`), so a double tap can't charge twice ([Idempotency](../../05-fintech/idempotency/README.md)).
2. The enrollment sits in **pending payment**. The student can preview the first lesson but nothing else.
3. PayFlow's **payment succeeded** webhook arrives. The LMS **upserts** an entitlement keyed by `orderId` and moves the enrollment to **active**.
4. If the webhook is delivered twice — webhooks are at-least-once — the upsert finds the existing entitlement and does nothing.
5. A refund webhook moves the enrollment to **withdrawn** and revokes the entitlement, keeping the progress records for the retention period.

| Rule | Reason |
| ---- | ------ |
| Never grant access from the app's "payment success" screen alone | The client can be tampered with; only the server-verified payment counts |
| Store `orderId` on the entitlement | Makes the grant idempotent and auditable |
| Separate entitlement from enrollment | A family plan can grant several enrollments from one purchase |
| Use time-boxed entitlements | One-year access becomes `expires_at`, checked on the server |

> **Note:** If the student is a minor, the purchase is made by a parent or guardian. The payer and the learner are different people, with different grants.

---

## 17. EdTech Example

How EduVerse applies the LMS core:

| EduVerse feature | LMS design |
| ---------------- | ---------- |
| School courses | Tenant → class → section → course; teachers hold section-scoped grants |
| Parent view | Parent grant scoped to each child; read-only progress, no classmates |
| Exam-prep courses | Paid enrollments with entitlements from PayFlow |
| Mid-term reorganisation | Draft + versioned publish; current cohort stays on its version |
| Locks | Prerequisite DAG; cycle check in the teacher editor |
| Progress | Idempotent events, monotonic item states, server rollup |
| Shared family phones | Profile switcher; each profile has its own token and local data partition |
| External virtual labs | LTI 1.3 launch with a signed ID token |

<!-- diagram: diagrams/10-progress-events.mmd -->
```mermaid
flowchart TB
    C["app records event<br/>eventId · itemId · kind"] --> O["local outbox"]
    O --> API["progress API<br/>dedupe by eventId"]
    API --> F["fold into item state<br/>monotonic: never un-complete"]
    F --> DB["progress store"]
    DB --> X["all devices read<br/>the same rollup"]
```

**Monotonic progress.** An item's state only moves forward: `not started → in progress → complete`. If an old "in progress" event arrives after "complete" (from a device that was offline), the fold ignores it. Offline-generated events follow the outbox pattern from [Offline Sync](../../08-system-design/offline-sync/README.md).

<!-- diagram: diagrams/07-completion-rules.mmd -->
```mermaid
flowchart TB
    E["learning event"] --> T{"item type"}
    T -->|"video"| V["watched ≥ 90%<br/>of unique seconds"]
    T -->|"reading"| R["opened and<br/>scrolled to end"]
    T -->|"quiz"| Q["best score ≥ pass mark"]
    T -->|"assignment"| A["submitted<br/>or graded"]
    V --> D["item complete"]
    R --> D
    Q --> D
    A --> D
```

**External tools.** Some lessons launch an external virtual lab. LTI 1.3 builds on OpenID Connect: the LMS signs an ID token describing the user, their role and the course, and the tool verifies it. The tool can post scores back through the LTI grade service.

<!-- diagram: diagrams/12-lti-launch.mmd -->
```mermaid
flowchart TB
    S["student taps<br/>Virtual Lab"] --> P["LMS platform<br/>builds signed ID token"]
    P --> T["external tool<br/>verifies signature"]
    T --> U["tool knows user, role,<br/>course context"]
    U --> G["tool posts score back<br/>via grade service"]
```

> **Note:** Send external tools the minimum identity they need. For a child, an opaque per-tool user ID is often enough; name and email may not be necessary at all.

---

## 18. AI Example

* **AI-drafted courses need a human publish step.** A model can draft a module outline and quiz questions from a syllabus, but a teacher reviews the draft before it becomes a published version. Store the model name and prompt version as provenance on the draft.
* **Tag items with learning objectives.** Linking each item to objectives ("calculate acceleration from v–t graphs") gives the [Recommendation System](../recommendation-system/README.md) and the [AI Tutor](../ai-tutor/README.md) a shared vocabulary.
* **Retrieval stays version-aware.** When the AI tutor retrieves course content, it should search the student's **pinned version**, so it doesn't explain a lesson the student can't see yet.
* **Permissions apply to AI too.** An AI feature that summarises "how is my class doing?" runs with the teacher's grants, never with a service account that can read every section.
* **Minimise children's data sent to models.** Send content and the question, not names, school IDs or free-text profiles, and follow the provider's data-retention terms.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a classroom tool used across many schools, you would model permissions as scoped grants so a teacher's access never leaks beyond their own classes. |
| **Physics Wallah** | If designing large exam-prep batches, you would serve a cacheable, versioned outline to many students and keep per-student progress in a separate, uncached response. |
| **Teachmint** | If designing an LMS for schools with frequent timetable and course changes, you would use draft and publish versions so mid-term edits never break progress. |
| **Razorpay** | If designing course checkout for an education platform, you would grant enrollments from idempotent, server-verified payment webhooks, never from the client screen. |
| **Stripe** | If designing subscriptions for online courses, you would map each subscription period to a time-boxed entitlement checked on the server. |
| **Cashfree** | If designing fee and course payments collected by a school, you would separate the payer (parent) from the learner (child) in the data model. |

---

## 20. Architecture Insight

A Staff Engineer treats the LMS as a **platform**: other features build on its objects, so its data model must stay stable for years.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Course edits | Edit live — simple, breaks progress | Versioned publish — stable, needs migrations |
| Permissions | Global roles — simple, leaks data | Scoped grants — precise, needs an index and tooling |
| Progress computation | On each client — offline, can diverge | On the server — consistent, needs connectivity to refresh |
| Outline delivery | One big response — simple | Outline + lazy bodies — fast opens |
| Progress unit | Item count — easy to explain | Weighted minutes — fairer, needs estimates |
| Standards | Proprietary formats — fast to ship | SCORM/xAPI/LTI — portable, more work |

How experienced teams apply this:

* **Key progress by stable IDs**, never by position or title.
* **Make progress monotonic and idempotent**, so late and duplicate events are harmless.
* **Separate shared data from personal data** in both caching and APIs.
* **Compute display rules in one place** (server or shared module), and let clients render.
* **Check graph invariants** (no cycles) when teachers save, not when students load.
* **Design for minors first**: least privilege, minimal collection, clear retention.

Experienced engineers ask:

> "If a teacher changes this course tomorrow, what happens to the progress of the 180 students already halfway through it?"

---

## 21. Design Decision Lab

**Scenario:** Halfway through the term, Mrs. Rao splits the "Motion" module into two modules and deletes an outdated lesson. Today, EduVerse edits courses in place. Students report that their progress bars went backwards and one lesson they had finished "disappeared".

**Should the team:**

* **Option A** — Keep editing in place, but run a background job after each edit that recalculates every student's progress?
* **Option B** — Make published courses immutable versions; teachers edit a draft and publish a new version, current students stay on their pinned version, and migration to the new version maps progress by item ID?

<!-- diagram: diagrams/13-versioning-decision.mmd -->
```mermaid
flowchart TB
    Start["teacher reorganises a<br/>course mid-term"] --> A
    Start --> B
    subgraph A["Option A — edit live"]
        A1["changes hit students<br/>immediately"] --> A2["progress points at<br/>moved or deleted items"]
    end
    subgraph B["Option B — versioned publish"]
        B1["students stay on<br/>their version"] --> B2["migrate with an<br/>item ID mapping"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A treats the symptom. The recalculation job can fix percentages, but it can't answer "what did the student actually see when they completed this?" A deleted lesson's completions vanish from the record, and students mid-lesson see the structure change under them. Every device also needs to notice the change at the same moment, or two devices disagree.

Option B makes each published version a fixed reference. Progress records point at stable item IDs that exist in a known version, so history stays explainable. When the teacher publishes version 4, the system can migrate students who opt in (or automatically at a term boundary), carrying over progress for unchanged item IDs and listing what is new. The outline's ETag changes only when a student's pinned version changes, so caching stays simple. The cost is a migration tool and a little storage per version.

Production systems choose **Option B**.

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

* An LMS stores courses, controls access, delivers content and records progress; every other EdTech feature builds on it.
* Courses are trees of modules, lessons and items; progress is keyed by stable item IDs.
* Permissions are role-in-scope grants, which keeps teachers and parents to exactly what they need.
* Enrollment is a state machine; paid enrollments activate only from idempotent, server-verified payment events.
* Apps fetch a small, cacheable outline with ETags and load lesson bodies lazily; personal progress is never cached on shared CDNs.
* Prerequisites form a DAG; one topological pass computes locks in O(V + E) and detects cycles.
* Progress events are idempotent and monotonic, so late and duplicate events can't undo completion.
* Published courses are immutable versions; edits happen in drafts and migrate by item ID.

**Next chapters:** [Student ERP](../student-erp/README.md) · [Quiz Engine](../quiz-engine/README.md) · [Offline Sync](../../08-system-design/offline-sync/README.md)
